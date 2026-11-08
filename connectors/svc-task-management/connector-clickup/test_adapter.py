"""Tests for the ClickUp adapter."""

import pytest
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, ClickUpAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> ClickUpAdapter:
    adapter = ClickUpAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _oauth_credentials() -> dict:
    return {"access_token": "TOK"}


def _pat_credentials() -> dict:
    return {"access_token": "pk_12345_ABCDEF"}


class TestAuth:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("clickup.list_workspaces", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("clickup.nonexistent", {}, _oauth_credentials())
        assert exc.value.code == BAD_REQUEST

    def test_oauth_header_uses_bearer_prefix(self):
        session = fake_session([FakeResponse(200, json_body={"teams": []})])
        adapter = _adapter_with(session)
        adapter.execute("clickup.list_workspaces", {}, _oauth_credentials())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"

    def test_pat_header_has_no_prefix(self):
        session = fake_session([FakeResponse(200, json_body={"teams": []})])
        adapter = _adapter_with(session)
        adapter.execute("clickup.list_workspaces", {}, _pat_credentials())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "pk_12345_ABCDEF"

    def test_explicit_pat_token_type(self):
        session = fake_session([FakeResponse(200, json_body={"teams": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "clickup.list_workspaces",
            {},
            {"access_token": "raw-token", "token_type": "pat"},
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "raw-token"


class TestVerify:
    def test_verify_probes_user_once(self):
        session = fake_session([FakeResponse(200, json_body={"user": {"id": 1}})])
        result = _adapter_with(session).verify(_pat_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "clickup.get_authorized_user"
        assert session.request.call_count == 1
        assert session.request.call_args.args[:2] == ("GET", f"{API_BASE}/user")

    def test_verify_401_no_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"err": "Token invalid"})])
        result = _adapter_with(session).verify(_pat_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_read_only(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "clickup.get_authorized_user"
        )
        assert not cap.get("destructive")


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"err": "OAUTH_017", "ECODE": "OAUTH_017"})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("clickup.list_workspaces", {}, _oauth_credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"err": "not found"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.get_task", {"task_id": "999"}, _oauth_credentials()
            )
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        # Four 429s: initial + 3 retries
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("clickup.list_workspaces", {}, _oauth_credentials())
        assert exc.value.code == RATE_LIMITED


class TestWorkspaces:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "teams": [
                            {"id": "123", "name": "Acme", "color": "#fff"},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("clickup.list_workspaces", {}, _oauth_credentials())
        assert result["workspaces"][0]["id"] == "123"


class TestSpaces:
    def test_list_requires_team(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("clickup.list_spaces", {}, _oauth_credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"spaces": [{"id": "s1", "name": "Eng"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_spaces",
            {"team_id": "123", "archived": False},
            _oauth_credentials(),
        )
        assert result["spaces"][0]["name"] == "Eng"
        call = session.request.call_args
        assert "/team/123/space" in call.args[1]
        assert call.kwargs["params"]["archived"] == "false"


class TestFolders:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"folders": [{"id": "f1", "name": "Backend"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_folders", {"space_id": "s1"}, _oauth_credentials()
        )
        assert result["folders"][0]["id"] == "f1"


class TestLists:
    def test_requires_folder_or_space(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("clickup.list_lists", {}, _oauth_credentials())
        assert exc.value.code == BAD_REQUEST

    def test_folder_lists(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"lists": [{"id": "l1", "name": "Sprint"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_lists", {"folder_id": "f1"}, _oauth_credentials()
        )
        assert result["lists"][0]["id"] == "l1"
        assert "/folder/f1/list" in session.request.call_args.args[1]

    def test_folderless_lists(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"lists": [{"id": "l2", "name": "Loose"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_lists", {"space_id": "s1"}, _oauth_credentials()
        )
        assert result["lists"][0]["id"] == "l2"
        assert "/space/s1/list" in session.request.call_args.args[1]


class TestTasks:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "tasks": [{"id": "t1", "name": "Ship it"}],
                        "last_page": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_tasks",
            {
                "list_id": "l1",
                "page": 2,
                "statuses": ["open", "in progress"],
                "assignees": ["42"],
                "include_closed": True,
            },
            _oauth_credentials(),
        )
        assert result["tasks"][0]["id"] == "t1"
        assert result["last_page"] is False
        params = session.request.call_args.kwargs["params"]
        assert params["page"] == "2"
        assert params["statuses[]"] == ["open", "in progress"]
        assert params["assignees[]"] == ["42"]
        assert params["include_closed"] == "true"

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "t1", "name": "Ship it"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.get_task", {"task_id": "t1"}, _oauth_credentials()
        )
        assert result["task"]["id"] == "t1"

    def test_get_with_custom_task_ids(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "ABC-1", "name": "Custom"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "clickup.get_task",
            {"task_id": "ABC-1", "custom_task_ids": True, "team_id": "123"},
            _oauth_credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["custom_task_ids"] == "true"
        assert params["team_id"] == "123"

    def test_create(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "new1", "name": "New Task"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.create_task",
            {
                "list_id": "l1",
                "name": "New Task",
                "description": "details",
                "priority": 2,
                "due_date": 1735689600000,
                "assignees": ["42", 43],
                "tags": ["urgent"],
                "status": "open",
            },
            _oauth_credentials(),
        )
        assert result["task"]["id"] == "new1"
        body = session.request.call_args.kwargs["json"]
        assert body["name"] == "New Task"
        assert body["assignees"] == [42, 43]
        assert body["tags"] == ["urgent"]
        assert body["priority"] == 2
        assert body["status"] == "open"

    def test_create_requires_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.create_task", {"list_id": "l1"}, _oauth_credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_requires_list_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("clickup.create_task", {"name": "x"}, _oauth_credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.update_task", {"task_id": "t1"}, _oauth_credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "t1", "name": "Renamed"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.update_task",
            {
                "task_id": "t1",
                "name": "Renamed",
                "status": "in progress",
                "add_assignees": [42],
                "remove_assignees": ["99"],
            },
            _oauth_credentials(),
        )
        assert result["task"]["name"] == "Renamed"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        body = call.kwargs["json"]
        assert body["name"] == "Renamed"
        assert body["status"] == "in progress"
        assert body["assignees"] == {"add": [42], "rem": [99]}

    def test_delete(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.delete_task", {"task_id": "t1"}, _oauth_credentials()
        )
        assert result["deleted_task_id"] == "t1"
        assert session.request.call_args.args[0] == "DELETE"


class TestComments:
    def test_requires_text(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.add_comment", {"task_id": "t1"}, _oauth_credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_add(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "c1", "hist_id": "h1", "date": 1735689600000},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.add_comment",
            {
                "task_id": "t1",
                "comment_text": "Looks good",
                "assignee": 42,
                "notify_all": False,
            },
            _oauth_credentials(),
        )
        assert result["comment"]["id"] == "c1"
        body = session.request.call_args.kwargs["json"]
        assert body["comment_text"] == "Looks good"
        assert body["assignee"] == 42
        assert body["notify_all"] is False


class TestPriorityLabel:
    """Canonical priority labels surface alongside ClickUp's native priority.
    ClickUp scale: 1=urgent → 4=low. The provider returns priority either as a
    bare integer or as `{"id": "1", "priority": "urgent", "color": "..."}`."""

    @pytest.mark.parametrize(
        "native,expected",
        [
            (1, "urgent"),
            (2, "high"),
            (3, "normal"),
            (4, "low"),
            ("1", "urgent"),
            ({"id": "2"}, "high"),
            ({"priority": "3"}, "normal"),
            (None, None),
            (0, None),
            (5, None),
        ],
    )
    def test_label_priority(self, native, expected):
        from adapter import _label_priority

        assert _label_priority(native) == expected

    def test_get_task_attaches_label_from_object(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "t1",
                        "name": "Ship",
                        "priority": {"id": "1", "priority": "urgent"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.get_task", {"task_id": "t1"}, _oauth_credentials()
        )
        assert result["task"]["priority_label"] == "urgent"

    def test_get_task_attaches_label_from_int(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "t1", "priority": 3})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.get_task", {"task_id": "t1"}, _oauth_credentials()
        )
        assert result["task"]["priority_label"] == "normal"

    def test_no_priority_no_label(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "t1", "priority": None})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.get_task", {"task_id": "t1"}, _oauth_credentials()
        )
        assert "priority_label" not in result["task"]

    def test_list_tasks_labels_each_task(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "tasks": [
                            {"id": "t1", "priority": {"id": "2"}},
                            {"id": "t2", "priority": {"id": "4"}},
                            {"id": "t3", "priority": None},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_tasks", {"list_id": "l1"}, _oauth_credentials()
        )
        assert result["tasks"][0]["priority_label"] == "high"
        assert result["tasks"][1]["priority_label"] == "low"
        assert "priority_label" not in result["tasks"][2]


def _ok(body) -> FakeResponse:
    return FakeResponse(200, json_body=body)


class TestSelfAndMembers:
    def test_get_authorized_user(self):
        session = fake_session([_ok({"user": {"id": 42, "username": "anna"}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.get_authorized_user", {}, _oauth_credentials()
        )
        assert result["user"]["id"] == 42

    def test_list_workspace_members(self):
        session = fake_session(
            [_ok({"team": {"id": "t1", "members": [{"user": {"id": 42}}]}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_workspace_members",
            {"team_id": "t1"},
            _oauth_credentials(),
        )
        assert result["members"][0]["user"]["id"] == 42


class TestSpaceMutations:
    def test_create_space(self):
        session = fake_session([_ok({"id": "s1", "name": "Eng"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.create_space",
            {"team_id": "t1", "name": "Eng"},
            _oauth_credentials(),
        )
        assert result["space"]["id"] == "s1"

    def test_update_space(self):
        session = fake_session([_ok({"id": "s1", "name": "X"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.update_space",
            {"space_id": "s1", "name": "X"},
            _oauth_credentials(),
        )
        assert result["space"]["name"] == "X"

    def test_delete_space(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.delete_space",
            {"space_id": "s1"},
            _oauth_credentials(),
        )
        assert result["deleted_space_id"] == "s1"


class TestFolderMutations:
    def test_create_folder(self):
        session = fake_session([_ok({"id": "f1", "name": "Backend"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.create_folder",
            {"space_id": "s1", "name": "Backend"},
            _oauth_credentials(),
        )
        assert result["folder"]["id"] == "f1"

    def test_update_folder(self):
        session = fake_session([_ok({"id": "f1", "name": "X"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.update_folder",
            {"folder_id": "f1", "name": "X"},
            _oauth_credentials(),
        )
        assert result["folder"]["name"] == "X"

    def test_delete_folder(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.delete_folder",
            {"folder_id": "f1"},
            _oauth_credentials(),
        )
        assert result["deleted_folder_id"] == "f1"


class TestListMutations:
    def test_create_list(self):
        session = fake_session([_ok({"id": "l1", "name": "Sprint"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.create_list",
            {"folder_id": "f1", "name": "Sprint"},
            _oauth_credentials(),
        )
        assert result["list"]["id"] == "l1"

    def test_create_folderless_list(self):
        session = fake_session([_ok({"id": "l2", "name": "Loose"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.create_folderless_list",
            {"space_id": "s1", "name": "Loose"},
            _oauth_credentials(),
        )
        assert result["list"]["id"] == "l2"

    def test_update_list(self):
        session = fake_session([_ok({"id": "l1", "name": "X"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.update_list",
            {"list_id": "l1", "name": "X"},
            _oauth_credentials(),
        )
        assert result["list"]["name"] == "X"

    def test_delete_list(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.delete_list",
            {"list_id": "l1"},
            _oauth_credentials(),
        )
        assert result["deleted_list_id"] == "l1"


class TestTeamTasks:
    def test_list_filtered_team_tasks(self):
        session = fake_session(
            [_ok({"tasks": [{"id": "t1", "name": "Task"}], "last_page": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_filtered_team_tasks",
            {"team_id": "t1", "statuses": ["open"]},
            _oauth_credentials(),
        )
        assert result["tasks"][0]["id"] == "t1"


class TestAssigneesAndWatchers:
    def test_add_assignee(self):
        session = fake_session([_ok({"id": "t1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "clickup.add_assignee",
            {"task_id": "t1", "assignee_id": 42},
            _oauth_credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["assignees"] == {"add": [42]}

    def test_remove_assignee(self):
        session = fake_session([_ok({"id": "t1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "clickup.remove_assignee",
            {"task_id": "t1", "assignee_id": 42},
            _oauth_credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["assignees"] == {"rem": [42]}

    def test_add_watcher(self):
        session = fake_session([_ok({"id": "t1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "clickup.add_watcher",
            {"task_id": "t1", "watcher_id": 42},
            _oauth_credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["watchers"] == {"add": [42]}

    def test_remove_watcher(self):
        session = fake_session([_ok({"id": "t1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "clickup.remove_watcher",
            {"task_id": "t1", "watcher_id": 42},
            _oauth_credentials(),
        )


class TestDependenciesLinksTags:
    def test_add_dependency(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.add_dependency",
            {"task_id": "t1", "depends_on": "t2"},
            _oauth_credentials(),
        )
        assert result["task_id"] == "t1"

    def test_delete_dependency(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.delete_dependency",
            {"task_id": "t1", "depends_on": "t2"},
            _oauth_credentials(),
        )
        assert result["task_id"] == "t1"

    def test_add_task_link(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        adapter.execute(
            "clickup.add_task_link",
            {"task_id": "t1", "links_to": "t2"},
            _oauth_credentials(),
        )

    def test_delete_task_link(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        adapter.execute(
            "clickup.delete_task_link",
            {"task_id": "t1", "links_to": "t2"},
            _oauth_credentials(),
        )

    def test_add_tag_to_task(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        adapter.execute(
            "clickup.add_tag_to_task",
            {"task_id": "t1", "tag_name": "urgent"},
            _oauth_credentials(),
        )

    def test_remove_tag_from_task(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        adapter.execute(
            "clickup.remove_tag_from_task",
            {"task_id": "t1", "tag_name": "urgent"},
            _oauth_credentials(),
        )


class TestCommentsExtra:
    def test_list_comments(self):
        session = fake_session(
            [_ok({"comments": [{"id": "c1", "comment_text": "hi"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_comments", {"task_id": "t1"}, _oauth_credentials()
        )
        assert result["comments"][0]["id"] == "c1"

    def test_update_comment(self):
        session = fake_session([_ok({"id": "c1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "clickup.update_comment",
            {"comment_id": "c1", "comment_text": "edited", "resolved": True},
            _oauth_credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["resolved"] is True

    def test_delete_comment(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.delete_comment",
            {"comment_id": "c1"},
            _oauth_credentials(),
        )
        assert result["deleted_comment_id"] == "c1"

    def test_list_list_comments(self):
        session = fake_session([_ok({"comments": [{"id": "c1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_list_comments", {"list_id": "l1"}, _oauth_credentials()
        )
        assert result["comments"][0]["id"] == "c1"

    def test_add_list_comment(self):
        session = fake_session([_ok({"id": "c1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.add_list_comment",
            {"list_id": "l1", "comment_text": "hi"},
            _oauth_credentials(),
        )
        assert result["comment"]["id"] == "c1"


class TestChecklists:
    def test_list_checklists(self):
        session = fake_session([_ok({"checklists": [{"id": "cl1", "name": "Todo"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_checklists", {"task_id": "t1"}, _oauth_credentials()
        )
        assert result["checklists"][0]["id"] == "cl1"

    def test_create_checklist(self):
        session = fake_session([_ok({"checklist": {"id": "cl1", "name": "Todo"}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.create_checklist",
            {"task_id": "t1", "name": "Todo"},
            _oauth_credentials(),
        )
        assert result["checklist"]["id"] == "cl1"

    def test_update_checklist(self):
        session = fake_session([_ok({"id": "cl1", "name": "X"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "clickup.update_checklist",
            {"checklist_id": "cl1", "name": "X"},
            _oauth_credentials(),
        )

    def test_delete_checklist(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.delete_checklist",
            {"checklist_id": "cl1"},
            _oauth_credentials(),
        )
        assert result["deleted_checklist_id"] == "cl1"

    def test_create_checklist_item(self):
        session = fake_session([_ok({"checklist": {"id": "ci1", "name": "Step"}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.create_checklist_item",
            {"checklist_id": "cl1", "name": "Step"},
            _oauth_credentials(),
        )
        assert result["checklist_item"]["id"] == "ci1"

    def test_update_checklist_item(self):
        session = fake_session([_ok({"id": "ci1", "resolved": True})])
        adapter = _adapter_with(session)
        adapter.execute(
            "clickup.update_checklist_item",
            {
                "checklist_id": "cl1",
                "checklist_item_id": "ci1",
                "resolved": True,
            },
            _oauth_credentials(),
        )

    def test_delete_checklist_item(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.delete_checklist_item",
            {
                "checklist_id": "cl1",
                "checklist_item_id": "ci1",
            },
            _oauth_credentials(),
        )
        assert result["deleted_checklist_item_id"] == "ci1"


class TestCustomFields:
    def test_list_accessible(self):
        session = fake_session([_ok({"fields": [{"id": "f1", "name": "X"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_accessible_custom_fields",
            {"list_id": "l1"},
            _oauth_credentials(),
        )
        assert result["fields"][0]["id"] == "f1"

    def test_set_value(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.set_custom_field_value",
            {"task_id": "t1", "field_id": "f1", "value": "done"},
            _oauth_credentials(),
        )
        assert result["field_id"] == "f1"

    def test_remove_value(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.remove_custom_field_value",
            {"task_id": "t1", "field_id": "f1"},
            _oauth_credentials(),
        )
        assert result["field_id"] == "f1"


class TestSpaceTagsAndAttachments:
    def test_list_space_tags(self):
        session = fake_session([_ok({"tags": [{"name": "bug"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_space_tags", {"space_id": "s1"}, _oauth_credentials()
        )
        assert result["tags"][0]["name"] == "bug"

    def test_create_space_tag(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.create_space_tag",
            {"space_id": "s1", "tag_name": "bug"},
            _oauth_credentials(),
        )
        assert result["tag_name"] == "bug"

    def test_edit_space_tag(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        adapter.execute(
            "clickup.edit_space_tag",
            {"space_id": "s1", "tag_name": "bug", "new_tag_name": "defect"},
            _oauth_credentials(),
        )

    def test_delete_space_tag(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.delete_space_tag",
            {"space_id": "s1", "tag_name": "bug"},
            _oauth_credentials(),
        )
        assert result["tag_name"] == "bug"

    def test_create_attachment(self):
        session = fake_session([_ok({"id": "a1", "url": "http://x"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.create_attachment",
            {"task_id": "t1", "attachment": "ref"},
            _oauth_credentials(),
        )
        assert result["attachment"]["id"] == "a1"


class TestTimeGoalsViewsWebhooks:
    def test_list_time_entries(self):
        session = fake_session([_ok({"data": [{"id": "te1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_time_entries", {"team_id": "t1"}, _oauth_credentials()
        )
        assert result["time_entries"][0]["id"] == "te1"

    def test_create_time_entry(self):
        session = fake_session([_ok({"data": {"id": "te1"}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.create_time_entry",
            {"team_id": "t1", "start": 1000, "duration": 3600, "task_id": "t1"},
            _oauth_credentials(),
        )
        assert result["time_entry"]["id"] == "te1"

    def test_list_goals(self):
        session = fake_session([_ok({"goals": [{"id": "g1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_goals", {"team_id": "t1"}, _oauth_credentials()
        )
        assert result["goals"][0]["id"] == "g1"

    def test_create_goal(self):
        session = fake_session([_ok({"goal": {"id": "g1", "name": "Ship"}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.create_goal",
            {"team_id": "t1", "name": "Ship"},
            _oauth_credentials(),
        )
        assert result["goal"]["id"] == "g1"

    def test_list_views(self):
        session = fake_session([_ok({"views": [{"id": "v1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_views",
            {"scope": "list", "parent_id": "l1"},
            _oauth_credentials(),
        )
        assert result["views"][0]["id"] == "v1"

    def test_list_webhooks(self):
        session = fake_session([_ok({"webhooks": [{"id": "w1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.list_webhooks", {"team_id": "t1"}, _oauth_credentials()
        )
        assert result["webhooks"][0]["id"] == "w1"

    def test_create_webhook(self):
        session = fake_session([_ok({"webhook": {"id": "w1"}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.create_webhook",
            {"team_id": "t1", "endpoint": "https://hook"},
            _oauth_credentials(),
        )
        assert result["webhook"]["id"] == "w1"

    def test_delete_webhook(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "clickup.delete_webhook",
            {"webhook_id": "w1"},
            _oauth_credentials(),
        )
        assert result["deleted_webhook_id"] == "w1"


class TestHierarchyDetail:
    def test_get_space(self):
        session = fake_session([_ok({"id": "s1", "name": "Eng"})])
        result = _adapter_with(session).execute(
            "clickup.get_space", {"space_id": "s1"}, _oauth_credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/space/s1"
        assert result["space"]["name"] == "Eng"

    def test_get_folder(self):
        session = fake_session([_ok({"id": "f1", "lists": []})])
        result = _adapter_with(session).execute(
            "clickup.get_folder", {"folder_id": "f1"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/folder/f1"
        assert result["folder"]["id"] == "f1"

    def test_get_list(self):
        session = fake_session([_ok({"id": "l1", "statuses": []})])
        result = _adapter_with(session).execute(
            "clickup.get_list", {"list_id": "l1"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/list/l1"
        assert result["list"]["id"] == "l1"

    def test_path_segment_is_escaped(self):
        session = fake_session([_ok({"id": "x"})])
        _adapter_with(session).execute(
            "clickup.get_list", {"list_id": "../team"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/list/..%2Fteam"

    def test_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("clickup.get_list", {"list_id": ".."}, _oauth_credentials())
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,params,path",
        [
            (
                "clickup.delete_task",
                {"task_id": "../list/123"},
                "/task/..%2Flist%2F123",
            ),
            ("clickup.delete_list", {"list_id": "../space/1"}, "/list/..%2Fspace%2F1"),
            (
                "clickup.remove_tag_from_task",
                {"task_id": "t1", "tag_name": "a/b"},
                "/task/t1/tag/a%2Fb",
            ),
            (
                "clickup.delete_webhook",
                {"webhook_id": "../team/9"},
                "/webhook/..%2Fteam%2F9",
            ),
        ],
    )
    def test_existing_capabilities_escape_segments(self, capability, params, path):
        session = fake_session([_ok({})])
        _adapter_with(session).execute(capability, params, _oauth_credentials())
        assert session.request.call_args.args[1] == f"{API_BASE}{path}"

    def test_existing_capability_rejects_dot_segment(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.delete_task", {"task_id": ".."}, _oauth_credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_move_folder(self):
        session = fake_session([_ok({})])
        result = _adapter_with(session).execute(
            "clickup.move_folder",
            {"folder_id": "f1", "space_id": "s2", "position": 1},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{API_BASE}/folder/f1/position"
        assert call.kwargs["json"] == {"space_id": "s2", "position": 1}
        assert result["folder_id"] == "f1"

    def test_move_folder_requires_destination(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.move_folder", {"folder_id": "f1"}, _oauth_credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_add_task_to_list(self):
        session = fake_session([_ok({})])
        result = _adapter_with(session).execute(
            "clickup.add_task_to_list",
            {"list_id": "l2", "task_id": "t1"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/list/l2/task/t1"
        assert result == {"list_id": "l2", "task_id": "t1"}

    def test_remove_task_from_list(self):
        session = fake_session([_ok({})])
        _adapter_with(session).execute(
            "clickup.remove_task_from_list",
            {"list_id": "l2", "task_id": "t1"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API_BASE}/list/l2/task/t1"

    def test_shared_hierarchy(self):
        session = fake_session(
            [_ok({"shared": {"tasks": ["t1"], "lists": [], "folders": []}})]
        )
        result = _adapter_with(session).execute(
            "clickup.get_shared_hierarchy", {"team_id": "9"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/team/9/shared"
        assert result["shared"]["tasks"] == ["t1"]


class TestMembers:
    def test_task_members(self):
        session = fake_session([_ok({"members": [{"id": 1}]})])
        result = _adapter_with(session).execute(
            "clickup.list_task_members", {"task_id": "t1"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/task/t1/member"
        assert result["members"] == [{"id": 1}]

    def test_list_members(self):
        session = fake_session([_ok({"members": [{"id": 2}]})])
        result = _adapter_with(session).execute(
            "clickup.list_list_members", {"list_id": "l1"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/list/l1/member"
        assert result["members"] == [{"id": 2}]


class TestTemplates:
    def test_list_task_templates(self):
        session = fake_session([_ok({"templates": [{"id": "t-1", "name": "Bug"}]})])
        result = _adapter_with(session).execute(
            "clickup.list_task_templates",
            {"team_id": "9", "page": 2},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/team/9/taskTemplate"
        assert call.kwargs["params"] == {"page": "2"}
        assert result["templates"][0]["id"] == "t-1"

    def test_list_list_templates(self):
        session = fake_session([_ok({"templates": [{"id": "t-2"}]})])
        result = _adapter_with(session).execute(
            "clickup.list_list_templates", {"team_id": "9"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/team/9/list_template"
        assert result["templates"][0]["id"] == "t-2"

    def test_list_folder_templates(self):
        session = fake_session([_ok({"templates": [{"id": "t-3"}]})])
        result = _adapter_with(session).execute(
            "clickup.list_folder_templates", {"team_id": "9"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/team/9/folder_template"
        assert result["templates"][0]["id"] == "t-3"

    def test_create_task_from_template(self):
        session = fake_session([_ok({"id": "t9", "task": {"id": "t9", "priority": 1}})])
        result = _adapter_with(session).execute(
            "clickup.create_task_from_template",
            {"list_id": "l1", "template_id": "t-1", "name": "From tpl"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/list/l1/taskTemplate/t-1"
        assert call.kwargs["json"] == {"name": "From tpl"}
        assert result["task"]["priority_label"] == "urgent"

    def test_create_list_from_template_in_folder(self):
        session = fake_session([_ok({"id": "l9", "list": {"id": "l9"}})])
        result = _adapter_with(session).execute(
            "clickup.create_list_from_template",
            {
                "folder_id": "f1",
                "template_id": "t-2",
                "name": "Sprint",
                "options": {"include_views": True},
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/folder/f1/list_template/t-2"
        assert call.kwargs["json"] == {
            "name": "Sprint",
            "options": {"include_views": True},
        }
        assert result["list"]["id"] == "l9"

    def test_create_list_from_template_in_space(self):
        session = fake_session([_ok({"id": "l9", "list": {"id": "l9"}})])
        _adapter_with(session).execute(
            "clickup.create_list_from_template",
            {"space_id": "s1", "template_id": "t-2", "name": "Sprint"},
            _oauth_credentials(),
        )
        assert (
            session.request.call_args.args[1]
            == f"{API_BASE}/space/s1/list_template/t-2"
        )

    def test_create_list_from_template_requires_parent(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.create_list_from_template",
                {"template_id": "t-2", "name": "x"},
                _oauth_credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_folder_from_template(self):
        session = fake_session([_ok({"id": 7, "folder": {"id": "f7"}})])
        result = _adapter_with(session).execute(
            "clickup.create_folder_from_template",
            {
                "space_id": "s1",
                "template_id": "t-3",
                "name": "Q3",
                "parent_folder_id": "f1",
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/space/s1/folder_template/t-3"
        assert call.kwargs["json"] == {"name": "Q3", "parent_folder_id": "f1"}
        assert result == {"id": 7, "folder": {"id": "f7"}}


class TestTaskExtras:
    def test_merge_tasks(self):
        session = fake_session([_ok({})])
        result = _adapter_with(session).execute(
            "clickup.merge_tasks",
            {"task_id": "t1", "source_task_ids": ["t2", 3]},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/task/t1/merge"
        assert call.kwargs["json"] == {"source_task_ids": ["t2", "3"]}
        assert result["merged_task_ids"] == ["t2", "3"]

    def test_merge_requires_list(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.merge_tasks",
                {"task_id": "t1", "source_task_ids": "t2"},
                _oauth_credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_time_in_status(self):
        body = {"current_status": {"status": "open"}, "status_history": []}
        session = fake_session([_ok(body)])
        result = _adapter_with(session).execute(
            "clickup.get_task_time_in_status",
            {"task_id": "ABC-1", "custom_task_ids": True, "team_id": "9"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/task/ABC-1/time_in_status"
        assert call.kwargs["params"] == {"custom_task_ids": "true", "team_id": "9"}
        assert result["time_in_status"] == body

    def test_bulk_time_in_status(self):
        session = fake_session([_ok({"t1": {}, "t2": {}})])
        result = _adapter_with(session).execute(
            "clickup.get_bulk_time_in_status",
            {"task_ids": ["t1", "t2"]},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/task/bulk_time_in_status/task_ids"
        assert call.kwargs["params"] == {"task_ids": ["t1", "t2"]}
        assert set(result["time_in_status"]) == {"t1", "t2"}

    def test_bulk_time_in_status_caps_at_100(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.get_bulk_time_in_status",
                {"task_ids": [str(i) for i in range(101)]},
                _oauth_credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestScopedCustomFields:
    @pytest.mark.parametrize(
        "capability,params,path",
        [
            ("clickup.list_folder_custom_fields", {"folder_id": "f1"}, "/folder/f1"),
            ("clickup.list_space_custom_fields", {"space_id": "s1"}, "/space/s1"),
            ("clickup.list_workspace_custom_fields", {"team_id": "9"}, "/team/9"),
        ],
    )
    def test_list_fields(self, capability, params, path):
        session = fake_session([_ok({"fields": [{"id": "cf1"}]})])
        result = _adapter_with(session).execute(
            capability, params, _oauth_credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}{path}/field"
        assert result["fields"] == [{"id": "cf1"}]

    def test_custom_task_types(self):
        session = fake_session([_ok({"custom_items": [{"id": 1, "name": "Bug"}]})])
        result = _adapter_with(session).execute(
            "clickup.list_custom_task_types", {"team_id": "9"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/team/9/custom_item"
        assert result["custom_task_types"][0]["name"] == "Bug"


class TestThreadedComments:
    def test_list_replies(self):
        session = fake_session([_ok({"comments": [{"id": "458"}]})])
        result = _adapter_with(session).execute(
            "clickup.list_comment_replies", {"comment_id": "456"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/comment/456/reply"
        assert result["comments"][0]["id"] == "458"

    def test_add_reply_defaults_notify_all(self):
        session = fake_session([_ok({"id": "459"})])
        result = _adapter_with(session).execute(
            "clickup.add_comment_reply",
            {"comment_id": "456", "comment_text": "ack", "assignee": "42"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/comment/456/reply"
        assert call.kwargs["json"] == {
            "comment_text": "ack",
            "notify_all": False,
            "assignee": 42,
        }
        assert result["comment"]["id"] == "459"

    def test_list_view_comments(self):
        session = fake_session([_ok({"comments": [{"id": "c1"}]})])
        _adapter_with(session).execute(
            "clickup.list_view_comments",
            {"view_id": "v1", "start_id": "c9"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/view/v1/comment"
        assert call.kwargs["params"] == {"start_id": "c9"}

    def test_add_view_comment(self):
        session = fake_session([_ok({"id": "c2"})])
        result = _adapter_with(session).execute(
            "clickup.add_view_comment",
            {"view_id": "v1", "comment_text": "hi", "notify_all": True},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/view/v1/comment"
        assert call.kwargs["json"] == {"comment_text": "hi", "notify_all": True}
        assert result["comment"]["id"] == "c2"


class TestViews:
    def test_create_view(self):
        session = fake_session([_ok({"view": {"id": "v1", "type": "board"}})])
        result = _adapter_with(session).execute(
            "clickup.create_view",
            {
                "scope": "list",
                "parent_id": "l1",
                "name": "Board",
                "type": "board",
                "filters": {"op": "AND", "fields": []},
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/list/l1/view"
        assert call.kwargs["json"] == {
            "name": "Board",
            "type": "board",
            "filters": {"op": "AND", "fields": []},
        }
        assert result["view"]["id"] == "v1"

    def test_create_view_rejects_bad_scope(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.create_view",
                {"scope": "task", "parent_id": "x", "name": "n", "type": "list"},
                _oauth_credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_view(self):
        session = fake_session([_ok({"view": {"id": "v1"}})])
        result = _adapter_with(session).execute(
            "clickup.get_view", {"view_id": "v1"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/view/v1"
        assert result["view"]["id"] == "v1"

    def test_update_view_with_parent(self):
        session = fake_session([_ok({"view": {"id": "v1", "name": "New"}})])
        result = _adapter_with(session).execute(
            "clickup.update_view",
            {"view_id": "v1", "name": "New", "parent_id": "s1", "parent_type": 4},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {
            "name": "New",
            "parent": {"id": "s1", "type": 4},
        }
        assert result["view"]["name"] == "New"

    def test_update_view_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.update_view", {"view_id": "v1"}, _oauth_credentials()
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "extra", [{"parent_id": "l1"}, {"parent_type": 6, "name": "Board"}]
    )
    def test_update_view_requires_parent_pair(self, extra):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.update_view", {"view_id": "v1", **extra}, _oauth_credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert "parent_id and parent_type" in exc.value.message

    def test_delete_view(self):
        session = fake_session([_ok({})])
        result = _adapter_with(session).execute(
            "clickup.delete_view", {"view_id": "v1"}, _oauth_credentials()
        )
        assert session.request.call_args.args[0] == "DELETE"
        assert result["deleted_view_id"] == "v1"

    def test_list_view_tasks(self):
        session = fake_session(
            [_ok({"tasks": [{"id": "t1", "priority": 2}], "last_page": True})]
        )
        result = _adapter_with(session).execute(
            "clickup.list_view_tasks",
            {"view_id": "v1", "page": 1},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/view/v1/task"
        assert call.kwargs["params"] == {"page": "1"}
        assert result["tasks"][0]["priority_label"] == "high"
        assert result["last_page"] is True


class TestGoalsAndKeyResults:
    def test_get_goal(self):
        session = fake_session([_ok({"goal": {"id": "g1", "key_results": []}})])
        result = _adapter_with(session).execute(
            "clickup.get_goal", {"goal_id": "g1"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/goal/g1"
        assert result["goal"]["id"] == "g1"

    def test_update_goal_maps_owner_arrays(self):
        session = fake_session([_ok({"goal": {"id": "g1", "name": "N"}})])
        result = _adapter_with(session).execute(
            "clickup.update_goal",
            {"goal_id": "g1", "name": "N", "add_owners": ["1"], "remove_owners": [2]},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {
            "name": "N",
            "add_owners": [1],
            "rem_owners": [2],
        }
        assert result["goal"]["name"] == "N"

    def test_update_goal_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.update_goal", {"goal_id": "g1"}, _oauth_credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_goal(self):
        session = fake_session([_ok({})])
        result = _adapter_with(session).execute(
            "clickup.delete_goal", {"goal_id": "g1"}, _oauth_credentials()
        )
        assert session.request.call_args.args[0] == "DELETE"
        assert result["deleted_goal_id"] == "g1"

    def test_create_key_result_fills_defaults(self):
        session = fake_session([_ok({"key_result": {"id": "kr1"}})])
        result = _adapter_with(session).execute(
            "clickup.create_key_result",
            {"goal_id": "g1", "name": "Ship", "type": "boolean", "owners": ["5"]},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/goal/g1/key_result"
        assert call.kwargs["json"] == {
            "name": "Ship",
            "type": "boolean",
            "owners": [5],
            "steps_start": 0,
            "steps_end": 1,
            "unit": "",
            "task_ids": [],
            "list_ids": [],
        }
        assert result["key_result"]["id"] == "kr1"

    def test_update_key_result(self):
        session = fake_session([_ok({"key_result": {"id": "kr1", "steps_current": 5}})])
        result = _adapter_with(session).execute(
            "clickup.update_key_result",
            {"key_result_id": "kr1", "steps_current": 5, "note": "halfway"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{API_BASE}/key_result/kr1"
        assert call.kwargs["json"] == {"steps_current": 5, "note": "halfway"}
        assert result["key_result"]["steps_current"] == 5

    def test_delete_key_result(self):
        session = fake_session([_ok({})])
        result = _adapter_with(session).execute(
            "clickup.delete_key_result", {"key_result_id": "kr1"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/key_result/kr1"
        assert result["deleted_key_result_id"] == "kr1"


class TestTimeTracking:
    def test_get_time_entry_unwraps_list(self):
        session = fake_session([_ok({"data": [{"id": "te1"}]})])
        result = _adapter_with(session).execute(
            "clickup.get_time_entry",
            {"team_id": "9", "timer_id": "te1", "include_task_tags": True},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/team/9/time_entries/te1"
        assert call.kwargs["params"] == {"include_task_tags": "true"}
        assert result["time_entry"]["id"] == "te1"

    def test_update_time_entry(self):
        session = fake_session([_ok({"data": {"id": "te1"}})])
        _adapter_with(session).execute(
            "clickup.update_time_entry",
            {
                "team_id": "9",
                "timer_id": "te1",
                "start": 1,
                "end": 2,
                "task_id": "t1",
                "tags": [{"name": "dev", "tag_fg": "#fff", "tag_bg": "#000"}],
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {
            "start": 1,
            "end": 2,
            "tid": "t1",
            "tags": [{"name": "dev", "tag_fg": "#fff", "tag_bg": "#000"}],
            "tag_action": "replace",
        }

    def test_update_time_entry_requires_start_with_end(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.update_time_entry",
                {"team_id": "9", "timer_id": "te1", "start": 1},
                _oauth_credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_time_entry(self):
        session = fake_session([_ok({"data": {}})])
        result = _adapter_with(session).execute(
            "clickup.delete_time_entry",
            {"team_id": "9", "timer_id": "te1"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API_BASE}/team/9/time_entries/te1"
        assert result["deleted_timer_id"] == "te1"

    def test_history(self):
        session = fake_session([_ok({"data": [{"field": "duration"}]})])
        result = _adapter_with(session).execute(
            "clickup.get_time_entry_history",
            {"team_id": "9", "timer_id": "te1"},
            _oauth_credentials(),
        )
        assert (
            session.request.call_args.args[1]
            == f"{API_BASE}/team/9/time_entries/te1/history"
        )
        assert result["history"][0]["field"] == "duration"

    def test_running(self):
        session = fake_session([_ok({"data": {"id": "te2", "duration": "-1"}})])
        result = _adapter_with(session).execute(
            "clickup.get_running_time_entry",
            {"team_id": "9", "assignee": 42},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/team/9/time_entries/current"
        assert call.kwargs["params"] == {"assignee": "42"}
        assert result["time_entry"]["id"] == "te2"

    def test_start(self):
        session = fake_session([_ok({"data": {"id": "te3"}})])
        result = _adapter_with(session).execute(
            "clickup.start_time_entry",
            {"team_id": "9", "task_id": "t1", "billable": True},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/team/9/time_entries/start"
        assert call.kwargs["json"] == {"billable": True, "tid": "t1"}
        assert result["time_entry"]["id"] == "te3"

    def test_stop(self):
        session = fake_session([_ok({"data": {"id": "te3", "end": "2"}})])
        result = _adapter_with(session).execute(
            "clickup.stop_time_entry", {"team_id": "9"}, _oauth_credentials()
        )
        assert (
            session.request.call_args.args[1] == f"{API_BASE}/team/9/time_entries/stop"
        )
        assert result["time_entry"]["end"] == "2"

    def test_list_tags(self):
        session = fake_session([_ok({"data": [{"name": "dev"}]})])
        result = _adapter_with(session).execute(
            "clickup.list_time_entry_tags", {"team_id": "9"}, _oauth_credentials()
        )
        assert (
            session.request.call_args.args[1] == f"{API_BASE}/team/9/time_entries/tags"
        )
        assert result["tags"] == [{"name": "dev"}]

    @pytest.mark.parametrize(
        "capability,method",
        [
            ("clickup.add_time_entry_tags", "POST"),
            ("clickup.remove_time_entry_tags", "DELETE"),
        ],
    )
    def test_tag_mutations(self, capability, method):
        session = fake_session([_ok({})])
        result = _adapter_with(session).execute(
            capability,
            {"team_id": "9", "time_entry_ids": [1, "2"], "tags": [{"name": "dev"}]},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == method
        assert call.args[1] == f"{API_BASE}/team/9/time_entries/tags"
        assert call.kwargs["json"] == {
            "time_entry_ids": ["1", "2"],
            "tags": [{"name": "dev"}],
        }
        assert result["time_entry_ids"] == ["1", "2"]

    def test_rename_tag(self):
        session = fake_session([_ok({})])
        _adapter_with(session).execute(
            "clickup.rename_time_entry_tag",
            {
                "team_id": "9",
                "name": "dev",
                "new_name": "build",
                "tag_bg": "#000",
                "tag_fg": "#fff",
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.kwargs["json"]["new_name"] == "build"


class TestWorkspaceAdmin:
    def test_seats(self):
        session = fake_session([_ok({"members": {"total_member_seats": 5}})])
        result = _adapter_with(session).execute(
            "clickup.get_workspace_seats", {"team_id": "9"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/team/9/seats"
        assert result["seats"]["members"]["total_member_seats"] == 5

    def test_plan(self):
        session = fake_session([_ok({"plan_name": "Business", "plan_id": 3})])
        result = _adapter_with(session).execute(
            "clickup.get_workspace_plan", {"team_id": "9"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/team/9/plan"
        assert result["plan"]["plan_name"] == "Business"

    def test_custom_roles(self):
        session = fake_session([_ok({"custom_roles": [{"id": 1, "name": "PM"}]})])
        result = _adapter_with(session).execute(
            "clickup.list_custom_roles",
            {"team_id": "9", "include_members": True},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/team/9/customroles"
        assert call.kwargs["params"] == {"include_members": "true"}
        assert result["custom_roles"][0]["name"] == "PM"


class TestWorkspaceUsers:
    def test_invite(self):
        session = fake_session([_ok({"team": {"id": "9", "members": []}})])
        result = _adapter_with(session).execute(
            "clickup.invite_workspace_user",
            {"team_id": "9", "email": "a@example.com", "custom_role_id": "4"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/team/9/user"
        assert call.kwargs["json"] == {
            "email": "a@example.com",
            "admin": False,
            "custom_role_id": 4,
        }
        assert result["team"]["id"] == "9"

    def test_get(self):
        session = fake_session([_ok({"member": {"user": {"id": 42}}})])
        result = _adapter_with(session).execute(
            "clickup.get_workspace_user",
            {"team_id": "9", "user_id": 42},
            _oauth_credentials(),
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/team/9/user/42"
        assert result["member"]["user"]["id"] == 42

    def test_update(self):
        session = fake_session([_ok({"member": {"user": {"id": 42}}})])
        _adapter_with(session).execute(
            "clickup.update_workspace_user",
            {
                "team_id": "9",
                "user_id": 42,
                "username": "Ada",
                "admin": False,
                "custom_role_id": "3",
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {
            "username": "Ada",
            "admin": False,
            "custom_role_id": 3,
        }

    def test_update_requires_all_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.update_workspace_user",
                {"team_id": "9", "user_id": 42, "admin": True},
                _oauth_credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove(self):
        session = fake_session([_ok({})])
        result = _adapter_with(session).execute(
            "clickup.remove_workspace_user",
            {"team_id": "9", "user_id": 42},
            _oauth_credentials(),
        )
        assert session.request.call_args.args[0] == "DELETE"
        assert result["removed_user_id"] == "42"


class TestGuests:
    def test_invite(self):
        session = fake_session([_ok({"team": {"id": "9"}})])
        _adapter_with(session).execute(
            "clickup.invite_guest",
            {"team_id": "9", "email": "g@example.com", "can_edit_tags": True},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/team/9/guest"
        assert call.kwargs["json"] == {"email": "g@example.com", "can_edit_tags": True}

    def test_get(self):
        session = fake_session([_ok({"guest": {"user": {"id": 7}}})])
        result = _adapter_with(session).execute(
            "clickup.get_guest", {"team_id": "9", "guest_id": 7}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{API_BASE}/team/9/guest/7"
        assert result["guest"]["user"]["id"] == 7

    def test_update(self):
        session = fake_session([_ok({"guest": {"user": {"id": 7}}})])
        _adapter_with(session).execute(
            "clickup.update_guest",
            {"team_id": "9", "guest_id": 7, "can_create_views": False},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {"can_create_views": False}

    def test_remove(self):
        session = fake_session([_ok({})])
        result = _adapter_with(session).execute(
            "clickup.remove_guest",
            {"team_id": "9", "guest_id": 7},
            _oauth_credentials(),
        )
        assert session.request.call_args.args[0] == "DELETE"
        assert result["removed_guest_id"] == "7"

    @pytest.mark.parametrize(
        "capability,id_param,kind",
        [
            ("clickup.add_guest_to_task", "task_id", "task"),
            ("clickup.add_guest_to_list", "list_id", "list"),
            ("clickup.add_guest_to_folder", "folder_id", "folder"),
        ],
    )
    def test_share(self, capability, id_param, kind):
        session = fake_session([_ok({"guest": {"user": {"id": 7}}})])
        result = _adapter_with(session).execute(
            capability,
            {id_param: "x1", "guest_id": 7, "permission_level": "comment"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/{kind}/x1/guest/7"
        assert call.kwargs["json"] == {"permission_level": "comment"}
        assert result["guest"]["user"]["id"] == 7

    def test_task_accepts_create_permission(self):
        session = fake_session([_ok({"guest": {"user": {"id": 7}}})])
        _adapter_with(session).execute(
            "clickup.add_guest_to_task",
            {"task_id": "t1", "guest_id": 7, "permission_level": "create"},
            _oauth_credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {
            "permission_level": "create"
        }

    def test_rejects_unknown_permission(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.add_guest_to_list",
                {"list_id": "l1", "guest_id": 7, "permission_level": "owner"},
                _oauth_credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_does_not_send_username(self):
        session = fake_session([_ok({"guest": {}})])
        _adapter_with(session).execute(
            "clickup.update_guest",
            {"team_id": "9", "guest_id": 7, "username": "x", "can_edit_tags": True},
            _oauth_credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {"can_edit_tags": True}

    @pytest.mark.parametrize(
        "capability,id_param,kind",
        [
            ("clickup.remove_guest_from_task", "task_id", "task"),
            ("clickup.remove_guest_from_list", "list_id", "list"),
            ("clickup.remove_guest_from_folder", "folder_id", "folder"),
        ],
    )
    def test_unshare(self, capability, id_param, kind):
        session = fake_session([_ok({})])
        result = _adapter_with(session).execute(
            capability, {id_param: "x1", "guest_id": 7}, _oauth_credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{API_BASE}/{kind}/x1/guest/7"
        assert result == {id_param: "x1", "guest_id": "7"}


class TestNumericInputs:
    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "clickup.update_view",
                {"view_id": "v", "parent_id": "p", "parent_type": "list"},
            ),
            ("clickup.move_folder", {"folder_id": "f1", "position": "top"}),
            (
                "clickup.invite_workspace_user",
                {"team_id": "9", "email": "a@example.com", "custom_role_id": "x"},
            ),
            ("clickup.query_audit_logs", {"team_id": "9", "start_time": "today"}),
            ("clickup.query_audit_logs", {"team_id": "9", "page_timestamp": "x"}),
            ("clickup.list_chat_channels", {"team_id": "9", "with_message_since": "x"}),
            (
                "clickup.get_doc_page_listing",
                {"team_id": "9", "doc_id": "d1", "max_page_depth": "deep"},
            ),
            (
                "clickup.update_object_access",
                {
                    "team_id": "9",
                    "object_type": "task",
                    "object_id": "t1",
                    "entries": [
                        {"kind": "user", "id": "1", "permission_level": "edit"}
                    ],
                },
            ),
            ("clickup.list_tasks", {"list_id": "l1", "page": "first"}),
        ],
    )
    def test_non_numeric_value_is_bad_request(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _oauth_credentials())
        assert exc.value.code == BAD_REQUEST


class TestUserGroups:
    def test_list(self):
        session = fake_session([_ok({"groups": [{"id": "g1"}]})])
        result = _adapter_with(session).execute(
            "clickup.list_user_groups",
            {"team_id": "9", "group_ids": ["g1", "g2"]},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/group"
        assert call.kwargs["params"] == {"team_id": "9", "group_ids": ["g1", "g2"]}
        assert result["groups"][0]["id"] == "g1"

    def test_create(self):
        session = fake_session([_ok({"id": "g1", "name": "Eng"})])
        result = _adapter_with(session).execute(
            "clickup.create_user_group",
            {"team_id": "9", "name": "Eng", "members": ["1", 2]},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/team/9/group"
        assert call.kwargs["json"] == {"name": "Eng", "members": [1, 2]}
        assert result["group"]["id"] == "g1"

    def test_update(self):
        session = fake_session([_ok({"id": "g1"})])
        _adapter_with(session).execute(
            "clickup.update_user_group",
            {"group_id": "g1", "add_members": [1], "remove_members": [2]},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{API_BASE}/group/g1"
        assert call.kwargs["json"] == {"members": {"add": [1], "rem": [2]}}

    def test_delete(self):
        session = fake_session([_ok({})])
        result = _adapter_with(session).execute(
            "clickup.delete_user_group", {"group_id": "g1"}, _oauth_credentials()
        )
        assert session.request.call_args.args[0] == "DELETE"
        assert result["deleted_group_id"] == "g1"


class TestWebhookUpdate:
    def test_update_scrubs_secret(self):
        session = fake_session(
            [
                _ok(
                    {
                        "id": "w1",
                        "webhook": {"id": "w1", "status": "active", "secret": "S3"},
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            "clickup.update_webhook",
            {"webhook_id": "w1", "status": "active", "events": ["taskCreated"]},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{API_BASE}/webhook/w1"
        assert call.kwargs["json"] == {"events": ["taskCreated"], "status": "active"}
        assert result["webhook"] == {"id": "w1", "status": "active"}

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.update_webhook", {"webhook_id": "w1"}, _oauth_credentials()
            )
        assert exc.value.code == BAD_REQUEST


_UNDESCRIBED_PARAMS_ALLOWED = frozenset(
    {
        "clickup.get_authorized_user",
        "clickup.list_workspaces",
        "clickup.list_workspace_members",
        "clickup.list_spaces",
        "clickup.create_space",
        "clickup.update_space",
        "clickup.delete_space",
        "clickup.list_folders",
        "clickup.create_folder",
        "clickup.update_folder",
        "clickup.delete_folder",
        "clickup.list_lists",
        "clickup.create_list",
        "clickup.create_folderless_list",
        "clickup.update_list",
        "clickup.delete_list",
        "clickup.list_tasks",
        "clickup.list_filtered_team_tasks",
        "clickup.get_task",
        "clickup.create_task",
        "clickup.update_task",
        "clickup.delete_task",
        "clickup.add_assignee",
        "clickup.remove_assignee",
        "clickup.add_watcher",
        "clickup.remove_watcher",
        "clickup.add_dependency",
        "clickup.delete_dependency",
        "clickup.add_task_link",
        "clickup.delete_task_link",
        "clickup.add_tag_to_task",
        "clickup.remove_tag_from_task",
        "clickup.list_comments",
        "clickup.add_comment",
        "clickup.update_comment",
        "clickup.delete_comment",
        "clickup.list_list_comments",
        "clickup.add_list_comment",
        "clickup.list_checklists",
        "clickup.create_checklist",
        "clickup.update_checklist",
        "clickup.delete_checklist",
        "clickup.create_checklist_item",
        "clickup.update_checklist_item",
        "clickup.delete_checklist_item",
        "clickup.list_accessible_custom_fields",
        "clickup.set_custom_field_value",
        "clickup.remove_custom_field_value",
        "clickup.create_attachment",
        "clickup.list_space_tags",
        "clickup.create_space_tag",
        "clickup.edit_space_tag",
        "clickup.delete_space_tag",
        "clickup.list_time_entries",
        "clickup.create_time_entry",
        "clickup.list_goals",
        "clickup.create_goal",
        "clickup.list_views",
        "clickup.list_webhooks",
        "clickup.create_webhook",
        "clickup.delete_webhook",
    }
)


class TestCapabilityDeclarations:
    def _caps(self):
        return CAPABILITIES

    def test_ids_unique_and_handled(self):
        caps = self._caps()
        ids = [c["capability_id"] for c in caps]
        assert len(ids) == len(set(ids))
        adapter = _adapter_with(fake_session([]))
        for cid in ids:
            try:
                adapter.execute(cid, {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message

    def test_every_capability_in_scope_option(self):
        caps = self._caps()
        option = caps[0]["scope_options"][0]
        assert set(option["capabilities"]) == {c["capability_id"] for c in caps}

    def test_new_params_are_described(self):
        for cap in self._caps():
            if cap["capability_id"] in _UNDESCRIBED_PARAMS_ALLOWED:
                continue
            for name, prop in cap["parameter_schema"]["properties"].items():
                desc = prop.get("description", "")
                assert desc, f"{cap['capability_id']}.{name} has no description"
                assert len(desc) <= 100, f"{cap['capability_id']}.{name} too long"
                assert "—" not in desc and "–" not in desc

    def test_mutations_marked_destructive(self):
        prefixes = (
            "create_",
            "update_",
            "delete_",
            "add_",
            "remove_",
            "set_",
            "edit_",
            "move_",
            "merge_",
            "invite_",
            "start_",
            "stop_",
            "rename_",
            "upload_",
            "send_",
            "replace_",
        )
        for cap in self._caps():
            verb = cap["capability_id"].split(".", 1)[1]
            if verb.startswith(prefixes):
                assert cap.get("destructive") is True, cap["capability_id"]


class TestWebhookList:
    def test_list_scrubs_secret(self):
        session = fake_session(
            [_ok({"webhooks": [{"id": "w1", "endpoint": "https://x", "secret": "S"}]})]
        )
        result = _adapter_with(session).execute(
            "clickup.list_webhooks", {"team_id": "9"}, _oauth_credentials()
        )
        assert result["webhooks"] == [{"id": "w1", "endpoint": "https://x"}]


V3 = "https://api.clickup.com/api/v3/workspaces/9"


def _no_content() -> FakeResponse:
    return FakeResponse(204)


class TestV3Tasks:
    def test_move_task_home_list(self):
        session = fake_session([_ok({"data": {"task_id": "t1", "new_list_id": "l2"}})])
        result = _adapter_with(session).execute(
            "clickup.move_task_home_list",
            {
                "team_id": "9",
                "task_id": "t1",
                "list_id": "l2",
                "move_custom_fields": True,
                "status_mappings": [
                    {"source_status_id": "s1", "destination_status_id": "s2"}
                ],
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{V3}/tasks/t1/home_list/l2"
        assert call.kwargs["json"] == {
            "move_custom_fields": True,
            "status_mappings": [
                {"source_status_id": "s1", "destination_status_id": "s2"}
            ],
        }
        assert result["moved"] == {"task_id": "t1", "new_list_id": "l2"}

    def test_move_task_escapes_path(self):
        session = fake_session([_ok({"data": {}})])
        _adapter_with(session).execute(
            "clickup.move_task_home_list",
            {"team_id": "9", "task_id": "a/b", "list_id": "l2"},
            _oauth_credentials(),
        )
        assert session.request.call_args.args[1] == f"{V3}/tasks/a%2Fb/home_list/l2"

    def test_rejects_dot_segment(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.move_task_home_list",
                {"team_id": "9", "task_id": "..", "list_id": "l2"},
                _oauth_credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_time_estimates(self):
        session = fake_session(
            [_ok({"data": {"total_time_estimate": 60000, "updated_estimates": {}}})]
        )
        result = _adapter_with(session).execute(
            "clickup.update_time_estimates_by_user",
            {
                "team_id": "9",
                "task_id": "t1",
                "estimates": [
                    {"assignee": "42", "time": 60000},
                    {"assignee": "unassigned", "time": 0},
                ],
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{V3}/tasks/t1/time_estimates_by_user"
        assert call.kwargs["json"] == [
            {"assignee": 42, "time": 60000},
            {"assignee": "unassigned", "time": 0},
        ]
        assert result["time_estimates"]["total_time_estimate"] == 60000

    def test_time_estimates_reject_more_than_ten(self):
        adapter = _adapter_with(fake_session([]))
        estimates = [{"assignee": i, "time": 1000} for i in range(11)]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.replace_time_estimates_by_user",
                {"team_id": "9", "task_id": "t1", "estimates": estimates},
                _oauth_credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_time_estimates_rejects_empty(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.update_time_estimates_by_user",
                {"team_id": "9", "task_id": "t1", "estimates": []},
                _oauth_credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_time_estimate_rejects_negative(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "clickup.update_time_estimates_by_user",
                {
                    "team_id": "9",
                    "task_id": "t1",
                    "estimates": [{"assignee": 1, "time": -5}],
                },
                _oauth_credentials(),
            )

    def test_replace_time_estimates_allows_empty(self):
        session = fake_session([_ok({"data": {"total_time_estimate": 0}})])
        _adapter_with(session).execute(
            "clickup.replace_time_estimates_by_user",
            {"team_id": "9", "task_id": "t1", "estimates": []},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == []


class TestV3Access:
    def test_update_object_access(self):
        session = fake_session([_ok({})])
        result = _adapter_with(session).execute(
            "clickup.update_object_access",
            {
                "team_id": "9",
                "object_type": "list",
                "object_id": "l1",
                "private": True,
                "entries": [{"kind": "user", "id": 42, "permission_level": 4}],
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{V3}/list/l1/acls"
        assert call.kwargs["json"] == {
            "private": True,
            "entries": [{"kind": "user", "id": "42", "permission_level": 4}],
        }
        assert result["object_type"] == "list"

    def test_rejects_unknown_object_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.update_object_access",
                {"team_id": "9", "object_type": "banWorkspace", "object_id": "x"},
                _oauth_credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_bad_permission_level(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "clickup.update_object_access",
                {
                    "team_id": "9",
                    "object_type": "task",
                    "object_id": "t1",
                    "entries": [{"kind": "user", "id": "1", "permission_level": 2}],
                },
                _oauth_credentials(),
            )

    def test_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "clickup.update_object_access",
                {"team_id": "9", "object_type": "task", "object_id": "t1"},
                _oauth_credentials(),
            )


class TestV3Attachments:
    def test_list_task_attachments(self):
        session = fake_session(
            [_ok({"data": [{"id": "a1", "title": "x.png"}], "next_cursor": "c2"})]
        )
        result = _adapter_with(session).execute(
            "clickup.list_attachments",
            {"team_id": "9", "entity_id": "t1", "cursor": "c1", "limit": 500},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{V3}/attachments/t1/attachments"
        assert call.kwargs["params"] == {"cursor": "c1", "limit": "100"}
        assert result == {
            "attachments": [{"id": "a1", "title": "x.png"}],
            "next_cursor": "c2",
        }

    def test_list_custom_field_attachments(self):
        session = fake_session([_ok({"data": [], "next_cursor": None})])
        _adapter_with(session).execute(
            "clickup.list_attachments",
            {"team_id": "9", "entity_type": "custom_field", "entity_id": "f1"},
            _oauth_credentials(),
        )
        assert session.request.call_args.args[1] == f"{V3}/custom_fields/f1/attachments"

    def test_upload_attachment_multipart(self):
        session = fake_session([_ok({"id": "a1", "title": "hi.txt"})])
        result = _adapter_with(session).execute(
            "clickup.upload_attachment",
            {
                "team_id": "9",
                "entity_id": "t1",
                "filename": "hi.txt",
                "content_base64": "aGVsbG8=",
                "content_type": "text/plain",
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{V3}/attachments/t1/attachments"
        assert call.kwargs["files"] == {
            "attachment": ("hi.txt", b"hello", "text/plain")
        }
        assert call.kwargs["data"] == {"filename": "hi.txt"}
        assert "Content-Type" not in call.kwargs["headers"]
        assert result["attachment"]["id"] == "a1"

    def test_upload_rejects_bad_base64(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.upload_attachment",
                {
                    "team_id": "9",
                    "entity_id": "t1",
                    "filename": "x",
                    "content_base64": "not base64!",
                },
                _oauth_credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_unknown_entity_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "clickup.list_attachments",
                {"team_id": "9", "entity_type": "doc", "entity_id": "x"},
                _oauth_credentials(),
            )


class TestV3AuditLogs:
    def test_query(self):
        session = fake_session([_ok({"data": [{"eventType": "USER_LOGIN"}]})])
        result = _adapter_with(session).execute(
            "clickup.query_audit_logs",
            {
                "team_id": "9",
                "applicability": "auth-and-security",
                "user_ids": [42],
                "event_type": "USER_LOGIN",
                "start_time": 1000,
                "page_rows": 50,
                "page_direction": "before",
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{V3}/auditlogs"
        assert call.kwargs["json"] == {
            "applicability": "auth-and-security",
            "filter": {"userId": ["42"], "eventType": "USER_LOGIN", "startTime": 1000},
            "pagination": {"pageRows": 50, "pageDirection": "before"},
        }
        assert result["audit_logs"]["data"][0]["eventType"] == "USER_LOGIN"


class TestV3ChatChannels:
    def test_list(self):
        session = fake_session(
            [_ok({"data": [{"id": "c1", "name": "general"}], "next_cursor": "n"})]
        )
        result = _adapter_with(session).execute(
            "clickup.list_chat_channels",
            {
                "team_id": "9",
                "is_follower": True,
                "channel_types": ["CHANNEL", "DM"],
                "limit": 20,
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{V3}/chat/channels"
        assert call.kwargs["params"] == {
            "limit": "20",
            "is_follower": "true",
            "channel_types": ["CHANNEL", "DM"],
        }
        assert result == {
            "channels": [{"id": "c1", "name": "general"}],
            "next_cursor": "n",
        }

    def test_create(self):
        session = fake_session([_ok({"data": {"id": "c1"}})])
        result = _adapter_with(session).execute(
            "clickup.create_chat_channel",
            {"team_id": "9", "name": "eng", "visibility": "PRIVATE", "user_ids": [1]},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{V3}/chat/channels"
        assert call.kwargs["json"] == {
            "name": "eng",
            "visibility": "PRIVATE",
            "user_ids": ["1"],
        }
        assert result["channel"]["id"] == "c1"

    def test_create_location(self):
        session = fake_session([_ok({"data": {"id": "c2"}})])
        _adapter_with(session).execute(
            "clickup.create_location_chat_channel",
            {"team_id": "9", "location_type": "list", "location_id": "l1"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{V3}/chat/channels/location"
        assert call.kwargs["json"] == {"location": {"id": "l1", "type": "list"}}

    def test_create_location_rejects_bad_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "clickup.create_location_chat_channel",
                {"team_id": "9", "location_type": "task", "location_id": "t1"},
                _oauth_credentials(),
            )

    def test_create_direct_message(self):
        session = fake_session([_ok({"data": {"id": "dm1", "type": "DM"}})])
        result = _adapter_with(session).execute(
            "clickup.create_direct_message",
            {"team_id": "9", "user_ids": [7]},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{V3}/chat/channels/direct_message"
        assert call.kwargs["json"] == {"user_ids": ["7"]}
        assert result["channel"]["id"] == "dm1"

    def test_direct_message_limit(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "clickup.create_direct_message",
                {"team_id": "9", "user_ids": list(range(16))},
                _oauth_credentials(),
            )

    def test_get(self):
        session = fake_session([_ok({"data": {"id": "c1"}})])
        result = _adapter_with(session).execute(
            "clickup.get_chat_channel",
            {"team_id": "9", "channel_id": "c1", "description_format": "text/plain"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{V3}/chat/channels/c1"
        assert call.kwargs["params"] == {"description_format": "text/plain"}
        assert result["channel"]["id"] == "c1"

    def test_update(self):
        session = fake_session([_ok({"data": {"id": "c1", "name": "new"}})])
        result = _adapter_with(session).execute(
            "clickup.update_chat_channel",
            {
                "team_id": "9",
                "channel_id": "c1",
                "name": "new",
                "location_type": "space",
                "location_id": "s1",
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {
            "name": "new",
            "location": {"id": "s1", "type": "space"},
        }
        assert result["channel"]["name"] == "new"

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "clickup.update_chat_channel",
                {"team_id": "9", "channel_id": "c1"},
                _oauth_credentials(),
            )

    def test_delete(self):
        session = fake_session([_no_content()])
        result = _adapter_with(session).execute(
            "clickup.delete_chat_channel",
            {"team_id": "9", "channel_id": "c1"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args == ("DELETE", f"{V3}/chat/channels/c1")
        assert result == {"deleted_channel_id": "c1"}

    @pytest.mark.parametrize(
        "cap,kind",
        [
            ("clickup.list_chat_channel_followers", "followers"),
            ("clickup.list_chat_channel_members", "members"),
        ],
    )
    def test_channel_users(self, cap, kind):
        session = fake_session([_ok({"data": [{"id": "1"}], "next_cursor": None})])
        result = _adapter_with(session).execute(
            cap, {"team_id": "9", "channel_id": "c1"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{V3}/chat/channels/c1/{kind}"
        assert result[kind] == [{"id": "1"}]


class TestV3ChatMessages:
    def test_list(self):
        session = fake_session([_ok({"data": [{"id": "m1"}], "next_cursor": "n"})])
        result = _adapter_with(session).execute(
            "clickup.list_chat_messages",
            {"team_id": "9", "channel_id": "c1", "content_format": "text/plain"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{V3}/chat/channels/c1/messages"
        assert call.kwargs["params"] == {"content_format": "text/plain"}
        assert result == {"messages": [{"id": "m1"}], "next_cursor": "n"}

    def test_send_message(self):
        session = fake_session([_ok({"id": "m1", "content": "hi"})])
        result = _adapter_with(session).execute(
            "clickup.send_chat_message",
            {"team_id": "9", "channel_id": "c1", "content": "hi", "followers": [5]},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{V3}/chat/channels/c1/messages"
        assert call.kwargs["json"] == {
            "type": "message",
            "content": "hi",
            "followers": ["5"],
        }
        assert result["message"]["id"] == "m1"

    def test_send_post_requires_title_and_subtype(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "clickup.send_chat_message",
                {"team_id": "9", "channel_id": "c1", "content": "x", "type": "post"},
                _oauth_credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_send_post(self):
        session = fake_session([_ok({"id": "m2"})])
        _adapter_with(session).execute(
            "clickup.send_chat_message",
            {
                "team_id": "9",
                "channel_id": "c1",
                "content": "body",
                "type": "post",
                "post_title": "News",
                "post_subtype_id": "st1",
            },
            _oauth_credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["post_data"] == {"title": "News", "subtype": {"id": "st1"}}

    def test_update_message(self):
        session = fake_session([_ok({"id": "m1", "resolved": True})])
        result = _adapter_with(session).execute(
            "clickup.update_chat_message",
            {"team_id": "9", "message_id": "m1", "resolved": True},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1] == f"{V3}/chat/messages/m1"
        assert call.kwargs["json"] == {"resolved": True}
        assert result["message"]["resolved"] is True

    def test_update_message_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "clickup.update_chat_message",
                {"team_id": "9", "message_id": "m1"},
                _oauth_credentials(),
            )

    def test_delete_message(self):
        session = fake_session([_no_content()])
        result = _adapter_with(session).execute(
            "clickup.delete_chat_message",
            {"team_id": "9", "message_id": "m1"},
            _oauth_credentials(),
        )
        assert session.request.call_args.args == ("DELETE", f"{V3}/chat/messages/m1")
        assert result == {"deleted_message_id": "m1"}

    @pytest.mark.parametrize(
        "cap,path,key",
        [
            ("clickup.list_chat_message_reactions", "reactions", "reactions"),
            ("clickup.list_chat_message_replies", "replies", "replies"),
            ("clickup.list_chat_message_tagged_users", "tagged_users", "users"),
        ],
    )
    def test_message_listings(self, cap, path, key):
        session = fake_session([_ok({"data": [{"id": "x"}], "next_cursor": "n"})])
        result = _adapter_with(session).execute(
            cap, {"team_id": "9", "message_id": "m1", "limit": 0}, _oauth_credentials()
        )
        call = session.request.call_args
        assert call.args[1] == f"{V3}/chat/messages/m1/{path}"
        assert call.kwargs["params"] == {"limit": "1"}
        assert result == {key: [{"id": "x"}], "next_cursor": "n"}

    def test_add_reaction(self):
        session = fake_session([_ok({"reaction": "thumbsup", "user_id": "1"})])
        result = _adapter_with(session).execute(
            "clickup.add_chat_message_reaction",
            {"team_id": "9", "message_id": "m1", "reaction": "ThumbsUp"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{V3}/chat/messages/m1/reactions"
        assert call.kwargs["json"] == {"reaction": "thumbsup"}
        assert result["reaction"]["reaction"] == "thumbsup"

    def test_delete_reaction(self):
        session = fake_session([_no_content()])
        result = _adapter_with(session).execute(
            "clickup.delete_chat_message_reaction",
            {"team_id": "9", "message_id": "m1", "reaction": "tada"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args == ("DELETE", f"{V3}/chat/messages/m1/reactions/tada")
        assert result == {"message_id": "m1", "deleted_reaction": "tada"}

    def test_send_reply(self):
        session = fake_session([_ok({"id": "r1", "parent_message": "m1"})])
        result = _adapter_with(session).execute(
            "clickup.send_chat_reply",
            {"team_id": "9", "message_id": "m1", "content": "ok"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{V3}/chat/messages/m1/replies"
        assert call.kwargs["json"] == {"type": "message", "content": "ok"}
        assert result["message"]["id"] == "r1"

    def test_list_post_subtypes(self):
        session = fake_session([_ok({"data": [{"id": "st1", "name": "Idea"}]})])
        result = _adapter_with(session).execute(
            "clickup.list_post_subtypes", {"team_id": "9"}, _oauth_credentials()
        )
        call = session.request.call_args
        assert call.args[1] == f"{V3}/comments/types/post/subtypes"
        assert result["subtypes"] == [{"id": "st1", "name": "Idea"}]


class TestV3Docs:
    def test_search(self):
        session = fake_session(
            [_ok({"docs": [{"id": "d1", "name": "Spec"}], "next_cursor": "n"})]
        )
        result = _adapter_with(session).execute(
            "clickup.search_docs",
            {"team_id": "9", "parent_type": "SPACE", "parent_id": "s1", "limit": 5},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{V3}/docs"
        assert call.kwargs["params"] == {
            "limit": "10",
            "parent_id": "s1",
            "parent_type": "SPACE",
        }
        assert result == {"docs": [{"id": "d1", "name": "Spec"}], "next_cursor": "n"}

    def test_create(self):
        session = fake_session([_ok({"id": "d1"})])
        result = _adapter_with(session).execute(
            "clickup.create_doc",
            {
                "team_id": "9",
                "name": "Spec",
                "parent_id": "s1",
                "parent_type": "space",
                "visibility": "PRIVATE",
                "create_page": False,
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{V3}/docs"
        assert call.kwargs["json"] == {
            "name": "Spec",
            "parent": {"id": "s1", "type": 4},
            "visibility": "PRIVATE",
            "create_page": False,
        }
        assert result["doc"]["id"] == "d1"

    def test_create_requires_parent_type_with_parent(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "clickup.create_doc",
                {"team_id": "9", "name": "x", "parent_id": "s1"},
                _oauth_credentials(),
            )

    def test_get(self):
        session = fake_session([_ok({"id": "d1"})])
        result = _adapter_with(session).execute(
            "clickup.get_doc", {"team_id": "9", "doc_id": "d1"}, _oauth_credentials()
        )
        assert session.request.call_args.args[1] == f"{V3}/docs/d1"
        assert result["doc"]["id"] == "d1"

    def test_page_listing(self):
        session = fake_session([_ok([{"id": "p1", "name": "Intro", "pages": []}])])
        result = _adapter_with(session).execute(
            "clickup.get_doc_page_listing",
            {"team_id": "9", "doc_id": "d1", "max_page_depth": 1},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{V3}/docs/d1/page_listing"
        assert call.kwargs["params"] == {"max_page_depth": "1"}
        assert result["pages"][0]["id"] == "p1"

    def test_list_pages(self):
        session = fake_session([_ok([{"id": "p1", "content": "# Hi"}])])
        result = _adapter_with(session).execute(
            "clickup.list_doc_pages",
            {"team_id": "9", "doc_id": "d1", "content_format": "text/md"},
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{V3}/docs/d1/pages"
        assert call.kwargs["params"] == {"content_format": "text/md"}
        assert result["pages"][0]["content"] == "# Hi"

    def test_create_page(self):
        session = fake_session([_ok({"id": "p2"})])
        result = _adapter_with(session).execute(
            "clickup.create_doc_page",
            {
                "team_id": "9",
                "doc_id": "d1",
                "name": "Child",
                "parent_page_id": "p1",
                "content": "text",
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{V3}/docs/d1/pages"
        assert call.kwargs["json"] == {
            "name": "Child",
            "parent_page_id": "p1",
            "content": "text",
        }
        assert result["page"]["id"] == "p2"

    def test_get_page(self):
        session = fake_session([_ok({"id": "p1"})])
        result = _adapter_with(session).execute(
            "clickup.get_doc_page",
            {"team_id": "9", "doc_id": "d1", "page_id": "p1"},
            _oauth_credentials(),
        )
        assert session.request.call_args.args[1] == f"{V3}/docs/d1/pages/p1"
        assert result["page"]["id"] == "p1"

    def test_update_page(self):
        session = fake_session([_no_content()])
        result = _adapter_with(session).execute(
            "clickup.update_doc_page",
            {
                "team_id": "9",
                "doc_id": "d1",
                "page_id": "p1",
                "content": "more",
                "content_edit_mode": "append",
            },
            _oauth_credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{V3}/docs/d1/pages/p1"
        assert call.kwargs["json"] == {"content": "more", "content_edit_mode": "append"}
        assert result == {"doc_id": "d1", "page_id": "p1", "page": {}}

    def test_update_page_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "clickup.update_doc_page",
                {"team_id": "9", "doc_id": "d1", "page_id": "p1"},
                _oauth_credentials(),
            )
