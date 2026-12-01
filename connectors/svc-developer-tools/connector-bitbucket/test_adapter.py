"""Tests for the Bitbucket adapter. Uses unittest.mock to mock the requests library."""

import pytest
from unittest.mock import patch
from adapter import BitbucketAdapter
from constellation_connector import (
    ExecutionError,
    INVALID_TOKEN,
    RATE_LIMITED,
    BAD_REQUEST,
    NOT_FOUND,
    UPSTREAM_ERROR,
)


CREDS = {"access_token": "test-token"}


class MockResponse:
    def __init__(self, status_code, json_data=None, text="", headers=None):
        self.status_code = status_code
        self._json = json_data or {}
        self.text = text
        self.headers = headers or {}
        # Honor non-JSON content (e.g. diff text) so adapter.raw paths work.
        if json_data:
            self.content = b"content"
        elif text:
            self.content = text.encode("utf-8")
        else:
            self.content = b""

    def json(self):
        return self._json


def _make_adapter() -> BitbucketAdapter:
    a = BitbucketAdapter()
    a.http.backoff_base = 0
    a.http.backoff_max = 0
    return a


class TestListRepos:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_repos(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "uuid": "{abc-123}",
                        "slug": "my-repo",
                        "name": "My Repo",
                        "full_name": "myteam/my-repo",
                        "description": "A test repo",
                        "is_private": True,
                        "language": "python",
                        "created_on": "2026-01-01T00:00:00Z",
                        "updated_on": "2026-01-15T00:00:00Z",
                    }
                ],
                "next": "https://api.bitbucket.org/2.0/repositories/myteam?page=2",
            },
        )

        result = self.adapter.execute(
            "bitbucket.repos.list", {"workspace": "myteam"}, CREDS
        )

        assert len(result["repos"]) == 1
        assert result["repos"][0]["slug"] == "my-repo"
        assert result["repos"][0]["is_private"] is True
        assert result["next"] is not None
        _, kwargs = mock_request.call_args
        assert kwargs["headers"]["Authorization"] == "Bearer test-token"

    def test_missing_workspace(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("bitbucket.repos.list", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetRepo:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_repo(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "uuid": "{abc-123}",
                "slug": "my-repo",
                "name": "My Repo",
                "full_name": "myteam/my-repo",
                "description": "A test repo",
                "is_private": True,
                "language": "python",
                "mainbranch": {"name": "main"},
                "size": 1048576,
                "created_on": "2026-01-01T00:00:00Z",
                "updated_on": "2026-01-15T00:00:00Z",
                "owner": {"display_name": "My Team"},
            },
        )

        result = self.adapter.execute(
            "bitbucket.repos.get",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
            },
            CREDS,
        )

        repo = result["repo"]
        assert repo["slug"] == "my-repo"
        assert repo["mainbranch"] == "main"
        assert repo["owner"] == "My Team"

    def test_missing_workspace(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("bitbucket.repos.get", {"repo_slug": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_repo_slug(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("bitbucket.repos.get", {"workspace": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateRepo:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_repo(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "uuid": "{new-uuid}",
                "slug": "new-repo",
                "name": "New Repo",
                "full_name": "myteam/new-repo",
            },
        )

        result = self.adapter.execute(
            "bitbucket.repos.create",
            {
                "workspace": "myteam",
                "repo_slug": "new-repo",
                "name": "New Repo",
                "is_private": True,
            },
            CREDS,
        )

        assert result["repo"]["slug"] == "new-repo"
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["scm"] == "git"
        assert kwargs["json"]["is_private"] is True

    def test_missing_workspace(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("bitbucket.repos.create", {"repo_slug": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestDeleteRepo:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_deletes_repo(self, mock_request):
        mock_request.return_value = MockResponse(204)

        result = self.adapter.execute(
            "bitbucket.repos.delete",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
            },
            CREDS,
        )

        assert result["deleted"] is True
        assert result["repo_slug"] == "my-repo"


class TestListPullRequests:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_pullrequests(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "id": 1,
                        "title": "Add feature X",
                        "state": "OPEN",
                        "author": {"display_name": "Alice"},
                        "source": {"branch": {"name": "feature/x"}},
                        "destination": {"branch": {"name": "main"}},
                        "created_on": "2026-01-01T00:00:00Z",
                        "updated_on": "2026-01-02T00:00:00Z",
                        "comment_count": 3,
                        "task_count": 1,
                    }
                ],
            },
        )

        result = self.adapter.execute(
            "bitbucket.pullrequests.list",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
            },
            CREDS,
        )

        assert len(result["pullrequests"]) == 1
        pr = result["pullrequests"][0]
        assert pr["title"] == "Add feature X"
        assert pr["source_branch"] == "feature/x"
        assert pr["author"] == "Alice"

    @patch("adapter.requests.Session.request")
    def test_filters_by_state(self, mock_request):
        mock_request.return_value = MockResponse(200, {"values": []})

        self.adapter.execute(
            "bitbucket.pullrequests.list",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
                "state": "MERGED",
            },
            CREDS,
        )

        _, kwargs = mock_request.call_args
        assert kwargs["params"]["state"] == "MERGED"

    def test_missing_workspace(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.pullrequests.list", {"repo_slug": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestGetPullRequest:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_pullrequest(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": 1,
                "title": "Add feature X",
                "description": "Implements feature X",
                "state": "OPEN",
                "author": {"display_name": "Alice"},
                "source": {"branch": {"name": "feature/x"}},
                "destination": {"branch": {"name": "main"}},
                "merge_commit": None,
                "close_source_branch": True,
                "created_on": "2026-01-01T00:00:00Z",
                "updated_on": "2026-01-02T00:00:00Z",
                "comment_count": 3,
                "task_count": 1,
                "reviewers": [{"display_name": "Bob"}],
                "participants": [
                    {
                        "user": {"display_name": "Bob"},
                        "role": "REVIEWER",
                        "approved": True,
                    },
                ],
            },
        )

        result = self.adapter.execute(
            "bitbucket.pullrequests.get",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
                "pull_request_id": 1,
            },
            CREDS,
        )

        pr = result["pullrequest"]
        assert pr["title"] == "Add feature X"
        assert pr["description"] == "Implements feature X"
        assert pr["reviewers"] == ["Bob"]
        assert pr["participants"][0]["approved"] is True

    def test_missing_pull_request_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.pullrequests.get",
                {
                    "workspace": "myteam",
                    "repo_slug": "my-repo",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestCreatePullRequest:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_pullrequest(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": 2,
                "title": "New PR",
                "state": "OPEN",
                "source": {"branch": {"name": "feature/y"}},
                "destination": {"branch": {"name": "main"}},
            },
        )

        result = self.adapter.execute(
            "bitbucket.pullrequests.create",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
                "title": "New PR",
                "source_branch": "feature/y",
                "destination_branch": "main",
                "description": "Adds feature Y",
            },
            CREDS,
        )

        pr = result["pullrequest"]
        assert pr["id"] == 2
        assert pr["source_branch"] == "feature/y"

    def test_missing_title(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.pullrequests.create",
                {
                    "workspace": "myteam",
                    "repo_slug": "my-repo",
                    "source_branch": "feature/y",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_source_branch(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.pullrequests.create",
                {
                    "workspace": "myteam",
                    "repo_slug": "my-repo",
                    "title": "New PR",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestUpdatePullRequest:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_updates_pullrequest(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": 1,
                "title": "Updated Title",
                "state": "OPEN",
            },
        )

        result = self.adapter.execute(
            "bitbucket.pullrequests.update",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
                "pull_request_id": 1,
                "title": "Updated Title",
            },
            CREDS,
        )

        assert result["pullrequest"]["title"] == "Updated Title"

    def test_no_fields_to_update(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.pullrequests.update",
                {
                    "workspace": "myteam",
                    "repo_slug": "my-repo",
                    "pull_request_id": 1,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestMergePullRequest:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_merges_pullrequest(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": 1,
                "title": "Add feature X",
                "state": "MERGED",
                "merge_commit": {"hash": "abc123def"},
            },
        )

        result = self.adapter.execute(
            "bitbucket.pullrequests.merge",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
                "pull_request_id": 1,
                "merge_strategy": "squash",
            },
            CREDS,
        )

        pr = result["pullrequest"]
        assert pr["state"] == "MERGED"
        assert pr["merge_commit"] == "abc123def"

    def test_missing_pull_request_id(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.pullrequests.merge",
                {
                    "workspace": "myteam",
                    "repo_slug": "my-repo",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestApprovePullRequest:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_approves_pullrequest(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "user": {"display_name": "Alice"},
                "approved": True,
            },
        )

        result = self.adapter.execute(
            "bitbucket.pullrequests.approve",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
                "pull_request_id": 1,
            },
            CREDS,
        )

        assert result["approved"] is True
        assert result["user"] == "Alice"


class TestListPRComments:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_comments(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "id": 101,
                        "content": {"raw": "Looks good!"},
                        "user": {"display_name": "Bob"},
                        "created_on": "2026-01-02T00:00:00Z",
                        "updated_on": "2026-01-02T00:00:00Z",
                        "inline": None,
                    }
                ],
            },
        )

        result = self.adapter.execute(
            "bitbucket.pullrequests.comments.list",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
                "pull_request_id": 1,
            },
            CREDS,
        )

        assert len(result["comments"]) == 1
        assert result["comments"][0]["content"] == "Looks good!"
        assert result["comments"][0]["author"] == "Bob"


