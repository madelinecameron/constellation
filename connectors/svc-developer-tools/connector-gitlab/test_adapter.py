"""Tests for the GitLab adapter."""

import pytest

from adapter import GitLabAdapter
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
)
from constellation_connector.testing import FakeResponse, fake_session


CREDS = {"access_token": "glpat-test"}


def _adapter(session) -> GitLabAdapter:
    a = GitLabAdapter(session=session)
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


# --- Projects ---


class TestProjects:
    def test_list_projects(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": 1,
                            "name": "demo",
                            "path_with_namespace": "alice/demo",
                            "namespace": {"full_path": "alice"},
                            "visibility": "private",
                            "default_branch": "main",
                            "star_count": 0,
                        }
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.list_projects",
            {"membership": True, "visibility": "private", "per_page": 50},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["membership"] == "true"
        assert kwargs["params"]["visibility"] == "private"
        assert kwargs["params"]["per_page"] == 50
        assert result["projects"][0]["path_with_namespace"] == "alice/demo"

    def test_get_project_by_path_encodes(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": 1,
                        "name": "demo",
                        "path_with_namespace": "alice/demo",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        adapter.execute("gitlab.get_project", {"project_id": "alice/demo"}, CREDS)
        args = session.request.call_args.args
        assert "/projects/alice%2Fdemo" in args[1]

    def test_get_project_numeric(self):
        session = fake_session([FakeResponse(200, json_body={"id": 7, "name": "demo"})])
        adapter = _adapter(session)
        adapter.execute("gitlab.get_project", {"project_id": 7}, CREDS)
        args = session.request.call_args.args
        assert "/projects/7" in args[1]

    def test_missing_project_id(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gitlab.get_project", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Files ---


class TestFiles:
    def test_get_file_contents(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "file_name": "README.md",
                        "file_path": "README.md",
                        "size": 100,
                        "encoding": "base64",
                        "content": "SGVsbG8=",
                        "ref": "main",
                        "blob_id": "b1",
                        "last_commit_id": "c1",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.get_file_contents",
            {"project_id": 1, "file_path": "src/main.py", "ref": "main"},
            CREDS,
        )
        args = session.request.call_args.args
        kwargs = session.request.call_args.kwargs
        assert "/repository/files/src%2Fmain.py" in args[1]
        assert kwargs["params"] == {"ref": "main"}
        assert result["content"] == "SGVsbG8="

    def test_get_file_contents_missing_ref(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gitlab.get_file_contents",
                {"project_id": 1, "file_path": "x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Merge requests ---


class TestMergeRequests:
    def test_list_merge_requests(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "iid": 1,
                            "title": "Add tests",
                            "state": "opened",
                            "author": {"username": "alice"},
                            "source_branch": "feat/test",
                            "target_branch": "main",
                            "draft": False,
                            "merge_status": "can_be_merged",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.list_merge_requests",
            {"project_id": 1, "state": "opened"},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["state"] == "opened"
        assert result["merge_requests"][0]["iid"] == 1
        assert result["merge_requests"][0]["target_branch"] == "main"

    def test_get_merge_request_includes_description(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "iid": 5,
                        "title": "fix",
                        "state": "opened",
                        "author": {"username": "alice"},
                        "source_branch": "fix",
                        "target_branch": "main",
                        "description": "Fixes issue.",
                        "labels": ["bug"],
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.get_merge_request",
            {"project_id": 1, "iid": 5},
            CREDS,
        )
        assert result["merge_request"]["description"] == "Fixes issue."
        assert result["merge_request"]["labels"] == ["bug"]

    def test_create_mr_note(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"id": 99, "author": {"username": "bot"}, "body": "lgtm"},
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.create_merge_request_note",
            {"project_id": 1, "iid": 5, "body": "lgtm"},
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[0] == "POST"
        assert kwargs["json"] == {"body": "lgtm"}
        assert result["note"]["id"] == 99


# --- Issues ---


class TestIssues:
    def test_list_issues_joins_labels_array(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter(session)
        adapter.execute(
            "gitlab.list_issues",
            {"project_id": 1, "labels": ["bug", "p1"]},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["labels"] == "bug,p1"

    def test_create_issue(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "iid": 11,
                        "title": "New",
                        "state": "opened",
                        "author": {"username": "alice"},
                        "labels": ["bug"],
                        "assignees": [],
                        "description": "details",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.create_issue",
            {
                "project_id": 1,
                "title": "New",
                "description": "details",
                "labels": ["bug"],
            },
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["json"]["title"] == "New"
        assert kwargs["json"]["labels"] == "bug"
        assert result["issue"]["iid"] == 11

    def test_create_issue_missing_title(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gitlab.create_issue", {"project_id": 1}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- User ---


class TestUser:
    def test_get_current_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": 1,
                        "username": "alice",
                        "name": "Alice",
                        "email": "a@x.com",
                        "state": "active",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute("gitlab.get_current_user", {}, CREDS)
        assert result["user"]["username"] == "alice"
        assert result["user"]["state"] == "active"

    def test_custom_base_url_from_credentials(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 1, "username": "a"})]
        )
        adapter = _adapter(session)
        adapter.execute(
            "gitlab.get_current_user",
            {},
            {"access_token": "t", "base_url": "https://gitlab.example.com"},
        )
        args = session.request.call_args.args
        assert args[1].startswith("https://gitlab.example.com/api/v4/")


# --- Error mapping ---


class TestErrors:
    def test_unknown_capability(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gitlab.nope", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_token(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gitlab.list_projects", {}, {})
        assert exc.value.code == INVALID_TOKEN

    def test_401(self):
        session = fake_session(
            [FakeResponse(401, json_body={"message": "401 Unauthorized"})]
        )
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gitlab.list_projects", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_429(self):
        session = fake_session([FakeResponse(429)] * 4)
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gitlab.list_projects", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_404(self):
        session = fake_session([FakeResponse(404, json_body={"message": "Not Found"})])
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gitlab.get_project", {"project_id": 999}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_500_retryable(self):
        session = fake_session([FakeResponse(500)] * 4)
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gitlab.list_projects", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True


# --- Files (write) ---


class TestFilesWrite:
    def test_create_or_update_file(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"file_path": "src/x.py", "branch": "main"},
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.create_or_update_file",
            {
                "project_id": 1,
                "file_path": "src/x.py",
                "branch": "main",
                "content": "print('hi')",
                "commit_message": "add x",
            },
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[0] == "PUT"
        assert "/repository/files/src%2Fx.py" in args[1]
        assert kwargs["json"]["branch"] == "main"
        assert kwargs["json"]["commit_message"] == "add x"
        assert result["file_path"] == "src/x.py"

    def test_create_or_update_file_missing_branch(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gitlab.create_or_update_file",
                {
                    "project_id": 1,
                    "file_path": "x",
                    "content": "y",
                    "commit_message": "z",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_file(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.delete_file",
            {
                "project_id": 1,
                "file_path": "old.py",
                "branch": "main",
                "commit_message": "rm",
            },
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[0] == "DELETE"
        assert "/repository/files/old.py" in args[1]
        assert result["deleted"] is True


# --- Merge request actions ---


class TestMergeRequestActions:
    def test_get_merge_request_changes(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "iid": 5,
                        "title": "fix",
                        "state": "opened",
                        "changes": [{"old_path": "a", "new_path": "a", "diff": "@@"}],
                        "changes_count": "1",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.get_merge_request_changes",
            {"project_id": 1, "iid": 5, "access_raw_diffs": True},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["access_raw_diffs"] == "true"
        assert result["merge_request"]["changes"][0]["new_path"] == "a"

    def test_merge_merge_request(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "iid": 5,
                        "title": "x",
                        "state": "merged",
                        "author": {"username": "alice"},
                        "source_branch": "f",
                        "target_branch": "main",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.merge_merge_request",
            {
                "project_id": 1,
                "iid": 5,
                "squash": True,
                "should_remove_source_branch": True,
            },
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[0] == "PUT"
        assert args[1].endswith("/merge_requests/5/merge")
        assert kwargs["json"]["squash"] is True
        assert result["merge_request"]["state"] == "merged"

    def test_approve_merge_request(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "iid": 5,
                        "approved": True,
                        "approved_by": [{"user": {"username": "bot"}}],
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.approve_merge_request",
            {"project_id": 1, "iid": 5},
            CREDS,
        )
        assert result["approval"]["approved"] is True
        assert result["approval"]["approved_by"] == ["bot"]

    def test_unapprove_merge_request(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.unapprove_merge_request",
            {"project_id": 1, "iid": 5},
            CREDS,
        )
        args = session.request.call_args.args
        assert args[1].endswith("/merge_requests/5/unapprove")
        assert result["unapproved"] is True

    def test_merge_mr_missing_iid(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "gitlab.merge_merge_request",
                {"project_id": 1},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Commits ---


class TestCommits:
    def test_list_commits(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "abc123",
                            "short_id": "abc1234",
                            "title": "init",
                            "author_name": "alice",
                            "parent_ids": [],
                        }
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.list_commits",
            {"project_id": 1, "ref_name": "main", "per_page": 25},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["ref_name"] == "main"
        assert kwargs["params"]["per_page"] == 25
        assert result["commits"][0]["short_id"] == "abc1234"

    def test_get_commit_with_stats(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "abc",
                        "title": "t",
                        "stats": {"additions": 5, "deletions": 1, "total": 6},
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.get_commit",
            {"project_id": 1, "sha": "abc", "stats": True},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["stats"] == "true"
        assert result["commit"]["stats"]["total"] == 6

    def test_get_commit_missing_sha(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gitlab.get_commit", {"project_id": 1}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Tags ---


class TestTags:
    def test_list_tags(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "name": "v1.0.0",
                            "message": "release",
                            "commit": {"id": "abc"},
                            "protected": False,
                        }
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.list_tags",
            {"project_id": 1, "order_by": "updated", "sort": "desc"},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["order_by"] == "updated"
        assert result["tags"][0]["name"] == "v1.0.0"
        assert result["tags"][0]["commit_sha"] == "abc"


# --- Pipelines ---


class TestPipelines:
    def test_list_pipelines_filters(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter(session)
        adapter.execute(
            "gitlab.list_pipelines",
            {"project_id": 1, "ref": "main", "status": "running"},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["ref"] == "main"
        assert kwargs["params"]["status"] == "running"

    def test_get_pipeline(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": 42, "status": "success", "ref": "main"}
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.get_pipeline",
            {"project_id": 1, "pipeline_id": 42},
            CREDS,
        )
        assert result["pipeline"]["id"] == 42
        assert result["pipeline"]["status"] == "success"

    def test_create_pipeline(self):
        session = fake_session(
            [
                FakeResponse(
                    201, json_body={"id": 50, "ref": "main", "status": "created"}
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.create_pipeline",
            {
                "project_id": 1,
                "ref": "main",
                "variables": [{"key": "ENV", "value": "prod"}],
            },
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[0] == "POST"
        assert kwargs["json"]["ref"] == "main"
        assert kwargs["json"]["variables"][0]["key"] == "ENV"
        assert result["pipeline"]["id"] == 50

    def test_create_pipeline_missing_ref(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gitlab.create_pipeline", {"project_id": 1}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_cancel_pipeline(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 42, "status": "canceled"})]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.cancel_pipeline",
            {"project_id": 1, "pipeline_id": 42},
            CREDS,
        )
        args = session.request.call_args.args
        assert args[0] == "POST"
        assert args[1].endswith("/pipelines/42/cancel")
        assert result["pipeline"]["status"] == "canceled"

    def test_retry_pipeline(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 42, "status": "pending"})]
        )
        adapter = _adapter(session)
        adapter.execute(
            "gitlab.retry_pipeline",
            {"project_id": 1, "pipeline_id": 42},
            CREDS,
        )
        args = session.request.call_args.args
        assert args[1].endswith("/pipelines/42/retry")


# --- Jobs ---


class TestJobs:
    def test_list_pipeline_jobs(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": 7,
                            "name": "build",
                            "status": "success",
                            "stage": "build",
                            "pipeline": {"id": 42},
                        }
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.list_pipeline_jobs",
            {"project_id": 1, "pipeline_id": 42, "scope": ["success", "failed"]},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["scope[]"] == ["success", "failed"]
        assert result["jobs"][0]["pipeline_id"] == 42

    def test_get_job(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": 7,
                        "name": "build",
                        "status": "success",
                        "commit": {"id": "abc"},
                        "user": {"username": "alice"},
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.get_job", {"project_id": 1, "job_id": 7}, CREDS
        )
        assert result["job"]["commit_sha"] == "abc"
        assert result["job"]["user"] == "alice"

    def test_get_job_trace_returns_text(self):
        session = fake_session(
            [FakeResponse(200, text="Running tests...\nOK", json_body=None)]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.get_job_trace", {"project_id": 1, "job_id": 7}, CREDS
        )
        args = session.request.call_args.args
        assert args[1].endswith("/jobs/7/trace")
        assert "Running tests..." in result["trace"]

    def test_retry_job(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": 8, "status": "pending"})]
        )
        adapter = _adapter(session)
        adapter.execute("gitlab.retry_job", {"project_id": 1, "job_id": 7}, CREDS)
        args = session.request.call_args.args
        assert args[1].endswith("/jobs/7/retry")

    def test_play_job(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 7, "status": "pending"})]
        )
        adapter = _adapter(session)
        adapter.execute(
            "gitlab.play_job",
            {
                "project_id": 1,
                "job_id": 7,
                "job_variables_attributes": [{"key": "X", "value": "y"}],
            },
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[1].endswith("/jobs/7/play")
        assert kwargs["json"]["job_variables_attributes"][0]["key"] == "X"

    def test_cancel_job(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 7, "status": "canceled"})]
        )
        adapter = _adapter(session)
        adapter.execute(
            "gitlab.cancel_job",
            {"project_id": 1, "job_id": 7},
            CREDS,
        )
        args = session.request.call_args.args
        assert args[1].endswith("/jobs/7/cancel")

    def test_job_missing_id(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gitlab.get_job", {"project_id": 1}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Releases ---


class TestReleases:
    def test_list_releases(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "name": "v1",
                            "tag_name": "v1.0.0",
                            "author": {"username": "alice"},
                            "commit": {"id": "abc"},
                        }
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute("gitlab.list_releases", {"project_id": 1}, CREDS)
        assert result["releases"][0]["tag_name"] == "v1.0.0"
        assert result["releases"][0]["commit_sha"] == "abc"

    def test_get_release_url_encodes_tag(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": "v1",
                        "tag_name": "v1.0.0",
                        "description": "notes",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        adapter.execute(
            "gitlab.get_release",
            {"project_id": 1, "tag_name": "v1/0.0"},
            CREDS,
        )
        args = session.request.call_args.args
        assert "/releases/v1%2F0.0" in args[1]

    def test_create_release(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "name": "v2",
                        "tag_name": "v2.0.0",
                        "description": "details",
                        "author": {"username": "alice"},
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.create_release",
            {
                "project_id": 1,
                "tag_name": "v2.0.0",
                "name": "v2",
                "description": "details",
                "ref": "main",
            },
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["json"]["tag_name"] == "v2.0.0"
        assert kwargs["json"]["ref"] == "main"
        assert result["release"]["description"] == "details"


# --- Search ---


class TestSearch:
    def test_search_global(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 1, "name": "demo"}])]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.search_global",
            {"scope": "projects", "search": "demo"},
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[1].endswith("/search")
        assert kwargs["params"]["scope"] == "projects"
        assert kwargs["params"]["search"] == "demo"
        assert result["scope"] == "projects"
        assert len(result["results"]) == 1

    def test_search_project(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter(session)
        adapter.execute(
            "gitlab.search_project",
            {"project_id": 1, "scope": "blobs", "search": "TODO"},
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert "/projects/1/search" in args[1]
        assert kwargs["params"]["scope"] == "blobs"

    def test_search_missing_scope(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gitlab.search_global", {"search": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Snippets ---


class TestSnippets:
    def test_list_snippets(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": 11,
                            "title": "demo",
                            "visibility": "private",
                            "author": {"username": "alice"},
                        }
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute("gitlab.list_snippets", {"per_page": 10}, CREDS)
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["per_page"] == 10
        assert result["snippets"][0]["id"] == 11

    def test_get_snippet(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": 11,
                        "title": "demo",
                        "files": [{"path": "x.py", "raw_url": "..."}],
                        "description": "d",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute("gitlab.get_snippet", {"snippet_id": 11}, CREDS)
        assert result["snippet"]["title"] == "demo"
        assert result["snippet"]["description"] == "d"

    def test_create_snippet(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": 99,
                        "title": "new",
                        "visibility": "private",
                        "author": {"username": "alice"},
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "gitlab.create_snippet",
            {
                "title": "new",
                "files": [{"file_path": "x.py", "content": "print('hi')"}],
                "visibility": "private",
            },
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["json"]["title"] == "new"
        assert kwargs["json"]["files"][0]["file_path"] == "x.py"
        assert result["snippet"]["id"] == 99

    def test_create_snippet_missing_files(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("gitlab.create_snippet", {"title": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_delete_snippet(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter(session)
        result = adapter.execute("gitlab.delete_snippet", {"snippet_id": 11}, CREDS)
        args = session.request.call_args.args
        assert args[0] == "DELETE"
        assert args[1].endswith("/snippets/11")
        assert result["deleted"] is True


# --- Shared helpers for extended coverage ---


def _run(capability, params, *responses):
    session = fake_session(list(responses) or [FakeResponse(200, json_body={})])
    result = _adapter(session).execute(capability, params, CREDS)
    return session, result


def _sent(session):
    args, kwargs = session.request.call_args
    return args[0], args[1], kwargs


# --- Capability declarations ---


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message

    def test_enum_from_targets_exist(self):
        from capabilities import CAPABILITIES
        from constellation_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(CAPABILITIES)

    def test_capability_ids_are_unique(self):
        from capabilities import CAPABILITIES

        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_every_capability_is_in_a_scope_option(self):
        from capabilities import CAPABILITIES, _SCOPE_OPTIONS

        covered = {cid for o in _SCOPE_OPTIONS for cid in o["capabilities"]}
        for cap in CAPABILITIES:
            assert cap["capability_id"] in covered

    def test_read_api_option_has_no_write_capabilities(self):
        from capabilities import CAPABILITIES, _SCOPE_OPTIONS

        scopes = {c["capability_id"]: c["required_scopes"] for c in CAPABILITIES}
        read_api = next(o for o in _SCOPE_OPTIONS if o["scope"] == "read_api")
        for cid in read_api["capabilities"]:
            assert scopes[cid] == ["read_api"], cid

    def test_extended_parameters_are_described(self):
        from capabilities import _EXTENDED

        for cap in _EXTENDED:
            for name, prop in cap["parameter_schema"]["properties"].items():
                desc = prop.get("description", "")
                assert desc, f"{cap['capability_id']}.{name}"
                assert len(desc) <= 100, f"{cap['capability_id']}.{name}"
                assert "—" not in desc and "–" not in desc

    def test_extended_descriptions_add_to_the_name(self):
        import re

        from capabilities import _EXTENDED

        stop = {"a", "an", "the", "of", "one", "to", "from", "for", "on", "in"}
        stop |= {"its", "or", "and", "by", "with", "all", "this", "that", "as"}

        def stem(word):
            word = word.lower()
            if word.endswith("ies"):
                return word[:-3] + "y"
            return word[:-1] if word.endswith("s") and len(word) > 3 else word

        for cap in _EXTENDED:
            name = {stem(t) for t in cap["capability_id"].split(".")[1].split("_")}
            words = [
                stem(w)
                for w in re.findall(r"[A-Za-z]+", cap["description"])
                if w.lower() not in stop
            ]
            assert not all(w in name for w in words), cap["capability_id"]

    def test_extended_writes_are_not_reads(self):
        from capabilities import _EXTENDED, CAPABILITIES

        effects = {cap["capability_id"]: cap["effect"] for cap in CAPABILITIES}
        read_only_writes = {"gitlab.render_markdown", "gitlab.lint_ci_config"}
        for cap in _EXTENDED:
            if cap["capability_id"] in read_only_writes:
                continue
            if cap["required_scopes"] == ["api"]:
                assert effects[cap["capability_id"]] != "read", cap["capability_id"]


# --- Branches and tags ---


class TestBranchesAndTags:
    def test_get_branch_encodes_name(self):
        session, result = _run(
            "gitlab.get_branch",
            {"project_id": 1, "branch": "feat/x"},
            FakeResponse(
                200,
                json_body={
                    "name": "feat/x",
                    "protected": False,
                    "commit": {"id": "abc", "title": "t"},
                },
            ),
        )
        method, url, _ = _sent(session)
        assert method == "GET"
        assert url.endswith("/projects/1/repository/branches/feat%2Fx")
        assert result["branch"]["commit"]["id"] == "abc"

    def test_get_branch_rejects_dot_segment(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.get_branch", {"project_id": 1, "branch": ".."})
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability, params",
        [
            ("gitlab.delete_group_hook", {"group_id": "..", "hook_id": 5}),
            ("gitlab.list_group_hooks", {"group_id": "."}),
            ("gitlab.disable_project_runner", {"project_id": "..", "runner_id": 3}),
            ("gitlab.delete_project_snippet", {"project_id": "..", "snippet_id": 2}),
            ("gitlab.get_project", {"project_id": ".."}),
            (
                "gitlab.get_file_contents",
                {"project_id": 1, "file_path": "..", "ref": "main"},
            ),
            ("gitlab.get_release", {"project_id": 1, "tag_name": ".."}),
        ],
    )
    def test_ids_reject_dot_segments(self, capability, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_path_ids_are_encoded(self):
        session, _ = _run(
            "gitlab.list_group_hooks",
            {"group_id": "a/b"},
            FakeResponse(200, json_body=[]),
        )
        assert _sent(session)[1].endswith("/groups/a%2Fb/hooks")

    def test_create_branch(self):
        session, result = _run(
            "gitlab.create_branch",
            {"project_id": 1, "branch": "new", "ref": "main"},
            FakeResponse(201, json_body={"name": "new"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/repository/branches")
        assert kwargs["json"] == {"branch": "new", "ref": "main"}
        assert result["branch"]["name"] == "new"

    def test_create_branch_requires_ref(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.create_branch", {"project_id": 1, "branch": "new"})
        assert exc.value.code == BAD_REQUEST

    def test_delete_branch(self):
        session, result = _run(
            "gitlab.delete_branch",
            {"project_id": 1, "branch": "old"},
            FakeResponse(204),
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/repository/branches/old")
        assert result == {"deleted": True, "branch": "old"}

    def test_delete_merged_branches(self):
        session, result = _run(
            "gitlab.delete_merged_branches",
            {"project_id": 1},
            FakeResponse(202, json_body={"message": "202 Accepted"}),
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/projects/1/repository/merged_branches")
        assert result["accepted"] is True

    def test_list_protected_branches(self):
        session, result = _run(
            "gitlab.list_protected_branches",
            {"project_id": 1, "search": "main", "per_page": 5},
            FakeResponse(
                200,
                json_body=[
                    {
                        "id": 3,
                        "name": "main",
                        "push_access_levels": [
                            {"access_level": 40, "access_level_description": "Maint"}
                        ],
                        "allow_force_push": False,
                    }
                ],
            ),
        )
        method, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/protected_branches")
        assert kwargs["params"] == {"search": "main", "per_page": 5}
        pb = result["protected_branches"][0]
        assert pb["push_access_levels"][0]["access_level"] == 40

    def test_get_protected_branch(self):
        session, result = _run(
            "gitlab.get_protected_branch",
            {"project_id": 1, "name": "release/*"},
            FakeResponse(200, json_body={"name": "release/*"}),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/protected_branches/release%2F%2A")
        assert result["protected_branch"]["name"] == "release/*"

    def test_protect_branch(self):
        session, _ = _run(
            "gitlab.protect_branch",
            {
                "project_id": 1,
                "name": "main",
                "push_access_level": 40,
                "allow_force_push": False,
            },
            FakeResponse(201, json_body={"name": "main"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/protected_branches")
        assert kwargs["json"] == {
            "name": "main",
            "push_access_level": 40,
            "allow_force_push": False,
        }

    def test_update_protected_branch(self):
        session, _ = _run(
            "gitlab.update_protected_branch",
            {"project_id": 1, "name": "main", "allow_force_push": True},
            FakeResponse(200, json_body={"name": "main"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/protected_branches/main")
        assert kwargs["json"] == {"allow_force_push": True}

    def test_unprotect_branch(self):
        session, result = _run(
            "gitlab.unprotect_branch",
            {"project_id": 1, "name": "main"},
            FakeResponse(204),
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/protected_branches/main")
        assert result["unprotected"] is True

    def test_get_tag(self):
        session, result = _run(
            "gitlab.get_tag",
            {"project_id": 1, "tag_name": "v1.0"},
            FakeResponse(200, json_body={"name": "v1.0", "commit": {"id": "c1"}}),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/repository/tags/v1.0")
        assert result["tag"]["commit_sha"] == "c1"

    def test_create_tag(self):
        session, result = _run(
            "gitlab.create_tag",
            {"project_id": 1, "tag_name": "v2", "ref": "main", "message": "rel"},
            FakeResponse(201, json_body={"name": "v2", "message": "rel"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/repository/tags")
        assert kwargs["json"] == {"tag_name": "v2", "ref": "main", "message": "rel"}
        assert result["tag"]["name"] == "v2"

    def test_delete_tag(self):
        session, result = _run(
            "gitlab.delete_tag", {"project_id": 1, "tag_name": "v2"}, FakeResponse(204)
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/repository/tags/v2")
        assert result["deleted"] is True

    def test_list_protected_tags(self):
        session, result = _run(
            "gitlab.list_protected_tags",
            {"project_id": 1},
            FakeResponse(
                200,
                json_body=[
                    {"name": "v*", "create_access_levels": [{"access_level": 40}]}
                ],
            ),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/projects/1/protected_tags")
        assert (
            result["protected_tags"][0]["create_access_levels"][0]["access_level"] == 40
        )

    def test_get_protected_tag(self):
        session, result = _run(
            "gitlab.get_protected_tag",
            {"project_id": 1, "name": "v*"},
            FakeResponse(200, json_body={"name": "v*"}),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/protected_tags/v%2A")
        assert result["protected_tag"]["name"] == "v*"

    def test_protect_tag(self):
        session, _ = _run(
            "gitlab.protect_tag",
            {"project_id": 1, "name": "v*", "create_access_level": 40},
            FakeResponse(201, json_body={"name": "v*"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/protected_tags")
        assert kwargs["json"] == {"name": "v*", "create_access_level": 40}

    def test_unprotect_tag(self):
        session, result = _run(
            "gitlab.unprotect_tag", {"project_id": 1, "name": "v*"}, FakeResponse(204)
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/protected_tags/v%2A")
        assert result["unprotected"] is True


# --- Repository and commits ---


class TestRepository:
    def test_list_repository_tree(self):
        session, result = _run(
            "gitlab.list_repository_tree",
            {"project_id": 1, "path": "src", "ref": "main", "recursive": True},
            FakeResponse(
                200,
                json_body=[
                    {"id": "b1", "name": "a.py", "type": "blob", "path": "src/a.py"}
                ],
            ),
        )
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url.endswith("/projects/1/repository/tree")
        assert kwargs["params"] == {"path": "src", "ref": "main", "recursive": "true"}
        assert result["entries"][0]["path"] == "src/a.py"

    def test_compare_refs(self):
        session, result = _run(
            "gitlab.compare_refs",
            {"project_id": 1, "from": "main", "to": "feat", "straight": False},
            FakeResponse(
                200,
                json_body={
                    "commit": {"id": "c2"},
                    "commits": [{"id": "c1"}, {"id": "c2"}],
                    "diffs": [{"old_path": "a", "new_path": "a", "diff": "@@"}],
                    "compare_same_ref": False,
                },
            ),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/repository/compare")
        assert kwargs["params"] == {"from": "main", "to": "feat", "straight": "false"}
        assert len(result["commits"]) == 2
        assert result["diffs"][0]["diff"] == "@@"

    def test_list_contributors(self):
        session, result = _run(
            "gitlab.list_contributors",
            {"project_id": 1, "order_by": "commits", "sort": "desc"},
            FakeResponse(200, json_body=[{"name": "A", "commits": 3}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/repository/contributors")
        assert kwargs["params"]["order_by"] == "commits"
        assert result["contributors"][0]["commits"] == 3

    def test_get_merge_base(self):
        session, result = _run(
            "gitlab.get_merge_base",
            {"project_id": 1, "refs": ["main", "feat"]},
            FakeResponse(200, json_body={"id": "base"}),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/repository/merge_base")
        assert kwargs["params"] == {"refs[]": ["main", "feat"]}
        assert result["commit"]["id"] == "base"

    def test_get_merge_base_needs_two_refs(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.get_merge_base", {"project_id": 1, "refs": ["main"]})
        assert exc.value.code == BAD_REQUEST

    def test_get_raw_file(self):
        session, result = _run(
            "gitlab.get_raw_file",
            {"project_id": 1, "file_path": "docs/a.md", "ref": "main"},
            FakeResponse(200, text="# hello"),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/repository/files/docs%2Fa.md/raw")
        assert kwargs["params"] == {"ref": "main"}
        assert result["content"] == "# hello"

    def test_get_file_blame(self):
        session, result = _run(
            "gitlab.get_file_blame",
            {
                "project_id": 1,
                "file_path": "a.py",
                "ref": "main",
                "range_start": 1,
                "range_end": 5,
            },
            FakeResponse(200, json_body=[{"commit": {"id": "c1"}, "lines": ["x"]}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/repository/files/a.py/blame")
        assert kwargs["params"] == {"ref": "main", "range[start]": 1, "range[end]": 5}
        assert result["ranges"][0]["commit"]["id"] == "c1"

    def test_get_blob(self):
        session, result = _run(
            "gitlab.get_blob",
            {"project_id": 1, "sha": "b1"},
            FakeResponse(
                200, json_body={"sha": "b1", "encoding": "base64", "content": "eA=="}
            ),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/repository/blobs/b1")
        assert result["content"] == "eA=="


class TestCommitWrites:
    def test_create_commit(self):
        actions = [{"action": "create", "file_path": "a.txt", "content": "hi"}]
        session, result = _run(
            "gitlab.create_commit",
            {
                "project_id": 1,
                "branch": "main",
                "commit_message": "add a",
                "actions": actions,
                "author_name": "Bot",
            },
            FakeResponse(201, json_body={"id": "c9", "stats": {"additions": 1}}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/repository/commits")
        assert kwargs["json"] == {
            "branch": "main",
            "commit_message": "add a",
            "actions": actions,
            "author_name": "Bot",
        }
        assert result["commit"]["stats"] == {"additions": 1}

    def test_create_commit_requires_actions_list(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.create_commit",
                {
                    "project_id": 1,
                    "branch": "m",
                    "commit_message": "x",
                    "actions": "no",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_cherry_pick_commit(self):
        session, _ = _run(
            "gitlab.cherry_pick_commit",
            {"project_id": 1, "sha": "abc", "branch": "stable", "dry_run": True},
            FakeResponse(200, json_body={"dry_run": "success"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/repository/commits/abc/cherry_pick")
        assert kwargs["json"] == {"branch": "stable", "dry_run": True}

    def test_revert_commit(self):
        session, result = _run(
            "gitlab.revert_commit",
            {"project_id": 1, "sha": "abc", "branch": "main"},
            FakeResponse(201, json_body={"id": "rev"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/repository/commits/abc/revert")
        assert kwargs["json"] == {"branch": "main"}
        assert result["commit"]["id"] == "rev"

    def test_get_commit_diff(self):
        session, result = _run(
            "gitlab.get_commit_diff",
            {"project_id": 1, "sha": "abc"},
            FakeResponse(200, json_body=[{"new_path": "a", "diff": "+x"}]),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/repository/commits/abc/diff")
        assert result["diffs"][0]["diff"] == "+x"

    def test_list_commit_comments(self):
        session, result = _run(
            "gitlab.list_commit_comments",
            {"project_id": 1, "sha": "abc"},
            FakeResponse(
                200, json_body=[{"note": "nice", "author": {"username": "a"}}]
            ),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/repository/commits/abc/comments")
        assert result["comments"][0]["author"] == "a"

    def test_create_commit_comment(self):
        session, result = _run(
            "gitlab.create_commit_comment",
            {"project_id": 1, "sha": "abc", "note": "hm", "path": "a.py", "line": 3},
            FakeResponse(201, json_body={"note": "hm", "line": 3}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"note": "hm", "path": "a.py", "line": 3}
        assert result["comment"]["line"] == 3

    def test_get_commit_refs(self):
        session, result = _run(
            "gitlab.get_commit_refs",
            {"project_id": 1, "sha": "abc", "type": "tag"},
            FakeResponse(200, json_body=[{"type": "tag", "name": "v1"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/repository/commits/abc/refs")
        assert kwargs["params"] == {"type": "tag"}
        assert result["refs"] == [{"type": "tag", "name": "v1"}]

    def test_list_commit_statuses(self):
        session, result = _run(
            "gitlab.list_commit_statuses",
            {"project_id": 1, "sha": "abc", "all": True},
            FakeResponse(200, json_body=[{"id": 1, "status": "success", "name": "ci"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/repository/commits/abc/statuses")
        assert kwargs["params"] == {"all": "true"}
        assert result["statuses"][0]["status"] == "success"

    def test_set_commit_status(self):
        session, result = _run(
            "gitlab.set_commit_status",
            {
                "project_id": 1,
                "sha": "abc",
                "state": "success",
                "name": "deploy",
                "target_url": "https://ci.example.com/1",
            },
            FakeResponse(201, json_body={"id": 5, "status": "success"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/statuses/abc")
        assert kwargs["json"]["state"] == "success"
        assert kwargs["json"]["target_url"] == "https://ci.example.com/1"
        assert result["status"]["id"] == 5

    def test_list_commit_merge_requests(self):
        session, result = _run(
            "gitlab.list_commit_merge_requests",
            {"project_id": 1, "sha": "abc"},
            FakeResponse(200, json_body=[{"iid": 4, "title": "t"}]),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/repository/commits/abc/merge_requests")
        assert result["merge_requests"][0]["iid"] == 4

    def test_get_commit_signature(self):
        session, result = _run(
            "gitlab.get_commit_signature",
            {"project_id": 1, "sha": "abc"},
            FakeResponse(
                200,
                json_body={"signature_type": "PGP", "verification_status": "verified"},
            ),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/repository/commits/abc/signature")
        assert result["signature"]["verification_status"] == "verified"


# --- Merge request lifecycle ---

MR = {"project_id": 1, "iid": 5}


class TestMergeRequestLifecycle:
    def test_list_all_merge_requests(self):
        session, result = _run(
            "gitlab.list_all_merge_requests",
            {"state": "opened", "reviewer_username": "bob", "labels": ["a", "b"]},
            FakeResponse(
                200,
                json_body=[{"iid": 1, "reviewers": [{"username": "bob"}]}],
            ),
        )
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url.endswith("/api/v4/merge_requests")
        assert kwargs["params"] == {
            "state": "opened",
            "reviewer_username": "bob",
            "labels": "a,b",
        }
        assert result["merge_requests"][0]["reviewers"] == ["bob"]

    def test_create_merge_request(self):
        session, result = _run(
            "gitlab.create_merge_request",
            {
                "project_id": 1,
                "source_branch": "feat",
                "target_branch": "main",
                "title": "Add x",
                "labels": ["x"],
                "squash": False,
            },
            FakeResponse(201, json_body={"iid": 9, "title": "Add x"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/merge_requests")
        assert kwargs["json"] == {
            "source_branch": "feat",
            "target_branch": "main",
            "title": "Add x",
            "labels": "x",
            "squash": False,
        }
        assert result["merge_request"]["iid"] == 9

    def test_update_merge_request_close(self):
        session, _ = _run(
            "gitlab.update_merge_request",
            {**MR, "state_event": "close", "add_labels": ["stale"]},
            FakeResponse(200, json_body={"iid": 5, "state": "closed"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/projects/1/merge_requests/5")
        assert kwargs["json"] == {"state_event": "close", "add_labels": "stale"}

    def test_update_merge_request_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.update_merge_request", MR)
        assert exc.value.code == BAD_REQUEST

    def test_update_merge_request_rejects_non_numeric_iid(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.update_merge_request",
                {"project_id": 1, "iid": "../5", "title": "x"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_merge_request(self):
        session, result = _run("gitlab.delete_merge_request", MR, FakeResponse(204))
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/merge_requests/5")
        assert result == {"deleted": True, "iid": 5}

    def test_list_merge_request_commits(self):
        session, result = _run(
            "gitlab.list_merge_request_commits",
            MR,
            FakeResponse(200, json_body=[{"id": "c1"}]),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/merge_requests/5/commits")
        assert result["commits"][0]["id"] == "c1"

    def test_list_merge_request_diffs(self):
        session, result = _run(
            "gitlab.list_merge_request_diffs",
            {**MR, "per_page": 10},
            FakeResponse(200, json_body=[{"new_path": "a", "diff": "+"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/merge_requests/5/diffs")
        assert kwargs["params"] == {"per_page": 10}
        assert result["diffs"][0]["new_path"] == "a"

    def test_list_merge_request_pipelines(self):
        session, result = _run(
            "gitlab.list_merge_request_pipelines",
            MR,
            FakeResponse(200, json_body=[{"id": 77, "status": "success"}]),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/merge_requests/5/pipelines")
        assert result["pipelines"][0]["id"] == 77

    def test_create_merge_request_pipeline(self):
        session, result = _run(
            "gitlab.create_merge_request_pipeline",
            MR,
            FakeResponse(201, json_body={"id": 78, "status": "created"}),
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith("/merge_requests/5/pipelines")
        assert result["pipeline"]["id"] == 78

    def test_get_merge_request_approvals(self):
        session, result = _run(
            "gitlab.get_merge_request_approvals",
            MR,
            FakeResponse(
                200,
                json_body={
                    "approved": False,
                    "approvals_left": 1,
                    "approved_by": [{"user": {"username": "amy"}}],
                },
            ),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/merge_requests/5/approvals")
        assert result["approvals"]["approvals_left"] == 1
        assert result["approvals"]["approved_by"] == ["amy"]

    def test_get_merge_request_approval_state(self):
        session, result = _run(
            "gitlab.get_merge_request_approval_state",
            MR,
            FakeResponse(
                200,
                json_body={
                    "rules": [
                        {
                            "id": 1,
                            "name": "Security",
                            "approved": True,
                            "approved_by": [{"username": "sec"}],
                        }
                    ]
                },
            ),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/merge_requests/5/approval_state")
        assert result["rules"][0]["approved_by"] == ["sec"]

    def test_rebase_merge_request(self):
        session, result = _run(
            "gitlab.rebase_merge_request",
            {**MR, "skip_ci": True},
            FakeResponse(202, json_body={"rebase_in_progress": True}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/merge_requests/5/rebase")
        assert kwargs["json"] == {"skip_ci": True}
        assert result["rebase_in_progress"] is True

    def test_cancel_merge_request_auto_merge(self):
        session, result = _run(
            "gitlab.cancel_merge_request_auto_merge",
            MR,
            FakeResponse(201, json_body={"iid": 5, "state": "opened"}),
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith("/merge_requests/5/cancel_merge_when_pipeline_succeeds")
        assert result["merge_request"]["iid"] == 5

    def test_list_merge_request_participants(self):
        session, result = _run(
            "gitlab.list_merge_request_participants",
            MR,
            FakeResponse(200, json_body=[{"id": 1, "username": "amy"}]),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/merge_requests/5/participants")
        assert result["participants"][0]["username"] == "amy"

    def test_list_merge_request_reviewers(self):
        session, result = _run(
            "gitlab.list_merge_request_reviewers",
            MR,
            FakeResponse(
                200, json_body=[{"user": {"username": "bob"}, "state": "reviewed"}]
            ),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/merge_requests/5/reviewers")
        assert result["reviewers"][0]["state"] == "reviewed"

    def test_list_merge_request_closes_issues(self):
        session, result = _run(
            "gitlab.list_merge_request_closes_issues",
            MR,
            FakeResponse(200, json_body=[{"iid": 3, "title": "bug"}]),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/merge_requests/5/closes_issues")
        assert result["issues"][0]["iid"] == 3


class TestMergeRequestNotes:
    def test_list_notes(self):
        session, result = _run(
            "gitlab.list_merge_request_notes",
            {**MR, "sort": "asc"},
            FakeResponse(200, json_body=[{"id": 1, "body": "hi", "system": False}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/merge_requests/5/notes")
        assert kwargs["params"] == {"sort": "asc"}
        assert result["notes"][0]["system"] is False

    def test_get_note(self):
        session, result = _run(
            "gitlab.get_merge_request_note",
            {**MR, "note_id": 8},
            FakeResponse(200, json_body={"id": 8, "body": "x"}),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/merge_requests/5/notes/8")
        assert result["note"]["id"] == 8

    def test_update_note(self):
        session, _ = _run(
            "gitlab.update_merge_request_note",
            {**MR, "note_id": 8, "body": "edited"},
            FakeResponse(200, json_body={"id": 8, "body": "edited"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/merge_requests/5/notes/8")
        assert kwargs["json"] == {"body": "edited"}

    def test_delete_note(self):
        session, result = _run(
            "gitlab.delete_merge_request_note", {**MR, "note_id": 8}, FakeResponse(204)
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/merge_requests/5/notes/8")
        assert result["note_id"] == 8

    def test_list_discussions(self):
        session, result = _run(
            "gitlab.list_merge_request_discussions",
            MR,
            FakeResponse(
                200,
                json_body=[
                    {
                        "id": "d1",
                        "individual_note": False,
                        "notes": [{"id": 1, "body": "q", "resolvable": True}],
                    }
                ],
            ),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/merge_requests/5/discussions")
        assert result["discussions"][0]["notes"][0]["resolvable"] is True

    def test_create_discussion_with_position(self):
        position = {"position_type": "text", "new_line": 3}
        session, result = _run(
            "gitlab.create_merge_request_discussion",
            {**MR, "body": "why?", "position": position},
            FakeResponse(201, json_body={"id": "d2", "notes": []}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/merge_requests/5/discussions")
        assert kwargs["json"] == {"body": "why?", "position": position}
        assert result["discussion"]["id"] == "d2"

    def test_reply_to_discussion(self):
        session, result = _run(
            "gitlab.reply_to_merge_request_discussion",
            {**MR, "discussion_id": "abc123", "body": "because"},
            FakeResponse(201, json_body={"id": 4, "body": "because"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/merge_requests/5/discussions/abc123/notes")
        assert kwargs["json"] == {"body": "because"}
        assert result["note"]["id"] == 4

    def test_resolve_discussion(self):
        session, _ = _run(
            "gitlab.resolve_merge_request_discussion",
            {**MR, "discussion_id": "abc123", "resolved": True},
            FakeResponse(200, json_body={"id": "abc123", "notes": []}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/merge_requests/5/discussions/abc123")
        assert kwargs["json"] == {"resolved": True}

    def test_resolve_discussion_requires_bool(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.resolve_merge_request_discussion",
                {**MR, "discussion_id": "abc123"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_draft_notes(self):
        session, result = _run(
            "gitlab.list_merge_request_draft_notes",
            MR,
            FakeResponse(200, json_body=[{"id": 2, "note": "draft"}]),
        )
        _, url, _ = _sent(session)
        assert url.endswith("/merge_requests/5/draft_notes")
        assert result["draft_notes"][0]["note"] == "draft"

    def test_create_draft_note(self):
        session, result = _run(
            "gitlab.create_merge_request_draft_note",
            {**MR, "note": "nit", "in_reply_to_discussion_id": "d1"},
            FakeResponse(201, json_body={"id": 3, "note": "nit"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"note": "nit", "in_reply_to_discussion_id": "d1"}
        assert result["draft_note"]["id"] == 3

    def test_delete_draft_note(self):
        session, _ = _run(
            "gitlab.delete_merge_request_draft_note",
            {**MR, "draft_note_id": 3},
            FakeResponse(204),
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/merge_requests/5/draft_notes/3")

    def test_publish_draft_notes(self):
        session, result = _run(
            "gitlab.publish_merge_request_draft_notes", MR, FakeResponse(204)
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith("/merge_requests/5/draft_notes/bulk_publish")
        assert result == {"published": True}

    def test_time_tracking(self):
        stats = {"time_estimate": 3600, "total_time_spent": 1800}
        session, result = _run(
            "gitlab.get_merge_request_time_stats",
            MR,
            FakeResponse(200, json_body=stats),
        )
        assert _sent(session)[1].endswith("/merge_requests/5/time_stats")
        assert result["time_stats"]["time_estimate"] == 3600

        session, _ = _run(
            "gitlab.set_merge_request_time_estimate",
            {**MR, "duration": "1h"},
            FakeResponse(200, json_body=stats),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/merge_requests/5/time_estimate")
        assert kwargs["json"] == {"duration": "1h"}

        session, _ = _run(
            "gitlab.add_merge_request_spent_time",
            {**MR, "duration": "30m", "summary": "review"},
            FakeResponse(201, json_body=stats),
        )
        method, url, kwargs = _sent(session)
        assert url.endswith("/merge_requests/5/add_spent_time")
        assert kwargs["json"] == {"duration": "30m", "summary": "review"}


# --- Issue lifecycle ---

ISSUE = {"project_id": 1, "iid": 7}


class TestIssueLifecycle:
    def test_list_all_issues(self):
        session, result = _run(
            "gitlab.list_all_issues",
            {"scope": "assigned_to_me", "state": "opened", "confidential": False},
            FakeResponse(200, json_body=[{"iid": 1, "milestone": {"title": "M1"}}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/api/v4/issues")
        assert kwargs["params"] == {
            "scope": "assigned_to_me",
            "state": "opened",
            "confidential": "false",
        }
        assert result["issues"][0]["milestone"] == "M1"

    def test_update_issue(self):
        session, result = _run(
            "gitlab.update_issue",
            {**ISSUE, "state_event": "close", "remove_labels": ["triage"]},
            FakeResponse(200, json_body={"iid": 7, "state": "closed"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/projects/1/issues/7")
        assert kwargs["json"] == {"state_event": "close", "remove_labels": "triage"}
        assert result["issue"]["state"] == "closed"

    def test_update_issue_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.update_issue", ISSUE)
        assert exc.value.code == BAD_REQUEST

    def test_delete_issue(self):
        session, result = _run("gitlab.delete_issue", ISSUE, FakeResponse(204))
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/projects/1/issues/7")
        assert result == {"deleted": True, "iid": 7}

    def test_move_issue(self):
        session, result = _run(
            "gitlab.move_issue",
            {**ISSUE, "to_project_id": 2},
            FakeResponse(201, json_body={"iid": 1, "project_id": 2}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/issues/7/move")
        assert kwargs["json"] == {"to_project_id": 2}
        assert result["issue"]["project_id"] == 2

    def test_clone_issue(self):
        session, _ = _run(
            "gitlab.clone_issue",
            {**ISSUE, "to_project_id": 2, "with_notes": True},
            FakeResponse(201, json_body={"iid": 1}),
        )
        method, url, kwargs = _sent(session)
        assert url.endswith("/issues/7/clone")
        assert kwargs["json"] == {"to_project_id": 2, "with_notes": True}

    def test_get_issues_statistics(self):
        session, result = _run(
            "gitlab.get_issues_statistics",
            {"project_id": 1, "labels": "bug"},
            FakeResponse(
                200,
                json_body={
                    "statistics": {"counts": {"all": 3, "opened": 2, "closed": 1}}
                },
            ),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/issues_statistics")
        assert kwargs["params"] == {"labels": "bug"}
        assert result["counts"] == {"all": 3, "opened": 2, "closed": 1}

    def test_list_issue_participants(self):
        session, result = _run(
            "gitlab.list_issue_participants",
            ISSUE,
            FakeResponse(200, json_body=[{"username": "amy"}]),
        )
        assert _sent(session)[1].endswith("/issues/7/participants")
        assert result["participants"][0]["username"] == "amy"

    def test_list_issue_related_merge_requests(self):
        session, result = _run(
            "gitlab.list_issue_related_merge_requests",
            ISSUE,
            FakeResponse(200, json_body=[{"iid": 2}]),
        )
        assert _sent(session)[1].endswith("/issues/7/related_merge_requests")
        assert result["merge_requests"][0]["iid"] == 2

    def test_list_issue_closed_by(self):
        session, result = _run(
            "gitlab.list_issue_closed_by",
            ISSUE,
            FakeResponse(200, json_body=[{"iid": 3}]),
        )
        assert _sent(session)[1].endswith("/issues/7/closed_by")
        assert result["merge_requests"][0]["iid"] == 3

    def test_list_issue_links(self):
        session, result = _run(
            "gitlab.list_issue_links",
            ISSUE,
            FakeResponse(
                200,
                json_body=[{"iid": 9, "issue_link_id": 44, "link_type": "blocks"}],
            ),
        )
        assert _sent(session)[1].endswith("/issues/7/links")
        assert result["links"][0]["issue_link_id"] == 44
        assert result["links"][0]["issue"]["iid"] == 9

    def test_create_issue_link(self):
        session, result = _run(
            "gitlab.create_issue_link",
            {
                **ISSUE,
                "target_project_id": "grp/other",
                "target_issue_iid": 9,
                "link_type": "blocks",
            },
            FakeResponse(
                201,
                json_body={
                    "source_issue": {"iid": 7},
                    "target_issue": {"iid": 9},
                    "link_type": "blocks",
                },
            ),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/issues/7/links")
        assert kwargs["json"] == {
            "target_project_id": "grp/other",
            "target_issue_iid": 9,
            "link_type": "blocks",
        }
        assert result["target_issue"]["iid"] == 9

    def test_delete_issue_link(self):
        session, result = _run(
            "gitlab.delete_issue_link",
            {**ISSUE, "issue_link_id": 44},
            FakeResponse(200, json_body={}),
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/issues/7/links/44")
        assert result["issue_link_id"] == 44


class TestIssueNotes:
    def test_note_crud(self):
        session, result = _run(
            "gitlab.list_issue_notes",
            ISSUE,
            FakeResponse(200, json_body=[{"id": 1, "body": "a"}]),
        )
        assert _sent(session)[1].endswith("/issues/7/notes")
        assert result["notes"][0]["body"] == "a"

        session, _ = _run(
            "gitlab.get_issue_note",
            {**ISSUE, "note_id": 1},
            FakeResponse(200, json_body={"id": 1}),
        )
        assert _sent(session)[1].endswith("/issues/7/notes/1")

        session, _ = _run(
            "gitlab.update_issue_note",
            {**ISSUE, "note_id": 1, "body": "b"},
            FakeResponse(200, json_body={"id": 1, "body": "b"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"body": "b"}

        session, _ = _run(
            "gitlab.delete_issue_note", {**ISSUE, "note_id": 1}, FakeResponse(204)
        )
        assert _sent(session)[0] == "DELETE"

    def test_discussions(self):
        session, _ = _run(
            "gitlab.list_issue_discussions",
            ISSUE,
            FakeResponse(200, json_body=[]),
        )
        assert _sent(session)[1].endswith("/issues/7/discussions")

        session, _ = _run(
            "gitlab.create_issue_discussion",
            {**ISSUE, "body": "thread", "internal": True},
            FakeResponse(201, json_body={"id": "d", "notes": []}),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"body": "thread", "internal": True}

        session, _ = _run(
            "gitlab.reply_to_issue_discussion",
            {**ISSUE, "discussion_id": "d", "body": "re"},
            FakeResponse(201, json_body={"id": 2}),
        )
        assert _sent(session)[1].endswith("/issues/7/discussions/d/notes")

    def test_time_tracking(self):
        stats = {"time_estimate": 60, "total_time_spent": 0}
        session, _ = _run(
            "gitlab.get_issue_time_stats", ISSUE, FakeResponse(200, json_body=stats)
        )
        assert _sent(session)[1].endswith("/issues/7/time_stats")
        session, _ = _run(
            "gitlab.set_issue_time_estimate",
            {**ISSUE, "duration": "2h"},
            FakeResponse(200, json_body=stats),
        )
        assert _sent(session)[1].endswith("/issues/7/time_estimate")
        session, result = _run(
            "gitlab.add_issue_spent_time",
            {**ISSUE, "duration": "1h"},
            FakeResponse(201, json_body=stats),
        )
        assert _sent(session)[2]["json"] == {"duration": "1h"}
        assert result["time_stats"]["time_estimate"] == 60


# --- Groups, members, users ---


class TestGroups:
    def test_list_groups(self):
        session, result = _run(
            "gitlab.list_groups",
            {"search": "eng", "top_level_only": True, "min_access_level": 30},
            FakeResponse(200, json_body=[{"id": 4, "full_path": "eng"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/api/v4/groups")
        assert kwargs["params"] == {
            "search": "eng",
            "top_level_only": "true",
            "min_access_level": 30,
        }
        assert result["groups"][0]["full_path"] == "eng"

    def test_get_group_by_path(self):
        session, result = _run(
            "gitlab.get_group",
            {"group_id": "eng/platform"},
            FakeResponse(200, json_body={"id": 5, "full_path": "eng/platform"}),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/groups/eng%2Fplatform")
        assert kwargs["params"] == {"with_projects": "false"}
        assert result["group"]["id"] == 5

    def test_create_group(self):
        session, _ = _run(
            "gitlab.create_group",
            {"name": "Ops", "path": "ops", "parent_id": 4, "visibility": "private"},
            FakeResponse(201, json_body={"id": 6}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/api/v4/groups")
        assert kwargs["json"] == {
            "name": "Ops",
            "path": "ops",
            "visibility": "private",
            "parent_id": 4,
        }

    def test_update_group(self):
        session, _ = _run(
            "gitlab.update_group",
            {"group_id": 6, "description": "d"},
            FakeResponse(200, json_body={"id": 6}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/groups/6")
        assert kwargs["json"] == {"description": "d"}

    def test_update_group_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.update_group", {"group_id": 6})
        assert exc.value.code == BAD_REQUEST

    def test_delete_group(self):
        session, result = _run(
            "gitlab.delete_group", {"group_id": 6}, FakeResponse(202, json_body={})
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/groups/6")
        assert result["accepted"] is True

    def test_list_subgroups(self):
        session, result = _run(
            "gitlab.list_subgroups",
            {"group_id": 4},
            FakeResponse(200, json_body=[{"id": 5, "parent_id": 4}]),
        )
        assert _sent(session)[1].endswith("/groups/4/subgroups")
        assert result["groups"][0]["parent_id"] == 4

    def test_list_group_projects(self):
        session, result = _run(
            "gitlab.list_group_projects",
            {"group_id": 4, "include_subgroups": True},
            FakeResponse(200, json_body=[{"id": 1, "name": "api"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/groups/4/projects")
        assert kwargs["params"] == {"include_subgroups": "true"}
        assert result["projects"][0]["name"] == "api"

    def test_list_group_issues(self):
        session, result = _run(
            "gitlab.list_group_issues",
            {"group_id": 4, "state": "opened"},
            FakeResponse(200, json_body=[{"iid": 1}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/groups/4/issues")
        assert kwargs["params"] == {"state": "opened"}
        assert result["issues"][0]["iid"] == 1

    def test_list_group_merge_requests(self):
        session, result = _run(
            "gitlab.list_group_merge_requests",
            {"group_id": 4, "state": "merged"},
            FakeResponse(200, json_body=[{"iid": 2}]),
        )
        assert _sent(session)[1].endswith("/groups/4/merge_requests")
        assert result["merge_requests"][0]["iid"] == 2

    def test_search_group(self):
        session, result = _run(
            "gitlab.search_group",
            {"group_id": 4, "scope": "blobs", "search": "TODO"},
            FakeResponse(200, json_body=[{"path": "a.py"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/groups/4/search")
        assert kwargs["params"] == {"scope": "blobs", "search": "TODO"}
        assert result["results"] == [{"path": "a.py"}]


class TestMembers:
    def test_list_group_members_inherited(self):
        session, result = _run(
            "gitlab.list_group_members",
            {"group_id": 4, "include_inherited": True, "user_ids": [1, 2]},
            FakeResponse(
                200, json_body=[{"id": 1, "username": "a", "access_level": 30}]
            ),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/groups/4/members/all")
        assert kwargs["params"] == {"user_ids[]": [1, 2]}
        assert result["members"][0]["access_level"] == 30

    def test_add_project_member(self):
        session, result = _run(
            "gitlab.add_project_member",
            {
                "project_id": 1,
                "user_id": 9,
                "access_level": 30,
                "expires_at": "2027-01-01",
            },
            FakeResponse(201, json_body={"id": 9, "access_level": 30}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/members")
        assert kwargs["json"] == {
            "user_id": 9,
            "access_level": 30,
            "expires_at": "2027-01-01",
        }
        assert result["member"]["id"] == 9

    def test_update_group_member(self):
        session, _ = _run(
            "gitlab.update_group_member",
            {"group_id": 4, "user_id": 9, "access_level": 40},
            FakeResponse(200, json_body={"id": 9, "access_level": 40}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/groups/4/members/9")
        assert kwargs["json"] == {"access_level": 40}

    def test_add_group_member_and_list_project_members(self):
        session, _ = _run(
            "gitlab.add_group_member",
            {"group_id": 4, "user_id": 9, "access_level": 20},
            FakeResponse(201, json_body={"id": 9}),
        )
        assert _sent(session)[1].endswith("/groups/4/members")
        session, _ = _run(
            "gitlab.list_project_members",
            {"project_id": 1, "query": "ali"},
            FakeResponse(200, json_body=[]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/members")
        assert kwargs["params"] == {"query": "ali"}

    def test_update_project_member(self):
        session, _ = _run(
            "gitlab.update_project_member",
            {"project_id": 1, "user_id": 9, "access_level": 20},
            FakeResponse(200, json_body={"id": 9}),
        )
        assert _sent(session)[1].endswith("/projects/1/members/9")

    def test_remove_members(self):
        session, result = _run(
            "gitlab.remove_project_member",
            {"project_id": 1, "user_id": 9},
            FakeResponse(204),
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/projects/1/members/9")
        assert result == {"removed": True, "user_id": 9}
        session, _ = _run(
            "gitlab.remove_group_member",
            {"group_id": 4, "user_id": 9},
            FakeResponse(204),
        )
        assert _sent(session)[1].endswith("/groups/4/members/9")

    def test_add_member_requires_access_level(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.add_group_member", {"group_id": 4, "user_id": 9})
        assert exc.value.code == BAD_REQUEST


class TestUsersAndNamespaces:
    def test_list_users(self):
        session, result = _run(
            "gitlab.list_users",
            {"search": "amy", "active": True},
            FakeResponse(200, json_body=[{"id": 1, "username": "amy"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/api/v4/users")
        assert kwargs["params"] == {"search": "amy", "active": "true"}
        assert result["users"][0]["username"] == "amy"

    def test_get_user(self):
        session, result = _run(
            "gitlab.get_user",
            {"user_id": 1},
            FakeResponse(200, json_body={"id": 1, "username": "amy", "bio": "hi"}),
        )
        assert _sent(session)[1].endswith("/users/1")
        assert result["user"]["bio"] == "hi"

    def test_list_user_projects(self):
        session, result = _run(
            "gitlab.list_user_projects",
            {"user_id": "amy"},
            FakeResponse(200, json_body=[{"id": 3}]),
        )
        assert _sent(session)[1].endswith("/users/amy/projects")
        assert result["projects"][0]["id"] == 3

    def test_namespaces(self):
        session, result = _run(
            "gitlab.list_namespaces",
            {"owned_only": True},
            FakeResponse(
                200, json_body=[{"id": 2, "kind": "group", "full_path": "eng"}]
            ),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/api/v4/namespaces")
        assert kwargs["params"] == {"owned_only": "true"}
        assert result["namespaces"][0]["kind"] == "group"
        session, result = _run(
            "gitlab.get_namespace",
            {"namespace_id": "eng/platform"},
            FakeResponse(200, json_body={"id": 5}),
        )
        assert _sent(session)[1].endswith("/namespaces/eng%2Fplatform")
        assert result["namespace"]["id"] == 5

    def test_events(self):
        event = {"id": 1, "action_name": "pushed to", "author_username": "amy"}
        session, result = _run(
            "gitlab.list_events",
            {"action": "pushed", "after": "2026-01-01"},
            FakeResponse(200, json_body=[event]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/api/v4/events")
        assert kwargs["params"] == {"action": "pushed", "after": "2026-01-01"}
        assert result["events"][0]["author"] == "amy"
        session, _ = _run(
            "gitlab.list_project_events",
            {"project_id": 1, "target_type": "issue"},
            FakeResponse(200, json_body=[event]),
        )
        assert _sent(session)[1].endswith("/projects/1/events")
        session, _ = _run(
            "gitlab.list_user_events",
            {"user_id": 7},
            FakeResponse(200, json_body=[event]),
        )
        assert _sent(session)[1].endswith("/users/7/events")


# --- Labels and milestones ---


class TestLabels:
    @pytest.mark.parametrize(
        "prefix,owner,base",
        [
            ("", {"project_id": 1}, "/projects/1"),
            ("group_", {"group_id": 4}, "/groups/4"),
        ],
    )
    def test_label_crud(self, prefix, owner, base):
        session, result = _run(
            f"gitlab.list_{prefix}labels",
            {**owner, "with_counts": True},
            FakeResponse(200, json_body=[{"id": 1, "name": "bug", "color": "#f00"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith(f"{base}/labels")
        assert kwargs["params"] == {"with_counts": "true"}
        assert result["labels"][0]["name"] == "bug"

        session, _ = _run(
            f"gitlab.get_{prefix}label",
            {**owner, "label_id": "needs review"},
            FakeResponse(200, json_body={"id": 1}),
        )
        assert _sent(session)[1].endswith(f"{base}/labels/needs%20review")

        session, result = _run(
            f"gitlab.create_{prefix}label",
            {**owner, "name": "p1", "color": "#ff0000", "priority": 1},
            FakeResponse(201, json_body={"id": 2, "name": "p1"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"name": "p1", "color": "#ff0000", "priority": 1}
        assert result["label"]["id"] == 2

        session, _ = _run(
            f"gitlab.update_{prefix}label",
            {**owner, "label_id": 2, "new_name": "P1"},
            FakeResponse(200, json_body={"id": 2}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith(f"{base}/labels/2")
        assert kwargs["json"] == {"new_name": "P1"}

        session, result = _run(
            f"gitlab.delete_{prefix}label", {**owner, "label_id": 2}, FakeResponse(204)
        )
        assert _sent(session)[0] == "DELETE"
        assert result["deleted"] is True

    def test_create_label_requires_color(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.create_label", {"project_id": 1, "name": "x"})
        assert exc.value.code == BAD_REQUEST


class TestMilestones:
    @pytest.mark.parametrize(
        "prefix,owner,base",
        [
            ("", {"project_id": 1}, "/projects/1"),
            ("group_", {"group_id": 4}, "/groups/4"),
        ],
    )
    def test_milestone_crud(self, prefix, owner, base):
        session, result = _run(
            f"gitlab.list_{prefix}milestones",
            {**owner, "state": "active", "iids": [1, 2]},
            FakeResponse(200, json_body=[{"id": 10, "title": "v1"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith(f"{base}/milestones")
        assert kwargs["params"] == {"state": "active", "iids[]": [1, 2]}
        assert result["milestones"][0]["title"] == "v1"

        session, _ = _run(
            f"gitlab.get_{prefix}milestone",
            {**owner, "milestone_id": 10},
            FakeResponse(200, json_body={"id": 10}),
        )
        assert _sent(session)[1].endswith(f"{base}/milestones/10")

        session, _ = _run(
            f"gitlab.create_{prefix}milestone",
            {**owner, "title": "v2", "due_date": "2026-12-01"},
            FakeResponse(201, json_body={"id": 11}),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"title": "v2", "due_date": "2026-12-01"}

        session, _ = _run(
            f"gitlab.update_{prefix}milestone",
            {**owner, "milestone_id": 11, "state_event": "close"},
            FakeResponse(200, json_body={"id": 11, "state": "closed"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"state_event": "close"}

        session, result = _run(
            f"gitlab.delete_{prefix}milestone",
            {**owner, "milestone_id": 11},
            FakeResponse(204),
        )
        assert _sent(session)[0] == "DELETE"
        assert result["milestone_id"] == 11

    def test_milestone_items(self):
        session, result = _run(
            "gitlab.list_milestone_issues",
            {"project_id": 1, "milestone_id": 10},
            FakeResponse(200, json_body=[{"iid": 3}]),
        )
        assert _sent(session)[1].endswith("/projects/1/milestones/10/issues")
        assert result["issues"][0]["iid"] == 3
        session, result = _run(
            "gitlab.list_milestone_merge_requests",
            {"project_id": 1, "milestone_id": 10},
            FakeResponse(200, json_body=[{"iid": 4}]),
        )
        assert _sent(session)[1].endswith("/projects/1/milestones/10/merge_requests")
        assert result["merge_requests"][0]["iid"] == 4


# --- Project management ---


class TestProjectManagement:
    def test_create_project(self):
        session, result = _run(
            "gitlab.create_project",
            {
                "name": "svc",
                "namespace_id": 4,
                "visibility": "private",
                "initialize_with_readme": True,
                "topics": ["go"],
            },
            FakeResponse(201, json_body={"id": 30, "name": "svc"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/api/v4/projects")
        assert kwargs["json"] == {
            "name": "svc",
            "namespace_id": 4,
            "initialize_with_readme": True,
            "visibility": "private",
            "topics": ["go"],
        }
        assert result["project"]["id"] == 30

    def test_create_project_requires_name_or_path(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.create_project", {"visibility": "private"})
        assert exc.value.code == BAD_REQUEST

    def test_update_project(self):
        session, _ = _run(
            "gitlab.update_project",
            {"project_id": 1, "merge_method": "ff", "squash_option": "always"},
            FakeResponse(200, json_body={"id": 1}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/projects/1")
        assert kwargs["json"] == {"merge_method": "ff", "squash_option": "always"}

    def test_delete_project(self):
        session, result = _run(
            "gitlab.delete_project",
            {"project_id": "grp/old"},
            FakeResponse(202, json_body={"message": "202 Accepted"}),
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/projects/grp%2Fold")
        assert result["accepted"] is True

    def test_fork_project(self):
        session, _ = _run(
            "gitlab.fork_project",
            {"project_id": 1, "namespace_path": "me", "name": "fork"},
            FakeResponse(201, json_body={"id": 31}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/fork")
        assert kwargs["json"] == {"namespace_path": "me", "name": "fork"}

    def test_list_project_forks(self):
        session, result = _run(
            "gitlab.list_project_forks",
            {"project_id": 1},
            FakeResponse(200, json_body=[{"id": 31}]),
        )
        assert _sent(session)[1].endswith("/projects/1/forks")
        assert result["projects"][0]["id"] == 31

    @pytest.mark.parametrize("action", ["star", "unstar", "archive", "unarchive"])
    def test_project_actions(self, action):
        session, result = _run(
            f"gitlab.{action}_project",
            {"project_id": 1},
            FakeResponse(201, json_body={"id": 1, "archived": action == "archive"}),
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith(f"/projects/1/{action}")
        assert result["action"] == action

    def test_star_already_starred_is_not_an_error(self):
        session, result = _run(
            "gitlab.star_project", {"project_id": 1}, FakeResponse(304)
        )
        assert _sent(session)[1].endswith("/projects/1/star")
        assert result["action"] == "star"

    def test_list_project_starrers(self):
        session, result = _run(
            "gitlab.list_project_starrers",
            {"project_id": 1},
            FakeResponse(
                200, json_body=[{"starred_since": "t", "user": {"username": "amy"}}]
            ),
        )
        assert _sent(session)[1].endswith("/projects/1/starrers")
        assert result["starrers"][0]["user"]["username"] == "amy"

    def test_transfer_project(self):
        session, _ = _run(
            "gitlab.transfer_project",
            {"project_id": 1, "namespace": "new-group"},
            FakeResponse(200, json_body={"id": 1}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/projects/1/transfer")
        assert kwargs["json"] == {"namespace": "new-group"}

    def test_list_project_languages(self):
        session, result = _run(
            "gitlab.list_project_languages",
            {"project_id": 1},
            FakeResponse(200, json_body={"Python": 80.5, "Shell": 19.5}),
        )
        assert _sent(session)[1].endswith("/projects/1/languages")
        assert result["languages"]["Python"] == 80.5

    def test_share_and_unshare(self):
        session, result = _run(
            "gitlab.share_project_with_group",
            {"project_id": 1, "group_id": 4, "group_access": 30},
            FakeResponse(201, json_body={"id": 2, "group_id": 4, "group_access": 30}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/share")
        assert kwargs["json"] == {"group_id": 4, "group_access": 30}
        assert result["share"]["group_access"] == 30
        session, result = _run(
            "gitlab.unshare_project_with_group",
            {"project_id": 1, "group_id": 4},
            FakeResponse(204),
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/projects/1/share/4")


# --- Webhooks, variables, keys, tokens ---


class TestProjectHooks:
    def test_list_hooks_scrubs_token(self):
        session, result = _run(
            "gitlab.list_project_hooks",
            {"project_id": 1},
            FakeResponse(
                200,
                json_body=[
                    {
                        "id": 3,
                        "url": "https://x.example.com",
                        "push_events": True,
                        "token": "s3cret",
                    }
                ],
            ),
        )
        assert _sent(session)[1].endswith("/projects/1/hooks")
        hook = result["hooks"][0]
        assert hook["push_events"] is True
        assert "token" not in hook

    def test_get_hook(self):
        session, result = _run(
            "gitlab.get_project_hook",
            {"project_id": 1, "hook_id": 3},
            FakeResponse(200, json_body={"id": 3, "url": "https://x.example.com"}),
        )
        assert _sent(session)[1].endswith("/projects/1/hooks/3")
        assert result["hook"]["id"] == 3

    def test_create_hook_sends_token_but_does_not_return_it(self):
        session, result = _run(
            "gitlab.create_project_hook",
            {
                "project_id": 1,
                "url": "https://x.example.com",
                "token": "s3cret",
                "merge_requests_events": True,
            },
            FakeResponse(
                201,
                json_body={"id": 4, "url": "https://x.example.com", "token": "s3cret"},
            ),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {
            "url": "https://x.example.com",
            "token": "s3cret",
            "merge_requests_events": True,
        }
        assert "token" not in result["hook"]

    def test_update_hook(self):
        session, _ = _run(
            "gitlab.update_project_hook",
            {"project_id": 1, "hook_id": 4, "url": "https://y.example.com"},
            FakeResponse(200, json_body={"id": 4}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/projects/1/hooks/4")
        assert kwargs["json"] == {"url": "https://y.example.com"}

    def test_delete_and_test_hook(self):
        session, result = _run(
            "gitlab.delete_project_hook",
            {"project_id": 1, "hook_id": 4},
            FakeResponse(204),
        )
        assert _sent(session)[0] == "DELETE"
        assert result["hook_id"] == 4
        session, result = _run(
            "gitlab.test_project_hook",
            {"project_id": 1, "hook_id": 4, "trigger": "push_events"},
            FakeResponse(201, json_body={"message": "201 Created"}),
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/hooks/4/test/push_events")
        assert result["sent"] is True


class TestVariables:
    @pytest.mark.parametrize(
        "prefix,owner,base",
        [
            ("project", {"project_id": 1}, "/projects/1"),
            ("group", {"group_id": 4}, "/groups/4"),
        ],
    )
    def test_variable_crud_never_returns_value(self, prefix, owner, base):
        var = {"key": "API_KEY", "value": "hunter2", "masked": True}
        session, result = _run(
            f"gitlab.list_{prefix}_variables",
            owner,
            FakeResponse(200, json_body=[var]),
        )
        assert _sent(session)[1].endswith(f"{base}/variables")
        assert result["variables"][0]["key"] == "API_KEY"
        assert "value" not in result["variables"][0]

        session, result = _run(
            f"gitlab.get_{prefix}_variable",
            {**owner, "key": "API_KEY", "environment_scope": "prod"},
            FakeResponse(200, json_body=var),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith(f"{base}/variables/API_KEY")
        assert kwargs["params"] == {"filter[environment_scope]": "prod"}
        assert "value" not in result["variable"]

        session, result = _run(
            f"gitlab.create_{prefix}_variable",
            {**owner, "key": "API_KEY", "value": "hunter2", "protected": True},
            FakeResponse(201, json_body=var),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {
            "key": "API_KEY",
            "value": "hunter2",
            "protected": True,
        }
        assert "value" not in result["variable"]

        session, _ = _run(
            f"gitlab.update_{prefix}_variable",
            {**owner, "key": "API_KEY", "masked": False},
            FakeResponse(200, json_body=var),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"masked": False}

        session, result = _run(
            f"gitlab.delete_{prefix}_variable",
            {**owner, "key": "API_KEY"},
            FakeResponse(204),
        )
        assert _sent(session)[0] == "DELETE"
        assert result == {"deleted": True, "key": "API_KEY"}

    def test_create_variable_allows_empty_value(self):
        session, _ = _run(
            "gitlab.create_project_variable",
            {"project_id": 1, "key": "EMPTY", "value": ""},
            FakeResponse(201, json_body={"key": "EMPTY"}),
        )
        assert _sent(session)[2]["json"] == {"key": "EMPTY", "value": ""}


class TestDeployKeysAndTokens:
    def test_deploy_keys(self):
        session, result = _run(
            "gitlab.list_deploy_keys",
            {"project_id": 1},
            FakeResponse(200, json_body=[{"id": 2, "title": "ci", "can_push": False}]),
        )
        assert _sent(session)[1].endswith("/projects/1/deploy_keys")
        assert result["deploy_keys"][0]["title"] == "ci"

        session, _ = _run(
            "gitlab.create_deploy_key",
            {
                "project_id": 1,
                "title": "ci",
                "key": "ssh-ed25519 AAAA",
                "can_push": True,
            },
            FakeResponse(201, json_body={"id": 3}),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {
            "title": "ci",
            "key": "ssh-ed25519 AAAA",
            "can_push": True,
        }

        session, _ = _run(
            "gitlab.delete_deploy_key",
            {"project_id": 1, "key_id": 3},
            FakeResponse(204),
        )
        assert _sent(session)[1].endswith("/projects/1/deploy_keys/3")

        session, _ = _run(
            "gitlab.enable_deploy_key",
            {"project_id": 1, "key_id": 3},
            FakeResponse(201, json_body={"id": 3}),
        )
        assert _sent(session)[1].endswith("/projects/1/deploy_keys/3/enable")

    def test_deploy_tokens_scrub_secret(self):
        session, result = _run(
            "gitlab.list_deploy_tokens",
            {"project_id": 1, "active": True},
            FakeResponse(200, json_body=[{"id": 5, "name": "reg", "token": "gldt-x"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/deploy_tokens")
        assert kwargs["params"] == {"active": "true"}
        assert "token" not in result["deploy_tokens"][0]

        session, result = _run(
            "gitlab.revoke_deploy_token",
            {"project_id": 1, "token_id": 5},
            FakeResponse(204),
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/projects/1/deploy_tokens/5")
        assert result["revoked"] is True

    @pytest.mark.parametrize(
        "prefix,owner,base",
        [
            ("project", {"project_id": 1}, "/projects/1"),
            ("group", {"group_id": 4}, "/groups/4"),
        ],
    )
    def test_access_tokens(self, prefix, owner, base):
        session, result = _run(
            f"gitlab.list_{prefix}_access_tokens",
            {**owner, "state": "active"},
            FakeResponse(
                200,
                json_body=[{"id": 8, "name": "bot", "scopes": ["api"], "token": "x"}],
            ),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith(f"{base}/access_tokens")
        assert kwargs["params"] == {"state": "active"}
        assert result["access_tokens"][0]["scopes"] == ["api"]
        assert "token" not in result["access_tokens"][0]

        session, result = _run(
            f"gitlab.revoke_{prefix}_access_token",
            {**owner, "token_id": 8},
            FakeResponse(204),
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith(f"{base}/access_tokens/8")
        assert result["revoked"] is True


# --- CI/CD ---

P = {"project_id": 1}


class TestCiJobsAndPipelines:
    def test_list_project_jobs(self):
        session, result = _run(
            "gitlab.list_project_jobs",
            {**P, "scope": ["failed"]},
            FakeResponse(200, json_body=[{"id": 9, "status": "failed"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/jobs")
        assert kwargs["params"] == {"scope[]": ["failed"]}
        assert result["jobs"][0]["status"] == "failed"

    def test_erase_job(self):
        session, result = _run(
            "gitlab.erase_job",
            {**P, "job_id": 9},
            FakeResponse(201, json_body={"id": 9, "status": "success"}),
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith("/jobs/9/erase")
        assert result["job"]["id"] == 9

    def test_list_pipeline_bridges(self):
        session, result = _run(
            "gitlab.list_pipeline_bridges",
            {**P, "pipeline_id": 4},
            FakeResponse(
                200,
                json_body=[
                    {"id": 1, "name": "deploy", "downstream_pipeline": {"id": 99}}
                ],
            ),
        )
        assert _sent(session)[1].endswith("/pipelines/4/bridges")
        assert result["bridges"][0]["downstream_pipeline"]["id"] == 99

    def test_delete_pipeline(self):
        session, result = _run(
            "gitlab.delete_pipeline", {**P, "pipeline_id": 4}, FakeResponse(204)
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/projects/1/pipelines/4")
        assert result["pipeline_id"] == 4

    def test_get_latest_pipeline(self):
        session, result = _run(
            "gitlab.get_latest_pipeline",
            {**P, "ref": "main"},
            FakeResponse(200, json_body={"id": 50, "status": "running"}),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/pipelines/latest")
        assert kwargs["params"] == {"ref": "main"}
        assert result["pipeline"]["id"] == 50

    def test_get_pipeline_variables_scrubs_value(self):
        session, result = _run(
            "gitlab.get_pipeline_variables",
            {**P, "pipeline_id": 4},
            FakeResponse(
                200,
                json_body=[
                    {"key": "DEPLOY", "value": "yes", "variable_type": "env_var"}
                ],
            ),
        )
        assert _sent(session)[1].endswith("/pipelines/4/variables")
        assert result["variables"][0]["key"] == "DEPLOY"
        assert "value" not in result["variables"][0]

    def test_get_pipeline_test_report_summary(self):
        session, result = _run(
            "gitlab.get_pipeline_test_report_summary",
            {**P, "pipeline_id": 4},
            FakeResponse(
                200,
                json_body={
                    "total": {"count": 3, "failed": 1},
                    "test_suites": [{"name": "rspec", "failed_count": 1}],
                },
            ),
        )
        assert _sent(session)[1].endswith("/pipelines/4/test_report_summary")
        assert result["total"]["failed"] == 1
        assert result["test_suites"][0]["failed_count"] == 1


class TestPipelineSchedules:
    def test_schedule_crud(self):
        sched = {
            "id": 3,
            "cron": "0 3 * * *",
            "variables": [{"key": "A", "value": "s"}],
        }
        session, result = _run(
            "gitlab.list_pipeline_schedules",
            {**P, "scope": "active"},
            FakeResponse(200, json_body=[sched]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/pipeline_schedules")
        assert kwargs["params"] == {"scope": "active"}
        assert "value" not in result["schedules"][0]["variables"][0]

        session, result = _run(
            "gitlab.get_pipeline_schedule",
            {**P, "schedule_id": 3},
            FakeResponse(200, json_body={**sched, "last_pipeline": {"id": 7}}),
        )
        assert _sent(session)[1].endswith("/pipeline_schedules/3")
        assert result["schedule"]["last_pipeline"]["id"] == 7

        session, _ = _run(
            "gitlab.create_pipeline_schedule",
            {**P, "description": "nightly", "ref": "main", "cron": "0 3 * * *"},
            FakeResponse(201, json_body=sched),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {
            "description": "nightly",
            "ref": "main",
            "cron": "0 3 * * *",
        }

        session, _ = _run(
            "gitlab.update_pipeline_schedule",
            {**P, "schedule_id": 3, "active": False},
            FakeResponse(200, json_body=sched),
        )
        method, _, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"active": False}

        session, _ = _run(
            "gitlab.delete_pipeline_schedule",
            {**P, "schedule_id": 3},
            FakeResponse(204),
        )
        assert _sent(session)[0] == "DELETE"

        session, result = _run(
            "gitlab.play_pipeline_schedule",
            {**P, "schedule_id": 3},
            FakeResponse(201, json_body={"message": "201 Created"}),
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith("/pipeline_schedules/3/play")
        assert result["started"] is True

    def test_triggers_scrub_token(self):
        session, result = _run(
            "gitlab.list_pipeline_triggers",
            P,
            FakeResponse(
                200, json_body=[{"id": 2, "description": "ext", "token": "glptt-x"}]
            ),
        )
        assert _sent(session)[1].endswith("/projects/1/triggers")
        assert "token" not in result["triggers"][0]
        session, _ = _run(
            "gitlab.delete_pipeline_trigger",
            {**P, "trigger_id": 2},
            FakeResponse(204),
        )
        assert _sent(session)[1].endswith("/projects/1/triggers/2")


class TestCiLint:
    def test_lint_content_posts(self):
        session, result = _run(
            "gitlab.lint_ci_config",
            {**P, "content": "test:\n  script: echo", "dry_run": True},
            FakeResponse(200, json_body={"valid": True, "errors": [], "warnings": []}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/ci/lint")
        assert kwargs["json"] == {"content": "test:\n  script: echo", "dry_run": True}
        assert result["valid"] is True

    def test_lint_project_file_gets(self):
        session, result = _run(
            "gitlab.lint_ci_config",
            {**P, "content_ref": "main"},
            FakeResponse(200, json_body={"valid": False, "errors": ["bad"]}),
        )
        method, _, kwargs = _sent(session)
        assert method == "GET"
        assert kwargs["params"] == {"content_ref": "main"}
        assert result["errors"] == ["bad"]


class TestEnvironmentsAndDeployments:
    def test_environment_crud(self):
        env = {
            "id": 2,
            "name": "prod",
            "last_deployment": {"id": 8, "status": "success"},
        }
        session, result = _run(
            "gitlab.list_environments",
            {**P, "states": "available"},
            FakeResponse(200, json_body=[env]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/environments")
        assert kwargs["params"] == {"states": "available"}
        assert result["environments"][0]["last_deployment"]["status"] == "success"

        session, _ = _run(
            "gitlab.get_environment",
            {**P, "environment_id": 2},
            FakeResponse(200, json_body=env),
        )
        assert _sent(session)[1].endswith("/environments/2")

        session, _ = _run(
            "gitlab.create_environment",
            {**P, "name": "staging", "tier": "staging"},
            FakeResponse(201, json_body={"id": 3}),
        )
        assert _sent(session)[2]["json"] == {"name": "staging", "tier": "staging"}

        session, _ = _run(
            "gitlab.update_environment",
            {**P, "environment_id": 3, "external_url": "https://s.example.com"},
            FakeResponse(200, json_body={"id": 3}),
        )
        method, _, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"external_url": "https://s.example.com"}

        session, _ = _run(
            "gitlab.stop_environment",
            {**P, "environment_id": 3, "force": True},
            FakeResponse(200, json_body={"id": 3, "state": "stopped"}),
        )
        method, url, kwargs = _sent(session)
        assert url.endswith("/environments/3/stop")
        assert kwargs["json"] == {"force": True}

        session, result = _run(
            "gitlab.delete_environment",
            {**P, "environment_id": 3},
            FakeResponse(204),
        )
        assert _sent(session)[0] == "DELETE"
        assert result["environment_id"] == 3

    def test_deployments(self):
        dep = {"id": 8, "status": "success", "environment": {"name": "prod"}}
        session, result = _run(
            "gitlab.list_deployments",
            {**P, "environment": "prod", "status": "success"},
            FakeResponse(200, json_body=[dep]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/deployments")
        assert kwargs["params"] == {"environment": "prod", "status": "success"}
        assert result["deployments"][0]["environment"] == "prod"

        session, _ = _run(
            "gitlab.get_deployment",
            {**P, "deployment_id": 8},
            FakeResponse(200, json_body=dep),
        )
        assert _sent(session)[1].endswith("/deployments/8")

        session, _ = _run(
            "gitlab.create_deployment",
            {
                **P,
                "environment": "prod",
                "sha": "abc",
                "ref": "main",
                "status": "running",
            },
            FakeResponse(201, json_body=dep),
        )
        assert _sent(session)[2]["json"] == {
            "environment": "prod",
            "sha": "abc",
            "ref": "main",
            "tag": False,
            "status": "running",
        }

        session, _ = _run(
            "gitlab.update_deployment",
            {**P, "deployment_id": 8, "status": "success"},
            FakeResponse(200, json_body=dep),
        )
        method, _, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"status": "success"}


class TestRunners:
    def test_runners(self):
        session, result = _run(
            "gitlab.list_project_runners",
            {**P, "status": "online"},
            FakeResponse(200, json_body=[{"id": 1, "runner_type": "project_type"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/runners")
        assert kwargs["params"] == {"status": "online"}
        assert result["runners"][0]["runner_type"] == "project_type"

        session, _ = _run(
            "gitlab.list_runners", {"paused": False}, FakeResponse(200, json_body=[])
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/api/v4/runners")
        assert kwargs["params"] == {"paused": "false"}

        session, result = _run(
            "gitlab.get_runner",
            {"runner_id": 1},
            FakeResponse(
                200, json_body={"id": 1, "tag_list": ["docker"], "projects": []}
            ),
        )
        assert _sent(session)[1].endswith("/runners/1")
        assert result["runner"]["tag_list"] == ["docker"]


# --- Releases, wikis, snippets ---

REL = {"project_id": 1, "tag_name": "v1.0"}


class TestReleaseWrites:
    def test_update_release(self):
        session, result = _run(
            "gitlab.update_release",
            {**REL, "description": "notes", "milestones": []},
            FakeResponse(200, json_body={"tag_name": "v1.0", "description": "notes"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/projects/1/releases/v1.0")
        assert kwargs["json"] == {"description": "notes", "milestones": []}
        assert result["release"]["description"] == "notes"

    def test_update_release_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.update_release", REL)
        assert exc.value.code == BAD_REQUEST

    def test_delete_release(self):
        session, result = _run(
            "gitlab.delete_release",
            REL,
            FakeResponse(200, json_body={"tag_name": "v1.0"}),
        )
        assert _sent(session)[0] == "DELETE"
        assert result == {"deleted": True, "tag_name": "v1.0"}

    def test_release_links(self):
        link = {"id": 2, "name": "bin", "url": "https://x.example.com/a.zip"}
        session, result = _run(
            "gitlab.list_release_links", REL, FakeResponse(200, json_body=[link])
        )
        assert _sent(session)[1].endswith("/releases/v1.0/assets/links")
        assert result["links"][0]["name"] == "bin"

        session, _ = _run(
            "gitlab.create_release_link",
            {**REL, "name": "bin", "url": link["url"], "link_type": "package"},
            FakeResponse(201, json_body=link),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {
            "name": "bin",
            "url": link["url"],
            "link_type": "package",
        }

        session, _ = _run(
            "gitlab.update_release_link",
            {**REL, "link_id": 2, "name": "binary"},
            FakeResponse(200, json_body=link),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/assets/links/2")
        assert kwargs["json"] == {"name": "binary"}

        session, result = _run(
            "gitlab.delete_release_link",
            {**REL, "link_id": 2},
            FakeResponse(200, json_body=link),
        )
        assert _sent(session)[0] == "DELETE"
        assert result["link_id"] == 2

    def test_list_group_releases(self):
        session, result = _run(
            "gitlab.list_group_releases",
            {"group_id": 4, "sort": "desc"},
            FakeResponse(200, json_body=[{"tag_name": "v2"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/groups/4/releases")
        assert kwargs["params"] == {"sort": "desc"}
        assert result["releases"][0]["tag_name"] == "v2"


class TestWikis:
    def test_wiki_crud(self):
        page = {"slug": "guides/setup", "title": "setup", "content": "# hi"}
        session, result = _run(
            "gitlab.list_wiki_pages",
            {"project_id": 1, "with_content": True},
            FakeResponse(200, json_body=[page]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/wikis")
        assert kwargs["params"] == {"with_content": "true"}
        assert result["pages"][0]["slug"] == "guides/setup"

        session, _ = _run(
            "gitlab.get_wiki_page",
            {"project_id": 1, "slug": "guides/setup"},
            FakeResponse(200, json_body=page),
        )
        assert _sent(session)[1].endswith("/wikis/guides%2Fsetup")

        session, _ = _run(
            "gitlab.create_wiki_page",
            {"project_id": 1, "title": "setup", "content": "# hi"},
            FakeResponse(201, json_body=page),
        )
        assert _sent(session)[2]["json"] == {"title": "setup", "content": "# hi"}

        session, _ = _run(
            "gitlab.update_wiki_page",
            {"project_id": 1, "slug": "setup", "content": "# new"},
            FakeResponse(200, json_body=page),
        )
        method, _, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"content": "# new"}

        session, result = _run(
            "gitlab.delete_wiki_page",
            {"project_id": 1, "slug": "setup"},
            FakeResponse(204),
        )
        assert _sent(session)[0] == "DELETE"
        assert result["slug"] == "setup"


class TestSnippetWrites:
    def test_update_snippet(self):
        files = [{"action": "update", "file_path": "a.py", "content": "x"}]
        session, _ = _run(
            "gitlab.update_snippet",
            {"snippet_id": 11, "files": files},
            FakeResponse(200, json_body={"id": 11}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/snippets/11")
        assert kwargs["json"] == {"files": files}

    def test_get_snippet_file(self):
        session, result = _run(
            "gitlab.get_snippet_file",
            {"snippet_id": 11, "file_path": "a.py"},
            FakeResponse(200, text="print(1)"),
        )
        assert _sent(session)[1].endswith("/snippets/11/files/HEAD/a.py/raw")
        assert result["content"] == "print(1)"

    def test_list_public_snippets(self):
        session, result = _run(
            "gitlab.list_public_snippets",
            {"per_page": 5},
            FakeResponse(200, json_body=[{"id": 1}]),
        )
        assert _sent(session)[1].endswith("/snippets/public")
        assert result["snippets"][0]["id"] == 1

    def test_project_snippet_crud(self):
        session, result = _run(
            "gitlab.list_project_snippets",
            {"project_id": 1},
            FakeResponse(200, json_body=[{"id": 5, "title": "t"}]),
        )
        assert _sent(session)[1].endswith("/projects/1/snippets")
        assert result["snippets"][0]["id"] == 5

        session, _ = _run(
            "gitlab.get_project_snippet",
            {"project_id": 1, "snippet_id": 5},
            FakeResponse(200, json_body={"id": 5}),
        )
        assert _sent(session)[1].endswith("/projects/1/snippets/5")

        files = [{"file_path": "a.sh", "content": "echo"}]
        session, _ = _run(
            "gitlab.create_project_snippet",
            {"project_id": 1, "title": "t", "files": files, "visibility": "private"},
            FakeResponse(201, json_body={"id": 6}),
        )
        assert _sent(session)[2]["json"] == {
            "title": "t",
            "files": files,
            "visibility": "private",
        }

        session, _ = _run(
            "gitlab.update_project_snippet",
            {"project_id": 1, "snippet_id": 6, "title": "t2"},
            FakeResponse(200, json_body={"id": 6}),
        )
        assert _sent(session)[0] == "PUT"

        session, result = _run(
            "gitlab.delete_project_snippet",
            {"project_id": 1, "snippet_id": 6},
            FakeResponse(204),
        )
        assert _sent(session)[0] == "DELETE"
        assert result["snippet_id"] == 6


# --- To-dos, reactions, account utilities ---


class TestTodos:
    def test_list_todos(self):
        session, result = _run(
            "gitlab.list_todos",
            {"state": "pending", "type": "MergeRequest"},
            FakeResponse(
                200,
                json_body=[
                    {
                        "id": 1,
                        "action_name": "review_requested",
                        "target": {"iid": 5, "title": "x"},
                        "project": {"path_with_namespace": "a/b"},
                    }
                ],
            ),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/api/v4/todos")
        assert kwargs["params"] == {"state": "pending", "type": "MergeRequest"}
        assert result["todos"][0]["target_iid"] == 5
        assert result["todos"][0]["project"] == "a/b"

    def test_create_todo(self):
        session, _ = _run(
            "gitlab.create_todo",
            {"project_id": 1, "target_type": "issues", "iid": 7},
            FakeResponse(201, json_body={"id": 2}),
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/issues/7/todo")

    def test_create_todo_rejects_snippets(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.create_todo",
                {"project_id": 1, "target_type": "snippets", "iid": 1},
            )
        assert exc.value.code == BAD_REQUEST

    def test_mark_done(self):
        session, result = _run(
            "gitlab.mark_todo_done",
            {"todo_id": 2},
            FakeResponse(200, json_body={"id": 2, "state": "done"}),
        )
        assert _sent(session)[1].endswith("/todos/2/mark_as_done")
        assert result["todo"]["state"] == "done"
        session, result = _run("gitlab.mark_all_todos_done", {}, FakeResponse(204))
        assert _sent(session)[1].endswith("/todos/mark_as_done")
        assert result == {"done": True}


class TestAwardEmoji:
    def test_award_emoji_crud(self):
        session, result = _run(
            "gitlab.list_award_emoji",
            {"project_id": 1, "target_type": "merge_requests", "iid": 5},
            FakeResponse(
                200,
                json_body=[{"id": 3, "name": "thumbsup", "user": {"username": "a"}}],
            ),
        )
        assert _sent(session)[1].endswith("/projects/1/merge_requests/5/award_emoji")
        assert result["award_emoji"][0]["user"] == "a"

        session, _ = _run(
            "gitlab.create_award_emoji",
            {"project_id": 1, "target_type": "issues", "iid": 7, "name": "tada"},
            FakeResponse(201, json_body={"id": 4, "name": "tada"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/issues/7/award_emoji")
        assert kwargs["json"] == {"name": "tada"}

        session, result = _run(
            "gitlab.delete_award_emoji",
            {"project_id": 1, "target_type": "snippets", "iid": 2, "award_id": 4},
            FakeResponse(204),
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/projects/1/snippets/2/award_emoji/4")
        assert result["award_id"] == 4

    def test_award_emoji_rejects_unknown_target(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.list_award_emoji",
                {"project_id": 1, "target_type": "../users", "iid": 1},
            )
        assert exc.value.code == BAD_REQUEST


class TestAccountUtilities:
    def test_render_markdown(self):
        session, result = _run(
            "gitlab.render_markdown",
            {"text": "**hi**", "gfm": True},
            FakeResponse(201, json_body={"html": "<p><strong>hi</strong></p>"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/api/v4/markdown")
        assert kwargs["json"] == {"text": "**hi**", "gfm": True}
        assert result["html"].startswith("<p>")

    def test_get_metadata(self):
        session, result = _run(
            "gitlab.get_metadata",
            {},
            FakeResponse(200, json_body={"version": "18.5.0", "enterprise": True}),
        )
        assert _sent(session)[1].endswith("/api/v4/metadata")
        assert result["version"] == "18.5.0"

    def test_user_status(self):
        session, result = _run(
            "gitlab.get_user_status",
            {},
            FakeResponse(200, json_body={"emoji": "coffee", "message": "brb"}),
        )
        assert _sent(session)[1].endswith("/user/status")
        assert result["status"]["message"] == "brb"
        session, _ = _run(
            "gitlab.set_user_status",
            {"message": "out", "clear_status_after": "1_day"},
            FakeResponse(200, json_body={"message": "out"}),
        )
        method, _, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"message": "out", "clear_status_after": "1_day"}

    def test_list_my_ssh_keys(self):
        session, result = _run(
            "gitlab.list_my_ssh_keys",
            {},
            FakeResponse(
                200, json_body=[{"id": 1, "title": "laptop", "key": "ssh-ed25519 A"}]
            ),
        )
        assert _sent(session)[1].endswith("/user/keys")
        assert result["keys"][0]["title"] == "laptop"

    def test_list_topics(self):
        session, result = _run(
            "gitlab.list_topics",
            {"search": "go"},
            FakeResponse(200, json_body=[{"id": 1, "name": "golang"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/api/v4/topics")
        assert kwargs["params"] == {"search": "go"}
        assert result["topics"][0]["name"] == "golang"


class TestSubscriptionsAndEvents:
    @pytest.mark.parametrize(
        "cap,path",
        [
            ("gitlab.subscribe_issue", "/issues/4/subscribe"),
            ("gitlab.unsubscribe_issue", "/issues/4/unsubscribe"),
            ("gitlab.subscribe_merge_request", "/merge_requests/4/subscribe"),
            ("gitlab.unsubscribe_merge_request", "/merge_requests/4/unsubscribe"),
        ],
    )
    def test_subscription(self, cap, path):
        session, result = _run(
            cap,
            {**P, "iid": 4},
            FakeResponse(201, json_body={"iid": 4, "subscribed": True}),
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith(f"/projects/1{path}")
        assert result["changed"] is True
        assert result["subscribed"] is cap.startswith("gitlab.subscribe")

    def test_subscription_already_set_is_not_an_error(self):
        _, result = _run("gitlab.subscribe_issue", {**P, "iid": 4}, FakeResponse(304))
        assert result == {"subscribed": True, "changed": False, "iid": 4}

    def test_label_subscription(self):
        session, result = _run(
            "gitlab.subscribe_label",
            {**P, "label_id": "bug fix"},
            FakeResponse(201, json_body={"id": 9, "name": "bug fix"}),
        )
        assert _sent(session)[1].endswith("/projects/1/labels/bug%20fix/subscribe")
        assert result["label"]["subscribed"] is True
        session, result = _run(
            "gitlab.unsubscribe_label",
            {**P, "label_id": 9},
            FakeResponse(304),
        )
        assert _sent(session)[1].endswith("/labels/9/unsubscribe")
        assert result["label"] == {"name": 9, "subscribed": False}

    def test_resource_events(self):
        session, result = _run(
            "gitlab.list_issue_resource_events",
            {**P, "iid": 2, "event_type": "label", "per_page": 5},
            FakeResponse(
                200,
                json_body=[
                    {
                        "id": 1,
                        "action": "add",
                        "user": {"username": "al"},
                        "label": {"name": "bug"},
                    }
                ],
            ),
        )
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url.endswith("/projects/1/issues/2/resource_label_events")
        assert kwargs["params"] == {"per_page": 5}
        assert result["events"][0]["label"] == "bug"
        assert result["events"][0]["user"] == "al"

        session, _ = _run(
            "gitlab.list_merge_request_resource_events",
            {**P, "iid": 2, "event_type": "state"},
            FakeResponse(200, json_body=[]),
        )
        assert _sent(session)[1].endswith("/merge_requests/2/resource_state_events")

    def test_resource_events_rejects_unknown_type(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.list_issue_resource_events",
                {**P, "iid": 2, "event_type": "../x"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_reset_time(self):
        session, result = _run(
            "gitlab.reset_issue_spent_time",
            {**P, "iid": 3},
            FakeResponse(200, json_body={"time_estimate": 60, "total_time_spent": 0}),
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith("/issues/3/reset_spent_time")
        assert result["time_stats"]["total_time_spent"] == 0
        session, _ = _run(
            "gitlab.reset_merge_request_time_estimate",
            {**P, "iid": 3},
            FakeResponse(200, json_body={}),
        )
        assert _sent(session)[1].endswith("/merge_requests/3/reset_time_estimate")


class TestMergeRequestReviewExtras:
    def test_context_commits(self):
        session, result = _run(
            "gitlab.list_merge_request_context_commits",
            {**P, "iid": 5},
            FakeResponse(200, json_body=[{"id": "abc", "title": "t"}]),
        )
        assert _sent(session)[1].endswith("/merge_requests/5/context_commits")
        assert result["commits"][0]["id"] == "abc"

        session, _ = _run(
            "gitlab.add_merge_request_context_commits",
            {**P, "iid": 5, "commits": ["abc"]},
            FakeResponse(201, json_body=[{"id": "abc"}]),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"commits": ["abc"]}

        session, result = _run(
            "gitlab.remove_merge_request_context_commits",
            {**P, "iid": 5, "commits": ["abc"]},
            FakeResponse(204),
        )
        method, _, kwargs = _sent(session)
        assert method == "DELETE"
        assert kwargs["json"] == {"commits": ["abc"]}
        assert result["removed"] is True

    def test_versions(self):
        session, result = _run(
            "gitlab.list_merge_request_versions",
            {**P, "iid": 5},
            FakeResponse(200, json_body=[{"id": 11, "head_commit_sha": "h"}]),
        )
        assert _sent(session)[1].endswith("/merge_requests/5/versions")
        assert result["versions"][0]["head_commit_sha"] == "h"
        session, result = _run(
            "gitlab.get_merge_request_version",
            {**P, "iid": 5, "version_id": 11},
            FakeResponse(
                200,
                json_body={
                    "id": 11,
                    "commits": [{"id": "c"}],
                    "diffs": [{"new_path": "a.py", "diff": "+x"}],
                },
            ),
        )
        assert _sent(session)[1].endswith("/merge_requests/5/versions/11")
        assert result["version"]["commits"][0]["id"] == "c"
        assert result["version"]["diffs"][0]["new_path"] == "a.py"

    def test_dependencies(self):
        session, result = _run(
            "gitlab.list_merge_request_dependencies",
            {**P, "iid": 5},
            FakeResponse(
                200,
                json_body=[
                    {
                        "id": 2,
                        "blocking_merge_request": {"iid": 3, "title": "dep"},
                        "blocked_merge_request": {"id": 50},
                    }
                ],
            ),
        )
        assert _sent(session)[1].endswith("/merge_requests/5/blocks")
        dep = result["dependencies"][0]
        assert dep["blocking_merge_request"]["iid"] == 3
        assert dep["blocked_merge_request_id"] == 50

        session, _ = _run(
            "gitlab.create_merge_request_dependency",
            {**P, "iid": 5, "blocking_merge_request_id": 77},
            FakeResponse(201, json_body={"id": 3}),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["params"] == {"blocking_merge_request_id": 77}

        session, result = _run(
            "gitlab.delete_merge_request_dependency",
            {**P, "iid": 5, "block_id": 3},
            FakeResponse(204),
        )
        assert _sent(session)[1].endswith("/merge_requests/5/blocks/3")
        assert result == {"deleted": True, "block_id": 3}

    def test_reset_approvals(self):
        session, result = _run(
            "gitlab.reset_merge_request_approvals",
            {**P, "iid": 5},
            FakeResponse(202),
        )
        method, url, _ = _sent(session)
        assert method == "PUT"
        assert url.endswith("/merge_requests/5/reset_approvals")
        assert result["reset"] is True


class TestApprovalRules:
    def test_approval_settings(self):
        session, result = _run(
            "gitlab.get_project_approval_settings",
            P,
            FakeResponse(200, json_body={"reset_approvals_on_push": True}),
        )
        assert _sent(session)[1].endswith("/projects/1/approvals")
        assert result["settings"]["reset_approvals_on_push"] is True
        session, _ = _run(
            "gitlab.update_project_approval_settings",
            {**P, "merge_requests_author_approval": False},
            FakeResponse(201, json_body={}),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"merge_requests_author_approval": False}

    def test_update_approval_settings_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.update_project_approval_settings", P)
        assert exc.value.code == BAD_REQUEST

    def test_project_rules(self):
        rule = {
            "id": 4,
            "name": "sec",
            "approvals_required": 2,
            "users": [{"username": "al"}],
            "groups": [{"full_path": "g/sec"}],
            "protected_branches": [{"name": "main"}],
        }
        session, result = _run(
            "gitlab.list_project_approval_rules",
            P,
            FakeResponse(200, json_body=[rule]),
        )
        assert _sent(session)[1].endswith("/projects/1/approval_rules")
        assert result["rules"][0]["groups"] == ["g/sec"]
        assert result["rules"][0]["protected_branches"] == ["main"]

        session, _ = _run(
            "gitlab.get_project_approval_rule",
            {**P, "approval_rule_id": 4},
            FakeResponse(200, json_body=rule),
        )
        assert _sent(session)[1].endswith("/approval_rules/4")

        session, _ = _run(
            "gitlab.create_project_approval_rule",
            {**P, "name": "sec", "approvals_required": 2, "user_ids": [7]},
            FakeResponse(201, json_body=rule),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {
            "name": "sec",
            "approvals_required": 2,
            "user_ids": [7],
        }

        session, _ = _run(
            "gitlab.update_project_approval_rule",
            {**P, "approval_rule_id": 4, "approvals_required": 1},
            FakeResponse(200, json_body=rule),
        )
        method, _, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"approvals_required": 1}

        session, result = _run(
            "gitlab.delete_project_approval_rule",
            {**P, "approval_rule_id": 4},
            FakeResponse(204),
        )
        assert _sent(session)[0] == "DELETE"
        assert result == {"deleted": True, "approval_rule_id": 4}

    def test_merge_request_rules(self):
        session, _ = _run(
            "gitlab.list_merge_request_approval_rules",
            {**P, "iid": 8},
            FakeResponse(200, json_body=[]),
        )
        assert _sent(session)[1].endswith("/merge_requests/8/approval_rules")
        session, _ = _run(
            "gitlab.create_merge_request_approval_rule",
            {**P, "iid": 8, "name": "x", "approvals_required": 1},
            FakeResponse(201, json_body={"id": 1}),
        )
        assert _sent(session)[2]["json"] == {"name": "x", "approvals_required": 1}
        session, _ = _run(
            "gitlab.update_merge_request_approval_rule",
            {**P, "iid": 8, "approval_rule_id": 1, "name": "y"},
            FakeResponse(200, json_body={"id": 1}),
        )
        assert _sent(session)[1].endswith("/merge_requests/8/approval_rules/1")
        session, _ = _run(
            "gitlab.delete_merge_request_approval_rule",
            {**P, "iid": 8, "approval_rule_id": 1},
            FakeResponse(204),
        )
        assert _sent(session)[0] == "DELETE"


class TestCommitAndSnippetDiscussions:
    def test_commit_discussions(self):
        session, result = _run(
            "gitlab.list_commit_discussions",
            {**P, "sha": "abc"},
            FakeResponse(200, json_body=[{"id": "d1", "notes": [{"id": 1}]}]),
        )
        assert _sent(session)[1].endswith(
            "/projects/1/repository/commits/abc/discussions"
        )
        assert result["discussions"][0]["notes"][0]["id"] == 1
        session, _ = _run(
            "gitlab.create_commit_discussion",
            {**P, "sha": "abc", "body": "hm"},
            FakeResponse(201, json_body={"id": "d2", "notes": []}),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"body": "hm"}

    def test_snippet_notes(self):
        base = "/projects/1/snippets/6/notes"
        session, result = _run(
            "gitlab.list_project_snippet_notes",
            {**P, "snippet_id": 6, "sort": "asc"},
            FakeResponse(200, json_body=[{"id": 2, "body": "b"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith(base)
        assert kwargs["params"] == {"sort": "asc"}
        assert result["notes"][0]["body"] == "b"
        session, _ = _run(
            "gitlab.create_project_snippet_note",
            {**P, "snippet_id": 6, "body": "b"},
            FakeResponse(201, json_body={"id": 2}),
        )
        assert _sent(session)[2]["json"] == {"body": "b"}
        session, _ = _run(
            "gitlab.update_project_snippet_note",
            {**P, "snippet_id": 6, "note_id": 2, "body": "c"},
            FakeResponse(200, json_body={"id": 2}),
        )
        method, url, _ = _sent(session)
        assert method == "PUT"
        assert url.endswith(f"{base}/2")
        session, result = _run(
            "gitlab.delete_project_snippet_note",
            {**P, "snippet_id": 6, "note_id": 2},
            FakeResponse(204),
        )
        assert result == {"deleted": True, "note_id": 2}


class TestBoards:
    @pytest.mark.parametrize(
        "prefix,owner,base",
        [
            ("", P, "/projects/1/boards"),
            ("group_", {"group_id": "acme/web"}, "/groups/acme%2Fweb/boards"),
        ],
    )
    def test_board_crud(self, prefix, owner, base):
        board = {
            "id": 3,
            "name": "Dev",
            "labels": [{"name": "bug"}],
            "lists": [{"id": 8, "position": 0, "label": {"name": "doing"}}],
        }
        session, result = _run(
            f"gitlab.list_{prefix}boards",
            {**owner, "per_page": 10},
            FakeResponse(200, json_body=[board]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith(base)
        assert kwargs["params"] == {"per_page": 10}
        assert result["boards"][0]["lists"][0]["label"] == "doing"
        assert result["boards"][0]["labels"] == ["bug"]

        session, _ = _run(
            f"gitlab.get_{prefix}board",
            {**owner, "board_id": 3},
            FakeResponse(200, json_body=board),
        )
        assert _sent(session)[1].endswith(f"{base}/3")

        session, _ = _run(
            f"gitlab.create_{prefix}board",
            {**owner, "name": "Dev"},
            FakeResponse(201, json_body=board),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"name": "Dev"}

        session, _ = _run(
            f"gitlab.update_{prefix}board",
            {**owner, "board_id": 3, "labels": ["a", "b"], "hide_closed_list": True},
            FakeResponse(200, json_body=board),
        )
        method, _, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"labels": "a,b", "hide_closed_list": True}

        session, result = _run(
            f"gitlab.delete_{prefix}board",
            {**owner, "board_id": 3},
            FakeResponse(204),
        )
        assert result == {"deleted": True, "board_id": 3}

        session, result = _run(
            f"gitlab.list_{prefix}board_lists",
            {**owner, "board_id": 3},
            FakeResponse(200, json_body=[{"id": 8, "milestone": {"title": "v1"}}]),
        )
        assert _sent(session)[1].endswith(f"{base}/3/lists")
        assert result["lists"][0]["milestone"] == "v1"

        session, _ = _run(
            f"gitlab.create_{prefix}board_list",
            {**owner, "board_id": 3, "label_id": 12},
            FakeResponse(201, json_body={"id": 9}),
        )
        assert _sent(session)[2]["json"] == {"label_id": 12}

        session, _ = _run(
            f"gitlab.update_{prefix}board_list",
            {**owner, "board_id": 3, "list_id": 9, "position": 2},
            FakeResponse(200, json_body={"id": 9, "position": 2}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith(f"{base}/3/lists/9")
        assert kwargs["json"] == {"position": 2}

        session, result = _run(
            f"gitlab.delete_{prefix}board_list",
            {**owner, "board_id": 3, "list_id": 9},
            FakeResponse(204),
        )
        assert result == {"deleted": True, "list_id": 9}

    def test_create_board_list_needs_exactly_one_target(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.create_board_list",
                {**P, "board_id": 3, "label_id": 1, "milestone_id": 2},
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_board_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.update_board", {**P, "board_id": 3})
        assert exc.value.code == BAD_REQUEST


class TestIterations:
    def test_iterations(self):
        session, result = _run(
            "gitlab.list_iterations",
            {**P, "state": "current", "include_ancestors": True},
            FakeResponse(200, json_body=[{"id": 1, "title": "Sprint 1"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/iterations")
        assert kwargs["params"] == {"state": "current", "include_ancestors": "true"}
        assert result["iterations"][0]["title"] == "Sprint 1"
        session, _ = _run(
            "gitlab.list_group_iterations",
            {"group_id": 5},
            FakeResponse(200, json_body=[]),
        )
        assert _sent(session)[1].endswith("/groups/5/iterations")


class TestGroupWikis:
    def test_group_wiki_crud(self):
        session, result = _run(
            "gitlab.list_group_wiki_pages",
            {"group_id": 5, "with_content": True},
            FakeResponse(200, json_body=[{"slug": "home", "title": "Home"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/groups/5/wikis")
        assert kwargs["params"] == {"with_content": "true"}
        assert result["pages"][0]["slug"] == "home"

        session, _ = _run(
            "gitlab.get_group_wiki_page",
            {"group_id": 5, "slug": "guides/setup"},
            FakeResponse(200, json_body={"slug": "guides/setup"}),
        )
        assert _sent(session)[1].endswith("/groups/5/wikis/guides%2Fsetup")

        session, _ = _run(
            "gitlab.create_group_wiki_page",
            {"group_id": 5, "title": "Home", "content": "hi"},
            FakeResponse(201, json_body={"slug": "home"}),
        )
        assert _sent(session)[2]["json"] == {"title": "Home", "content": "hi"}

        session, _ = _run(
            "gitlab.update_group_wiki_page",
            {"group_id": 5, "slug": "home", "content": "bye"},
            FakeResponse(200, json_body={"slug": "home"}),
        )
        assert _sent(session)[0] == "PUT"

        session, result = _run(
            "gitlab.delete_group_wiki_page",
            {"group_id": 5, "slug": "home"},
            FakeResponse(204),
        )
        assert _sent(session)[1].endswith("/groups/5/wikis/home")
        assert result["deleted"] is True


OWNERS = [
    ("project_", "project", P, "/projects/1"),
    ("group_", "group", {"group_id": "acme"}, "/groups/acme"),
]


class TestBadges:
    @pytest.mark.parametrize("prefix,_name,owner,base", OWNERS)
    def test_badge_crud(self, prefix, _name, owner, base):
        badge = {"id": 2, "link_url": "https://l", "image_url": "https://i"}
        session, result = _run(
            f"gitlab.list_{prefix}badges",
            {**owner, "name": "cov"},
            FakeResponse(200, json_body=[badge]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith(f"{base}/badges")
        assert kwargs["params"] == {"name": "cov"}
        assert result["badges"][0]["link_url"] == "https://l"

        session, _ = _run(
            f"gitlab.get_{prefix}badge",
            {**owner, "badge_id": 2},
            FakeResponse(200, json_body=badge),
        )
        assert _sent(session)[1].endswith(f"{base}/badges/2")

        session, _ = _run(
            f"gitlab.create_{prefix}badge",
            {**owner, "link_url": "https://l", "image_url": "https://i"},
            FakeResponse(201, json_body=badge),
        )
        assert _sent(session)[2]["json"] == {
            "link_url": "https://l",
            "image_url": "https://i",
        }

        session, _ = _run(
            f"gitlab.update_{prefix}badge",
            {**owner, "badge_id": 2, "name": "x"},
            FakeResponse(200, json_body=badge),
        )
        method, _, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"name": "x"}

        session, result = _run(
            f"gitlab.delete_{prefix}badge",
            {**owner, "badge_id": 2},
            FakeResponse(204),
        )
        assert result == {"deleted": True, "badge_id": 2}


class TestPushRules:
    def test_get_push_rules_none(self):
        session, result = _run(
            "gitlab.get_project_push_rules", P, FakeResponse(200, json_body=None)
        )
        assert _sent(session)[1].endswith("/projects/1/push_rule")
        assert result == {"push_rules": None}

    def test_set_push_rules_creates_when_missing(self):
        session, result = _run(
            "gitlab.set_group_push_rules",
            {"group_id": 4, "prevent_secrets": True},
            FakeResponse(404, json_body={"message": "404 Not Found"}),
            FakeResponse(201, json_body={"id": 1, "prevent_secrets": True}),
        )
        calls = session.request.call_args_list
        assert calls[0].args[0] == "GET"
        assert calls[1].args[0] == "POST"
        assert calls[1].args[1].endswith("/groups/4/push_rule")
        assert calls[1].kwargs["json"] == {"prevent_secrets": True}
        assert result["push_rules"]["prevent_secrets"] is True

    def test_get_group_push_rules_404_means_none(self):
        session, result = _run(
            "gitlab.get_group_push_rules",
            {"group_id": 4},
            FakeResponse(404, json_body={"message": "404 Not Found"}),
        )
        assert _sent(session)[1].endswith("/groups/4/push_rule")
        assert result == {"push_rules": None}

    def test_get_project_push_rules_404_raises(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.get_project_push_rules",
                P,
                FakeResponse(404, json_body={"message": "404 Project Not Found"}),
            )
        assert exc.value.code == NOT_FOUND

    def test_set_push_rules_updates_when_present(self):
        session, _ = _run(
            "gitlab.set_project_push_rules",
            {**P, "max_file_size": 10},
            FakeResponse(200, json_body={"id": 1}),
            FakeResponse(200, json_body={"id": 1, "max_file_size": 10}),
        )
        assert session.request.call_args_list[1].args[0] == "PUT"

    def test_set_push_rules_needs_a_rule(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.set_project_push_rules", P)
        assert exc.value.code == BAD_REQUEST

    def test_delete_push_rules(self):
        session, result = _run("gitlab.delete_project_push_rules", P, FakeResponse(204))
        assert _sent(session)[0] == "DELETE"
        assert result == {"deleted": True}


class TestInvitationsAndAccessRequests:
    @pytest.mark.parametrize("prefix,name,owner,base", OWNERS)
    def test_invitations(self, prefix, name, owner, base):
        session, result = _run(
            f"gitlab.list_{prefix}invitations",
            {**owner, "query": "ex"},
            FakeResponse(200, json_body=[{"invite_email": "a@ex.com"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith(f"{base}/invitations")
        assert kwargs["params"] == {"query": "ex"}
        assert result["invitations"][0]["invite_email"] == "a@ex.com"

        session, result = _run(
            f"gitlab.invite_to_{name}",
            {**owner, "email": "a@ex.com", "access_level": 30},
            FakeResponse(201, json_body={"status": "success"}),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"email": "a@ex.com", "access_level": 30}
        assert result["status"] == "success"

        session, _ = _run(
            f"gitlab.update_{prefix}invitation",
            {**owner, "email": "a@ex.com", "access_level": 20},
            FakeResponse(200, json_body={"invite_email": "a@ex.com"}),
        )
        assert _sent(session)[1].endswith(f"{base}/invitations/a%40ex.com")

        session, result = _run(
            f"gitlab.delete_{prefix}invitation",
            {**owner, "email": "a@ex.com"},
            FakeResponse(204),
        )
        assert _sent(session)[0] == "DELETE"
        assert result["deleted"] is True

    def test_invite_needs_email_or_user(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.invite_to_project", {**P, "access_level": 30})
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("prefix,_name,owner,base", OWNERS)
    def test_access_requests(self, prefix, _name, owner, base):
        session, result = _run(
            f"gitlab.list_{prefix}access_requests",
            owner,
            FakeResponse(200, json_body=[{"id": 7, "username": "bo"}]),
        )
        assert _sent(session)[1].endswith(f"{base}/access_requests")
        assert result["access_requests"][0]["username"] == "bo"

        session, _ = _run(
            f"gitlab.request_{prefix}access",
            owner,
            FakeResponse(201, json_body={"id": 7}),
        )
        assert _sent(session)[0] == "POST"

        session, result = _run(
            f"gitlab.approve_{prefix}access_request",
            {**owner, "user_id": 7, "access_level": 30},
            FakeResponse(200, json_body={"id": 7, "username": "bo"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith(f"{base}/access_requests/7/approve")
        assert kwargs["json"] == {"access_level": 30}
        assert result["member"]["username"] == "bo"

        session, result = _run(
            f"gitlab.deny_{prefix}access_request",
            {**owner, "user_id": 7},
            FakeResponse(204),
        )
        assert result == {"denied": True, "user_id": 7}


class TestNotificationSettingsAndAudit:
    def test_global_settings(self):
        session, result = _run(
            "gitlab.get_notification_settings",
            {},
            FakeResponse(200, json_body={"level": "watch", "notification_email": "a"}),
        )
        assert _sent(session)[1].endswith("/api/v4/notification_settings")
        assert result["settings"]["level"] == "watch"
        session, _ = _run(
            "gitlab.update_notification_settings",
            {"level": "custom", "new_issue": True, "notification_email": "a@x"},
            FakeResponse(200, json_body={"level": "custom"}),
        )
        method, _, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {
            "level": "custom",
            "new_issue": True,
            "notification_email": "a@x",
        }

    @pytest.mark.parametrize("prefix,_name,owner,base", OWNERS)
    def test_owner_settings(self, prefix, _name, owner, base):
        session, _ = _run(
            f"gitlab.get_{prefix}notification_settings",
            owner,
            FakeResponse(200, json_body={"level": "global"}),
        )
        assert _sent(session)[1].endswith(f"{base}/notification_settings")
        session, _ = _run(
            f"gitlab.update_{prefix}notification_settings",
            {**owner, "level": "mention", "notification_email": "x"},
            FakeResponse(200, json_body={"level": "mention"}),
        )
        assert _sent(session)[2]["json"] == {"level": "mention"}

    def test_update_settings_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.update_group_notification_settings", {"group_id": 1})
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("prefix,_name,owner,base", OWNERS)
    def test_audit_events(self, prefix, _name, owner, base):
        session, result = _run(
            f"gitlab.list_{prefix}audit_events",
            {**owner, "created_after": "2026-01-01T00:00:00Z"},
            FakeResponse(
                200,
                json_body=[
                    {"id": 1, "details": {"author_name": "Al", "change": "role"}}
                ],
            ),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith(f"{base}/audit_events")
        assert kwargs["params"] == {"created_after": "2026-01-01T00:00:00Z"}
        assert result["events"][0]["details"]["change"] == "role"


class TestGroupHooks:
    def test_group_hook_crud_scrubs_token(self):
        hook = {"id": 3, "url": "https://h", "token": "s3cret", "member_events": True}
        session, result = _run(
            "gitlab.list_group_hooks",
            {"group_id": 9},
            FakeResponse(200, json_body=[hook]),
        )
        assert _sent(session)[1].endswith("/groups/9/hooks")
        assert "token" not in result["hooks"][0]
        assert result["hooks"][0]["member_events"] is True

        session, _ = _run(
            "gitlab.get_group_hook",
            {"group_id": 9, "hook_id": 3},
            FakeResponse(200, json_body=hook),
        )
        assert _sent(session)[1].endswith("/groups/9/hooks/3")

        session, result = _run(
            "gitlab.create_group_hook",
            {"group_id": 9, "url": "https://h", "subgroup_events": True, "token": "t"},
            FakeResponse(201, json_body=hook),
        )
        assert _sent(session)[2]["json"] == {
            "url": "https://h",
            "subgroup_events": True,
            "token": "t",
        }
        assert "token" not in result["hook"]

        session, _ = _run(
            "gitlab.update_group_hook",
            {"group_id": 9, "hook_id": 3, "url": "https://h2"},
            FakeResponse(200, json_body=hook),
        )
        assert _sent(session)[0] == "PUT"

        session, _ = _run(
            "gitlab.delete_group_hook",
            {"group_id": 9, "hook_id": 3},
            FakeResponse(204),
        )
        assert _sent(session)[0] == "DELETE"

        session, result = _run(
            "gitlab.test_group_hook",
            {"group_id": 9, "hook_id": 3, "trigger": "push_events"},
            FakeResponse(201, json_body={"message": "201 Created"}),
        )
        assert _sent(session)[1].endswith("/groups/9/hooks/3/test/push_events")
        assert result["sent"] is True

    def test_project_hook_ignores_group_only_fields(self):
        session, _ = _run(
            "gitlab.create_project_hook",
            {**P, "url": "https://h", "member_events": True},
            FakeResponse(201, json_body={"id": 1}),
        )
        assert _sent(session)[2]["json"] == {"url": "https://h"}


class TestGroupSharingAndRestore:
    def test_share_and_unshare(self):
        session, _ = _run(
            "gitlab.share_group_with_group",
            {"group_id": 1, "shared_with_group_id": 2, "group_access": 30},
            FakeResponse(201, json_body={"id": 1}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/groups/1/share")
        assert kwargs["json"] == {"group_id": 2, "group_access": 30}
        session, result = _run(
            "gitlab.unshare_group_with_group",
            {"group_id": 1, "shared_with_group_id": 2},
            FakeResponse(204),
        )
        assert _sent(session)[1].endswith("/groups/1/share/2")
        assert result["unshared"] is True

    def test_transfer_group(self):
        session, _ = _run(
            "gitlab.transfer_group",
            {"group_id": 1, "new_parent_group_id": 5},
            FakeResponse(201, json_body={"id": 1}),
        )
        assert _sent(session)[2]["json"] == {"group_id": 5}
        session, _ = _run(
            "gitlab.transfer_group",
            {"group_id": 1},
            FakeResponse(201, json_body={"id": 1}),
        )
        assert _sent(session)[2]["json"] == {}

    def test_restore(self):
        session, _ = _run(
            "gitlab.restore_group", {"group_id": 1}, FakeResponse(201, json_body={})
        )
        assert _sent(session)[1].endswith("/groups/1/restore")
        session, result = _run(
            "gitlab.restore_project", P, FakeResponse(201, json_body={"id": 1})
        )
        assert _sent(session)[1].endswith("/projects/1/restore")
        assert result["project"]["id"] == 1

    def test_list_group_shared_projects(self):
        session, result = _run(
            "gitlab.list_group_shared_projects",
            {"group_id": 1, "archived": False},
            FakeResponse(200, json_body=[{"id": 4, "name": "p"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/groups/1/projects/shared")
        assert kwargs["params"] == {"archived": "false"}
        assert result["projects"][0]["id"] == 4


class TestPipelineExtras:
    def test_update_pipeline_metadata(self):
        session, result = _run(
            "gitlab.update_pipeline_metadata",
            {**P, "pipeline_id": 4, "name": "nightly"},
            FakeResponse(200, json_body={"id": 4, "status": "success"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/projects/1/pipelines/4/metadata")
        assert kwargs["json"] == {"name": "nightly"}
        assert result["pipeline"]["id"] == 4

    def test_get_pipeline_test_report(self):
        session, result = _run(
            "gitlab.get_pipeline_test_report",
            {**P, "pipeline_id": 4},
            FakeResponse(
                200,
                json_body={
                    "total_count": 2,
                    "failed_count": 1,
                    "test_suites": [
                        {
                            "name": "rspec",
                            "test_cases": [
                                {"name": "it works", "status": "failed", "x": 1}
                            ],
                        }
                    ],
                },
            ),
        )
        assert _sent(session)[1].endswith("/pipelines/4/test_report")
        assert result["failed_count"] == 1
        case = result["test_suites"][0]["test_cases"][0]
        assert case["status"] == "failed"
        assert "x" not in case

    def test_schedule_ownership_and_variables(self):
        base = "/projects/1/pipeline_schedules/3"
        session, _ = _run(
            "gitlab.take_pipeline_schedule_ownership",
            {**P, "schedule_id": 3},
            FakeResponse(200, json_body={"id": 3, "owner": {"username": "me"}}),
        )
        assert _sent(session)[1].endswith(f"{base}/take_ownership")

        session, result = _run(
            "gitlab.create_pipeline_schedule_variable",
            {**P, "schedule_id": 3, "key": "TOKEN", "value": "s3cret"},
            FakeResponse(201, json_body={"key": "TOKEN", "value": "s3cret"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith(f"{base}/variables")
        assert kwargs["json"] == {"key": "TOKEN", "value": "s3cret"}
        assert "value" not in result["variable"]

        session, result = _run(
            "gitlab.update_pipeline_schedule_variable",
            {**P, "schedule_id": 3, "key": "TOKEN", "value": "new"},
            FakeResponse(200, json_body={"key": "TOKEN", "value": "new"}),
        )
        assert _sent(session)[1].endswith(f"{base}/variables/TOKEN")
        assert "value" not in result["variable"]

        session, result = _run(
            "gitlab.delete_pipeline_schedule_variable",
            {**P, "schedule_id": 3, "key": "TOKEN"},
            FakeResponse(204),
        )
        assert _sent(session)[0] == "DELETE"
        assert result == {"deleted": True, "key": "TOKEN"}


class TestJobArtifacts:
    def test_get_artifact_file_keeps_slashes(self):
        session, result = _run(
            "gitlab.get_job_artifact_file",
            {**P, "job_id": 9, "artifact_path": "coverage/report one.txt"},
            FakeResponse(200, text="95%"),
        )
        method, url, _ = _sent(session)
        assert method == "GET"
        assert url.endswith("/projects/1/jobs/9/artifacts/coverage/report%20one.txt")
        assert result["content"] == "95%"

    @pytest.mark.parametrize("path", ["../x", "a/./b", "a//b"])
    def test_get_artifact_file_rejects_traversal(self, path):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.get_job_artifact_file",
                {**P, "job_id": 9, "artifact_path": path},
            )
        assert exc.value.code == BAD_REQUEST

    def test_keep_and_delete(self):
        session, result = _run(
            "gitlab.keep_job_artifacts",
            {**P, "job_id": 9},
            FakeResponse(200, json_body={"id": 9, "status": "success"}),
        )
        assert _sent(session)[1].endswith("/jobs/9/artifacts/keep")
        assert result["job"]["id"] == 9
        session, result = _run(
            "gitlab.delete_job_artifacts", {**P, "job_id": 9}, FakeResponse(204)
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/jobs/9/artifacts")
        session, result = _run("gitlab.delete_project_artifacts", P, FakeResponse(202))
        assert _sent(session)[1].endswith("/projects/1/artifacts")
        assert result == {"scheduled": True}


class TestProtectedEnvironments:
    def test_crud(self):
        env = {
            "name": "prod",
            "required_approval_count": 1,
            "deploy_access_levels": [{"id": 5, "access_level": 40}],
        }
        session, result = _run(
            "gitlab.list_protected_environments",
            P,
            FakeResponse(200, json_body=[env]),
        )
        assert _sent(session)[1].endswith("/projects/1/protected_environments")
        assert (
            result["environments"][0]["deploy_access_levels"][0]["access_level"] == 40
        )

        session, _ = _run(
            "gitlab.get_protected_environment",
            {**P, "name": "review/x"},
            FakeResponse(200, json_body=env),
        )
        assert _sent(session)[1].endswith("/protected_environments/review%2Fx")

        session, _ = _run(
            "gitlab.protect_environment",
            {**P, "name": "prod", "deploy_access_levels": [{"access_level": 40}]},
            FakeResponse(201, json_body=env),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {
            "name": "prod",
            "deploy_access_levels": [{"access_level": 40}],
        }

        session, _ = _run(
            "gitlab.update_protected_environment",
            {**P, "name": "prod", "required_approval_count": 2},
            FakeResponse(200, json_body=env),
        )
        method, _, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"required_approval_count": 2}

        session, result = _run(
            "gitlab.unprotect_environment", {**P, "name": "prod"}, FakeResponse(204)
        )
        assert result == {"unprotected": True, "name": "prod"}


class TestFreezePeriodsAndResourceGroups:
    def test_freeze_periods(self):
        fp = {"id": 2, "freeze_start": "0 23 * * 5", "freeze_end": "0 7 * * 1"}
        session, result = _run(
            "gitlab.list_freeze_periods", P, FakeResponse(200, json_body=[fp])
        )
        assert _sent(session)[1].endswith("/projects/1/freeze_periods")
        assert result["freeze_periods"][0]["freeze_start"] == "0 23 * * 5"
        session, _ = _run(
            "gitlab.get_freeze_period",
            {**P, "freeze_period_id": 2},
            FakeResponse(200, json_body=fp),
        )
        assert _sent(session)[1].endswith("/freeze_periods/2")
        session, _ = _run(
            "gitlab.create_freeze_period",
            {**P, "freeze_start": "a", "freeze_end": "b", "cron_timezone": "UTC"},
            FakeResponse(201, json_body=fp),
        )
        assert _sent(session)[2]["json"] == {
            "freeze_start": "a",
            "freeze_end": "b",
            "cron_timezone": "UTC",
        }
        session, _ = _run(
            "gitlab.update_freeze_period",
            {**P, "freeze_period_id": 2, "freeze_end": "c"},
            FakeResponse(200, json_body=fp),
        )
        assert _sent(session)[2]["json"] == {"freeze_end": "c"}
        session, result = _run(
            "gitlab.delete_freeze_period",
            {**P, "freeze_period_id": 2},
            FakeResponse(204),
        )
        assert result == {"deleted": True, "freeze_period_id": 2}

    def test_resource_groups(self):
        rg = {"id": 1, "key": "production", "process_mode": "unordered"}
        session, result = _run(
            "gitlab.list_resource_groups", P, FakeResponse(200, json_body=[rg])
        )
        assert _sent(session)[1].endswith("/projects/1/resource_groups")
        assert result["resource_groups"][0]["key"] == "production"
        session, _ = _run(
            "gitlab.get_resource_group",
            {**P, "key": "production"},
            FakeResponse(200, json_body=rg),
        )
        assert _sent(session)[1].endswith("/resource_groups/production")
        session, result = _run(
            "gitlab.list_resource_group_upcoming_jobs",
            {**P, "key": "production"},
            FakeResponse(200, json_body=[{"id": 77, "status": "waiting_for_resource"}]),
        )
        assert _sent(session)[1].endswith("/resource_groups/production/upcoming_jobs")
        assert result["jobs"][0]["id"] == 77
        session, _ = _run(
            "gitlab.update_resource_group",
            {**P, "key": "production", "process_mode": "oldest_first"},
            FakeResponse(200, json_body=rg),
        )
        method, _, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"process_mode": "oldest_first"}


class TestJobTokenScope:
    def test_scope(self):
        session, result = _run(
            "gitlab.get_job_token_scope",
            P,
            FakeResponse(200, json_body={"inbound_enabled": True}),
        )
        assert _sent(session)[1].endswith("/projects/1/job_token_scope")
        assert result == {"inbound_enabled": True}
        session, result = _run(
            "gitlab.update_job_token_scope",
            {**P, "enabled": False},
            FakeResponse(204),
        )
        method, _, kwargs = _sent(session)
        assert method == "PATCH"
        assert kwargs["json"] == {"enabled": False}
        assert result == {"inbound_enabled": False}

    def test_project_allowlist(self):
        session, result = _run(
            "gitlab.list_job_token_allowlist",
            P,
            FakeResponse(200, json_body=[{"id": 8, "name": "other"}]),
        )
        assert _sent(session)[1].endswith("/job_token_scope/allowlist")
        assert result["projects"][0]["id"] == 8
        session, _ = _run(
            "gitlab.add_job_token_allowlist_project",
            {**P, "target_project_id": 8},
            FakeResponse(201, json_body={}),
        )
        assert _sent(session)[2]["json"] == {"target_project_id": 8}
        session, result = _run(
            "gitlab.remove_job_token_allowlist_project",
            {**P, "target_project_id": 8},
            FakeResponse(204),
        )
        assert _sent(session)[1].endswith("/job_token_scope/allowlist/8")
        assert result == {"removed": True, "target_project_id": 8}

    def test_group_allowlist(self):
        session, result = _run(
            "gitlab.list_job_token_group_allowlist",
            P,
            FakeResponse(200, json_body=[{"id": 3, "full_path": "g"}]),
        )
        assert _sent(session)[1].endswith("/job_token_scope/groups_allowlist")
        assert result["groups"][0]["id"] == 3
        session, _ = _run(
            "gitlab.add_job_token_allowlist_group",
            {**P, "target_group_id": 3},
            FakeResponse(201, json_body={}),
        )
        assert _sent(session)[2]["json"] == {"target_group_id": 3}
        session, _ = _run(
            "gitlab.remove_job_token_allowlist_group",
            {**P, "target_group_id": 3},
            FakeResponse(204),
        )
        assert _sent(session)[1].endswith("/job_token_scope/groups_allowlist/3")


class TestMergeTrains:
    def test_merge_trains(self):
        train = {
            "id": 1,
            "status": "fresh",
            "merge_request": {"iid": 5, "title": "x"},
            "user": {"username": "al"},
            "pipeline": {"id": 9},
        }
        session, result = _run(
            "gitlab.list_merge_trains",
            {**P, "scope": "active"},
            FakeResponse(200, json_body=[train]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/merge_trains")
        assert kwargs["params"] == {"scope": "active"}
        assert result["merge_trains"][0]["merge_request_iid"] == 5
        assert result["merge_trains"][0]["pipeline_id"] == 9
        session, _ = _run(
            "gitlab.get_merge_request_merge_train",
            {**P, "iid": 5},
            FakeResponse(200, json_body=train),
        )
        assert _sent(session)[1].endswith("/merge_trains/merge_requests/5")
        session, result = _run(
            "gitlab.add_merge_request_to_merge_train",
            {**P, "iid": 5, "when_pipeline_succeeds": True},
            FakeResponse(201, json_body=[train]),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"when_pipeline_succeeds": True}
        assert result["merge_trains"][0]["id"] == 1


class TestFeatureFlags:
    def test_feature_flag_crud(self):
        flag = {
            "name": "dark mode",
            "active": True,
            "strategies": [
                {
                    "id": 1,
                    "name": "userWithId",
                    "parameters": {"userIds": "1"},
                    "scopes": [{"id": 2, "environment_scope": "*"}],
                }
            ],
        }
        session, result = _run(
            "gitlab.list_feature_flags",
            {**P, "scope": "enabled"},
            FakeResponse(200, json_body=[flag]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/feature_flags")
        assert kwargs["params"] == {"scope": "enabled"}
        assert result["feature_flags"][0]["strategies"][0]["scopes"][0] == {
            "id": 2,
            "environment_scope": "*",
        }
        session, _ = _run(
            "gitlab.get_feature_flag",
            {**P, "feature_flag_name": "dark mode"},
            FakeResponse(200, json_body=flag),
        )
        assert _sent(session)[1].endswith("/feature_flags/dark%20mode")
        session, _ = _run(
            "gitlab.create_feature_flag",
            {**P, "name": "dark", "active": False},
            FakeResponse(201, json_body=flag),
        )
        assert _sent(session)[2]["json"] == {
            "name": "dark",
            "version": "new_version_flag",
            "active": False,
        }
        session, _ = _run(
            "gitlab.update_feature_flag",
            {**P, "feature_flag_name": "dark", "active": True},
            FakeResponse(200, json_body=flag),
        )
        assert _sent(session)[0] == "PUT"
        session, result = _run(
            "gitlab.delete_feature_flag",
            {**P, "feature_flag_name": "dark"},
            FakeResponse(204),
        )
        assert result["deleted"] is True

    def test_user_lists(self):
        lst = {"id": 1, "iid": 2, "name": "beta", "user_xids": "u1,u2"}
        session, result = _run(
            "gitlab.list_feature_flag_user_lists",
            {**P, "search": "be"},
            FakeResponse(200, json_body=[lst]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/feature_flags_user_lists")
        assert kwargs["params"] == {"search": "be"}
        assert result["user_lists"][0]["user_xids"] == "u1,u2"
        session, _ = _run(
            "gitlab.get_feature_flag_user_list",
            {**P, "iid": 2},
            FakeResponse(200, json_body=lst),
        )
        assert _sent(session)[1].endswith("/feature_flags_user_lists/2")
        session, _ = _run(
            "gitlab.create_feature_flag_user_list",
            {**P, "name": "beta", "user_xids": "u1"},
            FakeResponse(201, json_body=lst),
        )
        assert _sent(session)[2]["json"] == {"name": "beta", "user_xids": "u1"}
        session, _ = _run(
            "gitlab.update_feature_flag_user_list",
            {**P, "iid": 2, "name": "b2"},
            FakeResponse(200, json_body=lst),
        )
        assert _sent(session)[2]["json"] == {"name": "b2"}
        session, result = _run(
            "gitlab.delete_feature_flag_user_list",
            {**P, "iid": 2},
            FakeResponse(204),
        )
        assert result == {"deleted": True, "iid": 2}


class TestStatusChecks:
    def test_status_check_crud_scrubs_secret(self):
        check = {
            "id": 4,
            "name": "compliance",
            "external_url": "https://c",
            "hmac": True,
            "shared_secret": "x",
            "protected_branches": [{"name": "main"}],
        }
        session, result = _run(
            "gitlab.list_status_checks", P, FakeResponse(200, json_body=[check])
        )
        assert _sent(session)[1].endswith("/projects/1/external_status_checks")
        assert "shared_secret" not in result["status_checks"][0]
        assert result["status_checks"][0]["protected_branches"] == ["main"]
        session, result = _run(
            "gitlab.create_status_check",
            {**P, "name": "c", "external_url": "https://c", "shared_secret": "x"},
            FakeResponse(201, json_body=check),
        )
        assert _sent(session)[2]["json"] == {
            "name": "c",
            "external_url": "https://c",
            "shared_secret": "x",
        }
        assert "shared_secret" not in result["status_check"]
        session, _ = _run(
            "gitlab.update_status_check",
            {**P, "check_id": 4, "name": "d"},
            FakeResponse(200, json_body=check),
        )
        assert _sent(session)[1].endswith("/external_status_checks/4")
        session, result = _run(
            "gitlab.delete_status_check", {**P, "check_id": 4}, FakeResponse(204)
        )
        assert result == {"deleted": True, "check_id": 4}

    def test_merge_request_status_checks(self):
        session, result = _run(
            "gitlab.list_merge_request_status_checks",
            {**P, "iid": 5},
            FakeResponse(200, json_body=[{"id": 4, "status": "failed"}]),
        )
        assert _sent(session)[1].endswith("/merge_requests/5/status_checks")
        assert result["status_checks"][0]["status"] == "failed"
        session, result = _run(
            "gitlab.retry_merge_request_status_check",
            {**P, "iid": 5, "check_id": 4},
            FakeResponse(202),
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith("/merge_requests/5/status_checks/4/retry")
        assert result["retried"] is True


class TestContainerRegistry:
    def test_repositories(self):
        repo = {"id": 2, "name": "", "path": "g/p", "tags": [{"name": "latest"}]}
        session, result = _run(
            "gitlab.list_registry_repositories",
            {**P, "tags": True},
            FakeResponse(200, json_body=[repo]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/registry/repositories")
        assert kwargs["params"] == {"tags": "true"}
        assert result["repositories"][0]["tags"][0]["name"] == "latest"

        session, result = _run(
            "gitlab.list_group_registry_repositories",
            {"group_id": 3},
            FakeResponse(200, json_body=[{"id": 2}]),
        )
        assert _sent(session)[1].endswith("/groups/3/registry/repositories")
        assert "tags" not in result["repositories"][0]

        session, result = _run(
            "gitlab.get_registry_repository",
            {"repository_id": 2, "size": True},
            FakeResponse(200, json_body={"id": 2, "size": 1024}),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/api/v4/registry/repositories/2")
        assert kwargs["params"] == {"size": "true"}
        assert result["repository"]["size"] == 1024

        session, result = _run(
            "gitlab.delete_registry_repository",
            {**P, "repository_id": 2},
            FakeResponse(202),
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/projects/1/registry/repositories/2")
        assert result == {"scheduled": True, "repository_id": 2}

    def test_tags(self):
        base = "/projects/1/registry/repositories/2/tags"
        session, result = _run(
            "gitlab.list_registry_tags",
            {**P, "repository_id": 2},
            FakeResponse(200, json_body=[{"name": "v1", "location": "reg/x:v1"}]),
        )
        assert _sent(session)[1].endswith(base)
        assert result["tags"][0]["location"] == "reg/x:v1"
        session, result = _run(
            "gitlab.get_registry_tag",
            {**P, "repository_id": 2, "tag_name": "v1"},
            FakeResponse(200, json_body={"name": "v1", "digest": "sha256:a"}),
        )
        assert _sent(session)[1].endswith(f"{base}/v1")
        assert result["tag"]["digest"] == "sha256:a"
        session, result = _run(
            "gitlab.delete_registry_tag",
            {**P, "repository_id": 2, "tag_name": "v1"},
            FakeResponse(200),
        )
        assert _sent(session)[0] == "DELETE"
        assert result == {"deleted": True, "tag_name": "v1"}
        session, result = _run(
            "gitlab.delete_registry_tags_in_bulk",
            {**P, "repository_id": 2, "name_regex_delete": ".*", "keep_n": 5},
            FakeResponse(202),
        )
        method, url, kwargs = _sent(session)
        assert method == "DELETE"
        assert url.endswith(base)
        assert kwargs["json"] == {"name_regex_delete": ".*", "keep_n": 5}
        assert result == {"scheduled": True}

    def test_bulk_delete_requires_regex(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.delete_registry_tags_in_bulk", {**P, "repository_id": 2})
        assert exc.value.code == BAD_REQUEST


class TestPackages:
    def test_list_packages(self):
        pkg = {
            "id": 4,
            "name": "lib",
            "version": "1.0",
            "package_type": "npm",
            "_links": {"web_path": "/g/p/-/packages/4"},
        }
        session, result = _run(
            "gitlab.list_packages",
            {**P, "package_type": "npm", "exclude_subgroups": True},
            FakeResponse(200, json_body=[pkg]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/packages")
        assert kwargs["params"] == {"package_type": "npm"}
        assert result["packages"][0]["web_path"] == "/g/p/-/packages/4"

        session, _ = _run(
            "gitlab.list_group_packages",
            {"group_id": 3, "exclude_subgroups": True},
            FakeResponse(200, json_body=[]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/groups/3/packages")
        assert kwargs["params"] == {"exclude_subgroups": "true"}

    def test_package_detail_and_files(self):
        session, result = _run(
            "gitlab.get_package",
            {**P, "package_id": 4},
            FakeResponse(200, json_body={"id": 4, "name": "lib"}),
        )
        assert _sent(session)[1].endswith("/projects/1/packages/4")
        assert result["package"]["name"] == "lib"
        session, result = _run(
            "gitlab.list_package_files",
            {**P, "package_id": 4},
            FakeResponse(200, json_body=[{"id": 9, "file_name": "lib.tgz"}]),
        )
        assert _sent(session)[1].endswith("/packages/4/package_files")
        assert result["files"][0]["file_name"] == "lib.tgz"
        session, result = _run(
            "gitlab.delete_package_file",
            {**P, "package_id": 4, "package_file_id": 9},
            FakeResponse(204),
        )
        assert _sent(session)[1].endswith("/packages/4/package_files/9")
        assert result == {"deleted": True, "package_file_id": 9}
        session, result = _run(
            "gitlab.list_package_pipelines",
            {**P, "package_id": 4},
            FakeResponse(200, json_body=[{"id": 70, "status": "success"}]),
        )
        assert _sent(session)[1].endswith("/packages/4/pipelines")
        assert result["pipelines"][0]["id"] == 70
        session, result = _run(
            "gitlab.delete_package", {**P, "package_id": 4}, FakeResponse(204)
        )
        assert _sent(session)[0] == "DELETE"
        assert result == {"deleted": True, "package_id": 4}


class TestMirrors:
    def test_fetch_statistics(self):
        session, result = _run(
            "gitlab.get_project_fetch_statistics",
            P,
            FakeResponse(
                200,
                json_body={"fetches": {"total": 5, "days": [{"count": 5}]}},
            ),
        )
        assert _sent(session)[1].endswith("/projects/1/statistics")
        assert result["fetches"]["total"] == 5

    def test_remote_mirrors(self):
        mirror = {
            "id": 3,
            "url": "https://*****:*****@example.com/r.git",
            "enabled": True,
            "password": "x",
        }
        session, result = _run(
            "gitlab.list_remote_mirrors", P, FakeResponse(200, json_body=[mirror])
        )
        assert _sent(session)[1].endswith("/projects/1/remote_mirrors")
        assert "password" not in result["mirrors"][0]
        session, _ = _run(
            "gitlab.get_remote_mirror",
            {**P, "mirror_id": 3},
            FakeResponse(200, json_body=mirror),
        )
        assert _sent(session)[1].endswith("/remote_mirrors/3")
        session, _ = _run(
            "gitlab.create_remote_mirror",
            {**P, "url": "https://u:t@example.com/r.git", "enabled": True},
            FakeResponse(201, json_body=mirror),
        )
        assert _sent(session)[2]["json"] == {
            "url": "https://u:t@example.com/r.git",
            "enabled": True,
        }
        session, _ = _run(
            "gitlab.update_remote_mirror",
            {**P, "mirror_id": 3, "only_protected_branches": True},
            FakeResponse(200, json_body=mirror),
        )
        method, _, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"only_protected_branches": True}
        session, result = _run(
            "gitlab.sync_remote_mirror", {**P, "mirror_id": 3}, FakeResponse(204)
        )
        assert _sent(session)[1].endswith("/remote_mirrors/3/sync")
        assert result["started"] is True
        session, result = _run(
            "gitlab.delete_remote_mirror", {**P, "mirror_id": 3}, FakeResponse(204)
        )
        assert result == {"deleted": True, "mirror_id": 3}

    def test_pull_mirror(self):
        session, result = _run(
            "gitlab.get_pull_mirror",
            P,
            FakeResponse(200, json_body={"id": 1, "update_status": "finished"}),
        )
        assert _sent(session)[1].endswith("/projects/1/mirror/pull")
        assert result["mirror"]["update_status"] == "finished"
        session, result = _run("gitlab.start_pull_mirror", P, FakeResponse(202))
        assert _sent(session)[0] == "POST"
        assert result == {"started": True}

    def test_configure_pull_mirror(self):
        session, result = _run(
            "gitlab.configure_pull_mirror",
            {
                **P,
                "url": "https://example.com/up.git",
                "enabled": True,
                "auth_user": "bot",
                "auth_password": "s3cret",
                "mirror_trigger_builds": False,
            },
            FakeResponse(
                200,
                json_body={
                    "id": 1,
                    "url": "https://*****:*****@example.com/up.git",
                    "enabled": True,
                    "auth_password": "s3cret",
                    "mirror_trigger_builds": False,
                },
            ),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/projects/1/mirror/pull")
        assert kwargs["json"] == {
            "url": "https://example.com/up.git",
            "enabled": True,
            "auth_user": "bot",
            "auth_password": "s3cret",
            "mirror_trigger_builds": False,
        }
        assert "auth_password" not in result["mirror"]
        assert result["mirror"]["mirror_trigger_builds"] is False

    def test_configure_pull_mirror_needs_a_field(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute("gitlab.configure_pull_mirror", P, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestPages:
    def test_pages_settings(self):
        session, result = _run(
            "gitlab.get_pages_settings",
            P,
            FakeResponse(
                200,
                json_body={"url": "https://p.io", "deployments": [{"url": "u"}]},
            ),
        )
        assert _sent(session)[1].endswith("/projects/1/pages")
        assert result["pages"]["deployments"][0]["url"] == "u"
        session, result = _run("gitlab.unpublish_pages", P, FakeResponse(204))
        assert _sent(session)[0] == "DELETE"
        assert result == {"unpublished": True}

    def test_domains_scrub_private_key(self):
        domain = {
            "domain": "docs.example.com",
            "verified": False,
            "key": "-----BEGIN PRIVATE KEY-----",
            "certificate": {"subject": "/CN=docs", "expired": False},
        }
        session, result = _run(
            "gitlab.list_pages_domains", P, FakeResponse(200, json_body=[domain])
        )
        assert _sent(session)[1].endswith("/projects/1/pages/domains")
        assert "key" not in result["domains"][0]
        assert result["domains"][0]["certificate"]["subject"] == "/CN=docs"
        session, _ = _run(
            "gitlab.list_my_pages_domains", {}, FakeResponse(200, json_body=[])
        )
        assert _sent(session)[1].endswith("/api/v4/pages/domains")
        session, _ = _run(
            "gitlab.get_pages_domain",
            {**P, "domain": "docs.example.com"},
            FakeResponse(200, json_body=domain),
        )
        assert _sent(session)[1].endswith("/pages/domains/docs.example.com")
        session, result = _run(
            "gitlab.create_pages_domain",
            {**P, "domain": "docs.example.com", "key": "pk", "certificate": "c"},
            FakeResponse(201, json_body=domain),
        )
        assert _sent(session)[2]["json"] == {
            "domain": "docs.example.com",
            "certificate": "c",
            "key": "pk",
        }
        assert "key" not in result["domain"]
        session, _ = _run(
            "gitlab.update_pages_domain",
            {**P, "domain": "docs.example.com", "auto_ssl_enabled": True},
            FakeResponse(200, json_body=domain),
        )
        assert _sent(session)[2]["json"] == {"auto_ssl_enabled": True}
        session, _ = _run(
            "gitlab.verify_pages_domain",
            {**P, "domain": "docs.example.com"},
            FakeResponse(200, json_body=domain),
        )
        method, url, _ = _sent(session)
        assert method == "PUT"
        assert url.endswith("/pages/domains/docs.example.com/verify")
        session, result = _run(
            "gitlab.delete_pages_domain",
            {**P, "domain": "docs.example.com"},
            FakeResponse(204),
        )
        assert result["deleted"] is True


class TestIntegrations:
    def test_integrations_scrub_secrets(self):
        session, result = _run(
            "gitlab.list_integrations",
            P,
            FakeResponse(200, json_body=[{"id": 1, "slug": "slack", "active": True}]),
        )
        assert _sent(session)[1].endswith("/projects/1/integrations")
        assert "properties" not in result["integrations"][0]
        session, result = _run(
            "gitlab.get_integration",
            {**P, "slug": "slack"},
            FakeResponse(
                200,
                json_body={
                    "slug": "slack",
                    "properties": {
                        "webhook": "https://hooks.slack.com/T/B/x",
                        "channel": "#ci",
                    },
                },
            ),
        )
        assert _sent(session)[1].endswith("/projects/1/integrations/slack")
        assert result["integration"]["properties"] == {"channel": "#ci"}
        session, result = _run(
            "gitlab.disable_integration", {**P, "slug": "slack"}, FakeResponse(204)
        )
        assert _sent(session)[0] == "DELETE"
        assert result == {"disabled": True, "slug": "slack"}

    def test_error_tracking(self):
        session, result = _run(
            "gitlab.get_error_tracking_settings",
            P,
            FakeResponse(200, json_body={"active": True, "integrated": True}),
        )
        assert _sent(session)[1].endswith("/projects/1/error_tracking/settings")
        assert result["settings"]["active"] is True
        session, _ = _run(
            "gitlab.update_error_tracking_settings",
            {**P, "active": False},
            FakeResponse(200, json_body={"active": False}),
        )
        method, _, kwargs = _sent(session)
        assert method == "PATCH"
        assert kwargs["json"] == {"active": False}


class TestTemplatesAndMetrics:
    def test_templates(self):
        session, result = _run(
            "gitlab.list_project_templates",
            {**P, "type": "gitignores"},
            FakeResponse(200, json_body=[{"key": "Python", "name": "Python"}]),
        )
        assert _sent(session)[1].endswith("/projects/1/templates/gitignores")
        assert result["templates"][0]["key"] == "Python"
        session, result = _run(
            "gitlab.get_project_template",
            {**P, "type": "licenses", "name": "mit", "fullname": "Acme"},
            FakeResponse(200, json_body={"key": "mit", "content": "MIT ..."}),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/templates/licenses/mit")
        assert kwargs["params"] == {"fullname": "Acme"}
        assert result["template"]["content"] == "MIT ..."

    def test_template_type_is_validated(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.list_project_templates", {**P, "type": "../users"})
        assert exc.value.code == BAD_REQUEST

    def test_dora_metrics(self):
        session, result = _run(
            "gitlab.get_project_dora_metrics",
            {
                **P,
                "metric": "deployment_frequency",
                "interval": "monthly",
                "environment_tiers": ["production"],
            },
            FakeResponse(200, json_body=[{"date": "2026-01-01", "value": 3}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/dora/metrics")
        assert kwargs["params"] == {
            "metric": "deployment_frequency",
            "interval": "monthly",
            "environment_tiers[]": ["production"],
        }
        assert result["values"][0]["value"] == 3
        session, _ = _run(
            "gitlab.get_group_dora_metrics",
            {"group_id": 2, "metric": "change_failure_rate"},
            FakeResponse(200, json_body=[]),
        )
        assert _sent(session)[1].endswith("/groups/2/dora/metrics")

    def test_dependencies(self):
        session, result = _run(
            "gitlab.list_project_dependencies",
            {**P, "package_manager": ["npm"]},
            FakeResponse(
                200,
                json_body=[
                    {
                        "name": "lodash",
                        "version": "4.0",
                        "vulnerabilities": [{"id": 1}],
                        "licenses": [{"name": "MIT"}],
                    }
                ],
            ),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/dependencies")
        assert kwargs["params"] == {"package_manager[]": ["npm"]}
        dep = result["dependencies"][0]
        assert dep["vulnerabilities_count"] == 1
        assert dep["licenses"] == ["MIT"]


class TestUserExtras:
    def test_emails_and_gpg_keys(self):
        session, result = _run(
            "gitlab.list_my_emails",
            {},
            FakeResponse(200, json_body=[{"id": 1, "email": "a@x.com"}]),
        )
        assert _sent(session)[1].endswith("/api/v4/user/emails")
        assert result["emails"][0]["email"] == "a@x.com"
        session, result = _run(
            "gitlab.list_my_gpg_keys",
            {},
            FakeResponse(200, json_body=[{"id": 2, "key": "-----BEGIN PGP PUBLIC"}]),
        )
        assert _sent(session)[1].endswith("/api/v4/user/gpg_keys")
        assert result["keys"][0]["id"] == 2

    def test_follow(self):
        session, result = _run(
            "gitlab.follow_user",
            {"user_id": 5},
            FakeResponse(201, json_body={"id": 5}),
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith("/users/5/follow")
        assert result == {"following": True, "changed": True, "user_id": 5}
        _, result = _run("gitlab.unfollow_user", {"user_id": 5}, FakeResponse(304))
        assert result == {"following": False, "changed": False, "user_id": 5}

    def test_list_follows(self):
        session, result = _run(
            "gitlab.list_user_followers",
            {"user_id": 5},
            FakeResponse(200, json_body=[{"id": 6, "username": "f"}]),
        )
        assert _sent(session)[1].endswith("/users/5/followers")
        assert result["users"][0]["username"] == "f"
        session, _ = _run(
            "gitlab.list_user_following",
            {"user_id": 5},
            FakeResponse(200, json_body=[]),
        )
        assert _sent(session)[1].endswith("/users/5/following")

    def test_namespace_exists(self):
        session, result = _run(
            "gitlab.check_namespace_exists",
            {"namespace": "team", "parent_id": 3},
            FakeResponse(200, json_body={"exists": True, "suggests": ["team1"]}),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/namespaces/team/exists")
        assert kwargs["params"] == {"parent_id": 3}
        assert result == {"exists": True, "suggests": ["team1"]}


class TestRunnerManagement:
    def test_update_runner(self):
        session, result = _run(
            "gitlab.update_runner",
            {"runner_id": 4, "paused": True, "tag_list": ["docker"]},
            FakeResponse(200, json_body={"id": 4, "paused": True}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/api/v4/runners/4")
        assert kwargs["json"] == {"paused": True, "tag_list": ["docker"]}
        assert result["runner"]["paused"] is True

    def test_update_runner_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.update_runner", {"runner_id": 4})
        assert exc.value.code == BAD_REQUEST

    def test_delete_runner(self):
        session, result = _run(
            "gitlab.delete_runner", {"runner_id": 4}, FakeResponse(204)
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/runners/4")
        assert result == {"deleted": True, "runner_id": 4}

    def test_list_runner_jobs(self):
        session, result = _run(
            "gitlab.list_runner_jobs",
            {"runner_id": 4, "status": "running", "per_page": 5},
            FakeResponse(
                200,
                json_body=[
                    {
                        "id": 9,
                        "status": "running",
                        "project": {"path_with_namespace": "a/b"},
                    }
                ],
            ),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/runners/4/jobs")
        assert kwargs["params"] == {"status": "running", "per_page": 5}
        assert result["jobs"][0]["project"] == "a/b"

    def test_list_runner_managers(self):
        session, result = _run(
            "gitlab.list_runner_managers",
            {"runner_id": 4},
            FakeResponse(
                200, json_body=[{"id": 1, "system_id": "s_1", "version": "17.0"}]
            ),
        )
        assert _sent(session)[1].endswith("/runners/4/managers")
        assert result["managers"][0]["system_id"] == "s_1"

    def test_group_runners(self):
        session, result = _run(
            "gitlab.list_group_runners",
            {"group_id": "team", "status": "online"},
            FakeResponse(200, json_body=[{"id": 2}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/groups/team/runners")
        assert kwargs["params"] == {"status": "online"}
        assert result["runners"][0]["id"] == 2

    def test_enable_and_disable_project_runner(self):
        session, result = _run(
            "gitlab.enable_project_runner",
            {**P, "runner_id": 4},
            FakeResponse(201, json_body={"id": 4}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/runners")
        assert kwargs["json"] == {"runner_id": 4}
        assert result["runner"]["id"] == 4
        session, result = _run(
            "gitlab.disable_project_runner", {**P, "runner_id": 4}, FakeResponse(204)
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/projects/1/runners/4")
        assert result == {"disabled": True, "runner_id": 4}


class TestDeploymentApprovals:
    def test_delete_deployment(self):
        session, result = _run(
            "gitlab.delete_deployment", {**P, "deployment_id": 7}, FakeResponse(204)
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/projects/1/deployments/7")
        assert result["deleted"] is True

    def test_approve_and_reject(self):
        session, result = _run(
            "gitlab.approve_deployment",
            {**P, "deployment_id": 7, "comment": "ok"},
            FakeResponse(
                201,
                json_body={
                    "status": "approved",
                    "user": {"username": "al"},
                    "comment": "ok",
                },
            ),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/deployments/7/approval")
        assert kwargs["json"] == {"status": "approved", "comment": "ok"}
        assert result["approval"]["user"] == "al"
        session, _ = _run(
            "gitlab.reject_deployment",
            {**P, "deployment_id": 7},
            FakeResponse(201, json_body={"status": "rejected"}),
        )
        assert _sent(session)[2]["json"] == {"status": "rejected"}

    def test_deployment_merge_requests(self):
        session, result = _run(
            "gitlab.list_deployment_merge_requests",
            {**P, "deployment_id": 7, "state": "merged"},
            FakeResponse(200, json_body=[{"iid": 3, "state": "merged"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/deployments/7/merge_requests")
        assert kwargs["params"] == {"state": "merged"}
        assert result["merge_requests"][0]["iid"] == 3

    def test_stop_stale_environments(self):
        session, result = _run(
            "gitlab.stop_stale_environments",
            {**P, "before": "2026-01-01T00:00:00Z"},
            FakeResponse(200, json_body={"message": "Successfully requested stop"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/environments/stop_stale")
        assert kwargs["params"] == {"before": "2026-01-01T00:00:00Z"}
        assert result["stopped"] is True

    def test_delete_stopped_environments(self):
        session, result = _run(
            "gitlab.delete_stopped_environments",
            {**P, "dry_run": False, "limit": 10},
            FakeResponse(
                200,
                json_body={
                    "scheduled_entries": [{"id": 3, "name": "review/x"}],
                    "unprocessable_entries": [],
                },
            ),
        )
        method, url, kwargs = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/projects/1/environments/review_apps")
        assert kwargs["params"] == {"limit": 10, "dry_run": "false"}
        assert result["scheduled_entries"][0]["name"] == "review/x"


class TestDeployKeyExtras:
    def test_get_and_update_deploy_key(self):
        session, result = _run(
            "gitlab.get_deploy_key",
            {**P, "key_id": 5},
            FakeResponse(200, json_body={"id": 5, "title": "ci"}),
        )
        assert _sent(session)[1].endswith("/projects/1/deploy_keys/5")
        assert result["deploy_key"]["title"] == "ci"
        session, result = _run(
            "gitlab.update_deploy_key",
            {**P, "key_id": 5, "can_push": True},
            FakeResponse(200, json_body={"id": 5, "can_push": True}),
        )
        method, _, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"can_push": True}
        assert result["deploy_key"]["can_push"] is True

    def test_user_deploy_keys(self):
        session, result = _run(
            "gitlab.list_user_deploy_keys",
            {"user_id": "al"},
            FakeResponse(200, json_body=[{"id": 5}]),
        )
        assert _sent(session)[1].endswith("/users/al/project_deploy_keys")
        assert result["deploy_keys"][0]["id"] == 5


class TestSecureFiles:
    def test_secure_files(self):
        session, result = _run(
            "gitlab.list_secure_files",
            P,
            FakeResponse(
                200, json_body=[{"id": 1, "name": "cert.p12", "checksum": "ab"}]
            ),
        )
        assert _sent(session)[1].endswith("/projects/1/secure_files")
        assert result["secure_files"][0]["name"] == "cert.p12"
        session, result = _run(
            "gitlab.get_secure_file",
            {**P, "secure_file_id": 1},
            FakeResponse(200, json_body={"id": 1, "name": "cert.p12"}),
        )
        assert _sent(session)[1].endswith("/projects/1/secure_files/1")
        session, result = _run(
            "gitlab.delete_secure_file", {**P, "secure_file_id": 1}, FakeResponse(204)
        )
        assert _sent(session)[0] == "DELETE"
        assert result == {"deleted": True, "secure_file_id": 1}


class TestClusterAgents:
    def test_agents(self):
        session, result = _run(
            "gitlab.list_cluster_agents",
            P,
            FakeResponse(
                200,
                json_body=[
                    {
                        "id": 2,
                        "name": "prod",
                        "config_project": {"path_with_namespace": "a/b"},
                    }
                ],
            ),
        )
        assert _sent(session)[1].endswith("/projects/1/cluster_agents")
        assert result["agents"][0]["config_project"] == "a/b"
        session, result = _run(
            "gitlab.register_cluster_agent",
            {**P, "name": "prod"},
            FakeResponse(201, json_body={"id": 2, "name": "prod"}),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"name": "prod"}
        session, _ = _run(
            "gitlab.get_cluster_agent",
            {**P, "agent_id": 2},
            FakeResponse(200, json_body={"id": 2}),
        )
        assert _sent(session)[1].endswith("/projects/1/cluster_agents/2")
        session, result = _run(
            "gitlab.delete_cluster_agent", {**P, "agent_id": 2}, FakeResponse(204)
        )
        assert _sent(session)[0] == "DELETE"
        assert result["deleted"] is True

    def test_agent_tokens_scrub_secret(self):
        session, result = _run(
            "gitlab.list_cluster_agent_tokens",
            {**P, "agent_id": 2},
            FakeResponse(200, json_body=[{"id": 8, "name": "t", "token": "glagent-x"}]),
        )
        assert _sent(session)[1].endswith("/cluster_agents/2/tokens")
        assert "token" not in result["tokens"][0]
        session, result = _run(
            "gitlab.revoke_cluster_agent_token",
            {**P, "agent_id": 2, "token_id": 8},
            FakeResponse(204),
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/cluster_agents/2/tokens/8")
        assert result == {"revoked": True, "token_id": 8}


MR1 = {"project_id": 1, "iid": 2}


class TestDraftNoteExtras:
    def test_get_update_publish(self):
        session, result = _run(
            "gitlab.get_merge_request_draft_note",
            {**MR1, "draft_note_id": 3},
            FakeResponse(200, json_body={"id": 3, "note": "hm"}),
        )
        assert _sent(session)[1].endswith("/merge_requests/2/draft_notes/3")
        assert result["draft_note"]["note"] == "hm"
        session, result = _run(
            "gitlab.update_merge_request_draft_note",
            {**MR1, "draft_note_id": 3, "note": "better"},
            FakeResponse(200, json_body={"id": 3, "note": "better"}),
        )
        method, _, kwargs = _sent(session)
        assert method == "PUT"
        assert kwargs["json"] == {"note": "better"}
        session, result = _run(
            "gitlab.publish_merge_request_draft_note",
            {**MR1, "draft_note_id": 3},
            FakeResponse(204),
        )
        method, url, _ = _sent(session)
        assert method == "PUT"
        assert url.endswith("/merge_requests/2/draft_notes/3/publish")
        assert result == {"published": True, "draft_note_id": 3}

    def test_update_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.update_merge_request_draft_note", {**MR1, "draft_note_id": 3})
        assert exc.value.code == BAD_REQUEST


class TestNoteAwardEmoji:
    def test_note_reactions(self):
        base = {**MR1, "target_type": "merge_requests", "note_id": 9}
        session, result = _run(
            "gitlab.list_note_award_emoji",
            base,
            FakeResponse(
                200, json_body=[{"id": 1, "name": "tada", "user": {"username": "a"}}]
            ),
        )
        assert _sent(session)[1].endswith("/merge_requests/2/notes/9/award_emoji")
        assert result["award_emoji"][0]["user"] == "a"
        session, _ = _run(
            "gitlab.create_note_award_emoji",
            {**base, "name": "tada"},
            FakeResponse(201, json_body={"id": 1, "name": "tada"}),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"name": "tada"}
        session, result = _run(
            "gitlab.delete_note_award_emoji", {**base, "award_id": 1}, FakeResponse(204)
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/notes/9/award_emoji/1")
        assert result == {"deleted": True, "award_id": 1}

    def test_rejects_unknown_target(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.list_note_award_emoji",
                {**MR1, "target_type": "epics", "note_id": 9},
            )
        assert exc.value.code == BAD_REQUEST


class TestCollaborationExtras:
    def test_snippet_discussions(self):
        session, result = _run(
            "gitlab.list_project_snippet_discussions",
            {**P, "snippet_id": 4},
            FakeResponse(200, json_body=[{"id": "abc", "notes": []}]),
        )
        assert _sent(session)[1].endswith("/projects/1/snippets/4/discussions")
        assert result["discussions"][0]["id"] == "abc"
        session, _ = _run(
            "gitlab.create_project_snippet_discussion",
            {**P, "snippet_id": 4, "body": "hi"},
            FakeResponse(201, json_body={"id": "abc", "notes": []}),
        )
        assert _sent(session)[2]["json"] == {"body": "hi"}

    def test_reorder_issue(self):
        session, result = _run(
            "gitlab.reorder_issue",
            {**P, "iid": 5, "move_after_id": 100},
            FakeResponse(200, json_body={"iid": 5, "title": "t"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/projects/1/issues/5/reorder")
        assert kwargs["json"] == {"move_after_id": 100}
        assert result["issue"]["iid"] == 5
        with pytest.raises(ExecutionError):
            _run("gitlab.reorder_issue", {**P, "iid": 5})

    def test_promotions(self):
        session, result = _run(
            "gitlab.promote_project_label",
            {**P, "label_id": "bug fix"},
            FakeResponse(200, json_body={"id": 3, "name": "bug fix"}),
        )
        method, url, _ = _sent(session)
        assert method == "PUT"
        assert url.endswith("/projects/1/labels/bug%20fix/promote")
        assert result["label"]["name"] == "bug fix"
        session, result = _run(
            "gitlab.promote_project_milestone",
            {**P, "milestone_id": 6},
            FakeResponse(200, json_body={"id": 6, "title": "M1"}),
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/milestones/6/promote")
        assert result["milestone"]["title"] == "M1"

    def test_release_evidence(self):
        session, result = _run(
            "gitlab.collect_release_evidence",
            {**P, "tag_name": "v1/rc"},
            FakeResponse(200, json_body=1),
        )
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/releases/v1%2Frc/evidence")
        assert result == {"collected": True, "tag_name": "v1/rc"}


class TestIntegrationSetup:
    def test_group_integrations(self):
        session, result = _run(
            "gitlab.list_group_integrations",
            {"group_id": 3},
            FakeResponse(200, json_body=[{"id": 1, "slug": "jira", "active": True}]),
        )
        assert _sent(session)[1].endswith("/groups/3/integrations")
        assert result["integrations"][0]["slug"] == "jira"
        session, result = _run(
            "gitlab.get_group_integration",
            {"group_id": 3, "slug": "jira"},
            FakeResponse(
                200,
                json_body={"slug": "jira", "properties": {"url": "u", "password": "p"}},
            ),
        )
        assert _sent(session)[1].endswith("/groups/3/integrations/jira")
        assert result["integration"]["properties"] == {"url": "u"}
        session, result = _run(
            "gitlab.disable_group_integration",
            {"group_id": 3, "slug": "jira"},
            FakeResponse(204),
        )
        assert _sent(session)[0] == "DELETE"
        assert result == {"disabled": True, "slug": "jira"}

    def test_set_slack_scrubs_webhook(self):
        session, result = _run(
            "gitlab.set_slack_integration",
            {
                **P,
                "webhook": "https://hooks.slack.com/services/T/B/secret",
                "channel": "ci",
                "pipeline_events": True,
                "push_events": False,
            },
            FakeResponse(
                200,
                json_body={
                    "slug": "slack",
                    "active": True,
                    "properties": {
                        "webhook": "https://hooks.slack.com/services/T/B/secret",
                        "channel": "ci",
                    },
                },
            ),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/projects/1/integrations/slack")
        assert kwargs["json"] == {
            "webhook": "https://hooks.slack.com/services/T/B/secret",
            "channel": "ci",
            "pipeline_events": True,
            "push_events": False,
        }
        assert result["integration"]["properties"] == {"channel": "ci"}

    def test_set_group_teams_uses_hyphen_slug(self):
        session, _ = _run(
            "gitlab.set_group_microsoft_teams_integration",
            {"group_id": "team", "webhook": "https://x.webhook.office.com/a"},
            FakeResponse(200, json_body={"slug": "microsoft-teams"}),
        )
        assert _sent(session)[1].endswith("/groups/team/integrations/microsoft-teams")

    def test_set_jira(self):
        session, result = _run(
            "gitlab.set_jira_integration",
            {
                **P,
                "url": "https://example.atlassian.net",
                "password": "atl-token",
                "username": "me@example.com",
                "project_keys": ["PROJ"],
            },
            FakeResponse(
                200, json_body={"slug": "jira", "properties": {"password": "x"}}
            ),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/integrations/jira")
        assert kwargs["json"]["project_keys"] == ["PROJ"]
        assert kwargs["json"]["password"] == "atl-token"
        assert result["integration"]["properties"] == {}

    def test_set_requires_secret_param(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.set_discord_integration", {**P})
        assert exc.value.code == BAD_REQUEST

    def test_set_emails(self):
        session, _ = _run(
            "gitlab.set_emails_on_push_integration",
            {**P, "recipients": "a@x.com", "disable_diffs": True},
            FakeResponse(200, json_body={"slug": "emails-on-push"}),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/integrations/emails-on-push")
        assert kwargs["json"] == {"recipients": "a@x.com", "disable_diffs": True}
        session, _ = _run(
            "gitlab.set_group_pipelines_email_integration",
            {"group_id": 3, "recipients": "a@x.com"},
            FakeResponse(200, json_body={"slug": "pipelines-email"}),
        )
        assert _sent(session)[1].endswith("/groups/3/integrations/pipelines-email")


G3 = {"group_id": 3}


class TestGroupProtections:
    def test_group_protected_branches(self):
        session, result = _run(
            "gitlab.list_group_protected_branches",
            {**G3, "search": "rel"},
            FakeResponse(200, json_body=[{"id": 1, "name": "release/*"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/groups/3/protected_branches")
        assert kwargs["params"] == {"search": "rel"}
        assert result["protected_branches"][0]["name"] == "release/*"
        session, _ = _run(
            "gitlab.protect_group_branch",
            {**G3, "name": "main", "push_access_level": 40},
            FakeResponse(201, json_body={"id": 2, "name": "main"}),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"name": "main", "push_access_level": 40}
        session, _ = _run(
            "gitlab.update_group_protected_branch",
            {**G3, "name": "release/*", "allow_force_push": True},
            FakeResponse(200, json_body={"name": "release/*"}),
        )
        method, url, _ = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/groups/3/protected_branches/release%2F%2A")
        session, _ = _run(
            "gitlab.get_group_protected_branch",
            {**G3, "name": "main"},
            FakeResponse(200, json_body={"name": "main"}),
        )
        assert _sent(session)[1].endswith("/groups/3/protected_branches/main")
        session, result = _run(
            "gitlab.unprotect_group_branch", {**G3, "name": "main"}, FakeResponse(204)
        )
        assert _sent(session)[0] == "DELETE"
        assert result == {"unprotected": True, "name": "main"}

    def test_group_protected_environments(self):
        session, result = _run(
            "gitlab.list_group_protected_environments",
            G3,
            FakeResponse(200, json_body=[{"name": "production"}]),
        )
        assert _sent(session)[1].endswith("/groups/3/protected_environments")
        assert result["environments"][0]["name"] == "production"
        levels = [{"access_level": 40}]
        session, _ = _run(
            "gitlab.protect_group_environment",
            {**G3, "name": "production", "deploy_access_levels": levels},
            FakeResponse(201, json_body={"name": "production"}),
        )
        assert _sent(session)[2]["json"] == {
            "name": "production",
            "deploy_access_levels": levels,
        }
        session, _ = _run(
            "gitlab.update_group_protected_environment",
            {**G3, "name": "production", "required_approval_count": 2},
            FakeResponse(200, json_body={"name": "production"}),
        )
        method, url, _ = _sent(session)
        assert method == "PUT"
        assert url.endswith("/groups/3/protected_environments/production")
        session, _ = _run(
            "gitlab.get_group_protected_environment",
            {**G3, "name": "production"},
            FakeResponse(200, json_body={"name": "production"}),
        )
        assert _sent(session)[0] == "GET"
        session, result = _run(
            "gitlab.unprotect_group_environment",
            {**G3, "name": "production"},
            FakeResponse(204),
        )
        assert result["unprotected"] is True


class TestProtectionRules:
    @pytest.mark.parametrize(
        "capability, params",
        [
            (
                "gitlab.create_package_protection_rule",
                {"package_name_pattern": "@a/*", "package_type": "npm"},
            ),
            (
                "gitlab.create_container_protection_rule",
                {"repository_path_pattern": "g/p/app*"},
            ),
        ],
    )
    def test_create_rule_needs_an_access_level(self, capability, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute(capability, {**P, **params}, CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_package_delete_level_excludes_maintainer(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "gitlab.create_package_protection_rule"
        )
        props = cap["parameter_schema"]["properties"]
        assert props["minimum_access_level_for_delete"]["enum"] == ["owner", "admin"]
        assert "maintainer" in props["minimum_access_level_for_push"]["enum"]

    def test_package_rules(self):
        session, result = _run(
            "gitlab.list_package_protection_rules",
            P,
            FakeResponse(200, json_body=[{"id": 1, "package_name_pattern": "@a/*"}]),
        )
        assert _sent(session)[1].endswith("/projects/1/packages/protection/rules")
        assert result["rules"][0]["package_name_pattern"] == "@a/*"
        session, _ = _run(
            "gitlab.create_package_protection_rule",
            {
                **P,
                "package_name_pattern": "@a/*",
                "package_type": "npm",
                "minimum_access_level_for_push": "maintainer",
            },
            FakeResponse(201, json_body={"id": 1}),
        )
        assert _sent(session)[2]["json"] == {
            "package_name_pattern": "@a/*",
            "package_type": "npm",
            "minimum_access_level_for_push": "maintainer",
        }
        session, _ = _run(
            "gitlab.update_package_protection_rule",
            {**P, "package_rule_id": 1, "minimum_access_level_for_delete": "owner"},
            FakeResponse(200, json_body={"id": 1}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/packages/protection/rules/1")
        assert kwargs["json"] == {"minimum_access_level_for_delete": "owner"}
        session, result = _run(
            "gitlab.delete_package_protection_rule",
            {**P, "package_rule_id": 1},
            FakeResponse(204),
        )
        assert result == {"deleted": True, "package_rule_id": 1}

    def test_container_rules(self):
        session, _ = _run(
            "gitlab.create_container_protection_rule",
            {
                **P,
                "repository_path_pattern": "g/p/app*",
                "minimum_access_level_for_delete": "maintainer",
            },
            FakeResponse(201, json_body={"id": 2}),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/registry/protection/repository/rules")
        assert kwargs["json"] == {
            "repository_path_pattern": "g/p/app*",
            "minimum_access_level_for_delete": "maintainer",
        }
        session, _ = _run(
            "gitlab.list_container_protection_rules", P, FakeResponse(200, json_body=[])
        )
        assert _sent(session)[0] == "GET"
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.update_container_protection_rule", {**P, "container_rule_id": 2}
            )
        assert exc.value.code == BAD_REQUEST
        session, _ = _run(
            "gitlab.update_container_protection_rule",
            {**P, "container_rule_id": 2, "minimum_access_level_for_push": "owner"},
            FakeResponse(200, json_body={"id": 2}),
        )
        assert _sent(session)[1].endswith("/repository/rules/2")
        session, result = _run(
            "gitlab.delete_container_protection_rule",
            {**P, "container_rule_id": 2},
            FakeResponse(204),
        )
        assert result == {"deleted": True, "container_rule_id": 2}


class TestTokenMetadata:
    def test_current_token_scrubs_secret(self):
        session, result = _run(
            "gitlab.get_current_token",
            {},
            FakeResponse(
                200,
                json_body={
                    "id": 4,
                    "name": "cb",
                    "scopes": ["api"],
                    "token": "glpat-x",
                },
            ),
        )
        assert _sent(session)[1].endswith("/api/v4/personal_access_tokens/self")
        assert result["token"]["scopes"] == ["api"]
        assert "token" not in result["token"]

    def test_personal_tokens(self):
        session, result = _run(
            "gitlab.list_personal_access_tokens",
            {"state": "active"},
            FakeResponse(200, json_body=[{"id": 4, "name": "cb"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/personal_access_tokens")
        assert kwargs["params"] == {"state": "active"}
        assert result["access_tokens"][0]["id"] == 4
        session, _ = _run(
            "gitlab.get_personal_access_token",
            {"token_id": 4},
            FakeResponse(200, json_body={"id": 4}),
        )
        assert _sent(session)[1].endswith("/personal_access_tokens/4")
        session, result = _run(
            "gitlab.revoke_personal_access_token", {"token_id": 4}, FakeResponse(204)
        )
        assert _sent(session)[0] == "DELETE"
        assert result == {"revoked": True, "token_id": 4}

    def test_resource_tokens(self):
        session, result = _run(
            "gitlab.get_project_access_token",
            {**P, "token_id": 5},
            FakeResponse(200, json_body={"id": 5, "token": "glpat-y"}),
        )
        assert _sent(session)[1].endswith("/projects/1/access_tokens/5")
        assert "token" not in result["access_token"]
        session, _ = _run(
            "gitlab.get_group_access_token",
            {**G3, "token_id": 5},
            FakeResponse(200, json_body={"id": 5}),
        )
        assert _sent(session)[1].endswith("/groups/3/access_tokens/5")


class TestSeatsAndRoles:
    def test_member_roles(self):
        session, result = _run(
            "gitlab.list_member_roles",
            G3,
            FakeResponse(
                200,
                json_body=[
                    {"id": 1, "name": "r", "read_code": True, "admin_runners": False}
                ],
            ),
        )
        assert _sent(session)[1].endswith("/groups/3/member_roles")
        assert result["member_roles"][0]["permissions"] == ["read_code"]
        session, _ = _run(
            "gitlab.create_member_role",
            {
                **G3,
                "name": "r",
                "base_access_level": 10,
                "permissions": ["read_vulnerability"],
            },
            FakeResponse(201, json_body={"id": 1}),
        )
        assert _sent(session)[2]["json"] == {
            "name": "r",
            "base_access_level": 10,
            "read_vulnerability": True,
        }
        with pytest.raises(ExecutionError):
            _run(
                "gitlab.create_member_role",
                {**G3, "name": "r", "base_access_level": 10, "permissions": ["root"]},
            )
        session, result = _run(
            "gitlab.delete_member_role", {**G3, "member_role_id": 1}, FakeResponse(204)
        )
        assert _sent(session)[1].endswith("/groups/3/member_roles/1")
        assert result["deleted"] is True

    def test_billable_members(self):
        session, result = _run(
            "gitlab.list_billable_members",
            {**G3, "sort": "name_asc"},
            FakeResponse(
                200, json_body=[{"id": 7, "username": "u", "removable": True}]
            ),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/groups/3/billable_members")
        assert kwargs["params"] == {"sort": "name_asc"}
        assert result["members"][0]["removable"] is True
        session, result = _run(
            "gitlab.list_billable_member_memberships",
            {**G3, "user_id": 7},
            FakeResponse(
                200,
                json_body=[
                    {
                        "id": 1,
                        "source_full_name": "g/p",
                        "access_level": {"integer_value": 30},
                    }
                ],
            ),
        )
        assert _sent(session)[1].endswith("/billable_members/7/memberships")
        assert result["memberships"][0]["access_level"] == 30
        session, result = _run(
            "gitlab.remove_billable_member", {**G3, "user_id": 7}, FakeResponse(204)
        )
        assert _sent(session)[0] == "DELETE"
        assert result == {"removed": True, "user_id": 7}

    def test_pending_members(self):
        session, result = _run(
            "gitlab.list_pending_members",
            G3,
            FakeResponse(
                200, json_body=[{"id": 8, "username": "p", "approved": False}]
            ),
        )
        assert _sent(session)[1].endswith("/groups/3/pending_members")
        assert result["members"][0]["approved"] is False
        session, _ = _run(
            "gitlab.approve_pending_member",
            {**G3, "member_id": 8},
            FakeResponse(200, json_body={"id": 8, "state": "active"}),
        )
        method, url, _ = _sent(session)
        assert method == "PUT"
        assert url.endswith("/groups/3/members/8/approve")
        session, result = _run(
            "gitlab.approve_all_pending_members", G3, FakeResponse(204)
        )
        assert _sent(session)[1].endswith("/groups/3/members/approve_all")
        assert result == {"approved": True}


class TestMemberAndNamespaceLookups:
    def test_get_member(self):
        session, result = _run(
            "gitlab.get_project_member",
            {**P, "user_id": 2, "include_inherited": True},
            FakeResponse(200, json_body={"id": 2, "username": "u", "access_level": 30}),
        )
        assert _sent(session)[1].endswith("/projects/1/members/all/2")
        assert result["member"]["access_level"] == 30
        session, _ = _run(
            "gitlab.get_group_member",
            {**G3, "user_id": 2},
            FakeResponse(200, json_body={"id": 2}),
        )
        assert _sent(session)[1].endswith("/groups/3/members/2")

    def test_project_lookups(self):
        session, result = _run(
            "gitlab.list_project_users",
            {**P, "search": "al"},
            FakeResponse(200, json_body=[{"id": 2, "username": "al"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/users")
        assert kwargs["params"] == {"search": "al"}
        assert result["users"][0]["username"] == "al"
        session, result = _run(
            "gitlab.list_project_groups",
            {**P, "with_shared": True},
            FakeResponse(200, json_body=[{"id": 3, "name": "g"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/groups")
        assert kwargs["params"] == {"with_shared": "true"}
        session, _ = _run(
            "gitlab.list_project_transfer_locations",
            P,
            FakeResponse(200, json_body=[{"id": 3}]),
        )
        assert _sent(session)[1].endswith("/projects/1/transfer_locations")

    def test_descendant_groups_and_proxy(self):
        session, result = _run(
            "gitlab.list_descendant_groups",
            {**G3, "owned": True},
            FakeResponse(200, json_body=[{"id": 9, "name": "deep"}]),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/groups/3/descendant_groups")
        assert kwargs["params"] == {"owned": "true"}
        assert result["groups"][0]["name"] == "deep"
        session, result = _run(
            "gitlab.purge_dependency_proxy_cache", G3, FakeResponse(202)
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/groups/3/dependency_proxy/cache")
        assert result == {"scheduled": True}


class TestRepositoryMaintenance:
    def test_get_changelog(self):
        session, result = _run(
            "gitlab.get_changelog",
            {**P, "version": "1.2.0", "from": "v1.1.0"},
            FakeResponse(200, json_body={"notes": "## 1.2.0"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url.endswith("/projects/1/repository/changelog")
        assert kwargs["params"] == {"version": "1.2.0", "from": "v1.1.0"}
        assert result == {"notes": "## 1.2.0"}

    def test_generate_changelog(self):
        session, result = _run(
            "gitlab.generate_changelog",
            {**P, "version": "1.2.0", "branch": "main"},
            FakeResponse(200),
        )
        method, _, kwargs = _sent(session)
        assert method == "POST"
        assert kwargs["json"] == {"version": "1.2.0", "branch": "main"}
        assert result == {"committed": True, "version": "1.2.0"}

    def test_update_submodule(self):
        session, result = _run(
            "gitlab.update_submodule",
            {**P, "submodule": "lib/vendor", "branch": "main", "commit_sha": "abc"},
            FakeResponse(200, json_body={"id": "def", "title": "Update"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/projects/1/repository/submodules/lib%2Fvendor")
        assert kwargs["json"] == {"branch": "main", "commit_sha": "abc"}
        assert result["commit"]["id"] == "def"

    def test_housekeeping(self):
        session, result = _run(
            "gitlab.start_housekeeping", {**P, "task": "prune"}, FakeResponse(201)
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/1/housekeeping")
        assert kwargs["json"] == {"task": "prune"}
        assert result == {"started": True}


class TestExportImport:
    def test_project_export(self):
        session, result = _run("gitlab.schedule_project_export", P, FakeResponse(202))
        method, url, _ = _sent(session)
        assert method == "POST"
        assert url.endswith("/projects/1/export")
        assert result == {"scheduled": True}
        session, result = _run(
            "gitlab.get_project_export_status",
            P,
            FakeResponse(
                200,
                json_body={
                    "id": 1,
                    "export_status": "finished",
                    "_links": {"web_url": "https://gitlab.com/a/b/download_export"},
                },
            ),
        )
        assert _sent(session)[0] == "GET"
        assert result["export"]["export_status"] == "finished"
        assert result["export"]["web_url"].endswith("download_export")

    def test_import_status_and_remote_import(self):
        session, result = _run(
            "gitlab.get_project_import_status",
            P,
            FakeResponse(200, json_body={"id": 1, "import_status": "started"}),
        )
        assert _sent(session)[1].endswith("/projects/1/import")
        assert result["import"]["import_status"] == "started"
        session, result = _run(
            "gitlab.import_project_from_url",
            {"url": "https://s3.example.com/e.tar.gz", "path": "copy"},
            FakeResponse(201, json_body={"id": 9, "import_status": "scheduled"}),
        )
        _, url, kwargs = _sent(session)
        assert url.endswith("/projects/remote-import")
        assert kwargs["json"] == {
            "url": "https://s3.example.com/e.tar.gz",
            "path": "copy",
        }
        assert result["import"]["id"] == 9

    def test_remote_import_requires_https(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.import_project_from_url",
                {"url": "file:///etc/passwd", "path": "x"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_group_export(self):
        session, result = _run(
            "gitlab.schedule_group_export", {"group_id": 3}, FakeResponse(202)
        )
        assert _sent(session)[1].endswith("/groups/3/export")
        assert result == {"scheduled": True}


class TestAccountKeys:
    def test_counts_and_preferences(self):
        session, result = _run(
            "gitlab.get_my_counts",
            {},
            FakeResponse(200, json_body={"assigned_issues": 3, "todos": 1}),
        )
        assert _sent(session)[1].endswith("/api/v4/user_counts")
        assert result["counts"]["assigned_issues"] == 3
        session, result = _run(
            "gitlab.update_my_preferences",
            {"show_whitespace_in_diffs": False},
            FakeResponse(200, json_body={"show_whitespace_in_diffs": False}),
        )
        method, url, kwargs = _sent(session)
        assert method == "PUT"
        assert url.endswith("/user/preferences")
        assert kwargs["json"] == {"show_whitespace_in_diffs": False}
        session, _ = _run(
            "gitlab.get_my_preferences", {}, FakeResponse(200, json_body={})
        )
        assert _sent(session)[0] == "GET"

    def test_ssh_keys(self):
        session, result = _run(
            "gitlab.add_my_ssh_key",
            {"title": "laptop", "key": "ssh-ed25519 AAAA", "usage_type": "auth"},
            FakeResponse(201, json_body={"id": 4, "title": "laptop"}),
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/user/keys")
        assert kwargs["json"]["usage_type"] == "auth"
        assert result["key"]["id"] == 4
        session, result = _run(
            "gitlab.delete_my_ssh_key", {"key_id": 4}, FakeResponse(204)
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/user/keys/4")
        assert result == {"deleted": True, "key_id": 4}
        session, _ = _run(
            "gitlab.list_user_ssh_keys",
            {"user_id": "al"},
            FakeResponse(200, json_body=[{"id": 1}]),
        )
        assert _sent(session)[1].endswith("/users/al/keys")

    def test_gpg_and_emails(self):
        session, _ = _run(
            "gitlab.add_my_gpg_key",
            {"key": "-----BEGIN PGP PUBLIC KEY BLOCK-----"},
            FakeResponse(201, json_body={"id": 2}),
        )
        assert _sent(session)[1].endswith("/user/gpg_keys")
        session, _ = _run("gitlab.delete_my_gpg_key", {"key_id": 2}, FakeResponse(204))
        assert _sent(session)[1].endswith("/user/gpg_keys/2")
        session, result = _run(
            "gitlab.add_my_email",
            {"email": "b@x.com"},
            FakeResponse(201, json_body={"id": 3, "email": "b@x.com"}),
        )
        assert _sent(session)[2]["json"] == {"email": "b@x.com"}
        assert result["email"]["email"] == "b@x.com"
        session, result = _run(
            "gitlab.delete_my_email", {"email_id": 3}, FakeResponse(204)
        )
        assert _sent(session)[1].endswith("/user/emails/3")
        assert result == {"deleted": True, "email_id": 3}
        session, _ = _run(
            "gitlab.list_user_gpg_keys", {"user_id": 5}, FakeResponse(200, json_body=[])
        )
        assert _sent(session)[1].endswith("/users/5/gpg_keys")


def _gql(session, index=-1):
    args, kwargs = session.request.call_args_list[index]
    assert args[0] == "POST"
    assert args[1] == "https://gitlab.com/api/graphql"
    query = kwargs["json"]["query"]
    assert query.count("{") == query.count("}"), query
    return query, kwargs["json"]["variables"]


NS = {"namespace_type": "group", "namespace_path": "team"}


class TestEpicBoards:
    def test_epic_boards(self):
        session, result = _run(
            "gitlab.list_epic_boards",
            G3,
            FakeResponse(200, json_body=[{"id": 1, "name": "Epics", "labels": []}]),
        )
        assert _sent(session)[1].endswith("/groups/3/epic_boards")
        assert result["boards"][0]["name"] == "Epics"
        session, _ = _run(
            "gitlab.get_epic_board",
            {**G3, "board_id": 1},
            FakeResponse(200, json_body={"id": 1}),
        )
        assert _sent(session)[1].endswith("/groups/3/epic_boards/1")
        session, result = _run(
            "gitlab.list_epic_board_lists",
            {**G3, "board_id": 1},
            FakeResponse(200, json_body=[{"id": 4, "label": {"name": "Doing"}}]),
        )
        assert _sent(session)[1].endswith("/groups/3/epic_boards/1/lists")
        assert result["lists"][0]["label"] == "Doing"


class TestWorkItems:
    def test_list_work_item_types(self):
        session, result = _run(
            "gitlab.list_work_item_types",
            NS,
            FakeResponse(
                200,
                json_body={
                    "data": {
                        "ns": {
                            "workItemTypes": {
                                "nodes": [
                                    {
                                        "id": "gid://gitlab/WorkItems::Type/8",
                                        "name": "Epic",
                                    }
                                ]
                            }
                        }
                    }
                },
            ),
        )
        query, variables = _gql(session)
        assert "group(fullPath: $path)" in query
        assert variables == {"path": "team"}
        assert result["types"][0]["name"] == "Epic"

    def test_list_work_items(self):
        session, result = _run(
            "gitlab.list_work_items",
            {**NS, "types": ["EPIC"], "state": "opened", "first": 500},
            FakeResponse(
                200,
                json_body={
                    "data": {
                        "ns": {
                            "workItems": {
                                "nodes": [
                                    {
                                        "id": "gid://gitlab/WorkItem/5",
                                        "iid": "2",
                                        "title": "Big",
                                        "workItemType": {"name": "Epic"},
                                        "author": {"username": "al"},
                                    }
                                ],
                                "pageInfo": {"endCursor": "c1", "hasNextPage": True},
                            }
                        }
                    }
                },
            ),
        )
        query, variables = _gql(session)
        assert "workItems(types: $types, state: $state, first: $first)" in query
        assert "$types: [IssueType!]" in query
        assert variables == {
            "path": "team",
            "types": ["EPIC"],
            "state": "opened",
            "first": 100,
        }
        item = result["work_items"][0]
        assert item["type"] == "Epic"
        assert item["author"] == "al"
        assert result["next_cursor"] == "c1"
        assert result["has_next_page"] is True

    def test_get_work_item_flattens_widgets(self):
        session, result = _run(
            "gitlab.get_work_item",
            {"namespace_type": "project", "namespace_path": "team/app", "iid": 2},
            FakeResponse(
                200,
                json_body={
                    "data": {
                        "ns": {
                            "workItem": {
                                "id": "gid://gitlab/WorkItem/5",
                                "iid": "2",
                                "widgets": [
                                    {"type": "DESCRIPTION", "description": "text"},
                                    {
                                        "type": "ASSIGNEES",
                                        "assignees": {"nodes": [{"username": "al"}]},
                                    },
                                    {
                                        "type": "LABELS",
                                        "labels": {"nodes": [{"title": "bug"}]},
                                    },
                                    {
                                        "type": "HIERARCHY",
                                        "parent": None,
                                        "children": {
                                            "nodes": [
                                                {
                                                    "id": "gid://gitlab/WorkItem/6",
                                                    "iid": "3",
                                                    "title": "child",
                                                    "workItemType": {"name": "Task"},
                                                }
                                            ]
                                        },
                                    },
                                ],
                            }
                        }
                    }
                },
            ),
        )
        query, variables = _gql(session)
        assert "ns: namespace(fullPath: $path) { workItem(iid: $iid) {" in query
        assert "project(" not in query
        assert variables == {"path": "team/app", "iid": "2"}
        item = result["work_item"]
        assert item["description"] == "text"
        assert item["assignees"] == ["al"]
        assert item["labels"] == ["bug"]
        assert item["children"][0]["type"] == "Task"

    def test_get_work_item_not_found(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.get_work_item",
                {**NS, "iid": 9},
                FakeResponse(200, json_body={"data": {"ns": {"workItem": None}}}),
            )
        assert exc.value.code == NOT_FOUND

    def test_rejects_bad_namespace_type(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.list_work_items",
                {"namespace_type": "user", "namespace_path": "x"},
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "error, code",
        [
            (
                {
                    "message": "Argument 'iid' on Field 'workItem' has an invalid value",
                    "extensions": {"code": "argumentLiteralsIncompatible"},
                },
                BAD_REQUEST,
            ),
            (
                {
                    "message": "The resource that you are attempting to access does "
                    "not exist or you don't have permission to perform this action"
                },
                NOT_FOUND,
            ),
            ({"message": "no", "extensions": {"code": "NOT_FOUND"}}, NOT_FOUND),
            ({"message": "Internal server error: boom"}, UPSTREAM_ERROR),
            ({"message": "Request timed out. Please try again."}, UPSTREAM_ERROR),
        ],
    )
    def test_graphql_errors_map_by_content(self, error, code):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.delete_work_item",
                {"work_item_id": 5},
                FakeResponse(200, json_body={"errors": [error]}),
            )
        assert exc.value.code == code
        assert error["message"][:20] in exc.value.message

    def test_create_work_item(self):
        session, result = _run(
            "gitlab.create_work_item",
            {
                "namespace_path": "team",
                "work_item_type_id": "gid://gitlab/WorkItems::Type/8",
                "title": "Big",
                "description": "why",
            },
            FakeResponse(
                200,
                json_body={
                    "data": {
                        "workItemCreate": {
                            "workItem": {
                                "id": "gid://gitlab/WorkItem/5",
                                "title": "Big",
                            },
                            "errors": [],
                        }
                    }
                },
            ),
        )
        query, variables = _gql(session)
        assert "workItemCreate(input: $input)" in query
        assert variables["input"] == {
            "namespacePath": "team",
            "workItemTypeId": "gid://gitlab/WorkItems::Type/8",
            "title": "Big",
            "descriptionWidget": {"description": "why"},
        }
        assert result["work_item"]["id"] == "gid://gitlab/WorkItem/5"

    def test_update_work_item_accepts_numeric_id(self):
        session, _ = _run(
            "gitlab.update_work_item",
            {"work_item_id": 5, "state_event": "close"},
            FakeResponse(
                200,
                json_body={
                    "data": {"workItemUpdate": {"workItem": {"id": "x"}, "errors": []}}
                },
            ),
        )
        _, variables = _gql(session)
        assert variables["input"] == {
            "id": "gid://gitlab/WorkItem/5",
            "stateEvent": "CLOSE",
        }

    def test_mutation_errors_raise(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.update_work_item",
                {"work_item_id": 5, "title": "x"},
                FakeResponse(
                    200,
                    json_body={
                        "data": {"workItemUpdate": {"errors": ["Title is too long"]}}
                    },
                ),
            )
        assert "Title is too long" in exc.value.message

    def test_rejects_wrong_gid_model(self):
        with pytest.raises(ExecutionError) as exc:
            _run("gitlab.delete_work_item", {"work_item_id": "gid://gitlab/Issue/5"})
        assert exc.value.code == BAD_REQUEST

    def test_delete_work_item(self):
        session, result = _run(
            "gitlab.delete_work_item",
            {"work_item_id": "gid://gitlab/WorkItem/5"},
            FakeResponse(200, json_body={"data": {"workItemDelete": {"errors": []}}}),
        )
        query, variables = _gql(session)
        assert "workItemDelete" in query
        assert variables == {"input": {"id": "gid://gitlab/WorkItem/5"}}
        assert result == {"deleted": True, "work_item_id": "gid://gitlab/WorkItem/5"}

    def test_work_item_notes(self):
        session, result = _run(
            "gitlab.list_work_item_notes",
            {"work_item_id": 5, "first": 10},
            FakeResponse(
                200,
                json_body={
                    "data": {
                        "workItem": {
                            "widgets": [
                                {},
                                {
                                    "discussions": {
                                        "nodes": [
                                            {
                                                "id": "d1",
                                                "notes": {
                                                    "nodes": [
                                                        {
                                                            "id": "n1",
                                                            "body": "hi",
                                                            "author": {
                                                                "username": "al"
                                                            },
                                                        }
                                                    ]
                                                },
                                            }
                                        ],
                                        "pageInfo": {
                                            "endCursor": None,
                                            "hasNextPage": False,
                                        },
                                    }
                                },
                            ]
                        }
                    }
                },
            ),
        )
        query, variables = _gql(session)
        assert "discussions(first: $first)" in query
        assert variables == {"id": "gid://gitlab/WorkItem/5", "first": 10}
        assert result["discussions"][0]["notes"][0]["author"] == "al"
        assert result["has_next_page"] is False
        session, result = _run(
            "gitlab.create_work_item_note",
            {"work_item_id": 5, "body": "hi", "internal": True},
            FakeResponse(
                200,
                json_body={
                    "data": {
                        "createNote": {"note": {"id": "n2", "body": "hi"}, "errors": []}
                    }
                },
            ),
        )
        _, variables = _gql(session)
        assert variables["input"] == {
            "noteableId": "gid://gitlab/WorkItem/5",
            "body": "hi",
            "internal": True,
        }
        assert result["note"]["id"] == "n2"


INCIDENT = {"project_path": "team/app", "incident_iid": 4}
ISSUE_LOOKUP = FakeResponse(
    200, json_body={"data": {"project": {"issue": {"id": "gid://gitlab/Issue/77"}}}}
)


class TestIncidentTimeline:
    def test_list_events(self):
        session, result = _run(
            "gitlab.list_incident_timeline_events",
            INCIDENT,
            ISSUE_LOOKUP,
            FakeResponse(
                200,
                json_body={
                    "data": {
                        "project": {
                            "incidentManagementTimelineEvents": {
                                "nodes": [
                                    {
                                        "id": "gid://gitlab/IncidentManagement::TimelineEvent/1",
                                        "note": "paged",
                                        "occurredAt": "2026-01-01T00:00:00Z",
                                        "timelineEventTags": {
                                            "nodes": [{"name": "Start time"}]
                                        },
                                    }
                                ]
                            }
                        }
                    }
                },
            ),
        )
        _, lookup = _gql(session, 0)
        assert lookup == {"path": "team/app", "iid": "4"}
        query, variables = _gql(session, 1)
        assert "incidentManagementTimelineEvents(incidentId: $incident)" in query
        assert variables == {"path": "team/app", "incident": "gid://gitlab/Issue/77"}
        assert result["events"][0]["tags"] == ["Start time"]

    def test_unknown_incident(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.list_incident_timeline_events",
                INCIDENT,
                FakeResponse(200, json_body={"data": {"project": {"issue": None}}}),
            )
        assert exc.value.code == NOT_FOUND

    def test_create_and_delete_event(self):
        session, result = _run(
            "gitlab.create_incident_timeline_event",
            {
                **INCIDENT,
                "note": "mitigated",
                "occurred_at": "2026-01-01T01:00:00Z",
                "tag_names": ["Impact mitigated"],
            },
            ISSUE_LOOKUP,
            FakeResponse(
                200,
                json_body={
                    "data": {
                        "timelineEventCreate": {
                            "timelineEvent": {"id": "e1", "note": "mitigated"},
                            "errors": [],
                        }
                    }
                },
            ),
        )
        _, variables = _gql(session)
        assert variables["input"] == {
            "incidentId": "gid://gitlab/Issue/77",
            "note": "mitigated",
            "occurredAt": "2026-01-01T01:00:00Z",
            "timelineEventTagNames": ["Impact mitigated"],
        }
        assert result["event"]["note"] == "mitigated"
        session, result = _run(
            "gitlab.delete_incident_timeline_event",
            {"timeline_event_id": 1},
            FakeResponse(
                200, json_body={"data": {"timelineEventDestroy": {"errors": []}}}
            ),
        )
        _, variables = _gql(session)
        assert variables == {
            "input": {"id": "gid://gitlab/IncidentManagement::TimelineEvent/1"}
        }
        assert result["deleted"] is True


class TestVulnerabilities:
    def test_report_type_filter_lists_every_scanner(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "gitlab.list_vulnerabilities"
        )
        enum = cap["parameter_schema"]["properties"]["report_types"]["items"]["enum"]
        assert {"CONTAINER_SCANNING_FOR_REGISTRY", "SARIF"} <= set(enum)

    def test_list(self):
        session, result = _run(
            "gitlab.list_vulnerabilities",
            {
                "namespace_type": "project",
                "namespace_path": "team/app",
                "severities": ["CRITICAL"],
                "states": ["DETECTED"],
            },
            FakeResponse(
                200,
                json_body={
                    "data": {
                        "ns": {
                            "vulnerabilities": {
                                "nodes": [
                                    {
                                        "id": "gid://gitlab/Vulnerability/3",
                                        "severity": "CRITICAL",
                                        "reportType": "SAST",
                                        "primaryIdentifier": {"name": "CWE-79"},
                                    }
                                ],
                                "pageInfo": {"endCursor": "z", "hasNextPage": False},
                            }
                        }
                    }
                },
            ),
        )
        query, variables = _gql(session)
        assert "vulnerabilities(state: $states, severity: $severities)" in query
        assert variables == {
            "path": "team/app",
            "states": ["DETECTED"],
            "severities": ["CRITICAL"],
        }
        vuln = result["vulnerabilities"][0]
        assert vuln["report_type"] == "SAST"
        assert vuln["primary_identifier"] == "CWE-79"

    def test_get(self):
        session, result = _run(
            "gitlab.get_vulnerability",
            {"vulnerability_id": 3},
            FakeResponse(
                200,
                json_body={
                    "data": {
                        "vulnerability": {
                            "id": "gid://gitlab/Vulnerability/3",
                            "description": "XSS",
                            "solution": "escape",
                            "identifiers": [{"name": "CWE-79"}],
                        }
                    }
                },
            ),
        )
        _, variables = _gql(session)
        assert variables == {"id": "gid://gitlab/Vulnerability/3"}
        assert result["vulnerability"]["solution"] == "escape"

    def test_dismiss(self):
        session, result = _run(
            "gitlab.set_vulnerability_state",
            {
                "vulnerability_id": 3,
                "state": "dismiss",
                "comment": "test fixture",
                "dismissal_reason": "USED_IN_TESTS",
            },
            FakeResponse(
                200,
                json_body={
                    "data": {
                        "vulnerabilityDismiss": {
                            "vulnerability": {"id": "v", "state": "DISMISSED"},
                            "errors": [],
                        }
                    }
                },
            ),
        )
        query, variables = _gql(session)
        assert "vulnerabilityDismiss(input: $input)" in query
        assert "VulnerabilityDismissInput!" in query
        assert variables["input"] == {
            "id": "gid://gitlab/Vulnerability/3",
            "comment": "test fixture",
            "dismissalReason": "USED_IN_TESTS",
        }
        assert result["vulnerability"]["state"] == "DISMISSED"

    def test_confirm_ignores_dismissal_reason(self):
        session, _ = _run(
            "gitlab.set_vulnerability_state",
            {
                "vulnerability_id": 3,
                "state": "confirm",
                "dismissal_reason": "FALSE_POSITIVE",
            },
            FakeResponse(
                200,
                json_body={
                    "data": {
                        "vulnerabilityConfirm": {"vulnerability": {}, "errors": []}
                    }
                },
            ),
        )
        _, variables = _gql(session)
        assert variables["input"] == {"id": "gid://gitlab/Vulnerability/3"}

    def test_rejects_unknown_state(self):
        with pytest.raises(ExecutionError) as exc:
            _run(
                "gitlab.set_vulnerability_state",
                {"vulnerability_id": 3, "state": "delete"},
            )
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verify_success_issues_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"id": 1})])
        result = _adapter(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "gitlab.get_current_user"
        assert session.request.call_count == 1
        method, url, _ = _sent(session)
        assert method == "GET"
        assert url == "https://gitlab.com/api/v4/user"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"message": "401 Unauthorized"})]
        )
        result = _adapter(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_read_only_capability(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "gitlab.get_current_user"
        )
        assert not cap.get("destructive")


class TestPathSegmentEscaping:
    @pytest.mark.parametrize(
        "capability,key",
        [
            ("gitlab.merge_merge_request", "iid"),
            ("gitlab.get_commit", "sha"),
            ("gitlab.cancel_pipeline", "pipeline_id"),
            ("gitlab.retry_job", "job_id"),
            ("gitlab.delete_snippet", "snippet_id"),
        ],
    )
    def test_traversal_value_stays_in_one_segment(self, capability, key):
        session, _ = _run(
            capability, {"project_id": 1, key: "7/../../../../evil%2Frepo"}
        )
        url = _sent(session)[1]
        assert "/evil" not in url
        assert "7%2F..%2F..%2F..%2F..%2Fevil%252Frepo" in url

    def test_dot_dot_value_is_rejected(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute(
                "gitlab.merge_merge_request", {"project_id": 1, "iid": ".."}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()
