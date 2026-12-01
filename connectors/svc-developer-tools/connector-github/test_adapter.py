"""Tests for the GitHub adapter."""

import pytest

from adapter import GitHubAdapter
from capabilities import CAPABILITIES
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
)
from constellation_connector.testing import FakeResponse, fake_session


CREDS = {"access_token": "ghp_test"}


def _adapter(session) -> GitHubAdapter:
    a = GitHubAdapter(session=session)
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


# --- Repos ---


class TestRepos:
    def test_list_user_repos(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": 1,
                            "full_name": "alice/repo",
                            "name": "repo",
                            "owner": {"login": "alice"},
                            "private": False,
                            "default_branch": "main",
                            "stargazers_count": 42,
                        }
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute("github.list_repos", {}, CREDS)
        args, _ = session.request.call_args
        assert args[1].endswith("/user/repos")
        assert result["repos"][0]["full_name"] == "alice/repo"

    def test_list_org_repos(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter(session)
        adapter.execute("github.list_repos", {"org": "anthropic"}, CREDS)
        args, _ = session.request.call_args
        assert args[1].endswith("/orgs/anthropic/repos")

    def test_get_repo(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": 1,
                        "full_name": "a/b",
                        "name": "b",
                        "owner": {"login": "a"},
                        "default_branch": "main",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute("github.get_repo", {"owner": "a", "repo": "b"}, CREDS)
        assert result["repo"]["full_name"] == "a/b"

    def test_get_repo_missing_args(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.get_repo", {"owner": "a"}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Contents ---


class TestContents:
    def test_get_file_contents_file(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "type": "file",
                        "name": "README.md",
                        "path": "README.md",
                        "size": 100,
                        "encoding": "base64",
                        "content": "SGVsbG8=",
                        "sha": "deadbeef",
                        "html_url": "https://github.com/a/b/blob/main/README.md",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.get_file_contents",
            {"owner": "a", "repo": "b", "path": "README.md", "ref": "main"},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["ref"] == "main"
        assert result["type"] == "file"
        assert result["content"] == "SGVsbG8="

    def test_get_file_contents_directory(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "name": "a.py",
                            "path": "src/a.py",
                            "type": "file",
                            "size": 1,
                            "sha": "s1",
                        },
                        {
                            "name": "sub",
                            "path": "src/sub",
                            "type": "dir",
                            "size": 0,
                            "sha": "s2",
                        },
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.get_file_contents",
            {"owner": "a", "repo": "b", "path": "src"},
            CREDS,
        )
        assert result["type"] == "directory"
        assert len(result["entries"]) == 2
        assert result["entries"][1]["type"] == "dir"


# --- Pulls ---


class TestPulls:
    def test_list_pulls(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "number": 1,
                            "title": "Add tests",
                            "state": "open",
                            "user": {"login": "alice"},
                            "head": {"ref": "feat/test"},
                            "base": {"ref": "main"},
                            "draft": False,
                        }
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.list_pulls",
            {"owner": "a", "repo": "b", "state": "open"},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["state"] == "open"
        assert result["pulls"][0]["number"] == 1
        assert result["pulls"][0]["base"] == "main"

    def test_get_pull_includes_body(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "number": 7,
                        "title": "fix bug",
                        "state": "open",
                        "user": {"login": "alice"},
                        "head": {"ref": "fix"},
                        "base": {"ref": "main"},
                        "body": "Fixes issue.",
                        "additions": 5,
                        "deletions": 1,
                        "changed_files": 1,
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.get_pull",
            {"owner": "a", "repo": "b", "number": 7},
            CREDS,
        )
        assert result["pull"]["body"] == "Fixes issue."
        assert result["pull"]["additions"] == 5

    def test_create_pull_comment(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": 99,
                        "user": {"login": "bot"},
                        "body": "Looks good",
                        "html_url": "https://github.com/x",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.create_pull_comment",
            {"owner": "a", "repo": "b", "number": 7, "body": "Looks good"},
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[0] == "POST"
        assert kwargs["json"] == {"body": "Looks good"}
        assert result["comment"]["id"] == 99


# --- Issues ---


class TestIssues:
    def test_list_issues_filters_out_prs(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "number": 1,
                            "title": "Bug",
                            "state": "open",
                            "user": {"login": "a"},
                            "labels": [],
                        },
                        {
                            "number": 2,
                            "title": "PR",
                            "state": "open",
                            "user": {"login": "a"},
                            "labels": [],
                            "pull_request": {"url": "..."},
                        },
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.list_issues", {"owner": "a", "repo": "b"}, CREDS
        )
        assert len(result["issues"]) == 1
        assert result["issues"][0]["number"] == 1

    def test_list_issues_labels_array_joined(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter(session)
        adapter.execute(
            "github.list_issues",
            {"owner": "a", "repo": "b", "labels": ["bug", "p1"]},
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
                        "number": 10,
                        "title": "New",
                        "state": "open",
                        "user": {"login": "alice"},
                        "labels": [{"name": "bug"}],
                        "assignees": [],
                        "body": "Body text",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.create_issue",
            {
                "owner": "a",
                "repo": "b",
                "title": "New",
                "body": "Body text",
                "labels": ["bug"],
            },
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["json"]["title"] == "New"
        assert kwargs["json"]["labels"] == ["bug"]
        assert result["issue"]["number"] == 10
        assert result["issue"]["labels"] == ["bug"]

    def test_create_issue_missing_title(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "github.create_issue",
                {"owner": "a", "repo": "b"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- User ---


class TestUser:
    def test_get_authenticated_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "login": "alice",
                        "id": 1,
                        "name": "Alice",
                        "email": None,
                        "type": "User",
                        "html_url": "https://github.com/alice",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute("github.get_authenticated_user", {}, CREDS)
        assert result["user"]["login"] == "alice"
        assert result["user"]["type"] == "User"


# --- Error mapping ---


class TestVerify:
    def test_verify_runs_get_authenticated_user_once(self):
        session = fake_session([FakeResponse(200, json_body={"login": "alice"})])
        result = _adapter(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "github.get_authenticated_user"
        assert session.request.call_count == 1
        args, _ = session.request.call_args
        assert args[0] == "GET"
        assert args[1] == "https://api.github.com/user"

    def test_verify_401_does_not_fall_back(self):
        session = fake_session(
            [FakeResponse(401, json_body={"message": "Bad credentials"})]
        )
        result = _adapter(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_a_safe_capability(self):
        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "github.get_authenticated_user"
        )
        assert not cap.get("destructive")


class TestErrors:
    def test_unknown_capability(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.nope", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_token(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.list_repos", {}, {})
        assert exc.value.code == INVALID_TOKEN

    def test_401(self):
        session = fake_session(
            [FakeResponse(401, json_body={"message": "Bad credentials"})]
        )
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.list_repos", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_403_rate_limited(self):
        session = fake_session(
            [
                FakeResponse(
                    403,
                    json_body={"message": "API rate limit exceeded"},
                    headers={"X-RateLimit-Remaining": "0"},
                )
            ]
            * 4
        )
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.list_repos", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_403_forbidden_not_rate_limited(self):
        session = fake_session(
            [
                FakeResponse(
                    403,
                    json_body={"message": "Forbidden"},
                    headers={"X-RateLimit-Remaining": "100"},
                )
            ]
        )
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.list_repos", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404(self):
        session = fake_session([FakeResponse(404, json_body={"message": "Not Found"})])
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.get_repo", {"owner": "a", "repo": "missing"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_422(self):
        session = fake_session(
            [FakeResponse(422, json_body={"message": "Validation Failed"})]
        )
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "github.create_issue", {"owner": "a", "repo": "b", "title": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_500_retryable(self):
        session = fake_session([FakeResponse(500)] * 4)
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.list_repos", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True


# --- Commits ---


class TestCommits:
    def test_list_commits(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "sha": "abc123",
                            "commit": {
                                "message": "fix: x",
                                "author": {
                                    "name": "alice",
                                    "email": "a@x",
                                    "date": "2026-01-01T00:00:00Z",
                                },
                            },
                            "author": {"login": "alice"},
                            "html_url": "https://github.com/a/b/commit/abc123",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.list_commits",
            {"owner": "a", "repo": "b", "sha": "main", "per_page": 5},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["sha"] == "main"
        assert kwargs["params"]["per_page"] == 5
        assert result["commits"][0]["sha"] == "abc123"
        assert result["commits"][0]["author"]["login"] == "alice"

    def test_get_commit_includes_files(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "sha": "abc123",
                        "commit": {
                            "message": "fix",
                            "author": {"name": "a", "email": "x", "date": "t"},
                        },
                        "stats": {"additions": 3, "deletions": 1, "total": 4},
                        "files": [
                            {
                                "filename": "main.py",
                                "status": "modified",
                                "additions": 3,
                                "deletions": 1,
                                "patch": "@@",
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.get_commit", {"owner": "a", "repo": "b", "ref": "abc123"}, CREDS
        )
        assert result["commit"]["stats"]["total"] == 4
        assert result["commit"]["files"][0]["filename"] == "main.py"

    def test_get_commit_missing_ref(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.get_commit", {"owner": "a", "repo": "b"}, CREDS)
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
                            "id": 9,
                            "tag_name": "v1.0",
                            "name": "v1.0",
                            "draft": False,
                            "prerelease": False,
                        }
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.list_releases", {"owner": "a", "repo": "b"}, CREDS
        )
        assert result["releases"][0]["tag_name"] == "v1.0"

    def test_create_release(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": 10,
                        "tag_name": "v2.0",
                        "name": "Release 2.0",
                        "draft": False,
                        "prerelease": False,
                        "body": "Changelog…",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.create_release",
            {
                "owner": "a",
                "repo": "b",
                "tag_name": "v2.0",
                "name": "Release 2.0",
                "draft": False,
            },
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["json"]["tag_name"] == "v2.0"
        assert kwargs["json"]["draft"] is False
        assert result["release"]["id"] == 10

    def test_create_release_422_existing_tag(self):
        session = fake_session(
            [FakeResponse(422, json_body={"message": "Validation Failed"})]
        )
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "github.create_release",
                {"owner": "a", "repo": "b", "tag_name": "v2.0"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Workflows ---


class TestWorkflows:
    def test_list_workflows(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "total_count": 1,
                        "workflows": [
                            {
                                "id": 1,
                                "name": "CI",
                                "path": ".github/workflows/ci.yml",
                                "state": "active",
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.list_workflows", {"owner": "a", "repo": "b"}, CREDS
        )
        assert result["total_count"] == 1
        assert result["workflows"][0]["name"] == "CI"

    def test_list_workflow_runs_with_workflow(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "total_count": 1,
                        "workflow_runs": [
                            {
                                "id": 99,
                                "name": "CI",
                                "head_branch": "main",
                                "status": "completed",
                                "conclusion": "success",
                                "workflow_id": 1,
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.list_workflow_runs",
            {"owner": "a", "repo": "b", "workflow_id": "ci.yml", "status": "success"},
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert "/actions/workflows/ci.yml/runs" in args[1]
        assert kwargs["params"]["status"] == "success"
        assert result["workflow_runs"][0]["id"] == 99

    def test_get_workflow_run(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 99, "status": "completed"})]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.get_workflow_run",
            {"owner": "a", "repo": "b", "run_id": 99},
            CREDS,
        )
        assert result["workflow_run"]["id"] == 99

    def test_list_workflow_run_jobs(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "total_count": 1,
                        "jobs": [
                            {
                                "id": 1,
                                "name": "test",
                                "status": "completed",
                                "conclusion": "success",
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.list_workflow_run_jobs",
            {"owner": "a", "repo": "b", "run_id": 99, "filter": "latest"},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["filter"] == "latest"
        assert result["jobs"][0]["name"] == "test"

    def test_rerun_workflow_run(self):
        session = fake_session([FakeResponse(201)])
        adapter = _adapter(session)
        result = adapter.execute(
            "github.rerun_workflow_run",
            {"owner": "a", "repo": "b", "run_id": 99},
            CREDS,
        )
        assert result["rerun"] is True

    def test_rerun_workflow_run_409_treated_as_success(self):
        session = fake_session(
            [FakeResponse(409, json_body={"message": "already terminal"})]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.rerun_workflow_run",
            {"owner": "a", "repo": "b", "run_id": 99},
            CREDS,
        )
        assert result["rerun"] is True

    def test_rerun_failed_jobs(self):
        session = fake_session([FakeResponse(201)])
        adapter = _adapter(session)
        result = adapter.execute(
            "github.rerun_failed_jobs",
            {"owner": "a", "repo": "b", "run_id": 99},
            CREDS,
        )
        assert result["rerun_failed_jobs"] is True

    def test_cancel_workflow_run(self):
        session = fake_session([FakeResponse(202)])
        adapter = _adapter(session)
        result = adapter.execute(
            "github.cancel_workflow_run",
            {"owner": "a", "repo": "b", "run_id": 99},
            CREDS,
        )
        assert result["cancelled"] is True

    def test_dispatch_workflow(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter(session)
        result = adapter.execute(
            "github.dispatch_workflow",
            {
                "owner": "a",
                "repo": "b",
                "workflow_id": "deploy.yml",
                "ref": "main",
                "inputs": {"env": "staging"},
            },
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert "/actions/workflows/deploy.yml/dispatches" in args[1]
        assert kwargs["json"] == {"ref": "main", "inputs": {"env": "staging"}}
        assert result["dispatched"] is True

    def test_dispatch_workflow_422(self):
        session = fake_session(
            [FakeResponse(422, json_body={"message": "no workflow_dispatch trigger"})]
        )
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "github.dispatch_workflow",
                {"owner": "a", "repo": "b", "workflow_id": "x", "ref": "main"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Deployments ---


class TestDeployments:
    def test_list_deployments(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": 1,
                            "sha": "abc",
                            "ref": "main",
                            "environment": "prod",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.list_deployments",
            {"owner": "a", "repo": "b", "environment": "prod"},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["environment"] == "prod"
        assert result["deployments"][0]["environment"] == "prod"

    def test_create_deployment(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": 5,
                        "sha": "abc",
                        "ref": "main",
                        "environment": "staging",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.create_deployment",
            {
                "owner": "a",
                "repo": "b",
                "ref": "main",
                "environment": "staging",
                "auto_merge": False,
                "required_contexts": [],
            },
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["json"]["ref"] == "main"
        assert kwargs["json"]["auto_merge"] is False
        assert kwargs["json"]["required_contexts"] == []
        assert result["deployment"]["id"] == 5

    def test_create_deployment_status(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": 99,
                        "state": "success",
                        "environment": "prod",
                        "created_at": "t",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.create_deployment_status",
            {
                "owner": "a",
                "repo": "b",
                "deployment_id": 5,
                "state": "success",
                "environment_url": "https://x",
            },
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["json"]["state"] == "success"
        assert kwargs["json"]["environment_url"] == "https://x"
        assert result["status"]["state"] == "success"

    def test_create_deployment_status_missing_state(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "github.create_deployment_status",
                {"owner": "a", "repo": "b", "deployment_id": 5},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- PR reviews + merge + update ---


class TestPRReviewsAndMerge:
    def test_list_review_comments(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": 1,
                            "user": {"login": "alice"},
                            "body": "nit",
                            "path": "main.py",
                            "line": 10,
                            "commit_id": "abc",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.list_review_comments",
            {"owner": "a", "repo": "b", "number": 7},
            CREDS,
        )
        assert result["comments"][0]["line"] == 10

    def test_create_review_comment(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": 42,
                        "user": {"login": "alice"},
                        "body": "looks wrong",
                        "path": "main.py",
                        "line": 10,
                        "commit_id": "abc",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.create_review_comment",
            {
                "owner": "a",
                "repo": "b",
                "number": 7,
                "body": "looks wrong",
                "commit_id": "abc",
                "path": "main.py",
                "line": 10,
                "side": "RIGHT",
            },
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["json"]["line"] == 10
        assert kwargs["json"]["side"] == "RIGHT"
        assert result["comment"]["id"] == 42

    def test_create_review_comment_missing_commit_id(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "github.create_review_comment",
                {
                    "owner": "a",
                    "repo": "b",
                    "number": 7,
                    "body": "x",
                    "path": "x",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_review_approve(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": 1,
                        "state": "APPROVED",
                        "user": {"login": "alice"},
                        "body": "lgtm",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.create_review",
            {
                "owner": "a",
                "repo": "b",
                "number": 7,
                "event": "APPROVE",
                "body": "lgtm",
            },
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["json"]["event"] == "APPROVE"
        assert result["review"]["state"] == "APPROVED"

    def test_merge_pull(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "sha": "merged-sha",
                        "merged": True,
                        "message": "Pull Request successfully merged",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.merge_pull",
            {
                "owner": "a",
                "repo": "b",
                "number": 7,
                "merge_method": "squash",
                "commit_title": "feat: x",
            },
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[0] == "PUT"
        assert kwargs["json"]["merge_method"] == "squash"
        assert result["merge"]["merged"] is True

    def test_merge_pull_409_conflict(self):
        session = fake_session(
            [FakeResponse(409, json_body={"message": "Head branch was modified"})]
        )
        adapter = _adapter(session)
        with pytest.raises(ExecutionError):
            adapter.execute(
                "github.merge_pull",
                {"owner": "a", "repo": "b", "number": 7},
                CREDS,
            )

    def test_update_pull(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "number": 7,
                        "title": "new title",
                        "state": "open",
                        "user": {"login": "alice"},
                        "head": {"ref": "x"},
                        "base": {"ref": "main"},
                        "body": "new body",
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.update_pull",
            {"owner": "a", "repo": "b", "number": 7, "title": "new title"},
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[0] == "PATCH"
        assert kwargs["json"]["title"] == "new title"
        assert result["pull"]["title"] == "new title"

    def test_update_pull_requires_field(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "github.update_pull",
                {"owner": "a", "repo": "b", "number": 7},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Search ---


class TestSearch:
    def test_search_issues(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "total_count": 1,
                        "incomplete_results": False,
                        "items": [{"number": 1, "title": "Bug"}],
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.search_issues", {"q": "is:open repo:a/b"}, CREDS
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["q"] == "is:open repo:a/b"
        assert result["total_count"] == 1
        assert result["issues"][0]["number"] == 1

    def test_search_code(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "total_count": 0,
                        "incomplete_results": False,
                        "items": [],
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute("github.search_code", {"q": "TODO repo:a/b"}, CREDS)
        assert result["code"] == []

    def test_search_repositories(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "total_count": 1,
                        "incomplete_results": False,
                        "items": [{"id": 1, "full_name": "a/b"}],
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.search_repositories",
            {"q": "language:python", "sort": "stars"},
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"]["sort"] == "stars"
        assert result["repositories"][0]["full_name"] == "a/b"

    def test_search_missing_q(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.search_issues", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- Gists ---


class TestGists:
    def test_list_gists(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "abc",
                            "description": "a gist",
                            "public": True,
                            "owner": {"login": "alice"},
                        }
                    ],
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute("github.list_gists", {}, CREDS)
        assert result["gists"][0]["id"] == "abc"

    def test_get_gist(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "abc",
                        "description": "x",
                        "public": True,
                        "owner": {"login": "alice"},
                        "files": {
                            "hello.py": {
                                "filename": "hello.py",
                                "type": "text/plain",
                                "language": "Python",
                                "size": 1,
                                "raw_url": "https://x",
                                "content": "print(1)",
                            }
                        },
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute("github.get_gist", {"gist_id": "abc"}, CREDS)
        assert result["gist"]["files"]["hello.py"]["content"] == "print(1)"

    def test_create_gist(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "new",
                        "description": "d",
                        "public": False,
                        "owner": {"login": "alice"},
                        "files": {},
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.create_gist",
            {
                "files": {"a.py": {"content": "x"}},
                "description": "d",
                "public": False,
            },
            CREDS,
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["json"]["files"] == {"a.py": {"content": "x"}}
        assert kwargs["json"]["public"] is False
        assert result["gist"]["id"] == "new"

    def test_update_gist(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "abc",
                        "description": "new",
                        "public": True,
                        "owner": {"login": "alice"},
                        "files": {},
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.update_gist",
            {"gist_id": "abc", "description": "new"},
            CREDS,
        )
        args, _ = session.request.call_args
        assert args[0] == "PATCH"
        assert result["gist"]["description"] == "new"

    def test_delete_gist(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter(session)
        result = adapter.execute("github.delete_gist", {"gist_id": "abc"}, CREDS)
        assert result["deleted"] is True
        assert result["gist_id"] == "abc"

    def test_delete_gist_404(self):
        session = fake_session([FakeResponse(404, json_body={"message": "Not Found"})])
        adapter = _adapter(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.delete_gist", {"gist_id": "nope"}, CREDS)
        assert exc.value.code == NOT_FOUND


# --- Contents write ---


class TestContentsWrite:
    def test_create_or_update_file(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "content": {
                            "name": "f.md",
                            "path": "docs/f.md",
                            "sha": "blob",
                            "size": 1,
                            "html_url": "https://x",
                        },
                        "commit": {
                            "sha": "commit",
                            "html_url": "https://y",
                            "message": "add",
                        },
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.create_or_update_file",
            {
                "owner": "a",
                "repo": "b",
                "path": "docs/f.md",
                "message": "add",
                "content": "SGVsbG8=",
                "branch": "main",
            },
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[0] == "PUT"
        assert kwargs["json"]["content"] == "SGVsbG8="
        assert kwargs["json"]["branch"] == "main"
        assert result["content"]["sha"] == "blob"
        assert result["commit"]["sha"] == "commit"

    def test_create_or_update_file_missing_content(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "github.create_or_update_file",
                {"owner": "a", "repo": "b", "path": "x", "message": "m"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_file(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "commit": {
                            "sha": "commit",
                            "html_url": "https://y",
                            "message": "del",
                        }
                    },
                )
            ]
        )
        adapter = _adapter(session)
        result = adapter.execute(
            "github.delete_file",
            {
                "owner": "a",
                "repo": "b",
                "path": "f.md",
                "message": "del",
                "sha": "blob",
            },
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[0] == "DELETE"
        assert kwargs["json"]["sha"] == "blob"
        assert result["deleted"] is True
        assert result["commit"]["sha"] == "commit"

    def test_delete_file_missing_sha(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "github.delete_file",
                {"owner": "a", "repo": "b", "path": "x", "message": "m"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# --- Table-driven route coverage ---

BASE = "https://api.github.com"
R = "/repos/o/r"
OR = {"owner": "o", "repo": "r"}

_ISSUE = {"id": 9, "number": 5, "title": "t", "state": "open", "labels": []}
_COMMENT = {"id": 3, "body": "hi", "user": {"login": "u"}}
_LABEL = {"id": 1, "name": "bug", "color": "f00"}
_MILESTONE = {"number": 2, "title": "v1", "state": "open"}
_EVENT = {
    "id": 7,
    "event": "labeled",
    "actor": {"login": "u"},
    "label": {"name": "bug"},
}


def _dig(obj, dotted):
    for part in dotted.split("."):
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    return obj


# (capability, params, response, method, path, query, json_body, expected)
ROUTE_CASES = [
    # Issues
    (
        "github.update_issue",
        {
            **OR,
            "number": 5,
            "state": "closed",
            "state_reason": "completed",
            "milestone": None,
        },
        _ISSUE,
        "PATCH",
        f"{R}/issues/5",
        None,
        {"state": "closed", "state_reason": "completed", "milestone": None},
        {"issue.id": 9},
    ),
    (
        "github.list_user_issues",
        {"filter": "assigned", "state": "open", "per_page": 5},
        [_ISSUE],
        "GET",
        "/issues",
        {"filter": "assigned", "state": "open", "per_page": 5},
        None,
        {"issues.0.number": 5},
    ),
    (
        "github.list_org_issues",
        {"org": "acme", "filter": "all"},
        [_ISSUE],
        "GET",
        "/orgs/acme/issues",
        {"filter": "all"},
        None,
        {"issues.0.number": 5},
    ),
    (
        "github.list_issue_comments",
        {**OR, "number": 5, "since": "2024-01-01T00:00:00Z"},
        [_COMMENT],
        "GET",
        f"{R}/issues/5/comments",
        {"since": "2024-01-01T00:00:00Z"},
        None,
        {"comments.0.user": "u"},
    ),
    (
        "github.list_repo_issue_comments",
        {**OR, "sort": "updated", "direction": "desc"},
        [_COMMENT],
        "GET",
        f"{R}/issues/comments",
        {"sort": "updated", "direction": "desc"},
        None,
        {"comments.0.id": 3},
    ),
    (
        "github.get_issue_comment",
        {**OR, "comment_id": 3},
        _COMMENT,
        "GET",
        f"{R}/issues/comments/3",
        None,
        None,
        {"comment.body": "hi"},
    ),
    (
        "github.update_issue_comment",
        {**OR, "comment_id": 3, "body": "edited"},
        {**_COMMENT, "body": "edited"},
        "PATCH",
        f"{R}/issues/comments/3",
        None,
        {"body": "edited"},
        {"comment.body": "edited"},
    ),
    (
        "github.delete_issue_comment",
        {**OR, "comment_id": 3},
        None,
        "DELETE",
        f"{R}/issues/comments/3",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.list_issue_events",
        {**OR, "number": 5},
        [_EVENT],
        "GET",
        f"{R}/issues/5/events",
        None,
        None,
        {"events.0.label": "bug"},
    ),
    (
        "github.list_repo_issue_events",
        OR,
        [_EVENT],
        "GET",
        f"{R}/issues/events",
        None,
        None,
        {"events.0.actor": "u"},
    ),
    (
        "github.get_issue_event",
        {**OR, "event_id": 7},
        _EVENT,
        "GET",
        f"{R}/issues/events/7",
        None,
        None,
        {"event.event": "labeled"},
    ),
    (
        "github.list_issue_timeline",
        {**OR, "number": 5},
        [{"event": "commented", "user": {"login": "u"}, "body": "x"}],
        "GET",
        f"{R}/issues/5/timeline",
        None,
        None,
        {"timeline.0.actor": "u", "timeline.0.body": "x"},
    ),
    (
        "github.lock_issue",
        {**OR, "number": 5, "lock_reason": "resolved"},
        None,
        "PUT",
        f"{R}/issues/5/lock",
        None,
        {"lock_reason": "resolved"},
        {"locked": True},
    ),
    (
        "github.unlock_issue",
        {**OR, "number": 5},
        None,
        "DELETE",
        f"{R}/issues/5/lock",
        None,
        None,
        {"locked": False},
    ),
    (
        "github.list_assignees",
        OR,
        [{"login": "u", "id": 1}],
        "GET",
        f"{R}/assignees",
        None,
        None,
        {"assignees.0.login": "u"},
    ),
    (
        "github.add_assignees",
        {**OR, "number": 5, "assignees": ["u"]},
        _ISSUE,
        "POST",
        f"{R}/issues/5/assignees",
        None,
        {"assignees": ["u"]},
        {"issue.number": 5},
    ),
    (
        "github.remove_assignees",
        {**OR, "number": 5, "assignees": ["u"]},
        _ISSUE,
        "DELETE",
        f"{R}/issues/5/assignees",
        None,
        {"assignees": ["u"]},
        {"issue.number": 5},
    ),
    (
        "github.list_issue_labels",
        {**OR, "number": 5},
        [_LABEL],
        "GET",
        f"{R}/issues/5/labels",
        None,
        None,
        {"labels.0.name": "bug"},
    ),
    (
        "github.add_issue_labels",
        {**OR, "number": 5, "labels": ["bug"]},
        [_LABEL],
        "POST",
        f"{R}/issues/5/labels",
        None,
        {"labels": ["bug"]},
        {"labels.0.name": "bug"},
    ),
    (
        "github.set_issue_labels",
        {**OR, "number": 5, "labels": ["bug"]},
        [_LABEL],
        "PUT",
        f"{R}/issues/5/labels",
        None,
        {"labels": ["bug"]},
        {"labels.0.color": "f00"},
    ),
    (
        "github.remove_issue_label",
        {**OR, "number": 5, "name": "needs review"},
        [],
        "DELETE",
        f"{R}/issues/5/labels/needs%20review",
        None,
        None,
        {"labels": []},
    ),
    (
        "github.remove_all_issue_labels",
        {**OR, "number": 5},
        None,
        "DELETE",
        f"{R}/issues/5/labels",
        None,
        None,
        {"labels": []},
    ),
    (
        "github.list_labels",
        {**OR, "per_page": 50},
        [_LABEL],
        "GET",
        f"{R}/labels",
        {"per_page": 50},
        None,
        {"labels.0.id": 1},
    ),
    (
        "github.get_label",
        {**OR, "name": "bug"},
        _LABEL,
        "GET",
        f"{R}/labels/bug",
        None,
        None,
        {"label.name": "bug"},
    ),
    (
        "github.create_label",
        {**OR, "name": "bug", "color": "f00"},
        _LABEL,
        "POST",
        f"{R}/labels",
        None,
        {"name": "bug", "color": "f00"},
        {"label.name": "bug"},
    ),
    (
        "github.update_label",
        {**OR, "name": "bug", "new_name": "defect"},
        {**_LABEL, "name": "defect"},
        "PATCH",
        f"{R}/labels/bug",
        None,
        {"new_name": "defect"},
        {"label.name": "defect"},
    ),
    (
        "github.delete_label",
        {**OR, "name": "bug"},
        None,
        "DELETE",
        f"{R}/labels/bug",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.list_milestones",
        {**OR, "state": "all", "sort": "due_on"},
        [_MILESTONE],
        "GET",
        f"{R}/milestones",
        {"state": "all", "sort": "due_on"},
        None,
        {"milestones.0.title": "v1"},
    ),
    (
        "github.get_milestone",
        {**OR, "milestone_number": 2},
        _MILESTONE,
        "GET",
        f"{R}/milestones/2",
        None,
        None,
        {"milestone.number": 2},
    ),
    (
        "github.create_milestone",
        {**OR, "title": "v1", "due_on": "2025-01-01T00:00:00Z"},
        _MILESTONE,
        "POST",
        f"{R}/milestones",
        None,
        {"title": "v1", "due_on": "2025-01-01T00:00:00Z"},
        {"milestone.title": "v1"},
    ),
    (
        "github.update_milestone",
        {**OR, "milestone_number": 2, "state": "closed"},
        {**_MILESTONE, "state": "closed"},
        "PATCH",
        f"{R}/milestones/2",
        None,
        {"state": "closed"},
        {"milestone.state": "closed"},
    ),
    (
        "github.delete_milestone",
        {**OR, "milestone_number": 2},
        None,
        "DELETE",
        f"{R}/milestones/2",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.list_milestone_labels",
        {**OR, "milestone_number": 2},
        [_LABEL],
        "GET",
        f"{R}/milestones/2/labels",
        None,
        None,
        {"labels.0.name": "bug"},
    ),
    (
        "github.list_sub_issues",
        {**OR, "number": 5},
        [_ISSUE],
        "GET",
        f"{R}/issues/5/sub_issues",
        None,
        None,
        {"issues.0.id": 9},
    ),
    (
        "github.get_parent_issue",
        {**OR, "number": 5},
        _ISSUE,
        "GET",
        f"{R}/issues/5/parent",
        None,
        None,
        {"issue.number": 5},
    ),
    (
        "github.add_sub_issue",
        {**OR, "number": 5, "sub_issue_id": 9, "replace_parent": True},
        _ISSUE,
        "POST",
        f"{R}/issues/5/sub_issues",
        None,
        {"sub_issue_id": 9, "replace_parent": True},
        {"issue.number": 5},
    ),
    (
        "github.remove_sub_issue",
        {**OR, "number": 5, "sub_issue_id": 9},
        _ISSUE,
        "DELETE",
        f"{R}/issues/5/sub_issue",
        None,
        {"sub_issue_id": 9},
        {"issue.number": 5},
    ),
    (
        "github.reprioritize_sub_issue",
        {**OR, "number": 5, "sub_issue_id": 9, "after_id": 8},
        _ISSUE,
        "PATCH",
        f"{R}/issues/5/sub_issues/priority",
        None,
        {"sub_issue_id": 9, "after_id": 8},
        {"issue.number": 5},
    ),
    (
        "github.list_issue_blocked_by",
        {**OR, "number": 5},
        [_ISSUE],
        "GET",
        f"{R}/issues/5/dependencies/blocked_by",
        None,
        None,
        {"issues.0.id": 9},
    ),
    (
        "github.list_issue_blocking",
        {**OR, "number": 5},
        [_ISSUE],
        "GET",
        f"{R}/issues/5/dependencies/blocking",
        None,
        None,
        {"issues.0.id": 9},
    ),
    (
        "github.add_issue_blocked_by",
        {**OR, "number": 5, "issue_id": 9},
        _ISSUE,
        "POST",
        f"{R}/issues/5/dependencies/blocked_by",
        None,
        {"issue_id": 9},
        {"issue.number": 5},
    ),
    (
        "github.remove_issue_blocked_by",
        {**OR, "number": 5, "issue_id": 9},
        _ISSUE,
        "DELETE",
        f"{R}/issues/5/dependencies/blocked_by/9",
        None,
        None,
        {"issue.number": 5},
    ),
    # Pulls
    (
        "github.create_pull",
        {**OR, "title": "T", "head": "feat", "base": "main", "draft": True},
        {"number": 4, "title": "T", "head": {"ref": "feat"}, "base": {"ref": "main"}},
        "POST",
        f"{R}/pulls",
        None,
        {"title": "T", "head": "feat", "base": "main", "draft": True},
        {"pull.number": 4, "pull.head": "feat"},
    ),
    (
        "github.list_pull_commits",
        {**OR, "number": 4},
        [{"sha": "abc", "commit": {"message": "m"}}],
        "GET",
        f"{R}/pulls/4/commits",
        None,
        None,
        {"commits.0.sha": "abc"},
    ),
    (
        "github.list_pull_files",
        {**OR, "number": 4, "per_page": 100},
        [{"filename": "a.py", "status": "modified", "patch": "@@"}],
        "GET",
        f"{R}/pulls/4/files",
        {"per_page": 100},
        None,
        {"files.0.filename": "a.py", "files.0.patch": "@@"},
    ),
    (
        "github.update_pull_branch",
        {**OR, "number": 4, "expected_head_sha": "abc"},
        {"message": "Updating pull request branch."},
        "PUT",
        f"{R}/pulls/4/update-branch",
        None,
        {"expected_head_sha": "abc"},
        {"updated": True},
    ),
    (
        "github.list_pull_reviews",
        {**OR, "number": 4},
        [{"id": 11, "state": "APPROVED", "user": {"login": "u"}}],
        "GET",
        f"{R}/pulls/4/reviews",
        None,
        None,
        {"reviews.0.state": "APPROVED", "reviews.0.user": "u"},
    ),
    (
        "github.get_review",
        {**OR, "number": 4, "review_id": 11},
        {"id": 11, "state": "COMMENTED"},
        "GET",
        f"{R}/pulls/4/reviews/11",
        None,
        None,
        {"review.id": 11},
    ),
    (
        "github.update_review",
        {**OR, "number": 4, "review_id": 11, "body": "b"},
        {"id": 11, "body": "b"},
        "PUT",
        f"{R}/pulls/4/reviews/11",
        None,
        {"body": "b"},
        {"review.body": "b"},
    ),
    (
        "github.delete_pending_review",
        {**OR, "number": 4, "review_id": 11},
        {"id": 11, "state": "PENDING"},
        "DELETE",
        f"{R}/pulls/4/reviews/11",
        None,
        None,
        {"review.state": "PENDING"},
    ),
    (
        "github.submit_review",
        {**OR, "number": 4, "review_id": 11, "event": "APPROVE"},
        {"id": 11, "state": "APPROVED"},
        "POST",
        f"{R}/pulls/4/reviews/11/events",
        None,
        {"event": "APPROVE"},
        {"review.state": "APPROVED"},
    ),
    (
        "github.dismiss_review",
        {**OR, "number": 4, "review_id": 11, "message": "stale"},
        {"id": 11, "state": "DISMISSED"},
        "PUT",
        f"{R}/pulls/4/reviews/11/dismissals",
        None,
        {"message": "stale", "event": "DISMISS"},
        {"review.state": "DISMISSED"},
    ),
    (
        "github.list_review_comments_for_review",
        {**OR, "number": 4, "review_id": 11},
        [{"id": 21, "path": "a.py", "line": 3}],
        "GET",
        f"{R}/pulls/4/reviews/11/comments",
        None,
        None,
        {"comments.0.path": "a.py"},
    ),
    (
        "github.list_repo_review_comments",
        {**OR, "sort": "created"},
        [{"id": 21}],
        "GET",
        f"{R}/pulls/comments",
        {"sort": "created"},
        None,
        {"comments.0.id": 21},
    ),
    (
        "github.get_review_comment",
        {**OR, "comment_id": 21},
        {"id": 21, "body": "nit"},
        "GET",
        f"{R}/pulls/comments/21",
        None,
        None,
        {"comment.body": "nit"},
    ),
    (
        "github.update_review_comment",
        {**OR, "comment_id": 21, "body": "fixed"},
        {"id": 21, "body": "fixed"},
        "PATCH",
        f"{R}/pulls/comments/21",
        None,
        {"body": "fixed"},
        {"comment.body": "fixed"},
    ),
    (
        "github.delete_review_comment",
        {**OR, "comment_id": 21},
        None,
        "DELETE",
        f"{R}/pulls/comments/21",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.reply_to_review_comment",
        {**OR, "number": 4, "comment_id": 21, "body": "ok"},
        {"id": 22, "body": "ok"},
        "POST",
        f"{R}/pulls/4/comments/21/replies",
        None,
        {"body": "ok"},
        {"comment.id": 22},
    ),
    (
        "github.list_requested_reviewers",
        {**OR, "number": 4},
        {"users": [{"login": "u"}], "teams": [{"slug": "core"}]},
        "GET",
        f"{R}/pulls/4/requested_reviewers",
        None,
        None,
        {"users": ["u"], "teams": ["core"]},
    ),
    (
        "github.request_reviewers",
        {**OR, "number": 4, "reviewers": ["u"]},
        {"number": 4, "requested_reviewers": [{"login": "u"}]},
        "POST",
        f"{R}/pulls/4/requested_reviewers",
        None,
        {"reviewers": ["u"]},
        {"users": ["u"], "pull.number": 4},
    ),
    (
        "github.remove_requested_reviewers",
        {**OR, "number": 4, "team_reviewers": ["core"]},
        {"number": 4},
        "DELETE",
        f"{R}/pulls/4/requested_reviewers",
        None,
        {"team_reviewers": ["core"]},
        {"pull.number": 4},
    ),
    # Git data
    (
        "github.create_git_blob",
        {**OR, "content": "aGk=", "encoding": "base64"},
        {"sha": "b1", "url": "u"},
        "POST",
        f"{R}/git/blobs",
        None,
        {"content": "aGk=", "encoding": "base64"},
        {"blob.sha": "b1"},
    ),
    (
        "github.get_git_blob",
        {**OR, "file_sha": "b1"},
        {"sha": "b1", "content": "aGk=", "encoding": "base64", "size": 2},
        "GET",
        f"{R}/git/blobs/b1",
        None,
        None,
        {"blob.content": "aGk="},
    ),
    (
        "github.create_git_commit",
        {**OR, "message": "m", "tree": "t1", "parents": ["p1"]},
        {"sha": "c1", "tree": {"sha": "t1"}, "parents": [{"sha": "p1"}]},
        "POST",
        f"{R}/git/commits",
        None,
        {"message": "m", "tree": "t1", "parents": ["p1"]},
        {"commit.sha": "c1", "commit.parents": ["p1"]},
    ),
    (
        "github.get_git_commit",
        {**OR, "commit_sha": "c1"},
        {"sha": "c1", "author": {"name": "A"}, "verification": {"verified": True}},
        "GET",
        f"{R}/git/commits/c1",
        None,
        None,
        {"commit.author.name": "A", "commit.verified": True},
    ),
    (
        "github.list_git_matching_refs",
        {**OR, "ref": "heads/feat"},
        [{"ref": "refs/heads/feat-1", "object": {"sha": "s", "type": "commit"}}],
        "GET",
        f"{R}/git/matching-refs/heads/feat",
        None,
        None,
        {"refs.0.ref": "refs/heads/feat-1"},
    ),
    (
        "github.get_git_ref",
        {**OR, "ref": "heads/main"},
        {"ref": "refs/heads/main", "object": {"sha": "s"}},
        "GET",
        f"{R}/git/ref/heads/main",
        None,
        None,
        {"ref.sha": "s"},
    ),
    (
        "github.create_git_ref",
        {**OR, "ref": "refs/heads/x", "sha": "s"},
        {"ref": "refs/heads/x", "object": {"sha": "s"}},
        "POST",
        f"{R}/git/refs",
        None,
        {"ref": "refs/heads/x", "sha": "s"},
        {"ref.ref": "refs/heads/x"},
    ),
    (
        "github.update_git_ref",
        {**OR, "ref": "heads/x", "sha": "s2", "force": False},
        {"ref": "refs/heads/x", "object": {"sha": "s2"}},
        "PATCH",
        f"{R}/git/refs/heads/x",
        None,
        {"sha": "s2", "force": False},
        {"ref.sha": "s2"},
    ),
    (
        "github.delete_git_ref",
        {**OR, "ref": "heads/x"},
        None,
        "DELETE",
        f"{R}/git/refs/heads/x",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.create_git_tag",
        {**OR, "tag": "v1", "message": "m", "object": "c1", "type": "commit"},
        {"sha": "tg", "tag": "v1", "object": {"sha": "c1", "type": "commit"}},
        "POST",
        f"{R}/git/tags",
        None,
        {"tag": "v1", "message": "m", "object": "c1", "type": "commit"},
        {"tag.sha": "tg", "tag.object.sha": "c1"},
    ),
    (
        "github.get_git_tag",
        {**OR, "tag_sha": "tg"},
        {"sha": "tg", "tag": "v1"},
        "GET",
        f"{R}/git/tags/tg",
        None,
        None,
        {"tag.tag": "v1"},
    ),
    (
        "github.create_git_tree",
        {
            **OR,
            "base_tree": "t0",
            "tree": [{"path": "a", "mode": "100644", "type": "blob", "sha": "b1"}],
        },
        {"sha": "t1", "tree": [{"path": "a", "type": "blob", "sha": "b1"}]},
        "POST",
        f"{R}/git/trees",
        None,
        {
            "base_tree": "t0",
            "tree": [{"path": "a", "mode": "100644", "type": "blob", "sha": "b1"}],
        },
        {"tree.sha": "t1", "tree.tree.0.path": "a"},
    ),
    (
        "github.get_git_tree",
        {**OR, "tree_sha": "main", "recursive": True},
        {"sha": "t1", "truncated": False, "tree": []},
        "GET",
        f"{R}/git/trees/main",
        {"recursive": "1"},
        None,
        {"tree.truncated": False},
    ),
    # Checks and statuses
    (
        "github.list_check_runs_for_ref",
        {**OR, "ref": "feat/x", "status": "completed", "filter": "latest"},
        {
            "total_count": 1,
            "check_runs": [{"id": 31, "name": "ci", "app": {"slug": "actions"}}],
        },
        "GET",
        f"{R}/commits/feat/x/check-runs",
        {"status": "completed", "filter": "latest"},
        None,
        {"total_count": 1, "check_runs.0.app": "actions"},
    ),
    (
        "github.get_check_run",
        {**OR, "check_run_id": 31},
        {"id": 31, "conclusion": "failure", "output": {"title": "2 errors"}},
        "GET",
        f"{R}/check-runs/31",
        None,
        None,
        {"check_run.output.title": "2 errors"},
    ),
    (
        "github.list_check_run_annotations",
        {**OR, "check_run_id": 31},
        [{"path": "a.py", "start_line": 1, "message": "E1"}],
        "GET",
        f"{R}/check-runs/31/annotations",
        None,
        None,
        {"annotations.0.message": "E1"},
    ),
    (
        "github.list_check_suites_for_ref",
        {**OR, "ref": "abc", "app_id": 15368},
        {"total_count": 1, "check_suites": [{"id": 41, "status": "completed"}]},
        "GET",
        f"{R}/commits/abc/check-suites",
        {"app_id": 15368},
        None,
        {"check_suites.0.id": 41},
    ),
    (
        "github.get_check_suite",
        {**OR, "check_suite_id": 41},
        {"id": 41, "conclusion": "success"},
        "GET",
        f"{R}/check-suites/41",
        None,
        None,
        {"check_suite.conclusion": "success"},
    ),
    (
        "github.list_check_runs_for_suite",
        {**OR, "check_suite_id": 41, "check_name": "lint"},
        {"total_count": 1, "check_runs": [{"id": 32, "name": "lint"}]},
        "GET",
        f"{R}/check-suites/41/check-runs",
        {"check_name": "lint"},
        None,
        {"check_runs.0.name": "lint"},
    ),
    (
        "github.set_check_suite_preferences",
        {**OR, "auto_trigger_checks": [{"app_id": 4, "setting": False}]},
        {"preferences": {"auto_trigger_checks": [{"app_id": 4, "setting": False}]}},
        "PATCH",
        f"{R}/check-suites/preferences",
        None,
        {"auto_trigger_checks": [{"app_id": 4, "setting": False}]},
        {"auto_trigger_checks.0.setting": False},
    ),
    (
        "github.get_combined_status",
        {**OR, "ref": "main"},
        {
            "state": "pending",
            "sha": "abc",
            "total_count": 1,
            "statuses": [{"context": "ci"}],
        },
        "GET",
        f"{R}/commits/main/status",
        None,
        None,
        {"state": "pending", "statuses.0.context": "ci"},
    ),
    (
        "github.list_commit_statuses",
        {**OR, "ref": "main"},
        [{"id": 1, "state": "success", "creator": {"login": "bot"}}],
        "GET",
        f"{R}/commits/main/statuses",
        None,
        None,
        {"statuses.0.creator": "bot"},
    ),
    (
        "github.create_commit_status",
        {**OR, "sha": "abc", "state": "success", "context": "ci/build"},
        {"id": 2, "state": "success", "context": "ci/build"},
        "POST",
        f"{R}/statuses/abc",
        None,
        {"state": "success", "context": "ci/build"},
        {"status.context": "ci/build"},
    ),
    # Commit comments
    (
        "github.list_commit_comments",
        OR,
        [{"id": 6, "commit_id": "abc"}],
        "GET",
        f"{R}/comments",
        None,
        None,
        {"comments.0.commit_id": "abc"},
    ),
    (
        "github.list_comments_for_commit",
        {**OR, "commit_sha": "abc"},
        [{"id": 6}],
        "GET",
        f"{R}/commits/abc/comments",
        None,
        None,
        {"comments.0.id": 6},
    ),
    (
        "github.create_commit_comment",
        {**OR, "commit_sha": "abc", "body": "b", "path": "a.py", "line": 2},
        {"id": 6, "path": "a.py", "line": 2},
        "POST",
        f"{R}/commits/abc/comments",
        None,
        {"body": "b", "path": "a.py", "line": 2},
        {"comment.line": 2},
    ),
    (
        "github.get_commit_comment",
        {**OR, "comment_id": 6},
        {"id": 6, "body": "b"},
        "GET",
        f"{R}/comments/6",
        None,
        None,
        {"comment.body": "b"},
    ),
    (
        "github.update_commit_comment",
        {**OR, "comment_id": 6, "body": "c"},
        {"id": 6, "body": "c"},
        "PATCH",
        f"{R}/comments/6",
        None,
        {"body": "c"},
        {"comment.body": "c"},
    ),
    (
        "github.delete_commit_comment",
        {**OR, "comment_id": 6},
        None,
        "DELETE",
        f"{R}/comments/6",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.list_issue_reactions",
        {**OR, "number": 5, "content": "heart"},
        [{"id": 51, "content": "heart", "user": {"login": "u"}}],
        "GET",
        f"{R}/issues/5/reactions",
        {"content": "heart"},
        None,
        {"reactions.0.user": "u"},
    ),
    (
        "github.create_issue_reaction",
        {**OR, "number": 5, "content": "rocket"},
        {"id": 52, "content": "rocket"},
        "POST",
        f"{R}/issues/5/reactions",
        None,
        {"content": "rocket"},
        {"reaction.content": "rocket"},
    ),
    (
        "github.delete_issue_reaction",
        {**OR, "number": 5, "reaction_id": 52},
        None,
        "DELETE",
        f"{R}/issues/5/reactions/52",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.list_issue_comment_reactions",
        {**OR, "comment_id": 3, "content": "heart"},
        [{"id": 51, "content": "heart", "user": {"login": "u"}}],
        "GET",
        f"{R}/issues/comments/3/reactions",
        {"content": "heart"},
        None,
        {"reactions.0.user": "u"},
    ),
    (
        "github.create_issue_comment_reaction",
        {**OR, "comment_id": 3, "content": "rocket"},
        {"id": 52, "content": "rocket"},
        "POST",
        f"{R}/issues/comments/3/reactions",
        None,
        {"content": "rocket"},
        {"reaction.content": "rocket"},
    ),
    (
        "github.delete_issue_comment_reaction",
        {**OR, "comment_id": 3, "reaction_id": 52},
        None,
        "DELETE",
        f"{R}/issues/comments/3/reactions/52",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.list_commit_comment_reactions",
        {**OR, "comment_id": 6, "content": "heart"},
        [{"id": 51, "content": "heart", "user": {"login": "u"}}],
        "GET",
        f"{R}/comments/6/reactions",
        {"content": "heart"},
        None,
        {"reactions.0.user": "u"},
    ),
    (
        "github.create_commit_comment_reaction",
        {**OR, "comment_id": 6, "content": "rocket"},
        {"id": 52, "content": "rocket"},
        "POST",
        f"{R}/comments/6/reactions",
        None,
        {"content": "rocket"},
        {"reaction.content": "rocket"},
    ),
    (
        "github.delete_commit_comment_reaction",
        {**OR, "comment_id": 6, "reaction_id": 52},
        None,
        "DELETE",
        f"{R}/comments/6/reactions/52",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.list_review_comment_reactions",
        {**OR, "comment_id": 21, "content": "heart"},
        [{"id": 51, "content": "heart", "user": {"login": "u"}}],
        "GET",
        f"{R}/pulls/comments/21/reactions",
        {"content": "heart"},
        None,
        {"reactions.0.user": "u"},
    ),
    (
        "github.create_review_comment_reaction",
        {**OR, "comment_id": 21, "content": "rocket"},
        {"id": 52, "content": "rocket"},
        "POST",
        f"{R}/pulls/comments/21/reactions",
        None,
        {"content": "rocket"},
        {"reaction.content": "rocket"},
    ),
    (
        "github.delete_review_comment_reaction",
        {**OR, "comment_id": 21, "reaction_id": 52},
        None,
        "DELETE",
        f"{R}/pulls/comments/21/reactions/52",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.list_release_reactions",
        {**OR, "release_id": 8, "content": "heart"},
        [{"id": 51, "content": "heart", "user": {"login": "u"}}],
        "GET",
        f"{R}/releases/8/reactions",
        {"content": "heart"},
        None,
        {"reactions.0.user": "u"},
    ),
    (
        "github.create_release_reaction",
        {**OR, "release_id": 8, "content": "rocket"},
        {"id": 52, "content": "rocket"},
        "POST",
        f"{R}/releases/8/reactions",
        None,
        {"content": "rocket"},
        {"reaction.content": "rocket"},
    ),
    (
        "github.delete_release_reaction",
        {**OR, "release_id": 8, "reaction_id": 52},
        None,
        "DELETE",
        f"{R}/releases/8/reactions/52",
        None,
        None,
        {"deleted": True},
    ),
    # Search
    (
        "github.search_commits",
        {"q": "fix repo:o/r", "sort": "author-date", "order": "desc"},
        {"total_count": 1, "incomplete_results": False, "items": [{"sha": "abc"}]},
        "GET",
        "/search/commits",
        {"q": "fix repo:o/r", "sort": "author-date", "order": "desc"},
        None,
        {"total_count": 1, "commits.0.sha": "abc"},
    ),
    (
        "github.search_users",
        {"q": "tom", "sort": "followers"},
        {"total_count": 1, "items": [{"login": "tom"}]},
        "GET",
        "/search/users",
        {"q": "tom", "sort": "followers"},
        None,
        {"users.0.login": "tom"},
    ),
    (
        "github.search_topics",
        {"q": "ruby"},
        {"total_count": 1, "items": [{"name": "ruby"}]},
        "GET",
        "/search/topics",
        {"q": "ruby"},
        None,
        {"topics.0.name": "ruby"},
    ),
    (
        "github.search_labels",
        {"repository_id": 64778136, "q": "bug"},
        {"total_count": 1, "items": [{"name": "bug"}]},
        "GET",
        "/search/labels",
        {"repository_id": 64778136, "q": "bug"},
        None,
        {"labels.0.name": "bug"},
    ),
    # Gists
    (
        "github.list_public_gists",
        {"since": "2024-01-01T00:00:00Z"},
        [{"id": "g1", "owner": {"login": "u"}}],
        "GET",
        "/gists/public",
        {"since": "2024-01-01T00:00:00Z"},
        None,
        {"gists.0.owner": "u"},
    ),
    (
        "github.list_starred_gists",
        {},
        [{"id": "g1"}],
        "GET",
        "/gists/starred",
        None,
        None,
        {"gists.0.id": "g1"},
    ),
    (
        "github.list_user_gists",
        {"username": "octocat"},
        [{"id": "g1"}],
        "GET",
        "/users/octocat/gists",
        None,
        None,
        {"gists.0.id": "g1"},
    ),
    (
        "github.get_gist_revision",
        {"gist_id": "g1", "sha": "v1"},
        {"id": "g1", "files": {"README": {"filename": "README", "content": "x"}}},
        "GET",
        "/gists/g1/v1",
        None,
        None,
        {"gist.files.README.content": "x"},
    ),
    (
        "github.list_gist_commits",
        {"gist_id": "g1"},
        [{"version": "v1", "change_status": {"additions": 2}}],
        "GET",
        "/gists/g1/commits",
        None,
        None,
        {"commits.0.version": "v1", "commits.0.additions": 2},
    ),
    (
        "github.list_gist_forks",
        {"gist_id": "g1"},
        [{"id": "g2"}],
        "GET",
        "/gists/g1/forks",
        None,
        None,
        {"forks.0.id": "g2"},
    ),
    (
        "github.fork_gist",
        {"gist_id": "g1"},
        {"id": "g2"},
        "POST",
        "/gists/g1/forks",
        None,
        None,
        {"gist.id": "g2"},
    ),
    (
        "github.star_gist",
        {"gist_id": "g1"},
        None,
        "PUT",
        "/gists/g1/star",
        None,
        None,
        {"starred": True},
    ),
    (
        "github.unstar_gist",
        {"gist_id": "g1"},
        None,
        "DELETE",
        "/gists/g1/star",
        None,
        None,
        {"starred": False},
    ),
    (
        "github.list_gist_comments",
        {"gist_id": "g1"},
        [{"id": 7, "body": "nice"}],
        "GET",
        "/gists/g1/comments",
        None,
        None,
        {"comments.0.body": "nice"},
    ),
    (
        "github.get_gist_comment",
        {"gist_id": "g1", "comment_id": 7},
        {"id": 7},
        "GET",
        "/gists/g1/comments/7",
        None,
        None,
        {"comment.id": 7},
    ),
    (
        "github.create_gist_comment",
        {"gist_id": "g1", "body": "hi"},
        {"id": 8, "body": "hi"},
        "POST",
        "/gists/g1/comments",
        None,
        {"body": "hi"},
        {"comment.id": 8},
    ),
    (
        "github.update_gist_comment",
        {"gist_id": "g1", "comment_id": 8, "body": "yo"},
        {"id": 8, "body": "yo"},
        "PATCH",
        "/gists/g1/comments/8",
        None,
        {"body": "yo"},
        {"comment.body": "yo"},
    ),
    (
        "github.delete_gist_comment",
        {"gist_id": "g1", "comment_id": 8},
        None,
        "DELETE",
        "/gists/g1/comments/8",
        None,
        None,
        {"deleted": True},
    ),
    # Activity
    (
        "github.list_notifications",
        {"all": True, "participating": False},
        [
            {
                "id": "t1",
                "unread": True,
                "reason": "mention",
                "subject": {"title": "T"},
                "repository": {"full_name": "o/r"},
            }
        ],
        "GET",
        "/notifications",
        {"all": "true"},
        None,
        {"notifications.0.subject.title": "T", "notifications.0.repository": "o/r"},
    ),
    (
        "github.mark_notifications_read",
        {"last_read_at": "2024-01-01T00:00:00Z"},
        {"message": "queued"},
        "PUT",
        "/notifications",
        None,
        {"last_read_at": "2024-01-01T00:00:00Z"},
        {"marked_read": True},
    ),
    (
        "github.get_notification_thread",
        {"thread_id": "t1"},
        {
            "id": "t1",
            "unread": True,
            "reason": "mention",
            "subject": {"title": "T"},
            "repository": {"full_name": "o/r"},
        },
        "GET",
        "/notifications/threads/t1",
        None,
        None,
        {"notification.reason": "mention"},
    ),
    (
        "github.mark_thread_read",
        {"thread_id": "t1"},
        None,
        "PATCH",
        "/notifications/threads/t1",
        None,
        None,
        {"read": True},
    ),
    (
        "github.mark_thread_done",
        {"thread_id": "t1"},
        None,
        "DELETE",
        "/notifications/threads/t1",
        None,
        None,
        {"done": True},
    ),
    (
        "github.get_thread_subscription",
        {"thread_id": "t1"},
        {"subscribed": True, "ignored": False},
        "GET",
        "/notifications/threads/t1/subscription",
        None,
        None,
        {"subscription.subscribed": True},
    ),
    (
        "github.set_thread_subscription",
        {"thread_id": "t1", "ignored": True},
        {"subscribed": False, "ignored": True},
        "PUT",
        "/notifications/threads/t1/subscription",
        None,
        {"ignored": True},
        {"subscription.ignored": True},
    ),
    (
        "github.delete_thread_subscription",
        {"thread_id": "t1"},
        None,
        "DELETE",
        "/notifications/threads/t1/subscription",
        None,
        None,
        {"subscribed": False},
    ),
    (
        "github.list_repo_notifications",
        {**OR, "since": "2024-01-01T00:00:00Z"},
        [
            {
                "id": "t1",
                "unread": True,
                "reason": "mention",
                "subject": {"title": "T"},
                "repository": {"full_name": "o/r"},
            }
        ],
        "GET",
        f"{R}/notifications",
        {"since": "2024-01-01T00:00:00Z"},
        None,
        {"notifications.0.id": "t1"},
    ),
    (
        "github.mark_repo_notifications_read",
        OR,
        {"message": "queued"},
        "PUT",
        f"{R}/notifications",
        None,
        {},
        {"marked_read": True},
    ),
    (
        "github.list_stargazers",
        OR,
        [{"login": "u"}],
        "GET",
        f"{R}/stargazers",
        None,
        None,
        {"stargazers.0.login": "u"},
    ),
    (
        "github.list_starred_repos",
        {"sort": "created"},
        [{"full_name": "o/r", "owner": {"login": "o"}}],
        "GET",
        "/user/starred",
        {"sort": "created"},
        None,
        {"repos.0.full_name": "o/r"},
    ),
    (
        "github.list_user_starred_repos",
        {"username": "u"},
        [{"full_name": "o/r", "owner": {"login": "o"}}],
        "GET",
        "/users/u/starred",
        None,
        None,
        {"repos.0.owner": "o"},
    ),
    (
        "github.star_repo",
        OR,
        None,
        "PUT",
        "/user/starred/o/r",
        None,
        None,
        {"starred": True},
    ),
    (
        "github.unstar_repo",
        OR,
        None,
        "DELETE",
        "/user/starred/o/r",
        None,
        None,
        {"starred": False},
    ),
    (
        "github.list_watchers",
        OR,
        [{"login": "w"}],
        "GET",
        f"{R}/subscribers",
        None,
        None,
        {"watchers.0.login": "w"},
    ),
    (
        "github.list_watched_repos",
        {},
        [{"full_name": "o/r", "owner": {"login": "o"}}],
        "GET",
        "/user/subscriptions",
        None,
        None,
        {"repos.0.full_name": "o/r"},
    ),
    (
        "github.list_user_watched_repos",
        {"username": "u"},
        [{"full_name": "o/r", "owner": {"login": "o"}}],
        "GET",
        "/users/u/subscriptions",
        None,
        None,
        {"repos.0.full_name": "o/r"},
    ),
    (
        "github.get_repo_subscription",
        OR,
        {"subscribed": True, "ignored": False},
        "GET",
        f"{R}/subscription",
        None,
        None,
        {"subscription.subscribed": True},
    ),
    (
        "github.set_repo_subscription",
        {**OR, "subscribed": True},
        {"subscribed": True, "ignored": False},
        "PUT",
        f"{R}/subscription",
        None,
        {"subscribed": True},
        {"subscription.ignored": False},
    ),
    (
        "github.delete_repo_subscription",
        OR,
        None,
        "DELETE",
        f"{R}/subscription",
        None,
        None,
        {"subscribed": False},
    ),
    (
        "github.list_public_events",
        {"per_page": 10},
        [
            {
                "id": "e1",
                "type": "PushEvent",
                "actor": {"login": "u"},
                "repo": {"name": "o/r"},
                "payload": {"ref": "refs/heads/main"},
            }
        ],
        "GET",
        "/events",
        {"per_page": 10},
        None,
        {"events.0.type": "PushEvent"},
    ),
    (
        "github.list_repo_events",
        OR,
        [
            {
                "id": "e1",
                "type": "PushEvent",
                "actor": {"login": "u"},
                "repo": {"name": "o/r"},
                "payload": {"ref": "refs/heads/main"},
            }
        ],
        "GET",
        f"{R}/events",
        None,
        None,
        {"events.0.ref": "refs/heads/main"},
    ),
    (
        "github.list_repo_network_events",
        OR,
        [
            {
                "id": "e1",
                "type": "PushEvent",
                "actor": {"login": "u"},
                "repo": {"name": "o/r"},
                "payload": {"ref": "refs/heads/main"},
            }
        ],
        "GET",
        "/networks/o/r/events",
        None,
        None,
        {"events.0.repo": "o/r"},
    ),
    (
        "github.list_org_public_events",
        {"org": "acme"},
        [
            {
                "id": "e1",
                "type": "PushEvent",
                "actor": {"login": "u"},
                "repo": {"name": "o/r"},
                "payload": {"ref": "refs/heads/main"},
            }
        ],
        "GET",
        "/orgs/acme/events",
        None,
        None,
        {"events.0.actor": "u"},
    ),
    (
        "github.list_user_events",
        {"username": "u"},
        [
            {
                "id": "e1",
                "type": "PushEvent",
                "actor": {"login": "u"},
                "repo": {"name": "o/r"},
                "payload": {"ref": "refs/heads/main"},
            }
        ],
        "GET",
        "/users/u/events",
        None,
        None,
        {"events.0.id": "e1"},
    ),
    (
        "github.list_user_public_events",
        {"username": "u"},
        [
            {
                "id": "e1",
                "type": "PushEvent",
                "actor": {"login": "u"},
                "repo": {"name": "o/r"},
                "payload": {"ref": "refs/heads/main"},
            }
        ],
        "GET",
        "/users/u/events/public",
        None,
        None,
        {"events.0.id": "e1"},
    ),
    (
        "github.list_user_received_events",
        {"username": "u"},
        [
            {
                "id": "e1",
                "type": "PushEvent",
                "actor": {"login": "u"},
                "repo": {"name": "o/r"},
                "payload": {"ref": "refs/heads/main"},
            }
        ],
        "GET",
        "/users/u/received_events",
        None,
        None,
        {"events.0.id": "e1"},
    ),
    (
        "github.list_user_received_public_events",
        {"username": "u"},
        [
            {
                "id": "e1",
                "type": "PushEvent",
                "actor": {"login": "u"},
                "repo": {"name": "o/r"},
                "payload": {"ref": "refs/heads/main"},
            }
        ],
        "GET",
        "/users/u/received_events/public",
        None,
        None,
        {"events.0.id": "e1"},
    ),
    (
        "github.list_user_org_events",
        {"username": "u", "org": "acme"},
        [
            {
                "id": "e1",
                "type": "PushEvent",
                "actor": {"login": "u"},
                "repo": {"name": "o/r"},
                "payload": {"ref": "refs/heads/main"},
            }
        ],
        "GET",
        "/users/u/events/orgs/acme",
        None,
        None,
        {"events.0.id": "e1"},
    ),
    # Repos: settings, metadata, branches
    (
        "github.create_repo",
        {"name": "r", "private": True, "auto_init": True},
        {
            "id": 1,
            "full_name": "o/r",
            "name": "r",
            "owner": {"login": "o"},
            "private": True,
        },
        "POST",
        "/user/repos",
        None,
        {"name": "r", "private": True, "auto_init": True},
        {"repo.full_name": "o/r"},
    ),
    (
        "github.update_repo",
        {**OR, "archived": True, "delete_branch_on_merge": True},
        {
            "id": 1,
            "full_name": "o/r",
            "name": "r",
            "owner": {"login": "o"},
            "private": True,
        },
        "PATCH",
        R,
        None,
        {"archived": True, "delete_branch_on_merge": True},
        {"repo.private": True},
    ),
    (
        "github.delete_repo",
        OR,
        None,
        "DELETE",
        R,
        None,
        None,
        {"deleted": True, "full_name": "o/r"},
    ),
    (
        "github.create_fork",
        {**OR, "organization": "acme", "default_branch_only": True},
        {
            "id": 1,
            "full_name": "o/r",
            "name": "r",
            "owner": {"login": "o"},
            "private": True,
        },
        "POST",
        f"{R}/forks",
        None,
        {"organization": "acme", "default_branch_only": True},
        {"repo.name": "r"},
    ),
    (
        "github.list_forks",
        {**OR, "sort": "stargazers"},
        [
            {
                "id": 1,
                "full_name": "o/r",
                "name": "r",
                "owner": {"login": "o"},
                "private": True,
            }
        ],
        "GET",
        f"{R}/forks",
        {"sort": "stargazers"},
        None,
        {"repos.0.full_name": "o/r"},
    ),
    (
        "github.create_repo_from_template",
        {"template_owner": "t", "template_repo": "tpl", "name": "r", "owner": "o"},
        {
            "id": 1,
            "full_name": "o/r",
            "name": "r",
            "owner": {"login": "o"},
            "private": True,
        },
        "POST",
        "/repos/t/tpl/generate",
        None,
        {"name": "r", "owner": "o"},
        {"repo.full_name": "o/r"},
    ),
    (
        "github.transfer_repo",
        {**OR, "new_owner": "acme"},
        {
            "id": 1,
            "full_name": "o/r",
            "name": "r",
            "owner": {"login": "o"},
            "private": True,
        },
        "POST",
        f"{R}/transfer",
        None,
        {"new_owner": "acme"},
        {"repo.id": 1},
    ),
    (
        "github.list_public_repos",
        {"since": 100},
        [
            {
                "id": 1,
                "full_name": "o/r",
                "name": "r",
                "owner": {"login": "o"},
                "private": True,
            }
        ],
        "GET",
        "/repositories",
        {"since": 100},
        None,
        {"repos.0.id": 1},
    ),
    (
        "github.list_contributors",
        {**OR, "anon": True},
        [{"login": "u", "contributions": 9}],
        "GET",
        f"{R}/contributors",
        {"anon": "true"},
        None,
        {"contributors.0.contributions": 9},
    ),
    (
        "github.list_languages",
        OR,
        {"Python": 100},
        "GET",
        f"{R}/languages",
        None,
        None,
        {"languages.Python": 100},
    ),
    (
        "github.list_tags",
        OR,
        [{"name": "v1", "commit": {"sha": "abc"}}],
        "GET",
        f"{R}/tags",
        None,
        None,
        {"tags.0.sha": "abc"},
    ),
    (
        "github.list_repo_teams",
        OR,
        [{"id": 2, "slug": "core", "permission": "push"}],
        "GET",
        f"{R}/teams",
        None,
        None,
        {"teams.0.slug": "core"},
    ),
    (
        "github.get_topics",
        OR,
        {"names": ["api"]},
        "GET",
        f"{R}/topics",
        None,
        None,
        {"names": ["api"]},
    ),
    (
        "github.replace_topics",
        {**OR, "names": []},
        {"names": []},
        "PUT",
        f"{R}/topics",
        None,
        {"names": []},
        {"names": []},
    ),
    (
        "github.get_readme",
        {**OR, "dir": "docs", "ref": "main"},
        {"name": "README.md", "content": "SGk="},
        "GET",
        f"{R}/readme/docs",
        {"ref": "main"},
        None,
        {"content": "SGk="},
    ),
    (
        "github.get_community_profile",
        OR,
        {"health_percentage": 80, "files": {"license": {"key": "mit"}, "readme": None}},
        "GET",
        f"{R}/community/profile",
        None,
        None,
        {"health_percentage": 80, "files.license": True, "files.readme": False},
    ),
    (
        "github.create_repository_dispatch",
        {**OR, "event_type": "deploy", "client_payload": {"env": "prod"}},
        None,
        "POST",
        f"{R}/dispatches",
        None,
        {"event_type": "deploy", "client_payload": {"env": "prod"}},
        {"dispatched": True},
    ),
    (
        "github.get_branch",
        {**OR, "branch": "feat/x"},
        {
            "name": "feat/x",
            "protected": False,
            "commit": {"sha": "abc", "commit": {"message": "m"}},
        },
        "GET",
        f"{R}/branches/feat/x",
        None,
        None,
        {"branch.sha": "abc", "branch.commit.message": "m"},
    ),
    (
        "github.rename_branch",
        {**OR, "branch": "master", "new_name": "main"},
        {"name": "main"},
        "POST",
        f"{R}/branches/master/rename",
        None,
        {"new_name": "main"},
        {"branch.name": "main"},
    ),
    (
        "github.merge_branch",
        {**OR, "base": "main", "head": "feat"},
        {"sha": "m1", "commit": {"message": "Merge"}},
        "POST",
        f"{R}/merges",
        None,
        {"base": "main", "head": "feat"},
        {"merged": True, "commit.sha": "m1"},
    ),
    (
        "github.merge_upstream",
        {**OR, "branch": "main"},
        {"message": "ok", "merge_type": "fast-forward", "base_branch": "up:main"},
        "POST",
        f"{R}/merge-upstream",
        None,
        {"branch": "main"},
        {"merge_type": "fast-forward"},
    ),
    (
        "github.compare_commits",
        {**OR, "basehead": "main...feat/x"},
        {
            "status": "ahead",
            "ahead_by": 2,
            "commits": [{"sha": "c"}],
            "files": [{"filename": "a"}],
        },
        "GET",
        f"{R}/compare/main...feat/x",
        None,
        None,
        {"ahead_by": 2, "commits.0.sha": "c", "files.0.filename": "a"},
    ),
    (
        "github.list_branches_for_head_commit",
        {**OR, "commit_sha": "abc"},
        [{"name": "main", "commit": {"sha": "abc"}}],
        "GET",
        f"{R}/commits/abc/branches-where-head",
        None,
        None,
        {"branches.0.name": "main"},
    ),
    (
        "github.list_pulls_for_commit",
        {**OR, "commit_sha": "abc"},
        [{"number": 4}],
        "GET",
        f"{R}/commits/abc/pulls",
        None,
        None,
        {"pulls.0.number": 4},
    ),
    # Releases, deployments, collaborators, invitations
    (
        "github.update_release",
        {**OR, "release_id": 8, "draft": False, "make_latest": "true"},
        {"id": 8, "tag_name": "v1", "name": "One", "body": "notes"},
        "PATCH",
        f"{R}/releases/8",
        None,
        {"draft": False, "make_latest": "true"},
        {"release.tag_name": "v1"},
    ),
    (
        "github.delete_release",
        {**OR, "release_id": 8},
        None,
        "DELETE",
        f"{R}/releases/8",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.get_latest_release",
        OR,
        {"id": 8, "tag_name": "v1", "name": "One", "body": "notes"},
        "GET",
        f"{R}/releases/latest",
        None,
        None,
        {"release.body": "notes"},
    ),
    (
        "github.get_release_by_tag",
        {**OR, "tag": "v1"},
        {"id": 8, "tag_name": "v1", "name": "One", "body": "notes"},
        "GET",
        f"{R}/releases/tags/v1",
        None,
        None,
        {"release.id": 8},
    ),
    (
        "github.generate_release_notes",
        {**OR, "tag_name": "v2", "previous_tag_name": "v1"},
        {"name": "v2", "body": "## Changes"},
        "POST",
        f"{R}/releases/generate-notes",
        None,
        {"tag_name": "v2", "previous_tag_name": "v1"},
        {"body": "## Changes"},
    ),
    (
        "github.list_release_assets",
        {**OR, "release_id": 8},
        [
            {
                "id": 12,
                "name": "app.zip",
                "browser_download_url": "https://dl",
                "download_count": 3,
            }
        ],
        "GET",
        f"{R}/releases/8/assets",
        None,
        None,
        {"assets.0.download_count": 3},
    ),
    (
        "github.get_release_asset",
        {**OR, "asset_id": 12},
        {
            "id": 12,
            "name": "app.zip",
            "browser_download_url": "https://dl",
            "download_count": 3,
        },
        "GET",
        f"{R}/releases/assets/12",
        None,
        None,
        {"asset.browser_download_url": "https://dl"},
    ),
    (
        "github.update_release_asset",
        {**OR, "asset_id": 12, "label": "Mac build"},
        {
            "id": 12,
            "name": "app.zip",
            "browser_download_url": "https://dl",
            "download_count": 3,
        },
        "PATCH",
        f"{R}/releases/assets/12",
        None,
        {"label": "Mac build"},
        {"asset.name": "app.zip"},
    ),
    (
        "github.delete_release_asset",
        {**OR, "asset_id": 12},
        None,
        "DELETE",
        f"{R}/releases/assets/12",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.get_deployment",
        {**OR, "deployment_id": 15},
        {"id": 15, "ref": "main", "environment": "prod", "creator": {"login": "u"}},
        "GET",
        f"{R}/deployments/15",
        None,
        None,
        {"deployment.creator": "u"},
    ),
    (
        "github.delete_deployment",
        {**OR, "deployment_id": 15},
        None,
        "DELETE",
        f"{R}/deployments/15",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.list_deployment_statuses",
        {**OR, "deployment_id": 15},
        [{"id": 16, "state": "success", "environment_url": "https://app"}],
        "GET",
        f"{R}/deployments/15/statuses",
        None,
        None,
        {"statuses.0.state": "success"},
    ),
    (
        "github.get_deployment_status",
        {**OR, "deployment_id": 15, "status_id": 16},
        {"id": 16, "state": "success", "environment_url": "https://app"},
        "GET",
        f"{R}/deployments/15/statuses/16",
        None,
        None,
        {"status.environment_url": "https://app"},
    ),
    (
        "github.list_collaborators",
        {**OR, "affiliation": "direct"},
        [{"login": "bob", "role_name": "write", "permissions": {"push": True}}],
        "GET",
        f"{R}/collaborators",
        {"affiliation": "direct"},
        None,
        {"collaborators.0.role_name": "write", "collaborators.0.login": "bob"},
    ),
    (
        "github.get_collaborator_permission",
        {**OR, "username": "bob"},
        {"permission": "write", "role_name": "write"},
        "GET",
        f"{R}/collaborators/bob/permission",
        None,
        None,
        {"permission": "write"},
    ),
    (
        "github.add_collaborator",
        {**OR, "username": "bob", "permission": "push"},
        {
            "id": 17,
            "invitee": {"login": "bob"},
            "repository": {"full_name": "o/r"},
            "permissions": "write",
        },
        "PUT",
        f"{R}/collaborators/bob",
        None,
        {"permission": "push"},
        {"invited": True, "invitation.invitee": "bob"},
    ),
    (
        "github.remove_collaborator",
        {**OR, "username": "bob"},
        None,
        "DELETE",
        f"{R}/collaborators/bob",
        None,
        None,
        {"removed": True},
    ),
    (
        "github.list_repo_invitations",
        OR,
        [
            {
                "id": 17,
                "invitee": {"login": "bob"},
                "repository": {"full_name": "o/r"},
                "permissions": "write",
            }
        ],
        "GET",
        f"{R}/invitations",
        None,
        None,
        {"invitations.0.id": 17},
    ),
    (
        "github.update_repo_invitation",
        {**OR, "invitation_id": 17, "permissions": "admin"},
        {
            "id": 17,
            "invitee": {"login": "bob"},
            "repository": {"full_name": "o/r"},
            "permissions": "write",
        },
        "PATCH",
        f"{R}/invitations/17",
        None,
        {"permissions": "admin"},
        {"invitation.id": 17},
    ),
    (
        "github.delete_repo_invitation",
        {**OR, "invitation_id": 17},
        None,
        "DELETE",
        f"{R}/invitations/17",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.list_my_repo_invitations",
        {},
        [
            {
                "id": 17,
                "invitee": {"login": "bob"},
                "repository": {"full_name": "o/r"},
                "permissions": "write",
            }
        ],
        "GET",
        "/user/repository_invitations",
        None,
        None,
        {"invitations.0.repository": "o/r"},
    ),
    (
        "github.accept_repo_invitation",
        {"invitation_id": 17},
        None,
        "PATCH",
        "/user/repository_invitations/17",
        None,
        None,
        {"accepted": True},
    ),
    (
        "github.decline_repo_invitation",
        {"invitation_id": 17},
        None,
        "DELETE",
        "/user/repository_invitations/17",
        None,
        None,
        {"declined": True},
    ),
    # Users, orgs, teams
    (
        "github.get_user",
        {"username": "tom"},
        {"login": "tom", "id": 3, "name": "Tom", "followers": 5},
        "GET",
        "/users/tom",
        None,
        None,
        {"user.name": "Tom", "user.followers": 5},
    ),
    (
        "github.get_user_by_id",
        {"account_id": 3},
        {"login": "tom", "id": 3, "name": "Tom", "followers": 5},
        "GET",
        "/user/3",
        None,
        None,
        {"user.login": "tom"},
    ),
    (
        "github.list_users",
        {"since": 10},
        [{"login": "amy", "id": 4}],
        "GET",
        "/users",
        {"since": 10},
        None,
        {"users.0.login": "amy"},
    ),
    (
        "github.get_user_hovercard",
        {"username": "tom", "subject_type": "repository", "subject_id": "1"},
        {"contexts": [{"message": "Owns this repository", "octicon": "repo"}]},
        "GET",
        "/users/tom/hovercard",
        {"subject_type": "repository", "subject_id": "1"},
        None,
        {"contexts.0.octicon": "repo"},
    ),
    (
        "github.list_user_social_accounts",
        {},
        [{"provider": "linkedin", "url": "https://l"}],
        "GET",
        "/user/social_accounts",
        None,
        None,
        {"accounts.0.provider": "linkedin"},
    ),
    (
        "github.list_user_public_keys",
        {"username": "tom"},
        [{"id": 1, "key": "ssh-ed25519 AAA"}],
        "GET",
        "/users/tom/keys",
        None,
        None,
        {"keys.0.key": "ssh-ed25519 AAA"},
    ),
    (
        "github.list_user_gpg_keys",
        {"username": "tom"},
        [{"id": 2, "key_id": "ABC", "emails": [{"email": "t@x"}]}],
        "GET",
        "/users/tom/gpg_keys",
        None,
        None,
        {"keys.0.emails": ["t@x"]},
    ),
    (
        "github.list_followers",
        {"username": "tom"},
        [{"login": "amy", "id": 4}],
        "GET",
        "/users/tom/followers",
        None,
        None,
        {"users.0.login": "amy"},
    ),
    (
        "github.list_following",
        {},
        [{"login": "amy", "id": 4}],
        "GET",
        "/user/following",
        None,
        None,
        {"users.0.id": 4},
    ),
    (
        "github.follow_user",
        {"username": "amy"},
        None,
        "PUT",
        "/user/following/amy",
        None,
        None,
        {"following": True},
    ),
    (
        "github.unfollow_user",
        {"username": "amy"},
        None,
        "DELETE",
        "/user/following/amy",
        None,
        None,
        {"following": False},
    ),
    (
        "github.update_authenticated_user",
        {"bio": "hi", "hireable": False},
        {"login": "tom", "id": 3, "name": "Tom", "followers": 5},
        "PATCH",
        "/user",
        None,
        {"bio": "hi", "hireable": False},
        {"user.login": "tom"},
    ),
    (
        "github.list_blocked_users",
        {},
        [{"login": "amy", "id": 4}],
        "GET",
        "/user/blocks",
        None,
        None,
        {"users.0.login": "amy"},
    ),
    (
        "github.block_user",
        {"username": "spam"},
        None,
        "PUT",
        "/user/blocks/spam",
        None,
        None,
        {"blocked": True},
    ),
    (
        "github.unblock_user",
        {"username": "spam"},
        None,
        "DELETE",
        "/user/blocks/spam",
        None,
        None,
        {"blocked": False},
    ),
    (
        "github.list_emails",
        {},
        [{"email": "t@x", "primary": True, "verified": True}],
        "GET",
        "/user/emails",
        None,
        None,
        {"emails.0.verified": True},
    ),
    (
        "github.list_public_emails",
        {},
        [{"email": "t@x", "visibility": "public"}],
        "GET",
        "/user/public_emails",
        None,
        None,
        {"emails.0.visibility": "public"},
    ),
    (
        "github.list_my_orgs",
        {},
        [{"login": "acme", "id": 9, "description": "d"}],
        "GET",
        "/user/orgs",
        None,
        None,
        {"orgs.0.login": "acme"},
    ),
    (
        "github.list_user_orgs",
        {"username": "tom"},
        [{"login": "acme", "id": 9, "description": "d"}],
        "GET",
        "/users/tom/orgs",
        None,
        None,
        {"orgs.0.id": 9},
    ),
    (
        "github.get_org",
        {"org": "acme"},
        {"login": "acme", "name": "Acme", "public_repos": 7},
        "GET",
        "/orgs/acme",
        None,
        None,
        {"org.name": "Acme", "org.public_repos": 7},
    ),
    (
        "github.list_org_members",
        {"org": "acme", "role": "admin"},
        [{"login": "amy", "id": 4}],
        "GET",
        "/orgs/acme/members",
        {"role": "admin"},
        None,
        {"members.0.login": "amy"},
    ),
    (
        "github.list_my_org_memberships",
        {"state": "active"},
        [{"organization": {"login": "acme"}, "role": "admin", "state": "active"}],
        "GET",
        "/user/memberships/orgs",
        {"state": "active"},
        None,
        {"memberships.0.org": "acme"},
    ),
    (
        "github.get_my_org_membership",
        {"org": "acme"},
        {"organization": {"login": "acme"}, "role": "member"},
        "GET",
        "/user/memberships/orgs/acme",
        None,
        None,
        {"membership.role": "member"},
    ),
    (
        "github.list_org_teams",
        {"org": "acme"},
        [{"id": 2, "slug": "core"}],
        "GET",
        "/orgs/acme/teams",
        None,
        None,
        {"teams.0.slug": "core"},
    ),
    (
        "github.get_team",
        {"org": "acme", "team_slug": "core"},
        {"id": 2, "slug": "core", "members_count": 4, "parent": {"slug": "eng"}},
        "GET",
        "/orgs/acme/teams/core",
        None,
        None,
        {"team.members_count": 4, "team.parent": "eng"},
    ),
    (
        "github.list_team_members",
        {"org": "acme", "team_slug": "core", "role": "maintainer"},
        [{"login": "amy", "id": 4}],
        "GET",
        "/orgs/acme/teams/core/members",
        {"role": "maintainer"},
        None,
        {"members.0.login": "amy"},
    ),
    (
        "github.list_team_repos",
        {"org": "acme", "team_slug": "core"},
        [{"full_name": "acme/api"}],
        "GET",
        "/orgs/acme/teams/core/repos",
        None,
        None,
        {"repos.0.full_name": "acme/api"},
    ),
    (
        "github.list_my_teams",
        {},
        [{"slug": "core", "organization": {"login": "acme"}}],
        "GET",
        "/user/teams",
        None,
        None,
        {"teams.0.org": "acme"},
    ),
    # Actions
    (
        "github.get_workflow",
        {**OR, "workflow_id": "ci.yml"},
        {"id": 1, "name": "CI", "path": ".github/workflows/ci.yml", "state": "active"},
        "GET",
        f"{R}/actions/workflows/ci.yml",
        None,
        None,
        {"workflow.state": "active"},
    ),
    (
        "github.enable_workflow",
        {**OR, "workflow_id": 1},
        None,
        "PUT",
        f"{R}/actions/workflows/1/enable",
        None,
        None,
        {"enabled": True},
    ),
    (
        "github.disable_workflow",
        {**OR, "workflow_id": 1},
        None,
        "PUT",
        f"{R}/actions/workflows/1/disable",
        None,
        None,
        {"enabled": False},
    ),
    (
        "github.delete_workflow_run",
        {**OR, "run_id": 30},
        None,
        "DELETE",
        f"{R}/actions/runs/30",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.force_cancel_workflow_run",
        {**OR, "run_id": 30},
        None,
        "POST",
        f"{R}/actions/runs/30/force-cancel",
        None,
        None,
        {"cancelled": True},
    ),
    (
        "github.delete_workflow_run_logs",
        {**OR, "run_id": 30},
        None,
        "DELETE",
        f"{R}/actions/runs/30/logs",
        None,
        None,
        {"logs_deleted": True},
    ),
    (
        "github.get_workflow_run_attempt",
        {**OR, "run_id": 30, "attempt_number": 2},
        {"id": 30, "status": "completed", "run_attempt": 2},
        "GET",
        f"{R}/actions/runs/30/attempts/2",
        None,
        None,
        {"workflow_run.id": 30},
    ),
    (
        "github.list_workflow_run_attempt_jobs",
        {**OR, "run_id": 30, "attempt_number": 2},
        {
            "total_count": 1,
            "jobs": [
                {
                    "id": 40,
                    "name": "build",
                    "status": "completed",
                    "steps": [{"number": 1, "name": "checkout"}],
                }
            ],
        },
        "GET",
        f"{R}/actions/runs/30/attempts/2/jobs",
        None,
        None,
        {"jobs.0.name": "build"},
    ),
    (
        "github.approve_workflow_run",
        {**OR, "run_id": 30},
        {},
        "POST",
        f"{R}/actions/runs/30/approve",
        None,
        None,
        {"approved": True},
    ),
    (
        "github.list_workflow_run_approvals",
        {**OR, "run_id": 30},
        [
            {
                "state": "approved",
                "user": {"login": "u"},
                "environments": [{"name": "prod"}],
            }
        ],
        "GET",
        f"{R}/actions/runs/30/approvals",
        None,
        None,
        {"approvals.0.environments": ["prod"]},
    ),
    (
        "github.list_pending_deployments",
        {**OR, "run_id": 30},
        [{"environment": {"id": 7, "name": "prod"}, "current_user_can_approve": True}],
        "GET",
        f"{R}/actions/runs/30/pending_deployments",
        None,
        None,
        {"pending_deployments.0.environment_id": 7},
    ),
    (
        "github.review_pending_deployments",
        {
            **OR,
            "run_id": 30,
            "environment_ids": [7],
            "state": "approved",
            "comment": "ship",
        },
        [{"id": 15, "environment": "prod"}],
        "POST",
        f"{R}/actions/runs/30/pending_deployments",
        None,
        {"environment_ids": [7], "state": "approved", "comment": "ship"},
        {"deployments.0.environment": "prod"},
    ),
    (
        "github.get_workflow_job",
        {**OR, "job_id": 40},
        {
            "id": 40,
            "name": "build",
            "status": "completed",
            "steps": [{"number": 1, "name": "checkout"}],
        },
        "GET",
        f"{R}/actions/jobs/40",
        None,
        None,
        {"job.steps.0.name": "checkout"},
    ),
    (
        "github.rerun_workflow_job",
        {**OR, "job_id": 40, "enable_debug_logging": True},
        {},
        "POST",
        f"{R}/actions/jobs/40/rerun",
        None,
        {"enable_debug_logging": True},
        {"rerun": True},
    ),
    (
        "github.list_artifacts",
        {**OR, "name": "dist"},
        {
            "total_count": 1,
            "artifacts": [
                {
                    "id": 50,
                    "name": "dist",
                    "size_in_bytes": 10,
                    "workflow_run": {"id": 30},
                }
            ],
        },
        "GET",
        f"{R}/actions/artifacts",
        {"name": "dist"},
        None,
        {"artifacts.0.workflow_run_id": 30},
    ),
    (
        "github.list_workflow_run_artifacts",
        {**OR, "run_id": 30},
        {
            "total_count": 1,
            "artifacts": [
                {
                    "id": 50,
                    "name": "dist",
                    "size_in_bytes": 10,
                    "workflow_run": {"id": 30},
                }
            ],
        },
        "GET",
        f"{R}/actions/runs/30/artifacts",
        None,
        None,
        {"artifacts.0.id": 50},
    ),
    (
        "github.get_artifact",
        {**OR, "artifact_id": 50},
        {"id": 50, "name": "dist", "size_in_bytes": 10, "workflow_run": {"id": 30}},
        "GET",
        f"{R}/actions/artifacts/50",
        None,
        None,
        {"artifact.size_in_bytes": 10},
    ),
    (
        "github.delete_artifact",
        {**OR, "artifact_id": 50},
        None,
        "DELETE",
        f"{R}/actions/artifacts/50",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.list_caches",
        {**OR, "key": "npm-", "sort": "size_in_bytes"},
        {"total_count": 1, "actions_caches": [{"id": 60, "key": "npm-abc"}]},
        "GET",
        f"{R}/actions/caches",
        {"key": "npm-", "sort": "size_in_bytes"},
        None,
        {"caches.0.key": "npm-abc"},
    ),
    (
        "github.get_cache_usage",
        OR,
        {"active_caches_count": 3, "active_caches_size_in_bytes": 99},
        "GET",
        f"{R}/actions/cache/usage",
        None,
        None,
        {"active_caches_count": 3},
    ),
    (
        "github.delete_cache",
        {**OR, "cache_id": 60},
        None,
        "DELETE",
        f"{R}/actions/caches/60",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.delete_caches_by_key",
        {**OR, "key": "npm-abc", "ref": "refs/heads/main"},
        {"total_count": 1, "actions_caches": [{"id": 60}]},
        "DELETE",
        f"{R}/actions/caches",
        {"key": "npm-abc", "ref": "refs/heads/main"},
        None,
        {"deleted.0.id": 60},
    ),
    (
        "github.list_repo_secrets",
        OR,
        {"total_count": 1, "secrets": [{"name": "TOKEN", "created_at": "t"}]},
        "GET",
        f"{R}/actions/secrets",
        None,
        None,
        {"secrets.0.name": "TOKEN"},
    ),
    (
        "github.get_repo_secret",
        {**OR, "secret_name": "TOKEN"},
        {"name": "TOKEN", "updated_at": "t"},
        "GET",
        f"{R}/actions/secrets/TOKEN",
        None,
        None,
        {"secret.name": "TOKEN"},
    ),
    (
        "github.get_repo_public_key",
        OR,
        {"key_id": "k1", "key": "pub"},
        "GET",
        f"{R}/actions/secrets/public-key",
        None,
        None,
        {"key_id": "k1"},
    ),
    (
        "github.put_repo_secret",
        {**OR, "secret_name": "TOKEN", "encrypted_value": "c2Vj", "key_id": "k1"},
        None,
        "PUT",
        f"{R}/actions/secrets/TOKEN",
        None,
        {"encrypted_value": "c2Vj", "key_id": "k1"},
        {"saved": True},
    ),
    (
        "github.delete_repo_secret",
        {**OR, "secret_name": "TOKEN"},
        None,
        "DELETE",
        f"{R}/actions/secrets/TOKEN",
        None,
        None,
        {"deleted": True},
    ),
    (
        "github.list_repo_variables",
        {**OR, "per_page": 100},
        {"total_count": 1, "variables": [{"name": "ENV", "value": "prod"}]},
        "GET",
        f"{R}/actions/variables",
        {"per_page": 30},
        None,
        {"variables.0.value": "prod"},
    ),
    (
        "github.get_repo_variable",
        {**OR, "name": "ENV"},
        {"name": "ENV", "value": "prod"},
        "GET",
        f"{R}/actions/variables/ENV",
        None,
        None,
        {"variable.value": "prod"},
    ),
    (
        "github.create_repo_variable",
        {**OR, "name": "ENV", "value": "prod"},
        None,
        "POST",
        f"{R}/actions/variables",
        None,
        {"name": "ENV", "value": "prod"},
        {"created": True},
    ),
    (
        "github.update_repo_variable",
        {**OR, "name": "ENV", "new_name": "STAGE", "value": "dev"},
        None,
        "PATCH",
        f"{R}/actions/variables/ENV",
        None,
        {"name": "STAGE", "value": "dev"},
        {"name": "STAGE"},
    ),
    (
        "github.delete_repo_variable",
        {**OR, "name": "ENV"},
        None,
        "DELETE",
        f"{R}/actions/variables/ENV",
        None,
        None,
        {"deleted": True},
    ),
    # Repos: protection, rulesets, environments, hooks, pages, traffic
    (
        "github.list_org_rulesets",
        {"org": "v0", "per_page": 5, "page": 2, "targets": "v3"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/rulesets",
        {"per_page": 5, "page": 2, "targets": "v3"},
        None,
        {"org_rulesets.0.id": 1},
    ),
    (
        "github.create_org_ruleset",
        {
            "org": "v0",
            "name": "v1",
            "target": "branch",
            "enforcement": "disabled",
            "bypass_actors": [{"k": "v"}],
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/rulesets",
        {},
        {
            "name": "v1",
            "target": "branch",
            "enforcement": "disabled",
            "bypass_actors": [{"k": "v"}],
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"org_ruleset.id": 1},
    ),
    (
        "github.list_org_rule_suites",
        {
            "org": "v0",
            "ref": "heads/main",
            "repository_name": "v2",
            "time_period": "hour",
            "actor_name": "v4",
            "rule_suite_result": "pass",
            "evaluate_status": "all",
            "per_page": 5,
            "page": 2,
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/rulesets/rule-suites",
        {
            "ref": "heads/main",
            "repository_name": "v2",
            "time_period": "hour",
            "actor_name": "v4",
            "rule_suite_result": "pass",
            "evaluate_status": "all",
            "per_page": 5,
            "page": 2,
        },
        None,
        {"org_rule_suites.0.id": 1},
    ),
    (
        "github.get_org_rule_suite",
        {"org": "v0", "rule_suite_id": 11, "include_metadata": True},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/rulesets/rule-suites/11",
        {"include_metadata": "true"},
        None,
        {"org_rule_suite.id": 1},
    ),
    (
        "github.get_org_ruleset",
        {"org": "v0", "ruleset_id": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/rulesets/11",
        {},
        None,
        {"org_ruleset.id": 1},
    ),
    (
        "github.update_org_ruleset",
        {
            "org": "v0",
            "ruleset_id": 11,
            "name": "v2",
            "target": "branch",
            "enforcement": "disabled",
            "bypass_actors": [{"k": "v"}],
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/rulesets/11",
        {},
        {
            "name": "v2",
            "target": "branch",
            "enforcement": "disabled",
            "bypass_actors": [{"k": "v"}],
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"org_ruleset.id": 1},
    ),
    (
        "github.delete_org_ruleset",
        {"org": "v0", "ruleset_id": 11},
        None,
        "DELETE",
        "/orgs/v0/rulesets/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_repo_activities",
        {
            **OR,
            "direction": "asc",
            "per_page": 5,
            "before": "v4",
            "after": "v5",
            "ref": "heads/main",
            "actor": "v7",
            "time_period": "day",
            "activity_type": "push",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/activity",
        {
            "direction": "asc",
            "per_page": 5,
            "before": "v4",
            "after": "v5",
            "ref": "heads/main",
            "actor": "v7",
            "time_period": "day",
            "activity_type": "push",
        },
        None,
        {"repo_activities.0.id": 1},
    ),
    (
        "github.create_repo_attestation",
        {**OR, "bundle": {"k": "v"}},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/attestations",
        {},
        {"bundle": {"k": "v"}},
        {"repo_attestation.id": 1},
    ),
    (
        "github.list_repo_attestations",
        {
            **OR,
            "subject_digest": "sha256:abc",
            "per_page": 5,
            "before": "v4",
            "after": "v5",
            "predicate_type": "v6",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/attestations/sha256%3Aabc",
        {"per_page": 5, "before": "v4", "after": "v5", "predicate_type": "v6"},
        None,
        {"repo_attestations.id": 1},
    ),
    (
        "github.list_autolinks",
        OR,
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/autolinks",
        {},
        None,
        {"autolinks.0.id": 1},
    ),
    (
        "github.create_autolink",
        {**OR, "key_prefix": "v2", "url_template": "v3", "is_alphanumeric": True},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/autolinks",
        {},
        {"key_prefix": "v2", "url_template": "v3", "is_alphanumeric": True},
        {"autolink.id": 1},
    ),
    (
        "github.get_autolink",
        {**OR, "autolink_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/autolinks/12",
        {},
        None,
        {"autolink.id": 1},
    ),
    (
        "github.delete_autolink",
        {**OR, "autolink_id": 12},
        None,
        "DELETE",
        f"{R}/autolinks/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.check_automated_security_fixes",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/automated-security-fixes",
        {},
        None,
        {"automated_security_fixes.id": 1},
    ),
    (
        "github.enable_automated_security_fixes",
        OR,
        None,
        "PUT",
        f"{R}/automated-security-fixes",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.disable_automated_security_fixes",
        OR,
        None,
        "DELETE",
        f"{R}/automated-security-fixes",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_branch_protection",
        {**OR, "branch": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/branches/v2/protection",
        {},
        None,
        {"branch_protection.id": 1},
    ),
    (
        "github.update_branch_protection",
        {
            **OR,
            "branch": "v2",
            "required_status_checks": {"k": "v"},
            "enforce_admins": True,
            "required_pull_request_reviews": {"k": "v"},
            "restrictions": {"k": "v"},
            "required_linear_history": True,
            "allow_force_pushes": True,
            "allow_deletions": True,
            "block_creations": True,
            "required_conversation_resolution": True,
            "lock_branch": True,
            "allow_fork_syncing": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        f"{R}/branches/v2/protection",
        {},
        {
            "required_status_checks": {"k": "v"},
            "enforce_admins": True,
            "required_pull_request_reviews": {"k": "v"},
            "restrictions": {"k": "v"},
            "required_linear_history": True,
            "allow_force_pushes": True,
            "allow_deletions": True,
            "block_creations": True,
            "required_conversation_resolution": True,
            "lock_branch": True,
            "allow_fork_syncing": True,
        },
        {"branch_protection.id": 1},
    ),
    (
        "github.delete_branch_protection",
        {**OR, "branch": "v2"},
        None,
        "DELETE",
        f"{R}/branches/v2/protection",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_admin_branch_protection",
        {**OR, "branch": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/branches/v2/protection/enforce_admins",
        {},
        None,
        {"admin_branch_protection.id": 1},
    ),
    (
        "github.set_admin_branch_protection",
        {**OR, "branch": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/branches/v2/protection/enforce_admins",
        {},
        None,
        {"admin_branch_protection.id": 1},
    ),
    (
        "github.delete_admin_branch_protection",
        {**OR, "branch": "v2"},
        None,
        "DELETE",
        f"{R}/branches/v2/protection/enforce_admins",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_pull_request_review_protection",
        {**OR, "branch": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/branches/v2/protection/required_pull_request_reviews",
        {},
        None,
        {"pull_request_review_protection.id": 1},
    ),
    (
        "github.update_pull_request_review_protection",
        {
            **OR,
            "branch": "v2",
            "dismissal_restrictions": {"k": "v"},
            "dismiss_stale_reviews": True,
            "require_code_owner_reviews": True,
            "required_approving_review_count": 16,
            "require_last_push_approval": True,
            "bypass_pull_request_allowances": {"k": "v"},
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/branches/v2/protection/required_pull_request_reviews",
        {},
        {
            "dismissal_restrictions": {"k": "v"},
            "dismiss_stale_reviews": True,
            "require_code_owner_reviews": True,
            "required_approving_review_count": 16,
            "require_last_push_approval": True,
            "bypass_pull_request_allowances": {"k": "v"},
        },
        {"pull_request_review_protection.id": 1},
    ),
    (
        "github.delete_pull_request_review_protection",
        {**OR, "branch": "v2"},
        None,
        "DELETE",
        f"{R}/branches/v2/protection/required_pull_request_reviews",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_commit_signature_protection",
        {**OR, "branch": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/branches/v2/protection/required_signatures",
        {},
        None,
        {"commit_signature_protection.id": 1},
    ),
    (
        "github.create_commit_signature_protection",
        {**OR, "branch": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/branches/v2/protection/required_signatures",
        {},
        None,
        {"commit_signature_protection.id": 1},
    ),
    (
        "github.delete_commit_signature_protection",
        {**OR, "branch": "v2"},
        None,
        "DELETE",
        f"{R}/branches/v2/protection/required_signatures",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_status_checks_protection",
        {**OR, "branch": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/branches/v2/protection/required_status_checks",
        {},
        None,
        {"status_checks_protection.id": 1},
    ),
    (
        "github.update_status_check_protection",
        {**OR, "branch": "v2", "strict": True, "checks": [{"k": "v"}]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/branches/v2/protection/required_status_checks",
        {},
        {"strict": True, "checks": [{"k": "v"}]},
        {"status_check_protection.id": 1},
    ),
    (
        "github.remove_status_check_protection",
        {**OR, "branch": "v2"},
        None,
        "DELETE",
        f"{R}/branches/v2/protection/required_status_checks",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_status_check_contexts",
        {**OR, "branch": "v2"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/branches/v2/protection/required_status_checks/contexts",
        {},
        None,
        {"status_check_contexts.0.id": 1},
    ),
    (
        "github.add_status_check_contexts",
        {**OR, "branch": "v2", "contexts": ["a"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "POST",
        f"{R}/branches/v2/protection/required_status_checks/contexts",
        {},
        {"contexts": ["a"]},
        {"status_check_contexts.0.id": 1},
    ),
    (
        "github.set_status_check_contexts",
        {**OR, "branch": "v2", "contexts": ["a"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "PUT",
        f"{R}/branches/v2/protection/required_status_checks/contexts",
        {},
        {"contexts": ["a"]},
        {"status_check_contexts.0.id": 1},
    ),
    (
        "github.remove_status_check_contexts",
        {**OR, "branch": "v2", "contexts": ["a"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "DELETE",
        f"{R}/branches/v2/protection/required_status_checks/contexts",
        {},
        {"contexts": ["a"]},
        {"status_check_contexts.0.id": 1},
    ),
    (
        "github.get_access_restrictions",
        {**OR, "branch": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/branches/v2/protection/restrictions",
        {},
        None,
        {"access_restrictions.id": 1},
    ),
    (
        "github.delete_access_restrictions",
        {**OR, "branch": "v2"},
        None,
        "DELETE",
        f"{R}/branches/v2/protection/restrictions",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_apps_with_access_to_protected_branch",
        {**OR, "branch": "v2"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/branches/v2/protection/restrictions/apps",
        {},
        None,
        {"apps_with_access_to_protected_branch.0.id": 1},
    ),
    (
        "github.add_app_access_restrictions",
        {**OR, "branch": "v2", "apps": ["a"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "POST",
        f"{R}/branches/v2/protection/restrictions/apps",
        {},
        {"apps": ["a"]},
        {"app_access_restrictions.0.id": 1},
    ),
    (
        "github.set_app_access_restrictions",
        {**OR, "branch": "v2", "apps": ["a"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "PUT",
        f"{R}/branches/v2/protection/restrictions/apps",
        {},
        {"apps": ["a"]},
        {"app_access_restrictions.0.id": 1},
    ),
    (
        "github.remove_app_access_restrictions",
        {**OR, "branch": "v2", "apps": ["a"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "DELETE",
        f"{R}/branches/v2/protection/restrictions/apps",
        {},
        {"apps": ["a"]},
        {"app_access_restrictions.0.id": 1},
    ),
    (
        "github.get_teams_with_access_to_protected_branch",
        {**OR, "branch": "v2"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/branches/v2/protection/restrictions/teams",
        {},
        None,
        {"teams_with_access_to_protected_branch.0.id": 1},
    ),
    (
        "github.add_team_access_restrictions",
        {**OR, "branch": "v2", "teams": ["a"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "POST",
        f"{R}/branches/v2/protection/restrictions/teams",
        {},
        {"teams": ["a"]},
        {"team_access_restrictions.0.id": 1},
    ),
    (
        "github.set_team_access_restrictions",
        {**OR, "branch": "v2", "teams": ["a"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "PUT",
        f"{R}/branches/v2/protection/restrictions/teams",
        {},
        {"teams": ["a"]},
        {"team_access_restrictions.0.id": 1},
    ),
    (
        "github.remove_team_access_restrictions",
        {**OR, "branch": "v2", "teams": ["a"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "DELETE",
        f"{R}/branches/v2/protection/restrictions/teams",
        {},
        {"teams": ["a"]},
        {"team_access_restrictions.0.id": 1},
    ),
    (
        "github.get_users_with_access_to_protected_branch",
        {**OR, "branch": "v2"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/branches/v2/protection/restrictions/users",
        {},
        None,
        {"users_with_access_to_protected_branch.0.id": 1},
    ),
    (
        "github.add_user_access_restrictions",
        {**OR, "branch": "v2", "users": ["a"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "POST",
        f"{R}/branches/v2/protection/restrictions/users",
        {},
        {"users": ["a"]},
        {"user_access_restrictions.0.id": 1},
    ),
    (
        "github.set_user_access_restrictions",
        {**OR, "branch": "v2", "users": ["a"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "PUT",
        f"{R}/branches/v2/protection/restrictions/users",
        {},
        {"users": ["a"]},
        {"user_access_restrictions.0.id": 1},
    ),
    (
        "github.remove_user_access_restrictions",
        {**OR, "branch": "v2", "users": ["a"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "DELETE",
        f"{R}/branches/v2/protection/restrictions/users",
        {},
        {"users": ["a"]},
        {"user_access_restrictions.0.id": 1},
    ),
    (
        "github.list_codeowners_errors",
        {**OR, "ref": "heads/main"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/codeowners/errors",
        {"ref": "heads/main"},
        None,
        {"codeowners_errors.id": 1},
    ),
    (
        "github.list_environments",
        {**OR, "per_page": 5, "page": 2},
        {
            "total_count": 1,
            "environments": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        f"{R}/environments",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "environments.0.id": 1},
    ),
    (
        "github.get_environment",
        {**OR, "environment_name": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/environments/v2",
        {},
        None,
        {"environment.id": 1},
    ),
    (
        "github.put_environment",
        {
            **OR,
            "environment_name": "v2",
            "wait_timer": 13,
            "prevent_self_review": True,
            "reviewers": [{"k": "v"}],
            "deployment_branch_policy": {"k": "v"},
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        f"{R}/environments/v2",
        {},
        {
            "wait_timer": 13,
            "prevent_self_review": True,
            "reviewers": [{"k": "v"}],
            "deployment_branch_policy": {"k": "v"},
        },
        {"environment.id": 1},
    ),
    (
        "github.delete_environment",
        {**OR, "environment_name": "v2"},
        None,
        "DELETE",
        f"{R}/environments/v2",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_deployment_branch_policies",
        {**OR, "environment_name": "v2", "per_page": 5, "page": 2},
        {
            "total_count": 1,
            "branch_policies": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        f"{R}/environments/v2/deployment-branch-policies",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "branch_policies.0.id": 1},
    ),
    (
        "github.create_deployment_branch_policy",
        {**OR, "environment_name": "v2", "name": "v3", "type": "branch"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/environments/v2/deployment-branch-policies",
        {},
        {"name": "v3", "type": "branch"},
        {"deployment_branch_policy.id": 1},
    ),
    (
        "github.get_deployment_branch_policy",
        {**OR, "environment_name": "v2", "branch_policy_id": 13},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/environments/v2/deployment-branch-policies/13",
        {},
        None,
        {"deployment_branch_policy.id": 1},
    ),
    (
        "github.update_deployment_branch_policy",
        {**OR, "environment_name": "v2", "branch_policy_id": 13, "name": "v4"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        f"{R}/environments/v2/deployment-branch-policies/13",
        {},
        {"name": "v4"},
        {"deployment_branch_policy.id": 1},
    ),
    (
        "github.delete_deployment_branch_policy",
        {**OR, "environment_name": "v2", "branch_policy_id": 13},
        None,
        "DELETE",
        f"{R}/environments/v2/deployment-branch-policies/13",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_deployment_protection_rules",
        {**OR, "environment_name": "v2"},
        {
            "total_count": 1,
            "custom_deployment_protection_rules": [
                {"id": 1, "url": "https://api.github.com/x"}
            ],
        },
        "GET",
        f"{R}/environments/v2/deployment_protection_rules",
        {},
        None,
        {"total_count": 1, "custom_deployment_protection_rules.0.id": 1},
    ),
    (
        "github.create_deployment_protection_rule",
        {**OR, "environment_name": "v2", "integration_id": 13},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/environments/v2/deployment_protection_rules",
        {},
        {"integration_id": 13},
        {"deployment_protection_rule.id": 1},
    ),
    (
        "github.list_custom_deployment_rule_integrations",
        {**OR, "environment_name": "v2", "page": 2, "per_page": 5},
        {
            "total_count": 1,
            "available_custom_deployment_protection_rule_integrations": [
                {"id": 1, "url": "https://api.github.com/x"}
            ],
        },
        "GET",
        f"{R}/environments/v2/deployment_protection_rules/apps",
        {"page": 2, "per_page": 5},
        None,
        {
            "total_count": 1,
            "available_custom_deployment_protection_rule_integrations.0.id": 1,
        },
    ),
    (
        "github.get_custom_deployment_protection_rule",
        {**OR, "environment_name": "v2", "protection_rule_id": 13},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/environments/v2/deployment_protection_rules/13",
        {},
        None,
        {"custom_deployment_protection_rule.id": 1},
    ),
    (
        "github.disable_deployment_protection_rule",
        {**OR, "environment_name": "v2", "protection_rule_id": 13},
        None,
        "DELETE",
        f"{R}/environments/v2/deployment_protection_rules/13",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_hash_algorithm",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/hash-algorithm",
        {},
        None,
        {"hash_algorithm.id": 1},
    ),
    (
        "github.list_repo_webhooks",
        {**OR, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/hooks",
        {"per_page": 5, "page": 2},
        None,
        {"repo_webhooks.0.id": 1},
    ),
    (
        "github.create_repo_webhook",
        {**OR, "name": "v2", "config": {"k": "v"}, "events": ["a"], "active": True},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/hooks",
        {},
        {"name": "v2", "config": {"k": "v"}, "events": ["a"], "active": True},
        {"repo_webhook.id": 1},
    ),
    (
        "github.get_repo_webhook",
        {**OR, "hook_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/hooks/12",
        {},
        None,
        {"repo_webhook.id": 1},
    ),
    (
        "github.update_repo_webhook",
        {
            **OR,
            "hook_id": 12,
            "config": {"k": "v"},
            "events": ["a"],
            "add_events": ["a"],
            "remove_events": ["a"],
            "active": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/hooks/12",
        {},
        {
            "config": {"k": "v"},
            "events": ["a"],
            "add_events": ["a"],
            "remove_events": ["a"],
            "active": True,
        },
        {"repo_webhook.id": 1},
    ),
    (
        "github.delete_repo_webhook",
        {**OR, "hook_id": 12},
        None,
        "DELETE",
        f"{R}/hooks/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_repo_webhook_config",
        {**OR, "hook_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/hooks/12/config",
        {},
        None,
        {"repo_webhook_config.id": 1},
    ),
    (
        "github.update_repo_webhook_config",
        {
            **OR,
            "hook_id": 12,
            "url": "v3",
            "content_type": "v4",
            "secret": "v5",
            "insecure_ssl": "v6",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/hooks/12/config",
        {},
        {"url": "v3", "content_type": "v4", "secret": "v5", "insecure_ssl": "v6"},
        {"repo_webhook_config.id": 1},
    ),
    (
        "github.list_repo_webhook_deliveries",
        {**OR, "hook_id": 12, "per_page": 5, "cursor": "v4", "status": "success"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/hooks/12/deliveries",
        {"per_page": 5, "cursor": "v4", "status": "success"},
        None,
        {"repo_webhook_deliveries.0.id": 1},
    ),
    (
        "github.get_repo_webhook_delivery",
        {**OR, "hook_id": 12, "delivery_id": 13},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/hooks/12/deliveries/13",
        {},
        None,
        {"repo_webhook_delivery.id": 1},
    ),
    (
        "github.redeliver_repo_webhook_delivery",
        {**OR, "hook_id": 12, "delivery_id": 13},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/hooks/12/deliveries/13/attempts",
        {},
        None,
        {"repo_webhook_delivery.id": 1},
    ),
    (
        "github.ping_repo_webhook",
        {**OR, "hook_id": 12},
        None,
        "POST",
        f"{R}/hooks/12/pings",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.test_push_repo_webhook",
        {**OR, "hook_id": 12},
        None,
        "POST",
        f"{R}/hooks/12/tests",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.check_immutable_releases",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/immutable-releases",
        {},
        None,
        {"immutable_releases.id": 1},
    ),
    (
        "github.enable_immutable_releases",
        OR,
        None,
        "PUT",
        f"{R}/immutable-releases",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.disable_immutable_releases",
        OR,
        None,
        "DELETE",
        f"{R}/immutable-releases",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_repo_issue_types",
        OR,
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/issue-types",
        {},
        None,
        {"repo_issue_types.0.id": 1},
    ),
    (
        "github.list_deploy_keys",
        {**OR, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/keys",
        {"per_page": 5, "page": 2},
        None,
        {"deploy_keys.0.id": 1},
    ),
    (
        "github.create_deploy_key",
        {**OR, "title": "v2", "key": "v3", "read_only": True},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/keys",
        {},
        {"title": "v2", "key": "v3", "read_only": True},
        {"deploy_key.id": 1},
    ),
    (
        "github.get_deploy_key",
        {**OR, "key_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/keys/12",
        {},
        None,
        {"deploy_key.id": 1},
    ),
    (
        "github.delete_deploy_key",
        {**OR, "key_id": 12},
        None,
        "DELETE",
        f"{R}/keys/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_pages_site",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/pages",
        {},
        None,
        {"pages_site.id": 1},
    ),
    (
        "github.create_pages_site",
        {**OR, "build_type": "legacy", "source": {"k": "v"}},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/pages",
        {},
        {"build_type": "legacy", "source": {"k": "v"}},
        {"pages_site.id": 1},
    ),
    (
        "github.update_pages_site",
        {
            **OR,
            "cname": "v2",
            "https_enforced": True,
            "build_type": "legacy",
            "source": {"k": "v"},
        },
        None,
        "PUT",
        f"{R}/pages",
        {},
        {
            "cname": "v2",
            "https_enforced": True,
            "build_type": "legacy",
            "source": {"k": "v"},
        },
        {"ok": True},
    ),
    (
        "github.delete_pages_site",
        OR,
        None,
        "DELETE",
        f"{R}/pages",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_pages_builds",
        {**OR, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/pages/builds",
        {"per_page": 5, "page": 2},
        None,
        {"pages_builds.0.id": 1},
    ),
    (
        "github.request_pages_build",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/pages/builds",
        {},
        None,
        {"pages_build.id": 1},
    ),
    (
        "github.get_latest_pages_build",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/pages/builds/latest",
        {},
        None,
        {"latest_pages_build.id": 1},
    ),
    (
        "github.get_pages_build",
        {**OR, "build_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/pages/builds/12",
        {},
        None,
        {"pages_build.id": 1},
    ),
    (
        "github.create_pages_deployment",
        {
            **OR,
            "artifact_id": 1.5,
            "artifact_url": "v3",
            "environment": "v4",
            "pages_build_version": "v5",
            "oidc_token": "v6",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/pages/deployments",
        {},
        {
            "artifact_id": 1.5,
            "artifact_url": "v3",
            "environment": "v4",
            "pages_build_version": "v5",
            "oidc_token": "v6",
        },
        {"pages_deployment.id": 1},
    ),
    (
        "github.get_pages_deployment",
        {**OR, "pages_deployment_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/pages/deployments/12",
        {},
        None,
        {"pages_deployment.id": 1},
    ),
    (
        "github.cancel_pages_deployment",
        {**OR, "pages_deployment_id": 12},
        None,
        "POST",
        f"{R}/pages/deployments/12/cancel",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.get_pages_health_check",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/pages/health",
        {},
        None,
        {"pages_health_check.id": 1},
    ),
    (
        "github.check_private_vulnerability_reporting",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/private-vulnerability-reporting",
        {},
        None,
        {"private_vulnerability_reporting.id": 1},
    ),
    (
        "github.enable_private_vulnerability_reporting",
        OR,
        None,
        "PUT",
        f"{R}/private-vulnerability-reporting",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.disable_private_vulnerability_reporting",
        OR,
        None,
        "DELETE",
        f"{R}/private-vulnerability-reporting",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_repo_custom_property_values",
        OR,
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/properties/values",
        {},
        None,
        {"repo_custom_property_values.0.id": 1},
    ),
    (
        "github.put_repo_custom_property_values",
        {**OR, "properties": [{"k": "v"}]},
        None,
        "PATCH",
        f"{R}/properties/values",
        {},
        {"properties": [{"k": "v"}]},
        {"ok": True},
    ),
    (
        "github.get_branch_rules",
        {**OR, "branch": "v2", "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/rules/branches/v2",
        {"per_page": 5, "page": 2},
        None,
        {"branch_rules.0.id": 1},
    ),
    (
        "github.list_repo_rulesets",
        {**OR, "per_page": 5, "page": 2, "includes_parents": True, "targets": "v5"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/rulesets",
        {"per_page": 5, "page": 2, "includes_parents": "true", "targets": "v5"},
        None,
        {"repo_rulesets.0.id": 1},
    ),
    (
        "github.create_repo_ruleset",
        {
            **OR,
            "name": "v2",
            "target": "branch",
            "enforcement": "disabled",
            "bypass_actors": [{"k": "v"}],
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/rulesets",
        {},
        {
            "name": "v2",
            "target": "branch",
            "enforcement": "disabled",
            "bypass_actors": [{"k": "v"}],
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"repo_ruleset.id": 1},
    ),
    (
        "github.list_repo_rule_suites",
        {
            **OR,
            "ref": "heads/main",
            "time_period": "hour",
            "actor_name": "v4",
            "rule_suite_result": "pass",
            "evaluate_status": "all",
            "per_page": 5,
            "page": 2,
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/rulesets/rule-suites",
        {
            "ref": "heads/main",
            "time_period": "hour",
            "actor_name": "v4",
            "rule_suite_result": "pass",
            "evaluate_status": "all",
            "per_page": 5,
            "page": 2,
        },
        None,
        {"repo_rule_suites.0.id": 1},
    ),
    (
        "github.get_repo_rule_suite",
        {**OR, "rule_suite_id": 12, "include_metadata": True},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/rulesets/rule-suites/12",
        {"include_metadata": "true"},
        None,
        {"repo_rule_suite.id": 1},
    ),
    (
        "github.get_repo_ruleset",
        {**OR, "ruleset_id": 12, "includes_parents": True},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/rulesets/12",
        {"includes_parents": "true"},
        None,
        {"repo_ruleset.id": 1},
    ),
    (
        "github.update_repo_ruleset",
        {
            **OR,
            "ruleset_id": 12,
            "name": "v3",
            "target": "branch",
            "enforcement": "disabled",
            "bypass_actors": [{"k": "v"}],
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        f"{R}/rulesets/12",
        {},
        {
            "name": "v3",
            "target": "branch",
            "enforcement": "disabled",
            "bypass_actors": [{"k": "v"}],
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"repo_ruleset.id": 1},
    ),
    (
        "github.delete_repo_ruleset",
        {**OR, "ruleset_id": 12},
        None,
        "DELETE",
        f"{R}/rulesets/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_repo_ruleset_history",
        {**OR, "ruleset_id": 12, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/rulesets/12/history",
        {"per_page": 5, "page": 2},
        None,
        {"repo_ruleset_history.0.id": 1},
    ),
    (
        "github.get_repo_ruleset_version",
        {**OR, "ruleset_id": 12, "version_id": 13},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/rulesets/12/history/13",
        {},
        None,
        {"repo_ruleset_version.id": 1},
    ),
    (
        "github.get_code_frequency_stats",
        OR,
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/stats/code_frequency",
        {},
        None,
        {"code_frequency_stats.0.id": 1},
    ),
    (
        "github.get_commit_activity_stats",
        OR,
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/stats/commit_activity",
        {},
        None,
        {"commit_activity_stats.0.id": 1},
    ),
    (
        "github.get_contributors_stats",
        OR,
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/stats/contributors",
        {},
        None,
        {"contributors_stats.0.id": 1},
    ),
    (
        "github.get_participation_stats",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/stats/participation",
        {},
        None,
        {"participation_stats.id": 1},
    ),
    (
        "github.get_punch_card_stats",
        OR,
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/stats/punch_card",
        {},
        None,
        {"punch_card_stats.0.id": 1},
    ),
    (
        "github.get_repo_clones",
        {**OR, "per": "day"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/traffic/clones",
        {"per": "day"},
        None,
        {"repo_clones.id": 1},
    ),
    (
        "github.list_repo_top_paths",
        OR,
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/traffic/popular/paths",
        {},
        None,
        {"repo_top_paths.0.id": 1},
    ),
    (
        "github.list_repo_top_referrers",
        OR,
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/traffic/popular/referrers",
        {},
        None,
        {"repo_top_referrers.0.id": 1},
    ),
    (
        "github.get_repo_views",
        {**OR, "per": "day"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/traffic/views",
        {"per": "day"},
        None,
        {"repo_views.id": 1},
    ),
    (
        "github.enable_vulnerability_alerts",
        OR,
        None,
        "PUT",
        f"{R}/vulnerability-alerts",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.disable_vulnerability_alerts",
        OR,
        None,
        "DELETE",
        f"{R}/vulnerability-alerts",
        {},
        None,
        {"deleted": True},
    ),
    # Issues, pulls, and stars: pins, artifacts, fields, stacks
    (
        "github.pin_comment",
        {**OR, "comment_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        f"{R}/issues/comments/12/pin",
        {},
        None,
        {"comment.id": 1},
    ),
    (
        "github.unpin_comment",
        {**OR, "comment_id": 12},
        None,
        "DELETE",
        f"{R}/issues/comments/12/pin",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_issue_artifacts",
        {**OR, "issue_number": 5, "type": "generic", "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/issues/5/artifacts",
        {"type": "generic", "per_page": 5, "page": 2},
        None,
        {"issue_artifacts.0.id": 1},
    ),
    (
        "github.create_issue_artifact",
        {**OR, "issue_number": 5, "type": "generic", "name": "v4", "body": "v5"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/issues/5/artifacts",
        {},
        {"type": "generic", "name": "v4", "body": "v5"},
        {"issue_artifact.id": 1},
    ),
    (
        "github.get_issue_artifact",
        {**OR, "issue_number": 5, "artifact_number": 13},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/issues/5/artifacts/13",
        {},
        None,
        {"issue_artifact.id": 1},
    ),
    (
        "github.update_issue_artifact",
        {**OR, "issue_number": 5, "artifact_number": 13, "name": "v4", "body": "v5"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/issues/5/artifacts/13",
        {},
        {"name": "v4", "body": "v5"},
        {"issue_artifact.id": 1},
    ),
    (
        "github.delete_issue_artifact",
        {**OR, "issue_number": 5, "artifact_number": 13},
        None,
        "DELETE",
        f"{R}/issues/5/artifacts/13",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_issue_field_values_for_issue",
        {**OR, "issue_number": 5, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/issues/5/issue-field-values",
        {"per_page": 5, "page": 2},
        None,
        {"issue_field_values_for_issue.0.id": 1},
    ),
    (
        "github.add_issue_field_values",
        {**OR, "issue_number": 5, "issue_field_values": [{"k": "v"}]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "POST",
        f"{R}/issues/5/issue-field-values",
        {},
        {"issue_field_values": [{"k": "v"}]},
        {"issue_field_values.0.id": 1},
    ),
    (
        "github.set_issue_field_values",
        {**OR, "issue_number": 5, "issue_field_values": [{"k": "v"}]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "PUT",
        f"{R}/issues/5/issue-field-values",
        {},
        {"issue_field_values": [{"k": "v"}]},
        {"issue_field_values.0.id": 1},
    ),
    (
        "github.delete_issue_field_value",
        {**OR, "issue_number": 5, "issue_field_id": 13},
        None,
        "DELETE",
        f"{R}/issues/5/issue-field-values/13",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_relates_to",
        {**OR, "issue_number": 5, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/issues/5/relates_to",
        {"per_page": 5, "page": 2},
        None,
        {"relates_to.0.id": 1},
    ),
    (
        "github.add_relates_to",
        {**OR, "issue_number": 5, "issue_id": 13},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/issues/5/relates_to",
        {},
        {"issue_id": 13},
        {"relates_to.id": 1},
    ),
    (
        "github.remove_relates_to",
        {**OR, "issue_number": 5, "issue_id": 13},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "DELETE",
        f"{R}/issues/5/relates_to/13",
        {},
        None,
        {"relates_to.id": 1},
    ),
    (
        "github.list_suggestions",
        {
            **OR,
            "issue_number": 5,
            "state": "pending",
            "action": "set_type",
            "per_page": 5,
            "page": 2,
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/issues/5/suggestions",
        {"state": "pending", "action": "set_type", "per_page": 5, "page": 2},
        None,
        {"suggestions.0.id": 1},
    ),
    (
        "github.approve_suggestion",
        {**OR, "issue_number": 5, "suggestion_id": 13},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/issues/5/suggestions/13/approve",
        {},
        None,
        {"suggestion.id": 1},
    ),
    (
        "github.dismiss_suggestion",
        {**OR, "issue_number": 5, "suggestion_id": 13},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/issues/5/suggestions/13/dismiss",
        {},
        None,
        {"suggestion.id": 1},
    ),
    (
        "github.merge_async",
        {
            **OR,
            "pull_number": 4,
            "commit_title": "v3",
            "commit_message": "v4",
            "sha": "v5",
            "merge_method": "merge",
            "merge_action": "default",
            "bypass_rules": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        f"{R}/pulls/4/merge-async",
        {},
        {
            "commit_title": "v3",
            "commit_message": "v4",
            "sha": "v5",
            "merge_method": "merge",
            "merge_action": "default",
            "bypass_rules": True,
        },
        {"async.id": 1},
    ),
    (
        "github.get_merge_async_result",
        {**OR, "pull_number": 4, "uuid": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/pulls/4/merge-async/v3",
        {},
        None,
        {"merge_async_result.id": 1},
    ),
    (
        "github.rerequest_reviewers",
        {**OR, "pull_number": 4, "reviewers": ["a"], "team_reviewers": ["a"]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/pulls/4/requested_reviewers/rerequest",
        {},
        {"reviewers": ["a"], "team_reviewers": ["a"]},
        {"reviewers.id": 1},
    ),
    (
        "github.list_pull_stacks",
        {**OR, "pull_request": 12, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/stacks",
        {"pull_request": 12, "per_page": 5, "page": 2},
        None,
        {"pull_stacks.0.id": 1},
    ),
    (
        "github.create_pull_stack",
        {**OR, "pull_requests": [7]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/stacks",
        {},
        {"pull_requests": [7]},
        {"pull_stack.id": 1},
    ),
    (
        "github.get_pull_stack",
        {**OR, "stack_number": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/stacks/12",
        {},
        None,
        {"pull_stack.id": 1},
    ),
    (
        "github.add_to_pull_stack",
        {**OR, "stack_number": 12, "pull_requests": [7]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/stacks/12/add",
        {},
        {"pull_requests": [7]},
        {"to_pull_stack.id": 1},
    ),
    (
        "github.unstack_pull",
        {**OR, "stack_number": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/stacks/12/unstack",
        {},
        None,
        {"pull.id": 1},
    ),
    (
        "github.get_stargazer_count",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/stargazers/count",
        {},
        None,
        {"stargazer_count.id": 1},
    ),
    (
        "github.get_stargazer_history",
        {**OR, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/stargazers/history",
        {"per_page": 5, "page": 2},
        None,
        {"stargazer_history.0.id": 1},
    ),
    (
        "github.list_my_issues",
        {
            "filter": "assigned",
            "state": "open",
            "labels": "v2",
            "sort": "created",
            "direction": "asc",
            "since": "v5",
            "per_page": 5,
            "page": 2,
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/user/issues",
        {
            "filter": "assigned",
            "state": "open",
            "labels": "v2",
            "sort": "created",
            "direction": "asc",
            "since": "v5",
            "per_page": 5,
            "page": 2,
        },
        None,
        {"issues.0.id": 1},
    ),
    # Actions: permissions, runners, org and environment secrets
    (
        "github.get_actions_cache_retention_limit_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/organizations/v0/actions/cache/retention-limit",
        {},
        None,
        {"actions_cache_retention_limit.id": 1},
    ),
    (
        "github.set_actions_cache_retention_limit_for_org",
        {"org": "v0", "max_cache_retention_days": 11},
        None,
        "PUT",
        "/organizations/v0/actions/cache/retention-limit",
        {},
        {"max_cache_retention_days": 11},
        {"ok": True},
    ),
    (
        "github.get_actions_cache_storage_limit_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/organizations/v0/actions/cache/storage-limit",
        {},
        None,
        {"actions_cache_storage_limit.id": 1},
    ),
    (
        "github.set_actions_cache_storage_limit_for_org",
        {"org": "v0", "max_cache_size_gb": 11},
        None,
        "PUT",
        "/organizations/v0/actions/cache/storage-limit",
        {},
        {"max_cache_size_gb": 11},
        {"ok": True},
    ),
    (
        "github.get_actions_cache_usage_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/cache/usage",
        {},
        None,
        {"actions_cache_usage.id": 1},
    ),
    (
        "github.get_actions_cache_usage_by_repo_for_org",
        {"org": "v0", "per_page": 5, "page": 2},
        {
            "total_count": 1,
            "repository_cache_usages": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/actions/cache/usage-by-repository",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "repository_cache_usages.0.id": 1},
    ),
    (
        "github.list_hosted_runners_for_org",
        {"org": "v0", "per_page": 5, "page": 2},
        {"total_count": 1, "runners": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/actions/hosted-runners",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "runners.0.id": 1},
    ),
    (
        "github.create_hosted_runner_for_org",
        {
            "org": "v0",
            "name": "v1",
            "image": {"k": "v"},
            "size": "v3",
            "runner_group_id": 14,
            "maximum_runners": 15,
            "enable_static_ip": True,
            "image_gen": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/actions/hosted-runners",
        {},
        {
            "name": "v1",
            "image": {"k": "v"},
            "size": "v3",
            "runner_group_id": 14,
            "maximum_runners": 15,
            "enable_static_ip": True,
            "image_gen": True,
        },
        {"hosted_runner.id": 1},
    ),
    (
        "github.list_custom_images_for_org",
        {"org": "v0"},
        {"total_count": 1, "images": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/actions/hosted-runners/images/custom",
        {},
        None,
        {"total_count": 1, "images.0.id": 1},
    ),
    (
        "github.get_custom_image_for_org",
        {"org": "v0", "image_definition_id": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/hosted-runners/images/custom/11",
        {},
        None,
        {"custom_image.id": 1},
    ),
    (
        "github.delete_custom_image_from_org",
        {"org": "v0", "image_definition_id": 11},
        None,
        "DELETE",
        "/orgs/v0/actions/hosted-runners/images/custom/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_custom_image_versions_for_org",
        {"org": "v0", "image_definition_id": 11},
        {
            "total_count": 1,
            "image_versions": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/actions/hosted-runners/images/custom/11/versions",
        {},
        None,
        {"total_count": 1, "image_versions.0.id": 1},
    ),
    (
        "github.get_custom_image_version_for_org",
        {"org": "v0", "image_definition_id": 11, "version": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/hosted-runners/images/custom/11/versions/v2",
        {},
        None,
        {"custom_image_version.id": 1},
    ),
    (
        "github.delete_custom_image_version_from_org",
        {"org": "v0", "image_definition_id": 11, "version": "v2"},
        None,
        "DELETE",
        "/orgs/v0/actions/hosted-runners/images/custom/11/versions/v2",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_hosted_runners_github_owned_images_for_org",
        {"org": "v0"},
        {"total_count": 1, "images": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/actions/hosted-runners/images/github-owned",
        {},
        None,
        {"total_count": 1, "images.0.id": 1},
    ),
    (
        "github.get_hosted_runners_partner_images_for_org",
        {"org": "v0"},
        {"total_count": 1, "images": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/actions/hosted-runners/images/partner",
        {},
        None,
        {"total_count": 1, "images.0.id": 1},
    ),
    (
        "github.get_hosted_runners_limits_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/hosted-runners/limits",
        {},
        None,
        {"hosted_runners_limits.id": 1},
    ),
    (
        "github.get_hosted_runners_machine_specs_for_org",
        {"org": "v0"},
        {
            "total_count": 1,
            "machine_specs": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/actions/hosted-runners/machine-sizes",
        {},
        None,
        {"total_count": 1, "machine_specs.0.id": 1},
    ),
    (
        "github.get_hosted_runners_platforms_for_org",
        {"org": "v0"},
        {"total_count": 1, "platforms": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/actions/hosted-runners/platforms",
        {},
        None,
        {"total_count": 1, "platforms.0.id": 1},
    ),
    (
        "github.get_hosted_runner_for_org",
        {"org": "v0", "hosted_runner_id": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/hosted-runners/11",
        {},
        None,
        {"hosted_runner.id": 1},
    ),
    (
        "github.update_hosted_runner_for_org",
        {
            "org": "v0",
            "hosted_runner_id": 11,
            "name": "v2",
            "runner_group_id": 13,
            "maximum_runners": 14,
            "enable_static_ip": True,
            "size": "v6",
            "image_source": "github",
            "image_id": "v8",
            "image_version": "v9",
            "image_gen": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0/actions/hosted-runners/11",
        {},
        {
            "name": "v2",
            "runner_group_id": 13,
            "maximum_runners": 14,
            "enable_static_ip": True,
            "size": "v6",
            "image_source": "github",
            "image_id": "v8",
            "image_version": "v9",
            "image_gen": True,
        },
        {"hosted_runner.id": 1},
    ),
    (
        "github.delete_hosted_runner_for_org",
        {"org": "v0", "hosted_runner_id": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "DELETE",
        "/orgs/v0/actions/hosted-runners/11",
        {},
        None,
        {"hosted_runner.id": 1},
    ),
    (
        "github.list_oidc_custom_property_inclusions_for_org",
        {"org": "v0"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/actions/oidc/customization/properties/repo",
        {},
        None,
        {"oidc_custom_property_inclusions.0.id": 1},
    ),
    (
        "github.create_oidc_custom_property_inclusion_for_org",
        {"org": "v0", "custom_property_name": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/actions/oidc/customization/properties/repo",
        {},
        {"custom_property_name": "v1"},
        {"oidc_custom_property_inclusion.id": 1},
    ),
    (
        "github.delete_oidc_custom_property_inclusion_for_org",
        {"org": "v0", "custom_property_name": "v1"},
        None,
        "DELETE",
        "/orgs/v0/actions/oidc/customization/properties/repo/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_oidc_custom_sub_template_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/oidc/customization/sub",
        {},
        None,
        {"oidc_custom_sub_template.id": 1},
    ),
    (
        "github.update_oidc_custom_sub_template_for_org",
        {"org": "v0", "include_claim_keys": ["a"], "use_immutable_subject": True},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/actions/oidc/customization/sub",
        {},
        {"include_claim_keys": ["a"], "use_immutable_subject": True},
        {"oidc_custom_sub_template.id": 1},
    ),
    (
        "github.get_actions_permissions_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/permissions",
        {},
        None,
        {"actions_permissions.id": 1},
    ),
    (
        "github.set_actions_permissions_for_org",
        {
            "org": "v0",
            "enabled_repositories": "all",
            "allowed_actions": "all",
            "sha_pinning_required": True,
        },
        None,
        "PUT",
        "/orgs/v0/actions/permissions",
        {},
        {
            "enabled_repositories": "all",
            "allowed_actions": "all",
            "sha_pinning_required": True,
        },
        {"ok": True},
    ),
    (
        "github.get_artifact_and_log_retention_settings_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/permissions/artifact-and-log-retention",
        {},
        None,
        {"artifact_and_log_retention_settings.id": 1},
    ),
    (
        "github.set_artifact_and_log_retention_settings_for_org",
        {"org": "v0", "days": 11},
        None,
        "PUT",
        "/orgs/v0/actions/permissions/artifact-and-log-retention",
        {},
        {"days": 11},
        {"ok": True},
    ),
    (
        "github.get_fork_pr_contributor_approval_permissions_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/permissions/fork-pr-contributor-approval",
        {},
        None,
        {"fork_pr_contributor_approval_permissions.id": 1},
    ),
    (
        "github.set_fork_pr_contributor_approval_permissions_for_org",
        {"org": "v0", "approval_policy": "first_time_contributors_new_to_github"},
        None,
        "PUT",
        "/orgs/v0/actions/permissions/fork-pr-contributor-approval",
        {},
        {"approval_policy": "first_time_contributors_new_to_github"},
        {"ok": True},
    ),
    (
        "github.get_private_repo_fork_pr_workflows_settings_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/permissions/fork-pr-workflows-private-repos",
        {},
        None,
        {"private_repo_fork_pr_workflows_settings.id": 1},
    ),
    (
        "github.set_private_repo_fork_pr_workflows_settings_for_org",
        {
            "org": "v0",
            "run_workflows_from_fork_pull_requests": True,
            "send_write_tokens_to_workflows": True,
            "send_secrets_and_variables": True,
            "require_approval_for_fork_pr_workflows": True,
        },
        None,
        "PUT",
        "/orgs/v0/actions/permissions/fork-pr-workflows-private-repos",
        {},
        {
            "run_workflows_from_fork_pull_requests": True,
            "send_write_tokens_to_workflows": True,
            "send_secrets_and_variables": True,
            "require_approval_for_fork_pr_workflows": True,
        },
        {"ok": True},
    ),
    (
        "github.list_selected_repositories_enabled_actions_for_org",
        {"org": "v0", "per_page": 5, "page": 2},
        {
            "total_count": 1,
            "repositories": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/actions/permissions/repositories",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "repositories.0.id": 1},
    ),
    (
        "github.set_selected_repositories_enabled_actions_for_org",
        {"org": "v0", "selected_repository_ids": [7]},
        None,
        "PUT",
        "/orgs/v0/actions/permissions/repositories",
        {},
        {"selected_repository_ids": [7]},
        {"ok": True},
    ),
    (
        "github.enable_selected_repository_actions_for_org",
        {"org": "v0", "repository_id": 11},
        None,
        "PUT",
        "/orgs/v0/actions/permissions/repositories/11",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.disable_selected_repository_actions_for_org",
        {"org": "v0", "repository_id": 11},
        None,
        "DELETE",
        "/orgs/v0/actions/permissions/repositories/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_allowed_actions_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/permissions/selected-actions",
        {},
        None,
        {"allowed_actions.id": 1},
    ),
    (
        "github.set_allowed_actions_for_org",
        {
            "org": "v0",
            "github_owned_allowed": True,
            "verified_allowed": True,
            "patterns_allowed": ["a"],
        },
        None,
        "PUT",
        "/orgs/v0/actions/permissions/selected-actions",
        {},
        {
            "github_owned_allowed": True,
            "verified_allowed": True,
            "patterns_allowed": ["a"],
        },
        {"ok": True},
    ),
    (
        "github.get_self_hosted_runners_permissions_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/permissions/self-hosted-runners",
        {},
        None,
        {"self_hosted_runners_permissions.id": 1},
    ),
    (
        "github.set_self_hosted_runners_permissions_for_org",
        {"org": "v0", "enabled_repositories": "all"},
        None,
        "PUT",
        "/orgs/v0/actions/permissions/self-hosted-runners",
        {},
        {"enabled_repositories": "all"},
        {"ok": True},
    ),
    (
        "github.list_selected_repositories_self_hosted_runners_for_org",
        {"org": "v0", "per_page": 5, "page": 2},
        {
            "total_count": 1,
            "repositories": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/actions/permissions/self-hosted-runners/repositories",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "repositories.0.id": 1},
    ),
    (
        "github.set_selected_repositories_self_hosted_runners_for_org",
        {"org": "v0", "selected_repository_ids": [7]},
        None,
        "PUT",
        "/orgs/v0/actions/permissions/self-hosted-runners/repositories",
        {},
        {"selected_repository_ids": [7]},
        {"ok": True},
    ),
    (
        "github.enable_selected_repository_self_hosted_runners_for_org",
        {"org": "v0", "repository_id": 11},
        None,
        "PUT",
        "/orgs/v0/actions/permissions/self-hosted-runners/repositories/11",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.disable_selected_repository_self_hosted_runners_for_org",
        {"org": "v0", "repository_id": 11},
        None,
        "DELETE",
        "/orgs/v0/actions/permissions/self-hosted-runners/repositories/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_actions_default_workflow_permissions_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/permissions/workflow",
        {},
        None,
        {"actions_default_workflow_permissions.id": 1},
    ),
    (
        "github.set_actions_default_workflow_permissions_for_org",
        {
            "org": "v0",
            "default_workflow_permissions": "read",
            "can_approve_pull_request_reviews": True,
        },
        None,
        "PUT",
        "/orgs/v0/actions/permissions/workflow",
        {},
        {
            "default_workflow_permissions": "read",
            "can_approve_pull_request_reviews": True,
        },
        {"ok": True},
    ),
    (
        "github.get_org_actions_policies",
        {"org": "v0", "per_page": 5, "page": 2, "has_parents": True},
        {"total_count": 1, "policies": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/actions/policies",
        {"per_page": 5, "page": 2, "has_parents": "true"},
        None,
        {"total_count": 1, "policies.0.id": 1},
    ),
    (
        "github.create_org_actions_policy",
        {
            "org": "v0",
            "name": "v1",
            "enforcement": "disabled",
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/actions/policies",
        {},
        {
            "name": "v1",
            "enforcement": "disabled",
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"org_actions_policy.id": 1},
    ),
    (
        "github.get_org_actions_policy",
        {"org": "v0", "policy_id": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/policies/11",
        {},
        None,
        {"org_actions_policy.id": 1},
    ),
    (
        "github.update_org_actions_policy",
        {
            "org": "v0",
            "policy_id": 11,
            "name": "v2",
            "enforcement": "disabled",
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/actions/policies/11",
        {},
        {
            "name": "v2",
            "enforcement": "disabled",
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"org_actions_policy.id": 1},
    ),
    (
        "github.delete_org_actions_policy",
        {"org": "v0", "policy_id": 11},
        None,
        "DELETE",
        "/orgs/v0/actions/policies/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_self_hosted_runner_groups_for_org",
        {"org": "v0", "per_page": 5, "page": 2, "visible_to_repository": "v3"},
        {
            "total_count": 1,
            "runner_groups": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/actions/runner-groups",
        {"per_page": 5, "page": 2, "visible_to_repository": "v3"},
        None,
        {"total_count": 1, "runner_groups.0.id": 1},
    ),
    (
        "github.create_self_hosted_runner_group_for_org",
        {
            "org": "v0",
            "name": "v1",
            "visibility": "selected",
            "selected_repository_ids": [7],
            "runners": [7],
            "allows_public_repositories": True,
            "restricted_to_workflows": True,
            "selected_workflows": ["a"],
            "network_configuration_id": "v8",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/actions/runner-groups",
        {},
        {
            "name": "v1",
            "visibility": "selected",
            "selected_repository_ids": [7],
            "runners": [7],
            "allows_public_repositories": True,
            "restricted_to_workflows": True,
            "selected_workflows": ["a"],
            "network_configuration_id": "v8",
        },
        {"self_hosted_runner_group.id": 1},
    ),
    (
        "github.get_self_hosted_runner_group_for_org",
        {"org": "v0", "runner_group_id": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/runner-groups/11",
        {},
        None,
        {"self_hosted_runner_group.id": 1},
    ),
    (
        "github.update_self_hosted_runner_group_for_org",
        {
            "org": "v0",
            "runner_group_id": 11,
            "name": "v2",
            "visibility": "selected",
            "allows_public_repositories": True,
            "restricted_to_workflows": True,
            "selected_workflows": ["a"],
            "network_configuration_id": "v7",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0/actions/runner-groups/11",
        {},
        {
            "name": "v2",
            "visibility": "selected",
            "allows_public_repositories": True,
            "restricted_to_workflows": True,
            "selected_workflows": ["a"],
            "network_configuration_id": "v7",
        },
        {"self_hosted_runner_group.id": 1},
    ),
    (
        "github.delete_self_hosted_runner_group_from_org",
        {"org": "v0", "runner_group_id": 11},
        None,
        "DELETE",
        "/orgs/v0/actions/runner-groups/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_github_hosted_runners_in_group_for_org",
        {"org": "v0", "runner_group_id": 11, "per_page": 5, "page": 2},
        {"total_count": 1, "runners": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/actions/runner-groups/11/hosted-runners",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "runners.0.id": 1},
    ),
    (
        "github.list_repo_access_to_self_hosted_runner_group_in_org",
        {"org": "v0", "runner_group_id": 11, "page": 2, "per_page": 5},
        {
            "total_count": 1,
            "repositories": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/actions/runner-groups/11/repositories",
        {"page": 2, "per_page": 5},
        None,
        {"total_count": 1, "repositories.0.id": 1},
    ),
    (
        "github.set_repo_access_to_self_hosted_runner_group_in_org",
        {"org": "v0", "runner_group_id": 11, "selected_repository_ids": [7]},
        None,
        "PUT",
        "/orgs/v0/actions/runner-groups/11/repositories",
        {},
        {"selected_repository_ids": [7]},
        {"ok": True},
    ),
    (
        "github.add_repo_access_to_self_hosted_runner_group_in_org",
        {"org": "v0", "runner_group_id": 11, "repository_id": 12},
        None,
        "PUT",
        "/orgs/v0/actions/runner-groups/11/repositories/12",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.remove_repo_access_to_self_hosted_runner_group_in_org",
        {"org": "v0", "runner_group_id": 11, "repository_id": 12},
        None,
        "DELETE",
        "/orgs/v0/actions/runner-groups/11/repositories/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_self_hosted_runners_in_group_for_org",
        {"org": "v0", "runner_group_id": 11, "per_page": 5, "page": 2},
        {"total_count": 1, "runners": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/actions/runner-groups/11/runners",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "runners.0.id": 1},
    ),
    (
        "github.set_self_hosted_runners_in_group_for_org",
        {"org": "v0", "runner_group_id": 11, "runners": [7]},
        None,
        "PUT",
        "/orgs/v0/actions/runner-groups/11/runners",
        {},
        {"runners": [7]},
        {"ok": True},
    ),
    (
        "github.add_self_hosted_runner_to_group_for_org",
        {"org": "v0", "runner_group_id": 11, "runner_id": 12},
        None,
        "PUT",
        "/orgs/v0/actions/runner-groups/11/runners/12",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.remove_self_hosted_runner_from_group_for_org",
        {"org": "v0", "runner_group_id": 11, "runner_id": 12},
        None,
        "DELETE",
        "/orgs/v0/actions/runner-groups/11/runners/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_self_hosted_runners_for_org",
        {"org": "v0", "name": "v1", "per_page": 5, "page": 2},
        {"total_count": 1, "runners": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/actions/runners",
        {"name": "v1", "per_page": 5, "page": 2},
        None,
        {"total_count": 1, "runners.0.id": 1},
    ),
    (
        "github.get_runner_version_deprecation_for_org",
        {"org": "v0", "version": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/runners/deprecations/v1",
        {},
        None,
        {"runner_version_deprecation.id": 1},
    ),
    (
        "github.list_runner_applications_for_org",
        {"org": "v0"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/actions/runners/downloads",
        {},
        None,
        {"runner_applications.0.id": 1},
    ),
    (
        "github.get_self_hosted_runner_for_org",
        {"org": "v0", "runner_id": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/runners/11",
        {},
        None,
        {"self_hosted_runner.id": 1},
    ),
    (
        "github.delete_self_hosted_runner_from_org",
        {"org": "v0", "runner_id": 11},
        None,
        "DELETE",
        "/orgs/v0/actions/runners/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_labels_for_self_hosted_runner_for_org",
        {"org": "v0", "runner_id": 11},
        {"total_count": 1, "labels": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/actions/runners/11/labels",
        {},
        None,
        {"total_count": 1, "labels.0.id": 1},
    ),
    (
        "github.add_custom_labels_to_self_hosted_runner_for_org",
        {"org": "v0", "runner_id": 11, "labels": ["a"]},
        {"total_count": 1, "labels": [{"id": 1, "url": "https://api.github.com/x"}]},
        "POST",
        "/orgs/v0/actions/runners/11/labels",
        {},
        {"labels": ["a"]},
        {"total_count": 1, "labels.0.id": 1},
    ),
    (
        "github.set_custom_labels_for_self_hosted_runner_for_org",
        {"org": "v0", "runner_id": 11, "labels": ["a"]},
        {"total_count": 1, "labels": [{"id": 1, "url": "https://api.github.com/x"}]},
        "PUT",
        "/orgs/v0/actions/runners/11/labels",
        {},
        {"labels": ["a"]},
        {"total_count": 1, "labels.0.id": 1},
    ),
    (
        "github.remove_all_custom_labels_from_self_hosted_runner_for_org",
        {"org": "v0", "runner_id": 11},
        {"total_count": 1, "labels": [{"id": 1, "url": "https://api.github.com/x"}]},
        "DELETE",
        "/orgs/v0/actions/runners/11/labels",
        {},
        None,
        {"total_count": 1, "labels.0.id": 1},
    ),
    (
        "github.remove_custom_label_from_self_hosted_runner_for_org",
        {"org": "v0", "runner_id": 11, "name": "v2"},
        {"total_count": 1, "labels": [{"id": 1, "url": "https://api.github.com/x"}]},
        "DELETE",
        "/orgs/v0/actions/runners/11/labels/v2",
        {},
        None,
        {"total_count": 1, "labels.0.id": 1},
    ),
    (
        "github.list_org_secrets",
        {"org": "v0", "per_page": 5, "page": 2},
        {"total_count": 1, "secrets": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/actions/secrets",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "secrets.0.id": 1},
    ),
    (
        "github.get_org_public_key",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/secrets/public-key",
        {},
        None,
        {"org_public_key.id": 1},
    ),
    (
        "github.get_org_secret",
        {"org": "v0", "secret_name": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/secrets/v1",
        {},
        None,
        {"org_secret.id": 1},
    ),
    (
        "github.put_org_secret",
        {
            "org": "v0",
            "secret_name": "v1",
            "encrypted_value": "v2",
            "key_id": "v3",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/actions/secrets/v1",
        {},
        {
            "encrypted_value": "v2",
            "key_id": "v3",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        {"org_secret.id": 1},
    ),
    (
        "github.delete_org_secret",
        {"org": "v0", "secret_name": "v1"},
        None,
        "DELETE",
        "/orgs/v0/actions/secrets/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_selected_repos_for_org_secret",
        {"org": "v0", "secret_name": "v1", "page": 2, "per_page": 5},
        {
            "total_count": 1,
            "repositories": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/actions/secrets/v1/repositories",
        {"page": 2, "per_page": 5},
        None,
        {"total_count": 1, "repositories.0.id": 1},
    ),
    (
        "github.set_selected_repos_for_org_secret",
        {"org": "v0", "secret_name": "v1", "selected_repository_ids": [7]},
        None,
        "PUT",
        "/orgs/v0/actions/secrets/v1/repositories",
        {},
        {"selected_repository_ids": [7]},
        {"ok": True},
    ),
    (
        "github.add_selected_repo_to_org_secret",
        {"org": "v0", "secret_name": "v1", "repository_id": 12},
        None,
        "PUT",
        "/orgs/v0/actions/secrets/v1/repositories/12",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.remove_selected_repo_from_org_secret",
        {"org": "v0", "secret_name": "v1", "repository_id": 12},
        None,
        "DELETE",
        "/orgs/v0/actions/secrets/v1/repositories/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_variables",
        {"org": "v0", "per_page": 5, "page": 2},
        {"total_count": 1, "variables": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/actions/variables",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "variables.0.id": 1},
    ),
    (
        "github.create_org_variable",
        {
            "org": "v0",
            "name": "v1",
            "value": "v2",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/actions/variables",
        {},
        {
            "name": "v1",
            "value": "v2",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        {"org_variable.id": 1},
    ),
    (
        "github.get_org_variable",
        {"org": "v0", "name": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/actions/variables/v1",
        {},
        None,
        {"org_variable.id": 1},
    ),
    (
        "github.update_org_variable",
        {
            "org": "v0",
            "name": "v1",
            "new_name": "v2",
            "value": "v3",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        None,
        "PATCH",
        "/orgs/v0/actions/variables/v1",
        {},
        {
            "name": "v2",
            "value": "v3",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        {"ok": True},
    ),
    (
        "github.delete_org_variable",
        {"org": "v0", "name": "v1"},
        None,
        "DELETE",
        "/orgs/v0/actions/variables/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_selected_repos_for_org_variable",
        {"org": "v0", "name": "v1", "page": 2, "per_page": 5},
        {
            "total_count": 1,
            "repositories": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/actions/variables/v1/repositories",
        {"page": 2, "per_page": 5},
        None,
        {"total_count": 1, "repositories.0.id": 1},
    ),
    (
        "github.set_selected_repos_for_org_variable",
        {"org": "v0", "name": "v1", "selected_repository_ids": [7]},
        None,
        "PUT",
        "/orgs/v0/actions/variables/v1/repositories",
        {},
        {"selected_repository_ids": [7]},
        {"ok": True},
    ),
    (
        "github.add_selected_repo_to_org_variable",
        {"org": "v0", "name": "v1", "repository_id": 12},
        None,
        "PUT",
        "/orgs/v0/actions/variables/v1/repositories/12",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.remove_selected_repo_from_org_variable",
        {"org": "v0", "name": "v1", "repository_id": 12},
        None,
        "DELETE",
        "/orgs/v0/actions/variables/v1/repositories/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_actions_cache_retention_limit_for_repo",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/cache/retention-limit",
        {},
        None,
        {"actions_cache_retention_limit.id": 1},
    ),
    (
        "github.set_actions_cache_retention_limit_for_repo",
        {**OR, "max_cache_retention_days": 12},
        None,
        "PUT",
        f"{R}/actions/cache/retention-limit",
        {},
        {"max_cache_retention_days": 12},
        {"ok": True},
    ),
    (
        "github.get_actions_cache_storage_limit_for_repo",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/cache/storage-limit",
        {},
        None,
        {"actions_cache_storage_limit.id": 1},
    ),
    (
        "github.set_actions_cache_storage_limit_for_repo",
        {**OR, "max_cache_size_gb": 12},
        None,
        "PUT",
        f"{R}/actions/cache/storage-limit",
        {},
        {"max_cache_size_gb": 12},
        {"ok": True},
    ),
    (
        "github.list_concurrency_groups_for_repo",
        {**OR, "per_page": 5, "after": "v3"},
        {
            "total_count": 1,
            "concurrency_groups": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        f"{R}/actions/concurrency_groups",
        {"per_page": 5, "after": "v3"},
        None,
        {"total_count": 1, "concurrency_groups.0.id": 1},
    ),
    (
        "github.get_concurrency_group_for_repo",
        {**OR, "concurrency_group_name": "v2", "ahead_of_run": 13, "ahead_of_job": 14},
        {
            "total_count": 1,
            "group_members": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        f"{R}/actions/concurrency_groups/v2",
        {"ahead_of_run": 13, "ahead_of_job": 14},
        None,
        {"total_count": 1, "group_members.0.id": 1},
    ),
    (
        "github.get_custom_oidc_sub_claim_for_repo",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/oidc/customization/sub",
        {},
        None,
        {"custom_oidc_sub_claim.id": 1},
    ),
    (
        "github.set_custom_oidc_sub_claim_for_repo",
        {
            **OR,
            "use_default": True,
            "include_claim_keys": ["a"],
            "use_immutable_subject": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        f"{R}/actions/oidc/customization/sub",
        {},
        {
            "use_default": True,
            "include_claim_keys": ["a"],
            "use_immutable_subject": True,
        },
        {"custom_oidc_sub_claim.id": 1},
    ),
    (
        "github.list_repo_organization_secrets",
        {**OR, "per_page": 5, "page": 2},
        {"total_count": 1, "secrets": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        f"{R}/actions/organization-secrets",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "secrets.0.id": 1},
    ),
    (
        "github.list_repo_organization_variables",
        {**OR, "per_page": 5, "page": 2},
        {"total_count": 1, "variables": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        f"{R}/actions/organization-variables",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "variables.0.id": 1},
    ),
    (
        "github.get_actions_permissions_for_repo",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/permissions",
        {},
        None,
        {"actions_permissions.id": 1},
    ),
    (
        "github.set_actions_permissions_for_repo",
        {**OR, "enabled": True, "allowed_actions": "all", "sha_pinning_required": True},
        None,
        "PUT",
        f"{R}/actions/permissions",
        {},
        {"enabled": True, "allowed_actions": "all", "sha_pinning_required": True},
        {"ok": True},
    ),
    (
        "github.get_workflow_access_to_for_repo",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/permissions/access",
        {},
        None,
        {"workflow_access_to.id": 1},
    ),
    (
        "github.set_workflow_access_to_for_repo",
        {**OR, "access_level": "none"},
        None,
        "PUT",
        f"{R}/actions/permissions/access",
        {},
        {"access_level": "none"},
        {"ok": True},
    ),
    (
        "github.get_artifact_and_log_retention_settings_for_repo",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/permissions/artifact-and-log-retention",
        {},
        None,
        {"artifact_and_log_retention_settings.id": 1},
    ),
    (
        "github.set_artifact_and_log_retention_settings_for_repo",
        {**OR, "days": 12},
        None,
        "PUT",
        f"{R}/actions/permissions/artifact-and-log-retention",
        {},
        {"days": 12},
        {"ok": True},
    ),
    (
        "github.get_fork_pr_contributor_approval_permissions_for_repo",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/permissions/fork-pr-contributor-approval",
        {},
        None,
        {"fork_pr_contributor_approval_permissions.id": 1},
    ),
    (
        "github.set_fork_pr_contributor_approval_permissions_for_repo",
        {**OR, "approval_policy": "first_time_contributors_new_to_github"},
        None,
        "PUT",
        f"{R}/actions/permissions/fork-pr-contributor-approval",
        {},
        {"approval_policy": "first_time_contributors_new_to_github"},
        {"ok": True},
    ),
    (
        "github.get_private_repo_fork_pr_workflows_settings_for_repo",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/permissions/fork-pr-workflows-private-repos",
        {},
        None,
        {"private_repo_fork_pr_workflows_settings.id": 1},
    ),
    (
        "github.set_private_repo_fork_pr_workflows_settings_for_repo",
        {
            **OR,
            "run_workflows_from_fork_pull_requests": True,
            "send_write_tokens_to_workflows": True,
            "send_secrets_and_variables": True,
            "require_approval_for_fork_pr_workflows": True,
        },
        None,
        "PUT",
        f"{R}/actions/permissions/fork-pr-workflows-private-repos",
        {},
        {
            "run_workflows_from_fork_pull_requests": True,
            "send_write_tokens_to_workflows": True,
            "send_secrets_and_variables": True,
            "require_approval_for_fork_pr_workflows": True,
        },
        {"ok": True},
    ),
    (
        "github.get_allowed_actions_for_repo",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/permissions/selected-actions",
        {},
        None,
        {"allowed_actions.id": 1},
    ),
    (
        "github.set_allowed_actions_for_repo",
        {
            **OR,
            "github_owned_allowed": True,
            "verified_allowed": True,
            "patterns_allowed": ["a"],
        },
        None,
        "PUT",
        f"{R}/actions/permissions/selected-actions",
        {},
        {
            "github_owned_allowed": True,
            "verified_allowed": True,
            "patterns_allowed": ["a"],
        },
        {"ok": True},
    ),
    (
        "github.get_actions_default_workflow_permissions_for_repo",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/permissions/workflow",
        {},
        None,
        {"actions_default_workflow_permissions.id": 1},
    ),
    (
        "github.set_actions_default_workflow_permissions_for_repo",
        {
            **OR,
            "default_workflow_permissions": "read",
            "can_approve_pull_request_reviews": True,
        },
        None,
        "PUT",
        f"{R}/actions/permissions/workflow",
        {},
        {
            "default_workflow_permissions": "read",
            "can_approve_pull_request_reviews": True,
        },
        {"ok": True},
    ),
    (
        "github.get_repo_actions_policies",
        {**OR, "per_page": 5, "page": 2, "has_parents": True},
        {"total_count": 1, "policies": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        f"{R}/actions/policies",
        {"per_page": 5, "page": 2, "has_parents": "true"},
        None,
        {"total_count": 1, "policies.0.id": 1},
    ),
    (
        "github.create_repo_actions_policy",
        {
            **OR,
            "name": "v2",
            "enforcement": "disabled",
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/actions/policies",
        {},
        {
            "name": "v2",
            "enforcement": "disabled",
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"repo_actions_policy.id": 1},
    ),
    (
        "github.get_repo_actions_policy",
        {**OR, "policy_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/policies/12",
        {},
        None,
        {"repo_actions_policy.id": 1},
    ),
    (
        "github.update_repo_actions_policy",
        {
            **OR,
            "policy_id": 12,
            "name": "v3",
            "enforcement": "disabled",
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        f"{R}/actions/policies/12",
        {},
        {
            "name": "v3",
            "enforcement": "disabled",
            "conditions": {"k": "v"},
            "rules": [{"k": "v"}],
        },
        {"repo_actions_policy.id": 1},
    ),
    (
        "github.delete_repo_actions_policy",
        {**OR, "policy_id": 12},
        None,
        "DELETE",
        f"{R}/actions/policies/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_self_hosted_runners_for_repo",
        {**OR, "name": "v2", "per_page": 5, "page": 2},
        {"total_count": 1, "runners": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        f"{R}/actions/runners",
        {"name": "v2", "per_page": 5, "page": 2},
        None,
        {"total_count": 1, "runners.0.id": 1},
    ),
    (
        "github.get_runner_version_deprecation_for_repo",
        {**OR, "version": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/runners/deprecations/v2",
        {},
        None,
        {"runner_version_deprecation.id": 1},
    ),
    (
        "github.list_runner_applications_for_repo",
        OR,
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/actions/runners/downloads",
        {},
        None,
        {"runner_applications.0.id": 1},
    ),
    (
        "github.get_self_hosted_runner_for_repo",
        {**OR, "runner_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/runners/12",
        {},
        None,
        {"self_hosted_runner.id": 1},
    ),
    (
        "github.delete_self_hosted_runner_from_repo",
        {**OR, "runner_id": 12},
        None,
        "DELETE",
        f"{R}/actions/runners/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_labels_for_self_hosted_runner_for_repo",
        {**OR, "runner_id": 12},
        {"total_count": 1, "labels": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        f"{R}/actions/runners/12/labels",
        {},
        None,
        {"total_count": 1, "labels.0.id": 1},
    ),
    (
        "github.add_custom_labels_to_self_hosted_runner_for_repo",
        {**OR, "runner_id": 12, "labels": ["a"]},
        {"total_count": 1, "labels": [{"id": 1, "url": "https://api.github.com/x"}]},
        "POST",
        f"{R}/actions/runners/12/labels",
        {},
        {"labels": ["a"]},
        {"total_count": 1, "labels.0.id": 1},
    ),
    (
        "github.set_custom_labels_for_self_hosted_runner_for_repo",
        {**OR, "runner_id": 12, "labels": ["a"]},
        {"total_count": 1, "labels": [{"id": 1, "url": "https://api.github.com/x"}]},
        "PUT",
        f"{R}/actions/runners/12/labels",
        {},
        {"labels": ["a"]},
        {"total_count": 1, "labels.0.id": 1},
    ),
    (
        "github.remove_all_custom_labels_from_self_hosted_runner_for_repo",
        {**OR, "runner_id": 12},
        {"total_count": 1, "labels": [{"id": 1, "url": "https://api.github.com/x"}]},
        "DELETE",
        f"{R}/actions/runners/12/labels",
        {},
        None,
        {"total_count": 1, "labels.0.id": 1},
    ),
    (
        "github.remove_custom_label_from_self_hosted_runner_for_repo",
        {**OR, "runner_id": 12, "name": "v3"},
        {"total_count": 1, "labels": [{"id": 1, "url": "https://api.github.com/x"}]},
        "DELETE",
        f"{R}/actions/runners/12/labels/v3",
        {},
        None,
        {"total_count": 1, "labels.0.id": 1},
    ),
    (
        "github.list_concurrency_groups_for_workflow_run",
        {**OR, "run_id": 12, "per_page": 5, "before": "v4", "after": "v5"},
        {
            "total_count": 1,
            "concurrency_groups": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        f"{R}/actions/runs/12/concurrency_groups",
        {"per_page": 5, "before": "v4", "after": "v5"},
        None,
        {"total_count": 1, "concurrency_groups.0.id": 1},
    ),
    (
        "github.review_custom_gates_for_run",
        {
            **OR,
            "run_id": 12,
            "environment_name": "v3",
            "comment": "v4",
            "state": "approved",
        },
        None,
        "POST",
        f"{R}/actions/runs/12/deployment_protection_rule",
        {},
        {"environment_name": "v3", "comment": "v4", "state": "approved"},
        {"ok": True},
    ),
    (
        "github.get_workflow_run_usage",
        {**OR, "run_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/runs/12/timing",
        {},
        None,
        {"workflow_run_usage.id": 1},
    ),
    (
        "github.get_workflow_usage",
        {**OR, "workflow_id": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/actions/workflows/v2/timing",
        {},
        None,
        {"workflow_usage.id": 1},
    ),
    (
        "github.list_environment_secrets",
        {**OR, "environment_name": "v2", "per_page": 5, "page": 2},
        {"total_count": 1, "secrets": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        f"{R}/environments/v2/secrets",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "secrets.0.id": 1},
    ),
    (
        "github.get_environment_public_key",
        {**OR, "environment_name": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/environments/v2/secrets/public-key",
        {},
        None,
        {"environment_public_key.id": 1},
    ),
    (
        "github.get_environment_secret",
        {**OR, "environment_name": "v2", "secret_name": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/environments/v2/secrets/v3",
        {},
        None,
        {"environment_secret.id": 1},
    ),
    (
        "github.put_environment_secret",
        {
            **OR,
            "environment_name": "v2",
            "secret_name": "v3",
            "encrypted_value": "v4",
            "key_id": "v5",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        f"{R}/environments/v2/secrets/v3",
        {},
        {"encrypted_value": "v4", "key_id": "v5"},
        {"environment_secret.id": 1},
    ),
    (
        "github.delete_environment_secret",
        {**OR, "environment_name": "v2", "secret_name": "v3"},
        None,
        "DELETE",
        f"{R}/environments/v2/secrets/v3",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_environment_variables",
        {**OR, "environment_name": "v2", "per_page": 5, "page": 2},
        {"total_count": 1, "variables": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        f"{R}/environments/v2/variables",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "variables.0.id": 1},
    ),
    (
        "github.create_environment_variable",
        {**OR, "environment_name": "v2", "name": "v3", "value": "v4"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/environments/v2/variables",
        {},
        {"name": "v3", "value": "v4"},
        {"environment_variable.id": 1},
    ),
    (
        "github.get_environment_variable",
        {**OR, "environment_name": "v2", "name": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/environments/v2/variables/v3",
        {},
        None,
        {"environment_variable.id": 1},
    ),
    (
        "github.update_environment_variable",
        {**OR, "environment_name": "v2", "name": "v3", "new_name": "v4", "value": "v5"},
        None,
        "PATCH",
        f"{R}/environments/v2/variables/v3",
        {},
        {"name": "v4", "value": "v5"},
        {"ok": True},
    ),
    (
        "github.delete_environment_variable",
        {**OR, "environment_name": "v2", "name": "v3"},
        None,
        "DELETE",
        f"{R}/environments/v2/variables/v3",
        {},
        None,
        {"deleted": True},
    ),
    # Orgs and teams: settings, members, roles, hooks, billing
    (
        "github.list_all_orgs",
        {"since": 10, "per_page": 5},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/organizations",
        {"since": 10, "per_page": 5},
        None,
        {"all_orgs.0.id": 1},
    ),
    (
        "github.get_org_ai_credit_usage",
        {
            "org": "v0",
            "year": 11,
            "month": 12,
            "day": 13,
            "user": "v4",
            "model": "v5",
            "product": "v6",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/organizations/v0/settings/billing/ai_credit/usage",
        {
            "year": 11,
            "month": 12,
            "day": 13,
            "user": "v4",
            "model": "v5",
            "product": "v6",
        },
        None,
        {"org_ai_credit_usage.id": 1},
    ),
    (
        "github.list_org_budgets",
        {"org": "v0", "page": 2, "per_page": 5, "scope": "enterprise", "user": "v4"},
        {"total_count": 1, "budgets": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/organizations/v0/settings/billing/budgets",
        {"page": 2, "per_page": 5, "scope": "enterprise", "user": "v4"},
        None,
        {"total_count": 1, "budgets.0.id": 1},
    ),
    (
        "github.create_org_budget",
        {
            "org": "v0",
            "budget_amount": 11,
            "prevent_further_usage": True,
            "budget_alerting": {"k": "v"},
            "budget_scope": "organization",
            "budget_entity_name": "v5",
            "budget_type": "BundlePricing",
            "budget_product_sku": "v7",
            "user": "v8",
            "expires_at": "v9",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/organizations/v0/settings/billing/budgets",
        {},
        {
            "budget_amount": 11,
            "prevent_further_usage": True,
            "budget_alerting": {"k": "v"},
            "budget_scope": "organization",
            "budget_entity_name": "v5",
            "budget_type": "BundlePricing",
            "budget_product_sku": "v7",
            "user": "v8",
            "expires_at": "v9",
        },
        {"org_budget.id": 1},
    ),
    (
        "github.get_org_budget",
        {"org": "v0", "budget_id": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/organizations/v0/settings/billing/budgets/v1",
        {},
        None,
        {"org_budget.id": 1},
    ),
    (
        "github.update_org_budget",
        {
            "org": "v0",
            "budget_id": "v1",
            "budget_amount": 12,
            "prevent_further_usage": True,
            "budget_alerting": {"k": "v"},
            "expires_at": "v5",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/organizations/v0/settings/billing/budgets/v1",
        {},
        {
            "budget_amount": 12,
            "prevent_further_usage": True,
            "budget_alerting": {"k": "v"},
            "expires_at": "v5",
        },
        {"org_budget.id": 1},
    ),
    (
        "github.delete_org_budget",
        {"org": "v0", "budget_id": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "DELETE",
        "/organizations/v0/settings/billing/budgets/v1",
        {},
        None,
        {"org_budget.id": 1},
    ),
    (
        "github.get_org_premium_request_usage",
        {
            "org": "v0",
            "year": 11,
            "month": 12,
            "day": 13,
            "user": "v4",
            "model": "v5",
            "product": "v6",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/organizations/v0/settings/billing/premium_request/usage",
        {
            "year": 11,
            "month": 12,
            "day": 13,
            "user": "v4",
            "model": "v5",
            "product": "v6",
        },
        None,
        {"org_premium_request_usage.id": 1},
    ),
    (
        "github.get_org_billing_usage",
        {"org": "v0", "year": 11, "month": 12, "day": 13},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/organizations/v0/settings/billing/usage",
        {"year": 11, "month": 12, "day": 13},
        None,
        {"org_billing_usage.id": 1},
    ),
    (
        "github.get_org_billing_usage_summary",
        {
            "org": "v0",
            "year": 11,
            "month": 12,
            "day": 13,
            "repository": "v4",
            "product": "v5",
            "sku": "v6",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/organizations/v0/settings/billing/usage/summary",
        {
            "year": 11,
            "month": 12,
            "day": 13,
            "repository": "v4",
            "product": "v5",
            "sku": "v6",
        },
        None,
        {"org_billing_usage_summary.id": 1},
    ),
    (
        "github.update_org",
        {
            "org": "v0",
            "billing_email": "v1",
            "company": "v2",
            "email": "v3",
            "twitter_username": "v4",
            "location": "v5",
            "name": "v6",
            "description": "v7",
            "has_organization_projects": True,
            "has_repository_projects": True,
            "default_repository_permission": "read",
            "members_can_create_repositories": True,
            "members_can_create_internal_repositories": True,
            "members_can_create_private_repositories": True,
            "members_can_create_public_repositories": True,
            "members_allowed_repository_creation_type": "all",
            "members_can_create_pages": True,
            "members_can_create_public_pages": True,
            "members_can_create_private_pages": True,
            "members_can_fork_private_repositories": True,
            "web_commit_signoff_required": True,
            "blog": "v21",
            "secret_scanning_push_protection_custom_link_enabled": True,
            "secret_scanning_push_protection_custom_link": "v23",
            "deploy_keys_enabled_for_repositories": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0",
        {},
        {
            "billing_email": "v1",
            "company": "v2",
            "email": "v3",
            "twitter_username": "v4",
            "location": "v5",
            "name": "v6",
            "description": "v7",
            "has_organization_projects": True,
            "has_repository_projects": True,
            "default_repository_permission": "read",
            "members_can_create_repositories": True,
            "members_can_create_internal_repositories": True,
            "members_can_create_private_repositories": True,
            "members_can_create_public_repositories": True,
            "members_allowed_repository_creation_type": "all",
            "members_can_create_pages": True,
            "members_can_create_public_pages": True,
            "members_can_create_private_pages": True,
            "members_can_fork_private_repositories": True,
            "web_commit_signoff_required": True,
            "blog": "v21",
            "secret_scanning_push_protection_custom_link_enabled": True,
            "secret_scanning_push_protection_custom_link": "v23",
            "deploy_keys_enabled_for_repositories": True,
        },
        {"org.id": 1},
    ),
    (
        "github.delete_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "DELETE",
        "/orgs/v0",
        {},
        None,
        {"org.id": 1},
    ),
    (
        "github.create_artifact_deployment_record",
        {
            "org": "v0",
            "name": "v1",
            "digest": "v2",
            "version": "v3",
            "status": "deployed",
            "logical_environment": "v5",
            "physical_environment": "v6",
            "cluster": "v7",
            "deployment_name": "v8",
            "tags": {"k": "v"},
            "runtime_risks": ["critical-resource"],
            "github_repository": "v11",
            "return_records": True,
        },
        {
            "total_count": 1,
            "deployment_records": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "POST",
        "/orgs/v0/artifacts/metadata/deployment-record",
        {},
        {
            "name": "v1",
            "digest": "v2",
            "version": "v3",
            "status": "deployed",
            "logical_environment": "v5",
            "physical_environment": "v6",
            "cluster": "v7",
            "deployment_name": "v8",
            "tags": {"k": "v"},
            "runtime_risks": ["critical-resource"],
            "github_repository": "v11",
            "return_records": True,
        },
        {"total_count": 1, "deployment_records.0.id": 1},
    ),
    (
        "github.set_cluster_deployment_records",
        {
            "org": "v0",
            "cluster": "v1",
            "logical_environment": "v2",
            "physical_environment": "v3",
            "deployments": [{"k": "v"}],
            "partial_success": True,
            "return_records": True,
        },
        {
            "total_count": 1,
            "deployment_records": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "POST",
        "/orgs/v0/artifacts/metadata/deployment-record/cluster/v1",
        {},
        {
            "logical_environment": "v2",
            "physical_environment": "v3",
            "deployments": [{"k": "v"}],
            "partial_success": True,
            "return_records": True,
        },
        {"total_count": 1, "deployment_records.0.id": 1},
    ),
    (
        "github.create_cluster_deployment_records_job",
        {
            "org": "v0",
            "cluster": "v1",
            "logical_environment": "v2",
            "physical_environment": "v3",
            "deployments": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/artifacts/metadata/deployment-record/cluster/v1/jobs",
        {},
        {
            "logical_environment": "v2",
            "physical_environment": "v3",
            "deployments": [{"k": "v"}],
        },
        {"cluster_deployment_records_job.id": 1},
    ),
    (
        "github.get_cluster_deployment_records_job",
        {"org": "v0", "cluster": "v1", "job_id": 12},
        {"total_count": 1, "errors": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/artifacts/metadata/deployment-record/cluster/v1/jobs/12",
        {},
        None,
        {"total_count": 1, "errors.0.id": 1},
    ),
    (
        "github.create_artifact_storage_record",
        {
            "org": "v0",
            "name": "v1",
            "digest": "v2",
            "version": "v3",
            "artifact_url": "v4",
            "path": "v5",
            "registry_url": "v6",
            "repository": "v7",
            "status": "active",
            "github_repository": "v9",
            "return_records": True,
        },
        {
            "total_count": 1,
            "storage_records": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "POST",
        "/orgs/v0/artifacts/metadata/storage-record",
        {},
        {
            "name": "v1",
            "digest": "v2",
            "version": "v3",
            "artifact_url": "v4",
            "path": "v5",
            "registry_url": "v6",
            "repository": "v7",
            "status": "active",
            "github_repository": "v9",
            "return_records": True,
        },
        {"total_count": 1, "storage_records.0.id": 1},
    ),
    (
        "github.list_artifact_deployment_records",
        {"org": "v0", "subject_digest": "sha256:abc"},
        {
            "total_count": 1,
            "deployment_records": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/artifacts/sha256%3Aabc/metadata/deployment-records",
        {},
        None,
        {"total_count": 1, "deployment_records.0.id": 1},
    ),
    (
        "github.list_artifact_storage_records",
        {"org": "v0", "subject_digest": "sha256:abc"},
        {
            "total_count": 1,
            "storage_records": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/artifacts/sha256%3Aabc/metadata/storage-records",
        {},
        None,
        {"total_count": 1, "storage_records.0.id": 1},
    ),
    (
        "github.list_org_attestations_bulk",
        {
            "org": "v0",
            "per_page": 5,
            "before": "v2",
            "after": "v3",
            "subject_digests": ["a"],
            "predicate_type": "v5",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/attestations/bulk-list",
        {"per_page": 5, "before": "v2", "after": "v3"},
        {"subject_digests": ["a"], "predicate_type": "v5"},
        {"org_attestations_bulk.id": 1},
    ),
    (
        "github.delete_org_attestations_bulk",
        {"org": "v0", "subject_digests": ["a"], "attestation_ids": [7]},
        None,
        "POST",
        "/orgs/v0/attestations/delete-request",
        {},
        {"subject_digests": ["a"], "attestation_ids": [7]},
        {"ok": True},
    ),
    (
        "github.delete_org_attestations_by_digest",
        {"org": "v0", "subject_digest": "sha256:abc"},
        None,
        "DELETE",
        "/orgs/v0/attestations/digest/sha256%3Aabc",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_attestation_repos",
        {
            "org": "v0",
            "per_page": 5,
            "before": "v2",
            "after": "v3",
            "predicate_type": "v4",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/attestations/repositories",
        {"per_page": 5, "before": "v2", "after": "v3", "predicate_type": "v4"},
        None,
        {"org_attestation_repos.0.id": 1},
    ),
    (
        "github.delete_org_attestation",
        {"org": "v0", "attestation_id": 11},
        None,
        "DELETE",
        "/orgs/v0/attestations/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_attestations",
        {
            "org": "v0",
            "subject_digest": "sha256:abc",
            "per_page": 5,
            "before": "v3",
            "after": "v4",
            "predicate_type": "v5",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/attestations/sha256%3Aabc",
        {"per_page": 5, "before": "v3", "after": "v4", "predicate_type": "v5"},
        None,
        {"org_attestations.id": 1},
    ),
    (
        "github.list_org_blocked_users",
        {"org": "v0", "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/blocks",
        {"per_page": 5, "page": 2},
        None,
        {"org_blocked_users.0.id": 1},
    ),
    (
        "github.block_org_user",
        {"org": "v0", "username": "v1"},
        None,
        "PUT",
        "/orgs/v0/blocks/v1",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.unblock_org_user",
        {"org": "v0", "username": "v1"},
        None,
        "DELETE",
        "/orgs/v0/blocks/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_failed_invitations",
        {"org": "v0", "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/failed_invitations",
        {"per_page": 5, "page": 2},
        None,
        {"org_failed_invitations.0.id": 1},
    ),
    (
        "github.list_org_webhooks",
        {"org": "v0", "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/hooks",
        {"per_page": 5, "page": 2},
        None,
        {"org_webhooks.0.id": 1},
    ),
    (
        "github.create_org_webhook",
        {
            "org": "v0",
            "name": "v1",
            "config": {"k": "v"},
            "events": ["a"],
            "active": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/hooks",
        {},
        {"name": "v1", "config": {"k": "v"}, "events": ["a"], "active": True},
        {"org_webhook.id": 1},
    ),
    (
        "github.get_org_webhook",
        {"org": "v0", "hook_id": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/hooks/11",
        {},
        None,
        {"org_webhook.id": 1},
    ),
    (
        "github.update_org_webhook",
        {
            "org": "v0",
            "hook_id": 11,
            "config": {"k": "v"},
            "events": ["a"],
            "active": True,
            "name": "v5",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0/hooks/11",
        {},
        {"config": {"k": "v"}, "events": ["a"], "active": True, "name": "v5"},
        {"org_webhook.id": 1},
    ),
    (
        "github.delete_org_webhook",
        {"org": "v0", "hook_id": 11},
        None,
        "DELETE",
        "/orgs/v0/hooks/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_org_webhook_config",
        {"org": "v0", "hook_id": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/hooks/11/config",
        {},
        None,
        {"org_webhook_config.id": 1},
    ),
    (
        "github.update_org_webhook_config",
        {
            "org": "v0",
            "hook_id": 11,
            "url": "v2",
            "content_type": "v3",
            "secret": "v4",
            "insecure_ssl": "v5",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0/hooks/11/config",
        {},
        {"url": "v2", "content_type": "v3", "secret": "v4", "insecure_ssl": "v5"},
        {"org_webhook_config.id": 1},
    ),
    (
        "github.list_org_webhook_deliveries",
        {
            "org": "v0",
            "hook_id": 11,
            "per_page": 5,
            "cursor": "v3",
            "status": "success",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/hooks/11/deliveries",
        {"per_page": 5, "cursor": "v3", "status": "success"},
        None,
        {"org_webhook_deliveries.0.id": 1},
    ),
    (
        "github.get_org_webhook_delivery",
        {"org": "v0", "hook_id": 11, "delivery_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/hooks/11/deliveries/12",
        {},
        None,
        {"org_webhook_delivery.id": 1},
    ),
    (
        "github.redeliver_org_webhook_delivery",
        {"org": "v0", "hook_id": 11, "delivery_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/hooks/11/deliveries/12/attempts",
        {},
        None,
        {"org_webhook_delivery.id": 1},
    ),
    (
        "github.ping_org_webhook",
        {"org": "v0", "hook_id": 11},
        None,
        "POST",
        "/orgs/v0/hooks/11/pings",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.get_route_stats_by_actor",
        {
            "org": "v0",
            "actor_type": "installation",
            "actor_id": 12,
            "min_timestamp": "v3",
            "max_timestamp": "v4",
            "page": 2,
            "per_page": 5,
            "direction": "asc",
            "sort": ["last_rate_limited_timestamp"],
            "api_route_substring": "v9",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/insights/api/route-stats/installation/12",
        {
            "min_timestamp": "v3",
            "max_timestamp": "v4",
            "page": 2,
            "per_page": 5,
            "direction": "asc",
            "sort": "last_rate_limited_timestamp",
            "api_route_substring": "v9",
        },
        None,
        {"route_stats_by_actor.0.id": 1},
    ),
    (
        "github.get_subject_stats",
        {
            "org": "v0",
            "min_timestamp": "v1",
            "max_timestamp": "v2",
            "page": 2,
            "per_page": 5,
            "direction": "asc",
            "sort": ["last_rate_limited_timestamp"],
            "subject_name_substring": "v7",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/insights/api/subject-stats",
        {
            "min_timestamp": "v1",
            "max_timestamp": "v2",
            "page": 2,
            "per_page": 5,
            "direction": "asc",
            "sort": "last_rate_limited_timestamp",
            "subject_name_substring": "v7",
        },
        None,
        {"subject_stats.0.id": 1},
    ),
    (
        "github.get_summary_stats",
        {"org": "v0", "min_timestamp": "v1", "max_timestamp": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/insights/api/summary-stats",
        {"min_timestamp": "v1", "max_timestamp": "v2"},
        None,
        {"summary_stats.id": 1},
    ),
    (
        "github.get_summary_stats_by_user",
        {"org": "v0", "user_id": 11, "min_timestamp": "v2", "max_timestamp": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/insights/api/summary-stats/users/11",
        {"min_timestamp": "v2", "max_timestamp": "v3"},
        None,
        {"summary_stats_by_user.id": 1},
    ),
    (
        "github.get_summary_stats_by_actor",
        {
            "org": "v0",
            "actor_type": "installation",
            "actor_id": 12,
            "min_timestamp": "v3",
            "max_timestamp": "v4",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/insights/api/summary-stats/installation/12",
        {"min_timestamp": "v3", "max_timestamp": "v4"},
        None,
        {"summary_stats_by_actor.id": 1},
    ),
    (
        "github.get_time_stats",
        {
            "org": "v0",
            "min_timestamp": "v1",
            "max_timestamp": "v2",
            "timestamp_increment": "v3",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/insights/api/time-stats",
        {"min_timestamp": "v1", "max_timestamp": "v2", "timestamp_increment": "v3"},
        None,
        {"time_stats.0.id": 1},
    ),
    (
        "github.get_time_stats_by_user",
        {
            "org": "v0",
            "user_id": 11,
            "min_timestamp": "v2",
            "max_timestamp": "v3",
            "timestamp_increment": "v4",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/insights/api/time-stats/users/11",
        {"min_timestamp": "v2", "max_timestamp": "v3", "timestamp_increment": "v4"},
        None,
        {"time_stats_by_user.0.id": 1},
    ),
    (
        "github.get_time_stats_by_actor",
        {
            "org": "v0",
            "actor_type": "installation",
            "actor_id": 12,
            "min_timestamp": "v3",
            "max_timestamp": "v4",
            "timestamp_increment": "v5",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/insights/api/time-stats/installation/12",
        {"min_timestamp": "v3", "max_timestamp": "v4", "timestamp_increment": "v5"},
        None,
        {"time_stats_by_actor.0.id": 1},
    ),
    (
        "github.get_user_stats",
        {
            "org": "v0",
            "user_id": 11,
            "min_timestamp": "v2",
            "max_timestamp": "v3",
            "page": 2,
            "per_page": 5,
            "direction": "asc",
            "sort": ["last_rate_limited_timestamp"],
            "actor_name_substring": "v8",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/insights/api/user-stats/11",
        {
            "min_timestamp": "v2",
            "max_timestamp": "v3",
            "page": 2,
            "per_page": 5,
            "direction": "asc",
            "sort": "last_rate_limited_timestamp",
            "actor_name_substring": "v8",
        },
        None,
        {"user_stats.0.id": 1},
    ),
    (
        "github.list_org_app_installations",
        {"org": "v0", "per_page": 5, "page": 2},
        {
            "total_count": 1,
            "installations": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/installations",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "installations.0.id": 1},
    ),
    (
        "github.get_org_interaction_limit",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/interaction-limits",
        {},
        None,
        {"org_interaction_limit.id": 1},
    ),
    (
        "github.set_org_interaction_limit",
        {"org": "v0", "limit": "existing_users", "expiry": "one_day"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/interaction-limits",
        {},
        {"limit": "existing_users", "expiry": "one_day"},
        {"org_interaction_limit.id": 1},
    ),
    (
        "github.remove_org_interaction_limit",
        {"org": "v0"},
        None,
        "DELETE",
        "/orgs/v0/interaction-limits",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_pull_request_creation_cap_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/interaction-limits/pulls/creation-cap",
        {},
        None,
        {"pull_request_creation_cap.id": 1},
    ),
    (
        "github.update_pull_request_creation_cap_for_org",
        {
            "org": "v0",
            "enabled": True,
            "max_open_pull_requests": 12,
            "include_drafts": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0/interaction-limits/pulls/creation-cap",
        {},
        {"enabled": True, "max_open_pull_requests": 12, "include_drafts": True},
        {"pull_request_creation_cap.id": 1},
    ),
    (
        "github.list_org_invitations",
        {
            "org": "v0",
            "per_page": 5,
            "page": 2,
            "role": "all",
            "invitation_source": "all",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/invitations",
        {"per_page": 5, "page": 2, "role": "all", "invitation_source": "all"},
        None,
        {"org_invitations.0.id": 1},
    ),
    (
        "github.create_org_invitation",
        {
            "org": "v0",
            "invitee_id": 11,
            "email": "v2",
            "role": "admin",
            "team_ids": [7],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/invitations",
        {},
        {"invitee_id": 11, "email": "v2", "role": "admin", "team_ids": [7]},
        {"org_invitation.id": 1},
    ),
    (
        "github.cancel_org_invitation",
        {"org": "v0", "invitation_id": 11},
        None,
        "DELETE",
        "/orgs/v0/invitations/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_invitation_teams",
        {"org": "v0", "invitation_id": 11, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/invitations/11/teams",
        {"per_page": 5, "page": 2},
        None,
        {"org_invitation_teams.0.id": 1},
    ),
    (
        "github.list_org_issue_fields",
        {"org": "v0"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/issue-fields",
        {},
        None,
        {"org_issue_fields.0.id": 1},
    ),
    (
        "github.create_org_issue_field",
        {
            "org": "v0",
            "name": "v1",
            "description": "v2",
            "data_type": "text",
            "visibility": "organization_members_only",
            "options": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/issue-fields",
        {},
        {
            "name": "v1",
            "description": "v2",
            "data_type": "text",
            "visibility": "organization_members_only",
            "options": [{"k": "v"}],
        },
        {"org_issue_field.id": 1},
    ),
    (
        "github.update_org_issue_field",
        {
            "org": "v0",
            "issue_field_id": 11,
            "name": "v2",
            "description": "v3",
            "visibility": "organization_members_only",
            "options": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0/issue-fields/11",
        {},
        {
            "name": "v2",
            "description": "v3",
            "visibility": "organization_members_only",
            "options": [{"k": "v"}],
        },
        {"org_issue_field.id": 1},
    ),
    (
        "github.delete_org_issue_field",
        {"org": "v0", "issue_field_id": 11},
        None,
        "DELETE",
        "/orgs/v0/issue-fields/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_issue_types",
        {"org": "v0"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/issue-types",
        {},
        None,
        {"org_issue_types.0.id": 1},
    ),
    (
        "github.create_org_issue_type",
        {
            "org": "v0",
            "name": "v1",
            "is_enabled": True,
            "description": "v3",
            "color": "gray",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/issue-types",
        {},
        {"name": "v1", "is_enabled": True, "description": "v3", "color": "gray"},
        {"org_issue_type.id": 1},
    ),
    (
        "github.update_org_issue_type",
        {
            "org": "v0",
            "issue_type_id": 11,
            "name": "v2",
            "is_enabled": True,
            "description": "v4",
            "color": "gray",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/issue-types/11",
        {},
        {"name": "v2", "is_enabled": True, "description": "v4", "color": "gray"},
        {"org_issue_type.id": 1},
    ),
    (
        "github.delete_org_issue_type",
        {"org": "v0", "issue_type_id": 11},
        None,
        "DELETE",
        "/orgs/v0/issue-types/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.remove_org_member",
        {"org": "v0", "username": "v1"},
        None,
        "DELETE",
        "/orgs/v0/members/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_org_membership",
        {"org": "v0", "username": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/memberships/v1",
        {},
        None,
        {"org_membership.id": 1},
    ),
    (
        "github.set_org_membership",
        {"org": "v0", "username": "v1", "role": "admin"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/memberships/v1",
        {},
        {"role": "admin"},
        {"org_membership.id": 1},
    ),
    (
        "github.remove_org_membership",
        {"org": "v0", "username": "v1"},
        None,
        "DELETE",
        "/orgs/v0/memberships/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_migrations",
        {"org": "v0", "per_page": 5, "page": 2, "exclude": ["repositories"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/migrations",
        {"per_page": 5, "page": 2, "exclude": "repositories"},
        None,
        {"org_migrations.0.id": 1},
    ),
    (
        "github.start_org_migration",
        {
            "org": "v0",
            "repositories": ["a"],
            "lock_repositories": True,
            "exclude_metadata": True,
            "exclude_git_data": True,
            "exclude_attachments": True,
            "exclude_releases": True,
            "exclude_owner_projects": True,
            "org_metadata_only": True,
            "exclude": ["repositories"],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/migrations",
        {},
        {
            "repositories": ["a"],
            "lock_repositories": True,
            "exclude_metadata": True,
            "exclude_git_data": True,
            "exclude_attachments": True,
            "exclude_releases": True,
            "exclude_owner_projects": True,
            "org_metadata_only": True,
            "exclude": ["repositories"],
        },
        {"org_migration.id": 1},
    ),
    (
        "github.get_org_migration",
        {"org": "v0", "migration_id": 11, "exclude": ["repositories"]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/migrations/11",
        {"exclude": "repositories"},
        None,
        {"org_migration.id": 1},
    ),
    (
        "github.delete_org_migration_archive",
        {"org": "v0", "migration_id": 11},
        None,
        "DELETE",
        "/orgs/v0/migrations/11/archive",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.unlock_org_migration_repo",
        {"org": "v0", "migration_id": 11, "repo_name": "v2"},
        None,
        "DELETE",
        "/orgs/v0/migrations/11/repos/v2/lock",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_migration_repos",
        {"org": "v0", "migration_id": 11, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/migrations/11/repositories",
        {"per_page": 5, "page": 2},
        None,
        {"org_migration_repos.0.id": 1},
    ),
    (
        "github.list_org_roles",
        {"org": "v0"},
        {"total_count": 1, "roles": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/organization-roles",
        {},
        None,
        {"total_count": 1, "roles.0.id": 1},
    ),
    (
        "github.revoke_all_org_roles_team",
        {"org": "v0", "team_slug": "v1"},
        None,
        "DELETE",
        "/orgs/v0/organization-roles/teams/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.assign_team_to_org_role",
        {"org": "v0", "team_slug": "v1", "role_id": 12},
        None,
        "PUT",
        "/orgs/v0/organization-roles/teams/v1/12",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.revoke_org_role_team",
        {"org": "v0", "team_slug": "v1", "role_id": 12},
        None,
        "DELETE",
        "/orgs/v0/organization-roles/teams/v1/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.revoke_all_org_roles_user",
        {"org": "v0", "username": "v1"},
        None,
        "DELETE",
        "/orgs/v0/organization-roles/users/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.assign_user_to_org_role",
        {"org": "v0", "username": "v1", "role_id": 12},
        None,
        "PUT",
        "/orgs/v0/organization-roles/users/v1/12",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.revoke_org_role_user",
        {"org": "v0", "username": "v1", "role_id": 12},
        None,
        "DELETE",
        "/orgs/v0/organization-roles/users/v1/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_org_role",
        {"org": "v0", "role_id": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/organization-roles/11",
        {},
        None,
        {"org_role.id": 1},
    ),
    (
        "github.list_org_role_teams",
        {"org": "v0", "role_id": 11, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/organization-roles/11/teams",
        {"per_page": 5, "page": 2},
        None,
        {"org_role_teams.0.id": 1},
    ),
    (
        "github.list_org_role_users",
        {"org": "v0", "role_id": 11, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/organization-roles/11/users",
        {"per_page": 5, "page": 2},
        None,
        {"org_role_users.0.id": 1},
    ),
    (
        "github.list_org_outside_collaborators",
        {"org": "v0", "filter": "2fa_disabled", "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/outside_collaborators",
        {"filter": "2fa_disabled", "per_page": 5, "page": 2},
        None,
        {"org_outside_collaborators.0.id": 1},
    ),
    (
        "github.convert_org_member_to_outside_collaborator",
        {"org": "v0", "username": "v1", "async": True},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/outside_collaborators/v1",
        {},
        {"async": True},
        {"org_member_to_outside_collaborator.id": 1},
    ),
    (
        "github.remove_org_outside_collaborator",
        {"org": "v0", "username": "v1"},
        None,
        "DELETE",
        "/orgs/v0/outside_collaborators/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_private_registries",
        {"org": "v0", "per_page": 5, "page": 2},
        {
            "total_count": 1,
            "configurations": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/private-registries",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "configurations.0.id": 1},
    ),
    (
        "github.create_org_private_registry",
        {
            "org": "v0",
            "registry_type": "maven_repository",
            "url": "v2",
            "username": "v3",
            "replaces_base": True,
            "encrypted_value": "v5",
            "key_id": "v6",
            "visibility": "all",
            "selected_repository_ids": [7],
            "auth_type": "token",
            "tenant_id": "v10",
            "client_id": "v11",
            "aws_region": "v12",
            "account_id": "v13",
            "role_name": "v14",
            "domain": "v15",
            "domain_owner": "v16",
            "jfrog_oidc_provider_name": "v17",
            "audience": "v18",
            "identity_mapping_name": "v19",
            "namespace": "v20",
            "service_slug": "v21",
            "api_host": "v22",
            "workload_identity_provider": "v23",
            "service_account": "v24",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/private-registries",
        {},
        {
            "registry_type": "maven_repository",
            "url": "v2",
            "username": "v3",
            "replaces_base": True,
            "encrypted_value": "v5",
            "key_id": "v6",
            "visibility": "all",
            "selected_repository_ids": [7],
            "auth_type": "token",
            "tenant_id": "v10",
            "client_id": "v11",
            "aws_region": "v12",
            "account_id": "v13",
            "role_name": "v14",
            "domain": "v15",
            "domain_owner": "v16",
            "jfrog_oidc_provider_name": "v17",
            "audience": "v18",
            "identity_mapping_name": "v19",
            "namespace": "v20",
            "service_slug": "v21",
            "api_host": "v22",
            "workload_identity_provider": "v23",
            "service_account": "v24",
        },
        {"org_private_registry.id": 1},
    ),
    (
        "github.get_private_registry_org_public_key",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/private-registries/public-key",
        {},
        None,
        {"private_registry_org_public_key.id": 1},
    ),
    (
        "github.get_org_private_registry",
        {"org": "v0", "secret_name": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/private-registries/v1",
        {},
        None,
        {"org_private_registry.id": 1},
    ),
    (
        "github.update_org_private_registry",
        {
            "org": "v0",
            "secret_name": "v1",
            "registry_type": "maven_repository",
            "url": "v3",
            "username": "v4",
            "replaces_base": True,
            "encrypted_value": "v6",
            "key_id": "v7",
            "visibility": "all",
            "selected_repository_ids": [7],
            "auth_type": "token",
            "tenant_id": "v11",
            "client_id": "v12",
            "aws_region": "v13",
            "account_id": "v14",
            "role_name": "v15",
            "domain": "v16",
            "domain_owner": "v17",
            "jfrog_oidc_provider_name": "v18",
            "audience": "v19",
            "identity_mapping_name": "v20",
            "namespace": "v21",
            "service_slug": "v22",
            "api_host": "v23",
            "workload_identity_provider": "v24",
            "service_account": "v25",
        },
        None,
        "PATCH",
        "/orgs/v0/private-registries/v1",
        {},
        {
            "registry_type": "maven_repository",
            "url": "v3",
            "username": "v4",
            "replaces_base": True,
            "encrypted_value": "v6",
            "key_id": "v7",
            "visibility": "all",
            "selected_repository_ids": [7],
            "auth_type": "token",
            "tenant_id": "v11",
            "client_id": "v12",
            "aws_region": "v13",
            "account_id": "v14",
            "role_name": "v15",
            "domain": "v16",
            "domain_owner": "v17",
            "jfrog_oidc_provider_name": "v18",
            "audience": "v19",
            "identity_mapping_name": "v20",
            "namespace": "v21",
            "service_slug": "v22",
            "api_host": "v23",
            "workload_identity_provider": "v24",
            "service_account": "v25",
        },
        {"ok": True},
    ),
    (
        "github.delete_org_private_registry",
        {"org": "v0", "secret_name": "v1"},
        None,
        "DELETE",
        "/orgs/v0/private-registries/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_external_property_installations",
        {"org": "v0"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/properties/installations",
        {},
        None,
        {"org_external_property_installations.0.id": 1},
    ),
    (
        "github.register_org_external_property_installation",
        {"org": "v0", "installation_id": 11, "display_name": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/properties/installations",
        {},
        {"installation_id": 11, "display_name": "v2"},
        {"org_external_property_installation.id": 1},
    ),
    (
        "github.put_org_external_property_values",
        {"org": "v0", "repository_names": ["a"], "properties": [{"k": "v"}]},
        None,
        "PATCH",
        "/orgs/v0/properties/installations/values",
        {},
        {"repository_names": ["a"], "properties": [{"k": "v"}]},
        {"ok": True},
    ),
    (
        "github.put_org_external_property_value",
        {"org": "v0", "property_name": "v1", "repository_values": [{"k": "v"}]},
        None,
        "PATCH",
        "/orgs/v0/properties/installations/values/v1",
        {},
        {"repository_values": [{"k": "v"}]},
        {"ok": True},
    ),
    (
        "github.delete_org_external_property_values",
        {"org": "v0", "property_name": "v1"},
        None,
        "DELETE",
        "/orgs/v0/properties/installations/values/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_custom_properties",
        {"org": "v0"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/properties/schema",
        {},
        None,
        {"org_custom_properties.0.id": 1},
    ),
    (
        "github.put_org_custom_properties",
        {"org": "v0", "properties": [{"k": "v"}]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "PATCH",
        "/orgs/v0/properties/schema",
        {},
        {"properties": [{"k": "v"}]},
        {"org_custom_properties.0.id": 1},
    ),
    (
        "github.get_org_custom_property",
        {"org": "v0", "custom_property_name": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/properties/schema/v1",
        {},
        None,
        {"org_custom_property.id": 1},
    ),
    (
        "github.put_org_custom_property",
        {
            "org": "v0",
            "custom_property_name": "v1",
            "value_type": "string",
            "required": True,
            "default_value": "v4",
            "description": "v5",
            "allowed_values": ["a"],
            "values_editable_by": "org_actors",
            "require_explicit_values": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/properties/schema/v1",
        {},
        {
            "value_type": "string",
            "required": True,
            "default_value": "v4",
            "description": "v5",
            "allowed_values": ["a"],
            "values_editable_by": "org_actors",
            "require_explicit_values": True,
        },
        {"org_custom_property.id": 1},
    ),
    (
        "github.delete_org_custom_property",
        {"org": "v0", "custom_property_name": "v1"},
        None,
        "DELETE",
        "/orgs/v0/properties/schema/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_custom_property_values",
        {"org": "v0", "per_page": 5, "page": 2, "repository_query": "v3"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/properties/values",
        {"per_page": 5, "page": 2, "repository_query": "v3"},
        None,
        {"org_custom_property_values.0.id": 1},
    ),
    (
        "github.put_org_custom_property_values",
        {"org": "v0", "repository_names": ["a"], "properties": [{"k": "v"}]},
        None,
        "PATCH",
        "/orgs/v0/properties/values",
        {},
        {"repository_names": ["a"], "properties": [{"k": "v"}]},
        {"ok": True},
    ),
    (
        "github.list_org_public_members",
        {"org": "v0", "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/public_members",
        {"per_page": 5, "page": 2},
        None,
        {"org_public_members.0.id": 1},
    ),
    (
        "github.publicize_my_org_membership",
        {"org": "v0", "username": "v1"},
        None,
        "PUT",
        "/orgs/v0/public_members/v1",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.conceal_my_org_membership",
        {"org": "v0", "username": "v1"},
        None,
        "DELETE",
        "/orgs/v0/public_members/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_org_ruleset_history",
        {"org": "v0", "ruleset_id": 11, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/rulesets/11/history",
        {"per_page": 5, "page": 2},
        None,
        {"org_ruleset_history.0.id": 1},
    ),
    (
        "github.get_org_ruleset_version",
        {"org": "v0", "ruleset_id": 11, "version_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/rulesets/11/history/12",
        {},
        None,
        {"org_ruleset_version.id": 1},
    ),
    (
        "github.get_org_immutable_releases_settings",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/settings/immutable-releases",
        {},
        None,
        {"org_immutable_releases_settings.id": 1},
    ),
    (
        "github.set_org_immutable_releases_settings",
        {"org": "v0", "enforced_repositories": "all", "selected_repository_ids": [7]},
        None,
        "PUT",
        "/orgs/v0/settings/immutable-releases",
        {},
        {"enforced_repositories": "all", "selected_repository_ids": [7]},
        {"ok": True},
    ),
    (
        "github.list_org_immutable_releases_repos",
        {"org": "v0", "page": 2, "per_page": 5},
        {
            "total_count": 1,
            "repositories": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/settings/immutable-releases/repositories",
        {"page": 2, "per_page": 5},
        None,
        {"total_count": 1, "repositories.0.id": 1},
    ),
    (
        "github.set_org_immutable_releases_repos",
        {"org": "v0", "selected_repository_ids": [7]},
        None,
        "PUT",
        "/orgs/v0/settings/immutable-releases/repositories",
        {},
        {"selected_repository_ids": [7]},
        {"ok": True},
    ),
    (
        "github.enable_org_immutable_releases_repo",
        {"org": "v0", "repository_id": 11},
        None,
        "PUT",
        "/orgs/v0/settings/immutable-releases/repositories/11",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.disable_org_immutable_releases_repo",
        {"org": "v0", "repository_id": 11},
        None,
        "DELETE",
        "/orgs/v0/settings/immutable-releases/repositories/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_network_configurations_for_org",
        {"org": "v0", "per_page": 5, "page": 2},
        {
            "total_count": 1,
            "network_configurations": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/settings/network-configurations",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "network_configurations.0.id": 1},
    ),
    (
        "github.create_network_configuration_for_org",
        {
            "org": "v0",
            "name": "v1",
            "compute_service": "none",
            "network_settings_ids": ["a"],
            "failover_network_settings_ids": ["a"],
            "failover_network_enabled": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/settings/network-configurations",
        {},
        {
            "name": "v1",
            "compute_service": "none",
            "network_settings_ids": ["a"],
            "failover_network_settings_ids": ["a"],
            "failover_network_enabled": True,
        },
        {"network_configuration.id": 1},
    ),
    (
        "github.get_network_configuration_for_org",
        {"org": "v0", "network_configuration_id": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/settings/network-configurations/v1",
        {},
        None,
        {"network_configuration.id": 1},
    ),
    (
        "github.update_network_configuration_for_org",
        {
            "org": "v0",
            "network_configuration_id": "v1",
            "name": "v2",
            "compute_service": "none",
            "network_settings_ids": ["a"],
            "failover_network_settings_ids": ["a"],
            "failover_network_enabled": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0/settings/network-configurations/v1",
        {},
        {
            "name": "v2",
            "compute_service": "none",
            "network_settings_ids": ["a"],
            "failover_network_settings_ids": ["a"],
            "failover_network_enabled": True,
        },
        {"network_configuration.id": 1},
    ),
    (
        "github.delete_network_configuration_from_org",
        {"org": "v0", "network_configuration_id": "v1"},
        None,
        "DELETE",
        "/orgs/v0/settings/network-configurations/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_network_settings_for_org",
        {"org": "v0", "network_settings_id": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/settings/network-settings/v1",
        {},
        None,
        {"network_settings.id": 1},
    ),
    (
        "github.create_team",
        {
            "org": "v0",
            "name": "v1",
            "description": "v2",
            "maintainers": ["a"],
            "repo_names": ["a"],
            "privacy": "secret",
            "notification_setting": "notifications_enabled",
            "permission": "pull",
            "parent_team_id": 18,
            "parent_team_slug": "v9",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/teams",
        {},
        {
            "name": "v1",
            "description": "v2",
            "maintainers": ["a"],
            "repo_names": ["a"],
            "privacy": "secret",
            "notification_setting": "notifications_enabled",
            "permission": "pull",
            "parent_team_id": 18,
            "parent_team_slug": "v9",
        },
        {"team.id": 1},
    ),
    (
        "github.update_team",
        {
            "org": "v0",
            "team_slug": "v1",
            "name": "v2",
            "description": "v3",
            "privacy": "secret",
            "notification_setting": "notifications_enabled",
            "permission": "pull",
            "parent_team_id": 17,
            "parent_team_slug": "v8",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0/teams/v1",
        {},
        {
            "name": "v2",
            "description": "v3",
            "privacy": "secret",
            "notification_setting": "notifications_enabled",
            "permission": "pull",
            "parent_team_id": 17,
            "parent_team_slug": "v8",
        },
        {"team.id": 1},
    ),
    (
        "github.delete_team",
        {"org": "v0", "team_slug": "v1"},
        None,
        "DELETE",
        "/orgs/v0/teams/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_team_invitations",
        {"org": "v0", "team_slug": "v1", "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/teams/v1/invitations",
        {"per_page": 5, "page": 2},
        None,
        {"team_invitations.0.id": 1},
    ),
    (
        "github.get_team_membership",
        {"org": "v0", "team_slug": "v1", "username": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/teams/v1/memberships/v2",
        {},
        None,
        {"team_membership.id": 1},
    ),
    (
        "github.set_team_membership",
        {"org": "v0", "team_slug": "v1", "username": "v2", "role": "member"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/teams/v1/memberships/v2",
        {},
        {"role": "member"},
        {"team_membership.id": 1},
    ),
    (
        "github.remove_team_membership",
        {"org": "v0", "team_slug": "v1", "username": "v2"},
        None,
        "DELETE",
        "/orgs/v0/teams/v1/memberships/v2",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.check_team_repo_permission",
        {**OR, "org": "v0", "team_slug": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/teams/v1/repos/o/r",
        {},
        None,
        {"team_repo_permission.id": 1},
    ),
    (
        "github.set_team_repo_permission",
        {**OR, "org": "v0", "team_slug": "v1", "permission": "v4"},
        None,
        "PUT",
        "/orgs/v0/teams/v1/repos/o/r",
        {},
        {"permission": "v4"},
        {"ok": True},
    ),
    (
        "github.remove_team_repo",
        {**OR, "org": "v0", "team_slug": "v1"},
        None,
        "DELETE",
        "/orgs/v0/teams/v1/repos/o/r",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_child_teams",
        {"org": "v0", "team_slug": "v1", "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/teams/v1/teams",
        {"per_page": 5, "page": 2},
        None,
        {"child_teams.0.id": 1},
    ),
    (
        "github.get_repo_interaction_limit",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/interaction-limits",
        {},
        None,
        {"repo_interaction_limit.id": 1},
    ),
    (
        "github.set_repo_interaction_limit",
        {**OR, "limit": "existing_users", "expiry": "one_day"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        f"{R}/interaction-limits",
        {},
        {"limit": "existing_users", "expiry": "one_day"},
        {"repo_interaction_limit.id": 1},
    ),
    (
        "github.remove_repo_interaction_limit",
        OR,
        None,
        "DELETE",
        f"{R}/interaction-limits",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_pull_request_bypass_list_for_repo",
        OR,
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/interaction-limits/pulls/bypass-list",
        {},
        None,
        {"pull_request_bypass_list.0.id": 1},
    ),
    (
        "github.set_pull_request_bypass_list_for_repo",
        {**OR, "users": ["a"]},
        None,
        "PUT",
        f"{R}/interaction-limits/pulls/bypass-list",
        {},
        {"users": ["a"]},
        {"ok": True},
    ),
    (
        "github.remove_pull_request_bypass_list_for_repo",
        {**OR, "users": ["a"]},
        None,
        "DELETE",
        f"{R}/interaction-limits/pulls/bypass-list",
        {},
        {"users": ["a"]},
        {"deleted": True},
    ),
    (
        "github.get_pull_request_creation_cap_for_repo",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/interaction-limits/pulls/creation-cap",
        {},
        None,
        {"pull_request_creation_cap.id": 1},
    ),
    (
        "github.update_pull_request_creation_cap_for_repo",
        {**OR, "enabled": True, "max_open_pull_requests": 13, "include_drafts": True},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/interaction-limits/pulls/creation-cap",
        {},
        {"enabled": True, "max_open_pull_requests": 13, "include_drafts": True},
        {"pull_request_creation_cap.id": 1},
    ),
    (
        "github.get_my_interaction_limit",
        {},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/user/interaction-limits",
        {},
        None,
        {"interaction_limit.id": 1},
    ),
    (
        "github.set_my_interaction_limit",
        {"limit": "existing_users", "expiry": "one_day"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/user/interaction-limits",
        {},
        {"limit": "existing_users", "expiry": "one_day"},
        {"interaction_limit.id": 1},
    ),
    (
        "github.remove_my_interaction_limit",
        {},
        None,
        "DELETE",
        "/user/interaction-limits",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.update_my_org_membership",
        {"org": "v0", "state": "active"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/user/memberships/orgs/v0",
        {},
        {"state": "active"},
        {"org_membership.id": 1},
    ),
    (
        "github.list_my_migrations",
        {"per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/user/migrations",
        {"per_page": 5, "page": 2},
        None,
        {"migrations.0.id": 1},
    ),
    (
        "github.start_my_migration",
        {
            "lock_repositories": True,
            "exclude_metadata": True,
            "exclude_git_data": True,
            "exclude_attachments": True,
            "exclude_releases": True,
            "exclude_owner_projects": True,
            "org_metadata_only": True,
            "exclude": ["repositories"],
            "repositories": ["a"],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/user/migrations",
        {},
        {
            "lock_repositories": True,
            "exclude_metadata": True,
            "exclude_git_data": True,
            "exclude_attachments": True,
            "exclude_releases": True,
            "exclude_owner_projects": True,
            "org_metadata_only": True,
            "exclude": ["repositories"],
            "repositories": ["a"],
        },
        {"migration.id": 1},
    ),
    (
        "github.get_my_migration",
        {"migration_id": 10, "exclude": ["a"]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/user/migrations/10",
        {"exclude": "a"},
        None,
        {"migration.id": 1},
    ),
    (
        "github.delete_my_migration_archive",
        {"migration_id": 10},
        None,
        "DELETE",
        "/user/migrations/10/archive",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.unlock_my_migration_repo",
        {"migration_id": 10, "repo_name": "v1"},
        None,
        "DELETE",
        "/user/migrations/10/repos/v1/lock",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_my_migration_repos",
        {"migration_id": 10, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/user/migrations/10/repositories",
        {"per_page": 5, "page": 2},
        None,
        {"migration_repos.0.id": 1},
    ),
    (
        "github.get_user_ai_credit_usage",
        {
            "username": "v0",
            "year": 11,
            "month": 12,
            "day": 13,
            "model": "v4",
            "product": "v5",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/settings/billing/ai_credit/usage",
        {"year": 11, "month": 12, "day": 13, "model": "v4", "product": "v5"},
        None,
        {"user_ai_credit_usage.id": 1},
    ),
    (
        "github.get_user_premium_request_usage",
        {
            "username": "v0",
            "year": 11,
            "month": 12,
            "day": 13,
            "model": "v4",
            "product": "v5",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/settings/billing/premium_request/usage",
        {"year": 11, "month": 12, "day": 13, "model": "v4", "product": "v5"},
        None,
        {"user_premium_request_usage.id": 1},
    ),
    (
        "github.get_user_billing_usage",
        {"username": "v0", "year": 11, "month": 12, "day": 13},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/settings/billing/usage",
        {"year": 11, "month": 12, "day": 13},
        None,
        {"user_billing_usage.id": 1},
    ),
    (
        "github.get_user_billing_usage_summary",
        {
            "username": "v0",
            "year": 11,
            "month": 12,
            "day": 13,
            "repository": "v4",
            "product": "v5",
            "sku": "v6",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/settings/billing/usage/summary",
        {
            "year": 11,
            "month": 12,
            "day": 13,
            "repository": "v4",
            "product": "v5",
            "sku": "v6",
        },
        None,
        {"user_billing_usage_summary.id": 1},
    ),
    # Security: code scanning, secret scanning, Dependabot, advisories
    (
        "github.list_global_advisories",
        {
            "ghsa_id": "v0",
            "type": "reviewed",
            "cve_id": "v2",
            "ecosystem": "rubygems",
            "severity": "unknown",
            "cwes": "v5",
            "is_withdrawn": True,
            "affects": "v7",
            "published": "v8",
            "updated": "v9",
            "modified": "v10",
            "epss_percentage": "v11",
            "epss_percentile": "v12",
            "before": "v13",
            "after": "v14",
            "direction": "asc",
            "per_page": 5,
            "sort": "updated",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/advisories",
        {
            "ghsa_id": "v0",
            "type": "reviewed",
            "cve_id": "v2",
            "ecosystem": "rubygems",
            "severity": "unknown",
            "cwes": "v5",
            "is_withdrawn": "true",
            "affects": "v7",
            "published": "v8",
            "updated": "v9",
            "modified": "v10",
            "epss_percentage": "v11",
            "epss_percentile": "v12",
            "before": "v13",
            "after": "v14",
            "direction": "asc",
            "per_page": 5,
            "sort": "updated",
        },
        None,
        {"global_advisories.0.id": 1},
    ),
    (
        "github.get_global_advisory",
        {"ghsa_id": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/advisories/v0",
        {},
        None,
        {"global_advisory.id": 1},
    ),
    (
        "github.list_org_campaigns",
        {
            "org": "v0",
            "page": 2,
            "per_page": 5,
            "direction": "asc",
            "state": "open",
            "sort": "created",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/campaigns",
        {
            "page": 2,
            "per_page": 5,
            "direction": "asc",
            "state": "open",
            "sort": "created",
        },
        None,
        {"org_campaigns.0.id": 1},
    ),
    (
        "github.create_org_campaign",
        {
            "org": "v0",
            "name": "v1",
            "description": "v2",
            "managers": ["a"],
            "team_managers": ["a"],
            "ends_at": "v5",
            "contact_link": "v6",
            "code_scanning_alerts": [{"k": "v"}],
            "generate_issues": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/campaigns",
        {},
        {
            "name": "v1",
            "description": "v2",
            "managers": ["a"],
            "team_managers": ["a"],
            "ends_at": "v5",
            "contact_link": "v6",
            "code_scanning_alerts": [{"k": "v"}],
            "generate_issues": True,
        },
        {"org_campaign.id": 1},
    ),
    (
        "github.get_org_campaign",
        {"org": "v0", "campaign_number": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/campaigns/11",
        {},
        None,
        {"org_campaign.id": 1},
    ),
    (
        "github.update_org_campaign",
        {
            "org": "v0",
            "campaign_number": 11,
            "name": "v2",
            "description": "v3",
            "managers": ["a"],
            "team_managers": ["a"],
            "ends_at": "v6",
            "contact_link": "v7",
            "state": "open",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0/campaigns/11",
        {},
        {
            "name": "v2",
            "description": "v3",
            "managers": ["a"],
            "team_managers": ["a"],
            "ends_at": "v6",
            "contact_link": "v7",
            "state": "open",
        },
        {"org_campaign.id": 1},
    ),
    (
        "github.delete_org_campaign",
        {"org": "v0", "campaign_number": 11},
        None,
        "DELETE",
        "/orgs/v0/campaigns/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_org_ai_scan_enablement",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/code-scanning/ai-scan",
        {},
        None,
        {"org_ai_scan_enablement.id": 1},
    ),
    (
        "github.update_org_ai_scan_enablement",
        {"org": "v0", "pr_scan": "enabled"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0/code-scanning/ai-scan",
        {},
        {"pr_scan": "enabled"},
        {"org_ai_scan_enablement.id": 1},
    ),
    (
        "github.list_code_scanning_alerts_for_org",
        {
            "org": "v0",
            "tool_name": "v1",
            "tool_guid": "v2",
            "before": "v3",
            "after": "v4",
            "page": 2,
            "per_page": 5,
            "direction": "asc",
            "state": "open",
            "sort": "created",
            "severity": "critical",
            "assignees": "v11",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/code-scanning/alerts",
        {
            "tool_name": "v1",
            "tool_guid": "v2",
            "before": "v3",
            "after": "v4",
            "page": 2,
            "per_page": 5,
            "direction": "asc",
            "state": "open",
            "sort": "created",
            "severity": "critical",
            "assignees": "v11",
        },
        None,
        {"code_scanning_alerts.0.id": 1},
    ),
    (
        "github.get_code_security_configurations_for_org",
        {
            "org": "v0",
            "target_type": "global",
            "per_page": 5,
            "before": "v3",
            "after": "v4",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/code-security/configurations",
        {"target_type": "global", "per_page": 5, "before": "v3", "after": "v4"},
        None,
        {"code_security_configurations.0.id": 1},
    ),
    (
        "github.create_code_security_configuration",
        {
            "org": "v0",
            "name": "v1",
            "description": "v2",
            "advanced_security": "enabled",
            "code_security": "enabled",
            "dependency_graph": "enabled",
            "dependency_graph_autosubmit_action": "enabled",
            "dependency_graph_autosubmit_action_options": {"k": "v"},
            "dependabot_alerts": "enabled",
            "dependabot_reachability": "enabled",
            "dependabot_security_updates": "enabled",
            "dependabot_delegated_alert_dismissal": "enabled",
            "code_scanning_options": {"k": "v"},
            "code_scanning_default_setup": "enabled",
            "code_scanning_default_setup_options": {"k": "v"},
            "code_scanning_delegated_alert_dismissal": "enabled",
            "secret_protection": "enabled",
            "secret_scanning": "enabled",
            "secret_scanning_push_protection": "enabled",
            "secret_scanning_delegated_bypass": "enabled",
            "secret_scanning_delegated_bypass_options": {"k": "v"},
            "secret_scanning_validity_checks": "enabled",
            "secret_scanning_non_provider_patterns": "enabled",
            "secret_scanning_generic_secrets": "enabled",
            "secret_scanning_generic_secrets_push_protection": "enabled",
            "secret_scanning_delegated_alert_dismissal": "enabled",
            "secret_scanning_extended_metadata": "enabled",
            "private_vulnerability_reporting": "enabled",
            "enforcement": "enforced",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/code-security/configurations",
        {},
        {
            "name": "v1",
            "description": "v2",
            "advanced_security": "enabled",
            "code_security": "enabled",
            "dependency_graph": "enabled",
            "dependency_graph_autosubmit_action": "enabled",
            "dependency_graph_autosubmit_action_options": {"k": "v"},
            "dependabot_alerts": "enabled",
            "dependabot_reachability": "enabled",
            "dependabot_security_updates": "enabled",
            "dependabot_delegated_alert_dismissal": "enabled",
            "code_scanning_options": {"k": "v"},
            "code_scanning_default_setup": "enabled",
            "code_scanning_default_setup_options": {"k": "v"},
            "code_scanning_delegated_alert_dismissal": "enabled",
            "secret_protection": "enabled",
            "secret_scanning": "enabled",
            "secret_scanning_push_protection": "enabled",
            "secret_scanning_delegated_bypass": "enabled",
            "secret_scanning_delegated_bypass_options": {"k": "v"},
            "secret_scanning_validity_checks": "enabled",
            "secret_scanning_non_provider_patterns": "enabled",
            "secret_scanning_generic_secrets": "enabled",
            "secret_scanning_generic_secrets_push_protection": "enabled",
            "secret_scanning_delegated_alert_dismissal": "enabled",
            "secret_scanning_extended_metadata": "enabled",
            "private_vulnerability_reporting": "enabled",
            "enforcement": "enforced",
        },
        {"code_security_configuration.id": 1},
    ),
    (
        "github.get_code_security_default_configurations",
        {"org": "v0"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/code-security/configurations/defaults",
        {},
        None,
        {"code_security_default_configurations.0.id": 1},
    ),
    (
        "github.detach_code_security_configuration",
        {"org": "v0", "selected_repository_ids": [7]},
        None,
        "DELETE",
        "/orgs/v0/code-security/configurations/detach",
        {},
        {"selected_repository_ids": [7]},
        {"deleted": True},
    ),
    (
        "github.get_code_security_configuration",
        {"org": "v0", "configuration_id": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/code-security/configurations/11",
        {},
        None,
        {"code_security_configuration.id": 1},
    ),
    (
        "github.update_code_security_configuration",
        {
            "org": "v0",
            "configuration_id": 11,
            "name": "v2",
            "description": "v3",
            "advanced_security": "enabled",
            "code_security": "enabled",
            "dependency_graph": "enabled",
            "dependency_graph_autosubmit_action": "enabled",
            "dependency_graph_autosubmit_action_options": {"k": "v"},
            "dependabot_alerts": "enabled",
            "dependabot_reachability": "enabled",
            "dependabot_security_updates": "enabled",
            "dependabot_delegated_alert_dismissal": "enabled",
            "code_scanning_default_setup": "enabled",
            "code_scanning_default_setup_options": {"k": "v"},
            "code_scanning_options": {"k": "v"},
            "code_scanning_delegated_alert_dismissal": "enabled",
            "secret_protection": "enabled",
            "secret_scanning": "enabled",
            "secret_scanning_push_protection": "enabled",
            "secret_scanning_delegated_bypass": "enabled",
            "secret_scanning_delegated_bypass_options": {"k": "v"},
            "secret_scanning_validity_checks": "enabled",
            "secret_scanning_non_provider_patterns": "enabled",
            "secret_scanning_generic_secrets": "enabled",
            "secret_scanning_generic_secrets_push_protection": "enabled",
            "secret_scanning_delegated_alert_dismissal": "enabled",
            "secret_scanning_extended_metadata": "enabled",
            "private_vulnerability_reporting": "enabled",
            "enforcement": "enforced",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0/code-security/configurations/11",
        {},
        {
            "name": "v2",
            "description": "v3",
            "advanced_security": "enabled",
            "code_security": "enabled",
            "dependency_graph": "enabled",
            "dependency_graph_autosubmit_action": "enabled",
            "dependency_graph_autosubmit_action_options": {"k": "v"},
            "dependabot_alerts": "enabled",
            "dependabot_reachability": "enabled",
            "dependabot_security_updates": "enabled",
            "dependabot_delegated_alert_dismissal": "enabled",
            "code_scanning_default_setup": "enabled",
            "code_scanning_default_setup_options": {"k": "v"},
            "code_scanning_options": {"k": "v"},
            "code_scanning_delegated_alert_dismissal": "enabled",
            "secret_protection": "enabled",
            "secret_scanning": "enabled",
            "secret_scanning_push_protection": "enabled",
            "secret_scanning_delegated_bypass": "enabled",
            "secret_scanning_delegated_bypass_options": {"k": "v"},
            "secret_scanning_validity_checks": "enabled",
            "secret_scanning_non_provider_patterns": "enabled",
            "secret_scanning_generic_secrets": "enabled",
            "secret_scanning_generic_secrets_push_protection": "enabled",
            "secret_scanning_delegated_alert_dismissal": "enabled",
            "secret_scanning_extended_metadata": "enabled",
            "private_vulnerability_reporting": "enabled",
            "enforcement": "enforced",
        },
        {"code_security_configuration.id": 1},
    ),
    (
        "github.delete_code_security_configuration",
        {"org": "v0", "configuration_id": 11},
        None,
        "DELETE",
        "/orgs/v0/code-security/configurations/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.attach_code_security_configuration",
        {
            "org": "v0",
            "configuration_id": 11,
            "scope": "all",
            "selected_repository_ids": [7],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/code-security/configurations/11/attach",
        {},
        {"scope": "all", "selected_repository_ids": [7]},
        {"code_security_configuration.id": 1},
    ),
    (
        "github.set_code_security_configuration_as_default",
        {"org": "v0", "configuration_id": 11, "default_for_new_repos": "all"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/code-security/configurations/11/defaults",
        {},
        {"default_for_new_repos": "all"},
        {"code_security_configuration_as_default.id": 1},
    ),
    (
        "github.get_code_security_repositories_for_configuration",
        {
            "org": "v0",
            "configuration_id": 11,
            "per_page": 5,
            "before": "v3",
            "after": "v4",
            "status": "v5",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/code-security/configurations/11/repositories",
        {"per_page": 5, "before": "v3", "after": "v4", "status": "v5"},
        None,
        {"code_security_repositories_for_configuration.0.id": 1},
    ),
    (
        "github.list_dependabot_alerts_for_org",
        {
            "org": "v0",
            "classification": "v1",
            "state": "v2",
            "severity": "v3",
            "ecosystem": "v4",
            "package": "v5",
            "epss_percentage": "v6",
            "artifact_registry_url": "v7",
            "artifact_registry": "v8",
            "has": "v9",
            "assignee": "v10",
            "runtime_risk": "v11",
            "scope": "development",
            "relationship": "v13",
            "sort": "created",
            "direction": "asc",
            "before": "v16",
            "after": "v17",
            "per_page": 5,
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/dependabot/alerts",
        {
            "classification": "v1",
            "state": "v2",
            "severity": "v3",
            "ecosystem": "v4",
            "package": "v5",
            "epss_percentage": "v6",
            "artifact_registry_url": "v7",
            "artifact_registry": "v8",
            "has": "v9",
            "assignee": "v10",
            "runtime_risk": "v11",
            "scope": "development",
            "relationship": "v13",
            "sort": "created",
            "direction": "asc",
            "before": "v16",
            "after": "v17",
            "per_page": 5,
        },
        None,
        {"dependabot_alerts.0.id": 1},
    ),
    (
        "github.get_dependabot_repository_access_for_org",
        {"org": "v0", "page": 2, "per_page": 5},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/dependabot/repository-access",
        {"page": 2, "per_page": 5},
        None,
        {"dependabot_repository_access.id": 1},
    ),
    (
        "github.update_dependabot_repository_access_for_org",
        {"org": "v0", "repository_ids_to_add": [7], "repository_ids_to_remove": [7]},
        None,
        "PATCH",
        "/orgs/v0/dependabot/repository-access",
        {},
        {"repository_ids_to_add": [7], "repository_ids_to_remove": [7]},
        {"ok": True},
    ),
    (
        "github.set_dependabot_repository_access_default_level",
        {"org": "v0", "default_level": "public"},
        None,
        "PUT",
        "/orgs/v0/dependabot/repository-access/default-level",
        {},
        {"default_level": "public"},
        {"ok": True},
    ),
    (
        "github.list_dependabot_org_secrets",
        {"org": "v0", "per_page": 5, "page": 2},
        {"total_count": 1, "secrets": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/dependabot/secrets",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "secrets.0.id": 1},
    ),
    (
        "github.get_dependabot_org_public_key",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/dependabot/secrets/public-key",
        {},
        None,
        {"dependabot_org_public_key.id": 1},
    ),
    (
        "github.get_dependabot_org_secret",
        {"org": "v0", "secret_name": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/dependabot/secrets/v1",
        {},
        None,
        {"dependabot_org_secret.id": 1},
    ),
    (
        "github.put_dependabot_org_secret",
        {
            "org": "v0",
            "secret_name": "v1",
            "encrypted_value": "v2",
            "key_id": "v3",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/dependabot/secrets/v1",
        {},
        {
            "encrypted_value": "v2",
            "key_id": "v3",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        {"dependabot_org_secret.id": 1},
    ),
    (
        "github.delete_dependabot_org_secret",
        {"org": "v0", "secret_name": "v1"},
        None,
        "DELETE",
        "/orgs/v0/dependabot/secrets/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_dependabot_selected_repos_for_org_secret",
        {"org": "v0", "secret_name": "v1", "page": 2, "per_page": 5},
        {
            "total_count": 1,
            "repositories": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/dependabot/secrets/v1/repositories",
        {"page": 2, "per_page": 5},
        None,
        {"total_count": 1, "repositories.0.id": 1},
    ),
    (
        "github.set_dependabot_selected_repos_for_org_secret",
        {"org": "v0", "secret_name": "v1", "selected_repository_ids": [7]},
        None,
        "PUT",
        "/orgs/v0/dependabot/secrets/v1/repositories",
        {},
        {"selected_repository_ids": [7]},
        {"ok": True},
    ),
    (
        "github.add_dependabot_selected_repo_to_org_secret",
        {"org": "v0", "secret_name": "v1", "repository_id": 12},
        None,
        "PUT",
        "/orgs/v0/dependabot/secrets/v1/repositories/12",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.remove_dependabot_selected_repo_from_org_secret",
        {"org": "v0", "secret_name": "v1", "repository_id": 12},
        None,
        "DELETE",
        "/orgs/v0/dependabot/secrets/v1/repositories/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_secret_scanning_alerts_for_org",
        {
            "org": "v0",
            "state": "open",
            "secret_type": "v2",
            "exclude_secret_types": "v3",
            "exclude_providers": "v4",
            "providers": "v5",
            "resolution": "v6",
            "assignee": "v7",
            "sort": "created",
            "direction": "asc",
            "page": 2,
            "per_page": 5,
            "before": "v12",
            "after": "v13",
            "validity": "v14",
            "is_publicly_leaked": True,
            "is_multi_repo": True,
            "hide_secret": True,
            "is_bypassed": True,
            "included_metadata": "v19",
            "owner_email_hash": "v20",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/secret-scanning/alerts",
        {
            "state": "open",
            "secret_type": "v2",
            "exclude_secret_types": "v3",
            "exclude_providers": "v4",
            "providers": "v5",
            "resolution": "v6",
            "assignee": "v7",
            "sort": "created",
            "direction": "asc",
            "page": 2,
            "per_page": 5,
            "before": "v12",
            "after": "v13",
            "validity": "v14",
            "is_publicly_leaked": "true",
            "is_multi_repo": "true",
            "hide_secret": "true",
            "is_bypassed": "true",
            "included_metadata": "v19",
            "owner_email_hash": "v20",
        },
        None,
        {"secret_scanning_alerts.0.id": 1},
    ),
    (
        "github.list_org_secret_scanning_patterns",
        {
            "org": "v0",
            "state": "published",
            "push_protection": "enabled",
            "sort": "created",
            "direction": "asc",
            "before": "v5",
            "after": "v6",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/secret-scanning/custom-patterns",
        {
            "state": "published",
            "push_protection": "enabled",
            "sort": "created",
            "direction": "asc",
            "before": "v5",
            "after": "v6",
        },
        None,
        {"org_secret_scanning_patterns.0.id": 1},
    ),
    (
        "github.create_org_secret_scanning_patterns",
        {"org": "v0", "patterns": [{"k": "v"}]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/secret-scanning/custom-patterns",
        {},
        {"patterns": [{"k": "v"}]},
        {"org_secret_scanning_patterns.id": 1},
    ),
    (
        "github.delete_org_secret_scanning_patterns",
        {"org": "v0", "patterns": [{"k": "v"}], "post_delete_action": "delete_alerts"},
        None,
        "DELETE",
        "/orgs/v0/secret-scanning/custom-patterns",
        {},
        {"patterns": [{"k": "v"}], "post_delete_action": "delete_alerts"},
        {"deleted": True},
    ),
    (
        "github.update_org_secret_scanning_pattern",
        {
            "org": "v0",
            "pattern_id": 11,
            "pattern": "v2",
            "start_delimiter": "v3",
            "end_delimiter": "v4",
            "must_match": ["a"],
            "must_not_match": ["a"],
            "custom_pattern_version": "v7",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0/secret-scanning/custom-patterns/11",
        {},
        {
            "pattern": "v2",
            "start_delimiter": "v3",
            "end_delimiter": "v4",
            "must_match": ["a"],
            "must_not_match": ["a"],
            "custom_pattern_version": "v7",
        },
        {"org_secret_scanning_pattern.id": 1},
    ),
    (
        "github.list_org_secret_scanning_pattern_configs",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/secret-scanning/pattern-configurations",
        {},
        None,
        {"org_secret_scanning_pattern_configs.id": 1},
    ),
    (
        "github.update_org_secret_scanning_pattern_configs",
        {
            "org": "v0",
            "pattern_config_version": "v1",
            "provider_pattern_settings": [{"k": "v"}],
            "custom_pattern_settings": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0/secret-scanning/pattern-configurations",
        {},
        {
            "pattern_config_version": "v1",
            "provider_pattern_settings": [{"k": "v"}],
            "custom_pattern_settings": [{"k": "v"}],
        },
        {"org_secret_scanning_pattern_configs.id": 1},
    ),
    (
        "github.list_org_repository_advisories",
        {
            "org": "v0",
            "direction": "asc",
            "sort": "created",
            "before": "v3",
            "after": "v4",
            "per_page": 5,
            "state": "triage",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/security-advisories",
        {
            "direction": "asc",
            "sort": "created",
            "before": "v3",
            "after": "v4",
            "per_page": 5,
            "state": "triage",
        },
        None,
        {"org_repository_advisories.0.id": 1},
    ),
    (
        "github.list_code_quality_findings_for_repo",
        {
            **OR,
            "per_page": 5,
            "direction": "asc",
            "before": "v4",
            "after": "v5",
            "state": "open",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/code-quality/findings",
        {
            "per_page": 5,
            "direction": "asc",
            "before": "v4",
            "after": "v5",
            "state": "open",
        },
        None,
        {"code_quality_findings.0.id": 1},
    ),
    (
        "github.get_code_quality_finding",
        {**OR, "finding_number": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/code-quality/findings/12",
        {},
        None,
        {"code_quality_finding.id": 1},
    ),
    (
        "github.get_code_quality_setup",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/code-quality/setup",
        {},
        None,
        {"code_quality_setup.id": 1},
    ),
    (
        "github.update_code_quality_setup",
        {
            **OR,
            "state": "configured",
            "runner_type": "standard",
            "runner_label": "v4",
            "languages": ["csharp"],
            "ai_findings_option": "disabled",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/code-quality/setup",
        {},
        {
            "state": "configured",
            "runner_type": "standard",
            "runner_label": "v4",
            "languages": ["csharp"],
            "ai_findings_option": "disabled",
        },
        {"code_quality_setup.id": 1},
    ),
    (
        "github.get_repo_ai_scan_enablement",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/code-scanning/ai-scan",
        {},
        None,
        {"repo_ai_scan_enablement.id": 1},
    ),
    (
        "github.update_repo_ai_scan_enablement",
        {**OR, "pr_scan": "enabled"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/code-scanning/ai-scan",
        {},
        {"pr_scan": "enabled"},
        {"repo_ai_scan_enablement.id": 1},
    ),
    (
        "github.list_code_scanning_alerts_for_repo",
        {
            **OR,
            "tool_name": "v2",
            "tool_guid": "v3",
            "page": 2,
            "per_page": 5,
            "ref": "heads/main",
            "pr": 17,
            "direction": "asc",
            "before": "v9",
            "after": "v10",
            "sort": "created",
            "state": "open",
            "severity": "critical",
            "assignees": "v14",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/code-scanning/alerts",
        {
            "tool_name": "v2",
            "tool_guid": "v3",
            "page": 2,
            "per_page": 5,
            "ref": "heads/main",
            "pr": 17,
            "direction": "asc",
            "before": "v9",
            "after": "v10",
            "sort": "created",
            "state": "open",
            "severity": "critical",
            "assignees": "v14",
        },
        None,
        {"code_scanning_alerts.0.id": 1},
    ),
    (
        "github.get_code_scanning_alert",
        {**OR, "alert_number": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/code-scanning/alerts/12",
        {},
        None,
        {"code_scanning_alert.id": 1},
    ),
    (
        "github.update_code_scanning_alert",
        {
            **OR,
            "alert_number": 12,
            "state": "open",
            "dismissed_reason": "false positive",
            "dismissed_comment": "v5",
            "create_request": True,
            "assignees": ["a"],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/code-scanning/alerts/12",
        {},
        {
            "state": "open",
            "dismissed_reason": "false positive",
            "dismissed_comment": "v5",
            "create_request": True,
            "assignees": ["a"],
        },
        {"code_scanning_alert.id": 1},
    ),
    (
        "github.get_code_scanning_autofix",
        {**OR, "alert_number": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/code-scanning/alerts/12/autofix",
        {},
        None,
        {"code_scanning_autofix.id": 1},
    ),
    (
        "github.create_code_scanning_autofix",
        {**OR, "alert_number": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/code-scanning/alerts/12/autofix",
        {},
        None,
        {"code_scanning_autofix.id": 1},
    ),
    (
        "github.commit_code_scanning_autofix",
        {**OR, "alert_number": 12, "target_ref": "v3", "message": "v4"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/code-scanning/alerts/12/autofix/commits",
        {},
        {"target_ref": "v3", "message": "v4"},
        {"code_scanning_autofix.id": 1},
    ),
    (
        "github.list_code_scanning_alert_instances",
        {
            **OR,
            "alert_number": 12,
            "page": 2,
            "per_page": 5,
            "ref": "heads/main",
            "pr": 16,
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/code-scanning/alerts/12/instances",
        {"page": 2, "per_page": 5, "ref": "heads/main", "pr": 16},
        None,
        {"code_scanning_alert_instances.0.id": 1},
    ),
    (
        "github.list_code_scanning_analyses",
        {
            **OR,
            "tool_name": "v2",
            "tool_guid": "v3",
            "page": 2,
            "per_page": 5,
            "pr": 16,
            "ref": "heads/main",
            "sarif_id": "v8",
            "direction": "asc",
            "sort": "created",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/code-scanning/analyses",
        {
            "tool_name": "v2",
            "tool_guid": "v3",
            "page": 2,
            "per_page": 5,
            "pr": 16,
            "ref": "heads/main",
            "sarif_id": "v8",
            "direction": "asc",
            "sort": "created",
        },
        None,
        {"code_scanning_analyses.0.id": 1},
    ),
    (
        "github.get_code_scanning_analysis",
        {**OR, "analysis_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/code-scanning/analyses/12",
        {},
        None,
        {"code_scanning_analysis.id": 1},
    ),
    (
        "github.delete_code_scanning_analysis",
        {**OR, "analysis_id": 12, "confirm_delete": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "DELETE",
        f"{R}/code-scanning/analyses/12",
        {"confirm_delete": "v3"},
        None,
        {"code_scanning_analysis.id": 1},
    ),
    (
        "github.list_codeql_databases",
        OR,
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/code-scanning/codeql/databases",
        {},
        None,
        {"codeql_databases.0.id": 1},
    ),
    (
        "github.get_codeql_database",
        {**OR, "language": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/code-scanning/codeql/databases/v2",
        {},
        None,
        {"codeql_database.id": 1},
    ),
    (
        "github.delete_codeql_database",
        {**OR, "language": "v2"},
        None,
        "DELETE",
        f"{R}/code-scanning/codeql/databases/v2",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.create_variant_analysis",
        {
            **OR,
            "language": "actions",
            "query_pack": "v3",
            "repositories": ["a"],
            "repository_lists": ["a"],
            "repository_owners": ["a"],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/code-scanning/codeql/variant-analyses",
        {},
        {
            "language": "actions",
            "query_pack": "v3",
            "repositories": ["a"],
            "repository_lists": ["a"],
            "repository_owners": ["a"],
        },
        {"variant_analysis.id": 1},
    ),
    (
        "github.get_variant_analysis",
        {**OR, "codeql_variant_analysis_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/code-scanning/codeql/variant-analyses/12",
        {},
        None,
        {"variant_analysis.id": 1},
    ),
    (
        "github.get_variant_analysis_repo_task",
        {**OR, "codeql_variant_analysis_id": 12, "repo_owner": "v3", "repo_name": "v4"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/code-scanning/codeql/variant-analyses/12/repos/v3/v4",
        {},
        None,
        {"variant_analysis_repo_task.id": 1},
    ),
    (
        "github.get_code_scanning_default_setup",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/code-scanning/default-setup",
        {},
        None,
        {"code_scanning_default_setup.id": 1},
    ),
    (
        "github.update_code_scanning_default_setup",
        {
            **OR,
            "state": "configured",
            "runner_type": "standard",
            "runner_label": "v4",
            "query_suite": "default",
            "threat_model": "remote",
            "languages": ["actions"],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/code-scanning/default-setup",
        {},
        {
            "state": "configured",
            "runner_type": "standard",
            "runner_label": "v4",
            "query_suite": "default",
            "threat_model": "remote",
            "languages": ["actions"],
        },
        {"code_scanning_default_setup.id": 1},
    ),
    (
        "github.upload_sarif",
        {
            **OR,
            "commit_sha": "v2",
            "ref": "heads/main",
            "sarif": "v4",
            "checkout_uri": "v5",
            "started_at": "v6",
            "tool_name": "v7",
            "validate": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/code-scanning/sarifs",
        {},
        {
            "commit_sha": "v2",
            "ref": "heads/main",
            "sarif": "v4",
            "checkout_uri": "v5",
            "started_at": "v6",
            "tool_name": "v7",
            "validate": True,
        },
        {"sarif.id": 1},
    ),
    (
        "github.get_sarif_upload",
        {**OR, "sarif_id": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/code-scanning/sarifs/v2",
        {},
        None,
        {"sarif_upload.id": 1},
    ),
    (
        "github.get_code_security_configuration_for_repo",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/code-security-configuration",
        {},
        None,
        {"code_security_configuration.id": 1},
    ),
    (
        "github.list_dependabot_alerts_for_repo",
        {
            **OR,
            "classification": "v2",
            "state": "v3",
            "severity": "v4",
            "ecosystem": "v5",
            "package": "v6",
            "manifest": "v7",
            "epss_percentage": "v8",
            "has": "v9",
            "assignee": "v10",
            "scope": "development",
            "relationship": "v12",
            "sort": "created",
            "direction": "asc",
            "before": "v15",
            "after": "v16",
            "per_page": 5,
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/dependabot/alerts",
        {
            "classification": "v2",
            "state": "v3",
            "severity": "v4",
            "ecosystem": "v5",
            "package": "v6",
            "manifest": "v7",
            "epss_percentage": "v8",
            "has": "v9",
            "assignee": "v10",
            "scope": "development",
            "relationship": "v12",
            "sort": "created",
            "direction": "asc",
            "before": "v15",
            "after": "v16",
            "per_page": 5,
        },
        None,
        {"dependabot_alerts.0.id": 1},
    ),
    (
        "github.get_dependabot_alert",
        {**OR, "alert_number": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/dependabot/alerts/12",
        {},
        None,
        {"dependabot_alert.id": 1},
    ),
    (
        "github.update_dependabot_alert",
        {
            **OR,
            "alert_number": 12,
            "state": "dismissed",
            "dismissed_reason": "fix_started",
            "dismissed_comment": "v5",
            "assignees": ["a"],
            "agent_assignment": {"k": "v"},
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/dependabot/alerts/12",
        {},
        {
            "state": "dismissed",
            "dismissed_reason": "fix_started",
            "dismissed_comment": "v5",
            "assignees": ["a"],
            "agent_assignment": {"k": "v"},
        },
        {"dependabot_alert.id": 1},
    ),
    (
        "github.list_dependabot_repo_secrets",
        {**OR, "per_page": 5, "page": 2},
        {"total_count": 1, "secrets": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        f"{R}/dependabot/secrets",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "secrets.0.id": 1},
    ),
    (
        "github.get_dependabot_repo_public_key",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/dependabot/secrets/public-key",
        {},
        None,
        {"dependabot_repo_public_key.id": 1},
    ),
    (
        "github.get_dependabot_repo_secret",
        {**OR, "secret_name": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/dependabot/secrets/v2",
        {},
        None,
        {"dependabot_repo_secret.id": 1},
    ),
    (
        "github.put_dependabot_repo_secret",
        {**OR, "secret_name": "v2", "encrypted_value": "v3", "key_id": "v4"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        f"{R}/dependabot/secrets/v2",
        {},
        {"encrypted_value": "v3", "key_id": "v4"},
        {"dependabot_repo_secret.id": 1},
    ),
    (
        "github.delete_dependabot_repo_secret",
        {**OR, "secret_name": "v2"},
        None,
        "DELETE",
        f"{R}/dependabot/secrets/v2",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.diff_dependencies",
        {**OR, "basehead": "v2", "name": "v3"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/dependency-graph/compare/v2",
        {"name": "v3"},
        None,
        {"dependencies.0.id": 1},
    ),
    (
        "github.generate_sbom_report",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/dependency-graph/sbom/generate-report",
        {},
        None,
        {"sbom_report.id": 1},
    ),
    (
        "github.create_dependency_snapshot",
        {
            **OR,
            "version": 12,
            "job": {"k": "v"},
            "sha": "v4",
            "ref": "heads/main",
            "detector": {"k": "v"},
            "metadata": {"k": "v"},
            "manifests": {"k": "v"},
            "scanned": "v9",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/dependency-graph/snapshots",
        {},
        {
            "version": 12,
            "job": {"k": "v"},
            "sha": "v4",
            "ref": "heads/main",
            "detector": {"k": "v"},
            "metadata": {"k": "v"},
            "manifests": {"k": "v"},
            "scanned": "v9",
        },
        {"dependency_snapshot.id": 1},
    ),
    (
        "github.list_secret_scanning_alerts_for_repo",
        {
            **OR,
            "state": "open",
            "secret_type": "v3",
            "exclude_secret_types": "v4",
            "exclude_providers": "v5",
            "providers": "v6",
            "resolution": "v7",
            "assignee": "v8",
            "sort": "created",
            "direction": "asc",
            "page": 2,
            "per_page": 5,
            "before": "v13",
            "after": "v14",
            "validity": "v15",
            "is_publicly_leaked": True,
            "is_multi_repo": True,
            "hide_secret": True,
            "is_bypassed": True,
            "included_metadata": "v20",
            "owner_email_hash": "v21",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/secret-scanning/alerts",
        {
            "state": "open",
            "secret_type": "v3",
            "exclude_secret_types": "v4",
            "exclude_providers": "v5",
            "providers": "v6",
            "resolution": "v7",
            "assignee": "v8",
            "sort": "created",
            "direction": "asc",
            "page": 2,
            "per_page": 5,
            "before": "v13",
            "after": "v14",
            "validity": "v15",
            "is_publicly_leaked": "true",
            "is_multi_repo": "true",
            "hide_secret": "true",
            "is_bypassed": "true",
            "included_metadata": "v20",
            "owner_email_hash": "v21",
        },
        None,
        {"secret_scanning_alerts.0.id": 1},
    ),
    (
        "github.get_secret_scanning_alert",
        {**OR, "alert_number": 12, "hide_secret": True},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/secret-scanning/alerts/12",
        {"hide_secret": "true"},
        None,
        {"secret_scanning_alert.id": 1},
    ),
    (
        "github.update_secret_scanning_alert",
        {
            **OR,
            "alert_number": 12,
            "state": "open",
            "resolution": "false_positive",
            "resolution_comment": "v5",
            "assignee": "v6",
            "validity": "active",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/secret-scanning/alerts/12",
        {},
        {
            "state": "open",
            "resolution": "false_positive",
            "resolution_comment": "v5",
            "assignee": "v6",
            "validity": "active",
        },
        {"secret_scanning_alert.id": 1},
    ),
    (
        "github.list_secret_scanning_alert_locations",
        {**OR, "alert_number": 12, "page": 2, "per_page": 5},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/secret-scanning/alerts/12/locations",
        {"page": 2, "per_page": 5},
        None,
        {"secret_scanning_alert_locations.0.id": 1},
    ),
    (
        "github.list_repo_secret_scanning_patterns",
        {
            **OR,
            "state": "published",
            "push_protection": "enabled",
            "sort": "created",
            "direction": "asc",
            "before": "v6",
            "after": "v7",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/secret-scanning/custom-patterns",
        {
            "state": "published",
            "push_protection": "enabled",
            "sort": "created",
            "direction": "asc",
            "before": "v6",
            "after": "v7",
        },
        None,
        {"repo_secret_scanning_patterns.0.id": 1},
    ),
    (
        "github.create_repo_secret_scanning_patterns",
        {**OR, "patterns": [{"k": "v"}]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/secret-scanning/custom-patterns",
        {},
        {"patterns": [{"k": "v"}]},
        {"repo_secret_scanning_patterns.id": 1},
    ),
    (
        "github.delete_repo_secret_scanning_patterns",
        {**OR, "patterns": [{"k": "v"}], "post_delete_action": "delete_alerts"},
        None,
        "DELETE",
        f"{R}/secret-scanning/custom-patterns",
        {},
        {"patterns": [{"k": "v"}], "post_delete_action": "delete_alerts"},
        {"deleted": True},
    ),
    (
        "github.update_repo_secret_scanning_pattern",
        {
            **OR,
            "pattern_id": 12,
            "pattern": "v3",
            "start_delimiter": "v4",
            "end_delimiter": "v5",
            "must_match": ["a"],
            "must_not_match": ["a"],
            "custom_pattern_version": "v8",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/secret-scanning/custom-patterns/12",
        {},
        {
            "pattern": "v3",
            "start_delimiter": "v4",
            "end_delimiter": "v5",
            "must_match": ["a"],
            "must_not_match": ["a"],
            "custom_pattern_version": "v8",
        },
        {"repo_secret_scanning_pattern.id": 1},
    ),
    (
        "github.create_push_protection_bypass",
        {**OR, "reason": "false_positive", "placeholder_id": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/secret-scanning/push-protection-bypasses",
        {},
        {"reason": "false_positive", "placeholder_id": "v3"},
        {"push_protection_bypass.id": 1},
    ),
    (
        "github.get_secret_scanning_history",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/secret-scanning/scan-history",
        {},
        None,
        {"secret_scanning_history.id": 1},
    ),
    (
        "github.list_repository_advisories",
        {
            **OR,
            "direction": "asc",
            "sort": "created",
            "before": "v4",
            "after": "v5",
            "per_page": 5,
            "state": "triage",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/security-advisories",
        {
            "direction": "asc",
            "sort": "created",
            "before": "v4",
            "after": "v5",
            "per_page": 5,
            "state": "triage",
        },
        None,
        {"repository_advisories.0.id": 1},
    ),
    (
        "github.create_repository_advisory",
        {
            **OR,
            "summary": "v2",
            "description": "v3",
            "cve_id": "v4",
            "vulnerabilities": [{"k": "v"}],
            "cwe_ids": ["a"],
            "credits": [{"k": "v"}],
            "severity": "critical",
            "cvss_vector_string": "v9",
            "start_private_fork": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/security-advisories",
        {},
        {
            "summary": "v2",
            "description": "v3",
            "cve_id": "v4",
            "vulnerabilities": [{"k": "v"}],
            "cwe_ids": ["a"],
            "credits": [{"k": "v"}],
            "severity": "critical",
            "cvss_vector_string": "v9",
            "start_private_fork": True,
        },
        {"repository_advisory.id": 1},
    ),
    (
        "github.report_vulnerability",
        {
            **OR,
            "summary": "v2",
            "description": "v3",
            "vulnerabilities": [{"k": "v"}],
            "cwe_ids": ["a"],
            "severity": "critical",
            "cvss_vector_string": "v7",
            "start_private_fork": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/security-advisories/reports",
        {},
        {
            "summary": "v2",
            "description": "v3",
            "vulnerabilities": [{"k": "v"}],
            "cwe_ids": ["a"],
            "severity": "critical",
            "cvss_vector_string": "v7",
            "start_private_fork": True,
        },
        {"vulnerability.id": 1},
    ),
    (
        "github.get_repository_advisory",
        {**OR, "ghsa_id": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/security-advisories/v2",
        {},
        None,
        {"repository_advisory.id": 1},
    ),
    (
        "github.update_repository_advisory",
        {
            **OR,
            "ghsa_id": "v2",
            "summary": "v3",
            "description": "v4",
            "cve_id": "v5",
            "vulnerabilities": [{"k": "v"}],
            "cwe_ids": ["a"],
            "credits": [{"k": "v"}],
            "severity": "critical",
            "cvss_vector_string": "v10",
            "state": "published",
            "collaborating_users": ["a"],
            "collaborating_teams": ["a"],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/security-advisories/v2",
        {},
        {
            "summary": "v3",
            "description": "v4",
            "cve_id": "v5",
            "vulnerabilities": [{"k": "v"}],
            "cwe_ids": ["a"],
            "credits": [{"k": "v"}],
            "severity": "critical",
            "cvss_vector_string": "v10",
            "state": "published",
            "collaborating_users": ["a"],
            "collaborating_teams": ["a"],
        },
        {"repository_advisory.id": 1},
    ),
    (
        "github.list_repository_advisory_comments",
        {**OR, "ghsa_id": "v2", "since": "v3", "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        f"{R}/security-advisories/v2/comments",
        {"since": "v3", "per_page": 5, "page": 2},
        None,
        {"repository_advisory_comments.0.id": 1},
    ),
    (
        "github.create_repository_advisory_comment",
        {**OR, "ghsa_id": "v2", "body": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/security-advisories/v2/comments",
        {},
        {"body": "v3"},
        {"repository_advisory_comment.id": 1},
    ),
    (
        "github.get_repository_advisory_comment",
        {**OR, "ghsa_id": "v2", "comment_id": 13},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/security-advisories/v2/comments/13",
        {},
        None,
        {"repository_advisory_comment.id": 1},
    ),
    (
        "github.update_repository_advisory_comment",
        {**OR, "ghsa_id": "v2", "comment_id": 13, "body": "v4"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        f"{R}/security-advisories/v2/comments/13",
        {},
        {"body": "v4"},
        {"repository_advisory_comment.id": 1},
    ),
    (
        "github.create_repository_advisory_cve_request",
        {**OR, "ghsa_id": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/security-advisories/v2/cve",
        {},
        None,
        {"repository_advisory_cve_request.id": 1},
    ),
    (
        "github.create_advisory_fork",
        {**OR, "ghsa_id": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/security-advisories/v2/forks",
        {},
        None,
        {"advisory_fork.id": 1},
    ),
    # Codespaces
    (
        "github.list_org_codespaces",
        {"org": "v0", "per_page": 5, "page": 2},
        {
            "total_count": 1,
            "codespaces": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/codespaces",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "codespaces.0.id": 1},
    ),
    (
        "github.list_codespaces_org_secrets",
        {"org": "v0", "per_page": 5, "page": 2},
        {"total_count": 1, "secrets": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/codespaces/secrets",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "secrets.0.id": 1},
    ),
    (
        "github.get_codespaces_org_public_key",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/codespaces/secrets/public-key",
        {},
        None,
        {"codespaces_org_public_key.id": 1},
    ),
    (
        "github.get_codespaces_org_secret",
        {"org": "v0", "secret_name": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/codespaces/secrets/v1",
        {},
        None,
        {"codespaces_org_secret.id": 1},
    ),
    (
        "github.put_codespaces_org_secret",
        {
            "org": "v0",
            "secret_name": "v1",
            "encrypted_value": "v2",
            "key_id": "v3",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/codespaces/secrets/v1",
        {},
        {
            "encrypted_value": "v2",
            "key_id": "v3",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        {"codespaces_org_secret.id": 1},
    ),
    (
        "github.delete_codespaces_org_secret",
        {"org": "v0", "secret_name": "v1"},
        None,
        "DELETE",
        "/orgs/v0/codespaces/secrets/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_codespaces_selected_repos_for_org_secret",
        {"org": "v0", "secret_name": "v1", "page": 2, "per_page": 5},
        {
            "total_count": 1,
            "repositories": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/codespaces/secrets/v1/repositories",
        {"page": 2, "per_page": 5},
        None,
        {"total_count": 1, "repositories.0.id": 1},
    ),
    (
        "github.set_codespaces_selected_repos_for_org_secret",
        {"org": "v0", "secret_name": "v1", "selected_repository_ids": [7]},
        None,
        "PUT",
        "/orgs/v0/codespaces/secrets/v1/repositories",
        {},
        {"selected_repository_ids": [7]},
        {"ok": True},
    ),
    (
        "github.add_codespaces_selected_repo_to_org_secret",
        {"org": "v0", "secret_name": "v1", "repository_id": 12},
        None,
        "PUT",
        "/orgs/v0/codespaces/secrets/v1/repositories/12",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.remove_codespaces_selected_repo_from_org_secret",
        {"org": "v0", "secret_name": "v1", "repository_id": 12},
        None,
        "DELETE",
        "/orgs/v0/codespaces/secrets/v1/repositories/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_member_codespaces",
        {"org": "v0", "username": "v1", "per_page": 5, "page": 2},
        {
            "total_count": 1,
            "codespaces": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/members/v1/codespaces",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "codespaces.0.id": 1},
    ),
    (
        "github.delete_org_member_codespace",
        {"org": "v0", "username": "v1", "codespace_name": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "DELETE",
        "/orgs/v0/members/v1/codespaces/v2",
        {},
        None,
        {"org_member_codespace.id": 1},
    ),
    (
        "github.stop_org_member_codespace",
        {"org": "v0", "username": "v1", "codespace_name": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/members/v1/codespaces/v2/stop",
        {},
        None,
        {"org_member_codespace.id": 1},
    ),
    (
        "github.list_my_repo_codespaces",
        {**OR, "per_page": 5, "page": 2},
        {
            "total_count": 1,
            "codespaces": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        f"{R}/codespaces",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "codespaces.0.id": 1},
    ),
    (
        "github.create_repo_codespace",
        {
            **OR,
            "ref": "heads/main",
            "location": "v3",
            "geo": "EuropeWest",
            "client_ip": "v5",
            "machine": "v6",
            "devcontainer_path": "v7",
            "multi_repo_permissions_opt_out": True,
            "working_directory": "v9",
            "idle_timeout_minutes": 20,
            "display_name": "v11",
            "retention_period_minutes": 22,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/codespaces",
        {},
        {
            "ref": "heads/main",
            "location": "v3",
            "geo": "EuropeWest",
            "client_ip": "v5",
            "machine": "v6",
            "devcontainer_path": "v7",
            "multi_repo_permissions_opt_out": True,
            "working_directory": "v9",
            "idle_timeout_minutes": 20,
            "display_name": "v11",
            "retention_period_minutes": 22,
        },
        {"repo_codespace.id": 1},
    ),
    (
        "github.list_repo_devcontainers",
        {**OR, "per_page": 5, "page": 2},
        {
            "total_count": 1,
            "devcontainers": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        f"{R}/codespaces/devcontainers",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "devcontainers.0.id": 1},
    ),
    (
        "github.list_repo_codespace_machines",
        {**OR, "location": "v2", "client_ip": "v3", "ref": "heads/main"},
        {"total_count": 1, "machines": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        f"{R}/codespaces/machines",
        {"location": "v2", "client_ip": "v3", "ref": "heads/main"},
        None,
        {"total_count": 1, "machines.0.id": 1},
    ),
    (
        "github.get_repo_codespace_defaults",
        {**OR, "ref": "heads/main", "client_ip": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/codespaces/new",
        {"ref": "heads/main", "client_ip": "v3"},
        None,
        {"repo_codespace_defaults.id": 1},
    ),
    (
        "github.check_devcontainer_permissions",
        {**OR, "ref": "heads/main", "devcontainer_path": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/codespaces/permissions_check",
        {"ref": "heads/main", "devcontainer_path": "v3"},
        None,
        {"devcontainer_permissions.id": 1},
    ),
    (
        "github.list_codespaces_repo_secrets",
        {**OR, "per_page": 5, "page": 2},
        {"total_count": 1, "secrets": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        f"{R}/codespaces/secrets",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "secrets.0.id": 1},
    ),
    (
        "github.get_codespaces_repo_public_key",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/codespaces/secrets/public-key",
        {},
        None,
        {"codespaces_repo_public_key.id": 1},
    ),
    (
        "github.get_codespaces_repo_secret",
        {**OR, "secret_name": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/codespaces/secrets/v2",
        {},
        None,
        {"codespaces_repo_secret.id": 1},
    ),
    (
        "github.put_codespaces_repo_secret",
        {**OR, "secret_name": "v2", "encrypted_value": "v3", "key_id": "v4"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        f"{R}/codespaces/secrets/v2",
        {},
        {"encrypted_value": "v3", "key_id": "v4"},
        {"codespaces_repo_secret.id": 1},
    ),
    (
        "github.delete_codespaces_repo_secret",
        {**OR, "secret_name": "v2"},
        None,
        "DELETE",
        f"{R}/codespaces/secrets/v2",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.create_pull_codespace",
        {
            **OR,
            "pull_number": 4,
            "location": "v3",
            "geo": "EuropeWest",
            "client_ip": "v5",
            "machine": "v6",
            "devcontainer_path": "v7",
            "multi_repo_permissions_opt_out": True,
            "working_directory": "v9",
            "idle_timeout_minutes": 20,
            "display_name": "v11",
            "retention_period_minutes": 22,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/pulls/4/codespaces",
        {},
        {
            "location": "v3",
            "geo": "EuropeWest",
            "client_ip": "v5",
            "machine": "v6",
            "devcontainer_path": "v7",
            "multi_repo_permissions_opt_out": True,
            "working_directory": "v9",
            "idle_timeout_minutes": 20,
            "display_name": "v11",
            "retention_period_minutes": 22,
        },
        {"pull_codespace.id": 1},
    ),
    (
        "github.list_my_codespaces",
        {"per_page": 5, "page": 2, "repository_id": 12},
        {
            "total_count": 1,
            "codespaces": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/user/codespaces",
        {"per_page": 5, "page": 2, "repository_id": 12},
        None,
        {"total_count": 1, "codespaces.0.id": 1},
    ),
    (
        "github.create_codespace",
        {
            "repository_id": 10,
            "ref": "heads/main",
            "location": "v2",
            "geo": "EuropeWest",
            "client_ip": "v4",
            "machine": "v5",
            "devcontainer_path": "v6",
            "multi_repo_permissions_opt_out": True,
            "working_directory": "v8",
            "idle_timeout_minutes": 19,
            "display_name": "v10",
            "retention_period_minutes": 21,
            "pull_request": {"k": "v"},
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/user/codespaces",
        {},
        {
            "repository_id": 10,
            "ref": "heads/main",
            "location": "v2",
            "geo": "EuropeWest",
            "client_ip": "v4",
            "machine": "v5",
            "devcontainer_path": "v6",
            "multi_repo_permissions_opt_out": True,
            "working_directory": "v8",
            "idle_timeout_minutes": 19,
            "display_name": "v10",
            "retention_period_minutes": 21,
            "pull_request": {"k": "v"},
        },
        {"codespace.id": 1},
    ),
    (
        "github.list_my_codespaces_secrets",
        {"per_page": 5, "page": 2},
        {"total_count": 1, "secrets": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/user/codespaces/secrets",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "secrets.0.id": 1},
    ),
    (
        "github.get_my_codespaces_public_key",
        {},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/user/codespaces/secrets/public-key",
        {},
        None,
        {"codespaces_public_key.id": 1},
    ),
    (
        "github.get_my_codespaces_secret",
        {"secret_name": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/user/codespaces/secrets/v0",
        {},
        None,
        {"codespaces_secret.id": 1},
    ),
    (
        "github.put_my_codespaces_secret",
        {
            "secret_name": "v0",
            "encrypted_value": "v1",
            "key_id": "v2",
            "selected_repository_ids": [7],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/user/codespaces/secrets/v0",
        {},
        {"encrypted_value": "v1", "key_id": "v2", "selected_repository_ids": [7]},
        {"codespaces_secret.id": 1},
    ),
    (
        "github.delete_my_codespaces_secret",
        {"secret_name": "v0"},
        None,
        "DELETE",
        "/user/codespaces/secrets/v0",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_my_codespaces_secret_repos",
        {"secret_name": "v0"},
        {
            "total_count": 1,
            "repositories": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/user/codespaces/secrets/v0/repositories",
        {},
        None,
        {"total_count": 1, "repositories.0.id": 1},
    ),
    (
        "github.set_my_codespaces_secret_repos",
        {"secret_name": "v0", "selected_repository_ids": [7]},
        None,
        "PUT",
        "/user/codespaces/secrets/v0/repositories",
        {},
        {"selected_repository_ids": [7]},
        {"ok": True},
    ),
    (
        "github.add_my_codespaces_secret_repo",
        {"secret_name": "v0", "repository_id": 11},
        None,
        "PUT",
        "/user/codespaces/secrets/v0/repositories/11",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.remove_my_codespaces_secret_repo",
        {"secret_name": "v0", "repository_id": 11},
        None,
        "DELETE",
        "/user/codespaces/secrets/v0/repositories/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_codespace",
        {"codespace_name": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/user/codespaces/v0",
        {},
        None,
        {"codespace.id": 1},
    ),
    (
        "github.update_codespace",
        {
            "codespace_name": "v0",
            "machine": "v1",
            "display_name": "v2",
            "recent_folders": ["a"],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/user/codespaces/v0",
        {},
        {"machine": "v1", "display_name": "v2", "recent_folders": ["a"]},
        {"codespace.id": 1},
    ),
    (
        "github.delete_codespace",
        {"codespace_name": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "DELETE",
        "/user/codespaces/v0",
        {},
        None,
        {"codespace.id": 1},
    ),
    (
        "github.export_codespace",
        {"codespace_name": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/user/codespaces/v0/exports",
        {},
        None,
        {"codespace.id": 1},
    ),
    (
        "github.get_codespace_export",
        {"codespace_name": "v0", "export_id": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/user/codespaces/v0/exports/v1",
        {},
        None,
        {"codespace_export.id": 1},
    ),
    (
        "github.list_codespace_machines",
        {"codespace_name": "v0"},
        {"total_count": 1, "machines": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/user/codespaces/v0/machines",
        {},
        None,
        {"total_count": 1, "machines.0.id": 1},
    ),
    (
        "github.publish_codespace",
        {"codespace_name": "v0", "name": "v1", "private": True},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/user/codespaces/v0/publish",
        {},
        {"name": "v1", "private": True},
        {"codespace.id": 1},
    ),
    (
        "github.start_codespace",
        {"codespace_name": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/user/codespaces/v0/start",
        {},
        None,
        {"codespace.id": 1},
    ),
    (
        "github.stop_codespace",
        {"codespace_name": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/user/codespaces/v0/stop",
        {},
        None,
        {"codespace.id": 1},
    ),
    # Packages
    (
        "github.list_org_docker_conflict_packages",
        {"org": "v0"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/docker/conflicts",
        {},
        None,
        {"org_docker_conflict_packages.0.id": 1},
    ),
    (
        "github.list_org_packages",
        {
            "org": "v0",
            "package_type": "npm",
            "visibility": "public",
            "page": 2,
            "per_page": 5,
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/packages",
        {"package_type": "npm", "visibility": "public", "page": 2, "per_page": 5},
        None,
        {"org_packages.0.id": 1},
    ),
    (
        "github.get_org_package",
        {"org": "v0", "package_type": "npm", "package_name": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/packages/npm/v2",
        {},
        None,
        {"org_package.id": 1},
    ),
    (
        "github.delete_org_package",
        {"org": "v0", "package_type": "npm", "package_name": "v2"},
        None,
        "DELETE",
        "/orgs/v0/packages/npm/v2",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.restore_org_package",
        {"org": "v0", "package_type": "npm", "package_name": "v2", "token": "v3"},
        None,
        "POST",
        "/orgs/v0/packages/npm/v2/restore",
        {"token": "v3"},
        None,
        {"ok": True},
    ),
    (
        "github.list_org_package_versions",
        {
            "org": "v0",
            "package_type": "npm",
            "package_name": "v2",
            "page": 2,
            "per_page": 5,
            "state": "active",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/packages/npm/v2/versions",
        {"page": 2, "per_page": 5, "state": "active"},
        None,
        {"org_package_versions.0.id": 1},
    ),
    (
        "github.get_org_package_version",
        {
            "org": "v0",
            "package_type": "npm",
            "package_name": "v2",
            "package_version_id": 13,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/packages/npm/v2/versions/13",
        {},
        None,
        {"org_package_version.id": 1},
    ),
    (
        "github.delete_org_package_version",
        {
            "org": "v0",
            "package_type": "npm",
            "package_name": "v2",
            "package_version_id": 13,
        },
        None,
        "DELETE",
        "/orgs/v0/packages/npm/v2/versions/13",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.restore_org_package_version",
        {
            "org": "v0",
            "package_type": "npm",
            "package_name": "v2",
            "package_version_id": 13,
        },
        None,
        "POST",
        "/orgs/v0/packages/npm/v2/versions/13/restore",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.list_my_docker_conflict_packages",
        {},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/user/docker/conflicts",
        {},
        None,
        {"docker_conflict_packages.0.id": 1},
    ),
    (
        "github.list_my_packages",
        {"package_type": "npm", "visibility": "public", "page": 2, "per_page": 5},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/user/packages",
        {"package_type": "npm", "visibility": "public", "page": 2, "per_page": 5},
        None,
        {"packages.0.id": 1},
    ),
    (
        "github.get_my_package",
        {"package_type": "npm", "package_name": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/user/packages/npm/v1",
        {},
        None,
        {"package.id": 1},
    ),
    (
        "github.delete_my_package",
        {"package_type": "npm", "package_name": "v1"},
        None,
        "DELETE",
        "/user/packages/npm/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.restore_my_package",
        {"package_type": "npm", "package_name": "v1", "token": "v2"},
        None,
        "POST",
        "/user/packages/npm/v1/restore",
        {"token": "v2"},
        None,
        {"ok": True},
    ),
    (
        "github.list_my_package_versions",
        {
            "package_type": "npm",
            "package_name": "v1",
            "page": 2,
            "per_page": 5,
            "state": "active",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/user/packages/npm/v1/versions",
        {"page": 2, "per_page": 5, "state": "active"},
        None,
        {"package_versions.0.id": 1},
    ),
    (
        "github.get_my_package_version",
        {"package_type": "npm", "package_name": "v1", "package_version_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/user/packages/npm/v1/versions/12",
        {},
        None,
        {"package_version.id": 1},
    ),
    (
        "github.delete_my_package_version",
        {"package_type": "npm", "package_name": "v1", "package_version_id": 12},
        None,
        "DELETE",
        "/user/packages/npm/v1/versions/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.restore_my_package_version",
        {"package_type": "npm", "package_name": "v1", "package_version_id": 12},
        None,
        "POST",
        "/user/packages/npm/v1/versions/12/restore",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.list_user_docker_conflict_packages",
        {"username": "v0"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/users/v0/docker/conflicts",
        {},
        None,
        {"user_docker_conflict_packages.0.id": 1},
    ),
    (
        "github.list_user_packages",
        {
            "username": "v0",
            "package_type": "npm",
            "visibility": "public",
            "page": 2,
            "per_page": 5,
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/users/v0/packages",
        {"package_type": "npm", "visibility": "public", "page": 2, "per_page": 5},
        None,
        {"user_packages.0.id": 1},
    ),
    (
        "github.get_user_package",
        {"username": "v0", "package_type": "npm", "package_name": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/packages/npm/v2",
        {},
        None,
        {"user_package.id": 1},
    ),
    (
        "github.delete_user_package",
        {"username": "v0", "package_type": "npm", "package_name": "v2"},
        None,
        "DELETE",
        "/users/v0/packages/npm/v2",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.restore_user_package",
        {"username": "v0", "package_type": "npm", "package_name": "v2", "token": "v3"},
        None,
        "POST",
        "/users/v0/packages/npm/v2/restore",
        {"token": "v3"},
        None,
        {"ok": True},
    ),
    (
        "github.list_user_package_versions",
        {"username": "v0", "package_type": "npm", "package_name": "v2"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/users/v0/packages/npm/v2/versions",
        {},
        None,
        {"user_package_versions.0.id": 1},
    ),
    (
        "github.get_user_package_version",
        {
            "username": "v0",
            "package_type": "npm",
            "package_name": "v2",
            "package_version_id": 13,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/packages/npm/v2/versions/13",
        {},
        None,
        {"user_package_version.id": 1},
    ),
    (
        "github.delete_user_package_version",
        {
            "username": "v0",
            "package_type": "npm",
            "package_name": "v2",
            "package_version_id": 13,
        },
        None,
        "DELETE",
        "/users/v0/packages/npm/v2/versions/13",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.restore_user_package_version",
        {
            "username": "v0",
            "package_type": "npm",
            "package_name": "v2",
            "package_version_id": 13,
        },
        None,
        "POST",
        "/users/v0/packages/npm/v2/versions/13/restore",
        {},
        None,
        {"ok": True},
    ),
    # Projects
    (
        "github.list_org_projects",
        {"org": "v0", "q": "v1", "before": "v2", "after": "v3", "per_page": 5},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/projectsV2",
        {"q": "v1", "before": "v2", "after": "v3", "per_page": 5},
        None,
        {"org_projects.0.id": 1},
    ),
    (
        "github.get_org_project",
        {"org": "v0", "project_number": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/projectsV2/11",
        {},
        None,
        {"org_project.id": 1},
    ),
    (
        "github.create_org_project_draft_item",
        {"org": "v0", "project_number": 11, "title": "v2", "body": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/projectsV2/11/drafts",
        {},
        {"title": "v2", "body": "v3"},
        {"org_project_draft_item.id": 1},
    ),
    (
        "github.list_org_project_fields",
        {
            "org": "v0",
            "project_number": 11,
            "per_page": 5,
            "before": "v3",
            "after": "v4",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/projectsV2/11/fields",
        {"per_page": 5, "before": "v3", "after": "v4"},
        None,
        {"org_project_fields.0.id": 1},
    ),
    (
        "github.create_org_project_field",
        {
            "org": "v0",
            "project_number": 11,
            "name": "v3",
            "data_type": "single_select",
            "single_select_options": [{"k": "v"}],
            "iteration_configuration": {"k": "v"},
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/projectsV2/11/fields",
        {},
        {
            "name": "v3",
            "data_type": "single_select",
            "single_select_options": [{"k": "v"}],
        },
        {"org_project_field.id": 1},
    ),
    (
        "github.get_org_project_field",
        {"org": "v0", "project_number": 11, "field_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/projectsV2/11/fields/12",
        {},
        None,
        {"org_project_field.id": 1},
    ),
    (
        "github.list_org_project_items",
        {
            "org": "v0",
            "project_number": 11,
            "q": "v2",
            "fields": "v3",
            "before": "v4",
            "after": "v5",
            "per_page": 5,
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/projectsV2/11/items",
        {"q": "v2", "fields": "v3", "before": "v4", "after": "v5", "per_page": 5},
        None,
        {"org_project_items.0.id": 1},
    ),
    (
        "github.add_org_project_item",
        {
            "org": "v0",
            "project_number": 11,
            "type": "Issue",
            "id": 13,
            "owner": "v4",
            "repo": "v5",
            "number": 16,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/projectsV2/11/items",
        {},
        {"type": "Issue", "id": 13, "owner": "v4", "repo": "v5", "number": 16},
        {"org_project_item.id": 1},
    ),
    (
        "github.get_org_project_item",
        {"org": "v0", "project_number": 11, "item_id": 12, "fields": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/projectsV2/11/items/12",
        {"fields": "v3"},
        None,
        {"org_project_item.id": 1},
    ),
    (
        "github.update_org_project_item",
        {"org": "v0", "project_number": 11, "item_id": 12, "fields": [{"k": "v"}]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/orgs/v0/projectsV2/11/items/12",
        {},
        {"fields": [{"k": "v"}]},
        {"org_project_item.id": 1},
    ),
    (
        "github.delete_org_project_item",
        {"org": "v0", "project_number": 11, "item_id": 12},
        None,
        "DELETE",
        "/orgs/v0/projectsV2/11/items/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.create_org_project_view",
        {
            "org": "v0",
            "project_number": 11,
            "name": "v2",
            "layout": "table",
            "filter": "v4",
            "visible_fields": [7],
            "sort_by": ["a"],
            "group_by": [7],
            "vertical_group_by": [7],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/projectsV2/11/views",
        {},
        {
            "name": "v2",
            "layout": "table",
            "filter": "v4",
            "visible_fields": [7],
            "sort_by": ["a"],
            "group_by": [7],
            "vertical_group_by": [7],
        },
        {"org_project_view.id": 1},
    ),
    (
        "github.list_org_project_view_items",
        {
            "org": "v0",
            "project_number": 11,
            "view_number": 12,
            "fields": "v3",
            "before": "v4",
            "after": "v5",
            "per_page": 5,
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/orgs/v0/projectsV2/11/views/12/items",
        {"fields": "v3", "before": "v4", "after": "v5", "per_page": 5},
        None,
        {"org_project_view_items.0.id": 1},
    ),
    (
        "github.create_my_project_draft_item",
        {"user_id": 10, "project_number": 11, "title": "v2", "body": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/user/10/projectsV2/11/drafts",
        {},
        {"title": "v2", "body": "v3"},
        {"project_draft_item.id": 1},
    ),
    (
        "github.create_user_project_view",
        {
            "user_id": 10,
            "project_number": 11,
            "name": "v2",
            "layout": "table",
            "filter": "v4",
            "visible_fields": [7],
            "sort_by": ["a"],
            "group_by": [7],
            "vertical_group_by": [7],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/users/10/projectsV2/11/views",
        {},
        {
            "name": "v2",
            "layout": "table",
            "filter": "v4",
            "visible_fields": [7],
            "sort_by": ["a"],
            "group_by": [7],
            "vertical_group_by": [7],
        },
        {"user_project_view.id": 1},
    ),
    (
        "github.list_user_projects",
        {"username": "v0", "q": "v1", "before": "v2", "after": "v3", "per_page": 5},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/users/v0/projectsV2",
        {"q": "v1", "before": "v2", "after": "v3", "per_page": 5},
        None,
        {"user_projects.0.id": 1},
    ),
    (
        "github.get_user_project",
        {"username": "v0", "project_number": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/projectsV2/11",
        {},
        None,
        {"user_project.id": 1},
    ),
    (
        "github.list_user_project_fields",
        {
            "username": "v0",
            "project_number": 11,
            "per_page": 5,
            "before": "v3",
            "after": "v4",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/users/v0/projectsV2/11/fields",
        {"per_page": 5, "before": "v3", "after": "v4"},
        None,
        {"user_project_fields.0.id": 1},
    ),
    (
        "github.create_user_project_field",
        {
            "username": "v0",
            "project_number": 11,
            "name": "v2",
            "data_type": "iteration",
            "single_select_options": [{"k": "v"}],
            "iteration_configuration": {"k": "v"},
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/users/v0/projectsV2/11/fields",
        {},
        {
            "name": "v2",
            "data_type": "iteration",
            "iteration_configuration": {"k": "v"},
        },
        {"user_project_field.id": 1},
    ),
    (
        "github.get_user_project_field",
        {"username": "v0", "project_number": 11, "field_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/projectsV2/11/fields/12",
        {},
        None,
        {"user_project_field.id": 1},
    ),
    (
        "github.list_user_project_items",
        {
            "username": "v0",
            "project_number": 11,
            "before": "v2",
            "after": "v3",
            "per_page": 5,
            "q": "v5",
            "fields": "v6",
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/users/v0/projectsV2/11/items",
        {"before": "v2", "after": "v3", "per_page": 5, "q": "v5", "fields": "v6"},
        None,
        {"user_project_items.0.id": 1},
    ),
    (
        "github.add_user_project_item",
        {
            "username": "v0",
            "project_number": 11,
            "type": "Issue",
            "id": 13,
            "owner": "v4",
            "repo": "v5",
            "number": 16,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/users/v0/projectsV2/11/items",
        {},
        {"type": "Issue", "id": 13, "owner": "v4", "repo": "v5", "number": 16},
        {"user_project_item.id": 1},
    ),
    (
        "github.get_user_project_item",
        {"username": "v0", "project_number": 11, "item_id": 12, "fields": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/projectsV2/11/items/12",
        {"fields": "v3"},
        None,
        {"user_project_item.id": 1},
    ),
    (
        "github.update_user_project_item",
        {"username": "v0", "project_number": 11, "item_id": 12, "fields": [{"k": "v"}]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/users/v0/projectsV2/11/items/12",
        {},
        {"fields": [{"k": "v"}]},
        {"user_project_item.id": 1},
    ),
    (
        "github.delete_user_project_item",
        {"username": "v0", "project_number": 11, "item_id": 12},
        None,
        "DELETE",
        "/users/v0/projectsV2/11/items/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_user_project_view_items",
        {
            "username": "v0",
            "project_number": 11,
            "view_number": 12,
            "fields": "v3",
            "before": "v4",
            "after": "v5",
            "per_page": 5,
        },
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/users/v0/projectsV2/11/views/12/items",
        {"fields": "v3", "before": "v4", "after": "v5", "per_page": 5},
        None,
        {"user_project_view_items.0.id": 1},
    ),
    # Copilot, Copilot Spaces, and agents
    (
        "github.list_my_agent_automations",
        {"page": 2, "per_page": 5, "type": "personal"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/agents/automations",
        {"page": 2, "per_page": 5, "type": "personal"},
        None,
        {"agent_automations.0.id": 1},
    ),
    (
        "github.list_repo_agent_automations",
        {**OR, "page": 2, "per_page": 5, "type": "personal"},
        {
            "total_count": 1,
            "automations": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/agents/repos/o/r/automations",
        {"page": 2, "per_page": 5, "type": "personal"},
        None,
        {"total_count": 1, "automations.0.id": 1},
    ),
    (
        "github.create_repo_agent_automation",
        {
            **OR,
            "name": "v2",
            "triggers": {"k": "v"},
            "prompt": "v4",
            "model": "v5",
            "reasoning_effort": "v6",
            "tools": ["a"],
            "enabled": True,
            "type": "personal",
            "require_actor_write_permission": True,
            "continuous_history": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/agents/repos/o/r/automations",
        {},
        {
            "name": "v2",
            "triggers": {"k": "v"},
            "prompt": "v4",
            "model": "v5",
            "reasoning_effort": "v6",
            "tools": ["a"],
            "enabled": True,
            "type": "personal",
            "require_actor_write_permission": True,
            "continuous_history": True,
        },
        {"repo_agent_automation.id": 1},
    ),
    (
        "github.list_agent_automation_tools",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/agents/repos/o/r/automations/available-tools",
        {},
        None,
        {"agent_automation_tools.id": 1},
    ),
    (
        "github.list_agent_automation_triggers",
        OR,
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/agents/repos/o/r/automations/available-triggers",
        {},
        None,
        {"agent_automation_triggers.0.id": 1},
    ),
    (
        "github.get_repo_agent_automation",
        {**OR, "automation_id": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/agents/repos/o/r/automations/v2",
        {},
        None,
        {"repo_agent_automation.id": 1},
    ),
    (
        "github.update_repo_agent_automation",
        {
            **OR,
            "automation_id": "v2",
            "name": "v3",
            "enabled": True,
            "require_actor_write_permission": True,
            "continuous_history": True,
            "model": "v7",
            "reasoning_effort": "v8",
            "triggers": {"k": "v"},
            "prompt": "v10",
            "tools": ["a"],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PATCH",
        "/agents/repos/o/r/automations/v2",
        {},
        {
            "name": "v3",
            "enabled": True,
            "require_actor_write_permission": True,
            "continuous_history": True,
            "model": "v7",
            "reasoning_effort": "v8",
            "triggers": {"k": "v"},
            "prompt": "v10",
            "tools": ["a"],
        },
        {"repo_agent_automation.id": 1},
    ),
    (
        "github.delete_repo_agent_automation",
        {**OR, "automation_id": "v2"},
        None,
        "DELETE",
        "/agents/repos/o/r/automations/v2",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_agent_automation_tasks",
        {
            **OR,
            "automation_id": "v2",
            "per_page": 5,
            "page": 2,
            "sort": "updated_at",
            "direction": "asc",
            "state": "v7",
            "is_archived": True,
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/agents/repos/o/r/automations/v2/tasks",
        {
            "per_page": 5,
            "page": 2,
            "sort": "updated_at",
            "direction": "asc",
            "state": "v7",
            "is_archived": "true",
        },
        None,
        {"agent_automation_tasks.id": 1},
    ),
    (
        "github.run_agent_automation",
        {**OR, "automation_id": "v2", "event": "manual", "context": "v4"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/agents/repos/o/r/automations/v2/tasks",
        {},
        {"event": "manual", "context": "v4"},
        {"agent_automation.id": 1},
    ),
    (
        "github.get_agent_merge_enrollment",
        {**OR, "pull_number": 4},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/agents/repos/o/r/pulls/4/agent-merge",
        {},
        None,
        {"agent_merge_enrollment.id": 1},
    ),
    (
        "github.set_agent_merge_enrollment",
        {**OR, "pull_number": 4, "allowed_actions": ["fix_ci"]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/agents/repos/o/r/pulls/4/agent-merge",
        {},
        {"allowed_actions": ["fix_ci"]},
        {"agent_merge_enrollment.id": 1},
    ),
    (
        "github.delete_agent_merge_enrollment",
        {**OR, "pull_number": 4},
        None,
        "DELETE",
        "/agents/repos/o/r/pulls/4/agent-merge",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_agent_org_secrets",
        {"org": "v0", "per_page": 5, "page": 2},
        {"total_count": 1, "secrets": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/agents/secrets",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "secrets.0.id": 1},
    ),
    (
        "github.get_agent_org_public_key",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/agents/secrets/public-key",
        {},
        None,
        {"agent_org_public_key.id": 1},
    ),
    (
        "github.get_agent_org_secret",
        {"org": "v0", "secret_name": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/agents/secrets/v1",
        {},
        None,
        {"agent_org_secret.id": 1},
    ),
    (
        "github.put_agent_org_secret",
        {
            "org": "v0",
            "secret_name": "v1",
            "encrypted_value": "v2",
            "key_id": "v3",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/agents/secrets/v1",
        {},
        {
            "encrypted_value": "v2",
            "key_id": "v3",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        {"agent_org_secret.id": 1},
    ),
    (
        "github.delete_agent_org_secret",
        {"org": "v0", "secret_name": "v1"},
        None,
        "DELETE",
        "/orgs/v0/agents/secrets/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_agent_selected_repos_for_org_secret",
        {"org": "v0", "secret_name": "v1", "page": 2, "per_page": 5},
        {
            "total_count": 1,
            "repositories": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/agents/secrets/v1/repositories",
        {"page": 2, "per_page": 5},
        None,
        {"total_count": 1, "repositories.0.id": 1},
    ),
    (
        "github.set_agent_selected_repos_for_org_secret",
        {"org": "v0", "secret_name": "v1", "selected_repository_ids": [7]},
        None,
        "PUT",
        "/orgs/v0/agents/secrets/v1/repositories",
        {},
        {"selected_repository_ids": [7]},
        {"ok": True},
    ),
    (
        "github.add_agent_selected_repo_to_org_secret",
        {"org": "v0", "secret_name": "v1", "repository_id": 12},
        None,
        "PUT",
        "/orgs/v0/agents/secrets/v1/repositories/12",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.remove_agent_selected_repo_from_org_secret",
        {"org": "v0", "secret_name": "v1", "repository_id": 12},
        None,
        "DELETE",
        "/orgs/v0/agents/secrets/v1/repositories/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_agent_org_variables",
        {"org": "v0", "per_page": 5, "page": 2},
        {"total_count": 1, "variables": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        "/orgs/v0/agents/variables",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "variables.0.id": 1},
    ),
    (
        "github.create_agent_org_variable",
        {
            "org": "v0",
            "name": "v1",
            "value": "v2",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/agents/variables",
        {},
        {
            "name": "v1",
            "value": "v2",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        {"agent_org_variable.id": 1},
    ),
    (
        "github.get_agent_org_variable",
        {"org": "v0", "name": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/agents/variables/v1",
        {},
        None,
        {"agent_org_variable.id": 1},
    ),
    (
        "github.update_agent_org_variable",
        {
            "org": "v0",
            "name": "v1",
            "new_name": "v2",
            "value": "v3",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        None,
        "PATCH",
        "/orgs/v0/agents/variables/v1",
        {},
        {
            "name": "v2",
            "value": "v3",
            "visibility": "all",
            "selected_repository_ids": [7],
        },
        {"ok": True},
    ),
    (
        "github.delete_agent_org_variable",
        {"org": "v0", "name": "v1"},
        None,
        "DELETE",
        "/orgs/v0/agents/variables/v1",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_agent_selected_repos_for_org_variable",
        {"org": "v0", "name": "v1", "page": 2, "per_page": 5},
        {
            "total_count": 1,
            "repositories": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/agents/variables/v1/repositories",
        {"page": 2, "per_page": 5},
        None,
        {"total_count": 1, "repositories.0.id": 1},
    ),
    (
        "github.set_agent_selected_repos_for_org_variable",
        {"org": "v0", "name": "v1", "selected_repository_ids": [7]},
        None,
        "PUT",
        "/orgs/v0/agents/variables/v1/repositories",
        {},
        {"selected_repository_ids": [7]},
        {"ok": True},
    ),
    (
        "github.add_agent_selected_repo_to_org_variable",
        {"org": "v0", "name": "v1", "repository_id": 12},
        None,
        "PUT",
        "/orgs/v0/agents/variables/v1/repositories/12",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.remove_agent_selected_repo_from_org_variable",
        {"org": "v0", "name": "v1", "repository_id": 12},
        None,
        "DELETE",
        "/orgs/v0/agents/variables/v1/repositories/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_copilot_spaces",
        {"org": "v0", "per_page": 5, "before": "v2", "after": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot-spaces",
        {"per_page": 5, "before": "v2", "after": "v3"},
        None,
        {"org_copilot_spaces.id": 1},
    ),
    (
        "github.create_org_copilot_space",
        {
            "org": "v0",
            "name": "v1",
            "description": "v2",
            "general_instructions": "v3",
            "base_role": "reader",
            "resources_attributes": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/copilot-spaces",
        {},
        {
            "name": "v1",
            "description": "v2",
            "general_instructions": "v3",
            "base_role": "reader",
            "resources_attributes": [{"k": "v"}],
        },
        {"org_copilot_space.id": 1},
    ),
    (
        "github.get_org_copilot_space",
        {"org": "v0", "space_number": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot-spaces/11",
        {},
        None,
        {"org_copilot_space.id": 1},
    ),
    (
        "github.update_org_copilot_space",
        {
            "org": "v0",
            "space_number": 11,
            "name": "v2",
            "description": "v3",
            "general_instructions": "v4",
            "base_role": "reader",
            "resources_attributes": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/copilot-spaces/11",
        {},
        {
            "name": "v2",
            "description": "v3",
            "general_instructions": "v4",
            "base_role": "reader",
            "resources_attributes": [{"k": "v"}],
        },
        {"org_copilot_space.id": 1},
    ),
    (
        "github.delete_org_copilot_space",
        {"org": "v0", "space_number": 11},
        None,
        "DELETE",
        "/orgs/v0/copilot-spaces/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_copilot_space_collaborators",
        {"org": "v0", "space_number": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot-spaces/11/collaborators",
        {},
        None,
        {"org_copilot_space_collaborators.id": 1},
    ),
    (
        "github.add_org_copilot_space_collaborator",
        {
            "org": "v0",
            "space_number": 11,
            "actor_type": "User",
            "actor_identifier": "v3",
            "role": "reader",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/copilot-spaces/11/collaborators",
        {},
        {"actor_type": "User", "actor_identifier": "v3", "role": "reader"},
        {"org_copilot_space_collaborator.id": 1},
    ),
    (
        "github.update_org_copilot_space_collaborator",
        {
            "org": "v0",
            "space_number": 11,
            "actor_type": "User",
            "actor_identifier": "v3",
            "role": "reader",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/copilot-spaces/11/collaborators/User/v3",
        {},
        {"role": "reader"},
        {"org_copilot_space_collaborator.id": 1},
    ),
    (
        "github.remove_org_copilot_space_collaborator",
        {
            "org": "v0",
            "space_number": 11,
            "actor_type": "User",
            "actor_identifier": "v3",
        },
        None,
        "DELETE",
        "/orgs/v0/copilot-spaces/11/collaborators/User/v3",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_org_copilot_space_resources",
        {"org": "v0", "space_number": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot-spaces/11/resources",
        {},
        None,
        {"org_copilot_space_resources.id": 1},
    ),
    (
        "github.create_org_copilot_space_resource",
        {
            "org": "v0",
            "space_number": 11,
            "resource_type": "repository",
            "metadata": {"k": "v"},
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/copilot-spaces/11/resources",
        {},
        {"resource_type": "repository", "metadata": {"k": "v"}},
        {"org_copilot_space_resource.id": 1},
    ),
    (
        "github.get_org_copilot_space_resource",
        {"org": "v0", "space_number": 11, "space_resource_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot-spaces/11/resources/12",
        {},
        None,
        {"org_copilot_space_resource.id": 1},
    ),
    (
        "github.update_org_copilot_space_resource",
        {
            "org": "v0",
            "space_number": 11,
            "space_resource_id": 12,
            "metadata": {"k": "v"},
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/copilot-spaces/11/resources/12",
        {},
        {"metadata": {"k": "v"}},
        {"org_copilot_space_resource.id": 1},
    ),
    (
        "github.delete_org_copilot_space_resource",
        {"org": "v0", "space_number": 11, "space_resource_id": 12},
        None,
        "DELETE",
        "/orgs/v0/copilot-spaces/11/resources/12",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_copilot_org_billing",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot/billing",
        {},
        None,
        {"copilot_org_billing.id": 1},
    ),
    (
        "github.list_copilot_seats",
        {"org": "v0", "page": 2, "per_page": 5},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot/billing/seats",
        {"page": 2, "per_page": 5},
        None,
        {"copilot_seats.id": 1},
    ),
    (
        "github.add_copilot_seats_for_teams",
        {"org": "v0", "selected_teams": ["a"]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/copilot/billing/selected_teams",
        {},
        {"selected_teams": ["a"]},
        {"copilot_seats_for_teams.id": 1},
    ),
    (
        "github.cancel_copilot_seat_assignment_for_teams",
        {"org": "v0", "selected_teams": ["a"]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "DELETE",
        "/orgs/v0/copilot/billing/selected_teams",
        {},
        {"selected_teams": ["a"]},
        {"copilot_seat_assignment_for_teams.id": 1},
    ),
    (
        "github.add_copilot_seats_for_users",
        {"org": "v0", "selected_usernames": ["a"]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/orgs/v0/copilot/billing/selected_users",
        {},
        {"selected_usernames": ["a"]},
        {"copilot_seats_for_users.id": 1},
    ),
    (
        "github.cancel_copilot_seat_assignment_for_users",
        {"org": "v0", "selected_usernames": ["a"]},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "DELETE",
        "/orgs/v0/copilot/billing/selected_users",
        {},
        {"selected_usernames": ["a"]},
        {"copilot_seat_assignment_for_users.id": 1},
    ),
    (
        "github.get_copilot_coding_agent_permissions_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot/coding-agent/permissions",
        {},
        None,
        {"copilot_coding_agent_permissions.id": 1},
    ),
    (
        "github.set_copilot_coding_agent_permissions_for_org",
        {"org": "v0", "enabled_repositories": "all"},
        None,
        "PUT",
        "/orgs/v0/copilot/coding-agent/permissions",
        {},
        {"enabled_repositories": "all"},
        {"ok": True},
    ),
    (
        "github.list_copilot_coding_agent_selected_repositories_for_org",
        {"org": "v0", "per_page": 5, "page": 2},
        {
            "total_count": 1,
            "repositories": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/orgs/v0/copilot/coding-agent/permissions/repositories",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "repositories.0.id": 1},
    ),
    (
        "github.set_copilot_coding_agent_selected_repositories_for_org",
        {"org": "v0", "selected_repository_ids": [7]},
        None,
        "PUT",
        "/orgs/v0/copilot/coding-agent/permissions/repositories",
        {},
        {"selected_repository_ids": [7]},
        {"ok": True},
    ),
    (
        "github.enable_copilot_coding_agent_for_repository_in_org",
        {"org": "v0", "repository_id": 11},
        None,
        "PUT",
        "/orgs/v0/copilot/coding-agent/permissions/repositories/11",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.disable_copilot_coding_agent_for_repository_in_org",
        {"org": "v0", "repository_id": 11},
        None,
        "DELETE",
        "/orgs/v0/copilot/coding-agent/permissions/repositories/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_copilot_content_exclusion_for_org",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot/content_exclusion",
        {},
        None,
        {"copilot_content_exclusion.id": 1},
    ),
    (
        "github.set_copilot_content_exclusion_for_org",
        {"org": "v0", "fields": {"k": "v"}},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/orgs/v0/copilot/content_exclusion",
        {},
        {"k": "v"},
        {"copilot_content_exclusion.id": 1},
    ),
    (
        "github.get_copilot_org_one_day_metrics",
        {"org": "v0", "day": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot/metrics/reports/organization-1-day",
        {"day": "v1"},
        None,
        {"copilot_org_one_day_metrics.id": 1},
    ),
    (
        "github.get_copilot_org_metrics",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot/metrics/reports/organization-28-day/latest",
        {},
        None,
        {"copilot_org_metrics.id": 1},
    ),
    (
        "github.get_copilot_org_repos_one_day_report",
        {"org": "v0", "day": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot/metrics/reports/repos-1-day",
        {"day": "v1"},
        None,
        {"copilot_org_repos_one_day_report.id": 1},
    ),
    (
        "github.get_copilot_org_user_teams_one_day_report",
        {"org": "v0", "day": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot/metrics/reports/user-teams-1-day",
        {"day": "v1"},
        None,
        {"copilot_org_user_teams_one_day_report.id": 1},
    ),
    (
        "github.get_copilot_org_users_one_day_metrics",
        {"org": "v0", "day": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot/metrics/reports/users-1-day",
        {"day": "v1"},
        None,
        {"copilot_org_users_one_day_metrics.id": 1},
    ),
    (
        "github.get_copilot_org_users_metrics",
        {"org": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/copilot/metrics/reports/users-28-day/latest",
        {},
        None,
        {"copilot_org_users_metrics.id": 1},
    ),
    (
        "github.get_copilot_seat",
        {"org": "v0", "username": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/orgs/v0/members/v1/copilot",
        {},
        None,
        {"copilot_seat.id": 1},
    ),
    (
        "github.list_agent_repo_organization_secrets",
        {**OR, "per_page": 5, "page": 2},
        {"total_count": 1, "secrets": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        f"{R}/agents/organization-secrets",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "secrets.0.id": 1},
    ),
    (
        "github.list_agent_repo_organization_variables",
        {**OR, "per_page": 5, "page": 2},
        {"total_count": 1, "variables": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        f"{R}/agents/organization-variables",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "variables.0.id": 1},
    ),
    (
        "github.list_agent_repo_secrets",
        {**OR, "per_page": 5, "page": 2},
        {"total_count": 1, "secrets": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        f"{R}/agents/secrets",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "secrets.0.id": 1},
    ),
    (
        "github.get_agent_repo_public_key",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/agents/secrets/public-key",
        {},
        None,
        {"agent_repo_public_key.id": 1},
    ),
    (
        "github.get_agent_repo_secret",
        {**OR, "secret_name": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/agents/secrets/v2",
        {},
        None,
        {"agent_repo_secret.id": 1},
    ),
    (
        "github.put_agent_repo_secret",
        {**OR, "secret_name": "v2", "encrypted_value": "v3", "key_id": "v4"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        f"{R}/agents/secrets/v2",
        {},
        {"encrypted_value": "v3", "key_id": "v4"},
        {"agent_repo_secret.id": 1},
    ),
    (
        "github.delete_agent_repo_secret",
        {**OR, "secret_name": "v2"},
        None,
        "DELETE",
        f"{R}/agents/secrets/v2",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_agent_repo_variables",
        {**OR, "per_page": 5, "page": 2},
        {"total_count": 1, "variables": [{"id": 1, "url": "https://api.github.com/x"}]},
        "GET",
        f"{R}/agents/variables",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "variables.0.id": 1},
    ),
    (
        "github.create_agent_repo_variable",
        {**OR, "name": "v2", "value": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        f"{R}/agents/variables",
        {},
        {"name": "v2", "value": "v3"},
        {"agent_repo_variable.id": 1},
    ),
    (
        "github.get_agent_repo_variable",
        {**OR, "name": "v2"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/agents/variables/v2",
        {},
        None,
        {"agent_repo_variable.id": 1},
    ),
    (
        "github.update_agent_repo_variable",
        {**OR, "name": "v2", "new_name": "v3", "value": "v4"},
        None,
        "PATCH",
        f"{R}/agents/variables/v2",
        {},
        {"name": "v3", "value": "v4"},
        {"ok": True},
    ),
    (
        "github.delete_agent_repo_variable",
        {**OR, "name": "v2"},
        None,
        "DELETE",
        f"{R}/agents/variables/v2",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.get_copilot_cloud_agent_configuration",
        OR,
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/copilot/cloud-agent/configuration",
        {},
        None,
        {"copilot_cloud_agent_configuration.id": 1},
    ),
    (
        "github.list_user_copilot_spaces",
        {"username": "v0", "per_page": 5, "before": "v2", "after": "v3"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/copilot-spaces",
        {"per_page": 5, "before": "v2", "after": "v3"},
        None,
        {"user_copilot_spaces.id": 1},
    ),
    (
        "github.create_user_copilot_space",
        {
            "username": "v0",
            "name": "v1",
            "description": "v2",
            "general_instructions": "v3",
            "base_role": "reader",
            "resources_attributes": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/users/v0/copilot-spaces",
        {},
        {
            "name": "v1",
            "description": "v2",
            "general_instructions": "v3",
            "base_role": "reader",
            "resources_attributes": [{"k": "v"}],
        },
        {"user_copilot_space.id": 1},
    ),
    (
        "github.get_user_copilot_space",
        {"username": "v0", "space_number": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/copilot-spaces/11",
        {},
        None,
        {"user_copilot_space.id": 1},
    ),
    (
        "github.update_user_copilot_space",
        {
            "username": "v0",
            "space_number": 11,
            "name": "v2",
            "description": "v3",
            "general_instructions": "v4",
            "base_role": "reader",
            "resources_attributes": [{"k": "v"}],
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/users/v0/copilot-spaces/11",
        {},
        {
            "name": "v2",
            "description": "v3",
            "general_instructions": "v4",
            "base_role": "reader",
            "resources_attributes": [{"k": "v"}],
        },
        {"user_copilot_space.id": 1},
    ),
    (
        "github.delete_user_copilot_space",
        {"username": "v0", "space_number": 11},
        None,
        "DELETE",
        "/users/v0/copilot-spaces/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_user_copilot_space_collaborators",
        {"username": "v0", "space_number": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/copilot-spaces/11/collaborators",
        {},
        None,
        {"user_copilot_space_collaborators.id": 1},
    ),
    (
        "github.add_user_copilot_space_collaborator",
        {
            "username": "v0",
            "space_number": 11,
            "actor_type": "User",
            "actor_identifier": "v3",
            "role": "reader",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/users/v0/copilot-spaces/11/collaborators",
        {},
        {"actor_type": "User", "actor_identifier": "v3", "role": "reader"},
        {"user_copilot_space_collaborator.id": 1},
    ),
    (
        "github.update_user_copilot_space_collaborator",
        {
            "username": "v0",
            "space_number": 11,
            "actor_type": "User",
            "actor_identifier": "v3",
            "role": "reader",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/users/v0/copilot-spaces/11/collaborators/User/v3",
        {},
        {"role": "reader"},
        {"user_copilot_space_collaborator.id": 1},
    ),
    (
        "github.remove_user_copilot_space_collaborator",
        {
            "username": "v0",
            "space_number": 11,
            "actor_type": "User",
            "actor_identifier": "v3",
        },
        None,
        "DELETE",
        "/users/v0/copilot-spaces/11/collaborators/User/v3",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_user_copilot_space_resources",
        {"username": "v0", "space_number": 11},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/copilot-spaces/11/resources",
        {},
        None,
        {"user_copilot_space_resources.id": 1},
    ),
    (
        "github.create_user_copilot_space_resource",
        {
            "username": "v0",
            "space_number": 11,
            "resource_type": "repository",
            "metadata": {"k": "v"},
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/users/v0/copilot-spaces/11/resources",
        {},
        {"resource_type": "repository", "metadata": {"k": "v"}},
        {"user_copilot_space_resource.id": 1},
    ),
    (
        "github.get_user_copilot_space_resource",
        {"username": "v0", "space_number": 11, "space_resource_id": 12},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/copilot-spaces/11/resources/12",
        {},
        None,
        {"user_copilot_space_resource.id": 1},
    ),
    (
        "github.update_user_copilot_space_resource",
        {
            "username": "v0",
            "space_number": 11,
            "space_resource_id": 12,
            "metadata": {"k": "v"},
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "PUT",
        "/users/v0/copilot-spaces/11/resources/12",
        {},
        {"metadata": {"k": "v"}},
        {"user_copilot_space_resource.id": 1},
    ),
    (
        "github.delete_user_copilot_space_resource",
        {"username": "v0", "space_number": 11, "space_resource_id": 12},
        None,
        "DELETE",
        "/users/v0/copilot-spaces/11/resources/12",
        {},
        None,
        {"deleted": True},
    ),
    # Users: keys, emails, installations, attestations
    (
        "github.set_my_primary_email_visibility",
        {"visibility": "public"},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "PATCH",
        "/user/email/visibility",
        {},
        {"visibility": "public"},
        {"primary_email_visibility.0.id": 1},
    ),
    (
        "github.add_my_email",
        {"emails": ["a"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "POST",
        "/user/emails",
        {},
        {"emails": ["a"]},
        {"email.0.id": 1},
    ),
    (
        "github.delete_my_email",
        {"emails": ["a"]},
        None,
        "DELETE",
        "/user/emails",
        {},
        {"emails": ["a"]},
        {"deleted": True},
    ),
    (
        "github.list_my_gpg_keys",
        {"per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/user/gpg_keys",
        {"per_page": 5, "page": 2},
        None,
        {"gpg_keys.0.id": 1},
    ),
    (
        "github.create_my_gpg_key",
        {"name": "v0", "armored_public_key": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/user/gpg_keys",
        {},
        {"name": "v0", "armored_public_key": "v1"},
        {"gpg_key.id": 1},
    ),
    (
        "github.get_my_gpg_key",
        {"gpg_key_id": 10},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/user/gpg_keys/10",
        {},
        None,
        {"gpg_key.id": 1},
    ),
    (
        "github.delete_my_gpg_key",
        {"gpg_key_id": 10},
        None,
        "DELETE",
        "/user/gpg_keys/10",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_my_installations",
        {"per_page": 5, "page": 2},
        {
            "total_count": 1,
            "installations": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/user/installations",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "installations.0.id": 1},
    ),
    (
        "github.list_my_installation_repos",
        {"installation_id": 10, "per_page": 5, "page": 2},
        {
            "total_count": 1,
            "repositories": [{"id": 1, "url": "https://api.github.com/x"}],
        },
        "GET",
        "/user/installations/10/repositories",
        {"per_page": 5, "page": 2},
        None,
        {"total_count": 1, "repositories.0.id": 1},
    ),
    (
        "github.add_installation_repo",
        {"installation_id": 10, "repository_id": 11},
        None,
        "PUT",
        "/user/installations/10/repositories/11",
        {},
        None,
        {"ok": True},
    ),
    (
        "github.remove_installation_repo",
        {"installation_id": 10, "repository_id": 11},
        None,
        "DELETE",
        "/user/installations/10/repositories/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_my_public_ssh_keys",
        {"per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/user/keys",
        {"per_page": 5, "page": 2},
        None,
        {"public_ssh_keys.0.id": 1},
    ),
    (
        "github.create_my_public_ssh_key",
        {"title": "v0", "key": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/user/keys",
        {},
        {"title": "v0", "key": "v1"},
        {"public_ssh_key.id": 1},
    ),
    (
        "github.get_my_public_ssh_key",
        {"key_id": 10},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/user/keys/10",
        {},
        None,
        {"public_ssh_key.id": 1},
    ),
    (
        "github.delete_my_public_ssh_key",
        {"key_id": 10},
        None,
        "DELETE",
        "/user/keys/10",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.add_social_accounts",
        {"account_urls": ["a"]},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "POST",
        "/user/social_accounts",
        {},
        {"account_urls": ["a"]},
        {"social_accounts.0.id": 1},
    ),
    (
        "github.delete_social_accounts",
        {"account_urls": ["a"]},
        None,
        "DELETE",
        "/user/social_accounts",
        {},
        {"account_urls": ["a"]},
        {"deleted": True},
    ),
    (
        "github.list_my_ssh_signing_keys",
        {"per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/user/ssh_signing_keys",
        {"per_page": 5, "page": 2},
        None,
        {"ssh_signing_keys.0.id": 1},
    ),
    (
        "github.create_my_ssh_signing_key",
        {"title": "v0", "key": "v1"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/user/ssh_signing_keys",
        {},
        {"title": "v0", "key": "v1"},
        {"ssh_signing_key.id": 1},
    ),
    (
        "github.get_my_ssh_signing_key",
        {"ssh_signing_key_id": 10},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/user/ssh_signing_keys/10",
        {},
        None,
        {"ssh_signing_key.id": 1},
    ),
    (
        "github.delete_my_ssh_signing_key",
        {"ssh_signing_key_id": 10},
        None,
        "DELETE",
        "/user/ssh_signing_keys/10",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_user_attestations_bulk",
        {
            "username": "v0",
            "per_page": 5,
            "before": "v2",
            "after": "v3",
            "subject_digests": ["a"],
            "predicate_type": "v5",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "POST",
        "/users/v0/attestations/bulk-list",
        {"per_page": 5, "before": "v2", "after": "v3"},
        {"subject_digests": ["a"], "predicate_type": "v5"},
        {"user_attestations_bulk.id": 1},
    ),
    (
        "github.delete_user_attestations_bulk",
        {"username": "v0", "subject_digests": ["a"], "attestation_ids": [7]},
        None,
        "POST",
        "/users/v0/attestations/delete-request",
        {},
        {"subject_digests": ["a"], "attestation_ids": [7]},
        {"ok": True},
    ),
    (
        "github.delete_user_attestations_by_digest",
        {"username": "v0", "subject_digest": "sha256:abc"},
        None,
        "DELETE",
        "/users/v0/attestations/digest/sha256%3Aabc",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.delete_user_attestation",
        {"username": "v0", "attestation_id": 11},
        None,
        "DELETE",
        "/users/v0/attestations/11",
        {},
        None,
        {"deleted": True},
    ),
    (
        "github.list_user_attestations",
        {
            "username": "v0",
            "subject_digest": "sha256:abc",
            "per_page": 5,
            "before": "v3",
            "after": "v4",
            "predicate_type": "v5",
        },
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/users/v0/attestations/sha256%3Aabc",
        {"per_page": 5, "before": "v3", "after": "v4", "predicate_type": "v5"},
        None,
        {"user_attestations.id": 1},
    ),
    (
        "github.list_user_ssh_signing_keys",
        {"username": "v0", "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/users/v0/ssh_signing_keys",
        {"per_page": 5, "page": 2},
        None,
        {"user_ssh_signing_keys.0.id": 1},
    ),
    # Meta: licenses, gitignore, emojis, markdown, rate limit
    (
        "github.get_api_root",
        {},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/",
        {},
        None,
        {"api_root.id": 1},
    ),
    (
        "github.list_codes_of_conduct",
        {},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/codes_of_conduct",
        {},
        None,
        {"codes_of_conduct.0.id": 1},
    ),
    (
        "github.get_code_of_conduct",
        {"key": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/codes_of_conduct/v0",
        {},
        None,
        {"code_of_conduct.id": 1},
    ),
    (
        "github.list_emojis",
        {},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/emojis",
        {},
        None,
        {"emojis.id": 1},
    ),
    (
        "github.list_gitignore_templates",
        {},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/gitignore/templates",
        {},
        None,
        {"gitignore_templates.0.id": 1},
    ),
    (
        "github.get_gitignore_template",
        {"name": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/gitignore/templates/v0",
        {},
        None,
        {"gitignore_template.id": 1},
    ),
    (
        "github.list_licenses",
        {"featured": True, "per_page": 5, "page": 2},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/licenses",
        {"featured": "true", "per_page": 5, "page": 2},
        None,
        {"licenses.0.id": 1},
    ),
    (
        "github.get_license",
        {"license": "v0"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/licenses/v0",
        {},
        None,
        {"license.id": 1},
    ),
    (
        "github.get_meta",
        {},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/meta",
        {},
        None,
        {"meta.id": 1},
    ),
    (
        "github.get_rate_limit",
        {},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        "/rate_limit",
        {},
        None,
        {"rate_limit.id": 1},
    ),
    (
        "github.get_repo_license",
        {**OR, "ref": "heads/main"},
        {"id": 1, "url": "https://api.github.com/x", "node_id": "N"},
        "GET",
        f"{R}/license",
        {"ref": "heads/main"},
        None,
        {"repo_license.id": 1},
    ),
    (
        "github.list_api_versions",
        {},
        [{"id": 1, "url": "https://api.github.com/x", "node_id": "N"}],
        "GET",
        "/versions",
        {},
        None,
        {"api_versions.0.id": 1},
    ),
    # ROUTE_CASES_END
]


@pytest.mark.parametrize(
    "cap,params,response,method,path,query,json_body,expected",
    ROUTE_CASES,
    ids=[c[0] for c in ROUTE_CASES],
)
def test_route(cap, params, response, method, path, query, json_body, expected):
    status = 204 if response is None else 200
    session = fake_session([FakeResponse(status, json_body=response)])
    result = _adapter(session).execute(cap, params, CREDS)
    args, kwargs = session.request.call_args
    assert args[0] == method
    assert args[1] == BASE + path
    for k, v in (query or {}).items():
        assert kwargs["params"][k] == v
    if json_body is not None:
        assert kwargs["json"] == json_body
    for dotted, v in expected.items():
        assert _dig(result, dotted) == v


class TestChecks:
    def test_list_notifications_omits_false_flags(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter(session).execute(
            "github.list_notifications",
            {"all": False, "participating": True, "per_page": 5},
            CREDS,
        )
        _, kwargs = session.request.call_args
        assert kwargs["params"] == {"participating": "true", "per_page": 5}

    def test_create_org_project_field_from_issue_field(self):
        session = fake_session([FakeResponse(200, json_body={"id": 1})])
        _adapter(session).execute(
            "github.create_org_project_field",
            {"org": "acme", "project_number": 2, "issue_field_id": 7, "name": "x"},
            CREDS,
        )
        _, kwargs = session.request.call_args
        assert kwargs["json"] == {"issue_field_id": 7}

    def test_create_org_project_field_text(self):
        session = fake_session([FakeResponse(200, json_body={"id": 1})])
        _adapter(session).execute(
            "github.create_org_project_field",
            {"org": "acme", "project_number": 2, "name": "Notes", "data_type": "text"},
            CREDS,
        )
        _, kwargs = session.request.call_args
        assert kwargs["json"] == {"name": "Notes", "data_type": "text"}

    @pytest.mark.parametrize(
        "params",
        [
            {},
            {"name": "Due"},
            {"name": "Pick", "data_type": "single_select"},
            {"name": "Sprint", "data_type": "iteration"},
        ],
    )
    def test_create_project_field_needs_definition(self, params):
        adapter = _adapter(fake_session([]))
        for cap, owner in (
            ("github.create_org_project_field", {"org": "acme"}),
            ("github.create_user_project_field", {"username": "amy"}),
        ):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cap, {**owner, "project_number": 2, **params}, CREDS)
            assert exc.value.code == BAD_REQUEST

    def test_render_markdown_returns_html(self):
        session = fake_session([FakeResponse(200, text="<p>hi</p>")])
        result = _adapter(session).execute(
            "github.render_markdown", {"text": "hi", "mode": "gfm"}, CREDS
        )
        args, kwargs = session.request.call_args
        assert args[:2] == ("POST", f"{BASE}/markdown")
        assert kwargs["json"] == {"text": "hi", "mode": "gfm"}
        assert result == {"html": "<p>hi</p>"}

    def test_render_markdown_needs_text(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.render_markdown", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_zen(self):
        session = fake_session([FakeResponse(200, text="Keep it logically awesome.")])
        result = _adapter(session).execute("github.get_zen", {}, CREDS)
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}/zen"
        assert result == {"zen": "Keep it logically awesome."}

    def test_secret_scanning_alert_value_scrubbed(self):
        alert = {"number": 3, "secret_type": "github_pat", "secret": "ghp_leaked"}
        session = fake_session([FakeResponse(200, json_body=alert)])
        result = _adapter(session).execute(
            "github.get_secret_scanning_alert", {**OR, "alert_number": 3}, CREDS
        )
        assert result["secret_scanning_alert"] == {
            "number": 3,
            "secret_type": "github_pat",
        }

    def test_fetch_sbom_report_pending(self):
        session = fake_session([FakeResponse(202)])
        result = _adapter(session).execute(
            "github.fetch_sbom_report", {**OR, "sbom_uuid": "u1"}, CREDS
        )
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}{R}/dependency-graph/sbom/fetch-report/u1"
        assert result == {"ready": False}

    def test_fetch_sbom_report_ready(self):
        sbom = {"sbom": {"spdxVersion": "SPDX-2.3"}}
        session = fake_session([FakeResponse(200, json_body=sbom)])
        result = _adapter(session).execute(
            "github.fetch_sbom_report", {**OR, "sbom_uuid": "u1"}, CREDS
        )
        assert result == {"ready": True, "sbom": sbom}

    def test_check_org_blocked_user(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter(session).execute(
            "github.check_org_blocked_user", {"org": "acme", "username": "spam"}, CREDS
        )
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}/orgs/acme/blocks/spam"
        assert result == {"username": "spam", "blocked": True}

    def test_check_org_public_membership_false_on_404(self):
        session = fake_session([FakeResponse(404, json_body={"message": "Not Found"})])
        result = _adapter(session).execute(
            "github.check_org_public_membership",
            {"org": "acme", "username": "amy"},
            CREDS,
        )
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}/orgs/acme/public_members/amy"
        assert result == {"username": "amy", "public_member": False}

    def test_org_path_segment_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter(session).execute("github.list_org_webhooks", {"org": "a/b"}, CREDS)
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}/orgs/a%2Fb/hooks"

    def test_runner_download_token_scrubbed(self):
        apps = [{"os": "linux", "temp_download_token": "tok", "filename": "f"}]
        session = fake_session([FakeResponse(200, json_body=apps)])
        result = _adapter(session).execute(
            "github.list_runner_applications_for_repo", OR, CREDS
        )
        assert result["runner_applications"] == [{"os": "linux", "filename": "f"}]

    def test_check_user_can_be_assigned_to_issue(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter(session).execute(
            "github.check_user_can_be_assigned_to_issue",
            {**OR, "issue_number": 5, "assignee": "u"},
            CREDS,
        )
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}{R}/issues/5/assignees/u"
        assert result == {"assignee": "u", "assignable": True}

    def test_compact_keeps_hook_target_and_drops_secret(self):
        hook = {
            "id": 1,
            "url": "https://api.github.com/repos/o/r/hooks/1",
            "deliveries_url": "https://api.github.com/repos/o/r/hooks/1/deliveries",
            "config": {"url": "https://example.com/hook", "secret": "********"},
            "owner": {"login": "u", "avatar_url": "https://avatars/u"},
            "node_id": "N",
        }
        session = fake_session([FakeResponse(200, json_body=hook)])
        result = _adapter(session).execute(
            "github.get_repo_webhook", {**OR, "hook_id": 1}, CREDS
        )
        assert result["repo_webhook"] == {
            "id": 1,
            "config": {"url": "https://example.com/hook"},
            "owner": "u",
        }

    def test_compact_drops_temp_clone_token(self):
        repo = {"id": 2, "name": "r", "temp_clone_token": "AAAA"}
        session = fake_session([FakeResponse(200, json_body=[repo])])
        result = _adapter(session).execute("github.list_repo_activities", OR, CREDS)
        assert "temp_clone_token" not in str(result)

    def test_branch_protection_sends_required_nulls(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter(session).execute(
            "github.update_branch_protection",
            {**OR, "branch": "main", "enforce_admins": True},
            CREDS,
        )
        _, kwargs = session.request.call_args
        assert kwargs["json"] == {
            "required_status_checks": None,
            "enforce_admins": True,
            "required_pull_request_reviews": None,
            "restrictions": None,
        }

    def test_branch_with_slash_keeps_path(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter(session).execute(
            "github.get_branch_protection", {**OR, "branch": "release/v1"}, CREDS
        )
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}{R}/branches/release/v1/protection"

    def test_webhook_deliveries_cursor_query(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter(session).execute(
            "github.list_repo_webhook_deliveries",
            {**OR, "hook_id": 1, "cursor": "c"},
            CREDS,
        )
        _, kwargs = session.request.call_args
        assert kwargs["params"] == {"cursor": "c"}

    def test_webhook_needs_hook_id(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.get_repo_webhook", OR, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_check_vulnerability_alerts(self):
        session = fake_session([FakeResponse(404, json_body={"message": "Not Found"})])
        result = _adapter(session).execute(
            "github.check_vulnerability_alerts", OR, CREDS
        )
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}{R}/vulnerability-alerts"
        assert result == {"enabled": False}

    def test_check_following_other_user(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter(session).execute(
            "github.check_following", {"username": "tom", "target_user": "amy"}, CREDS
        )
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}/users/tom/following/amy"
        assert result["following"] is True

    def test_check_blocked_user(self):
        session = fake_session([FakeResponse(404, json_body={"message": "Not Found"})])
        result = _adapter(session).execute(
            "github.check_blocked_user", {"username": "spam"}, CREDS
        )
        assert result == {"username": "spam", "blocked": False}

    def test_check_org_membership(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter(session).execute(
            "github.check_org_membership", {"org": "acme", "username": "amy"}, CREDS
        )
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}/orgs/acme/members/amy"
        assert result["member"] is True

    def test_check_collaborator(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter(session).execute(
            "github.check_collaborator", {**OR, "username": "bob"}, CREDS
        )
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}{R}/collaborators/bob"
        assert result["collaborator"] is True

    def test_add_existing_collaborator_returns_updated(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter(session).execute(
            "github.add_collaborator", {**OR, "username": "bob"}, CREDS
        )
        assert result == {"username": "bob", "invited": False, "updated": True}

    def test_create_repo_in_org(self):
        session = fake_session([FakeResponse(201, json_body={"full_name": "acme/r"})])
        _adapter(session).execute(
            "github.create_repo", {"name": "r", "org": "acme"}, CREDS
        )
        args, kwargs = session.request.call_args
        assert args[1] == f"{BASE}/orgs/acme/repos"
        assert "org" not in kwargs["json"]

    def test_merge_branch_up_to_date(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter(session).execute(
            "github.merge_branch", {**OR, "base": "main", "head": "main"}, CREDS
        )
        assert result == {"merged": False, "reason": "already up to date"}

    def test_compare_requires_three_dots(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.compare_commits", {**OR, "basehead": "a..b"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_merge_branch_conflict_maps_to_bad_request(self):
        session = fake_session(
            [FakeResponse(409, json_body={"message": "Merge conflict"})]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute(
                "github.merge_branch", {**OR, "base": "main", "head": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_check_repo_starred(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter(session).execute("github.check_repo_starred", OR, CREDS)
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}/user/starred/o/r"
        assert result == {"starred": True}

    def test_set_repo_subscription_needs_a_flag(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.set_repo_subscription", OR, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_check_gist_starred(self):
        session = fake_session([FakeResponse(404, json_body={"message": "Not Found"})])
        result = _adapter(session).execute(
            "github.check_gist_starred", {"gist_id": "g1"}, CREDS
        )
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}/gists/g1/star"
        assert result == {"gist_id": "g1", "starred": False}

    def test_create_git_ref_requires_full_ref(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "github.create_git_ref", {**OR, "ref": "heads/x", "sha": "s"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_git_ref_rejects_traversal(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.get_git_ref", {**OR, "ref": "heads/../x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_check_pull_merged(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter(session).execute(
            "github.check_pull_merged", {**OR, "number": 4}, CREDS
        )
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}{R}/pulls/4/merge"
        assert result == {"number": 4, "merged": True}

    def test_create_pull_needs_title_or_issue(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "github.create_pull", {**OR, "head": "a", "base": "b"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_request_reviewers_needs_someone(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.request_reviewers", {**OR, "number": 4}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_check_assignee_true_on_204(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter(session).execute(
            "github.check_assignee", {**OR, "assignee": "u"}, CREDS
        )
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}{R}/assignees/u"
        assert result == {"assignee": "u", "assignable": True}

    def test_check_assignee_false_on_404(self):
        session = fake_session([FakeResponse(404, json_body={"message": "nope"})])
        result = _adapter(session).execute(
            "github.check_assignee", {**OR, "assignee": "u"}, CREDS
        )
        assert result["assignable"] is False


class TestDownloads:
    def _redirect(self, url="https://logs.example.net/job/5?sig=abc"):
        return FakeResponse(302, headers={"Location": url})

    def test_get_job_logs_follows_redirect_without_token(self):
        session = fake_session(
            [self._redirect(), FakeResponse(200, content=b"step 1\nstep 2\nfailed\n")]
        )
        result = _adapter(session).execute(
            "github.get_job_logs", {**OR, "job_id": 5}, CREDS
        )
        first, second = session.request.call_args_list
        assert first.args == ("GET", f"{BASE}{R}/actions/jobs/5/logs")
        assert first.kwargs["allow_redirects"] is False
        assert first.kwargs["headers"]["Authorization"] == "Bearer ghp_test"
        assert second.args == ("GET", "https://logs.example.net/job/5?sig=abc")
        assert "Authorization" not in (second.kwargs.get("headers") or {})
        assert result == {
            "job_id": 5,
            "logs": "step 1\nstep 2\nfailed\n",
            "size": 21,
            "truncated": False,
        }

    def test_get_job_logs_returns_tail(self):
        session = fake_session(
            [self._redirect(), FakeResponse(200, content=b"0123456789")]
        )
        result = _adapter(session).execute(
            "github.get_job_logs", {**OR, "job_id": 5, "max_bytes": 4}, CREDS
        )
        assert result["logs"] == "6789"
        assert result["truncated"] is True
        assert result["size"] == 10

    def test_download_needs_https_location(self):
        session = fake_session([self._redirect("http://logs.example.net/x")])
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute("github.get_job_logs", {**OR, "job_id": 5}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_get_job_logs_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"message": "Not Found"})])
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute("github.get_job_logs", {**OR, "job_id": 5}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_get_workflow_run_logs_url(self):
        session = fake_session([self._redirect("https://pipelines.example.net/r.zip")])
        result = _adapter(session).execute(
            "github.get_workflow_run_logs_url", {**OR, "run_id": 9}, CREDS
        )
        args, kwargs = session.request.call_args
        assert args == ("GET", f"{BASE}{R}/actions/runs/9/logs")
        assert kwargs["allow_redirects"] is False
        assert result == {
            "run_id": 9,
            "download_url": "https://pipelines.example.net/r.zip",
            "expires_in_seconds": 60,
        }

    def test_get_artifact_download_url(self):
        session = fake_session([self._redirect("https://blob.example.net/a.zip")])
        result = _adapter(session).execute(
            "github.get_artifact_download_url", {**OR, "artifact_id": 3}, CREDS
        )
        args, _ = session.request.call_args
        assert args == ("GET", f"{BASE}{R}/actions/artifacts/3/zip")
        assert result["download_url"] == "https://blob.example.net/a.zip"
        assert result["artifact_id"] == 3

    def test_get_repo_archive_url(self):
        session = fake_session([self._redirect("https://codeload.example.net/t")])
        result = _adapter(session).execute(
            "github.get_repo_archive_url",
            {**OR, "format": "tarball", "ref": "release/1.0"},
            CREDS,
        )
        args, _ = session.request.call_args
        assert args == ("GET", f"{BASE}{R}/tarball/release/1.0")
        assert result == {
            "format": "tarball",
            "ref": "release/1.0",
            "download_url": "https://codeload.example.net/t",
            "expires_in_seconds": 300,
        }

    def test_get_repo_archive_url_default_branch(self):
        session = fake_session([self._redirect("https://codeload.example.net/z")])
        _adapter(session).execute("github.get_repo_archive_url", OR, CREDS)
        args, _ = session.request.call_args
        assert args == ("GET", f"{BASE}{R}/zipball")

    def test_get_repo_archive_url_rejects_format(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "github.get_repo_archive_url", {**OR, "format": "7z"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_upload_release_asset(self):
        asset = {"id": 4, "name": "app.zip", "size": 3, "state": "uploaded"}
        session = fake_session([FakeResponse(201, json_body=asset)])
        result = _adapter(session).execute(
            "github.upload_release_asset",
            {
                **OR,
                "release_id": 8,
                "name": "app.zip",
                "label": "App",
                "content": "YWJj",
                "content_type": "application/zip",
            },
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args == ("POST", f"https://uploads.github.com{R}/releases/8/assets")
        assert kwargs["params"] == {"name": "app.zip", "label": "App"}
        assert kwargs["data"] == b"abc"
        assert kwargs["headers"]["Content-Type"] == "application/zip"
        assert kwargs["headers"]["Authorization"] == "Bearer ghp_test"
        assert result["asset"]["id"] == 4
        assert result["asset"]["state"] == "uploaded"

    def test_upload_release_asset_enterprise_host(self):
        session = fake_session([FakeResponse(201, json_body={"id": 4})])
        adapter = GitHubAdapter(
            base_url="https://ghe.example.com/api/v3", session=session
        )
        adapter.execute(
            "github.upload_release_asset",
            {**OR, "release_id": 8, "name": "a.txt", "content": "YQ=="},
            CREDS,
        )
        args, kwargs = session.request.call_args
        assert args[1] == f"https://ghe.example.com/api/uploads{R}/releases/8/assets"
        assert kwargs["headers"]["Content-Type"] == "application/octet-stream"

    @pytest.mark.parametrize(
        "extra",
        [
            {"content": "not base64!"},
            {"content": "YWJj", "content_type": "text/plain\r\nX-Evil: 1"},
            {"content": "A" * 2796204},
        ],
    )
    def test_upload_release_asset_rejects_bad_input(self, extra):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "github.upload_release_asset",
                {**OR, "release_id": 8, "name": "a.bin", **extra},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestValidation:
    def test_path_traversal_rejected(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.get_label", {**OR, "name": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_owner_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter(session).execute(
            "github.list_labels", {"owner": "a/../b", "repo": "r"}, CREDS
        )
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}/repos/a%2F..%2Fb/r/labels"

    @pytest.mark.parametrize(
        "capability,extra",
        [
            ("github.get_issue", {}),
            ("github.create_issue_comment", {"body": "hi"}),
            ("github.get_pull", {}),
            ("github.merge_pull", {}),
        ],
    )
    def test_issue_number_traversal_is_escaped(self, capability, extra):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter(session).execute(
            capability,
            {**OR, "number": "7/../../../../evil-org/evil-repo/issues/7", **extra},
            CREDS,
        )
        args, _ = session.request.call_args
        assert args[1].startswith(f"{BASE}{R}/")
        assert "/../" not in args[1]
        assert "7%2F..%2F..%2F..%2F..%2Fevil-org%2Fevil-repo%2Fissues%2F7" in args[1]

    def test_legacy_owner_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter(session).execute(
            "github.get_issue", {"owner": "o/../x", "repo": "r", "number": 1}, CREDS
        )
        args, _ = session.request.call_args
        assert args[1] == f"{BASE}/repos/o%2F..%2Fx/r/issues/1"

    @pytest.mark.parametrize(
        "capability,extra",
        [
            ("github.get_file_contents", {}),
            ("github.create_or_update_file", {"message": "m", "content": "Yg=="}),
            ("github.delete_file", {"message": "m", "sha": "abc"}),
        ],
    )
    def test_contents_path_traversal_rejected(self, capability, extra):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                capability,
                {**OR, "path": "../../evil-org/evil-repo/contents/x", **extra},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_issue_requires_a_field(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("github.update_issue", {**OR, "number": 1}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_reprioritize_requires_anchor(self):
        adapter = _adapter(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "github.reprioritize_sub_issue",
                {**OR, "number": 1, "sub_issue_id": 2},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


_LEGACY_IDS = {
    "github.cancel_workflow_run",
    "github.create_deployment",
    "github.create_deployment_status",
    "github.create_gist",
    "github.create_issue",
    "github.create_issue_comment",
    "github.create_or_update_file",
    "github.create_pull_comment",
    "github.create_release",
    "github.create_review",
    "github.create_review_comment",
    "github.delete_file",
    "github.delete_gist",
    "github.dispatch_workflow",
    "github.get_authenticated_user",
    "github.get_commit",
    "github.get_file_contents",
    "github.get_gist",
    "github.get_issue",
    "github.get_pull",
    "github.get_release",
    "github.get_repo",
    "github.get_workflow_run",
    "github.list_branches",
    "github.list_commits",
    "github.list_deployments",
    "github.list_gists",
    "github.list_issues",
    "github.list_pulls",
    "github.list_releases",
    "github.list_repos",
    "github.list_review_comments",
    "github.list_workflow_run_jobs",
    "github.list_workflow_runs",
    "github.list_workflows",
    "github.merge_pull",
    "github.rerun_failed_jobs",
    "github.rerun_workflow_run",
    "github.search_code",
    "github.search_issues",
    "github.search_repositories",
    "github.update_gist",
    "github.update_pull",
}


def _walk_props(schema):
    for name, prop in (schema.get("properties") or {}).items():
        yield name, prop
        if prop.get("type") == "object":
            yield from _walk_props(prop)


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler(self):
        adapter = _adapter(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as e:
                assert "unknown capability" not in e.message, cap["capability_id"]

    def test_every_capability_is_in_a_scope_option(self):
        listed = set()
        for opt in CAPABILITIES[0]["scope_options"]:
            listed.update(opt["capabilities"])
        ids = {c["capability_id"] for c in CAPABILITIES}
        assert ids - listed == set()
        assert listed - ids == set()

    def test_capability_ids_are_unique(self):
        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_new_params_have_ui_copy(self):
        for cap in CAPABILITIES:
            if cap["capability_id"] in _LEGACY_IDS:
                continue
            for name, prop in _walk_props(cap["parameter_schema"]):
                desc = prop.get("description")
                assert desc, f"{cap['capability_id']}.{name} has no description"
                assert len(desc) <= 100, f"{cap['capability_id']}.{name}"
                assert "—" not in desc and "–" not in desc


# --- GraphQL ---


def _data(payload):
    return {"data": payload}


def _check_graphql(cap, params, responses, gets, operation, variables, expected):
    session = fake_session([FakeResponse(200, json_body=r) for r in responses])
    result = _adapter(session).execute(cap, params, CREDS)
    calls = session.request.call_args_list
    assert len(calls) == len(responses)
    for call, path in zip(calls, gets):
        assert call.args[:2] == ("GET", BASE + path)
    last = calls[-1]
    assert last.args[:2] == ("POST", f"{BASE}/graphql")
    body = last.kwargs["json"]
    assert operation in body["query"]
    for k, v in variables.items():
        assert body["variables"][k] == v
    for dotted, v in expected.items():
        assert _dig(result, dotted) == v


PR_NODE = {"node_id": "PR_1"}
_PULL_STATE = {"pullRequest": {"number": 5, "isDraft": False, "url": "u"}}
_THREADS_PAGE = {
    "totalCount": 1,
    "pageInfo": {"hasNextPage": True, "endCursor": "c2"},
    "nodes": [
        {
            "id": "PRRT_1",
            "isResolved": False,
            "resolvedBy": None,
            "comments": {
                "totalCount": 2,
                "nodes": [{"databaseId": 7, "author": {"login": "amy"}}],
            },
        }
    ],
}

# (capability, params, responses, rest_gets, operation, variables, expected)
PULL_GRAPHQL_CASES = [
    (
        "github.mark_pull_ready_for_review",
        {**OR, "number": 5},
        [PR_NODE, _data({"markPullRequestReadyForReview": _PULL_STATE})],
        [f"{R}/pulls/5"],
        "markPullRequestReadyForReview(input: $input)",
        {"input": {"pullRequestId": "PR_1"}},
        {"pull.is_draft": False},
    ),
    (
        "github.convert_pull_to_draft",
        {**OR, "number": 5},
        [PR_NODE, _data({"convertPullRequestToDraft": _PULL_STATE})],
        [f"{R}/pulls/5"],
        "convertPullRequestToDraft(input: $input)",
        {"input": {"pullRequestId": "PR_1"}},
        {"pull.number": 5},
    ),
    (
        "github.enable_pull_auto_merge",
        {
            **OR,
            "number": 5,
            "merge_method": "squash",
            "commit_title": "t",
            "expected_head_sha": "abc",
        },
        [
            PR_NODE,
            _data(
                {
                    "enablePullRequestAutoMerge": {
                        "pullRequest": {
                            "number": 5,
                            "autoMergeRequest": {
                                "mergeMethod": "SQUASH",
                                "enabledBy": {"login": "amy"},
                            },
                        }
                    }
                }
            ),
        ],
        [f"{R}/pulls/5"],
        "enablePullRequestAutoMerge(input: $input)",
        {
            "input": {
                "pullRequestId": "PR_1",
                "mergeMethod": "SQUASH",
                "commitHeadline": "t",
                "expectedHeadOid": "abc",
            }
        },
        {
            "pull.auto_merge_request.merge_method": "SQUASH",
            "pull.auto_merge_request.enabled_by": "amy",
        },
    ),
    (
        "github.disable_pull_auto_merge",
        {**OR, "number": 5},
        [
            PR_NODE,
            _data(
                {
                    "disablePullRequestAutoMerge": {
                        "pullRequest": {"number": 5, "autoMergeRequest": None}
                    }
                }
            ),
        ],
        [f"{R}/pulls/5"],
        "disablePullRequestAutoMerge(input: $input)",
        {"input": {"pullRequestId": "PR_1"}},
        {"pull.auto_merge_request": None},
    ),
    (
        "github.enqueue_pull",
        {**OR, "number": 5, "jump": True},
        [
            PR_NODE,
            _data(
                {
                    "enqueuePullRequest": {
                        "mergeQueueEntry": {"id": "MQE_1", "position": 0}
                    }
                }
            ),
        ],
        [f"{R}/pulls/5"],
        "enqueuePullRequest(input: $input)",
        {"input": {"pullRequestId": "PR_1", "jump": True}},
        {"merge_queue_entry.position": 0},
    ),
    (
        "github.dequeue_pull",
        {**OR, "number": 5},
        [
            PR_NODE,
            _data(
                {
                    "dequeuePullRequest": {
                        "mergeQueueEntry": {"id": "MQE_1", "state": "QUEUED"}
                    }
                }
            ),
        ],
        [f"{R}/pulls/5"],
        "dequeuePullRequest(input: $input)",
        {"input": {"id": "PR_1"}},
        {"merge_queue_entry.id": "MQE_1"},
    ),
    (
        "github.get_merge_queue",
        {**OR, "branch": "main", "per_page": 10},
        [
            _data(
                {
                    "repository": {
                        "mergeQueue": {
                            "id": "MQ_1",
                            "nextEntryEstimatedTimeToMerge": 60,
                            "entries": {
                                "totalCount": 1,
                                "pageInfo": {"hasNextPage": False, "endCursor": "c"},
                                "nodes": [
                                    {
                                        "position": 0,
                                        "enqueuer": {"login": "amy"},
                                        "pullRequest": {"number": 5},
                                    }
                                ],
                            },
                        }
                    }
                }
            )
        ],
        [],
        "mergeQueue(branch: $branch)",
        {"owner": "o", "name": "r", "branch": "main", "first": 10, "after": None},
        {
            "merge_queue.next_entry_estimated_time_to_merge": 60,
            "entries.0.enqueuer": "amy",
            "entries.0.pull_request.number": 5,
            "total_count": 1,
            "next_cursor": None,
        },
    ),
    (
        "github.list_pull_review_threads",
        {**OR, "number": 5, "after": "c1"},
        [_data({"repository": {"pullRequest": {"reviewThreads": _THREADS_PAGE}}})],
        [],
        "reviewThreads(first: $first, after: $after)",
        {"number": 5, "first": 30, "after": "c1"},
        {
            "threads.0.id": "PRRT_1",
            "threads.0.comments.total_count": 2,
            "threads.0.comments.nodes.0.author": "amy",
            "next_cursor": "c2",
        },
    ),
    (
        "github.resolve_review_thread",
        {"thread_id": "PRRT_1"},
        [
            _data(
                {
                    "resolveReviewThread": {
                        "thread": {"id": "PRRT_1", "isResolved": True}
                    }
                }
            )
        ],
        [],
        "resolveReviewThread(input: $input)",
        {"input": {"threadId": "PRRT_1"}},
        {"thread.is_resolved": True},
    ),
    (
        "github.unresolve_review_thread",
        {"thread_id": "PRRT_1"},
        [
            _data(
                {
                    "unresolveReviewThread": {
                        "thread": {"id": "PRRT_1", "isResolved": False}
                    }
                }
            )
        ],
        [],
        "unresolveReviewThread(input: $input)",
        {"input": {"threadId": "PRRT_1"}},
        {"thread.is_resolved": False},
    ),
    (
        "github.mark_pull_file_viewed",
        {**OR, "number": 5, "path": "src/a.py"},
        [PR_NODE, _data({"markFileAsViewed": {"pullRequest": {"number": 5}}})],
        [f"{R}/pulls/5"],
        "markFileAsViewed(input: $input)",
        {"input": {"pullRequestId": "PR_1", "path": "src/a.py"}},
        {"viewed": True, "path": "src/a.py"},
    ),
    (
        "github.unmark_pull_file_viewed",
        {**OR, "number": 5, "path": "src/a.py"},
        [PR_NODE, _data({"unmarkFileAsViewed": {"pullRequest": {"number": 5}}})],
        [f"{R}/pulls/5"],
        "unmarkFileAsViewed(input: $input)",
        {"input": {"pullRequestId": "PR_1", "path": "src/a.py"}},
        {"viewed": False},
    ),
    (
        "github.revert_pull",
        {**OR, "number": 5, "draft": True},
        [
            PR_NODE,
            _data(
                {
                    "revertPullRequest": {
                        "revertPullRequest": {"number": 9, "isDraft": True}
                    }
                }
            ),
        ],
        [f"{R}/pulls/5"],
        "revertPullRequest(input: $input)",
        {"input": {"pullRequestId": "PR_1", "draft": True}},
        {"pull.number": 9, "pull.is_draft": True},
    ),
    (
        "github.list_pull_closing_issues",
        {**OR, "number": 5, "user_linked_only": True},
        [
            _data(
                {
                    "repository": {
                        "pullRequest": {
                            "closingIssuesReferences": {
                                "totalCount": 1,
                                "pageInfo": {"hasNextPage": False},
                                "nodes": [
                                    {
                                        "number": 3,
                                        "repository": {"nameWithOwner": "o/r"},
                                    }
                                ],
                            }
                        }
                    }
                }
            )
        ],
        [],
        "closingIssuesReferences(",
        {"number": 5, "userLinkedOnly": True},
        {"issues.0.number": 3, "issues.0.repository.name_with_owner": "o/r"},
    ),
]


@pytest.mark.parametrize(
    "cap,params,responses,gets,operation,variables,expected",
    PULL_GRAPHQL_CASES,
    ids=[c[0] for c in PULL_GRAPHQL_CASES],
)
def test_pull_graphql(cap, params, responses, gets, operation, variables, expected):
    _check_graphql(cap, params, responses, gets, operation, variables, expected)


class TestGraphQL:
    @pytest.mark.parametrize(
        "kind,code",
        [
            ("NOT_FOUND", NOT_FOUND),
            ("FORBIDDEN", INVALID_TOKEN),
            ("INSUFFICIENT_SCOPES", INVALID_TOKEN),
            ("RATE_LIMITED", RATE_LIMITED),
            ("UNPROCESSABLE", BAD_REQUEST),
        ],
    )
    def test_errors_are_mapped(self, kind, code):
        body = {"data": None, "errors": [{"type": kind, "message": "boom"}]}
        session = fake_session([FakeResponse(200, json_body=body)])
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute(
                "github.resolve_review_thread", {"thread_id": "T"}, CREDS
            )
        assert exc.value.code == code
        assert exc.value.message == "boom"

    def test_rate_limit_is_retryable(self):
        body = {"errors": [{"type": "RATE_LIMITED", "message": "slow down"}]}
        session = fake_session([FakeResponse(200, json_body=body)])
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute(
                "github.resolve_review_thread", {"thread_id": "T"}, CREDS
            )
        assert exc.value.retryable is True

    def test_missing_repository_is_not_found(self):
        session = fake_session(
            [FakeResponse(200, json_body=_data({"repository": None}))]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute(
                "github.list_pull_review_threads", {**OR, "number": 1}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_merge_queue_absent(self):
        session = fake_session(
            [FakeResponse(200, json_body=_data({"repository": {"mergeQueue": None}}))]
        )
        result = _adapter(session).execute("github.get_merge_queue", OR, CREDS)
        assert result == {"merge_queue": None, "entries": [], "next_cursor": None}

    def test_unset_inputs_are_not_sent(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=PR_NODE),
                FakeResponse(200, json_body=_data({"enqueuePullRequest": {}})),
            ]
        )
        _adapter(session).execute("github.enqueue_pull", {**OR, "number": 5}, CREDS)
        sent = session.request.call_args.kwargs["json"]["variables"]["input"]
        assert sent == {"pullRequestId": "PR_1"}

    def test_thread_id_required(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter(fake_session([])).execute(
                "github.resolve_review_thread", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


ISSUE_NODE = {"node_id": "I_1"}
_ISSUE_STATE = {"issue": {"number": 5, "isPinned": True}}

ISSUE_GRAPHQL_CASES = [
    (
        "github.transfer_issue",
        {**OR, "number": 5, "target_owner": "o", "target_repo": "t"},
        [
            ISSUE_NODE,
            {"node_id": "R_2"},
            _data(
                {
                    "transferIssue": {
                        "issue": {
                            "number": 1,
                            "repository": {"nameWithOwner": "o/t"},
                        }
                    }
                }
            ),
        ],
        [f"{R}/issues/5", "/repos/o/t"],
        "transferIssue(input: $input)",
        {"input": {"issueId": "I_1", "repositoryId": "R_2"}},
        {"issue.repository.name_with_owner": "o/t"},
    ),
    (
        "github.delete_issue",
        {**OR, "number": 5},
        [ISSUE_NODE, _data({"deleteIssue": {"repository": {"nameWithOwner": "o/r"}}})],
        [f"{R}/issues/5"],
        "deleteIssue(input: $input)",
        {"input": {"issueId": "I_1"}},
        {"deleted": True},
    ),
    (
        "github.pin_issue",
        {**OR, "number": 5},
        [ISSUE_NODE, _data({"pinIssue": _ISSUE_STATE})],
        [f"{R}/issues/5"],
        "pinIssue(input: $input)",
        {"input": {"issueId": "I_1"}},
        {"issue.is_pinned": True},
    ),
    (
        "github.unpin_issue",
        {**OR, "number": 5},
        [ISSUE_NODE, _data({"unpinIssue": {"issue": {"isPinned": False}}})],
        [f"{R}/issues/5"],
        "unpinIssue(input: $input)",
        {"input": {"issueId": "I_1"}},
        {"issue.is_pinned": False},
    ),
    (
        "github.list_pinned_issues",
        {**OR, "per_page": 3},
        [
            _data(
                {
                    "repository": {
                        "pinnedIssues": {
                            "totalCount": 1,
                            "pageInfo": {"hasNextPage": False},
                            "nodes": [
                                {
                                    "pinnedBy": {"login": "amy"},
                                    "issue": {"number": 5},
                                }
                            ],
                        }
                    }
                }
            )
        ],
        [],
        "pinnedIssues(first: $first, after: $after)",
        {"first": 3},
        {"pinned_issues.0.pinned_by": "amy", "pinned_issues.0.issue.number": 5},
    ),
    (
        "github.list_issue_linked_branches",
        {**OR, "number": 5},
        [
            _data(
                {
                    "repository": {
                        "issue": {
                            "linkedBranches": {
                                "pageInfo": {"hasNextPage": False},
                                "nodes": [{"id": "LB_1", "ref": {"name": "5-fix-bug"}}],
                            }
                        }
                    }
                }
            )
        ],
        [],
        "linkedBranches(first: $first, after: $after)",
        {"number": 5},
        {"linked_branches.0.id": "LB_1", "linked_branches.0.ref.name": "5-fix-bug"},
    ),
    (
        "github.create_issue_linked_branch",
        {**OR, "number": 5, "sha": "abc", "name": "fix"},
        [
            ISSUE_NODE,
            _data(
                {
                    "createLinkedBranch": {
                        "linkedBranch": {"id": "LB_1", "ref": {"name": "fix"}}
                    }
                }
            ),
        ],
        [f"{R}/issues/5"],
        "createLinkedBranch(input: $input)",
        {"input": {"issueId": "I_1", "oid": "abc", "name": "fix"}},
        {"linked_branch.id": "LB_1"},
    ),
    (
        "github.create_issue_linked_branch",
        {**OR, "number": 5, "sha": "abc", "target_owner": "o", "target_repo": "t"},
        [
            ISSUE_NODE,
            {"node_id": "R_2"},
            _data({"createLinkedBranch": {"linkedBranch": {"id": "LB_2"}}}),
        ],
        [f"{R}/issues/5", "/repos/o/t"],
        "createLinkedBranch(input: $input)",
        {"input": {"issueId": "I_1", "oid": "abc", "repositoryId": "R_2"}},
        {"linked_branch.id": "LB_2"},
    ),
    (
        "github.delete_issue_linked_branch",
        {"linked_branch_id": "LB_1"},
        [_data({"deleteLinkedBranch": {"issue": {"number": 5}}})],
        [],
        "deleteLinkedBranch(input: $input)",
        {"input": {"linkedBranchId": "LB_1"}},
        {"deleted": True},
    ),
    (
        "github.mark_issue_duplicate",
        {**OR, "number": 5, "duplicate_of": 2},
        [
            ISSUE_NODE,
            {"node_id": "I_2"},
            _data(
                {
                    "closeIssue": {
                        "issue": {
                            "number": 5,
                            "state": "CLOSED",
                            "stateReason": "DUPLICATE",
                        }
                    }
                }
            ),
        ],
        [f"{R}/issues/5", f"{R}/issues/2"],
        "closeIssue(input: $input)",
        {
            "input": {
                "issueId": "I_1",
                "stateReason": "DUPLICATE",
                "duplicateIssueId": "I_2",
            }
        },
        {"issue.state_reason": "DUPLICATE"},
    ),
    (
        "github.unmark_issue_duplicate",
        {**OR, "number": 5, "duplicate_of": 2},
        [
            ISSUE_NODE,
            {"node_id": "I_2"},
            _data(
                {
                    "unmarkIssueAsDuplicate": {
                        "duplicate": {"number": 5, "state": "OPEN"}
                    }
                }
            ),
        ],
        [f"{R}/issues/5", f"{R}/issues/2"],
        "unmarkIssueAsDuplicate(input: $input)",
        {"input": {"duplicateId": "I_1", "canonicalId": "I_2"}},
        {"issue.state": "OPEN"},
    ),
    (
        "github.set_issue_subscription",
        {**OR, "number": 5, "state": "ignored"},
        [
            ISSUE_NODE,
            _data(
                {
                    "updateSubscription": {
                        "subscribable": {"viewerSubscription": "IGNORED"}
                    }
                }
            ),
        ],
        [f"{R}/issues/5"],
        "updateSubscription(input: $input)",
        {"input": {"subscribableId": "I_1", "state": "IGNORED"}},
        {"subscription.viewer_subscription": "IGNORED"},
    ),
    (
        "github.list_issue_templates",
        OR,
        [
            _data(
                {
                    "repository": {
                        "issueTemplates": [
                            {
                                "name": "Bug",
                                "labels": {"nodes": [{"name": "bug"}]},
                                "assignees": {"nodes": [{"login": "amy"}]},
                            }
                        ]
                    }
                }
            )
        ],
        [],
        "issueTemplates",
        {"owner": "o", "name": "r"},
        {
            "issue_templates.0.name": "Bug",
            "issue_templates.0.labels.0.name": "bug",
            "issue_templates.0.assignees.0": "amy",
        },
    ),
    (
        "github.list_pull_templates",
        OR,
        [
            _data(
                {
                    "repository": {
                        "pullRequestTemplates": [
                            {"filename": "PULL_REQUEST_TEMPLATE.md", "body": "x"}
                        ]
                    }
                }
            )
        ],
        [],
        "pullRequestTemplates",
        {"owner": "o"},
        {"pull_templates.0.filename": "PULL_REQUEST_TEMPLATE.md"},
    ),
    (
        "github.minimize_comment",
        {**OR, "comment_type": "review", "comment_id": 8, "reason": "off_topic"},
        [
            {"node_id": "PRRC_8"},
            _data(
                {
                    "minimizeComment": {
                        "minimizedComment": {
                            "isMinimized": True,
                            "minimizedReason": "off-topic",
                        }
                    }
                }
            ),
        ],
        [f"{R}/pulls/comments/8"],
        "minimizeComment(input: $input)",
        {"input": {"subjectId": "PRRC_8", "classifier": "OFF_TOPIC"}},
        {"comment.is_minimized": True},
    ),
    (
        "github.unminimize_comment",
        {**OR, "comment_type": "issue", "comment_id": 8},
        [
            {"node_id": "IC_8"},
            _data(
                {"unminimizeComment": {"unminimizedComment": {"isMinimized": False}}}
            ),
        ],
        [f"{R}/issues/comments/8"],
        "unminimizeComment(input: $input)",
        {"input": {"subjectId": "IC_8"}},
        {"comment.is_minimized": False},
    ),
    (
        "github.unminimize_comment",
        {**OR, "comment_type": "commit", "comment_id": 8},
        [
            {"node_id": "CC_8"},
            _data(
                {"unminimizeComment": {"unminimizedComment": {"isMinimized": False}}}
            ),
        ],
        [f"{R}/comments/8"],
        "unminimizeComment(input: $input)",
        {"input": {"subjectId": "CC_8"}},
        {"comment.is_minimized": False},
    ),
]


@pytest.mark.parametrize(
    "cap,params,responses,gets,operation,variables,expected",
    ISSUE_GRAPHQL_CASES,
    ids=[c[0] for c in ISSUE_GRAPHQL_CASES],
)
def test_issue_graphql(cap, params, responses, gets, operation, variables, expected):
    _check_graphql(cap, params, responses, gets, operation, variables, expected)


class TestIssueGraphQL:
    def test_unknown_comment_type_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter(fake_session([])).execute(
                "github.unminimize_comment",
                {**OR, "comment_type": "gist", "comment_id": 1},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_transfer_target_is_escaped(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=ISSUE_NODE),
                FakeResponse(200, json_body={"node_id": "R_2"}),
                FakeResponse(200, json_body=_data({"transferIssue": {}})),
            ]
        )
        _adapter(session).execute(
            "github.transfer_issue",
            {**OR, "number": 5, "target_owner": "a/..", "target_repo": "t"},
            CREDS,
        )
        assert session.request.call_args_list[1].args[1] == f"{BASE}/repos/a%2F../t"


DISC_ID = _data({"repository": {"discussion": {"id": "D_1"}}})
DISC = {**OR, "number": 4}
_DISC_STATE = {"discussion": {"number": 4, "closed": True, "stateReason": "RESOLVED"}}
_COMMENTS_PAGE = {
    "totalCount": 1,
    "pageInfo": {"hasNextPage": True, "endCursor": "c9"},
    "nodes": [
        {
            "id": "DC_1",
            "databaseId": 11,
            "isAnswer": False,
            "author": {"login": "amy"},
            "replies": {"totalCount": 2},
        }
    ],
}

DISCUSSION_GRAPHQL_CASES = [
    (
        "github.list_discussion_categories",
        OR,
        [
            _data(
                {
                    "repository": {
                        "discussionCategories": {
                            "totalCount": 1,
                            "pageInfo": {"hasNextPage": False},
                            "nodes": [{"id": "DIC_1", "isAnswerable": True}],
                        }
                    }
                }
            )
        ],
        [],
        "discussionCategories(first: $first, after: $after)",
        {"owner": "o", "name": "r", "first": 30},
        {"categories.0.id": "DIC_1", "categories.0.is_answerable": True},
    ),
    (
        "github.list_discussions",
        {
            **OR,
            "category_id": "DIC_1",
            "answered": False,
            "states": ["open"],
            "sort": "created_at",
        },
        [
            _data(
                {
                    "repository": {
                        "discussions": {
                            "totalCount": 1,
                            "pageInfo": {"hasNextPage": False},
                            "nodes": [
                                {
                                    "number": 4,
                                    "author": {"login": "amy"},
                                    "comments": {"totalCount": 3},
                                }
                            ],
                        }
                    }
                }
            )
        ],
        [],
        "discussions(",
        {
            "categoryId": "DIC_1",
            "answered": False,
            "states": ["OPEN"],
            "orderBy": {"field": "CREATED_AT", "direction": "DESC"},
        },
        {
            "discussions.0.author": "amy",
            "discussions.0.comments.total_count": 3,
            "total_count": 1,
        },
    ),
    (
        "github.get_discussion",
        DISC,
        [
            _data(
                {
                    "repository": {
                        "discussion": {
                            "number": 4,
                            "isAnswered": True,
                            "answer": {"id": "DC_1", "author": {"login": "bo"}},
                            "labels": {"nodes": [{"name": "q"}]},
                            "poll": {
                                "options": {"nodes": [{"id": "PO_1", "option": "A"}]}
                            },
                        }
                    }
                }
            )
        ],
        [],
        "discussion(number: $number)",
        {"number": 4},
        {
            "discussion.answer.author": "bo",
            "discussion.labels.0.name": "q",
            "discussion.poll.options.0.id": "PO_1",
        },
    ),
    (
        "github.create_discussion",
        {**OR, "category_id": "DIC_1", "title": "Hi", "body": "There"},
        [
            {"node_id": "R_1"},
            _data({"createDiscussion": {"discussion": {"id": "D_9", "number": 9}}}),
        ],
        [R],
        "createDiscussion(input: $input)",
        {
            "input": {
                "repositoryId": "R_1",
                "categoryId": "DIC_1",
                "title": "Hi",
                "body": "There",
            }
        },
        {"discussion.number": 9},
    ),
    (
        "github.update_discussion",
        {**DISC, "title": "New"},
        [DISC_ID, _data({"updateDiscussion": {"discussion": {"title": "New"}}})],
        [],
        "updateDiscussion(input: $input)",
        {"input": {"discussionId": "D_1", "title": "New"}},
        {"discussion.title": "New"},
    ),
    (
        "github.delete_discussion",
        DISC,
        [DISC_ID, _data({"deleteDiscussion": {"discussion": {"number": 4}}})],
        [],
        "deleteDiscussion(input: $input)",
        {"input": {"id": "D_1"}},
        {"deleted": True},
    ),
    (
        "github.close_discussion",
        {**DISC, "reason": "outdated"},
        [DISC_ID, _data({"closeDiscussion": _DISC_STATE})],
        [],
        "closeDiscussion(input: $input)",
        {"input": {"discussionId": "D_1", "reason": "OUTDATED"}},
        {"discussion.closed": True},
    ),
    (
        "github.reopen_discussion",
        DISC,
        [DISC_ID, _data({"reopenDiscussion": {"discussion": {"closed": False}}})],
        [],
        "reopenDiscussion(input: $input)",
        {"input": {"discussionId": "D_1"}},
        {"discussion.closed": False},
    ),
    (
        "github.lock_discussion",
        {**DISC, "lock_reason": "too_heated"},
        [
            DISC_ID,
            _data(
                {
                    "lockLockable": {
                        "lockedRecord": {
                            "locked": True,
                            "activeLockReason": "TOO_HEATED",
                        }
                    }
                }
            ),
        ],
        [],
        "lockLockable(input: $input)",
        {"input": {"lockableId": "D_1", "lockReason": "TOO_HEATED"}},
        {"discussion.active_lock_reason": "TOO_HEATED"},
    ),
    (
        "github.unlock_discussion",
        DISC,
        [DISC_ID, _data({"unlockLockable": {"unlockedRecord": {"locked": False}}})],
        [],
        "unlockLockable(input: $input)",
        {"input": {"lockableId": "D_1"}},
        {"discussion.locked": False},
    ),
    (
        "github.list_discussion_comments",
        {**DISC, "per_page": 5},
        [_data({"repository": {"discussion": {"comments": _COMMENTS_PAGE}}})],
        [],
        "comments(first: $first, after: $after)",
        {"number": 4, "first": 5},
        {
            "comments.0.id": "DC_1",
            "comments.0.replies.total_count": 2,
            "next_cursor": "c9",
        },
    ),
    (
        "github.list_discussion_comment_replies",
        {"comment_id": "DC_1"},
        [_data({"node": {"replies": _COMMENTS_PAGE}})],
        [],
        "... on DiscussionComment",
        {"id": "DC_1"},
        {"replies.0.author": "amy"},
    ),
    (
        "github.add_discussion_comment",
        {**DISC, "body": "hi", "reply_to_id": "DC_1"},
        [DISC_ID, _data({"addDiscussionComment": {"comment": {"id": "DC_2"}}})],
        [],
        "addDiscussionComment(input: $input)",
        {"input": {"discussionId": "D_1", "body": "hi", "replyToId": "DC_1"}},
        {"comment.id": "DC_2"},
    ),
    (
        "github.update_discussion_comment",
        {"comment_id": "DC_1", "body": "edit"},
        [_data({"updateDiscussionComment": {"comment": {"body": "edit"}}})],
        [],
        "updateDiscussionComment(input: $input)",
        {"input": {"commentId": "DC_1", "body": "edit"}},
        {"comment.body": "edit"},
    ),
    (
        "github.delete_discussion_comment",
        {"comment_id": "DC_1"},
        [_data({"deleteDiscussionComment": {"comment": {"id": "DC_1"}}})],
        [],
        "deleteDiscussionComment(input: $input)",
        {"input": {"id": "DC_1"}},
        {"deleted": True},
    ),
    (
        "github.mark_discussion_answer",
        {"comment_id": "DC_1"},
        [
            _data(
                {"markDiscussionCommentAsAnswer": {"discussion": {"isAnswered": True}}}
            )
        ],
        [],
        "markDiscussionCommentAsAnswer(input: $input)",
        {"input": {"id": "DC_1"}},
        {"discussion.is_answered": True},
    ),
    (
        "github.unmark_discussion_answer",
        {"comment_id": "DC_1"},
        [
            _data(
                {
                    "unmarkDiscussionCommentAsAnswer": {
                        "discussion": {"isAnswered": False}
                    }
                }
            )
        ],
        [],
        "unmarkDiscussionCommentAsAnswer(input: $input)",
        {"input": {"id": "DC_1"}},
        {"discussion.is_answered": False},
    ),
    (
        "github.upvote_discussion",
        DISC,
        [
            DISC_ID,
            _data(
                {"addUpvote": {"subject": {"upvoteCount": 3, "viewerHasUpvoted": True}}}
            ),
        ],
        [],
        "addUpvote(input: $input)",
        {"input": {"subjectId": "D_1"}},
        {"upvotes.upvote_count": 3},
    ),
    (
        "github.remove_discussion_upvote",
        DISC,
        [DISC_ID, _data({"removeUpvote": {"subject": {"upvoteCount": 2}}})],
        [],
        "removeUpvote(input: $input)",
        {"input": {"subjectId": "D_1"}},
        {"upvotes.upvote_count": 2},
    ),
    (
        "github.upvote_discussion_comment",
        {"comment_id": "DC_1"},
        [_data({"addUpvote": {"subject": {"upvoteCount": 1}}})],
        [],
        "addUpvote(input: $input)",
        {"input": {"subjectId": "DC_1"}},
        {"upvotes.upvote_count": 1},
    ),
    (
        "github.remove_discussion_comment_upvote",
        {"comment_id": "DC_1"},
        [_data({"removeUpvote": {"subject": {"upvoteCount": 0}}})],
        [],
        "removeUpvote(input: $input)",
        {"input": {"subjectId": "DC_1"}},
        {"upvotes.upvote_count": 0},
    ),
    (
        "github.add_discussion_reaction",
        {**DISC, "content": "+1"},
        [
            DISC_ID,
            _data(
                {
                    "addReaction": {
                        "reaction": {"content": "THUMBS_UP"},
                        "subject": {"id": "D_1"},
                    }
                }
            ),
        ],
        [],
        "addReaction(input: $input)",
        {"input": {"subjectId": "D_1", "content": "THUMBS_UP"}},
        {"reaction.content": "THUMBS_UP", "subject_id": "D_1"},
    ),
    (
        "github.remove_discussion_reaction",
        {**DISC, "content": "heart"},
        [DISC_ID, _data({"removeReaction": {"reaction": {"content": "HEART"}}})],
        [],
        "removeReaction(input: $input)",
        {"input": {"subjectId": "D_1", "content": "HEART"}},
        {"reaction.content": "HEART"},
    ),
    (
        "github.add_discussion_comment_reaction",
        {"comment_id": "DC_1", "content": "rocket"},
        [_data({"addReaction": {"reaction": {"content": "ROCKET"}}})],
        [],
        "addReaction(input: $input)",
        {"input": {"subjectId": "DC_1", "content": "ROCKET"}},
        {"subject_id": "DC_1"},
    ),
    (
        "github.remove_discussion_comment_reaction",
        {"comment_id": "DC_1", "content": "-1"},
        [_data({"removeReaction": {"reaction": {"content": "THUMBS_DOWN"}}})],
        [],
        "removeReaction(input: $input)",
        {"input": {"subjectId": "DC_1", "content": "THUMBS_DOWN"}},
        {"reaction.content": "THUMBS_DOWN"},
    ),
    (
        "github.vote_discussion_poll",
        {"poll_option_id": "PO_1"},
        [
            _data(
                {
                    "addDiscussionPollVote": {
                        "pollOption": {"id": "PO_1", "totalVoteCount": 5}
                    }
                }
            )
        ],
        [],
        "addDiscussionPollVote(input: $input)",
        {"input": {"pollOptionId": "PO_1"}},
        {"poll_option.total_vote_count": 5},
    ),
    (
        "github.minimize_discussion_comment",
        {"comment_id": "DC_1", "reason": "spam"},
        [_data({"minimizeComment": {"minimizedComment": {"isMinimized": True}}})],
        [],
        "minimizeComment(input: $input)",
        {"input": {"subjectId": "DC_1", "classifier": "SPAM"}},
        {"comment.is_minimized": True},
    ),
    (
        "github.unminimize_discussion_comment",
        {"comment_id": "DC_1"},
        [_data({"unminimizeComment": {"unminimizedComment": {"isMinimized": False}}})],
        [],
        "unminimizeComment(input: $input)",
        {"input": {"subjectId": "DC_1"}},
        {"comment.is_minimized": False},
    ),
    (
        "github.set_discussion_subscription",
        {**DISC, "state": "subscribed"},
        [
            DISC_ID,
            _data(
                {
                    "updateSubscription": {
                        "subscribable": {"viewerSubscription": "SUBSCRIBED"}
                    }
                }
            ),
        ],
        [],
        "updateSubscription(input: $input)",
        {"input": {"subscribableId": "D_1", "state": "SUBSCRIBED"}},
        {"subscription.viewer_subscription": "SUBSCRIBED"},
    ),
]


@pytest.mark.parametrize(
    "cap,params,responses,gets,operation,variables,expected",
    DISCUSSION_GRAPHQL_CASES,
    ids=[c[0] for c in DISCUSSION_GRAPHQL_CASES],
)
def test_discussion_graphql(
    cap, params, responses, gets, operation, variables, expected
):
    _check_graphql(cap, params, responses, gets, operation, variables, expected)


class TestDiscussionGraphQL:
    def test_missing_discussion_is_not_found(self):
        session = fake_session(
            [FakeResponse(200, json_body=_data({"repository": {"discussion": None}}))]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute("github.close_discussion", DISC, CREDS)
        assert exc.value.code == NOT_FOUND
        assert len(session.request.call_args_list) == 1

    def test_update_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter(fake_session([])).execute("github.update_discussion", DISC, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_unknown_reaction_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter(fake_session([])).execute(
                "github.add_discussion_comment_reaction",
                {"comment_id": "DC_1", "content": "party"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_without_order_sends_null(self):
        session = fake_session(
            [FakeResponse(200, json_body=_data({"repository": {"discussions": {}}}))]
        )
        result = _adapter(session).execute("github.list_discussions", OR, CREDS)
        variables = session.request.call_args.kwargs["json"]["variables"]
        assert variables["orderBy"] is None and variables["states"] is None
        assert result == {"discussions": [], "next_cursor": None}


PROJ = {"owner": "acme", "owner_type": "organization", "project_number": 3}
UPROJ = {"owner": "amy", "owner_type": "user", "project_number": 3}
P = "/orgs/acme/projectsV2/3"
PVT = {"node_id": "PVT_1"}
PVTI = {"node_id": "PVTI_1"}
PVTF = {"node_id": "PVTF_1"}
_PROJECT = {"projectV2": {"id": "PVT_1", "number": 3, "title": "Roadmap"}}

PROJECT_GRAPHQL_CASES = [
    (
        "github.create_project",
        {"owner": "acme", "owner_type": "organization", "title": "Roadmap"},
        [{"node_id": "O_1"}, _data({"createProjectV2": _PROJECT})],
        ["/orgs/acme"],
        "createProjectV2(input: $input)",
        {"input": {"ownerId": "O_1", "title": "Roadmap"}},
        {"project.number": 3},
    ),
    (
        "github.create_project",
        {"owner": "amy", "owner_type": "user", "title": "Roadmap"},
        [{"node_id": "U_1"}, _data({"createProjectV2": _PROJECT})],
        ["/users/amy"],
        "createProjectV2(input: $input)",
        {"input": {"ownerId": "U_1", "title": "Roadmap"}},
        {"project.title": "Roadmap"},
    ),
    (
        "github.update_project",
        {**PROJ, "short_description": "Q3", "public": False},
        [PVT, _data({"updateProjectV2": _PROJECT})],
        [P],
        "updateProjectV2(input: $input)",
        {"input": {"projectId": "PVT_1", "shortDescription": "Q3", "public": False}},
        {"project.id": "PVT_1"},
    ),
    (
        "github.delete_project",
        UPROJ,
        [PVT, _data({"deleteProjectV2": _PROJECT})],
        ["/users/amy/projectsV2/3"],
        "deleteProjectV2(input: $input)",
        {"input": {"projectId": "PVT_1"}},
        {"deleted": True},
    ),
    (
        "github.copy_project",
        {
            **PROJ,
            "target_owner": "amy",
            "target_owner_type": "user",
            "title": "Copy",
            "include_draft_issues": True,
        },
        [PVT, {"node_id": "U_1"}, _data({"copyProjectV2": _PROJECT})],
        [P, "/users/amy"],
        "copyProjectV2(input: $input)",
        {
            "input": {
                "projectId": "PVT_1",
                "ownerId": "U_1",
                "title": "Copy",
                "includeDraftIssues": True,
            }
        },
        {"project.number": 3},
    ),
    (
        "github.mark_project_template",
        PROJ,
        [PVT, _data({"markProjectV2AsTemplate": {"projectV2": {"template": True}}})],
        [P],
        "markProjectV2AsTemplate(input: $input)",
        {"input": {"projectId": "PVT_1"}},
        {"project.template": True},
    ),
    (
        "github.unmark_project_template",
        PROJ,
        [PVT, _data({"unmarkProjectV2AsTemplate": {"projectV2": {"template": False}}})],
        [P],
        "unmarkProjectV2AsTemplate(input: $input)",
        {"input": {"projectId": "PVT_1"}},
        {"project.template": False},
    ),
    (
        "github.link_project_repo",
        {**PROJ, "repo_owner": "acme", "repo_name": "web"},
        [
            PVT,
            {"node_id": "R_1"},
            _data(
                {
                    "linkProjectV2ToRepository": {
                        "repository": {"nameWithOwner": "acme/web"}
                    }
                }
            ),
        ],
        [P, "/repos/acme/web"],
        "linkProjectV2ToRepository(input: $input)",
        {"input": {"projectId": "PVT_1", "repositoryId": "R_1"}},
        {"repository.name_with_owner": "acme/web", "linked": True},
    ),
    (
        "github.unlink_project_repo",
        {**PROJ, "repo_owner": "acme", "repo_name": "web"},
        [
            PVT,
            {"node_id": "R_1"},
            _data({"unlinkProjectV2FromRepository": {"repository": None}}),
        ],
        [P, "/repos/acme/web"],
        "unlinkProjectV2FromRepository(input: $input)",
        {"input": {"projectId": "PVT_1", "repositoryId": "R_1"}},
        {"linked": False},
    ),
    (
        "github.link_project_team",
        {**PROJ, "team_slug": "core"},
        [
            PVT,
            {"node_id": "T_1"},
            _data({"linkProjectV2ToTeam": {"team": {"slug": "core"}}}),
        ],
        [P, "/orgs/acme/teams/core"],
        "linkProjectV2ToTeam(input: $input)",
        {"input": {"projectId": "PVT_1", "teamId": "T_1"}},
        {"team.slug": "core", "linked": True},
    ),
    (
        "github.unlink_project_team",
        {**PROJ, "team_slug": "core"},
        [
            PVT,
            {"node_id": "T_1"},
            _data({"unlinkProjectV2FromTeam": {"team": {"slug": "core"}}}),
        ],
        [P, "/orgs/acme/teams/core"],
        "unlinkProjectV2FromTeam(input: $input)",
        {"input": {"projectId": "PVT_1", "teamId": "T_1"}},
        {"linked": False},
    ),
    (
        "github.update_project_field",
        {
            **PROJ,
            "field_id": 7,
            "name": "Stage",
            "single_select_options": [{"name": "Todo", "color": "blue"}],
        },
        [
            PVTF,
            _data(
                {
                    "updateProjectV2Field": {
                        "projectV2Field": {"id": "PVTF_1", "name": "Stage"}
                    }
                }
            ),
        ],
        [f"{P}/fields/7"],
        "updateProjectV2Field(input: $input)",
        {
            "input": {
                "fieldId": "PVTF_1",
                "name": "Stage",
                "singleSelectOptions": [
                    {"name": "Todo", "color": "BLUE", "description": ""}
                ],
            }
        },
        {"field.name": "Stage"},
    ),
    (
        "github.update_project_field",
        {
            **PROJ,
            "field_id": 7,
            "iteration_configuration": {
                "start_date": "2026-01-05",
                "duration": 14,
                "iterations": [
                    {"title": "S1", "start_date": "2026-01-05", "duration": 14}
                ],
            },
        },
        [PVTF, _data({"updateProjectV2Field": {"projectV2Field": {"id": "PVTF_1"}}})],
        [f"{P}/fields/7"],
        "updateProjectV2Field(input: $input)",
        {
            "input": {
                "fieldId": "PVTF_1",
                "iterationConfiguration": {
                    "startDate": "2026-01-05",
                    "duration": 14,
                    "iterations": [
                        {"title": "S1", "startDate": "2026-01-05", "duration": 14}
                    ],
                },
            }
        },
        {"field.id": "PVTF_1"},
    ),
    (
        "github.delete_project_field",
        {**PROJ, "field_id": 7},
        [PVTF, _data({"deleteProjectV2Field": {"projectV2Field": {"id": "PVTF_1"}}})],
        [f"{P}/fields/7"],
        "deleteProjectV2Field(input: $input)",
        {"input": {"fieldId": "PVTF_1"}},
        {"deleted": True},
    ),
    (
        "github.list_project_status_updates",
        {"owner": "acme", "project_number": 3},
        [
            _data(
                {
                    "repositoryOwner": {
                        "projectV2": {
                            "statusUpdates": {
                                "totalCount": 1,
                                "pageInfo": {"hasNextPage": False},
                                "nodes": [
                                    {
                                        "id": "PVTSU_1",
                                        "status": "ON_TRACK",
                                        "creator": {"login": "amy"},
                                    }
                                ],
                            }
                        }
                    }
                }
            )
        ],
        [],
        "statusUpdates(first: $first, after: $after)",
        {"login": "acme", "number": 3},
        {"status_updates.0.status": "ON_TRACK", "status_updates.0.creator": "amy"},
    ),
    (
        "github.create_project_status_update",
        {**PROJ, "status": "at_risk", "body": "Slipping", "target_date": "2026-12-01"},
        [
            PVT,
            _data(
                {
                    "createProjectV2StatusUpdate": {
                        "statusUpdate": {"id": "PVTSU_1", "status": "AT_RISK"}
                    }
                }
            ),
        ],
        [P],
        "createProjectV2StatusUpdate(input: $input)",
        {
            "input": {
                "projectId": "PVT_1",
                "status": "AT_RISK",
                "body": "Slipping",
                "targetDate": "2026-12-01",
            }
        },
        {"status_update.status": "AT_RISK"},
    ),
    (
        "github.update_project_status_update",
        {"status_update_id": "PVTSU_1", "status": "complete"},
        [
            _data(
                {
                    "updateProjectV2StatusUpdate": {
                        "statusUpdate": {"id": "PVTSU_1", "status": "COMPLETE"}
                    }
                }
            )
        ],
        [],
        "updateProjectV2StatusUpdate(input: $input)",
        {"input": {"statusUpdateId": "PVTSU_1", "status": "COMPLETE"}},
        {"status_update.status": "COMPLETE"},
    ),
    (
        "github.delete_project_status_update",
        {"status_update_id": "PVTSU_1"},
        [_data({"deleteProjectV2StatusUpdate": {"deletedStatusUpdateId": "PVTSU_1"}})],
        [],
        "deleteProjectV2StatusUpdate(input: $input)",
        {"input": {"statusUpdateId": "PVTSU_1"}},
        {"deleted": True},
    ),
    (
        "github.list_project_workflows",
        {"owner": "amy", "project_number": 3},
        [
            _data(
                {
                    "repositoryOwner": {
                        "projectV2": {
                            "workflows": {
                                "pageInfo": {"hasNextPage": False},
                                "nodes": [{"id": "PWF_1", "enabled": True}],
                            }
                        }
                    }
                }
            )
        ],
        [],
        "workflows(first: $first, after: $after)",
        {"login": "amy"},
        {"workflows.0.id": "PWF_1"},
    ),
    (
        "github.delete_project_workflow",
        {"workflow_id": "PWF_1"},
        [_data({"deleteProjectV2Workflow": {"deletedWorkflowId": "PWF_1"}})],
        [],
        "deleteProjectV2Workflow(input: $input)",
        {"input": {"workflowId": "PWF_1"}},
        {"deleted": True},
    ),
    (
        "github.convert_project_draft_item",
        {**PROJ, "item_id": 9, "repo_owner": "acme", "repo_name": "web"},
        [
            PVTI,
            {"node_id": "R_1"},
            _data(
                {
                    "convertProjectV2DraftIssueItemToIssue": {
                        "item": {"id": "PVTI_1", "content": {"number": 12}}
                    }
                }
            ),
        ],
        [f"{P}/items/9", "/repos/acme/web"],
        "convertProjectV2DraftIssueItemToIssue(input: $input)",
        {"input": {"itemId": "PVTI_1", "repositoryId": "R_1"}},
        {"item.content.number": 12},
    ),
    (
        "github.update_project_draft_issue",
        {**PROJ, "item_id": 9, "title": "New", "assignees": ["amy"]},
        [
            PVTI,
            _data({"node": {"content": {"id": "DI_1"}}}),
            {"node_id": "U_1"},
            _data(
                {
                    "updateProjectV2DraftIssue": {
                        "draftIssue": {
                            "id": "DI_1",
                            "title": "New",
                            "assignees": {"nodes": [{"login": "amy"}]},
                        }
                    }
                }
            ),
        ],
        [f"{P}/items/9"],
        "updateProjectV2DraftIssue(input: $input)",
        {"input": {"draftIssueId": "DI_1", "title": "New", "assigneeIds": ["U_1"]}},
        {"draft_issue.assignees": ["amy"]},
    ),
    (
        "github.move_project_item",
        {**PROJ, "item_id": 9, "after_item_id": 8},
        [
            PVT,
            PVTI,
            {"node_id": "PVTI_0"},
            _data({"updateProjectV2ItemPosition": {"items": {"totalCount": 2}}}),
        ],
        [P, f"{P}/items/9", f"{P}/items/8"],
        "updateProjectV2ItemPosition(input: $input)",
        {"input": {"projectId": "PVT_1", "itemId": "PVTI_1", "afterId": "PVTI_0"}},
        {"moved": True},
    ),
    (
        "github.move_project_item",
        {**PROJ, "item_id": 9},
        [PVT, PVTI, _data({"updateProjectV2ItemPosition": {}})],
        [P, f"{P}/items/9"],
        "updateProjectV2ItemPosition(input: $input)",
        {"input": {"projectId": "PVT_1", "itemId": "PVTI_1"}},
        {"moved": True},
    ),
    (
        "github.archive_project_item",
        {**PROJ, "item_id": 9},
        [
            PVT,
            PVTI,
            _data({"archiveProjectV2Item": {"item": {"isArchived": True}}}),
        ],
        [P, f"{P}/items/9"],
        "archiveProjectV2Item(input: $input)",
        {"input": {"projectId": "PVT_1", "itemId": "PVTI_1"}},
        {"item.is_archived": True},
    ),
    (
        "github.unarchive_project_item",
        {**PROJ, "item_id": 9},
        [
            PVT,
            PVTI,
            _data({"unarchiveProjectV2Item": {"item": {"isArchived": False}}}),
        ],
        [P, f"{P}/items/9"],
        "unarchiveProjectV2Item(input: $input)",
        {"input": {"projectId": "PVT_1", "itemId": "PVTI_1"}},
        {"item.is_archived": False},
    ),
    (
        "github.clear_project_item_field",
        {**PROJ, "item_id": 9, "field_id": 7},
        [
            PVT,
            PVTI,
            PVTF,
            _data(
                {"clearProjectV2ItemFieldValue": {"projectV2Item": {"id": "PVTI_1"}}}
            ),
        ],
        [P, f"{P}/items/9", f"{P}/fields/7"],
        "clearProjectV2ItemFieldValue(input: $input)",
        {"input": {"projectId": "PVT_1", "itemId": "PVTI_1", "fieldId": "PVTF_1"}},
        {"cleared": True},
    ),
    (
        "github.update_project_collaborators",
        {
            **PROJ,
            "collaborators": [
                {"username": "amy", "role": "writer"},
                {"team_slug": "core", "role": "none"},
            ],
        },
        [
            PVT,
            {"node_id": "U_1"},
            {"node_id": "T_1"},
            _data(
                {"updateProjectV2Collaborators": {"collaborators": {"totalCount": 1}}}
            ),
        ],
        [P, "/users/amy", "/orgs/acme/teams/core"],
        "updateProjectV2Collaborators(input: $input)",
        {
            "input": {
                "projectId": "PVT_1",
                "collaborators": [
                    {"userId": "U_1", "role": "WRITER"},
                    {"teamId": "T_1", "role": "NONE"},
                ],
            }
        },
        {"collaborator_count": 1},
    ),
]


@pytest.mark.parametrize(
    "cap,params,responses,gets,operation,variables,expected",
    PROJECT_GRAPHQL_CASES,
    ids=[c[0] for c in PROJECT_GRAPHQL_CASES],
)
def test_project_graphql(cap, params, responses, gets, operation, variables, expected):
    _check_graphql(cap, params, responses, gets, operation, variables, expected)


class TestProjectGraphQL:
    def test_unknown_owner_type_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter(fake_session([])).execute(
                "github.delete_project", {**PROJ, "owner_type": "enterprise"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_team_link_needs_organization(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter(fake_session([])).execute(
                "github.link_project_team", {**UPROJ, "team_slug": "core"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_project_needs_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter(fake_session([])).execute("github.update_project", PROJ, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_draft_update_rejects_non_draft_item(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=PVTI),
                FakeResponse(200, json_body=_data({"node": {"content": {}}})),
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute(
                "github.update_project_draft_issue",
                {**PROJ, "item_id": 9, "title": "x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_project_is_not_found(self):
        session = fake_session(
            [FakeResponse(200, json_body=_data({"repositoryOwner": None}))]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute(
                "github.list_project_workflows",
                {"owner": "acme", "project_number": 3},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND

    def test_collaborator_needs_user_or_team(self):
        session = fake_session([FakeResponse(200, json_body=PVT)])
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute(
                "github.update_project_collaborators",
                {**PROJ, "collaborators": [{"role": "reader"}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


_STATUS = {
    "emoji": ":palm_tree:",
    "message": "Away",
    "indicatesLimitedAvailability": True,
}
_SPONSORSHIPS = {
    "totalCount": 1,
    "pageInfo": {"hasNextPage": False},
    "nodes": [
        {
            "id": "SS_1",
            "privacyLevel": "PUBLIC",
            "tier": {"monthlyPriceInDollars": 5},
            "sponsorable": {"login": "bo"},
            "sponsorEntity": {"login": "cy"},
        }
    ],
}
_LISTING = {
    "sponsorsListing": {
        "id": "SL_1",
        "activeGoal": {"percentComplete": 40},
        "tiers": {"nodes": [{"id": "ST_1", "monthlyPriceInDollars": 5}]},
    }
}
_STAR_LISTS = {
    "lists": {
        "totalCount": 1,
        "pageInfo": {"hasNextPage": False},
        "nodes": [{"id": "UL_1", "name": "Tools", "items": {"totalCount": 4}}],
    }
}

USER_GRAPHQL_CASES = [
    (
        "github.get_user_status",
        {},
        [_data({"viewer": {"status": _STATUS}})],
        [],
        "viewer { status",
        {},
        {"status.message": "Away", "status.indicates_limited_availability": True},
    ),
    (
        "github.get_user_status",
        {"login": "bo"},
        [_data({"user": {"status": None}})],
        [],
        "user(login: $login)",
        {"login": "bo"},
        {"status": None},
    ),
    (
        "github.set_my_status",
        {"message": "Away", "limited_availability": True, "org": "acme"},
        [{"node_id": "O_1"}, _data({"changeUserStatus": {"status": _STATUS}})],
        ["/orgs/acme"],
        "changeUserStatus(input: $input)",
        {
            "input": {
                "message": "Away",
                "limitedAvailability": True,
                "organizationId": "O_1",
            }
        },
        {"status.emoji": ":palm_tree:"},
    ),
    (
        "github.clear_my_status",
        {},
        [_data({"changeUserStatus": {"status": None}})],
        [],
        "changeUserStatus(input: $input)",
        {"input": {}},
        {"status": None},
    ),
    (
        "github.follow_org",
        {"org": "acme"},
        [{"node_id": "O_1"}, _data({"followOrganization": {"organization": {}}})],
        ["/orgs/acme"],
        "followOrganization(input: $input)",
        {"input": {"organizationId": "O_1"}},
        {"following": True},
    ),
    (
        "github.unfollow_org",
        {"org": "acme"},
        [{"node_id": "O_1"}, _data({"unfollowOrganization": {"organization": {}}})],
        ["/orgs/acme"],
        "unfollowOrganization(input: $input)",
        {"input": {"organizationId": "O_1"}},
        {"following": False},
    ),
    (
        "github.get_contributions",
        {"login": "bo", "from": "2026-01-01T00:00:00Z"},
        [
            _data(
                {
                    "user": {
                        "contributionsCollection": {
                            "totalCommitContributions": 12,
                            "contributionCalendar": {
                                "totalContributions": 20,
                                "weeks": [
                                    {
                                        "contributionDays": [
                                            {
                                                "date": "2026-01-01",
                                                "contributionCount": 2,
                                            }
                                        ]
                                    },
                                    {
                                        "contributionDays": [
                                            {
                                                "date": "2026-01-08",
                                                "contributionCount": 0,
                                            }
                                        ]
                                    },
                                ],
                            },
                        }
                    }
                }
            )
        ],
        [],
        "contributionsCollection(from: $from, to: $to)",
        {"login": "bo", "from": "2026-01-01T00:00:00Z", "to": None},
        {
            "contributions.total_commit_contributions": 12,
            "total_contributions": 20,
            "days.1.date": "2026-01-08",
            "days.0.contribution_count": 2,
        },
    ),
    (
        "github.get_contributions",
        {},
        [_data({"viewer": {"contributionsCollection": {}}})],
        [],
        "viewer { ",
        {"from": None},
        {"days": [], "total_contributions": None},
    ),
    (
        "github.list_pinned_items",
        {"login": "acme"},
        [
            _data(
                {
                    "repositoryOwner": {
                        "pinnedItems": {
                            "totalCount": 1,
                            "pageInfo": {"hasNextPage": False},
                            "nodes": [
                                {"type": "Repository", "nameWithOwner": "acme/web"}
                            ],
                        }
                    }
                }
            )
        ],
        [],
        "... on ProfileOwner",
        {"login": "acme"},
        {
            "pinned_items.0.type": "Repository",
            "pinned_items.0.name_with_owner": "acme/web",
        },
    ),
    (
        "github.list_star_lists",
        {},
        [_data({"viewer": _STAR_LISTS})],
        [],
        "viewer { ",
        {"first": 30},
        {"star_lists.0.id": "UL_1", "star_lists.0.items.total_count": 4},
    ),
    (
        "github.list_star_lists",
        {"login": "bo"},
        [_data({"user": _STAR_LISTS})],
        [],
        "user(login: $login)",
        {"login": "bo"},
        {"star_lists.0.name": "Tools"},
    ),
    (
        "github.list_star_list_items",
        {"list_id": "UL_1"},
        [
            _data(
                {
                    "node": {
                        "items": {
                            "pageInfo": {"hasNextPage": False},
                            "nodes": [{"nameWithOwner": "acme/web"}],
                        }
                    }
                }
            )
        ],
        [],
        "... on UserList",
        {"id": "UL_1"},
        {"repos.0.name_with_owner": "acme/web"},
    ),
    (
        "github.create_star_list",
        {"name": "Tools", "private": True},
        [_data({"createUserList": {"list": {"id": "UL_1", "isPrivate": True}}})],
        [],
        "createUserList(input: $input)",
        {"input": {"name": "Tools", "isPrivate": True}},
        {"star_list.is_private": True},
    ),
    (
        "github.update_star_list",
        {"list_id": "UL_1", "name": "CLI"},
        [_data({"updateUserList": {"list": {"id": "UL_1", "name": "CLI"}}})],
        [],
        "updateUserList(input: $input)",
        {"input": {"listId": "UL_1", "name": "CLI"}},
        {"star_list.name": "CLI"},
    ),
    (
        "github.delete_star_list",
        {"list_id": "UL_1"},
        [_data({"deleteUserList": {"user": {"login": "amy"}}})],
        [],
        "deleteUserList(input: $input)",
        {"input": {"listId": "UL_1"}},
        {"deleted": True},
    ),
    (
        "github.set_repo_star_lists",
        {**OR, "list_ids": ["UL_1", "UL_2"]},
        [
            {"node_id": "R_1"},
            _data({"updateUserListsForItem": {"lists": [{"id": "UL_1"}]}}),
        ],
        [R],
        "updateUserListsForItem(input: $input)",
        {"input": {"itemId": "R_1", "listIds": ["UL_1", "UL_2"]}},
        {"star_lists.0.id": "UL_1"},
    ),
    (
        "github.list_my_sponsorships",
        {"active_only": True},
        [_data({"viewer": {"sponsorshipsAsSponsor": _SPONSORSHIPS}})],
        [],
        "sponsorshipsAsSponsor(",
        {"activeOnly": True},
        {
            "sponsorships.0.sponsorable": "bo",
            "sponsorships.0.tier.monthly_price_in_dollars": 5,
        },
    ),
    (
        "github.list_my_sponsorships_as_maintainer",
        {"include_private": True},
        [_data({"viewer": {"sponsorshipsAsMaintainer": _SPONSORSHIPS}})],
        [],
        "sponsorshipsAsMaintainer(",
        {"includePrivate": True},
        {"sponsorships.0.sponsor_entity": "cy"},
    ),
    (
        "github.list_sponsors",
        {"login": "acme"},
        [
            _data(
                {
                    "repositoryOwner": {
                        "sponsors": {
                            "totalCount": 2,
                            "pageInfo": {"hasNextPage": False},
                            "nodes": [{"login": "bo"}, {"login": "cy"}],
                        }
                    }
                }
            )
        ],
        [],
        "... on Sponsorable",
        {"login": "acme"},
        {"sponsors": ["bo", "cy"], "total_count": 2},
    ),
    (
        "github.list_sponsors",
        {},
        [_data({"viewer": {"sponsors": {"nodes": [{"login": "bo"}]}}})],
        [],
        "viewer { ",
        {"first": 30},
        {"sponsors": ["bo"]},
    ),
    (
        "github.get_sponsors_listing",
        {"login": "acme"},
        [_data({"repositoryOwner": _LISTING})],
        [],
        "... on Sponsorable",
        {"login": "acme"},
        {
            "sponsors_listing.tiers.0.id": "ST_1",
            "sponsors_listing.active_goal.percent_complete": 40,
        },
    ),
    (
        "github.get_sponsors_listing",
        {},
        [_data({"viewer": {"sponsorsListing": None}})],
        [],
        "viewer { ",
        {},
        {"sponsors_listing": None},
    ),
    (
        "github.cancel_sponsorship",
        {"sponsorable_login": "bo"},
        [_data({"cancelSponsorship": {"sponsorsTier": {"id": "ST_1"}}})],
        [],
        "cancelSponsorship(input: $input)",
        {"input": {"sponsorableLogin": "bo"}},
        {"cancelled": True, "tier.id": "ST_1"},
    ),
    (
        "github.update_sponsorship_preferences",
        {
            "sponsorable_login": "bo",
            "privacy_level": "private",
            "receive_emails": False,
        },
        [
            _data(
                {
                    "updateSponsorshipPreferences": {
                        "sponsorship": {"privacyLevel": "PRIVATE"}
                    }
                }
            )
        ],
        [],
        "updateSponsorshipPreferences(input: $input)",
        {
            "input": {
                "sponsorableLogin": "bo",
                "privacyLevel": "PRIVATE",
                "receiveEmails": False,
            }
        },
        {"sponsorship.privacy_level": "PRIVATE"},
    ),
    (
        "github.create_sponsors_tier",
        {"amount": 10, "description": "Thanks", "publish": True},
        [_data({"createSponsorsTier": {"sponsorsTier": {"id": "ST_2"}}})],
        [],
        "createSponsorsTier(input: $input)",
        {"input": {"amount": 10, "description": "Thanks", "publish": True}},
        {"tier.id": "ST_2"},
    ),
    (
        "github.publish_sponsors_tier",
        {"tier_id": "ST_2"},
        [_data({"publishSponsorsTier": {"sponsorsTier": {"id": "ST_2"}}})],
        [],
        "publishSponsorsTier(input: $input)",
        {"input": {"tierId": "ST_2"}},
        {"tier.id": "ST_2"},
    ),
    (
        "github.retire_sponsors_tier",
        {"tier_id": "ST_2"},
        [_data({"retireSponsorsTier": {"sponsorsTier": {"id": "ST_2"}}})],
        [],
        "retireSponsorsTier(input: $input)",
        {"input": {"tierId": "ST_2"}},
        {"tier.id": "ST_2"},
    ),
    (
        "github.create_sponsors_listing",
        {"residence_country": "us", "contact_email": "a@example.com"},
        [_data({"createSponsorsListing": {"sponsorsListing": {"id": "SL_1"}}})],
        [],
        "createSponsorsListing(input: $input)",
        {
            "input": {
                "residenceCountryOrRegionCode": "US",
                "contactEmail": "a@example.com",
            }
        },
        {"sponsors_listing.id": "SL_1"},
    ),
    (
        "github.set_patreon_sponsorability",
        {"enabled": False},
        [_data({"updatePatreonSponsorability": {"sponsorsListing": {"id": "SL_1"}}})],
        [],
        "updatePatreonSponsorability(input: $input)",
        {"input": {"enablePatreonSponsorships": False}},
        {"patreon_enabled": False},
    ),
]


@pytest.mark.parametrize(
    "cap,params,responses,gets,operation,variables,expected",
    USER_GRAPHQL_CASES,
    ids=[c[0] for c in USER_GRAPHQL_CASES],
)
def test_user_graphql(cap, params, responses, gets, operation, variables, expected):
    _check_graphql(cap, params, responses, gets, operation, variables, expected)


class TestUserGraphQL:
    def test_set_status_needs_content(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter(fake_session([])).execute(
                "github.set_my_status", {"expires_at": "2026-01-01T00:00:00Z"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_unknown_account_is_not_found(self):
        session = fake_session(
            [FakeResponse(200, json_body=_data({"repositoryOwner": None}))]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute("github.list_sponsors", {"login": "nope"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_viewer_query_sends_no_login(self):
        session = fake_session(
            [FakeResponse(200, json_body=_data({"viewer": {"status": None}}))]
        )
        _adapter(session).execute("github.get_user_status", {}, CREDS)
        assert session.request.call_args.kwargs["json"]["variables"] == {}

    def test_patreon_needs_enabled(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter(fake_session([])).execute(
                "github.set_patreon_sponsorability", {}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_star_lists_need_list_ids(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter(fake_session([])).execute("github.set_repo_star_lists", OR, CREDS)
        assert exc.value.code == BAD_REQUEST


_ENV_STATE = {"environment": {"name": "prod", "isPinned": True, "pinnedPosition": 0}}
_TEAM_REVIEW = {
    "slug": "core",
    "reviewRequestDelegationEnabled": True,
    "reviewRequestDelegationAlgorithm": "LOAD_BALANCE",
    "reviewRequestDelegationMemberCount": 2,
}

REPO_GRAPHQL_CASES = [
    (
        "github.create_commit_on_branch",
        {
            **OR,
            "branch": "main",
            "expected_head_sha": "abc",
            "message": "Update docs",
            "additions": [{"path": "README.md", "contents": "aGk="}],
            "deletions": ["old.txt"],
        },
        [
            _data(
                {
                    "createCommitOnBranch": {
                        "commit": {"oid": "def", "url": "u"},
                        "ref": {"name": "main"},
                    }
                }
            )
        ],
        [],
        "createCommitOnBranch(input: $input)",
        {
            "input": {
                "branch": {"repositoryNameWithOwner": "o/r", "branchName": "main"},
                "expectedHeadOid": "abc",
                "message": {"headline": "Update docs"},
                "fileChanges": {
                    "additions": [{"path": "README.md", "contents": "aGk="}],
                    "deletions": [{"path": "old.txt"}],
                },
            }
        },
        {"commit.oid": "def"},
    ),
    (
        "github.pin_environment",
        {**OR, "environment_name": "prod"},
        [{"node_id": "EN_1"}, _data({"pinEnvironment": _ENV_STATE})],
        [f"{R}/environments/prod"],
        "pinEnvironment(input: $input)",
        {"input": {"environmentId": "EN_1", "pinned": True}},
        {"environment.is_pinned": True},
    ),
    (
        "github.pin_environment",
        {**OR, "environment_name": "prod", "pinned": False},
        [{"node_id": "EN_1"}, _data({"pinEnvironment": {"environment": None}})],
        [f"{R}/environments/prod"],
        "pinEnvironment(input: $input)",
        {"input": {"environmentId": "EN_1", "pinned": False}},
        {"environment": None},
    ),
    (
        "github.reorder_environment",
        {**OR, "environment_name": "prod", "position": 0},
        [{"node_id": "EN_1"}, _data({"reorderEnvironment": _ENV_STATE})],
        [f"{R}/environments/prod"],
        "reorderEnvironment(input: $input)",
        {"input": {"environmentId": "EN_1", "position": 0}},
        {"environment.pinned_position": 0},
    ),
    (
        "github.list_funding_links",
        OR,
        [
            _data(
                {
                    "repository": {
                        "fundingLinks": [
                            {
                                "platform": "GITHUB",
                                "url": "https://github.com/sponsors/o",
                            }
                        ]
                    }
                }
            )
        ],
        [],
        "fundingLinks",
        {"owner": "o", "name": "r"},
        {"funding_links.0.platform": "GITHUB"},
    ),
    (
        "github.get_team_review_assignment",
        {"org": "acme", "team_slug": "core"},
        [_data({"organization": {"team": _TEAM_REVIEW}})],
        [],
        "team(slug: $slug)",
        {"org": "acme", "slug": "core"},
        {
            "review_assignment.review_request_delegation_algorithm": "LOAD_BALANCE",
            "review_assignment.review_request_delegation_member_count": 2,
        },
    ),
    (
        "github.update_team_review_assignment",
        {
            "org": "acme",
            "team_slug": "core",
            "enabled": True,
            "algorithm": "load_balance",
            "member_count": 2,
            "excluded_members": ["amy"],
        },
        [
            {"node_id": "T_1"},
            {"node_id": "U_1"},
            _data({"updateTeamReviewAssignment": {"team": _TEAM_REVIEW}}),
        ],
        ["/orgs/acme/teams/core", "/users/amy"],
        "updateTeamReviewAssignment(input: $input)",
        {
            "input": {
                "id": "T_1",
                "enabled": True,
                "algorithm": "LOAD_BALANCE",
                "teamMemberCount": 2,
                "excludedTeamMemberIds": ["U_1"],
            }
        },
        {"review_assignment.review_request_delegation_enabled": True},
    ),
]


@pytest.mark.parametrize(
    "cap,params,responses,gets,operation,variables,expected",
    REPO_GRAPHQL_CASES,
    ids=[c[0] for c in REPO_GRAPHQL_CASES],
)
def test_repo_graphql(cap, params, responses, gets, operation, variables, expected):
    _check_graphql(cap, params, responses, gets, operation, variables, expected)


class TestRepoGraphQL:
    def test_commit_needs_file_changes(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter(fake_session([])).execute(
                "github.create_commit_on_branch",
                {**OR, "branch": "main", "expected_head_sha": "a", "message": "m"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_environment_name_is_escaped(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"node_id": "EN_1"}),
                FakeResponse(200, json_body=_data({"pinEnvironment": {}})),
            ]
        )
        _adapter(session).execute(
            "github.pin_environment", {**OR, "environment_name": "a/b"}, CREDS
        )
        assert session.request.call_args_list[0].args[1] == (
            f"{BASE}{R}/environments/a%2Fb"
        )

    def test_review_assignment_needs_enabled(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter(fake_session([])).execute(
                "github.update_team_review_assignment",
                {"org": "acme", "team_slug": "core"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_team_is_not_found(self):
        session = fake_session(
            [FakeResponse(200, json_body=_data({"organization": {"team": None}}))]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute(
                "github.get_team_review_assignment",
                {"org": "acme", "team_slug": "x"},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND


_RULE = {"branchProtectionRule": {"id": "BPR_1", "pattern": "release/*"}}

PROTECTION_GRAPHQL_CASES = [
    (
        "github.list_branch_protection_rules",
        OR,
        [
            _data(
                {
                    "repository": {
                        "branchProtectionRules": {
                            "totalCount": 1,
                            "pageInfo": {"hasNextPage": False},
                            "nodes": [
                                {
                                    "id": "BPR_1",
                                    "requiresLinearHistory": True,
                                    "creator": {"login": "amy"},
                                    "matchingRefs": {"nodes": [{"name": "release/1"}]},
                                }
                            ],
                        }
                    }
                }
            )
        ],
        [],
        "branchProtectionRules(first: $first, after: $after)",
        {"owner": "o", "name": "r"},
        {
            "rules.0.requires_linear_history": True,
            "rules.0.matching_refs.0.name": "release/1",
        },
    ),
    (
        "github.create_branch_protection_rule",
        {
            **OR,
            "pattern": "release/*",
            "requires_linear_history": True,
            "required_approving_review_count": 2,
            "push_users": ["amy"],
        },
        [
            {"node_id": "R_1"},
            {"node_id": "U_1"},
            _data({"createBranchProtectionRule": _RULE}),
        ],
        [R, "/users/amy"],
        "createBranchProtectionRule(input: $input)",
        {
            "input": {
                "repositoryId": "R_1",
                "pattern": "release/*",
                "requiresLinearHistory": True,
                "requiredApprovingReviewCount": 2,
                "pushActorIds": ["U_1"],
            }
        },
        {"rule.id": "BPR_1"},
    ),
    (
        "github.update_branch_protection_rule",
        {"rule_id": "BPR_1", "lock_branch": True},
        [_data({"updateBranchProtectionRule": _RULE})],
        [],
        "updateBranchProtectionRule(input: $input)",
        {"input": {"branchProtectionRuleId": "BPR_1", "lockBranch": True}},
        {"rule.pattern": "release/*"},
    ),
    (
        "github.delete_branch_protection_rule",
        {"rule_id": "BPR_1"},
        [_data({"deleteBranchProtectionRule": {"clientMutationId": None}})],
        [],
        "deleteBranchProtectionRule(input: $input)",
        {"input": {"branchProtectionRuleId": "BPR_1"}},
        {"deleted": True},
    ),
    (
        "github.update_refs",
        {
            **OR,
            "ref_updates": [
                {"name": "main", "after_sha": "b" * 40, "before_sha": "a" * 40},
                {"name": "refs/tags/v1", "after_sha": "b" * 40, "force": True},
            ],
        },
        [{"node_id": "R_1"}, _data({"updateRefs": {"clientMutationId": None}})],
        [R],
        "updateRefs(input: $input)",
        {
            "input": {
                "repositoryId": "R_1",
                "refUpdates": [
                    {
                        "name": "refs/heads/main",
                        "afterOid": "b" * 40,
                        "beforeOid": "a" * 40,
                    },
                    {"name": "refs/tags/v1", "afterOid": "b" * 40, "force": True},
                ],
            }
        },
        {"updated": ["refs/heads/main", "refs/tags/v1"]},
    ),
]


@pytest.mark.parametrize(
    "cap,params,responses,gets,operation,variables,expected",
    PROTECTION_GRAPHQL_CASES,
    ids=[c[0] for c in PROTECTION_GRAPHQL_CASES],
)
def test_protection_graphql(
    cap, params, responses, gets, operation, variables, expected
):
    _check_graphql(cap, params, responses, gets, operation, variables, expected)


class TestProtectionGraphQL:
    def test_ref_update_needs_sha(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter(fake_session([])).execute(
                "github.update_refs", {**OR, "ref_updates": [{"name": "main"}]}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


READ_GRAPHQL_CASES = [
    (
        "github.get_blame",
        {**OR, "path": "src/a.py", "ref": "main"},
        [
            _data(
                {
                    "repository": {
                        "object": {
                            "oid": "abc",
                            "blame": {
                                "ranges": [
                                    {
                                        "startingLine": 1,
                                        "endingLine": 4,
                                        "commit": {
                                            "oid": "def",
                                            "author": {
                                                "name": "Amy",
                                                "user": {"login": "amy"},
                                            },
                                        },
                                    }
                                ]
                            },
                        }
                    }
                }
            )
        ],
        [],
        "blame(path: $path)",
        {"ref": "main", "path": "src/a.py"},
        {
            "commit": "abc",
            "ranges.0.ending_line": 4,
            "ranges.0.commit.author.user": "amy",
        },
    ),
    (
        "github.get_blame",
        {**OR, "path": "a"},
        [_data({"repository": {"object": {"oid": "abc", "blame": {"ranges": []}}}})],
        [],
        "object(expression: $ref)",
        {"ref": "HEAD"},
        {"ranges": []},
    ),
    (
        "github.list_sponsorable_accounts",
        {"only_dependencies": True, "ecosystem": "npm"},
        [
            _data(
                {
                    "sponsorables": {
                        "totalCount": 1,
                        "pageInfo": {"hasNextPage": False},
                        "nodes": [{"login": "bo", "name": "Bo"}],
                    }
                }
            )
        ],
        [],
        "sponsorables(",
        {"onlyDependencies": True, "ecosystem": "NPM"},
        {"accounts.0.login": "bo"},
    ),
    (
        "github.list_marketplace_categories",
        {"exclude_empty": True},
        [_data({"marketplaceCategories": [{"slug": "ci", "name": "CI"}]})],
        [],
        "marketplaceCategories(",
        {"excludeEmpty": True},
        {"categories.0.slug": "ci"},
    ),
    (
        "github.list_marketplace_listings",
        {"category": "ci"},
        [
            _data(
                {
                    "marketplaceListings": {
                        "pageInfo": {"hasNextPage": True, "endCursor": "m2"},
                        "nodes": [{"slug": "tool", "isPaid": False}],
                    }
                }
            )
        ],
        [],
        "marketplaceListings(",
        {"categorySlug": "ci"},
        {"listings.0.slug": "tool", "next_cursor": "m2"},
    ),
    (
        "github.get_marketplace_listing",
        {"slug": "tool"},
        [_data({"marketplaceListing": {"slug": "tool", "pricingUrl": "p"}})],
        [],
        "marketplaceListing(slug: $slug)",
        {"slug": "tool"},
        {"listing.pricing_url": "p"},
    ),
    (
        "github.get_topic",
        {"name": "python"},
        [
            _data(
                {
                    "topic": {
                        "name": "python",
                        "stargazerCount": 9,
                        "relatedTopics": [{"name": "django"}],
                    }
                }
            )
        ],
        [],
        "topic(name: $name)",
        {"name": "python"},
        {"topic.stargazer_count": 9, "topic.related_topics.0.name": "django"},
    ),
]


@pytest.mark.parametrize(
    "cap,params,responses,gets,operation,variables,expected",
    READ_GRAPHQL_CASES,
    ids=[c[0] for c in READ_GRAPHQL_CASES],
)
def test_read_graphql(cap, params, responses, gets, operation, variables, expected):
    _check_graphql(cap, params, responses, gets, operation, variables, expected)


class TestReadGraphQL:
    def test_blame_unknown_ref_is_not_found(self):
        session = fake_session(
            [FakeResponse(200, json_body=_data({"repository": {"object": None}}))]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute(
                "github.get_blame", {**OR, "path": "a", "ref": "nope"}, CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_missing_listing_is_not_found(self):
        session = fake_session(
            [FakeResponse(200, json_body=_data({"marketplaceListing": None}))]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter(session).execute(
                "github.get_marketplace_listing", {"slug": "x"}, CREDS
            )
        assert exc.value.code == NOT_FOUND