class TestCreatePRComment:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_creates_comment(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": 102,
                "content": {"raw": "Nice work!"},
                "user": {"display_name": "Alice"},
            },
        )

        result = self.adapter.execute(
            "bitbucket.pullrequests.comments.create",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
                "pull_request_id": 1,
                "body": "Nice work!",
            },
            CREDS,
        )

        assert result["comment"]["id"] == 102
        assert result["comment"]["content"] == "Nice work!"

    def test_missing_body(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.pullrequests.comments.create",
                {
                    "workspace": "myteam",
                    "repo_slug": "my-repo",
                    "pull_request_id": 1,
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestListPipelines:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_pipelines(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "uuid": "{pipe-001}",
                        "build_number": 42,
                        "state": {
                            "name": "COMPLETED",
                            "result": {"name": "SUCCESSFUL"},
                        },
                        "target": {"ref_name": "main", "type": "pipeline_ref_target"},
                        "creator": {"display_name": "Alice"},
                        "created_on": "2026-01-01T00:00:00Z",
                        "completed_on": "2026-01-01T00:05:00Z",
                        "duration_in_seconds": 300,
                    }
                ],
            },
        )

        result = self.adapter.execute(
            "bitbucket.pipelines.list",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
            },
            CREDS,
        )

        assert len(result["pipelines"]) == 1
        p = result["pipelines"][0]
        assert p["build_number"] == 42
        assert p["state"] == "COMPLETED"
        assert p["result"] == "SUCCESSFUL"
        assert p["duration_in_seconds"] == 300

    def test_missing_workspace(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("bitbucket.pipelines.list", {"repo_slug": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetPipeline:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_returns_pipeline(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "uuid": "{pipe-001}",
                "build_number": 42,
                "state": {"name": "COMPLETED", "result": {"name": "SUCCESSFUL"}},
                "target": {"ref_name": "main", "type": "pipeline_ref_target"},
                "trigger": {"name": "push"},
                "creator": {"display_name": "Alice"},
                "created_on": "2026-01-01T00:00:00Z",
                "completed_on": "2026-01-01T00:05:00Z",
                "duration_in_seconds": 300,
            },
        )

        result = self.adapter.execute(
            "bitbucket.pipelines.get",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
                "pipeline_uuid": "{pipe-001}",
            },
            CREDS,
        )

        p = result["pipeline"]
        assert p["build_number"] == 42
        assert p["trigger"] == "push"
        assert p["result"] == "SUCCESSFUL"

    def test_missing_pipeline_uuid(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.pipelines.get",
                {
                    "workspace": "myteam",
                    "repo_slug": "my-repo",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestTriggerPipeline:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_triggers_pipeline(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "uuid": "{pipe-002}",
                "build_number": 43,
                "state": {"name": "PENDING"},
                "target": {"ref_name": "main"},
            },
        )

        result = self.adapter.execute(
            "bitbucket.pipelines.trigger",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
                "ref_name": "main",
            },
            CREDS,
        )

        p = result["pipeline"]
        assert p["uuid"] == "{pipe-002}"
        assert p["state"] == "PENDING"

    @patch("adapter.requests.Session.request")
    def test_trigger_with_variables(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "uuid": "{pipe-003}",
                "build_number": 44,
                "state": {"name": "PENDING"},
                "target": {"ref_name": "develop"},
            },
        )

        self.adapter.execute(
            "bitbucket.pipelines.trigger",
            {
                "workspace": "myteam",
                "repo_slug": "my-repo",
                "ref_name": "develop",
                "variables": {"DEPLOY_ENV": "staging"},
            },
            CREDS,
        )

        _, kwargs = mock_request.call_args
        body = kwargs["json"]
        assert body["variables"] == [{"key": "DEPLOY_ENV", "value": "staging"}]

    def test_missing_workspace(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.pipelines.trigger", {"repo_slug": "x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestErrorHandling:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_unknown_capability(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("bitbucket.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_access_token(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("bitbucket.repos.list", {"workspace": "x"}, {})
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_401_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(401)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("bitbucket.repos.list", {"workspace": "x"}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_403_raises_invalid_token(self, mock_request):
        mock_request.return_value = MockResponse(403)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("bitbucket.repos.list", {"workspace": "x"}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    @patch("adapter.requests.Session.request")
    def test_404_raises_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.repos.get",
                {
                    "workspace": "x",
                    "repo_slug": "y",
                },
                CREDS,
            )
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_429_raises_rate_limited(self, mock_request):
        mock_request.return_value = MockResponse(429)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("bitbucket.repos.list", {"workspace": "x"}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_500_raises_upstream_retryable(self, mock_request):
        mock_request.return_value = MockResponse(500)

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("bitbucket.repos.list", {"workspace": "x"}, CREDS)
        assert exc.value.retryable is True

    @patch("adapter.requests.Session.request")
    def test_400_raises_bad_request(self, mock_request):
        mock_request.return_value = MockResponse(400, text="Invalid request")

        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("bitbucket.repos.list", {"workspace": "x"}, CREDS)
        assert exc.value.code == BAD_REQUEST


# --- New capabilities ---


class TestStopPipeline:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_stops_pipeline(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "bitbucket.pipelines.stop",
            {"workspace": "w", "repo_slug": "r", "pipeline_uuid": "{x}"},
            CREDS,
        )
        assert result == {"stopped": True, "pipeline_uuid": "{x}"}
        args, _ = mock_request.call_args
        assert args[1].endswith("/pipelines/%7Bx%7D/stopPipeline")

    @patch("adapter.requests.Session.request")
    def test_404(self, mock_request):
        mock_request.return_value = MockResponse(404)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.pipelines.stop",
                {"workspace": "w", "repo_slug": "r", "pipeline_uuid": "{x}"},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND


class TestPRExtras:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_diff(self, mock_request):
        mock_request.return_value = MockResponse(
            200, text="diff --git a/x b/x\n+hello\n"
        )
        result = self.adapter.execute(
            "bitbucket.pullrequests.diff",
            {"workspace": "w", "repo_slug": "r", "pull_request_id": 1, "context": 3},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"context": 3}
        assert kwargs["headers"]["Accept"] == "text/plain"
        assert "diff --git" in result["diff"]

    @patch("adapter.requests.Session.request")
    def test_diffstat(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "status": "modified",
                        "lines_added": 5,
                        "lines_removed": 2,
                        "old": {"path": "a.py"},
                        "new": {"path": "a.py"},
                    }
                ],
            },
        )
        result = self.adapter.execute(
            "bitbucket.pullrequests.diffstat",
            {"workspace": "w", "repo_slug": "r", "pull_request_id": 1},
            CREDS,
        )
        assert result["files"][0]["lines_added"] == 5
        assert result["files"][0]["old"] == "a.py"

    @patch("adapter.requests.Session.request")
    def test_commits(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "hash": "abc",
                        "message": "feat",
                        "date": "t",
                        "author": {"raw": "Alice <a@x>"},
                    }
                ],
            },
        )
        result = self.adapter.execute(
            "bitbucket.pullrequests.commits",
            {"workspace": "w", "repo_slug": "r", "pull_request_id": 1},
            CREDS,
        )
        assert result["commits"][0]["hash"] == "abc"
        assert result["commits"][0]["author"] == "Alice <a@x>"

    @patch("adapter.requests.Session.request")
    def test_activity(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"values": [{"approval": {"user": {"display_name": "Bob"}}}]}
        )
        result = self.adapter.execute(
            "bitbucket.pullrequests.activity",
            {"workspace": "w", "repo_slug": "r", "pull_request_id": 1},
            CREDS,
        )
        assert len(result["activity"]) == 1

    @patch("adapter.requests.Session.request")
    def test_statuses(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "key": "ci",
                        "state": "SUCCESSFUL",
                        "url": "https://ci/1",
                        "name": "CI",
                    }
                ],
            },
        )
        result = self.adapter.execute(
            "bitbucket.pullrequests.statuses",
            {"workspace": "w", "repo_slug": "r", "pull_request_id": 1},
            CREDS,
        )
        assert result["statuses"][0]["state"] == "SUCCESSFUL"

    @patch("adapter.requests.Session.request")
    def test_decline(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": 1, "state": "DECLINED"})
        result = self.adapter.execute(
            "bitbucket.pullrequests.decline",
            {"workspace": "w", "repo_slug": "r", "pull_request_id": 1},
            CREDS,
        )
        assert result["declined"] is True
        assert result["state"] == "DECLINED"

    @patch("adapter.requests.Session.request")
    def test_unapprove(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "bitbucket.pullrequests.unapprove",
            {"workspace": "w", "repo_slug": "r", "pull_request_id": 1},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert result["unapproved"] is True

    @patch("adapter.requests.Session.request")
    def test_request_changes(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"user": {"display_name": "Alice"}}
        )
        result = self.adapter.execute(
            "bitbucket.pullrequests.request_changes",
            {"workspace": "w", "repo_slug": "r", "pull_request_id": 1},
            CREDS,
        )
        assert result["requested_changes"] is True
        assert result["user"] == "Alice"

    @patch("adapter.requests.Session.request")
    def test_unrequest_changes(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "bitbucket.pullrequests.unrequest_changes",
            {"workspace": "w", "repo_slug": "r", "pull_request_id": 1},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert result["unrequested_changes"] is True

    @patch("adapter.requests.Session.request")
    def test_tasks_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "id": 5,
                        "state": "UNRESOLVED",
                        "content": {"raw": "review"},
                        "creator": {"display_name": "Alice"},
                    }
                ],
            },
        )
        result = self.adapter.execute(
            "bitbucket.pullrequests.tasks.list",
            {"workspace": "w", "repo_slug": "r", "pull_request_id": 1},
            CREDS,
        )
        assert result["tasks"][0]["state"] == "UNRESOLVED"
        assert result["tasks"][0]["content"] == "review"

    @patch("adapter.requests.Session.request")
    def test_tasks_create(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "id": 10,
                "state": "UNRESOLVED",
                "content": {"raw": "do this"},
                "creator": {"display_name": "Bob"},
            },
        )
        result = self.adapter.execute(
            "bitbucket.pullrequests.tasks.create",
            {
                "workspace": "w",
                "repo_slug": "r",
                "pull_request_id": 1,
                "content": "do this",
                "comment_id": 99,
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["content"] == {"raw": "do this"}
        assert kwargs["json"]["comment"] == {"id": 99}
        assert result["task"]["id"] == 10

    @patch("adapter.requests.Session.request")
    def test_tasks_resolve(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"id": 10, "state": "RESOLVED", "content": {"raw": "x"}}
        )
        result = self.adapter.execute(
            "bitbucket.pullrequests.tasks.resolve",
            {
                "workspace": "w",
                "repo_slug": "r",
                "pull_request_id": 1,
                "task_id": 10,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert kwargs["json"] == {"state": "RESOLVED"}
        assert result["task"]["state"] == "RESOLVED"

    def test_decline_missing_id(self):
        adapter = _make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bitbucket.pullrequests.decline",
                {"workspace": "w", "repo_slug": "r"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestCommitsNew:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "hash": "abc",
                        "message": "fix",
                        "date": "t",
                        "author": {"user": {"display_name": "Alice"}},
                        "parents": [{"hash": "def"}],
                    }
                ],
            },
        )
        result = self.adapter.execute(
            "bitbucket.commits.list",
            {"workspace": "w", "repo_slug": "r", "branch": "main"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1].endswith("/commits/main")
        assert result["commits"][0]["author"] == "Alice"
        assert result["commits"][0]["parents"] == ["def"]

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"hash": "abc", "message": "fix", "date": "t"}
        )
        result = self.adapter.execute(
            "bitbucket.commits.get",
            {"workspace": "w", "repo_slug": "r", "commit": "abc"},
            CREDS,
        )
        assert result["commit"]["hash"] == "abc"

    @patch("adapter.requests.Session.request")
    def test_diff(self, mock_request):
        mock_request.return_value = MockResponse(200, text="diff text")
        result = self.adapter.execute(
            "bitbucket.commits.diff",
            {"workspace": "w", "repo_slug": "r", "spec": "abc..def", "path": "x"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"]["path"] == "x"
        assert result["diff"] == "diff text"

    @patch("adapter.requests.Session.request")
    def test_statuses_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "key": "ci",
                        "state": "INPROGRESS",
                        "url": "https://x",
                        "name": "CI",
                    }
                ],
            },
        )
        result = self.adapter.execute(
            "bitbucket.commits.statuses.list",
            {"workspace": "w", "repo_slug": "r", "commit": "abc"},
            CREDS,
        )
        assert result["statuses"][0]["state"] == "INPROGRESS"

    @patch("adapter.requests.Session.request")
    def test_statuses_set(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "key": "ci",
                "state": "SUCCESSFUL",
                "url": "https://ci/1",
                "name": "CI",
            },
        )
        result = self.adapter.execute(
            "bitbucket.commits.statuses.set",
            {
                "workspace": "w",
                "repo_slug": "r",
                "commit": "abc",
                "key": "ci",
                "state": "SUCCESSFUL",
                "url": "https://ci/1",
                "name": "CI",
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["key"] == "ci"
        assert kwargs["json"]["state"] == "SUCCESSFUL"
        assert result["status"]["state"] == "SUCCESSFUL"

    def test_statuses_set_missing_url(self):
        adapter = _make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bitbucket.commits.statuses.set",
                {
                    "workspace": "w",
                    "repo_slug": "r",
                    "commit": "abc",
                    "key": "ci",
                    "state": "SUCCESSFUL",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestBranches:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "name": "main",
                        "type": "branch",
                        "target": {"hash": "abc"},
                    }
                ],
            },
        )
        result = self.adapter.execute(
            "bitbucket.branches.list",
            {"workspace": "w", "repo_slug": "r"},
            CREDS,
        )
        assert result["branches"][0]["name"] == "main"
        assert result["branches"][0]["target_hash"] == "abc"

    @patch("adapter.requests.Session.request")
    def test_get(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"name": "main", "type": "branch", "target": {"hash": "abc"}},
        )
        result = self.adapter.execute(
            "bitbucket.branches.get",
            {"workspace": "w", "repo_slug": "r", "branch": "main"},
            CREDS,
        )
        assert result["branch"]["name"] == "main"

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {"name": "feature/x", "type": "branch", "target": {"hash": "abc"}},
        )
        result = self.adapter.execute(
            "bitbucket.branches.create",
            {
                "workspace": "w",
                "repo_slug": "r",
                "name": "feature/x",
                "target_hash": "abc",
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {
            "name": "feature/x",
            "target": {"hash": "abc"},
        }
        assert result["branch"]["name"] == "feature/x"

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "bitbucket.branches.delete",
            {"workspace": "w", "repo_slug": "r", "branch": "feature/x"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert "/refs/branches/feature/x" in args[1]
        assert result == {"deleted": True, "branch": "feature/x"}

    @patch("adapter.requests.Session.request")
    def test_delete_404(self, mock_request):
        mock_request.return_value = MockResponse(404)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.branches.delete",
                {"workspace": "w", "repo_slug": "r", "branch": "missing"},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND


class TestTags:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [{"name": "v1", "type": "tag", "target": {"hash": "abc"}}],
            },
        )
        result = self.adapter.execute(
            "bitbucket.tags.list",
            {"workspace": "w", "repo_slug": "r"},
            CREDS,
        )
        assert result["tags"][0]["name"] == "v1"

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {"name": "v2", "type": "tag", "target": {"hash": "abc"}},
        )
        result = self.adapter.execute(
            "bitbucket.tags.create",
            {
                "workspace": "w",
                "repo_slug": "r",
                "name": "v2",
                "target_hash": "abc",
                "message": "Release v2",
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["message"] == "Release v2"
        assert result["tag"]["name"] == "v2"

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "bitbucket.tags.delete",
            {"workspace": "w", "repo_slug": "r", "tag_name": "v2"},
            CREDS,
        )
        assert result == {"deleted": True, "tag_name": "v2"}


class TestSource:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_read_file(self, mock_request):
        mock_request.return_value = MockResponse(200, text="print('hello')\n")
        result = self.adapter.execute(
            "bitbucket.source.read",
            {"workspace": "w", "repo_slug": "r", "commit": "main", "path": "src/a.py"},
            CREDS,
        )
        assert result["type"] == "file"
        assert "hello" in result["content"]

    @patch("adapter.requests.Session.request")
    def test_read_dir_meta(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "path": "src/a.py",
                        "type": "commit_file",
                        "size": 12,
                        "commit": {"hash": "abc"},
                    }
                ],
            },
        )
        result = self.adapter.execute(
            "bitbucket.source.read",
            {
                "workspace": "w",
                "repo_slug": "r",
                "commit": "main",
                "path": "src/",
                "format": "meta",
            },
            CREDS,
        )
        assert result["type"] == "directory"
        assert result["entries"][0]["path"] == "src/a.py"

    @patch("adapter.requests.Session.request")
    def test_write(self, mock_request):
        mock_request.return_value = MockResponse(201)
        result = self.adapter.execute(
            "bitbucket.source.write",
            {
                "workspace": "w",
                "repo_slug": "r",
                "branch": "main",
                "message": "commit",
                "files": {"docs/a.md": "# hi"},
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert "files" in kwargs
        assert kwargs["data"] == {"branch": "main", "message": "commit"}
        assert result["committed"] is True
        assert result["paths"] == ["docs/a.md"]

    def test_write_empty_files(self):
        adapter = _make_adapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "bitbucket.source.write",
                {"workspace": "w", "repo_slug": "r", "files": {}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestDownloads:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "name": "release.tar.gz",
                        "size": 1024,
                        "downloads": 5,
                        "created_on": "t",
                        "user": {"display_name": "Alice"},
                    }
                ],
            },
        )
        result = self.adapter.execute(
            "bitbucket.downloads.list",
            {"workspace": "w", "repo_slug": "r"},
            CREDS,
        )
        assert result["downloads"][0]["name"] == "release.tar.gz"

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "bitbucket.downloads.delete",
            {"workspace": "w", "repo_slug": "r", "filename": "release.tar.gz"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert "/downloads/release.tar.gz" in args[1]
        assert result["deleted"] is True


class TestUserAndWorkspaces:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_user_get(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "uuid": "{u}",
                "username": "alice",
                "display_name": "Alice",
                "account_id": "acc",
                "nickname": "al",
                "created_on": "t",
            },
        )
        result = self.adapter.execute("bitbucket.user.get", {}, CREDS)
        assert result["user"]["username"] == "alice"

    @patch("adapter.requests.Session.request")
    def test_workspaces_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "type": "workspace_access",
                        "administrator": False,
                        "permission": "member",
                        "workspace": {
                            "uuid": "{w}",
                            "slug": "myteam",
                            "name": "My Team",
                            "type": "workspace",
                            "created_on": "t",
                        },
                    }
                ],
                "next": "n2",
            },
        )
        result = self.adapter.execute(
            "bitbucket.workspaces.list", {"role": "member", "pagelen": 10}, CREDS
        )
        args, kwargs = mock_request.call_args
        assert args[1] == "https://api.bitbucket.org/2.0/user/workspaces"
        assert kwargs["params"] == {"pagelen": 10}
        assert result == {
            "workspaces": [
                {
                    "uuid": "{w}",
                    "slug": "myteam",
                    "name": "My Team",
                    "type": "workspace",
                    "created_on": "t",
                    "permission": "member",
                    "administrator": False,
                }
            ],
            "next": "n2",
        }

    @patch("adapter.requests.Session.request")
    def test_workspaces_list_owner_filters_admin(self, mock_request):
        mock_request.return_value = MockResponse(200, {"values": []})
        self.adapter.execute("bitbucket.workspaces.list", {"role": "owner"}, CREDS)
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"administrator": "true"}

    @patch("adapter.requests.Session.request")
    def test_workspaces_list_administrator_and_sort(self, mock_request):
        mock_request.return_value = MockResponse(200, {"values": []})
        self.adapter.execute(
            "bitbucket.workspaces.list",
            {"role": "owner", "administrator": False, "sort": "-workspace.slug"},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["params"] == {"administrator": "false", "sort": "-workspace.slug"}

    @patch("adapter.requests.Session.request")
    def test_user_401(self, mock_request):
        mock_request.return_value = MockResponse(401)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute("bitbucket.user.get", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN


class TestWebhooks:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_list(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {
                "values": [
                    {
                        "uuid": "{h}",
                        "url": "https://hook",
                        "description": "d",
                        "active": True,
                        "events": ["repo:push"],
                    }
                ],
            },
        )
        result = self.adapter.execute(
            "bitbucket.webhooks.list",
            {"workspace": "w", "repo_slug": "r"},
            CREDS,
        )
        assert result["webhooks"][0]["url"] == "https://hook"

    @patch("adapter.requests.Session.request")
    def test_create(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "uuid": "{h}",
                "url": "https://hook",
                "description": "d",
                "active": True,
                "events": ["repo:push"],
            },
        )
        result = self.adapter.execute(
            "bitbucket.webhooks.create",
            {
                "workspace": "w",
                "repo_slug": "r",
                "url": "https://hook",
                "description": "d",
                "active": True,
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["url"] == "https://hook"
        assert kwargs["json"]["events"] == ["repo:push"]
        assert result["webhook"]["uuid"] == "{h}"

    @patch("adapter.requests.Session.request")
    def test_delete(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "bitbucket.webhooks.delete",
            {"workspace": "w", "repo_slug": "r", "uid": "{h}"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[0] == "DELETE"
        assert "/hooks/%7Bh%7D" in args[1]
        assert result == {"deleted": True, "uid": "{h}"}

    @patch("adapter.requests.Session.request")
    def test_create_404(self, mock_request):
        mock_request.return_value = MockResponse(404)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.webhooks.create",
                {"workspace": "w", "repo_slug": "missing", "url": "https://x"},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND


class TestPathEscaping:
    @patch("adapter.requests.Session.request")
    def test_workspace_uuid_is_encoded(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "main"})
        _make_adapter().execute(
            "bitbucket.branches.get",
            {"workspace": "{ws-uuid}", "repo_slug": "r", "branch": "main"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1].endswith("/repositories/%7Bws-uuid%7D/r/refs/branches/main")

    def test_dot_segment_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(
                "bitbucket.branches.get",
                {"workspace": "w", "repo_slug": "..", "branch": "main"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("bitbucket.repos.list", {"workspace": ".."}),
            ("bitbucket.repos.get", {"workspace": "w", "repo_slug": ".."}),
            ("bitbucket.repos.delete", {"workspace": "..", "repo_slug": "r"}),
            (
                "bitbucket.pullrequests.get",
                {"workspace": "w", "repo_slug": "r", "pull_request_id": ".."},
            ),
            (
                "bitbucket.pipelines.get",
                {"workspace": "w", "repo_slug": "r", "pipeline_uuid": ".."},
            ),
            (
                "bitbucket.branches.delete",
                {"workspace": "w", "repo_slug": "r", "branch": "a/../../x"},
            ),
            (
                "bitbucket.source.read",
                {"workspace": "w", "repo_slug": "r", "commit": "main", "path": "../x"},
            ),
            (
                "bitbucket.commits.list",
                {"workspace": "w", "repo_slug": "r", "branch": "../../user"},
            ),
        ],
    )
    def test_legacy_traversal_rejected(self, cap, params):
        with pytest.raises(ExecutionError) as exc:
            _make_adapter().execute(cap, params, CREDS)
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_legacy_segments_are_encoded(self, mock_request):
        mock_request.return_value = MockResponse(200, {"hash": "h"})
        _make_adapter().execute(
            "bitbucket.commits.get",
            {"workspace": "{ws}", "repo_slug": "r", "commit": "a?b#c"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1] == BASE_URL + "/repositories/%7Bws%7D/r/commit/a%3Fb%23c"

    @patch("adapter.requests.Session.request")
    def test_source_read_keeps_slashes_and_trailing_dir(self, mock_request):
        mock_request.return_value = MockResponse(200, {"values": []})
        _make_adapter().execute(
            "bitbucket.source.read",
            {"workspace": "w", "repo_slug": "r", "commit": "main", "path": "src/a b/"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1] == BASE_URL + "/repositories/w/r/src/main/src/a%20b/"


# --- Route coverage ---

BASE_URL = "https://api.bitbucket.org/2.0"

SAMPLE = {
    "id": 5,
    "uuid": "{u1}",
    "key": "k1",
    "name": "n1",
    "slug": "s1",
    "hash": "h1",
    "title": "t1",
    "email": "e@x.io",
    "key_id": "kid1",
    "permission": "read",
    "role": "PARTICIPANT",
    "status": "modified",
    "path": "p1",
    "public_key": {"key": "AAA"},
}


ROUTE_CASES = [
    {
        "cap": "bitbucket.pullrequests.comments.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pull_request_id": 1,
            "comment_id": 7,
        },
        "method": "GET",
        "path": "/repositories/w/r/pullrequests/1/comments/7",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["comment", "id", 5],
    },
    {
        "cap": "bitbucket.pullrequests.comments.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pull_request_id": 1,
            "comment_id": 7,
            "content": "content1",
        },
        "method": "PUT",
        "path": "/repositories/w/r/pullrequests/1/comments/7",
        "json": {"content": {"raw": "content1"}},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["comment", "id", 5],
    },
    {
        "cap": "bitbucket.pullrequests.comments.delete",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pull_request_id": 1,
            "comment_id": 7,
        },
        "method": "DELETE",
        "path": "/repositories/w/r/pullrequests/1/comments/7",
        "status": 204,
        "expect": {"deleted": True, "comment_id": 7},
    },
    {
        "cap": "bitbucket.pullrequests.comments.resolve",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pull_request_id": 1,
            "comment_id": 7,
        },
        "method": "POST",
        "path": "/repositories/w/r/pullrequests/1/comments/7/resolve",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["resolution", "id", 5],
    },
    {
        "cap": "bitbucket.pullrequests.comments.reopen",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pull_request_id": 1,
            "comment_id": 7,
        },
        "method": "DELETE",
        "path": "/repositories/w/r/pullrequests/1/comments/7/resolve",
        "status": 204,
        "expect": {"reopened": True, "comment_id": 7},
    },
    {
        "cap": "bitbucket.pullrequests.tasks.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pull_request_id": 1,
            "task_id": 7,
        },
        "method": "GET",
        "path": "/repositories/w/r/pullrequests/1/tasks/7",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["task", "id", 5],
    },
    {
        "cap": "bitbucket.pullrequests.tasks.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pull_request_id": 1,
            "task_id": 7,
            "content": "content1",
            "state": "RESOLVED",
        },
        "method": "PUT",
        "path": "/repositories/w/r/pullrequests/1/tasks/7",
        "json": {"content": {"raw": "content1"}, "state": "RESOLVED"},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["task", "id", 5],
    },
    {
        "cap": "bitbucket.pullrequests.tasks.delete",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pull_request_id": 1,
            "task_id": 7,
        },
        "method": "DELETE",
        "path": "/repositories/w/r/pullrequests/1/tasks/7",
        "status": 204,
        "expect": {"deleted": True, "task_id": 7},
    },
    {
        "cap": "bitbucket.pullrequests.patch",
        "params": {"workspace": "w", "repo_slug": "r", "pull_request_id": 1},
        "method": "GET",
        "path": "/repositories/w/r/pullrequests/1/patch",
        "status": 200,
        "text": "body text",
        "expect": {"patch": "body text"},
    },
    {
        "cap": "bitbucket.pullrequests.conflicts",
        "params": {"workspace": "w", "repo_slug": "r", "pull_request_id": 1},
        "method": "GET",
        "path": "/repositories/w/r/pullrequests/1/conflicts",
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["conflicts", "id", 5],
    },
    {
        "cap": "bitbucket.pullrequests.merge_task_status",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pull_request_id": 1,
            "task_id": "task_id1",
        },
        "method": "GET",
        "path": "/repositories/w/r/pullrequests/1/merge/task-status/task_id1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["merge_task", "id", 5],
    },
    {
        "cap": "bitbucket.pullrequests.mergeability",
        "params": {"workspace": "w", "repo_slug": "r", "pull_request_id": 1, "q": "q1"},
        "method": "GET",
        "path": "/repositories/w/r/pullrequests/1/mergeability/checks",
        "query": {"q": "q1"},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["mergeability", "id", 5],
    },
    {
        "cap": "bitbucket.pullrequests.repo_activity",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/pullrequests/activity",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["activity", "id", 5],
    },
    {
        "cap": "bitbucket.pullrequests.for_commit",
        "params": {"workspace": "w", "repo_slug": "r", "commit": "commit1", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/commit/commit1/pullrequests",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["pullrequests", "id", 5],
    },
    {
        "cap": "bitbucket.pullrequests.for_user",
        "params": {
            "workspace": "w",
            "selected_user": "selected_user1",
            "state": "OPEN",
            "page": 2,
        },
        "method": "GET",
        "path": "/workspaces/w/pullrequests/selected_user1",
        "query": {"state": "OPEN", "page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["pullrequests", "id", 5],
    },
    {
        "cap": "bitbucket.default_reviewers.list",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/default-reviewers",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["reviewers", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.default_reviewers.effective",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/effective-default-reviewers",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["reviewers", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.default_reviewers.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "target_username": "target_username1",
        },
        "method": "GET",
        "path": "/repositories/w/r/default-reviewers/target_username1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["reviewer", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.default_reviewers.add",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "target_username": "target_username1",
        },
        "method": "PUT",
        "path": "/repositories/w/r/default-reviewers/target_username1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["reviewer", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.default_reviewers.remove",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "target_username": "target_username1",
        },
        "method": "DELETE",
        "path": "/repositories/w/r/default-reviewers/target_username1",
        "status": 204,
        "expect": {"deleted": True, "target_username": "target_username1"},
    },
    {
        "cap": "bitbucket.merge_queues.list",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "target_branch": "target_branch1",
            "page": 2,
        },
        "method": "GET",
        "path": "/repositories/w/r/merge-queues",
        "query": {"target_branch": "target_branch1", "page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["merge_queues", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.merge_queues.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "merge_queue_uuid": "merge_queue_uuid1",
        },
        "method": "GET",
        "path": "/repositories/w/r/merge-queues/merge_queue_uuid1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["merge_queue", "id", 5],
    },
    {
        "cap": "bitbucket.merge_queues.pullrequests.list",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "merge_queue_uuid": "merge_queue_uuid1",
            "page": 2,
        },
        "method": "GET",
        "path": "/repositories/w/r/merge-queues/merge_queue_uuid1/queue",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["pullrequests", "id", 5],
    },
    {
        "cap": "bitbucket.merge_queues.pullrequests.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "merge_queue_uuid": "merge_queue_uuid1",
            "pullrequest_id": 7,
        },
        "method": "GET",
        "path": "/repositories/w/r/merge-queues/merge_queue_uuid1/queue/7",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["entry", "id", 5],
    },
    {
        "cap": "bitbucket.merge_queues.pullrequests.remove",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "merge_queue_uuid": "merge_queue_uuid1",
            "pullrequest_id": 7,
        },
        "method": "DELETE",
        "path": "/repositories/w/r/merge-queues/merge_queue_uuid1/queue/7",
        "status": 204,
        "expect": {"deleted": True, "pullrequest_id": 7},
    },
    {
        "cap": "bitbucket.repos.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "name": "name1",
            "description": "description1",
            "is_private": True,
            "language": "language1",
            "project": "project1",
            "mainbranch": "mainbranch1",
            "fork_policy": "allow_forks",
            "has_wiki": True,
            "website": "website1",
        },
        "method": "PUT",
        "path": "/repositories/w/r",
        "json": {
            "name": "name1",
            "description": "description1",
            "is_private": True,
            "language": "language1",
            "project": {"key": "project1"},
            "mainbranch": {"name": "mainbranch1"},
            "fork_policy": "allow_forks",
            "has_wiki": True,
            "website": "website1",
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["repo", "slug", "s1"],
    },
    {
        "cap": "bitbucket.repos.forks.list",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "q": "q1",
            "sort": "sort1",
            "role": "admin",
            "page": 2,
        },
        "method": "GET",
        "path": "/repositories/w/r/forks",
        "query": {"role": "admin", "q": "q1", "sort": "sort1", "page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["repos", "slug", "s1"],
    },
    {
        "cap": "bitbucket.repos.forks.create",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "name": "name1",
            "target_workspace": "target_workspace1",
            "description": "description1",
            "is_private": True,
            "project": "project1",
        },
        "method": "POST",
        "path": "/repositories/w/r/forks",
        "json": {
            "name": "name1",
            "workspace": {"slug": "target_workspace1"},
            "description": "description1",
            "is_private": True,
            "project": {"key": "project1"},
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["repo", "slug", "s1"],
    },
    {
        "cap": "bitbucket.repos.watchers.list",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/watchers",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["watchers", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.repos.permissions.users.list",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/permissions-config/users",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["permissions", "permission", "read"],
    },
    {
        "cap": "bitbucket.repos.permissions.users.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "selected_user_id": "selected_user_id1",
        },
        "method": "GET",
        "path": "/repositories/w/r/permissions-config/users/selected_user_id1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["permission", "permission", "read"],
    },
    {
        "cap": "bitbucket.repos.permissions.users.set",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "selected_user_id": "selected_user_id1",
            "permission": "read",
        },
        "method": "PUT",
        "path": "/repositories/w/r/permissions-config/users/selected_user_id1",
        "json": {"permission": "read"},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["permission", "permission", "read"],
    },
    {
        "cap": "bitbucket.repos.permissions.users.delete",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "selected_user_id": "selected_user_id1",
        },
        "method": "DELETE",
        "path": "/repositories/w/r/permissions-config/users/selected_user_id1",
        "status": 204,
        "expect": {"deleted": True, "selected_user_id": "selected_user_id1"},
    },
    {
        "cap": "bitbucket.repos.permissions.groups.list",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/permissions-config/groups",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["permissions", "permission", "read"],
    },
    {
        "cap": "bitbucket.repos.permissions.groups.get",
        "params": {"workspace": "w", "repo_slug": "r", "group_slug": "group_slug1"},
        "method": "GET",
        "path": "/repositories/w/r/permissions-config/groups/group_slug1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["permission", "permission", "read"],
    },
    {
        "cap": "bitbucket.repos.permissions.groups.set",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "group_slug": "group_slug1",
            "permission": "read",
        },
        "method": "PUT",
        "path": "/repositories/w/r/permissions-config/groups/group_slug1",
        "json": {"permission": "read"},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["permission", "permission", "read"],
    },
    {
        "cap": "bitbucket.repos.permissions.groups.delete",
        "params": {"workspace": "w", "repo_slug": "r", "group_slug": "group_slug1"},
        "method": "DELETE",
        "path": "/repositories/w/r/permissions-config/groups/group_slug1",
        "status": 204,
        "expect": {"deleted": True, "group_slug": "group_slug1"},
    },
    {
        "cap": "bitbucket.repos.override_settings.get",
        "params": {"workspace": "w", "repo_slug": "r"},
        "method": "GET",
        "path": "/repositories/w/r/override-settings",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["settings", "id", 5],
    },
    {
        "cap": "bitbucket.repos.override_settings.set",
        "params": {"workspace": "w", "repo_slug": "r", "settings": {"flag": True}},
        "method": "PUT",
        "path": "/repositories/w/r/override-settings",
        "json": {"flag": True},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["settings", "id", 5],
    },
    {
        "cap": "bitbucket.user.repository_permissions.list",
        "params": {"workspace": "w", "q": "q1", "sort": "sort1", "page": 2},
        "method": "GET",
        "path": "/user/workspaces/w/permissions/repositories",
        "query": {"q": "q1", "sort": "sort1", "page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["permissions", "permission", "read"],
    },
    {
        "cap": "bitbucket.webhooks.get",
        "params": {"workspace": "w", "repo_slug": "r", "uid": "uid1"},
        "method": "GET",
        "path": "/repositories/w/r/hooks/uid1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["webhook", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.webhooks.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "uid": "uid1",
            "url": "url1",
            "description": "description1",
            "active": True,
            "events": ["a1"],
            "secret": "secret1",
        },
        "method": "PUT",
        "path": "/repositories/w/r/hooks/uid1",
        "json": {
            "url": "url1",
            "description": "description1",
            "active": True,
            "events": ["a1"],
            "secret": "secret1",
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["webhook", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.commits.approve",
        "params": {"workspace": "w", "repo_slug": "r", "commit": "commit1"},
        "method": "POST",
        "path": "/repositories/w/r/commit/commit1/approve",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["participant", "role", "PARTICIPANT"],
    },
    {
        "cap": "bitbucket.commits.unapprove",
        "params": {"workspace": "w", "repo_slug": "r", "commit": "commit1"},
        "method": "DELETE",
        "path": "/repositories/w/r/commit/commit1/approve",
        "status": 204,
        "expect": {"unapproved": True, "commit": "commit1"},
    },
    {
        "cap": "bitbucket.commits.comments.list",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "q": "q1",
            "sort": "sort1",
            "page": 2,
        },
        "method": "GET",
        "path": "/repositories/w/r/commit/commit1/comments",
        "query": {"q": "q1", "sort": "sort1", "page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["comments", "id", 5],
    },
    {
        "cap": "bitbucket.commits.comments.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "comment_id": 7,
        },
        "method": "GET",
        "path": "/repositories/w/r/commit/commit1/comments/7",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["comment", "id", 5],
    },
    {
        "cap": "bitbucket.commits.comments.create",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "content": "content1",
            "path": "path1",
            "line_to": 7,
            "line_from": 7,
            "parent_id": 7,
        },
        "method": "POST",
        "path": "/repositories/w/r/commit/commit1/comments",
        "json": {
            "content": {"raw": "content1"},
            "inline": {"path": "path1", "to": 7, "from": 7},
            "parent": {"id": 7},
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["comment", "id", 5],
    },
    {
        "cap": "bitbucket.commits.comments.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "comment_id": 7,
            "content": "content1",
        },
        "method": "PUT",
        "path": "/repositories/w/r/commit/commit1/comments/7",
        "json": {"content": {"raw": "content1"}},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["comment", "id", 5],
    },
    {
        "cap": "bitbucket.commits.comments.delete",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "comment_id": 7,
        },
        "method": "DELETE",
        "path": "/repositories/w/r/commit/commit1/comments/7",
        "status": 204,
        "expect": {"deleted": True, "comment_id": 7},
    },
    {
        "cap": "bitbucket.commits.diffstat",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "spec": "spec1",
            "path": "path1",
            "ignore_whitespace": True,
            "merge": True,
            "renames": True,
            "topic": True,
            "page": 2,
        },
        "method": "GET",
        "path": "/repositories/w/r/diffstat/spec1",
        "query": {
            "path": "path1",
            "ignore_whitespace": "true",
            "merge": "true",
            "renames": "true",
            "topic": "true",
            "page": 2,
        },
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["files", "status", "modified"],
    },
    {
        "cap": "bitbucket.commits.patch",
        "params": {"workspace": "w", "repo_slug": "r", "spec": "spec1"},
        "method": "GET",
        "path": "/repositories/w/r/patch/spec1",
        "status": 200,
        "text": "body text",
        "expect": {"patch": "body text"},
    },
    {
        "cap": "bitbucket.commits.merge_base",
        "params": {"workspace": "w", "repo_slug": "r", "revspec": "revspec1"},
        "method": "GET",
        "path": "/repositories/w/r/merge-base/revspec1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["commit", "hash", "h1"],
    },
    {
        "cap": "bitbucket.commits.file_conflicts",
        "params": {"workspace": "w", "repo_slug": "r", "spec": "spec1", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/file-conflicts/spec1",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["conflicts", "id", 5],
    },
    {
        "cap": "bitbucket.commits.statuses.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "key": "key1",
        },
        "method": "GET",
        "path": "/repositories/w/r/commit/commit1/statuses/build/key1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["status", "key", "k1"],
    },
    {
        "cap": "bitbucket.commits.statuses.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "key": "key1",
            "state": "SUCCESSFUL",
            "name": "name1",
            "url": "url1",
            "description": "description1",
            "refname": "refname1",
        },
        "method": "PUT",
        "path": "/repositories/w/r/commit/commit1/statuses/build/key1",
        "json": {
            "state": "SUCCESSFUL",
            "name": "name1",
            "url": "url1",
            "description": "description1",
            "refname": "refname1",
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["status", "key", "k1"],
    },
    {
        "cap": "bitbucket.refs.list",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "q": "q1",
            "sort": "sort1",
            "page": 2,
        },
        "method": "GET",
        "path": "/repositories/w/r/refs",
        "query": {"q": "q1", "sort": "sort1", "page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["refs", "name", "n1"],
    },
    {
        "cap": "bitbucket.tags.get",
        "params": {"workspace": "w", "repo_slug": "r", "name": "release/v1"},
        "method": "GET",
        "path": "/repositories/w/r/refs/tags/release/v1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["tag", "name", "n1"],
    },
    {
        "cap": "bitbucket.source.root",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/src",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["entries", "path", "p1"],
    },
    {
        "cap": "bitbucket.source.history",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "path": "dir/file.txt",
            "renames": True,
            "q": "q1",
            "sort": "sort1",
            "page": 2,
        },
        "method": "GET",
        "path": "/repositories/w/r/filehistory/commit1/dir/file.txt",
        "query": {"renames": "true", "q": "q1", "sort": "sort1", "page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["entries", "path", "p1"],
    },
    {
        "cap": "bitbucket.reports.list",
        "params": {"workspace": "w", "repo_slug": "r", "commit": "commit1", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/commit/commit1/reports",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["reports", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.reports.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "report_id": "report_id1",
        },
        "method": "GET",
        "path": "/repositories/w/r/commit/commit1/reports/report_id1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["report", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.reports.upsert",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "report_id": "report_id1",
            "title": "title1",
            "details": "details1",
            "report_type": "SECURITY",
            "reporter": "reporter1",
            "link": "link1",
            "result": "PASSED",
            "logo_url": "logo_url1",
            "data": [{"kind": "feature"}],
        },
        "method": "PUT",
        "path": "/repositories/w/r/commit/commit1/reports/report_id1",
        "json": {
            "title": "title1",
            "details": "details1",
            "report_type": "SECURITY",
            "reporter": "reporter1",
            "link": "link1",
            "result": "PASSED",
            "logo_url": "logo_url1",
            "data": [{"kind": "feature"}],
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["report", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.reports.delete",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "report_id": "report_id1",
        },
        "method": "DELETE",
        "path": "/repositories/w/r/commit/commit1/reports/report_id1",
        "status": 204,
        "expect": {"deleted": True, "report_id": "report_id1"},
    },
    {
        "cap": "bitbucket.reports.annotations.list",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "report_id": "report_id1",
            "page": 2,
        },
        "method": "GET",
        "path": "/repositories/w/r/commit/commit1/reports/report_id1/annotations",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["annotations", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.reports.annotations.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "report_id": "report_id1",
            "annotation_id": "annotation_id1",
        },
        "method": "GET",
        "path": "/repositories/w/r/commit/commit1/reports/report_id1/annotations/annotation_id1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["annotation", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.reports.annotations.upsert",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "report_id": "report_id1",
            "annotation_id": "annotation_id1",
            "annotation_type": "VULNERABILITY",
            "summary": "summary1",
            "details": "details1",
            "path": "path1",
            "line": 7,
            "result": "PASSED",
            "severity": "CRITICAL",
            "link": "link1",
        },
        "method": "PUT",
        "path": "/repositories/w/r/commit/commit1/reports/report_id1/annotations/annotation_id1",
        "json": {
            "annotation_type": "VULNERABILITY",
            "summary": "summary1",
            "details": "details1",
            "path": "path1",
            "line": 7,
            "result": "PASSED",
            "severity": "CRITICAL",
            "link": "link1",
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["annotation", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.reports.annotations.delete",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "commit": "commit1",
            "report_id": "report_id1",
            "annotation_id": "annotation_id1",
        },
        "method": "DELETE",
        "path": "/repositories/w/r/commit/commit1/reports/report_id1/annotations/annotation_id1",
        "status": 204,
        "expect": {"deleted": True, "annotation_id": "annotation_id1"},
    },
    {
        "cap": "bitbucket.branch_restrictions.list",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "kind": "push",
            "pattern": "pattern1",
            "page": 2,
        },
        "method": "GET",
        "path": "/repositories/w/r/branch-restrictions",
        "query": {"kind": "push", "pattern": "pattern1", "page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["restrictions", "id", 5],
    },
    {
        "cap": "bitbucket.branch_restrictions.get",
        "params": {"workspace": "w", "repo_slug": "r", "id": 7},
        "method": "GET",
        "path": "/repositories/w/r/branch-restrictions/7",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["restriction", "id", 5],
    },
    {
        "cap": "bitbucket.branch_restrictions.create",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "kind": "push",
            "branch_match_kind": "glob",
            "pattern": "pattern1",
            "branch_type": "feature",
            "value": 7,
            "users": ["a1"],
            "groups": ["a1"],
        },
        "method": "POST",
        "path": "/repositories/w/r/branch-restrictions",
        "json": {
            "kind": "push",
            "branch_match_kind": "glob",
            "pattern": "pattern1",
            "branch_type": "feature",
            "value": 7,
            "users": [{"uuid": "a1"}],
            "groups": [{"slug": "a1"}],
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["restriction", "id", 5],
    },
    {
        "cap": "bitbucket.branch_restrictions.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "id": 7,
            "kind": "push",
            "branch_match_kind": "glob",
            "pattern": "pattern1",
            "branch_type": "feature",
            "value": 7,
            "users": ["a1"],
            "groups": ["a1"],
        },
        "method": "PUT",
        "path": "/repositories/w/r/branch-restrictions/7",
        "json": {
            "kind": "push",
            "branch_match_kind": "glob",
            "pattern": "pattern1",
            "branch_type": "feature",
            "value": 7,
            "users": [{"uuid": "a1"}],
            "groups": [{"slug": "a1"}],
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["restriction", "id", 5],
    },
    {
        "cap": "bitbucket.branch_restrictions.delete",
        "params": {"workspace": "w", "repo_slug": "r", "id": 7},
        "method": "DELETE",
        "path": "/repositories/w/r/branch-restrictions/7",
        "status": 204,
        "expect": {"deleted": True, "id": 7},
    },
    {
        "cap": "bitbucket.branching_model.get",
        "params": {"workspace": "w", "repo_slug": "r"},
        "method": "GET",
        "path": "/repositories/w/r/branching-model",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["branching_model", "id", 5],
    },
    {
        "cap": "bitbucket.branching_model.effective",
        "params": {"workspace": "w", "repo_slug": "r"},
        "method": "GET",
        "path": "/repositories/w/r/effective-branching-model",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["branching_model", "id", 5],
    },
    {
        "cap": "bitbucket.branching_model.settings.get",
        "params": {"workspace": "w", "repo_slug": "r"},
        "method": "GET",
        "path": "/repositories/w/r/branching-model/settings",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["settings", "id", 5],
    },
    {
        "cap": "bitbucket.branching_model.settings.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "development": {"flag": True},
            "production": {"flag": True},
            "branch_types": [{"kind": "feature"}],
        },
        "method": "PUT",
        "path": "/repositories/w/r/branching-model/settings",
        "json": {
            "development": {"flag": True},
            "production": {"flag": True},
            "branch_types": [{"kind": "feature"}],
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["settings", "id", 5],
    },
    {
        "cap": "bitbucket.projects.branching_model.get",
        "params": {"workspace": "w", "project_key": "project_key1"},
        "method": "GET",
        "path": "/workspaces/w/projects/project_key1/branching-model",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["branching_model", "id", 5],
    },
    {
        "cap": "bitbucket.projects.branching_model.settings.get",
        "params": {"workspace": "w", "project_key": "project_key1"},
        "method": "GET",
        "path": "/workspaces/w/projects/project_key1/branching-model/settings",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["settings", "id", 5],
    },
    {
        "cap": "bitbucket.projects.branching_model.settings.update",
        "params": {
            "workspace": "w",
            "project_key": "project_key1",
            "development": {"flag": True},
            "production": {"flag": True},
            "branch_types": [{"kind": "feature"}],
        },
        "method": "PUT",
        "path": "/workspaces/w/projects/project_key1/branching-model/settings",
        "json": {
            "development": {"flag": True},
            "production": {"flag": True},
            "branch_types": [{"kind": "feature"}],
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["settings", "id", 5],
    },
    {
        "cap": "bitbucket.pipelines.steps.list",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pipeline_uuid": "pipeline_uuid1",
            "page": 2,
        },
        "method": "GET",
        "path": "/repositories/w/r/pipelines/pipeline_uuid1/steps",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["steps", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.steps.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pipeline_uuid": "pipeline_uuid1",
            "step_uuid": "step_uuid1",
        },
        "method": "GET",
        "path": "/repositories/w/r/pipelines/pipeline_uuid1/steps/step_uuid1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["step", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.steps.log",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pipeline_uuid": "pipeline_uuid1",
            "step_uuid": "step_uuid1",
        },
        "method": "GET",
        "path": "/repositories/w/r/pipelines/pipeline_uuid1/steps/step_uuid1/log",
        "status": 200,
        "text": "body text",
        "expect": {"log": "body text"},
    },
    {
        "cap": "bitbucket.pipelines.steps.container_log",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pipeline_uuid": "pipeline_uuid1",
            "step_uuid": "step_uuid1",
            "log_uuid": "log_uuid1",
        },
        "method": "GET",
        "path": "/repositories/w/r/pipelines/pipeline_uuid1/steps/step_uuid1/logs/log_uuid1",
        "status": 200,
        "text": "body text",
        "expect": {"log": "body text"},
    },
    {
        "cap": "bitbucket.pipelines.test_reports.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pipeline_uuid": "pipeline_uuid1",
            "step_uuid": "step_uuid1",
        },
        "method": "GET",
        "path": "/repositories/w/r/pipelines/pipeline_uuid1/steps/step_uuid1/test_reports",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["test_report", "id", 5],
    },
    {
        "cap": "bitbucket.pipelines.test_reports.cases",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pipeline_uuid": "pipeline_uuid1",
            "step_uuid": "step_uuid1",
            "page": 2,
        },
        "method": "GET",
        "path": "/repositories/w/r/pipelines/pipeline_uuid1/steps/step_uuid1/test_reports/test_cases",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["test_cases", "id", 5],
    },
    {
        "cap": "bitbucket.pipelines.test_reports.case_reasons",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "pipeline_uuid": "pipeline_uuid1",
            "step_uuid": "step_uuid1",
            "test_case_uuid": "test_case_uuid1",
        },
        "method": "GET",
        "path": "/repositories/w/r/pipelines/pipeline_uuid1/steps/step_uuid1/test_reports/test_cases/test_case_uuid1/test_case_reasons",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["reasons", "id", 5],
    },
    {
        "cap": "bitbucket.pipelines.config.get",
        "params": {"workspace": "w", "repo_slug": "r"},
        "method": "GET",
        "path": "/repositories/w/r/pipelines_config",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["config", "id", 5],
    },
    {
        "cap": "bitbucket.pipelines.config.update",
        "params": {"workspace": "w", "repo_slug": "r", "enabled": True},
        "method": "PUT",
        "path": "/repositories/w/r/pipelines_config",
        "json": {"enabled": True},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["config", "id", 5],
    },
    {
        "cap": "bitbucket.pipelines.build_number.update",
        "params": {"workspace": "w", "repo_slug": "r", "next": 7},
        "method": "PUT",
        "path": "/repositories/w/r/pipelines_config/build_number",
        "json": {"next": 7},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["build_number", "id", 5],
    },
    {
        "cap": "bitbucket.pipelines.schedules.list",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/pipelines_config/schedules",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["schedules", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.schedules.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "schedule_uuid": "schedule_uuid1",
        },
        "method": "GET",
        "path": "/repositories/w/r/pipelines_config/schedules/schedule_uuid1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["schedule", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.schedules.create",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "ref_name": "ref_name1",
            "cron_pattern": "cron_pattern1",
            "selector_type": "branches",
            "selector_pattern": "selector_pattern1",
            "enabled": True,
        },
        "method": "POST",
        "path": "/repositories/w/r/pipelines_config/schedules",
        "json": {
            "type": "pipeline_schedule",
            "target": {
                "type": "pipeline_ref_target",
                "ref_type": "branch",
                "ref_name": "ref_name1",
                "selector": {"type": "branches", "pattern": "selector_pattern1"},
            },
            "cron_pattern": "cron_pattern1",
            "enabled": True,
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["schedule", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.schedules.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "schedule_uuid": "schedule_uuid1",
            "enabled": True,
        },
        "method": "PUT",
        "path": "/repositories/w/r/pipelines_config/schedules/schedule_uuid1",
        "json": {"type": "pipeline_schedule", "enabled": True},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["schedule", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.schedules.delete",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "schedule_uuid": "schedule_uuid1",
        },
        "method": "DELETE",
        "path": "/repositories/w/r/pipelines_config/schedules/schedule_uuid1",
        "status": 204,
        "expect": {"deleted": True, "schedule_uuid": "schedule_uuid1"},
    },
    {
        "cap": "bitbucket.pipelines.schedules.executions",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "schedule_uuid": "schedule_uuid1",
            "page": 2,
        },
        "method": "GET",
        "path": "/repositories/w/r/pipelines_config/schedules/schedule_uuid1/executions",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["executions", "id", 5],
    },
    {
        "cap": "bitbucket.pipelines.ssh.key_pair.get",
        "params": {"workspace": "w", "repo_slug": "r"},
        "method": "GET",
        "path": "/repositories/w/r/pipelines_config/ssh/key_pair",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["key_pair", "public_key", {"key": "AAA"}],
    },
    {
        "cap": "bitbucket.pipelines.ssh.key_pair.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "private_key": "private_key1",
            "public_key": "public_key1",
        },
        "method": "PUT",
        "path": "/repositories/w/r/pipelines_config/ssh/key_pair",
        "json": {"private_key": "private_key1", "public_key": "public_key1"},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["key_pair", "public_key", {"key": "AAA"}],
    },
    {
        "cap": "bitbucket.pipelines.ssh.key_pair.delete",
        "params": {"workspace": "w", "repo_slug": "r"},
        "method": "DELETE",
        "path": "/repositories/w/r/pipelines_config/ssh/key_pair",
        "status": 204,
        "expect": {"deleted": True, "repo_slug": "r"},
    },
    {
        "cap": "bitbucket.pipelines.ssh.known_hosts.list",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/pipelines_config/ssh/known_hosts",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["known_hosts", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.ssh.known_hosts.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "known_host_uuid": "known_host_uuid1",
        },
        "method": "GET",
        "path": "/repositories/w/r/pipelines_config/ssh/known_hosts/known_host_uuid1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["known_host", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.ssh.known_hosts.create",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "hostname": "hostname1",
            "key_type": "key_type1",
            "key": "key1",
        },
        "method": "POST",
        "path": "/repositories/w/r/pipelines_config/ssh/known_hosts",
        "json": {
            "type": "pipeline_known_host",
            "hostname": "hostname1",
            "public_key": {"key_type": "key_type1", "key": "key1"},
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["known_host", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.ssh.known_hosts.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "known_host_uuid": "known_host_uuid1",
            "hostname": "hostname1",
            "key_type": "key_type1",
            "key": "key1",
        },
        "method": "PUT",
        "path": "/repositories/w/r/pipelines_config/ssh/known_hosts/known_host_uuid1",
        "json": {
            "type": "pipeline_known_host",
            "hostname": "hostname1",
            "public_key": {"key_type": "key_type1", "key": "key1"},
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["known_host", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.ssh.known_hosts.delete",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "known_host_uuid": "known_host_uuid1",
        },
        "method": "DELETE",
        "path": "/repositories/w/r/pipelines_config/ssh/known_hosts/known_host_uuid1",
        "status": 204,
        "expect": {"deleted": True, "known_host_uuid": "known_host_uuid1"},
    },
    {
        "cap": "bitbucket.pipelines.variables.list",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/pipelines_config/variables",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["variables", "key", "k1"],
    },
    {
        "cap": "bitbucket.pipelines.variables.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "variable_uuid": "variable_uuid1",
        },
        "method": "GET",
        "path": "/repositories/w/r/pipelines_config/variables/variable_uuid1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["variable", "key", "k1"],
    },
    {
        "cap": "bitbucket.pipelines.variables.create",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "key": "key1",
            "value": "value1",
            "secured": True,
        },
        "method": "POST",
        "path": "/repositories/w/r/pipelines_config/variables",
        "json": {
            "type": "pipeline_variable",
            "key": "key1",
            "value": "value1",
            "secured": True,
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["variable", "key", "k1"],
    },
    {
        "cap": "bitbucket.pipelines.variables.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "variable_uuid": "variable_uuid1",
            "key": "key1",
            "value": "value1",
            "secured": True,
        },
        "method": "PUT",
        "path": "/repositories/w/r/pipelines_config/variables/variable_uuid1",
        "json": {
            "type": "pipeline_variable",
            "key": "key1",
            "value": "value1",
            "secured": True,
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["variable", "key", "k1"],
    },
    {
        "cap": "bitbucket.pipelines.variables.delete",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "variable_uuid": "variable_uuid1",
        },
        "method": "DELETE",
        "path": "/repositories/w/r/pipelines_config/variables/variable_uuid1",
        "status": 204,
        "expect": {"deleted": True, "variable_uuid": "variable_uuid1"},
    },
    {
        "cap": "bitbucket.pipelines.workspace_variables.list",
        "params": {"workspace": "w", "page": 2},
        "method": "GET",
        "path": "/workspaces/w/pipelines-config/variables",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["variables", "key", "k1"],
    },
    {
        "cap": "bitbucket.pipelines.workspace_variables.get",
        "params": {"workspace": "w", "variable_uuid": "variable_uuid1"},
        "method": "GET",
        "path": "/workspaces/w/pipelines-config/variables/variable_uuid1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["variable", "key", "k1"],
    },
    {
        "cap": "bitbucket.pipelines.workspace_variables.create",
        "params": {"workspace": "w", "key": "key1", "value": "value1", "secured": True},
        "method": "POST",
        "path": "/workspaces/w/pipelines-config/variables",
        "json": {
            "type": "pipeline_variable",
            "key": "key1",
            "value": "value1",
            "secured": True,
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["variable", "key", "k1"],
    },
    {
        "cap": "bitbucket.pipelines.workspace_variables.update",
        "params": {
            "workspace": "w",
            "variable_uuid": "variable_uuid1",
            "key": "key1",
            "value": "value1",
            "secured": True,
        },
        "method": "PUT",
        "path": "/workspaces/w/pipelines-config/variables/variable_uuid1",
        "json": {
            "type": "pipeline_variable",
            "key": "key1",
            "value": "value1",
            "secured": True,
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["variable", "key", "k1"],
    },
    {
        "cap": "bitbucket.pipelines.workspace_variables.delete",
        "params": {"workspace": "w", "variable_uuid": "variable_uuid1"},
        "method": "DELETE",
        "path": "/workspaces/w/pipelines-config/variables/variable_uuid1",
        "status": 204,
        "expect": {"deleted": True, "variable_uuid": "variable_uuid1"},
    },
    {
        "cap": "bitbucket.pipelines.caches.list",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/pipelines-config/caches",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["caches", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.caches.delete",
        "params": {"workspace": "w", "repo_slug": "r", "cache_uuid": "cache_uuid1"},
        "method": "DELETE",
        "path": "/repositories/w/r/pipelines-config/caches/cache_uuid1",
        "status": 204,
        "expect": {"deleted": True, "cache_uuid": "cache_uuid1"},
    },
    {
        "cap": "bitbucket.pipelines.caches.delete_by_name",
        "params": {"workspace": "w", "repo_slug": "r", "name": "name1"},
        "method": "DELETE",
        "path": "/repositories/w/r/pipelines-config/caches",
        "query": {"name": "name1"},
        "status": 204,
        "expect": {"deleted": True, "name": "name1"},
    },
    {
        "cap": "bitbucket.pipelines.caches.content_uri",
        "params": {"workspace": "w", "repo_slug": "r", "cache_uuid": "cache_uuid1"},
        "method": "GET",
        "path": "/repositories/w/r/pipelines-config/caches/cache_uuid1/content-uri",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["content", "id", 5],
    },
    {
        "cap": "bitbucket.pipelines.runners.list",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/pipelines-config/runners",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["runners", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.runners.get",
        "params": {"workspace": "w", "repo_slug": "r", "runner_uuid": "runner_uuid1"},
        "method": "GET",
        "path": "/repositories/w/r/pipelines-config/runners/runner_uuid1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["runner", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.runners.create",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "name": "name1",
            "labels": ["a1"],
        },
        "method": "POST",
        "path": "/repositories/w/r/pipelines-config/runners",
        "json": {"name": "name1", "labels": ["a1"]},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["runner", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.runners.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "runner_uuid": "runner_uuid1",
            "name": "name1",
            "labels": ["a1"],
        },
        "method": "PUT",
        "path": "/repositories/w/r/pipelines-config/runners/runner_uuid1",
        "json": {"name": "name1", "labels": ["a1"]},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["runner", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.runners.delete",
        "params": {"workspace": "w", "repo_slug": "r", "runner_uuid": "runner_uuid1"},
        "method": "DELETE",
        "path": "/repositories/w/r/pipelines-config/runners/runner_uuid1",
        "status": 204,
        "expect": {"deleted": True, "runner_uuid": "runner_uuid1"},
    },
    {
        "cap": "bitbucket.pipelines.workspace_runners.list",
        "params": {"workspace": "w", "page": 2},
        "method": "GET",
        "path": "/workspaces/w/pipelines-config/runners",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["runners", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.workspace_runners.get",
        "params": {"workspace": "w", "runner_uuid": "runner_uuid1"},
        "method": "GET",
        "path": "/workspaces/w/pipelines-config/runners/runner_uuid1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["runner", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.workspace_runners.create",
        "params": {"workspace": "w", "name": "name1", "labels": ["a1"]},
        "method": "POST",
        "path": "/workspaces/w/pipelines-config/runners",
        "json": {"name": "name1", "labels": ["a1"]},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["runner", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.workspace_runners.update",
        "params": {
            "workspace": "w",
            "runner_uuid": "runner_uuid1",
            "name": "name1",
            "labels": ["a1"],
        },
        "method": "PUT",
        "path": "/workspaces/w/pipelines-config/runners/runner_uuid1",
        "json": {"name": "name1", "labels": ["a1"]},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["runner", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.pipelines.workspace_runners.delete",
        "params": {"workspace": "w", "runner_uuid": "runner_uuid1"},
        "method": "DELETE",
        "path": "/workspaces/w/pipelines-config/runners/runner_uuid1",
        "status": 204,
        "expect": {"deleted": True, "runner_uuid": "runner_uuid1"},
    },
    {
        "cap": "bitbucket.environments.list",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/environments",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["environments", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.environments.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "environment_uuid": "environment_uuid1",
        },
        "method": "GET",
        "path": "/repositories/w/r/environments/environment_uuid1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["environment", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.environments.create",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "name": "name1",
            "environment_type": "Test",
        },
        "method": "POST",
        "path": "/repositories/w/r/environments",
        "json": {
            "type": "deployment_environment",
            "environment_type": {"type": "deployment_environment_type", "name": "Test"},
            "name": "name1",
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["environment", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.environments.rename",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "environment_uuid": "environment_uuid1",
            "name": "name1",
        },
        "method": "POST",
        "path": "/repositories/w/r/environments/environment_uuid1/changes",
        "json": {"change": {"name": "name1"}},
        "status": 204,
        "expect": {"updated": True, "environment_uuid": "environment_uuid1"},
    },
    {
        "cap": "bitbucket.environments.delete",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "environment_uuid": "environment_uuid1",
        },
        "method": "DELETE",
        "path": "/repositories/w/r/environments/environment_uuid1",
        "status": 204,
        "expect": {"deleted": True, "environment_uuid": "environment_uuid1"},
    },
    {
        "cap": "bitbucket.deployments.list",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/deployments",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["deployments", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.deployments.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "deployment_uuid": "deployment_uuid1",
        },
        "method": "GET",
        "path": "/repositories/w/r/deployments/deployment_uuid1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["deployment", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.deployments.variables.list",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "environment_uuid": "environment_uuid1",
            "page": 2,
        },
        "method": "GET",
        "path": "/repositories/w/r/deployments_config/environments/environment_uuid1/variables",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["variables", "key", "k1"],
    },
    {
        "cap": "bitbucket.deployments.variables.create",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "environment_uuid": "environment_uuid1",
            "key": "key1",
            "value": "value1",
            "secured": True,
        },
        "method": "POST",
        "path": "/repositories/w/r/deployments_config/environments/environment_uuid1/variables",
        "json": {
            "type": "deployment_variable",
            "key": "key1",
            "value": "value1",
            "secured": True,
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["variable", "key", "k1"],
    },
    {
        "cap": "bitbucket.deployments.variables.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "environment_uuid": "environment_uuid1",
            "variable_uuid": "variable_uuid1",
            "key": "key1",
            "value": "value1",
            "secured": True,
        },
        "method": "PUT",
        "path": "/repositories/w/r/deployments_config/environments/environment_uuid1/variables/variable_uuid1",
        "json": {
            "type": "deployment_variable",
            "key": "key1",
            "value": "value1",
            "secured": True,
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["variable", "key", "k1"],
    },
    {
        "cap": "bitbucket.deployments.variables.delete",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "environment_uuid": "environment_uuid1",
            "variable_uuid": "variable_uuid1",
        },
        "method": "DELETE",
        "path": "/repositories/w/r/deployments_config/environments/environment_uuid1/variables/variable_uuid1",
        "status": 204,
        "expect": {"deleted": True, "variable_uuid": "variable_uuid1"},
    },
    {
        "cap": "bitbucket.deploy_keys.list",
        "params": {"workspace": "w", "repo_slug": "r", "page": 2},
        "method": "GET",
        "path": "/repositories/w/r/deploy-keys",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["deploy_keys", "id", 5],
    },
    {
        "cap": "bitbucket.deploy_keys.get",
        "params": {"workspace": "w", "repo_slug": "r", "key_id": 7},
        "method": "GET",
        "path": "/repositories/w/r/deploy-keys/7",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["deploy_key", "id", 5],
    },
    {
        "cap": "bitbucket.deploy_keys.create",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "key": "key1",
            "label": "label1",
        },
        "method": "POST",
        "path": "/repositories/w/r/deploy-keys",
        "json": {"key": "key1", "label": "label1"},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["deploy_key", "id", 5],
    },
    {
        "cap": "bitbucket.deploy_keys.update",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "key_id": 7,
            "key": "key1",
            "label": "label1",
        },
        "method": "PUT",
        "path": "/repositories/w/r/deploy-keys/7",
        "json": {"key": "key1", "label": "label1"},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["deploy_key", "id", 5],
    },
    {
        "cap": "bitbucket.deploy_keys.delete",
        "params": {"workspace": "w", "repo_slug": "r", "key_id": 7},
        "method": "DELETE",
        "path": "/repositories/w/r/deploy-keys/7",
        "status": 204,
        "expect": {"deleted": True, "key_id": 7},
    },
    {
        "cap": "bitbucket.projects.deploy_keys.list",
        "params": {"workspace": "w", "project_key": "project_key1", "page": 2},
        "method": "GET",
        "path": "/workspaces/w/projects/project_key1/deploy-keys",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["deploy_keys", "id", 5],
    },
    {
        "cap": "bitbucket.projects.deploy_keys.get",
        "params": {"workspace": "w", "project_key": "project_key1", "key_id": 7},
        "method": "GET",
        "path": "/workspaces/w/projects/project_key1/deploy-keys/7",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["deploy_key", "id", 5],
    },
    {
        "cap": "bitbucket.projects.deploy_keys.create",
        "params": {
            "workspace": "w",
            "project_key": "project_key1",
            "key": "key1",
            "label": "label1",
        },
        "method": "POST",
        "path": "/workspaces/w/projects/project_key1/deploy-keys",
        "json": {"key": "key1", "label": "label1"},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["deploy_key", "id", 5],
    },
    {
        "cap": "bitbucket.projects.deploy_keys.delete",
        "params": {"workspace": "w", "project_key": "project_key1", "key_id": 7},
        "method": "DELETE",
        "path": "/workspaces/w/projects/project_key1/deploy-keys/7",
        "status": 204,
        "expect": {"deleted": True, "key_id": 7},
    },
    {
        "cap": "bitbucket.projects.list",
        "params": {"workspace": "w", "q": "q1", "sort": "sort1", "page": 2},
        "method": "GET",
        "path": "/workspaces/w/projects",
        "query": {"q": "q1", "sort": "sort1", "page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["projects", "key", "k1"],
    },
    {
        "cap": "bitbucket.projects.get",
        "params": {"workspace": "w", "project_key": "project_key1"},
        "method": "GET",
        "path": "/workspaces/w/projects/project_key1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["project", "key", "k1"],
    },
    {
        "cap": "bitbucket.projects.create",
        "params": {
            "workspace": "w",
            "key": "key1",
            "name": "name1",
            "description": "description1",
            "is_private": True,
        },
        "method": "POST",
        "path": "/workspaces/w/projects",
        "json": {
            "key": "key1",
            "name": "name1",
            "description": "description1",
            "is_private": True,
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["project", "key", "k1"],
    },
    {
        "cap": "bitbucket.projects.update",
        "params": {
            "workspace": "w",
            "project_key": "project_key1",
            "new_key": "new_key1",
            "name": "name1",
            "description": "description1",
            "is_private": True,
        },
        "method": "PUT",
        "path": "/workspaces/w/projects/project_key1",
        "json": {
            "key": "new_key1",
            "name": "name1",
            "description": "description1",
            "is_private": True,
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["project", "key", "k1"],
    },
    {
        "cap": "bitbucket.projects.delete",
        "params": {"workspace": "w", "project_key": "project_key1"},
        "method": "DELETE",
        "path": "/workspaces/w/projects/project_key1",
        "status": 204,
        "expect": {"deleted": True, "project_key": "project_key1"},
    },
    {
        "cap": "bitbucket.projects.default_reviewers.list",
        "params": {"workspace": "w", "project_key": "project_key1", "page": 2},
        "method": "GET",
        "path": "/workspaces/w/projects/project_key1/default-reviewers",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["reviewers", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.projects.default_reviewers.get",
        "params": {
            "workspace": "w",
            "project_key": "project_key1",
            "selected_user": "selected_user1",
        },
        "method": "GET",
        "path": "/workspaces/w/projects/project_key1/default-reviewers/selected_user1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["reviewer", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.projects.default_reviewers.add",
        "params": {
            "workspace": "w",
            "project_key": "project_key1",
            "selected_user": "selected_user1",
        },
        "method": "PUT",
        "path": "/workspaces/w/projects/project_key1/default-reviewers/selected_user1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["reviewer", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.projects.default_reviewers.remove",
        "params": {
            "workspace": "w",
            "project_key": "project_key1",
            "selected_user": "selected_user1",
        },
        "method": "DELETE",
        "path": "/workspaces/w/projects/project_key1/default-reviewers/selected_user1",
        "status": 204,
        "expect": {"deleted": True, "selected_user": "selected_user1"},
    },
    {
        "cap": "bitbucket.projects.permissions.users.list",
        "params": {"workspace": "w", "project_key": "project_key1", "page": 2},
        "method": "GET",
        "path": "/workspaces/w/projects/project_key1/permissions-config/users",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["permissions", "permission", "read"],
    },
    {
        "cap": "bitbucket.projects.permissions.users.get",
        "params": {
            "workspace": "w",
            "project_key": "project_key1",
            "selected_user_id": "selected_user_id1",
        },
        "method": "GET",
        "path": "/workspaces/w/projects/project_key1/permissions-config/users/selected_user_id1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["permission", "permission", "read"],
    },
    {
        "cap": "bitbucket.projects.permissions.users.set",
        "params": {
            "workspace": "w",
            "project_key": "project_key1",
            "selected_user_id": "selected_user_id1",
            "permission": "read",
        },
        "method": "PUT",
        "path": "/workspaces/w/projects/project_key1/permissions-config/users/selected_user_id1",
        "json": {"permission": "read"},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["permission", "permission", "read"],
    },
    {
        "cap": "bitbucket.projects.permissions.users.delete",
        "params": {
            "workspace": "w",
            "project_key": "project_key1",
            "selected_user_id": "selected_user_id1",
        },
        "method": "DELETE",
        "path": "/workspaces/w/projects/project_key1/permissions-config/users/selected_user_id1",
        "status": 204,
        "expect": {"deleted": True, "selected_user_id": "selected_user_id1"},
    },
    {
        "cap": "bitbucket.projects.permissions.groups.list",
        "params": {"workspace": "w", "project_key": "project_key1", "page": 2},
        "method": "GET",
        "path": "/workspaces/w/projects/project_key1/permissions-config/groups",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["permissions", "permission", "read"],
    },
    {
        "cap": "bitbucket.projects.permissions.groups.get",
        "params": {
            "workspace": "w",
            "project_key": "project_key1",
            "group_slug": "group_slug1",
        },
        "method": "GET",
        "path": "/workspaces/w/projects/project_key1/permissions-config/groups/group_slug1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["permission", "permission", "read"],
    },
    {
        "cap": "bitbucket.projects.permissions.groups.set",
        "params": {
            "workspace": "w",
            "project_key": "project_key1",
            "group_slug": "group_slug1",
            "permission": "read",
        },
        "method": "PUT",
        "path": "/workspaces/w/projects/project_key1/permissions-config/groups/group_slug1",
        "json": {"permission": "read"},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["permission", "permission", "read"],
    },
    {
        "cap": "bitbucket.projects.permissions.groups.delete",
        "params": {
            "workspace": "w",
            "project_key": "project_key1",
            "group_slug": "group_slug1",
        },
        "method": "DELETE",
        "path": "/workspaces/w/projects/project_key1/permissions-config/groups/group_slug1",
        "status": 204,
        "expect": {"deleted": True, "group_slug": "group_slug1"},
    },
    {
        "cap": "bitbucket.workspaces.get",
        "params": {"workspace": "w"},
        "method": "GET",
        "path": "/workspaces/w",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["workspace", "slug", "s1"],
    },
    {
        "cap": "bitbucket.workspaces.members.list",
        "params": {"workspace": "w", "page": 2},
        "method": "GET",
        "path": "/workspaces/w/members",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["members", "permission", "read"],
    },
    {
        "cap": "bitbucket.workspaces.members.get",
        "params": {"workspace": "w", "member": "member1"},
        "method": "GET",
        "path": "/workspaces/w/members/member1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["member", "permission", "read"],
    },
    {
        "cap": "bitbucket.workspaces.permissions.list",
        "params": {"workspace": "w", "q": "q1", "page": 2},
        "method": "GET",
        "path": "/workspaces/w/permissions",
        "query": {"q": "q1", "page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["permissions", "permission", "read"],
    },
    {
        "cap": "bitbucket.workspaces.permissions.repositories.list",
        "params": {"workspace": "w", "q": "q1", "sort": "sort1", "page": 2},
        "method": "GET",
        "path": "/workspaces/w/permissions/repositories",
        "query": {"q": "q1", "sort": "sort1", "page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["permissions", "permission", "read"],
    },
    {
        "cap": "bitbucket.workspaces.permissions.repositories.get",
        "params": {
            "workspace": "w",
            "repo_slug": "r",
            "q": "q1",
            "sort": "sort1",
            "page": 2,
        },
        "method": "GET",
        "path": "/workspaces/w/permissions/repositories/r",
        "query": {"q": "q1", "sort": "sort1", "page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["permissions", "permission", "read"],
    },
    {
        "cap": "bitbucket.workspaces.hooks.list",
        "params": {"workspace": "w", "page": 2},
        "method": "GET",
        "path": "/workspaces/w/hooks",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["webhooks", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.workspaces.hooks.get",
        "params": {"workspace": "w", "uid": "uid1"},
        "method": "GET",
        "path": "/workspaces/w/hooks/uid1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["webhook", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.workspaces.hooks.create",
        "params": {
            "workspace": "w",
            "url": "url1",
            "description": "description1",
            "active": True,
            "events": ["a1"],
            "secret": "secret1",
        },
        "method": "POST",
        "path": "/workspaces/w/hooks",
        "json": {
            "url": "url1",
            "description": "description1",
            "active": True,
            "events": ["a1"],
            "secret": "secret1",
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["webhook", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.workspaces.hooks.update",
        "params": {
            "workspace": "w",
            "uid": "uid1",
            "url": "url1",
            "description": "description1",
            "active": True,
            "events": ["a1"],
            "secret": "secret1",
        },
        "method": "PUT",
        "path": "/workspaces/w/hooks/uid1",
        "json": {
            "url": "url1",
            "description": "description1",
            "active": True,
            "events": ["a1"],
            "secret": "secret1",
        },
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["webhook", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.workspaces.hooks.delete",
        "params": {"workspace": "w", "uid": "uid1"},
        "method": "DELETE",
        "path": "/workspaces/w/hooks/uid1",
        "status": 204,
        "expect": {"deleted": True, "uid": "uid1"},
    },
    {
        "cap": "bitbucket.workspaces.gpg_public_key",
        "params": {"workspace": "w"},
        "method": "GET",
        "path": "/workspaces/w/settings/gpg/public-key",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["key", "id", 5],
    },
    {
        "cap": "bitbucket.user.workspaces.permission",
        "params": {"workspace": "w"},
        "method": "GET",
        "path": "/user/workspaces/w/permission",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["permission", "permission", "read"],
    },
    {
        "cap": "bitbucket.users.get",
        "params": {"selected_user": "selected_user1"},
        "method": "GET",
        "path": "/users/selected_user1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["user", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.user.emails.list",
        "params": {"page": 2},
        "method": "GET",
        "path": "/user/emails",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["emails", "email", "e@x.io"],
    },
    {
        "cap": "bitbucket.user.emails.get",
        "params": {"email": "email1"},
        "method": "GET",
        "path": "/user/emails/email1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["email", "email", "e@x.io"],
    },
    {
        "cap": "bitbucket.users.ssh_keys.list",
        "params": {"selected_user": "selected_user1", "page": 2},
        "method": "GET",
        "path": "/users/selected_user1/ssh-keys",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["ssh_keys", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.users.ssh_keys.get",
        "params": {"selected_user": "selected_user1", "key_id": "key_id1"},
        "method": "GET",
        "path": "/users/selected_user1/ssh-keys/key_id1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["ssh_key", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.users.ssh_keys.create",
        "params": {
            "selected_user": "selected_user1",
            "key": "key1",
            "label": "label1",
            "expires_on": "expires_on1",
        },
        "method": "POST",
        "path": "/users/selected_user1/ssh-keys",
        "query": {"expires_on": "expires_on1"},
        "json": {"key": "key1", "label": "label1"},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["ssh_key", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.users.ssh_keys.update",
        "params": {
            "selected_user": "selected_user1",
            "key_id": "key_id1",
            "label": "label1",
        },
        "method": "PUT",
        "path": "/users/selected_user1/ssh-keys/key_id1",
        "json": {"label": "label1"},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["ssh_key", "uuid", "{u1}"],
    },
    {
        "cap": "bitbucket.users.ssh_keys.delete",
        "params": {"selected_user": "selected_user1", "key_id": "key_id1"},
        "method": "DELETE",
        "path": "/users/selected_user1/ssh-keys/key_id1",
        "status": 204,
        "expect": {"deleted": True, "key_id": "key_id1"},
    },
    {
        "cap": "bitbucket.users.gpg_keys.list",
        "params": {"selected_user": "selected_user1", "page": 2},
        "method": "GET",
        "path": "/users/selected_user1/gpg-keys",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["gpg_keys", "key_id", "kid1"],
    },
    {
        "cap": "bitbucket.users.gpg_keys.get",
        "params": {"selected_user": "selected_user1", "fingerprint": "fingerprint1"},
        "method": "GET",
        "path": "/users/selected_user1/gpg-keys/fingerprint1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["gpg_key", "key_id", "kid1"],
    },
    {
        "cap": "bitbucket.users.gpg_keys.create",
        "params": {"selected_user": "selected_user1", "key": "key1", "name": "name1"},
        "method": "POST",
        "path": "/users/selected_user1/gpg-keys",
        "json": {"key": "key1", "name": "name1"},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["gpg_key", "key_id", "kid1"],
    },
    {
        "cap": "bitbucket.users.gpg_keys.delete",
        "params": {"selected_user": "selected_user1", "fingerprint": "fingerprint1"},
        "method": "DELETE",
        "path": "/users/selected_user1/gpg-keys/fingerprint1",
        "status": 204,
        "expect": {"deleted": True, "fingerprint": "fingerprint1"},
    },
    {
        "cap": "bitbucket.hook_events.list",
        "params": {},
        "method": "GET",
        "path": "/hook_events",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["subjects", "id", 5],
    },
    {
        "cap": "bitbucket.hook_events.types",
        "params": {"subject_type": "repository", "page": 2},
        "method": "GET",
        "path": "/hook_events/repository",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["events", "id", 5],
    },
    {
        "cap": "bitbucket.snippets.list_workspace",
        "params": {"workspace": "w", "role": "owner", "page": 2},
        "method": "GET",
        "path": "/snippets/w",
        "query": {"role": "owner", "page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["snippets", "title", "t1"],
    },
    {
        "cap": "bitbucket.snippets.get",
        "params": {"workspace": "w", "encoded_id": "encoded_id1"},
        "method": "GET",
        "path": "/snippets/w/encoded_id1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["snippet", "title", "t1"],
    },
    {
        "cap": "bitbucket.snippets.delete",
        "params": {"workspace": "w", "encoded_id": "encoded_id1"},
        "method": "DELETE",
        "path": "/snippets/w/encoded_id1",
        "status": 204,
        "expect": {"deleted": True, "encoded_id": "encoded_id1"},
    },
    {
        "cap": "bitbucket.snippets.revisions.get",
        "params": {
            "workspace": "w",
            "encoded_id": "encoded_id1",
            "node_id": "node_id1",
        },
        "method": "GET",
        "path": "/snippets/w/encoded_id1/node_id1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["snippet", "title", "t1"],
    },
    {
        "cap": "bitbucket.snippets.revisions.delete",
        "params": {
            "workspace": "w",
            "encoded_id": "encoded_id1",
            "node_id": "node_id1",
        },
        "method": "DELETE",
        "path": "/snippets/w/encoded_id1/node_id1",
        "status": 204,
        "expect": {"deleted": True, "node_id": "node_id1"},
    },
    {
        "cap": "bitbucket.snippets.diff",
        "params": {
            "workspace": "w",
            "encoded_id": "encoded_id1",
            "revision": "revision1",
            "path": "path1",
        },
        "method": "GET",
        "path": "/snippets/w/encoded_id1/revision1/diff",
        "query": {"path": "path1"},
        "status": 200,
        "text": "body text",
        "expect": {"diff": "body text"},
    },
    {
        "cap": "bitbucket.snippets.patch",
        "params": {
            "workspace": "w",
            "encoded_id": "encoded_id1",
            "revision": "revision1",
        },
        "method": "GET",
        "path": "/snippets/w/encoded_id1/revision1/patch",
        "status": 200,
        "text": "body text",
        "expect": {"patch": "body text"},
    },
    {
        "cap": "bitbucket.snippets.comments.list",
        "params": {"workspace": "w", "encoded_id": "encoded_id1", "page": 2},
        "method": "GET",
        "path": "/snippets/w/encoded_id1/comments",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["comments", "id", 5],
    },
    {
        "cap": "bitbucket.snippets.comments.get",
        "params": {"workspace": "w", "encoded_id": "encoded_id1", "comment_id": 7},
        "method": "GET",
        "path": "/snippets/w/encoded_id1/comments/7",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["comment", "id", 5],
    },
    {
        "cap": "bitbucket.snippets.comments.create",
        "params": {
            "workspace": "w",
            "encoded_id": "encoded_id1",
            "content": "content1",
            "parent_id": 7,
        },
        "method": "POST",
        "path": "/snippets/w/encoded_id1/comments",
        "json": {"content": {"raw": "content1"}, "parent": {"id": 7}},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["comment", "id", 5],
    },
    {
        "cap": "bitbucket.snippets.comments.update",
        "params": {
            "workspace": "w",
            "encoded_id": "encoded_id1",
            "comment_id": 7,
            "content": "content1",
        },
        "method": "PUT",
        "path": "/snippets/w/encoded_id1/comments/7",
        "json": {"content": {"raw": "content1"}},
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["comment", "id", 5],
    },
    {
        "cap": "bitbucket.snippets.comments.delete",
        "params": {"workspace": "w", "encoded_id": "encoded_id1", "comment_id": 7},
        "method": "DELETE",
        "path": "/snippets/w/encoded_id1/comments/7",
        "status": 204,
        "expect": {"deleted": True, "comment_id": 7},
    },
    {
        "cap": "bitbucket.snippets.commits.list",
        "params": {"workspace": "w", "encoded_id": "encoded_id1", "page": 2},
        "method": "GET",
        "path": "/snippets/w/encoded_id1/commits",
        "query": {"page": 2},
        "status": 200,
        "response": {"values": [SAMPLE], "next": "n2"},
        "expect": {"next": "n2"},
        "expect_item": ["commits", "hash", "h1"],
    },
    {
        "cap": "bitbucket.snippets.commits.get",
        "params": {
            "workspace": "w",
            "encoded_id": "encoded_id1",
            "revision": "revision1",
        },
        "method": "GET",
        "path": "/snippets/w/encoded_id1/commits/revision1",
        "status": 200,
        "response": SAMPLE,
        "expect_item": ["commit", "hash", "h1"],
    },
    {
        "cap": "bitbucket.snippets.watch",
        "params": {"workspace": "w", "encoded_id": "encoded_id1"},
        "method": "PUT",
        "path": "/snippets/w/encoded_id1/watch",
        "status": 204,
        "expect": {"watching": True, "encoded_id": "encoded_id1"},
    },
    {
        "cap": "bitbucket.snippets.unwatch",
        "params": {"workspace": "w", "encoded_id": "encoded_id1"},
        "method": "DELETE",
        "path": "/snippets/w/encoded_id1/watch",
        "status": 204,
        "expect": {"unwatched": True, "encoded_id": "encoded_id1"},
    },
]


@pytest.mark.parametrize("case", ROUTE_CASES, ids=lambda c: c["cap"])
@patch("adapter.requests.Session.request")
def test_route(mock_request, case):
    mock_request.return_value = MockResponse(
        case["status"], case.get("response"), text=case.get("text", "")
    )
    result = _make_adapter().execute(case["cap"], case["params"], CREDS)
    args, kwargs = mock_request.call_args
    assert args[0] == case["method"]
    assert args[1] == BASE_URL + case["path"]
    for key, value in case.get("query", {}).items():
        assert kwargs["params"][key] == value
    if "json" in case:
        assert kwargs["json"] == case["json"]
    else:
        assert "json" not in kwargs
    for key, value in case.get("expect", {}).items():
        assert result[key] == value
    if "expect_item" in case:
        key, field, value = case["expect_item"]
        item = result[key][0] if isinstance(result[key], list) else result[key]
        assert item[field] == value


LEGACY_IDS = {
    "bitbucket.branches.create",
    "bitbucket.branches.delete",
    "bitbucket.branches.get",
    "bitbucket.branches.list",
    "bitbucket.commits.diff",
    "bitbucket.commits.get",
    "bitbucket.commits.list",
    "bitbucket.commits.statuses.list",
    "bitbucket.commits.statuses.set",
    "bitbucket.downloads.delete",
    "bitbucket.downloads.list",
    "bitbucket.pipelines.get",
    "bitbucket.pipelines.list",
    "bitbucket.pipelines.stop",
    "bitbucket.pipelines.trigger",
    "bitbucket.pullrequests.activity",
    "bitbucket.pullrequests.approve",
    "bitbucket.pullrequests.comments.create",
    "bitbucket.pullrequests.comments.list",
    "bitbucket.pullrequests.commits",
    "bitbucket.pullrequests.create",
    "bitbucket.pullrequests.decline",
    "bitbucket.pullrequests.diff",
    "bitbucket.pullrequests.diffstat",
    "bitbucket.pullrequests.get",
    "bitbucket.pullrequests.list",
    "bitbucket.pullrequests.merge",
    "bitbucket.pullrequests.request_changes",
    "bitbucket.pullrequests.statuses",
    "bitbucket.pullrequests.tasks.create",
    "bitbucket.pullrequests.tasks.list",
    "bitbucket.pullrequests.tasks.resolve",
    "bitbucket.pullrequests.unapprove",
    "bitbucket.pullrequests.unrequest_changes",
    "bitbucket.pullrequests.update",
    "bitbucket.repos.create",
    "bitbucket.repos.delete",
    "bitbucket.repos.get",
    "bitbucket.repos.list",
    "bitbucket.source.read",
    "bitbucket.source.write",
    "bitbucket.tags.create",
    "bitbucket.tags.delete",
    "bitbucket.tags.list",
    "bitbucket.user.get",
    "bitbucket.webhooks.create",
    "bitbucket.webhooks.delete",
    "bitbucket.webhooks.list",
    "bitbucket.workspaces.list",
}


class TestCapabilityDeclarations:
    def setup_method(self):
        from capabilities import CAPABILITIES

        self.caps = CAPABILITIES
        self.ids = [c["capability_id"] for c in CAPABILITIES]

    def test_unique_ids(self):
        assert len(self.ids) == len(set(self.ids))

    def test_every_capability_has_a_handler(self):
        adapter = _make_adapter()
        for cid in self.ids:
            try:
                adapter.execute(cid, {}, {})
            except ExecutionError as e:
                assert "unknown capability" not in e.message, cid

    def test_every_capability_is_in_its_scope_option(self):
        owner = {}
        for cap in self.caps:
            for option in cap.get("scope_options", []):
                for cid in option["capabilities"]:
                    assert cid not in owner, cid
                    owner[cid] = option["scope"]
        for cap in self.caps:
            assert [owner[cap["capability_id"]]] == cap["required_scopes"]

    def test_default_repository_grant_is_read_only(self):
        by_id = {c["capability_id"]: c for c in self.caps}
        option = next(
            o
            for c in self.caps
            for o in c.get("scope_options", [])
            if o["scope"] == "repository"
        )
        for cid in option["capabilities"]:
            assert by_id[cid]["effect"] == "read", cid

    def test_enum_from_targets_exist(self):
        def walk(node):
            if isinstance(node, dict):
                target = node.get("x-enum-from")
                if target:
                    assert target in self.ids, target
                for value in node.values():
                    walk(value)

        for cap in self.caps:
            walk(cap["parameter_schema"])

    def test_new_capabilities_have_ui_copy(self):
        for cap in self.caps:
            if cap["capability_id"] in LEGACY_IDS:
                continue
            texts = [cap["description"]] + [
                p.get("description")
                for p in cap["parameter_schema"]["properties"].values()
            ]
            for text in texts:
                assert text, cap["capability_id"]
                assert len(text) <= 100, (cap["capability_id"], text)
                assert "—" not in text and "–" not in text

    def test_mutating_capabilities_are_not_read(self):
        import re

        readonly = {
            "bitbucket.workspaces.code_search",
            "bitbucket.snippets.is_watching",
        }
        verbs = (
            r"\.(create|update|delete|delete_by_name|set|merge|approve|trigger"
            r"|upsert|bulk_upsert|add|remove|resolve|reopen|rename|watch|unwatch"
            r"|upload|write|decline|unapprove|stop)$"
        )
        for cap in self.caps:
            cid = cap["capability_id"]
            if cid in readonly:
                continue
            if re.search(verbs, cid):
                assert cap["effect"] in ("write", "destructive"), cid


class TestPathSafety:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_traversal_in_file_path_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.source.history",
                {
                    "workspace": "w",
                    "repo_slug": "r",
                    "commit": "main",
                    "path": "a/../../x",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_uuid_and_slash_segments_are_encoded(self, mock_request):
        mock_request.return_value = MockResponse(200, {"name": "release/v 1"})
        self.adapter.execute(
            "bitbucket.tags.get",
            {"workspace": "{ws-uuid}", "repo_slug": "r", "name": "release/v 1"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1] == (
            "https://api.bitbucket.org/2.0/repositories/%7Bws-uuid%7D/r"
            "/refs/tags/release/v%201"
        )

    @patch("adapter.requests.Session.request")
    def test_segment_cannot_inject_query(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": 1})
        self.adapter.execute(
            "bitbucket.commits.comments.get",
            {"workspace": "w", "repo_slug": "r", "commit": "a?x=1#", "comment_id": 3},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert "/commit/a%3Fx%3D1%23/comments/3" in args[1]


class TestValidation:
    def setup_method(self):
        self.adapter = _make_adapter()

    def test_update_without_fields(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.repos.update", {"workspace": "w", "repo_slug": "r"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_required_false_boolean_is_sent(self, mock_request):
        mock_request.return_value = MockResponse(200, {"enabled": False})
        result = self.adapter.execute(
            "bitbucket.pipelines.config.update",
            {"workspace": "w", "repo_slug": "r", "enabled": False},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"enabled": False}
        assert result["config"] == {"enabled": False}

    def test_required_boolean_missing(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.pipelines.config.update",
                {"workspace": "w", "repo_slug": "r"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_merge_check_404_maps_to_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.pullrequests.mergeability",
                {"workspace": "w", "repo_slug": "r", "pull_request_id": 9},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND


class TestScrubbing:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_runner_secret_dropped(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "uuid": "{run}",
                "name": "r1",
                "labels": ["self.hosted", "linux"],
                "oauth_client": {
                    "id": "cid",
                    "secret": "s3cr3t",
                    "token_endpoint": "https://auth",
                    "audience": "aud",
                },
            },
        )
        result = self.adapter.execute(
            "bitbucket.pipelines.workspace_runners.create",
            {"workspace": "w", "name": "r1", "labels": ["self.hosted", "linux"]},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {"name": "r1", "labels": ["self.hosted", "linux"]}
        assert result["runner"]["oauth_client"]["id"] == "cid"
        assert "s3cr3t" not in repr(result)

    @patch("adapter.requests.Session.request")
    def test_key_pair_private_key_dropped(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"private_key": "-----BEGIN KEY-----", "public_key": "ssh-ed25519 A"}
        )
        result = self.adapter.execute(
            "bitbucket.pipelines.ssh.key_pair.update",
            {
                "workspace": "w",
                "repo_slug": "r",
                "private_key": "-----BEGIN KEY-----",
                "public_key": "ssh-ed25519 A",
            },
            CREDS,
        )
        assert result == {"key_pair": {"public_key": "ssh-ed25519 A"}}

    @patch("adapter.requests.Session.request")
    def test_webhook_secret_dropped(self, mock_request):
        mock_request.return_value = MockResponse(
            201,
            {
                "uuid": "{h}",
                "url": "https://hook",
                "events": ["repo:push"],
                "secret": "hmac-secret",
                "secret_set": True,
                "subject_type": "workspace",
            },
        )
        result = self.adapter.execute(
            "bitbucket.workspaces.hooks.create",
            {
                "workspace": "w",
                "url": "https://hook",
                "events": ["repo:push"],
                "secret": "hmac-secret",
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"]["secret"] == "hmac-secret"
        assert result["webhook"]["secret_set"] is True
        assert "hmac-secret" not in repr(result)


class TestHandWritten:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_downloads_upload(self, mock_request):
        mock_request.return_value = MockResponse(201)
        result = self.adapter.execute(
            "bitbucket.downloads.upload",
            {"workspace": "w", "repo_slug": "r", "files": {"notes.txt": "hi"}},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/repositories/w/r/downloads")
        assert kwargs["files"] == [("files", ("notes.txt", "hi"))]
        assert "Content-Type" not in kwargs["headers"]
        assert result == {"uploaded": True, "filenames": ["notes.txt"]}

    @patch("adapter.requests.Session.request")
    def test_downloads_get_returns_redirect_link(self, mock_request):
        mock_request.return_value = MockResponse(
            302, headers={"Location": "https://bbuseruploads.example/r/notes.txt?sig=1"}
        )
        result = self.adapter.execute(
            "bitbucket.downloads.get",
            {"workspace": "w", "repo_slug": "r", "filename": "my notes.txt"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "GET"
        assert args[1] == (
            "https://api.bitbucket.org/2.0/repositories/w/r/downloads/my%20notes.txt"
        )
        assert kwargs["allow_redirects"] is False
        assert result == {
            "filename": "my notes.txt",
            "url": "https://bbuseruploads.example/r/notes.txt?sig=1",
        }

    @patch("adapter.requests.Session.request")
    def test_downloads_get_not_found(self, mock_request):
        mock_request.return_value = MockResponse(404)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.downloads.get",
                {"workspace": "w", "repo_slug": "r", "filename": "x"},
                CREDS,
            )
        assert exc.value.code == NOT_FOUND

    @patch("adapter.requests.Session.request")
    def test_downloads_get_without_location(self, mock_request):
        mock_request.return_value = MockResponse(302)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.downloads.get",
                {"workspace": "w", "repo_slug": "r", "filename": "x"},
                CREDS,
            )
        assert exc.value.code == UPSTREAM_ERROR

    def test_downloads_upload_rejects_non_object(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.downloads.upload",
                {"workspace": "w", "repo_slug": "r", "files": ["x"]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_annotations_bulk_upsert(self, mock_request):
        mock_request.return_value = MockResponse(
            200, json_data=None, text="[]", headers={}
        )
        mock_request.return_value._json = [
            {"uuid": "{a}", "external_id": "a1", "summary": "s"}
        ]
        mock_request.return_value.content = b"x"
        annotations = [{"external_id": "a1", "annotation_type": "BUG", "summary": "s"}]
        result = self.adapter.execute(
            "bitbucket.reports.annotations.bulk_upsert",
            {
                "workspace": "w",
                "repo_slug": "r",
                "commit": "abc",
                "report_id": "scan-1",
                "annotations": annotations,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith(
            "/repositories/w/r/commit/abc/reports/scan-1/annotations"
        )
        assert kwargs["json"] == annotations
        assert result["annotations"][0]["external_id"] == "a1"

    def test_annotations_bulk_upsert_limit(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.reports.annotations.bulk_upsert",
                {
                    "workspace": "w",
                    "repo_slug": "r",
                    "commit": "abc",
                    "report_id": "scan-1",
                    "annotations": [{"external_id": str(i)} for i in range(101)],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_code_search(self, mock_request):
        mock_request.return_value = MockResponse(
            200, {"values": [{"file": {"path": "a.go"}}], "pagination": {}}
        )
        result = self.adapter.execute(
            "bitbucket.workspaces.code_search",
            {
                "workspace": "w",
                "search_term": "logr",
                "filters": {"attribute": "language", "eq": "go"},
                "max_results": 10,
                "next_cursor": "c2",
                "request_id": "rq",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/workspaces/w/codesearch")
        assert kwargs["json"] == {
            "query": {
                "search_term": "logr",
                "filters": {"attribute": "language", "eq": "go"},
            },
            "config": {"max_results": 10},
            "pagination": {"next_cursor": "c2"},
            "request_id": "rq",
        }
        assert result["results"]["values"][0]["file"]["path"] == "a.go"

    @patch("adapter.requests.Session.request")
    def test_snippets_create(self, mock_request):
        mock_request.return_value = MockResponse(
            201, {"id": "kypj", "title": "t", "files": {"a.py": {}}}
        )
        result = self.adapter.execute(
            "bitbucket.snippets.create",
            {
                "workspace": "w",
                "title": "t",
                "is_private": True,
                "files": {"a.py": "print(1)"},
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1].endswith("/snippets/w")
        assert kwargs["data"] == {"title": "t", "is_private": "true"}
        assert kwargs["files"] == [("file", ("a.py", "print(1)"))]
        assert result["snippet"]["files"] == ["a.py"]

    @patch("adapter.requests.Session.request")
    def test_snippets_update_at_revision(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "kypj", "title": "n"})
        self.adapter.execute(
            "bitbucket.snippets.update",
            {"workspace": "w", "encoded_id": "kypj", "node_id": "abc", "title": "n"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert args[1].endswith("/snippets/w/kypj/abc")
        assert kwargs["json"] == {"title": "n"}
        assert "files" not in kwargs

    @patch("adapter.requests.Session.request")
    def test_snippets_update_privacy_only_sends_json(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "kypj", "title": "n"})
        self.adapter.execute(
            "bitbucket.snippets.update",
            {"workspace": "w", "encoded_id": "kypj", "is_private": False},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/snippets/w/kypj")
        assert kwargs["json"] == {"is_private": False}
        assert "data" not in kwargs

    @patch("adapter.requests.Session.request")
    def test_snippets_update_with_files_sends_multipart(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": "kypj", "title": "n"})
        self.adapter.execute(
            "bitbucket.snippets.update",
            {
                "workspace": "w",
                "encoded_id": "kypj",
                "title": "n",
                "files": {"a.py": "x"},
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert kwargs["data"] == {"title": "n"}
        assert kwargs["files"] == [("file", ("a.py", "x"))]

    def test_snippets_update_needs_a_change(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.snippets.update",
                {"workspace": "w", "encoded_id": "kypj"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @patch("adapter.requests.Session.request")
    def test_snippets_files_get(self, mock_request):
        mock_request.return_value = MockResponse(200, text="print(1)")
        result = self.adapter.execute(
            "bitbucket.snippets.files.get",
            {"workspace": "w", "encoded_id": "kypj", "path": "a.py"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1].endswith("/snippets/w/kypj/files/a.py")
        assert kwargs["headers"]["Accept"] == "text/plain"
        assert result == {"path": "a.py", "content": "print(1)"}

    @patch("adapter.requests.Session.request")
    def test_snippets_is_watching(self, mock_request):
        mock_request.return_value = MockResponse(204)
        result = self.adapter.execute(
            "bitbucket.snippets.is_watching",
            {"workspace": "w", "encoded_id": "kypj"},
            CREDS,
        )
        args, _ = mock_request.call_args
        assert args[1].endswith("/snippets/w/kypj/watch")
        assert result == {"watching": True}

    @patch("adapter.requests.Session.request")
    def test_snippets_not_watching(self, mock_request):
        mock_request.return_value = MockResponse(404)
        result = self.adapter.execute(
            "bitbucket.snippets.is_watching",
            {"workspace": "w", "encoded_id": "kypj"},
            CREDS,
        )
        assert result == {"watching": False}

    @patch("adapter.requests.Session.request")
    def test_snippets_watch_401_propagates(self, mock_request):
        mock_request.return_value = MockResponse(401)
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.snippets.is_watching",
                {"workspace": "w", "encoded_id": "kypj"},
                CREDS,
            )
        assert exc.value.code == INVALID_TOKEN


class TestCommitsByRefs:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_posts_refs_as_form_body(self, mock_request):
        mock_request.return_value = MockResponse(
            200,
            {"values": [{"hash": "h1", "message": "m", "parents": []}], "next": "n2"},
        )
        result = self.adapter.execute(
            "bitbucket.commits.list_by_refs",
            {
                "workspace": "w",
                "repo_slug": "r",
                "include": ["main", "release/1"],
                "exclude": ["old"],
                "pagelen": 50,
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1] == BASE_URL + "/repositories/w/r/commits"
        assert kwargs["params"] == {"pagelen": 50}
        assert kwargs["data"] == {"include": ["main", "release/1"], "exclude": ["old"]}
        assert "json" not in kwargs
        assert "Content-Type" not in kwargs["headers"]
        assert result["commits"][0]["hash"] == "h1"
        assert result["next"] == "n2"

    @patch("adapter.requests.Session.request")
    def test_revision_goes_in_path(self, mock_request):
        mock_request.return_value = MockResponse(200, {"values": []})
        self.adapter.execute(
            "bitbucket.commits.list_by_refs",
            {"workspace": "w", "repo_slug": "r", "revision": "feature/x y"},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == BASE_URL + "/repositories/w/r/commits/feature/x%20y"
        assert kwargs["data"] == {}

    def test_revision_traversal_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.commits.list_by_refs",
                {"workspace": "w", "repo_slug": "r", "revision": "../.."},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestAdditiveParams:
    def setup_method(self):
        self.adapter = _make_adapter()

    def _call(self, mock_request, cap, params, response=None, status=200, **kw):
        mock_request.return_value = MockResponse(status, response or {}, **kw)
        result = self.adapter.execute(cap, params, CREDS)
        args, kwargs = mock_request.call_args
        return result, args, kwargs

    @patch("adapter.requests.Session.request")
    def test_pullrequests_list_filters(self, mock_request):
        result, args, kwargs = self._call(
            mock_request,
            "bitbucket.pullrequests.list",
            {
                "workspace": "w",
                "repo_slug": "r",
                "state": "OPEN",
                "q": 'title ~ "fix"',
                "sort": "-updated_on",
            },
            {"values": [{"id": 3}]},
        )
        assert args[1] == BASE_URL + "/repositories/w/r/pullrequests"
        assert kwargs["params"] == {
            "state": "OPEN",
            "q": 'title ~ "fix"',
            "sort": "-updated_on",
        }
        assert result["pullrequests"][0]["id"] == 3

    @patch("adapter.requests.Session.request")
    def test_pipelines_list_filters_use_dotted_keys(self, mock_request):
        _, args, kwargs = self._call(
            mock_request,
            "bitbucket.pipelines.list",
            {
                "workspace": "w",
                "repo_slug": "r",
                "status": "FAILED",
                "target_branch": "main",
                "target_ref_type": "branch",
                "target_ref_name": "main",
                "target_commit_hash": "abc",
                "selector_type": "custom",
                "selector_pattern": "deploy",
                "trigger_type": "MANUAL",
                "creator_uuid": "{u}",
                "created_on": "2026-01-01",
                "sort": "-created_on",
            },
            {"values": []},
        )
        assert args[1] == BASE_URL + "/repositories/w/r/pipelines"
        assert kwargs["params"] == {
            "sort": "-created_on",
            "status": "FAILED",
            "trigger_type": "MANUAL",
            "created_on": "2026-01-01",
            "target.branch": "main",
            "target.ref_type": "branch",
            "target.ref_name": "main",
            "target.commit.hash": "abc",
            "target.selector.type": "custom",
            "target.selector.pattern": "deploy",
            "creator.uuid": "{u}",
        }

    @patch("adapter.requests.Session.request")
    def test_merge_async_returns_task(self, mock_request):
        result, args, kwargs = self._call(
            mock_request,
            "bitbucket.pullrequests.merge",
            {
                "workspace": "w",
                "repo_slug": "r",
                "pull_request_id": 4,
                "async": True,
                "merge_strategy": "rebase_merge",
            },
            status=202,
            headers={
                "Location": BASE_URL
                + "/repositories/w/r/pullrequests/4/merge/task-status/{t-1}"
            },
        )
        assert args[0] == "POST"
        assert args[1] == BASE_URL + "/repositories/w/r/pullrequests/4/merge"
        assert kwargs["params"] == {"async": "true"}
        assert kwargs["json"] == {"merge_strategy": "rebase_merge"}
        assert result["queued"] is True
        assert result["task_id"] == "{t-1}"
        assert result["task_status_url"].endswith("/merge/task-status/{t-1}")

    @patch("adapter.requests.Session.request")
    def test_merge_sync_has_no_task(self, mock_request):
        result, _, kwargs = self._call(
            mock_request,
            "bitbucket.pullrequests.merge",
            {"workspace": "w", "repo_slug": "r", "pull_request_id": 4},
            {"id": 4, "state": "MERGED", "merge_commit": {"hash": "m1"}},
        )
        assert kwargs["params"] == {}
        assert "queued" not in result
        assert result["pullrequest"]["merge_commit"] == "m1"

    @patch("adapter.requests.Session.request")
    def test_commits_diff_flags(self, mock_request):
        result, args, kwargs = self._call(
            mock_request,
            "bitbucket.commits.diff",
            {
                "workspace": "w",
                "repo_slug": "r",
                "spec": "a..b",
                "context": 0,
                "ignore_whitespace": True,
                "binary": False,
                "renames": False,
                "topic": True,
            },
            text="diff --git",
        )
        assert args[1] == BASE_URL + "/repositories/w/r/diff/a..b"
        assert kwargs["params"] == {
            "context": 0,
            "ignore_whitespace": "true",
            "binary": "false",
            "renames": "false",
            "topic": "true",
        }
        assert result == {"diff": "diff --git"}

    @patch("adapter.requests.Session.request")
    def test_commit_statuses_filters(self, mock_request):
        result, args, kwargs = self._call(
            mock_request,
            "bitbucket.commits.statuses.list",
            {
                "workspace": "w",
                "repo_slug": "r",
                "commit": "abc",
                "refname": "main",
                "q": 'state="FAILED"',
                "sort": "-created_on",
            },
            {"values": [{"key": "ci"}]},
        )
        assert args[1] == BASE_URL + "/repositories/w/r/commit/abc/statuses"
        assert kwargs["params"] == {
            "refname": "main",
            "q": 'state="FAILED"',
            "sort": "-created_on",
        }
        assert result["statuses"][0]["key"] == "ci"

    @patch("adapter.requests.Session.request")
    def test_pr_statuses_filters_and_paging(self, mock_request):
        result, args, kwargs = self._call(
            mock_request,
            "bitbucket.pullrequests.statuses",
            {
                "workspace": "w",
                "repo_slug": "r",
                "pull_request_id": 2,
                "q": 'state="FAILED"',
                "sort": "key",
                "page": 2,
            },
            {"values": [{"key": "ci"}], "next": "n3"},
        )
        assert args[1] == BASE_URL + "/repositories/w/r/pullrequests/2/statuses"
        assert kwargs["params"] == {"page": 2, "q": 'state="FAILED"', "sort": "key"}
        assert result["next"] == "n3"

    @patch("adapter.requests.Session.request")
    def test_pr_tasks_list_filters(self, mock_request):
        result, args, kwargs = self._call(
            mock_request,
            "bitbucket.pullrequests.tasks.list",
            {
                "workspace": "w",
                "repo_slug": "r",
                "pull_request_id": 2,
                "q": 'state="UNRESOLVED"',
                "sort": "-created_on",
            },
            {"values": [{"id": 8}]},
        )
        assert args[1] == BASE_URL + "/repositories/w/r/pullrequests/2/tasks"
        assert kwargs["params"] == {"q": 'state="UNRESOLVED"', "sort": "-created_on"}
        assert result["tasks"][0]["id"] == 8

    @patch("adapter.requests.Session.request")
    def test_source_read_directory_filters(self, mock_request):
        result, args, kwargs = self._call(
            mock_request,
            "bitbucket.source.read",
            {
                "workspace": "w",
                "repo_slug": "r",
                "commit": "main",
                "path": "src/",
                "q": 'path ~ ".py"',
                "sort": "-path",
                "max_depth": 3,
            },
            {"values": [{"path": "src/a.py", "type": "commit_file"}]},
        )
        assert args[1] == BASE_URL + "/repositories/w/r/src/main/src/"
        assert kwargs["params"] == {
            "q": 'path ~ ".py"',
            "sort": "-path",
            "max_depth": 3,
        }
        assert result["entries"][0]["path"] == "src/a.py"

    @patch("adapter.requests.Session.request")
    def test_webhook_create_sends_secret_and_does_not_echo(self, mock_request):
        result, args, kwargs = self._call(
            mock_request,
            "bitbucket.webhooks.create",
            {
                "workspace": "w",
                "repo_slug": "r",
                "url": "https://hook",
                "secret": "hmac-secret",
            },
            {"uuid": "{h}", "url": "https://hook", "secret": "hmac-secret"},
            status=201,
        )
        assert args[1] == BASE_URL + "/repositories/w/r/hooks"
        assert kwargs["json"] == {
            "url": "https://hook",
            "secret": "hmac-secret",
            "events": ["repo:push"],
        }
        assert "hmac-secret" not in repr(result)

    @patch("adapter.requests.Session.request")
    def test_trigger_on_commit_target(self, mock_request):
        result, args, kwargs = self._call(
            mock_request,
            "bitbucket.pipelines.trigger",
            {
                "workspace": "w",
                "repo_slug": "r",
                "commit_hash": "abc",
                "selector": {"type": "custom", "pattern": "deploy"},
            },
            {"uuid": "{p}", "build_number": 9},
            status=201,
        )
        assert args[1] == BASE_URL + "/repositories/w/r/pipelines"
        assert kwargs["json"] == {
            "target": {
                "type": "pipeline_commit_target",
                "commit": {"type": "commit", "hash": "abc"},
                "selector": {"type": "custom", "pattern": "deploy"},
            }
        }
        assert result["pipeline"]["build_number"] == 9

    @patch("adapter.requests.Session.request")
    def test_trigger_on_ref_with_commit(self, mock_request):
        _, _, kwargs = self._call(
            mock_request,
            "bitbucket.pipelines.trigger",
            {
                "workspace": "w",
                "repo_slug": "r",
                "ref_name": "dev",
                "commit_hash": "abc",
            },
            {"uuid": "{p}"},
            status=201,
        )
        assert kwargs["json"] == {
            "target": {
                "type": "pipeline_ref_target",
                "ref_type": "branch",
                "ref_name": "dev",
                "commit": {"type": "commit", "hash": "abc"},
            }
        }

    def test_trigger_commit_without_selector_rejected(self):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.pipelines.trigger",
                {"workspace": "w", "repo_slug": "r", "commit_hash": "abc"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestWriteOptions:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_repo_create_feature_flags(self, mock_request):
        mock_request.return_value = MockResponse(200, {"slug": "r"})
        self.adapter.execute(
            "bitbucket.repos.create",
            {
                "workspace": "w",
                "repo_slug": "r",
                "has_issues": False,
                "has_wiki": True,
                "fork_policy": "no_forks",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "POST"
        assert args[1] == BASE_URL + "/repositories/w/r"
        assert kwargs["json"] == {
            "scm": "git",
            "has_issues": False,
            "has_wiki": True,
            "fork_policy": "no_forks",
        }

    @patch("adapter.requests.Session.request")
    def test_pr_create_draft_from_fork(self, mock_request):
        mock_request.return_value = MockResponse(201, {"id": 7, "state": "OPEN"})
        result = self.adapter.execute(
            "bitbucket.pullrequests.create",
            {
                "workspace": "w",
                "repo_slug": "r",
                "title": "t",
                "source_branch": "feat",
                "source_repository": "me/r-fork",
                "source_commit": "abc",
                "draft": True,
            },
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["json"] == {
            "title": "t",
            "source": {
                "branch": {"name": "feat"},
                "repository": {"full_name": "me/r-fork"},
                "commit": {"hash": "abc"},
            },
            "draft": True,
        }
        assert result["pullrequest"]["id"] == 7

    @patch("adapter.requests.Session.request")
    def test_pr_update_ready_for_review(self, mock_request):
        mock_request.return_value = MockResponse(200, {"id": 7})
        self.adapter.execute(
            "bitbucket.pullrequests.update",
            {"workspace": "w", "repo_slug": "r", "pull_request_id": 7, "draft": False},
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[0] == "PUT"
        assert args[1] == BASE_URL + "/repositories/w/r/pullrequests/7"
        assert kwargs["json"] == {"draft": False}

    @patch("adapter.requests.Session.request")
    def test_source_write_deletes_and_pins_parent(self, mock_request):
        mock_request.return_value = MockResponse(201)
        result = self.adapter.execute(
            "bitbucket.source.write",
            {
                "workspace": "w",
                "repo_slug": "r",
                "files": {"a.txt": "new"},
                "delete_paths": ["old.txt"],
                "parent": "abc",
                "branch": "main",
            },
            CREDS,
        )
        args, kwargs = mock_request.call_args
        assert args[1] == BASE_URL + "/repositories/w/r/src"
        assert kwargs["files"] == [("a.txt", ("a.txt", "new"))]
        assert kwargs["data"] == {
            "files": ["old.txt"],
            "parents": "abc",
            "branch": "main",
        }
        assert result == {
            "committed": True,
            "paths": ["a.txt"],
            "deleted_paths": ["old.txt"],
        }

    @patch("adapter.requests.Session.request")
    def test_source_write_delete_only(self, mock_request):
        mock_request.return_value = MockResponse(201)
        result = self.adapter.execute(
            "bitbucket.source.write",
            {"workspace": "w", "repo_slug": "r", "delete_paths": ["old.txt"]},
            CREDS,
        )
        _, kwargs = mock_request.call_args
        assert kwargs["files"] == []
        assert kwargs["data"] == {"files": ["old.txt"]}
        assert result["deleted_paths"] == ["old.txt"]

    @pytest.mark.parametrize(
        "extra",
        [{}, {"files": {"a": "x"}, "delete_paths": ["a"]}, {"files": ["a"]}],
    )
    def test_source_write_rejects_bad_input(self, extra):
        with pytest.raises(ExecutionError) as exc:
            self.adapter.execute(
                "bitbucket.source.write",
                {"workspace": "w", "repo_slug": "r", **extra},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def setup_method(self):
        self.adapter = _make_adapter()

    @patch("adapter.requests.Session.request")
    def test_verify_success_issues_one_request(self, mock_request):
        mock_request.return_value = MockResponse(200, {"uuid": "{u1}"})
        result = self.adapter.verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "bitbucket.user.get"
        assert mock_request.call_count == 1
        args, _ = mock_request.call_args
        assert args[0] == "GET"
        assert args[1] == "https://api.bitbucket.org/2.0/user"

    @patch("adapter.requests.Session.request")
    def test_verify_401_is_invalid_token_without_fallback(self, mock_request):
        mock_request.return_value = MockResponse(401, {"error": {"message": "bad"}})
        result = self.adapter.verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert mock_request.call_count == 1

    def test_verify_probe_is_read_only_capability(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "bitbucket.user.get"
        )
        assert cap["effect"] == "read"
