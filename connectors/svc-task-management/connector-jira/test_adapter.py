"""Tests for the Jira Cloud adapter."""

import base64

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

from adapter import JiraAdapter
from capabilities import CAPABILITIES


OAUTH_CREDS = {"access_token": "TOK", "cloud_id": "cloud-1"}
BASIC_CREDS = {"email": "user@example.com", "api_token": "TKN", "site": "acme"}


def _adapter_with(session) -> JiraAdapter:
    adapter = JiraAdapter()
    bound = session
    adapter._http_factory = lambda base_url, session=None: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


class TestVerify:
    def test_success_makes_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"accountId": "u1"})])
        adapter = _adapter_with(session)
        result = adapter.verify(OAUTH_CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "jira.get_myself"
        session.request.assert_called_once()
        assert session.request.call_args.args == (
            "GET",
            "https://api.atlassian.com/ex/jira/cloud-1/rest/api/3/myself",
        )

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        result = adapter.verify(BASIC_CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        session.request.assert_called_once()

    def test_probe_is_declared_and_not_destructive(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "jira.get_myself")
        assert not cap.get("destructive")


class TestAuth:
    def test_missing_credentials(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("jira.list_projects", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_oauth_requires_cloud_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("jira.list_projects", {}, {"access_token": "TOK"})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("jira.nonexistent", {}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_oauth_uses_bearer_and_ex_base(self):
        session = fake_session(
            [FakeResponse(200, json_body={"values": [], "isLast": True})]
        )
        adapter = _adapter_with(session)
        adapter.execute("jira.list_projects", {}, OAUTH_CREDS)
        call = session.request.call_args
        url = call.args[1]
        assert url.startswith("https://api.atlassian.com/ex/jira/cloud-1/rest/api/3")
        headers = call.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"
        assert call.kwargs.get("auth") is None

    def test_basic_uses_site_base_and_auth(self):
        session = fake_session(
            [FakeResponse(200, json_body={"values": [], "isLast": True})]
        )
        adapter = _adapter_with(session)
        adapter.execute("jira.list_projects", {}, BASIC_CREDS)
        call = session.request.call_args
        url = call.args[1]
        assert url.startswith("https://acme.atlassian.net/rest/api/3")
        assert call.kwargs["auth"] == ("user@example.com", "TKN")
        assert "Authorization" not in call.kwargs["headers"]


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"errorMessages": ["bad"]})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("jira.list_projects", {}, OAUTH_CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"errorMessages": ["missing"]})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "jira.get_issue", {"issue_id_or_key": "PROJ-1"}, OAUTH_CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("jira.list_projects", {}, OAUTH_CREDS)
        assert exc.value.code == RATE_LIMITED


class TestListProjects:
    def test_returns_projects_and_pagination(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "values": [{"id": "10001", "key": "PROJ", "name": "Proj"}],
                        "startAt": 0,
                        "maxResults": 50,
                        "total": 3,
                        "isLast": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.list_projects",
            {"query": "pro", "order_by": "name", "max_results": 50},
            OAUTH_CREDS,
        )
        assert result["projects"][0]["key"] == "PROJ"
        assert result["is_last"] is False
        assert result["next_start_at"] == 1
        params = session.request.call_args.kwargs["params"]
        assert params["query"] == "pro"
        assert params["orderBy"] == "name"
        assert params["maxResults"] == "50"

    def test_is_last_returns_no_next_start(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "values": [{"id": "1", "key": "X", "name": "X"}],
                        "startAt": 0,
                        "maxResults": 50,
                        "isLast": True,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("jira.list_projects", {}, OAUTH_CREDS)
        assert result["next_start_at"] is None


class TestGetProject:
    def test_requires_id_or_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("jira.get_project", {}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "10001", "key": "PROJ", "name": "Proj"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.get_project",
            {"project_id_or_key": "PROJ", "expand": ["lead", "description"]},
            OAUTH_CREDS,
        )
        assert result["project"]["key"] == "PROJ"
        call = session.request.call_args
        assert "/project/PROJ" in call.args[1]
        assert call.kwargs["params"]["expand"] == "lead,description"


class TestSearchIssues:
    def test_requires_jql(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("jira.search_issues", {}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_posts_jql_body(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "issues": [{"id": "1", "key": "PROJ-1"}],
                        "nextPageToken": "tok",
                        "isLast": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.search_issues",
            {
                "jql": "project = PROJ",
                "fields": ["summary", "status"],
                "next_page_token": "tok0",
                "max_results": 25,
            },
            OAUTH_CREDS,
        )
        assert result["issues"][0]["key"] == "PROJ-1"
        assert result["next_page_token"] == "tok"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert "/search/jql" in call.args[1]
        body = call.kwargs["json"]
        assert body["jql"] == "project = PROJ"
        assert body["fields"] == ["summary", "status"]
        assert body["nextPageToken"] == "tok0"
        assert body["maxResults"] == 25


class TestGetIssue:
    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "1", "key": "PROJ-1"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.get_issue",
            {
                "issue_id_or_key": "PROJ-1",
                "fields": ["summary"],
                "expand": "renderedFields",
            },
            OAUTH_CREDS,
        )
        assert result["issue"]["key"] == "PROJ-1"
        params = session.request.call_args.kwargs["params"]
        assert params["fields"] == "summary"
        assert params["expand"] == "renderedFields"


class TestCreateIssue:
    def test_requires_core_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "jira.create_issue",
                {"project_id_or_key": "PROJ", "summary": "X"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_with_key_and_name(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "9", "key": "PROJ-9"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.create_issue",
            {
                "project_id_or_key": "PROJ",
                "issue_type": "Task",
                "summary": "Do it",
                "description": "details",
                "assignee_account_id": "u1",
                "labels": ["frontend"],
                "due_date": "2026-06-01",
                "custom_fields": {"customfield_10010": "sprint-1"},
            },
            OAUTH_CREDS,
        )
        assert result["issue"]["key"] == "PROJ-9"
        body = session.request.call_args.kwargs["json"]
        fields = body["fields"]
        assert fields["project"] == {"key": "PROJ"}
        assert fields["issuetype"] == {"name": "Task"}
        assert fields["summary"] == "Do it"
        assert fields["assignee"] == {"accountId": "u1"}
        assert fields["labels"] == ["frontend"]
        assert fields["duedate"] == "2026-06-01"
        assert fields["customfield_10010"] == "sprint-1"
        # Description auto-wrapped as ADF
        desc = fields["description"]
        assert desc["type"] == "doc"
        assert desc["content"][0]["content"][0]["text"] == "details"

    def test_create_with_numeric_ids(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "9", "key": "PROJ-9"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "jira.create_issue",
            {
                "project_id_or_key": "10001",
                "issue_type": "10100",
                "summary": "Numeric",
            },
            OAUTH_CREDS,
        )
        fields = session.request.call_args.kwargs["json"]["fields"]
        assert fields["project"] == {"id": "10001"}
        assert fields["issuetype"] == {"id": "10100"}

    def test_create_passes_structured_adf_unchanged(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "9", "key": "PROJ-9"})]
        )
        adapter = _adapter_with(session)
        adf = {"type": "doc", "version": 1, "content": [{"type": "rule"}]}
        adapter.execute(
            "jira.create_issue",
            {
                "project_id_or_key": "PROJ",
                "issue_type": "Bug",
                "summary": "x",
                "description": adf,
            },
            OAUTH_CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["fields"]["description"] is adf


class TestUpdateIssue:
    def test_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "jira.update_issue",
                {"issue_id_or_key": "PROJ-1"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session([FakeResponse(204, json_body=None)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.update_issue",
            {
                "issue_id_or_key": "PROJ-1",
                "summary": "Renamed",
                "labels": ["a", "b"],
            },
            OAUTH_CREDS,
        )
        assert result["issue_id_or_key"] == "PROJ-1"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        body = call.kwargs["json"]
        assert body["fields"]["summary"] == "Renamed"
        assert body["fields"]["labels"] == ["a", "b"]


class TestTransitions:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"transitions": [{"id": "31", "name": "Done"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.list_transitions",
            {"issue_id_or_key": "PROJ-1"},
            OAUTH_CREDS,
        )
        assert result["transitions"][0]["id"] == "31"
        assert "/issue/PROJ-1/transitions" in session.request.call_args.args[1]

    def test_transition_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "jira.transition_issue",
                {"issue_id_or_key": "PROJ-1"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_transition_with_comment(self):
        session = fake_session([FakeResponse(204, json_body=None)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.transition_issue",
            {
                "issue_id_or_key": "PROJ-1",
                "transition_id": "31",
                "comment": "moving",
            },
            OAUTH_CREDS,
        )
        assert result["transition_id"] == "31"
        body = session.request.call_args.kwargs["json"]
        assert body["transition"] == {"id": "31"}
        assert body["update"]["comment"][0]["add"]["body"]["type"] == "doc"


class TestIssueTypes:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "10001",
                        "key": "PROJ",
                        "issueTypes": [{"id": "10100", "name": "Task"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.list_issue_types",
            {"project_id_or_key": "PROJ"},
            OAUTH_CREDS,
        )
        assert result["issue_types"][0]["name"] == "Task"
        params = session.request.call_args.kwargs["params"]
        assert params["expand"] == "issueTypes"


class TestComments:
    def test_requires_body(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "jira.add_comment",
                {"issue_id_or_key": "PROJ-1"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_adds_comment_wraps_adf(self):
        session = fake_session([FakeResponse(201, json_body={"id": "c1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.add_comment",
            {"issue_id_or_key": "PROJ-1", "body": "looks good"},
            OAUTH_CREDS,
        )
        assert result["comment"]["id"] == "c1"
        body = session.request.call_args.kwargs["json"]
        assert body["body"]["type"] == "doc"
        assert body["body"]["content"][0]["content"][0]["text"] == "looks good"


class TestPriorityLabel:
    """Canonical priority labels surface alongside Jira's native priority.
    Jira ships five named priorities — we collapse `Lowest` to canonical
    `none` and `Highest` to `urgent`."""

    @pytest.mark.parametrize(
        "native,expected",
        [
            ("Highest", "urgent"),
            ("High", "high"),
            ("Medium", "normal"),
            ("Low", "low"),
            ("Lowest", "none"),
            ("HIGHEST", "urgent"),
            ({"name": "High"}, "high"),
            (None, None),
            ("Critical", None),  # non-standard scheme
            (42, None),
        ],
    )
    def test_label_priority(self, native, expected):
        from adapter import _label_priority

        assert _label_priority(native) == expected

    def test_get_issue_attaches_label(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "10001",
                        "key": "PROJ-1",
                        "fields": {
                            "summary": "Ship",
                            "priority": {"name": "High", "id": "2"},
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.get_issue", {"issue_id_or_key": "PROJ-1"}, OAUTH_CREDS
        )
        assert result["issue"]["priority_label"] == "high"

    def test_no_priority_no_label(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "10001",
                        "key": "PROJ-1",
                        "fields": {"summary": "Ship", "priority": None},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.get_issue", {"issue_id_or_key": "PROJ-1"}, OAUTH_CREDS
        )
        assert "priority_label" not in result["issue"]

    def test_search_labels_each_issue(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "issues": [
                            {
                                "key": "PROJ-1",
                                "fields": {"priority": {"name": "Highest"}},
                            },
                            {
                                "key": "PROJ-2",
                                "fields": {"priority": {"name": "Lowest"}},
                            },
                            {"key": "PROJ-3", "fields": {"priority": None}},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.search_issues",
            {"jql": "project = PROJ"},
            OAUTH_CREDS,
        )
        assert result["issues"][0]["priority_label"] == "urgent"
        assert result["issues"][1]["priority_label"] == "none"
        assert "priority_label" not in result["issues"][2]


def _ok(body) -> FakeResponse:
    return FakeResponse(200, json_body=body)


class TestJiraAuthAndDiscovery:
    def test_get_myself(self):
        session = fake_session([_ok({"accountId": "u1", "displayName": "Me"})])
        adapter = _adapter_with(session)
        result = adapter.execute("jira.get_myself", {}, OAUTH_CREDS)
        assert result["user"]["accountId"] == "u1"

    def test_list_accessible_resources(self):
        session = fake_session([_ok([{"id": "cloud-1", "name": "Acme"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("jira.list_accessible_resources", {}, OAUTH_CREDS)
        assert result["resources"][0]["id"] == "cloud-1"


class TestProjectMetadata:
    def test_list_project_components(self):
        session = fake_session([_ok([{"id": "c1", "name": "API"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.list_project_components",
            {"project_id_or_key": "PROJ"},
            OAUTH_CREDS,
        )
        assert result["components"][0]["id"] == "c1"

    def test_list_project_versions(self):
        session = fake_session([_ok([{"id": "v1", "name": "1.0"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.list_project_versions",
            {"project_id_or_key": "PROJ"},
            OAUTH_CREDS,
        )
        assert result["versions"][0]["id"] == "v1"


class TestIssueMutations:
    def test_delete_issue(self):
        session = fake_session([FakeResponse(204, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.delete_issue",
            {"issue_id_or_key": "PROJ-1"},
            OAUTH_CREDS,
        )
        assert result["deleted_issue"] == "PROJ-1"
        assert session.request.call_args.args[0] == "DELETE"

    def test_assign_issue(self):
        session = fake_session([FakeResponse(204, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.assign_issue",
            {"issue_id_or_key": "PROJ-1", "account_id": "u1"},
            OAUTH_CREDS,
        )
        assert result["account_id"] == "u1"
        assert session.request.call_args.args[0] == "PUT"

    def test_assign_issue_clear(self):
        session = fake_session([FakeResponse(204, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "jira.assign_issue",
            {"issue_id_or_key": "PROJ-1", "account_id": ""},
            OAUTH_CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["accountId"] is None


class TestMetadataLookups:
    def test_list_priorities(self):
        session = fake_session([_ok([{"id": "1", "name": "Highest"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("jira.list_priorities", {}, OAUTH_CREDS)
        assert result["priorities"][0]["name"] == "Highest"

    def test_list_statuses_global(self):
        session = fake_session([_ok([{"id": "1", "name": "To Do"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("jira.list_statuses", {}, OAUTH_CREDS)
        assert result["statuses"][0]["name"] == "To Do"

    def test_list_statuses_project(self):
        session = fake_session([_ok([{"id": "1"}])])
        adapter = _adapter_with(session)
        adapter.execute(
            "jira.list_statuses", {"project_id_or_key": "PROJ"}, OAUTH_CREDS
        )
        assert "/project/PROJ/statuses" in session.request.call_args.args[1]

    def test_list_issue_link_types(self):
        session = fake_session(
            [_ok({"issueLinkTypes": [{"id": "100", "name": "Blocks"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("jira.list_issue_link_types", {}, OAUTH_CREDS)
        assert result["issue_link_types"][0]["name"] == "Blocks"

    def test_list_fields(self):
        session = fake_session(
            [_ok([{"id": "customfield_10000", "name": "Story Points"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("jira.list_fields", {}, OAUTH_CREDS)
        assert result["fields"][0]["id"] == "customfield_10000"

    def test_list_labels(self):
        session = fake_session(
            [_ok({"values": ["bug", "frontend"], "isLast": True, "total": 2})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("jira.list_labels", {}, OAUTH_CREDS)
        assert result["labels"] == ["bug", "frontend"]

    def test_search_users(self):
        session = fake_session([_ok([{"accountId": "u1", "displayName": "Anna"}])])
        adapter = _adapter_with(session)
        result = adapter.execute("jira.search_users", {"query": "anna"}, OAUTH_CREDS)
        assert result["users"][0]["accountId"] == "u1"


class TestCommentsExtra:
    def test_list_comments(self):
        session = fake_session(
            [_ok({"comments": [{"id": "c1", "body": "hi"}], "total": 1})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.list_comments",
            {"issue_id_or_key": "PROJ-1"},
            OAUTH_CREDS,
        )
        assert result["comments"][0]["id"] == "c1"

    def test_get_comment(self):
        session = fake_session([_ok({"id": "c1", "body": "hi"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.get_comment",
            {"issue_id_or_key": "PROJ-1", "comment_id": "c1"},
            OAUTH_CREDS,
        )
        assert result["comment"]["id"] == "c1"

    def test_update_comment(self):
        session = fake_session([_ok({"id": "c1", "body": {"type": "doc"}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "jira.update_comment",
            {"issue_id_or_key": "PROJ-1", "comment_id": "c1", "body": "edited"},
            OAUTH_CREDS,
        )
        assert session.request.call_args.args[0] == "PUT"

    def test_delete_comment(self):
        session = fake_session([FakeResponse(204, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.delete_comment",
            {"issue_id_or_key": "PROJ-1", "comment_id": "c1"},
            OAUTH_CREDS,
        )
        assert result["deleted_comment_id"] == "c1"


class TestWatchersAndWorklogs:
    def test_list_watchers(self):
        session = fake_session(
            [_ok({"watchCount": 1, "watchers": [{"accountId": "u1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.list_watchers",
            {"issue_id_or_key": "PROJ-1"},
            OAUTH_CREDS,
        )
        assert result["watchers"]["watchCount"] == 1

    def test_add_watcher(self):
        session = fake_session([FakeResponse(204, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.add_watcher",
            {"issue_id_or_key": "PROJ-1", "account_id": "u1"},
            OAUTH_CREDS,
        )
        assert result["account_id"] == "u1"

    def test_remove_watcher(self):
        session = fake_session([FakeResponse(204, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.remove_watcher",
            {"issue_id_or_key": "PROJ-1", "account_id": "u1"},
            OAUTH_CREDS,
        )
        assert result["account_id"] == "u1"
        assert session.request.call_args.args[0] == "DELETE"

    def test_list_worklogs(self):
        session = fake_session(
            [_ok({"worklogs": [{"id": "w1", "timeSpent": "1h"}], "total": 1})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.list_worklogs",
            {"issue_id_or_key": "PROJ-1"},
            OAUTH_CREDS,
        )
        assert result["worklogs"][0]["id"] == "w1"

    def test_create_worklog(self):
        session = fake_session([_ok({"id": "w1", "timeSpentSeconds": 3600})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.create_worklog",
            {"issue_id_or_key": "PROJ-1", "time_spent_seconds": 3600},
            OAUTH_CREDS,
        )
        assert result["worklog"]["id"] == "w1"

    def test_create_worklog_requires_time(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "jira.create_worklog",
                {"issue_id_or_key": "PROJ-1"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_worklog(self):
        session = fake_session([_ok({"id": "w1", "timeSpentSeconds": 7200})])
        adapter = _adapter_with(session)
        adapter.execute(
            "jira.update_worklog",
            {
                "issue_id_or_key": "PROJ-1",
                "worklog_id": "w1",
                "time_spent_seconds": 7200,
            },
            OAUTH_CREDS,
        )
        assert session.request.call_args.args[0] == "PUT"

    def test_delete_worklog(self):
        session = fake_session([FakeResponse(204, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.delete_worklog",
            {
                "issue_id_or_key": "PROJ-1",
                "worklog_id": "w1",
            },
            OAUTH_CREDS,
        )
        assert result["deleted_worklog_id"] == "w1"


class TestIssueLinksAndAttachments:
    def test_create_issue_link(self):
        session = fake_session([FakeResponse(201, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.create_issue_link",
            {
                "type_name": "Blocks",
                "inward_issue_key": "PROJ-1",
                "outward_issue_key": "PROJ-2",
            },
            OAUTH_CREDS,
        )
        assert result["linked"] is True

    def test_delete_issue_link(self):
        session = fake_session([FakeResponse(204, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.delete_issue_link",
            {"link_id": "1000"},
            OAUTH_CREDS,
        )
        assert result["deleted_link_id"] == "1000"

    def test_list_attachments(self):
        session = fake_session(
            [_ok({"fields": {"attachment": [{"id": "a1", "filename": "f.png"}]}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.list_attachments",
            {"issue_id_or_key": "PROJ-1"},
            OAUTH_CREDS,
        )
        assert result["attachments"][0]["id"] == "a1"

    def test_delete_attachment(self):
        session = fake_session([FakeResponse(204, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "jira.delete_attachment",
            {"attachment_id": "a1"},
            OAUTH_CREDS,
        )
        assert result["deleted_attachment_id"] == "a1"


PLATFORM = "https://api.atlassian.com/ex/jira/cloud-1/rest/api/3"
AGILE = "https://api.atlassian.com/ex/jira/cloud-1/rest/agile/1.0"
SOFTWARE = "https://api.atlassian.com/ex/jira/cloud-1/rest/software/1.0"

PAGE = {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 3}
ISSUE_PAGE = {"issues": [{"id": "1", "fields": {"priority": {"name": "High"}}}]}
ISSUE_PAGE["nextPageToken"] = "n2"
ISSUE_PAGE["isLast"] = False


def _case(cap, params, body, method, url, query=None, sent=None, expect=None):
    return pytest.param(
        cap, params, body, method, url, query, sent, expect, id=cap.split(".", 1)[1]
    )


EXPANDED_CASES = [
    # ---- Issues (extended) ----
    _case(
        "jira.get_create_issue_types",
        {"project_id_or_key": "PROJ", "max_results": 10},
        {"issueTypes": [{"id": "10001"}], "startAt": 0, "maxResults": 10, "total": 1},
        "GET",
        f"{PLATFORM}/issue/createmeta/PROJ/issuetypes",
        {"maxResults": "10", "startAt": "0"},
        None,
        {"issue_types": [{"id": "10001"}], "next_start_at": None},
    ),
    _case(
        "jira.get_create_fields",
        {"project_id_or_key": "PROJ", "issue_type_id": "10001"},
        {"results": [{"fieldId": "summary"}], "startAt": 0, "maxResults": 50},
        "GET",
        f"{PLATFORM}/issue/createmeta/PROJ/issuetypes/10001",
        None,
        None,
        {"fields": [{"fieldId": "summary"}]},
    ),
    _case(
        "jira.get_edit_meta",
        {"issue_id_or_key": "PROJ-1"},
        {"fields": {"summary": {"required": True}}},
        "GET",
        f"{PLATFORM}/issue/PROJ-1/editmeta",
        None,
        None,
        {"fields": {"summary": {"required": True}}},
    ),
    _case(
        "jira.list_changelogs",
        {"issue_id_or_key": "PROJ-1", "start_at": 1},
        {"values": [{"id": "c1"}], "startAt": 1, "maxResults": 1, "total": 5},
        "GET",
        f"{PLATFORM}/issue/PROJ-1/changelog",
        {"startAt": "1"},
        None,
        {"changelogs": [{"id": "c1"}], "next_start_at": 2, "total": 5},
    ),
    _case(
        "jira.list_changelogs_by_ids",
        {"issue_id_or_key": "PROJ-1", "changelog_ids": ["10001"]},
        {"histories": [{"id": "10001"}], "startAt": 0, "maxResults": 1},
        "POST",
        f"{PLATFORM}/issue/PROJ-1/changelog/list",
        None,
        {"changelogIds": [10001]},
        {"changelogs": [{"id": "10001"}]},
    ),
    _case(
        "jira.bulk_fetch_changelogs",
        {"issue_ids_or_keys": ["PROJ-1"], "field_ids": ["status"]},
        {"issueChangeLogs": [{"issueId": "1"}], "nextPageToken": "t"},
        "POST",
        f"{PLATFORM}/changelog/bulkfetch",
        None,
        {"issueIdsOrKeys": ["PROJ-1"], "fieldIds": ["status"], "maxResults": 100},
        {"issue_changelogs": [{"issueId": "1"}], "next_page_token": "t"},
    ),
    _case(
        "jira.bulk_fetch_issues",
        {"issue_ids_or_keys": ["PROJ-1", "PROJ-2"], "fields": ["summary"]},
        {"issues": [{"key": "PROJ-1", "fields": {"priority": {"name": "Low"}}}]},
        "POST",
        f"{PLATFORM}/issue/bulkfetch",
        None,
        {"issueIdsOrKeys": ["PROJ-1", "PROJ-2"], "fields": ["summary"]},
        {"issue_errors": []},
    ),
    _case(
        "jira.count_issues",
        {"jql": "project = PROJ"},
        {"count": 42},
        "POST",
        f"{PLATFORM}/search/approximate-count",
        None,
        {"jql": "project = PROJ"},
        {"count": 42},
    ),
    _case(
        "jira.get_issue_picker_suggestions",
        {"query": "login", "show_subtasks": False},
        {"sections": [{"id": "cs"}]},
        "GET",
        f"{PLATFORM}/issue/picker",
        {"query": "login", "showSubTasks": "false"},
        None,
        {"sections": [{"id": "cs"}]},
    ),
    _case(
        "jira.match_issues_jql",
        {"issue_ids": ["10001"], "jqls": ["project = PROJ"]},
        {"matches": [{"matchedIssues": [10001]}]},
        "POST",
        f"{PLATFORM}/jql/match",
        None,
        {"issueIds": [10001], "jqls": ["project = PROJ"]},
        {"matches": [{"matchedIssues": [10001]}]},
    ),
    _case(
        "jira.bulk_create_issues",
        {
            "issues": [
                {"project_id_or_key": "PROJ", "summary": "A", "issue_type": "Task"}
            ]
        },
        {"issues": [{"key": "PROJ-9"}], "errors": []},
        "POST",
        f"{PLATFORM}/issue/bulk",
        None,
        {
            "issueUpdates": [
                {
                    "fields": {
                        "project": {"key": "PROJ"},
                        "summary": "A",
                        "issuetype": {"name": "Task"},
                    }
                }
            ]
        },
        {"issues": [{"key": "PROJ-9"}]},
    ),
    _case(
        "jira.notify_issue",
        {"issue_id_or_key": "PROJ-1", "subject": "Hi", "notify_assignee": True},
        None,
        "POST",
        f"{PLATFORM}/issue/PROJ-1/notify",
        None,
        {"to": {"assignee": True}, "subject": "Hi"},
        {"notified": True},
    ),
    _case(
        "jira.archive_issues",
        {"issue_ids_or_keys": ["PROJ-1"]},
        {"numberOfIssuesUpdated": 1, "errors": {}},
        "PUT",
        f"{PLATFORM}/issue/archive",
        None,
        {"issueIdsOrKeys": ["PROJ-1"]},
        {"updated_count": 1},
    ),
    _case(
        "jira.unarchive_issues",
        {"issue_ids_or_keys": ["PROJ-1"]},
        {"numberOfIssuesUpdated": 1},
        "PUT",
        f"{PLATFORM}/issue/unarchive",
        None,
        {"issueIdsOrKeys": ["PROJ-1"]},
        {"updated_count": 1},
    ),
    _case(
        "jira.get_watching_status",
        {"issue_ids": ["10001"]},
        {"issuesIsWatching": {"10001": True}},
        "POST",
        f"{PLATFORM}/issue/watching",
        None,
        {"issueIds": ["10001"]},
        {"issues_is_watching": {"10001": True}},
    ),
    # ---- Votes ----
    _case(
        "jira.get_votes",
        {"issue_id_or_key": "PROJ-1"},
        {"votes": 2, "hasVoted": True},
        "GET",
        f"{PLATFORM}/issue/PROJ-1/votes",
        None,
        None,
        {"votes": {"votes": 2, "hasVoted": True}},
    ),
    _case(
        "jira.add_vote",
        {"issue_id_or_key": "PROJ-1"},
        None,
        "POST",
        f"{PLATFORM}/issue/PROJ-1/votes",
        None,
        None,
        {"voted": True},
    ),
    _case(
        "jira.remove_vote",
        {"issue_id_or_key": "PROJ-1"},
        None,
        "DELETE",
        f"{PLATFORM}/issue/PROJ-1/votes",
        None,
        None,
        {"voted": False},
    ),
    # ---- Remote links ----
    _case(
        "jira.list_remote_links",
        {"issue_id_or_key": "PROJ-1"},
        [{"id": 10000}],
        "GET",
        f"{PLATFORM}/issue/PROJ-1/remotelink",
        None,
        None,
        {"remote_links": [{"id": 10000}]},
    ),
    _case(
        "jira.get_remote_link",
        {"issue_id_or_key": "PROJ-1", "link_id": "10000"},
        {"id": 10000},
        "GET",
        f"{PLATFORM}/issue/PROJ-1/remotelink/10000",
        None,
        None,
        {"remote_link": {"id": 10000}},
    ),
    _case(
        "jira.create_remote_link",
        {
            "issue_id_or_key": "PROJ-1",
            "url": "https://x.example/1",
            "title": "Doc",
            "global_id": "doc-1",
            "resolved": True,
        },
        {"id": 10000, "self": "https://x"},
        "POST",
        f"{PLATFORM}/issue/PROJ-1/remotelink",
        None,
        {
            "object": {
                "url": "https://x.example/1",
                "title": "Doc",
                "status": {"resolved": True},
            },
            "globalId": "doc-1",
        },
        {"remote_link": {"id": 10000, "self": "https://x"}},
    ),
    _case(
        "jira.update_remote_link",
        {
            "issue_id_or_key": "PROJ-1",
            "link_id": "10000",
            "url": "https://x.example/2",
            "title": "Doc 2",
        },
        None,
        "PUT",
        f"{PLATFORM}/issue/PROJ-1/remotelink/10000",
        None,
        {"object": {"url": "https://x.example/2", "title": "Doc 2"}},
        {"updated_link_id": "10000"},
    ),
    _case(
        "jira.delete_remote_link",
        {"issue_id_or_key": "PROJ-1", "global_id": "doc-1"},
        None,
        "DELETE",
        f"{PLATFORM}/issue/PROJ-1/remotelink",
        {"globalId": "doc-1"},
        None,
        {"deleted_global_id": "doc-1"},
    ),
    # ---- Issue links and link types ----
    _case(
        "jira.get_issue_link",
        {"link_id": "10001"},
        {"id": "10001"},
        "GET",
        f"{PLATFORM}/issueLink/10001",
        None,
        None,
        {"issue_link": {"id": "10001"}},
    ),
    _case(
        "jira.get_issue_link_type",
        {"issue_link_type_id": "1000"},
        {"id": "1000", "name": "Blocks"},
        "GET",
        f"{PLATFORM}/issueLinkType/1000",
        None,
        None,
        {"issue_link_type": {"id": "1000", "name": "Blocks"}},
    ),
    _case(
        "jira.create_issue_link_type",
        {"name": "Blocks", "inward": "is blocked by", "outward": "blocks"},
        {"id": "1000"},
        "POST",
        f"{PLATFORM}/issueLinkType",
        None,
        {"name": "Blocks", "inward": "is blocked by", "outward": "blocks"},
        {"issue_link_type": {"id": "1000"}},
    ),
    _case(
        "jira.update_issue_link_type",
        {"issue_link_type_id": "1000", "name": "Depends"},
        {"id": "1000", "name": "Depends"},
        "PUT",
        f"{PLATFORM}/issueLinkType/1000",
        None,
        {"name": "Depends"},
        {"issue_link_type": {"id": "1000", "name": "Depends"}},
    ),
    _case(
        "jira.delete_issue_link_type",
        {"issue_link_type_id": "1000"},
        None,
        "DELETE",
        f"{PLATFORM}/issueLinkType/1000",
        None,
        None,
        {"deleted_issue_link_type_id": "1000"},
    ),
    # ---- Entity properties ----
    _case(
        "jira.list_issue_property_keys",
        {"issue_id_or_key": "PROJ-1"},
        {"keys": [{"key": "k1", "self": "x"}]},
        "GET",
        f"{PLATFORM}/issue/PROJ-1/properties",
        None,
        None,
        {"keys": ["k1"]},
    ),
    _case(
        "jira.get_issue_property",
        {"issue_id_or_key": "PROJ-1", "property_key": "k1"},
        {"key": "k1", "value": {"a": 1}},
        "GET",
        f"{PLATFORM}/issue/PROJ-1/properties/k1",
        None,
        None,
        {"key": "k1", "value": {"a": 1}},
    ),
    _case(
        "jira.set_issue_property",
        {"issue_id_or_key": "PROJ-1", "property_key": "k1", "value": {"a": 1}},
        None,
        "PUT",
        f"{PLATFORM}/issue/PROJ-1/properties/k1",
        None,
        {"a": 1},
        {"key": "k1", "value": {"a": 1}},
    ),
    _case(
        "jira.delete_issue_property",
        {"issue_id_or_key": "PROJ-1", "property_key": "k1"},
        None,
        "DELETE",
        f"{PLATFORM}/issue/PROJ-1/properties/k1",
        None,
        None,
        {"deleted_key": "k1"},
    ),
    _case(
        "jira.list_comment_property_keys",
        {"comment_id": "10"},
        {"keys": [{"key": "c"}]},
        "GET",
        f"{PLATFORM}/comment/10/properties",
        None,
        None,
        {"keys": ["c"]},
    ),
    _case(
        "jira.get_comment_property",
        {"comment_id": "10", "property_key": "c"},
        {"key": "c", "value": 1},
        "GET",
        f"{PLATFORM}/comment/10/properties/c",
        None,
        None,
        {"value": 1},
    ),
    _case(
        "jira.set_comment_property",
        {"comment_id": "10", "property_key": "c", "value": [1]},
        None,
        "PUT",
        f"{PLATFORM}/comment/10/properties/c",
        None,
        [1],
        {"key": "c"},
    ),
    _case(
        "jira.delete_comment_property",
        {"comment_id": "10", "property_key": "c"},
        None,
        "DELETE",
        f"{PLATFORM}/comment/10/properties/c",
        None,
        None,
        {"deleted_key": "c"},
    ),
    _case(
        "jira.list_worklog_property_keys",
        {"issue_id_or_key": "PROJ-1", "worklog_id": "7"},
        {"keys": [{"key": "w"}]},
        "GET",
        f"{PLATFORM}/issue/PROJ-1/worklog/7/properties",
        None,
        None,
        {"keys": ["w"]},
    ),
    _case(
        "jira.get_worklog_property",
        {"issue_id_or_key": "PROJ-1", "worklog_id": "7", "property_key": "w"},
        {"key": "w", "value": "v"},
        "GET",
        f"{PLATFORM}/issue/PROJ-1/worklog/7/properties/w",
        None,
        None,
        {"value": "v"},
    ),
    _case(
        "jira.set_worklog_property",
        {
            "issue_id_or_key": "PROJ-1",
            "worklog_id": "7",
            "property_key": "w",
            "value": "v",
        },
        None,
        "PUT",
        f"{PLATFORM}/issue/PROJ-1/worklog/7/properties/w",
        None,
        "v",
        {"key": "w"},
    ),
    _case(
        "jira.delete_worklog_property",
        {"issue_id_or_key": "PROJ-1", "worklog_id": "7", "property_key": "w"},
        None,
        "DELETE",
        f"{PLATFORM}/issue/PROJ-1/worklog/7/properties/w",
        None,
        None,
        {"deleted_key": "w"},
    ),
    # ---- Attachments ----
    _case(
        "jira.get_attachment",
        {"attachment_id": "a1"},
        {"id": "a1", "filename": "f.png"},
        "GET",
        f"{PLATFORM}/attachment/a1",
        None,
        None,
        {"attachment": {"id": "a1", "filename": "f.png"}},
    ),
    _case(
        "jira.get_attachment_settings",
        {},
        {"enabled": True, "uploadLimit": 100},
        "GET",
        f"{PLATFORM}/attachment/meta",
        None,
        None,
        {"settings": {"enabled": True, "uploadLimit": 100}},
    ),
    _case(
        "jira.list_attachment_archive_entries",
        {"attachment_id": "a1"},
        {"entries": [{"path": "x"}], "totalEntryCount": 1, "name": "z.zip"},
        "GET",
        f"{PLATFORM}/attachment/a1/expand/human",
        None,
        None,
        {"entries": [{"path": "x"}], "total_entry_count": 1, "name": "z.zip"},
    ),
    # ---- Comments and worklogs ----
    _case(
        "jira.get_comments_by_ids",
        {"comment_ids": ["1", "2"], "expand": ["renderedBody"]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 2, "isLast": True},
        "POST",
        f"{PLATFORM}/comment/list",
        {"expand": "renderedBody"},
        {"ids": [1, 2]},
        {"comments": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.get_worklog",
        {"issue_id_or_key": "PROJ-1", "worklog_id": "7"},
        {"id": "7"},
        "GET",
        f"{PLATFORM}/issue/PROJ-1/worklog/7",
        None,
        None,
        {"worklog": {"id": "7"}},
    ),
    _case(
        "jira.list_updated_worklogs",
        {"since": 1000},
        {"values": [{"worklogId": 1}], "since": 1000, "until": 2000, "lastPage": False},
        "GET",
        f"{PLATFORM}/worklog/updated",
        {"since": "1000"},
        None,
        {"worklogs": [{"worklogId": 1}], "next_since": 2000, "last_page": False},
    ),
    _case(
        "jira.list_deleted_worklogs",
        {},
        {"values": [], "since": 0, "until": 5, "lastPage": True},
        "GET",
        f"{PLATFORM}/worklog/deleted",
        None,
        None,
        {"worklogs": [], "next_since": None},
    ),
    _case(
        "jira.get_worklogs_by_ids",
        {"worklog_ids": ["1"]},
        [{"id": "1"}],
        "POST",
        f"{PLATFORM}/worklog/list",
        None,
        {"ids": [1]},
        {"worklogs": [{"id": "1"}]},
    ),
    # ---- Bulk operations and tasks ----
    _case(
        "jira.get_bulk_transitions",
        {"issue_ids_or_keys": ["PROJ-1", "PROJ-2"]},
        {"availableTransitions": [{"issues": ["PROJ-1"]}], "startingAfter": "s"},
        "GET",
        f"{PLATFORM}/bulk/issues/transition",
        {"issueIdsOrKeys": "PROJ-1,PROJ-2"},
        None,
        {"available_transitions": [{"issues": ["PROJ-1"]}], "starting_after": "s"},
    ),
    _case(
        "jira.get_bulk_editable_fields",
        {"issue_ids_or_keys": ["PROJ-1"], "search_text": "lab"},
        {"fields": [{"id": "labels"}]},
        "GET",
        f"{PLATFORM}/bulk/issues/fields",
        {"issueIdsOrKeys": "PROJ-1", "searchText": "lab"},
        None,
        {"fields": [{"id": "labels"}]},
    ),
    _case(
        "jira.bulk_edit_issues",
        {
            "issue_ids_or_keys": ["PROJ-1"],
            "selected_actions": ["labels"],
            "edited_fields_input": {"labelsFields": []},
        },
        {"taskId": "t1"},
        "POST",
        f"{PLATFORM}/bulk/issues/fields",
        None,
        {
            "selectedIssueIdsOrKeys": ["PROJ-1"],
            "selectedActions": ["labels"],
            "editedFieldsInput": {"labelsFields": []},
        },
        {"task_id": "t1"},
    ),
    _case(
        "jira.bulk_transition_issues",
        {
            "transitions": [{"issue_ids_or_keys": ["PROJ-1"], "transition_id": "31"}],
            "send_notification": False,
        },
        {"taskId": "t2"},
        "POST",
        f"{PLATFORM}/bulk/issues/transition",
        None,
        {
            "bulkTransitionInputs": [
                {"selectedIssueIdsOrKeys": ["PROJ-1"], "transitionId": "31"}
            ],
            "sendBulkNotification": False,
        },
        {"task_id": "t2"},
    ),
    _case(
        "jira.bulk_watch_issues",
        {"issue_ids_or_keys": ["PROJ-1"]},
        {"taskId": "t3"},
        "POST",
        f"{PLATFORM}/bulk/issues/watch",
        None,
        {"selectedIssueIdsOrKeys": ["PROJ-1"]},
        {"task_id": "t3"},
    ),
    _case(
        "jira.bulk_unwatch_issues",
        {"issue_ids_or_keys": ["PROJ-1"]},
        {"taskId": "t4"},
        "POST",
        f"{PLATFORM}/bulk/issues/unwatch",
        None,
        {"selectedIssueIdsOrKeys": ["PROJ-1"]},
        {"task_id": "t4"},
    ),
    _case(
        "jira.bulk_delete_issues",
        {"issue_ids_or_keys": ["PROJ-1"]},
        {"taskId": "t5"},
        "POST",
        f"{PLATFORM}/bulk/issues/delete",
        None,
        {"selectedIssueIdsOrKeys": ["PROJ-1"]},
        {"task_id": "t5"},
    ),
    _case(
        "jira.get_bulk_operation_progress",
        {"task_id": "t5"},
        {"status": "COMPLETE", "progressPercent": 100},
        "GET",
        f"{PLATFORM}/bulk/queue/t5",
        None,
        None,
        {"progress": {"status": "COMPLETE", "progressPercent": 100}},
    ),
    _case(
        "jira.get_task",
        {"task_id": "100"},
        {"id": "100", "status": "RUNNING"},
        "GET",
        f"{PLATFORM}/task/100",
        None,
        None,
        {"task": {"id": "100", "status": "RUNNING"}},
    ),
    _case(
        "jira.cancel_task",
        {"task_id": "100"},
        None,
        "POST",
        f"{PLATFORM}/task/100/cancel",
        None,
        None,
        {"cancelled_task_id": "100"},
    ),
    # ---- JQL and expressions ----
    _case(
        "jira.get_jql_autocomplete_data",
        {"project_ids": ["10000"]},
        {"visibleFieldNames": [{"value": "status"}], "jqlReservedWords": ["and"]},
        "POST",
        f"{PLATFORM}/jql/autocompletedata",
        None,
        {"projectIds": [10000]},
        {"visible_field_names": [{"value": "status"}], "jql_reserved_words": ["and"]},
    ),
    _case(
        "jira.get_jql_field_suggestions",
        {"field_name": "status", "field_value": "In"},
        {"results": [{"value": "In Progress"}]},
        "GET",
        f"{PLATFORM}/jql/autocompletedata/suggestions",
        {"fieldName": "status", "fieldValue": "In"},
        None,
        {"results": [{"value": "In Progress"}]},
    ),
    _case(
        "jira.parse_jql",
        {"queries": ["project = PROJ"], "validation": "warn"},
        {"queries": [{"query": "project = PROJ"}]},
        "POST",
        f"{PLATFORM}/jql/parse",
        {"validation": "warn"},
        {"queries": ["project = PROJ"]},
        {"queries": [{"query": "project = PROJ"}]},
    ),
    _case(
        "jira.evaluate_jira_expression",
        {"expression": "issue.summary", "context": {"issue": {"key": "PROJ-1"}}},
        {"value": "Fix login", "meta": {}},
        "POST",
        f"{PLATFORM}/expression/evaluate",
        None,
        {"expression": "issue.summary", "context": {"issue": {"key": "PROJ-1"}}},
        {"value": "Fix login"},
    ),
    _case(
        "jira.analyse_jira_expressions",
        {"expressions": ["issue.summary"], "check": "type"},
        {"results": [{"valid": True}]},
        "POST",
        f"{PLATFORM}/expression/analyse",
        {"check": "type"},
        {"expressions": ["issue.summary"]},
        {"results": [{"valid": True}]},
    ),
    # ---- Permissions, instance info and webhooks ----
    _case(
        "jira.get_my_permissions",
        {"permissions": ["BROWSE_PROJECTS", "EDIT_ISSUES"], "project_key": "PROJ"},
        {"permissions": {"EDIT_ISSUES": {"havePermission": True}}},
        "GET",
        f"{PLATFORM}/mypermissions",
        {"permissions": "BROWSE_PROJECTS,EDIT_ISSUES", "projectKey": "PROJ"},
        None,
        {"permissions": {"EDIT_ISSUES": {"havePermission": True}}},
    ),
    _case(
        "jira.list_permitted_projects",
        {"permissions": ["EDIT_ISSUES"]},
        {"projects": [{"id": 10000}]},
        "POST",
        f"{PLATFORM}/permissions/project",
        None,
        {"permissions": ["EDIT_ISSUES"]},
        {"projects": [{"id": 10000}]},
    ),
    _case(
        "jira.check_permissions",
        {
            "global_permissions": ["ADMINISTER"],
            "project_permissions": [
                {"permissions": ["EDIT_ISSUES"], "project_ids": ["10000"]}
            ],
            "account_id": "u1",
        },
        {"globalPermissions": ["ADMINISTER"], "projectPermissions": []},
        "POST",
        f"{PLATFORM}/permissions/check",
        None,
        {
            "globalPermissions": ["ADMINISTER"],
            "projectPermissions": [
                {"permissions": ["EDIT_ISSUES"], "projects": [10000]}
            ],
            "accountId": "u1",
        },
        {"global_permissions": ["ADMINISTER"]},
    ),
    _case(
        "jira.get_server_info",
        {},
        {"version": "1001.0.0", "deploymentType": "Cloud"},
        "GET",
        f"{PLATFORM}/serverInfo",
        None,
        None,
        {"server_info": {"version": "1001.0.0", "deploymentType": "Cloud"}},
    ),
    _case(
        "jira.get_jira_configuration",
        {},
        {"votingEnabled": True},
        "GET",
        f"{PLATFORM}/configuration",
        None,
        None,
        {"configuration": {"votingEnabled": True}},
    ),
    _case(
        "jira.list_webhooks",
        {},
        {"values": [{"id": 1}], "startAt": 0, "maxResults": 50, "isLast": True},
        "GET",
        f"{PLATFORM}/webhook",
        {"startAt": "0", "maxResults": "50"},
        None,
        {"webhooks": [{"id": 1}]},
    ),
    _case(
        "jira.register_webhooks",
        {
            "url": "https://hooks.example/jira",
            "webhooks": [
                {"events": ["jira:issue_created"], "jql_filter": "project = P"}
            ],
        },
        {"webhookRegistrationResult": [{"createdWebhookId": 9}]},
        "POST",
        f"{PLATFORM}/webhook",
        None,
        {
            "url": "https://hooks.example/jira",
            "webhooks": [
                {"events": ["jira:issue_created"], "jqlFilter": "project = P"}
            ],
        },
        {"results": [{"createdWebhookId": 9}]},
    ),
    _case(
        "jira.delete_webhooks",
        {"webhook_ids": [9]},
        None,
        "DELETE",
        f"{PLATFORM}/webhook",
        None,
        {"webhookIds": [9]},
        {"deleted_webhook_ids": [9]},
    ),
    _case(
        "jira.refresh_webhooks",
        {"webhook_ids": [9]},
        {"expirationDate": "2026-12-01T00:00:00Z"},
        "PUT",
        f"{PLATFORM}/webhook/refresh",
        None,
        {"webhookIds": [9]},
        {"expiration_date": "2026-12-01T00:00:00Z"},
    ),
    _case(
        "jira.list_failed_webhooks",
        {"max_results": 10},
        {"values": [{"id": "f1"}], "next": "https://x/webhook/failed?after=123"},
        "GET",
        f"{PLATFORM}/webhook/failed",
        {"maxResults": "10"},
        None,
        {"failed_webhooks": [{"id": "f1"}], "next_after": "123"},
    ),
    # ---- Projects ----
    _case(
        "jira.create_project",
        {
            "key": "NEW",
            "name": "New",
            "project_type_key": "software",
            "lead_account_id": "u1",
            "assignee_type": "UNASSIGNED",
        },
        {"id": 10010, "key": "NEW"},
        "POST",
        f"{PLATFORM}/project",
        None,
        {
            "key": "NEW",
            "name": "New",
            "projectTypeKey": "software",
            "leadAccountId": "u1",
            "assigneeType": "UNASSIGNED",
        },
        {"project": {"id": 10010, "key": "NEW"}},
    ),
    _case(
        "jira.update_project",
        {"project_id_or_key": "PROJ", "name": "Renamed"},
        {"key": "PROJ", "name": "Renamed"},
        "PUT",
        f"{PLATFORM}/project/PROJ",
        None,
        {"name": "Renamed"},
        {"project": {"key": "PROJ", "name": "Renamed"}},
    ),
    _case(
        "jira.delete_project",
        {"project_id_or_key": "PROJ", "enable_undo": True},
        None,
        "DELETE",
        f"{PLATFORM}/project/PROJ",
        {"enableUndo": "true"},
        None,
        {"deleted_project": "PROJ"},
    ),
    _case(
        "jira.archive_project",
        {"project_id_or_key": "PROJ"},
        None,
        "POST",
        f"{PLATFORM}/project/PROJ/archive",
        None,
        None,
        {"archived_project": "PROJ"},
    ),
    _case(
        "jira.restore_project",
        {"project_id_or_key": "PROJ"},
        {"key": "PROJ"},
        "POST",
        f"{PLATFORM}/project/PROJ/restore",
        None,
        None,
        {"project": {"key": "PROJ"}},
    ),
    _case(
        "jira.list_recent_projects",
        {"expand": ["lead"]},
        [{"key": "PROJ"}],
        "GET",
        f"{PLATFORM}/project/recent",
        {"expand": "lead"},
        None,
        {"projects": [{"key": "PROJ"}]},
    ),
    _case(
        "jira.get_project_hierarchy",
        {"project_id": "10000"},
        {"hierarchy": [{"level": 0}]},
        "GET",
        f"{PLATFORM}/project/10000/hierarchy",
        None,
        None,
        {"hierarchy": [{"level": 0}]},
    ),
    _case(
        "jira.list_project_features",
        {"project_id_or_key": "PROJ"},
        {"features": [{"feature": "jsw.agility.board"}]},
        "GET",
        f"{PLATFORM}/project/PROJ/features",
        None,
        None,
        {"features": [{"feature": "jsw.agility.board"}]},
    ),
    _case(
        "jira.set_project_feature",
        {"project_id_or_key": "PROJ", "feature_key": "jsw.x", "state": "ENABLED"},
        {"features": [{"feature": "jsw.x", "state": "ENABLED"}]},
        "PUT",
        f"{PLATFORM}/project/PROJ/features/jsw.x",
        None,
        {"state": "ENABLED"},
        {"features": [{"feature": "jsw.x", "state": "ENABLED"}]},
    ),
    _case(
        "jira.list_project_property_keys",
        {"project_id_or_key": "PROJ"},
        {"keys": [{"key": "p"}]},
        "GET",
        f"{PLATFORM}/project/PROJ/properties",
        None,
        None,
        {"keys": ["p"]},
    ),
    _case(
        "jira.get_project_property",
        {"project_id_or_key": "PROJ", "property_key": "p"},
        {"key": "p", "value": 1},
        "GET",
        f"{PLATFORM}/project/PROJ/properties/p",
        None,
        None,
        {"value": 1},
    ),
    _case(
        "jira.set_project_property",
        {"project_id_or_key": "PROJ", "property_key": "p", "value": 1},
        None,
        "PUT",
        f"{PLATFORM}/project/PROJ/properties/p",
        None,
        1,
        {"key": "p", "value": 1},
    ),
    _case(
        "jira.delete_project_property",
        {"project_id_or_key": "PROJ", "property_key": "p"},
        None,
        "DELETE",
        f"{PLATFORM}/project/PROJ/properties/p",
        None,
        None,
        {"deleted_key": "p"},
    ),
    _case(
        "jira.list_project_avatars",
        {"project_id_or_key": "PROJ"},
        {"system": [{"id": "1"}], "custom": []},
        "GET",
        f"{PLATFORM}/project/PROJ/avatars",
        None,
        None,
        {"system": [{"id": "1"}], "custom": []},
    ),
    _case(
        "jira.get_project_notification_scheme",
        {"project_id_or_key": "PROJ"},
        {"id": 10100, "name": "Default"},
        "GET",
        f"{PLATFORM}/project/PROJ/notificationscheme",
        None,
        None,
        {"notification_scheme": {"id": 10100, "name": "Default"}},
    ),
    _case(
        "jira.validate_project_key",
        {"key": "PROJ"},
        {"errorMessages": [], "errors": {"projectKey": "in use"}},
        "GET",
        f"{PLATFORM}/projectvalidate/key",
        {"key": "PROJ"},
        None,
        {"valid": False, "errors": {"projectKey": "in use"}},
    ),
    _case(
        "jira.get_valid_project_key",
        {"key": "PROJ"},
        "PROJ1",
        "GET",
        f"{PLATFORM}/projectvalidate/validProjectKey",
        {"key": "PROJ"},
        None,
        {"key": "PROJ1"},
    ),
    _case(
        "jira.get_valid_project_name",
        {"name": "Proj"},
        "Proj (1)",
        "GET",
        f"{PLATFORM}/projectvalidate/validProjectName",
        {"name": "Proj"},
        None,
        {"name": "Proj (1)"},
    ),
    _case(
        "jira.list_project_categories",
        {},
        [{"id": "1", "name": "Ops"}],
        "GET",
        f"{PLATFORM}/projectCategory",
        None,
        None,
        {"categories": [{"id": "1", "name": "Ops"}]},
    ),
    _case(
        "jira.get_project_category",
        {"category_id": "1"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/projectCategory/1",
        None,
        None,
        {"category": {"id": "1"}},
    ),
    _case(
        "jira.create_project_category",
        {"name": "Ops", "description": "Operations"},
        {"id": "2"},
        "POST",
        f"{PLATFORM}/projectCategory",
        None,
        {"name": "Ops", "description": "Operations"},
        {"category": {"id": "2"}},
    ),
    _case(
        "jira.update_project_category",
        {"category_id": "2", "name": "Ops 2"},
        {"id": "2", "name": "Ops 2"},
        "PUT",
        f"{PLATFORM}/projectCategory/2",
        None,
        {"name": "Ops 2"},
        {"category": {"id": "2", "name": "Ops 2"}},
    ),
    _case(
        "jira.delete_project_category",
        {"category_id": "2"},
        None,
        "DELETE",
        f"{PLATFORM}/projectCategory/2",
        None,
        None,
        {"deleted_category_id": "2"},
    ),
    _case(
        "jira.list_project_types",
        {"accessible_only": True},
        [{"key": "software"}],
        "GET",
        f"{PLATFORM}/project/type/accessible",
        None,
        None,
        {"project_types": [{"key": "software"}]},
    ),
    _case(
        "jira.get_project_type",
        {"project_type_key": "software"},
        {"key": "software"},
        "GET",
        f"{PLATFORM}/project/type/software",
        None,
        None,
        {"project_type": {"key": "software"}},
    ),
    _case(
        "jira.list_project_roles",
        {"project_id_or_key": "PROJ", "current_member": True},
        [{"id": 10002, "name": "Developers"}],
        "GET",
        f"{PLATFORM}/project/PROJ/roledetails",
        {"currentMember": "true"},
        None,
        {"roles": [{"id": 10002, "name": "Developers"}]},
    ),
    _case(
        "jira.get_project_role",
        {"project_id_or_key": "PROJ", "role_id": 10002},
        {"id": 10002, "actors": []},
        "GET",
        f"{PLATFORM}/project/PROJ/role/10002",
        None,
        None,
        {"role": {"id": 10002, "actors": []}},
    ),
    _case(
        "jira.add_project_role_actors",
        {"project_id_or_key": "PROJ", "role_id": 10002, "account_ids": ["u1"]},
        {"id": 10002},
        "POST",
        f"{PLATFORM}/project/PROJ/role/10002",
        None,
        {"user": ["u1"]},
        {"role": {"id": 10002}},
    ),
    _case(
        "jira.remove_project_role_actor",
        {"project_id_or_key": "PROJ", "role_id": 10002, "group_id": "g1"},
        None,
        "DELETE",
        f"{PLATFORM}/project/PROJ/role/10002",
        {"groupId": "g1"},
        None,
        {"removed": {"groupId": "g1"}},
    ),
    # ---- Components ----
    _case(
        "jira.search_project_components",
        {"project_id_or_key": "PROJ", "query": "api"},
        PAGE,
        "GET",
        f"{PLATFORM}/project/PROJ/component",
        {"query": "api", "startAt": "0"},
        None,
        {"components": [{"id": "1"}], "next_start_at": 1},
    ),
    _case(
        "jira.get_component",
        {"component_id": "100"},
        {"id": "100"},
        "GET",
        f"{PLATFORM}/component/100",
        None,
        None,
        {"component": {"id": "100"}},
    ),
    _case(
        "jira.create_component",
        {"project_key": "PROJ", "name": "API", "lead_account_id": "u1"},
        {"id": "100"},
        "POST",
        f"{PLATFORM}/component",
        None,
        {"project": "PROJ", "name": "API", "leadAccountId": "u1"},
        {"component": {"id": "100"}},
    ),
    _case(
        "jira.update_component",
        {"component_id": "100", "description": "New"},
        {"id": "100"},
        "PUT",
        f"{PLATFORM}/component/100",
        None,
        {"description": "New"},
        {"component": {"id": "100"}},
    ),
    _case(
        "jira.delete_component",
        {"component_id": "100", "move_issues_to": "101"},
        None,
        "DELETE",
        f"{PLATFORM}/component/100",
        {"moveIssuesTo": "101"},
        None,
        {"deleted_component_id": "100"},
    ),
    _case(
        "jira.get_component_issue_count",
        {"component_id": "100"},
        {"issueCount": 7},
        "GET",
        f"{PLATFORM}/component/100/relatedIssueCounts",
        None,
        None,
        {"issue_count": 7},
    ),
    # ---- Versions ----
    _case(
        "jira.search_project_versions",
        {"project_id_or_key": "PROJ", "status": "released"},
        PAGE,
        "GET",
        f"{PLATFORM}/project/PROJ/version",
        {"status": "released"},
        None,
        {"versions": [{"id": "1"}]},
    ),
    _case(
        "jira.get_version",
        {"version_id": "10000"},
        {"id": "10000"},
        "GET",
        f"{PLATFORM}/version/10000",
        None,
        None,
        {"version": {"id": "10000"}},
    ),
    _case(
        "jira.create_version",
        {"project_id": "10000", "name": "1.0", "release_date": "2026-11-01"},
        {"id": "10001"},
        "POST",
        f"{PLATFORM}/version",
        None,
        {"projectId": 10000, "name": "1.0", "releaseDate": "2026-11-01"},
        {"version": {"id": "10001"}},
    ),
    _case(
        "jira.update_version",
        {"version_id": "10001", "released": True},
        {"id": "10001", "released": True},
        "PUT",
        f"{PLATFORM}/version/10001",
        None,
        {"released": True},
        {"version": {"id": "10001", "released": True}},
    ),
    _case(
        "jira.delete_version",
        {"version_id": "10001", "move_fix_issues_to": "10002"},
        None,
        "POST",
        f"{PLATFORM}/version/10001/removeAndSwap",
        None,
        {"moveFixIssuesTo": 10002},
        {"deleted_version_id": "10001"},
    ),
    _case(
        "jira.merge_versions",
        {"version_id": "10001", "move_issues_to": "10002"},
        None,
        "PUT",
        f"{PLATFORM}/version/10001/mergeto/10002",
        None,
        None,
        {"merged_version_id": "10001", "into_version_id": "10002"},
    ),
    _case(
        "jira.move_version",
        {"version_id": "10001", "position": "First"},
        {"id": "10001"},
        "POST",
        f"{PLATFORM}/version/10001/move",
        None,
        {"position": "First"},
        {"version": {"id": "10001"}},
    ),
    _case(
        "jira.list_version_related_work",
        {"version_id": "10001"},
        [{"relatedWorkId": "r1"}],
        "GET",
        f"{PLATFORM}/version/10001/relatedwork",
        None,
        None,
        {"related_work": [{"relatedWorkId": "r1"}]},
    ),
    _case(
        "jira.create_version_related_work",
        {"version_id": "10001", "category": "Design", "url": "https://d.example"},
        {"relatedWorkId": "r1"},
        "POST",
        f"{PLATFORM}/version/10001/relatedwork",
        None,
        {"category": "Design", "url": "https://d.example"},
        {"related_work": {"relatedWorkId": "r1"}},
    ),
    _case(
        "jira.update_version_related_work",
        {"version_id": "10001", "related_work_id": "r1", "category": "Docs"},
        {"relatedWorkId": "r1"},
        "PUT",
        f"{PLATFORM}/version/10001/relatedwork",
        None,
        {"relatedWorkId": "r1", "category": "Docs"},
        {"related_work": {"relatedWorkId": "r1"}},
    ),
    _case(
        "jira.delete_version_related_work",
        {"version_id": "10001", "related_work_id": "r1"},
        None,
        "DELETE",
        f"{PLATFORM}/version/10001/relatedwork/r1",
        None,
        None,
        {"deleted_related_work_id": "r1"},
    ),
    # ---- Metadata ----
    _case(
        "jira.list_all_issue_types",
        {},
        [{"id": "1", "name": "Bug"}],
        "GET",
        f"{PLATFORM}/issuetype",
        None,
        None,
        {"issue_types": [{"id": "1", "name": "Bug"}]},
    ),
    _case(
        "jira.get_issue_type",
        {"issue_type_id": "1"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/issuetype/1",
        None,
        None,
        {"issue_type": {"id": "1"}},
    ),
    _case(
        "jira.list_alternative_issue_types",
        {"issue_type_id": "1"},
        [{"id": "2"}],
        "GET",
        f"{PLATFORM}/issuetype/1/alternatives",
        None,
        None,
        {"issue_types": [{"id": "2"}]},
    ),
    _case(
        "jira.get_priority",
        {"priority_id": "3"},
        {"id": "3", "name": "Medium"},
        "GET",
        f"{PLATFORM}/priority/3",
        None,
        None,
        {"priority": {"id": "3", "name": "Medium"}},
    ),
    _case(
        "jira.search_priorities",
        {"priority_name": "High", "only_default": False},
        PAGE,
        "GET",
        f"{PLATFORM}/priority/search",
        {"priorityName": "High", "onlyDefault": "false"},
        None,
        {"priorities": [{"id": "1"}]},
    ),
    _case(
        "jira.search_resolutions",
        {"ids": ["1", "2"]},
        PAGE,
        "GET",
        f"{PLATFORM}/resolution/search",
        {"id": ["1", "2"]},
        None,
        {"resolutions": [{"id": "1"}]},
    ),
    _case(
        "jira.get_resolution",
        {"resolution_id": "1"},
        {"id": "1", "name": "Done"},
        "GET",
        f"{PLATFORM}/resolution/1",
        None,
        None,
        {"resolution": {"id": "1", "name": "Done"}},
    ),
    _case(
        "jira.get_status",
        {"status_id_or_name": "In Progress"},
        {"id": "3"},
        "GET",
        f"{PLATFORM}/status/In%20Progress",
        None,
        None,
        {"status": {"id": "3"}},
    ),
    _case(
        "jira.search_statuses",
        {
            "status_category": "DONE",
            "project_id": "10000",
            "include_global_statuses": True,
            "max_results": 150,
        },
        PAGE,
        "GET",
        f"{PLATFORM}/statuses/search",
        {
            "statusCategory": "DONE",
            "projectId": "10000",
            "includeGlobalStatuses": "true",
            "maxResults": "150",
        },
        None,
        {"statuses": [{"id": "1"}]},
    ),
    _case(
        "jira.list_status_categories",
        {},
        [{"key": "done"}],
        "GET",
        f"{PLATFORM}/statuscategory",
        None,
        None,
        {"status_categories": [{"key": "done"}]},
    ),
    _case(
        "jira.get_status_category",
        {"status_category_id_or_key": "done"},
        {"key": "done"},
        "GET",
        f"{PLATFORM}/statuscategory/done",
        None,
        None,
        {"status_category": {"key": "done"}},
    ),
    _case(
        "jira.search_fields",
        {"types": ["custom"], "query": "points"},
        PAGE,
        "GET",
        f"{PLATFORM}/field/search",
        {"type": ["custom"], "query": "points"},
        None,
        {"fields": [{"id": "1"}]},
    ),
    # ---- Users and groups ----
    _case(
        "jira.get_user",
        {"account_id": "u1", "expand": ["groups"]},
        {"accountId": "u1"},
        "GET",
        f"{PLATFORM}/user",
        {"accountId": "u1", "expand": "groups"},
        None,
        {"user": {"accountId": "u1"}},
    ),
    _case(
        "jira.bulk_get_users",
        {"account_ids": ["u1", "u2"]},
        PAGE,
        "GET",
        f"{PLATFORM}/user/bulk",
        {"accountId": ["u1", "u2"], "maxResults": "10"},
        None,
        {"users": [{"id": "1"}]},
    ),
    _case(
        "jira.list_users",
        {"max_results": 500},
        [{"accountId": "u1"}],
        "GET",
        f"{PLATFORM}/users/search",
        {"maxResults": "500"},
        None,
        {"users": [{"accountId": "u1"}]},
    ),
    _case(
        "jira.find_assignable_users",
        {"project": "PROJ", "query": "ann"},
        [{"accountId": "u1"}],
        "GET",
        f"{PLATFORM}/user/assignable/search",
        {"project": "PROJ", "query": "ann"},
        None,
        {"users": [{"accountId": "u1"}]},
    ),
    _case(
        "jira.find_bulk_assignable_users",
        {"project_keys": ["A", "B"]},
        [{"accountId": "u1"}],
        "GET",
        f"{PLATFORM}/user/assignable/multiProjectSearch",
        {"projectKeys": "A,B"},
        None,
        {"users": [{"accountId": "u1"}]},
    ),
    _case(
        "jira.find_users_for_picker",
        {"query": "ann", "exclude_account_ids": ["u2"]},
        {"users": [{"accountId": "u1"}], "total": 1, "header": "Showing 1"},
        "GET",
        f"{PLATFORM}/user/picker",
        {"query": "ann", "excludeAccountIds": ["u2"]},
        None,
        {"users": [{"accountId": "u1"}], "total": 1},
    ),
    _case(
        "jira.find_users_by_query",
        {"query": "is assignee of PROJ"},
        PAGE,
        "GET",
        f"{PLATFORM}/user/search/query",
        {"query": "is assignee of PROJ"},
        None,
        {"users": [{"id": "1"}]},
    ),
    _case(
        "jira.find_users_with_permissions",
        {"permissions": ["EDIT_ISSUES"], "project_key": "PROJ"},
        [{"accountId": "u1"}],
        "GET",
        f"{PLATFORM}/user/permission/search",
        {"permissions": "EDIT_ISSUES", "projectKey": "PROJ"},
        None,
        {"users": [{"accountId": "u1"}]},
    ),
    _case(
        "jira.find_users_with_browse_permission",
        {"issue_key": "PROJ-1"},
        [{"accountId": "u1"}],
        "GET",
        f"{PLATFORM}/user/viewissue/search",
        {"issueKey": "PROJ-1"},
        None,
        {"users": [{"accountId": "u1"}]},
    ),
    _case(
        "jira.find_users_and_groups",
        {"query": "dev"},
        {
            "users": {"users": [{"accountId": "u1"}]},
            "groups": {"groups": [{"name": "g"}]},
        },
        "GET",
        f"{PLATFORM}/groupuserpicker",
        {"query": "dev"},
        None,
        {"users": [{"accountId": "u1"}], "groups": [{"name": "g"}]},
    ),
    _case(
        "jira.list_user_groups",
        {"account_id": "u1"},
        [{"name": "devs"}],
        "GET",
        f"{PLATFORM}/user/groups",
        {"accountId": "u1"},
        None,
        {"groups": [{"name": "devs"}]},
    ),
    _case(
        "jira.get_user_default_columns",
        {"account_id": "u1"},
        [{"value": "summary"}],
        "GET",
        f"{PLATFORM}/user/columns",
        {"accountId": "u1"},
        None,
        {"columns": [{"value": "summary"}]},
    ),
    _case(
        "jira.list_user_property_keys",
        {"account_id": "u1"},
        {"keys": [{"key": "pref"}]},
        "GET",
        f"{PLATFORM}/user/properties",
        {"accountId": "u1"},
        None,
        {"keys": ["pref"]},
    ),
    _case(
        "jira.get_user_property",
        {"account_id": "u1", "property_key": "pref"},
        {"key": "pref", "value": True},
        "GET",
        f"{PLATFORM}/user/properties/pref",
        {"accountId": "u1"},
        None,
        {"value": True},
    ),
    _case(
        "jira.set_user_property",
        {"account_id": "u1", "property_key": "pref", "value": True},
        None,
        "PUT",
        f"{PLATFORM}/user/properties/pref",
        {"accountId": "u1"},
        True,
        {"key": "pref", "value": True},
    ),
    _case(
        "jira.delete_user_property",
        {"account_id": "u1", "property_key": "pref"},
        None,
        "DELETE",
        f"{PLATFORM}/user/properties/pref",
        {"accountId": "u1"},
        None,
        {"deleted_key": "pref"},
    ),
    _case(
        "jira.find_groups",
        {"query": "dev"},
        {"groups": [{"groupId": "g1"}], "total": 1},
        "GET",
        f"{PLATFORM}/groups/picker",
        {"query": "dev"},
        None,
        {"groups": [{"groupId": "g1"}], "total": 1},
    ),
    _case(
        "jira.bulk_get_groups",
        {"group_ids": ["g1"]},
        PAGE,
        "GET",
        f"{PLATFORM}/group/bulk",
        {"groupId": ["g1"]},
        None,
        {"groups": [{"id": "1"}]},
    ),
    _case(
        "jira.list_group_members",
        {"group_id": "g1", "include_inactive_users": True},
        PAGE,
        "GET",
        f"{PLATFORM}/group/member",
        {"groupId": "g1", "includeInactiveUsers": "true"},
        None,
        {"members": [{"id": "1"}]},
    ),
    _case(
        "jira.create_group",
        {"name": "devs"},
        {"groupId": "g2", "name": "devs"},
        "POST",
        f"{PLATFORM}/group",
        None,
        {"name": "devs"},
        {"group": {"groupId": "g2", "name": "devs"}},
    ),
    _case(
        "jira.delete_group",
        {"group_id": "g2", "swap_group_id": "g1"},
        None,
        "DELETE",
        f"{PLATFORM}/group",
        {"groupId": "g2", "swapGroupId": "g1"},
        None,
        {"deleted_group_id": "g2"},
    ),
    _case(
        "jira.add_user_to_group",
        {"group_id": "g1", "account_id": "u1"},
        {"groupId": "g1"},
        "POST",
        f"{PLATFORM}/group/user",
        {"groupId": "g1"},
        {"accountId": "u1"},
        {"group": {"groupId": "g1"}},
    ),
    _case(
        "jira.remove_user_from_group",
        {"group_id": "g1", "account_id": "u1"},
        None,
        "DELETE",
        f"{PLATFORM}/group/user",
        {"groupId": "g1", "accountId": "u1"},
        None,
        {"removed_account_id": "u1"},
    ),
    # ---- My preferences, audit and application roles ----
    _case(
        "jira.get_my_preference",
        {"key": "user.notify"},
        "true",
        "GET",
        f"{PLATFORM}/mypreferences",
        {"key": "user.notify"},
        None,
        {"key": "user.notify", "value": "true"},
    ),
    _case(
        "jira.set_my_preference",
        {"key": "user.notify", "value": "false"},
        None,
        "PUT",
        f"{PLATFORM}/mypreferences",
        {"key": "user.notify"},
        "false",
        {"value": "false"},
    ),
    _case(
        "jira.delete_my_preference",
        {"key": "user.notify"},
        None,
        "DELETE",
        f"{PLATFORM}/mypreferences",
        {"key": "user.notify"},
        None,
        {"deleted_key": "user.notify"},
    ),
    _case(
        "jira.get_my_locale",
        {},
        {"locale": "en_US"},
        "GET",
        f"{PLATFORM}/mypreferences/locale",
        None,
        None,
        {"locale": "en_US"},
    ),
    _case(
        "jira.list_audit_records",
        {"filter": "project", "limit": 10},
        {"records": [{"id": 1}], "offset": 0, "limit": 10, "total": 1},
        "GET",
        f"{PLATFORM}/auditing/record",
        {"filter": "project", "limit": "10", "offset": "0"},
        None,
        {"records": [{"id": 1}], "total": 1},
    ),
    _case(
        "jira.list_application_roles",
        {},
        [{"key": "jira-software"}],
        "GET",
        f"{PLATFORM}/applicationrole",
        None,
        None,
        {"application_roles": [{"key": "jira-software"}]},
    ),
    _case(
        "jira.get_application_role",
        {"key": "jira-software"},
        {"key": "jira-software"},
        "GET",
        f"{PLATFORM}/applicationrole/jira-software",
        None,
        None,
        {"application_role": {"key": "jira-software"}},
    ),
    # ---- Filters ----
    _case(
        "jira.search_filters",
        {"filter_name": "bugs", "expand": ["jql"]},
        PAGE,
        "GET",
        f"{PLATFORM}/filter/search",
        {"filterName": "bugs", "expand": "jql"},
        None,
        {"filters": [{"id": "1"}]},
    ),
    _case(
        "jira.get_filter",
        {"filter_id": "10000"},
        {"id": "10000"},
        "GET",
        f"{PLATFORM}/filter/10000",
        None,
        None,
        {"filter": {"id": "10000"}},
    ),
    _case(
        "jira.list_favourite_filters",
        {},
        [{"id": "10000"}],
        "GET",
        f"{PLATFORM}/filter/favourite",
        None,
        None,
        {"filters": [{"id": "10000"}]},
    ),
    _case(
        "jira.list_my_filters",
        {"include_favourites": True},
        [{"id": "10000"}],
        "GET",
        f"{PLATFORM}/filter/my",
        {"includeFavourites": "true"},
        None,
        {"filters": [{"id": "10000"}]},
    ),
    _case(
        "jira.create_filter",
        {
            "name": "Bugs",
            "jql": "type = Bug",
            "share_permissions": [{"type": "project", "project_id": "10000"}],
        },
        {"id": "10001"},
        "POST",
        f"{PLATFORM}/filter",
        None,
        {
            "name": "Bugs",
            "jql": "type = Bug",
            "sharePermissions": [{"type": "project", "project": {"id": "10000"}}],
        },
        {"filter": {"id": "10001"}},
    ),
    _case(
        "jira.update_filter",
        {"filter_id": "10001", "name": "Bugs", "jql": "type = Bug AND status = Open"},
        {"id": "10001"},
        "PUT",
        f"{PLATFORM}/filter/10001",
        None,
        {"name": "Bugs", "jql": "type = Bug AND status = Open"},
        {"filter": {"id": "10001"}},
    ),
    _case(
        "jira.delete_filter",
        {"filter_id": "10001"},
        None,
        "DELETE",
        f"{PLATFORM}/filter/10001",
        None,
        None,
        {"deleted_filter_id": "10001"},
    ),
    _case(
        "jira.add_filter_favourite",
        {"filter_id": "10001"},
        {"id": "10001", "favourite": True},
        "PUT",
        f"{PLATFORM}/filter/10001/favourite",
        None,
        None,
        {"filter": {"id": "10001", "favourite": True}},
    ),
    _case(
        "jira.remove_filter_favourite",
        {"filter_id": "10001"},
        {"id": "10001", "favourite": False},
        "DELETE",
        f"{PLATFORM}/filter/10001/favourite",
        None,
        None,
        {"filter": {"id": "10001", "favourite": False}},
    ),
    _case(
        "jira.get_filter_columns",
        {"filter_id": "10001"},
        [{"value": "summary"}],
        "GET",
        f"{PLATFORM}/filter/10001/columns",
        None,
        None,
        {"columns": [{"value": "summary"}]},
    ),
    _case(
        "jira.set_filter_columns",
        {"filter_id": "10001", "columns": ["summary", "status"]},
        None,
        "PUT",
        f"{PLATFORM}/filter/10001/columns",
        None,
        {"columns": ["summary", "status"]},
        {"columns": ["summary", "status"]},
    ),
    _case(
        "jira.reset_filter_columns",
        {"filter_id": "10001"},
        None,
        "DELETE",
        f"{PLATFORM}/filter/10001/columns",
        None,
        None,
        {"reset": True},
    ),
    _case(
        "jira.change_filter_owner",
        {"filter_id": "10001", "account_id": "u2"},
        None,
        "PUT",
        f"{PLATFORM}/filter/10001/owner",
        None,
        {"accountId": "u2"},
        {"owner_account_id": "u2"},
    ),
    _case(
        "jira.list_filter_share_permissions",
        {"filter_id": "10001"},
        [{"id": 1, "type": "global"}],
        "GET",
        f"{PLATFORM}/filter/10001/permission",
        None,
        None,
        {"permissions": [{"id": 1, "type": "global"}]},
    ),
    _case(
        "jira.get_filter_share_permission",
        {"filter_id": "10001", "permission_id": "1"},
        {"id": 1},
        "GET",
        f"{PLATFORM}/filter/10001/permission/1",
        None,
        None,
        {"permission": {"id": 1}},
    ),
    _case(
        "jira.add_filter_share_permission",
        {"filter_id": "10001", "type": "group", "group_id": "g1"},
        [{"id": 2, "type": "group"}],
        "POST",
        f"{PLATFORM}/filter/10001/permission",
        None,
        {"type": "group", "groupId": "g1"},
        {"permissions": [{"id": 2, "type": "group"}]},
    ),
    _case(
        "jira.delete_filter_share_permission",
        {"filter_id": "10001", "permission_id": "2"},
        None,
        "DELETE",
        f"{PLATFORM}/filter/10001/permission/2",
        None,
        None,
        {"deleted_permission_id": "2"},
    ),
    _case(
        "jira.get_default_share_scope",
        {},
        {"scope": "PRIVATE"},
        "GET",
        f"{PLATFORM}/filter/defaultShareScope",
        None,
        None,
        {"scope": "PRIVATE"},
    ),
    _case(
        "jira.set_default_share_scope",
        {"scope": "GLOBAL"},
        {"scope": "GLOBAL"},
        "PUT",
        f"{PLATFORM}/filter/defaultShareScope",
        None,
        {"scope": "GLOBAL"},
        {"scope": "GLOBAL"},
    ),
    # ---- Dashboards ----
    _case(
        "jira.list_dashboards",
        {"filter": "my"},
        {"dashboards": [{"id": "1"}], "startAt": 0, "maxResults": 20, "total": 1},
        "GET",
        f"{PLATFORM}/dashboard",
        {"filter": "my", "maxResults": "20"},
        None,
        {"dashboards": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.search_dashboards",
        {"dashboard_name": "team"},
        PAGE,
        "GET",
        f"{PLATFORM}/dashboard/search",
        {"dashboardName": "team"},
        None,
        {"dashboards": [{"id": "1"}]},
    ),
    _case(
        "jira.get_dashboard",
        {"dashboard_id": "10000"},
        {"id": "10000"},
        "GET",
        f"{PLATFORM}/dashboard/10000",
        None,
        None,
        {"dashboard": {"id": "10000"}},
    ),
    _case(
        "jira.create_dashboard",
        {"name": "Team", "share_permissions": [{"type": "authenticated"}]},
        {"id": "10001"},
        "POST",
        f"{PLATFORM}/dashboard",
        None,
        {
            "name": "Team",
            "sharePermissions": [{"type": "authenticated"}],
            "editPermissions": [],
        },
        {"dashboard": {"id": "10001"}},
    ),
    _case(
        "jira.update_dashboard",
        {
            "dashboard_id": "10001",
            "name": "Team 2",
            "share_permissions": [],
            "edit_permissions": [],
            "extend_admin_permissions": True,
        },
        {"id": "10001"},
        "PUT",
        f"{PLATFORM}/dashboard/10001",
        {"extendAdminPermissions": "true"},
        {"name": "Team 2", "sharePermissions": [], "editPermissions": []},
        {"dashboard": {"id": "10001"}},
    ),
    _case(
        "jira.copy_dashboard",
        {"dashboard_id": "10001", "name": "Copy"},
        {"id": "10002"},
        "POST",
        f"{PLATFORM}/dashboard/10001/copy",
        None,
        {"name": "Copy", "sharePermissions": [], "editPermissions": []},
        {"dashboard": {"id": "10002"}},
    ),
    _case(
        "jira.delete_dashboard",
        {"dashboard_id": "10002"},
        None,
        "DELETE",
        f"{PLATFORM}/dashboard/10002",
        None,
        None,
        {"deleted_dashboard_id": "10002"},
    ),
    _case(
        "jira.list_available_gadgets",
        {},
        {"gadgets": [{"moduleKey": "m"}]},
        "GET",
        f"{PLATFORM}/dashboard/gadgets",
        None,
        None,
        {"gadgets": [{"moduleKey": "m"}]},
    ),
    _case(
        "jira.list_dashboard_gadgets",
        {"dashboard_id": "10000", "gadget_ids": [1]},
        {"gadgets": [{"id": 1}]},
        "GET",
        f"{PLATFORM}/dashboard/10000/gadget",
        {"gadgetId": ["1"]},
        None,
        {"gadgets": [{"id": 1}]},
    ),
    _case(
        "jira.add_dashboard_gadget",
        {"dashboard_id": "10000", "module_key": "m", "color": "blue", "column": 1},
        {"id": 5},
        "POST",
        f"{PLATFORM}/dashboard/10000/gadget",
        None,
        {"moduleKey": "m", "color": "blue", "position": {"column": 1, "row": 0}},
        {"gadget": {"id": 5}},
    ),
    _case(
        "jira.update_dashboard_gadget",
        {"dashboard_id": "10000", "gadget_id": "5", "title": "Bugs"},
        None,
        "PUT",
        f"{PLATFORM}/dashboard/10000/gadget/5",
        None,
        {"title": "Bugs"},
        {"updated": True},
    ),
    _case(
        "jira.remove_dashboard_gadget",
        {"dashboard_id": "10000", "gadget_id": "5"},
        None,
        "DELETE",
        f"{PLATFORM}/dashboard/10000/gadget/5",
        None,
        None,
        {"removed_gadget_id": "5"},
    ),
    _case(
        "jira.list_dashboard_item_property_keys",
        {"dashboard_id": "10000", "item_id": "5"},
        {"keys": [{"key": "cfg"}]},
        "GET",
        f"{PLATFORM}/dashboard/10000/items/5/properties",
        None,
        None,
        {"keys": ["cfg"]},
    ),
    _case(
        "jira.get_dashboard_item_property",
        {"dashboard_id": "10000", "item_id": "5", "property_key": "cfg"},
        {"key": "cfg", "value": {}},
        "GET",
        f"{PLATFORM}/dashboard/10000/items/5/properties/cfg",
        None,
        None,
        {"key": "cfg"},
    ),
    _case(
        "jira.set_dashboard_item_property",
        {"dashboard_id": "10000", "item_id": "5", "property_key": "cfg", "value": {}},
        None,
        "PUT",
        f"{PLATFORM}/dashboard/10000/items/5/properties/cfg",
        None,
        {},
        {"key": "cfg"},
    ),
    _case(
        "jira.delete_dashboard_item_property",
        {"dashboard_id": "10000", "item_id": "5", "property_key": "cfg"},
        None,
        "DELETE",
        f"{PLATFORM}/dashboard/10000/items/5/properties/cfg",
        None,
        None,
        {"deleted_key": "cfg"},
    ),
    # ---- Agile: boards ----
    _case(
        "jira.list_boards",
        {"type": "scrum", "project_id_or_key": "PROJ"},
        {"values": [{"id": 84}], "startAt": 0, "maxResults": 1, "isLast": False},
        "GET",
        f"{AGILE}/board",
        {"type": "scrum", "projectKeyOrId": "PROJ"},
        None,
        {"boards": [{"id": 84}], "next_start_at": 1},
    ),
    _case(
        "jira.get_board",
        {"board_id": 84},
        {"id": 84},
        "GET",
        f"{AGILE}/board/84",
        None,
        None,
        {"board": {"id": 84}},
    ),
    _case(
        "jira.create_board",
        {
            "name": "Team",
            "type": "kanban",
            "filter_id": 10040,
            "location_project_id_or_key": "PROJ",
        },
        {"id": 85},
        "POST",
        f"{AGILE}/board",
        None,
        {
            "name": "Team",
            "type": "kanban",
            "filterId": 10040,
            "location": {"type": "project", "projectKeyOrId": "PROJ"},
        },
        {"board": {"id": 85}},
    ),
    _case(
        "jira.delete_board",
        {"board_id": 85},
        None,
        "DELETE",
        f"{AGILE}/board/85",
        None,
        None,
        {"deleted_board_id": 85},
    ),
    _case(
        "jira.get_board_by_filter",
        {"filter_id": "10040"},
        PAGE,
        "GET",
        f"{AGILE}/board/filter/10040",
        None,
        None,
        {"boards": [{"id": "1"}]},
    ),
    _case(
        "jira.get_board_configuration",
        {"board_id": 84},
        {"columnConfig": {"columns": []}},
        "GET",
        f"{AGILE}/board/84/configuration",
        None,
        None,
        {"configuration": {"columnConfig": {"columns": []}}},
    ),
    _case(
        "jira.list_board_issues",
        {"board_id": 84, "jql": "status = Open", "fields": ["summary"]},
        ISSUE_PAGE,
        "GET",
        f"{SOFTWARE}/board/84/issue",
        {"jql": "status = Open", "fields": ["summary"], "maxResults": "50"},
        None,
        {"next_page_token": "n2", "is_last": False},
    ),
    _case(
        "jira.list_backlog_issues",
        {"board_id": 84, "next_page_token": "n2"},
        ISSUE_PAGE,
        "GET",
        f"{SOFTWARE}/board/84/backlog",
        {"nextPageToken": "n2"},
        None,
        {"next_page_token": "n2"},
    ),
    _case(
        "jira.count_board_issues",
        {"board_id": 84, "backlog": True, "jql": "type = Bug"},
        {"count": 12},
        "GET",
        f"{SOFTWARE}/board/84/backlog/approximate-count",
        {"jql": "type = Bug"},
        None,
        {"count": 12},
    ),
    _case(
        "jira.move_issues_to_board",
        {"board_id": 84, "issues": ["PROJ-1"], "rank_before_issue": "PROJ-2"},
        None,
        "POST",
        f"{AGILE}/board/84/issue",
        None,
        {"issues": ["PROJ-1"], "rankBeforeIssue": "PROJ-2"},
        {"moved_issues": ["PROJ-1"]},
    ),
    _case(
        "jira.move_issues_to_backlog",
        {"issues": ["PROJ-1"]},
        None,
        "POST",
        f"{AGILE}/backlog/issue",
        None,
        {"issues": ["PROJ-1"]},
        {"moved_issues": ["PROJ-1"]},
    ),
    _case(
        "jira.list_board_epics",
        {"board_id": 84, "done": False},
        PAGE,
        "GET",
        f"{AGILE}/board/84/epic",
        {"done": "false"},
        None,
        {"epics": [{"id": "1"}]},
    ),
    _case(
        "jira.list_board_issues_without_epic",
        {"board_id": 84},
        ISSUE_PAGE,
        "GET",
        f"{SOFTWARE}/board/84/epic/none/issue",
        None,
        None,
        {"next_page_token": "n2"},
    ),
    _case(
        "jira.list_board_epic_issues",
        {"board_id": 84, "epic_id": "37"},
        ISSUE_PAGE,
        "GET",
        f"{SOFTWARE}/board/84/epic/37/issue",
        None,
        None,
        {"next_page_token": "n2"},
    ),
    _case(
        "jira.list_board_sprints",
        {"board_id": 84, "state": ["active", "future"]},
        PAGE,
        "GET",
        f"{AGILE}/board/84/sprint",
        {"state": "active,future"},
        None,
        {"sprints": [{"id": "1"}]},
    ),
    _case(
        "jira.list_board_sprint_issues",
        {"board_id": 84, "sprint_id": 37},
        ISSUE_PAGE,
        "GET",
        f"{SOFTWARE}/board/84/sprint/37/issue",
        None,
        None,
        {"next_page_token": "n2"},
    ),
    _case(
        "jira.list_board_versions",
        {"board_id": 84, "released": True},
        PAGE,
        "GET",
        f"{AGILE}/board/84/version",
        {"released": "true"},
        None,
        {"versions": [{"id": "1"}]},
    ),
    _case(
        "jira.list_board_projects",
        {"board_id": 84},
        PAGE,
        "GET",
        f"{AGILE}/board/84/project",
        None,
        None,
        {"projects": [{"id": "1"}]},
    ),
    _case(
        "jira.list_board_features",
        {"board_id": 84},
        {"features": [{"boardFeature": "ESTIMATION"}]},
        "GET",
        f"{AGILE}/board/84/features",
        None,
        None,
        {"features": [{"boardFeature": "ESTIMATION"}]},
    ),
    _case(
        "jira.toggle_board_feature",
        {"board_id": 84, "feature": "ESTIMATION", "enabling": False},
        {"features": [{"boardFeature": "ESTIMATION", "state": "DISABLED"}]},
        "PUT",
        f"{AGILE}/board/84/features",
        None,
        {"boardId": 84, "feature": "ESTIMATION", "enabling": False},
        {"features": [{"boardFeature": "ESTIMATION", "state": "DISABLED"}]},
    ),
    _case(
        "jira.list_board_quick_filters",
        {"board_id": 84},
        PAGE,
        "GET",
        f"{AGILE}/board/84/quickfilter",
        None,
        None,
        {"quick_filters": [{"id": "1"}]},
    ),
    _case(
        "jira.get_board_quick_filter",
        {"board_id": 84, "quick_filter_id": 1},
        {"id": 1, "jql": "assignee = currentUser()"},
        "GET",
        f"{AGILE}/board/84/quickfilter/1",
        None,
        None,
        {"quick_filter": {"id": 1, "jql": "assignee = currentUser()"}},
    ),
    _case(
        "jira.list_board_reports",
        {"board_id": 84},
        {"reports": [{"name": "Burndown"}]},
        "GET",
        f"{AGILE}/board/84/reports",
        None,
        None,
        {"reports": [{"name": "Burndown"}]},
    ),
    _case(
        "jira.list_board_property_keys",
        {"board_id": 84},
        {"keys": [{"key": "b"}]},
        "GET",
        f"{AGILE}/board/84/properties",
        None,
        None,
        {"keys": ["b"]},
    ),
    _case(
        "jira.get_board_property",
        {"board_id": 84, "property_key": "b"},
        {"key": "b", "value": 1},
        "GET",
        f"{AGILE}/board/84/properties/b",
        None,
        None,
        {"value": 1},
    ),
    _case(
        "jira.set_board_property",
        {"board_id": 84, "property_key": "b", "value": 2},
        None,
        "PUT",
        f"{AGILE}/board/84/properties/b",
        None,
        2,
        {"value": 2},
    ),
    _case(
        "jira.delete_board_property",
        {"board_id": 84, "property_key": "b"},
        None,
        "DELETE",
        f"{AGILE}/board/84/properties/b",
        None,
        None,
        {"deleted_key": "b"},
    ),
    # ---- Agile: sprints ----
    _case(
        "jira.get_sprint",
        {"sprint_id": 37},
        {"id": 37, "state": "active"},
        "GET",
        f"{AGILE}/sprint/37",
        None,
        None,
        {"sprint": {"id": 37, "state": "active"}},
    ),
    _case(
        "jira.create_sprint",
        {"name": "Sprint 1", "board_id": 84, "goal": "Ship"},
        {"id": 38},
        "POST",
        f"{AGILE}/sprint",
        None,
        {"name": "Sprint 1", "originBoardId": 84, "goal": "Ship"},
        {"sprint": {"id": 38}},
    ),
    _case(
        "jira.update_sprint",
        {"sprint_id": 38, "state": "active", "end_date": "2026-11-11T00:00:00Z"},
        {"id": 38, "state": "active"},
        "POST",
        f"{AGILE}/sprint/38",
        None,
        {"state": "active", "endDate": "2026-11-11T00:00:00Z"},
        {"sprint": {"id": 38, "state": "active"}},
    ),
    _case(
        "jira.delete_sprint",
        {"sprint_id": 38},
        None,
        "DELETE",
        f"{AGILE}/sprint/38",
        None,
        None,
        {"deleted_sprint_id": 38},
    ),
    _case(
        "jira.list_sprint_issues",
        {"sprint_id": 37, "max_results": 20},
        ISSUE_PAGE,
        "GET",
        f"{SOFTWARE}/sprint/37/issue",
        {"maxResults": "20"},
        None,
        {"next_page_token": "n2"},
    ),
    _case(
        "jira.move_issues_to_sprint",
        {"sprint_id": 37, "issues": ["PROJ-1", "PROJ-2"]},
        None,
        "POST",
        f"{AGILE}/sprint/37/issue",
        None,
        {"issues": ["PROJ-1", "PROJ-2"]},
        {"moved_issues": ["PROJ-1", "PROJ-2"]},
    ),
    _case(
        "jira.swap_sprint",
        {"sprint_id": 37, "sprint_to_swap_with": "38"},
        None,
        "POST",
        f"{AGILE}/sprint/37/swap",
        None,
        {"sprintToSwapWith": 38},
        {"swapped_with": "38"},
    ),
    _case(
        "jira.list_sprint_property_keys",
        {"sprint_id": 37},
        {"keys": [{"key": "s"}]},
        "GET",
        f"{AGILE}/sprint/37/properties",
        None,
        None,
        {"keys": ["s"]},
    ),
    _case(
        "jira.get_sprint_property",
        {"sprint_id": 37, "property_key": "s"},
        {"key": "s", "value": "x"},
        "GET",
        f"{AGILE}/sprint/37/properties/s",
        None,
        None,
        {"value": "x"},
    ),
    _case(
        "jira.set_sprint_property",
        {"sprint_id": 37, "property_key": "s", "value": "y"},
        None,
        "PUT",
        f"{AGILE}/sprint/37/properties/s",
        None,
        "y",
        {"value": "y"},
    ),
    _case(
        "jira.delete_sprint_property",
        {"sprint_id": 37, "property_key": "s"},
        None,
        "DELETE",
        f"{AGILE}/sprint/37/properties/s",
        None,
        None,
        {"deleted_key": "s"},
    ),
    # ---- Agile: epics, ranking and estimation ----
    _case(
        "jira.get_epic",
        {"epic_id_or_key": "PROJ-5"},
        {"id": 5, "name": "Epic"},
        "GET",
        f"{AGILE}/epic/PROJ-5",
        None,
        None,
        {"epic": {"id": 5, "name": "Epic"}},
    ),
    _case(
        "jira.update_epic",
        {"epic_id_or_key": "PROJ-5", "done": True, "color": "color_4"},
        {"id": 5, "done": True},
        "POST",
        f"{AGILE}/epic/PROJ-5",
        None,
        {"done": True, "color": {"key": "color_4"}},
        {"epic": {"id": 5, "done": True}},
    ),
    _case(
        "jira.list_epic_issues",
        {"epic_id_or_key": "PROJ-5"},
        ISSUE_PAGE,
        "GET",
        f"{SOFTWARE}/epic/PROJ-5/issue",
        None,
        None,
        {"next_page_token": "n2"},
    ),
    _case(
        "jira.list_issues_without_epic",
        {"jql": "project = PROJ"},
        ISSUE_PAGE,
        "GET",
        f"{SOFTWARE}/epic/none/issue",
        {"jql": "project = PROJ"},
        None,
        {"next_page_token": "n2"},
    ),
    _case(
        "jira.move_issues_to_epic",
        {"epic_id_or_key": "PROJ-5", "issues": ["PROJ-1"]},
        None,
        "POST",
        f"{AGILE}/epic/PROJ-5/issue",
        None,
        {"issues": ["PROJ-1"]},
        {"moved_issues": ["PROJ-1"]},
    ),
    _case(
        "jira.remove_issues_from_epic",
        {"issues": ["PROJ-1"]},
        None,
        "POST",
        f"{AGILE}/epic/none/issue",
        None,
        {"issues": ["PROJ-1"]},
        {"removed_issues": ["PROJ-1"]},
    ),
    _case(
        "jira.rank_epic",
        {"epic_id_or_key": "PROJ-5", "rank_after_epic": "PROJ-6"},
        None,
        "PUT",
        f"{AGILE}/epic/PROJ-5/rank",
        None,
        {"rankAfterEpic": "PROJ-6"},
        {"ranked_epic": "PROJ-5"},
    ),
    _case(
        "jira.rank_issues",
        {"issues": ["PROJ-1"], "rank_after_issue": "PROJ-3"},
        None,
        "PUT",
        f"{AGILE}/issue/rank",
        None,
        {"issues": ["PROJ-1"], "rankAfterIssue": "PROJ-3"},
        {"ranked_issues": ["PROJ-1"]},
    ),
    _case(
        "jira.get_agile_issue",
        {"issue_id_or_key": "PROJ-1", "fields": ["sprint"]},
        {"key": "PROJ-1", "fields": {"priority": {"name": "Highest"}}},
        "GET",
        f"{AGILE}/issue/PROJ-1",
        {"fields": ["sprint"]},
        None,
        {
            "issue": {
                "key": "PROJ-1",
                "fields": {"priority": {"name": "Highest"}},
                "priority_label": "urgent",
            }
        },
    ),
    _case(
        "jira.get_issue_estimation",
        {"issue_id_or_key": "PROJ-1", "board_id": 84},
        {"fieldId": "customfield_10016", "value": 5},
        "GET",
        f"{AGILE}/issue/PROJ-1/estimation",
        {"boardId": "84"},
        None,
        {"field_id": "customfield_10016", "value": 5},
    ),
    _case(
        "jira.set_issue_estimation",
        {"issue_id_or_key": "PROJ-1", "board_id": 84, "value": 8},
        {"fieldId": "customfield_10016", "value": "8"},
        "PUT",
        f"{AGILE}/issue/PROJ-1/estimation",
        {"boardId": "84"},
        {"value": "8"},
        {"field_id": "customfield_10016", "value": "8"},
    ),
    _case(
        "jira.create_custom_field",
        {
            "name": "name-1",
            "type": "type-2",
            "description": "description-3",
            "searcher_key": "searcher_key-4",
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/field",
        None,
        {
            "name": "name-1",
            "type": "type-2",
            "description": "description-3",
            "searcherKey": "searcher_key-4",
        },
        {"field": {"id": "1"}},
    ),
    _case(
        "jira.update_custom_field",
        {
            "field_id": "field_id-1",
            "name": "name-2",
            "description": "description-3",
            "searcher_key": "searcher_key-4",
        },
        None,
        "PUT",
        f"{PLATFORM}/field/field_id-1",
        None,
        {
            "name": "name-2",
            "description": "description-3",
            "searcherKey": "searcher_key-4",
        },
        {"updated_field_id": "field_id-1"},
    ),
    _case(
        "jira.delete_custom_field",
        {"field_id": "field_id-1"},
        None,
        "DELETE",
        f"{PLATFORM}/field/field_id-1",
        None,
        None,
        {"deleted_field_id": "field_id-1"},
    ),
    _case(
        "jira.trash_custom_field",
        {"field_id": "field_id-1"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/field/field_id-1/trash",
        None,
        None,
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.restore_custom_field",
        {"field_id": "field_id-1"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/field/field_id-1/restore",
        None,
        None,
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.list_field_project_associations",
        {"field_id": "field_id-1"},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/field/field_id-1/association/project",
        {"maxResults": "50"},
        None,
        {"associations": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.list_project_fields",
        {"project_ids": [11], "work_type_ids": [12], "field_ids": ["field_ids-3"]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/projects/fields",
        {
            "projectId": ["11"],
            "workTypeId": ["12"],
            "fieldId": ["field_ids-3"],
            "maxResults": "50",
        },
        None,
        {"fields": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.create_field_associations",
        {"fields": [{"k": "v1"}], "association_contexts": [{"k": "v2"}]},
        None,
        "PUT",
        f"{PLATFORM}/field/association",
        None,
        {"fields": [{"k": "v1"}], "associationContexts": [{"k": "v2"}]},
        {"associated_fields": [{"k": "v1"}]},
    ),
    _case(
        "jira.remove_field_associations",
        {"fields": [{"k": "v1"}], "association_contexts": [{"k": "v2"}]},
        None,
        "DELETE",
        f"{PLATFORM}/field/association",
        None,
        {"fields": [{"k": "v1"}], "associationContexts": [{"k": "v2"}]},
        {"removed_fields": [{"k": "v1"}]},
    ),
    _case(
        "jira.list_custom_field_contexts",
        {
            "field_id": "field_id-1",
            "is_any_issue_type": True,
            "is_global_context": True,
            "context_ids": [14],
        },
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/field/field_id-1/context",
        {
            "isAnyIssueType": "true",
            "isGlobalContext": "true",
            "contextId": ["14"],
            "maxResults": "50",
        },
        None,
        {"contexts": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.create_custom_field_context",
        {
            "field_id": "field_id-1",
            "name": "name-2",
            "description": "description-3",
            "project_ids": ["project_ids-4"],
            "issue_type_ids": ["issue_type_ids-5"],
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/field/field_id-1/context",
        None,
        {
            "name": "name-2",
            "description": "description-3",
            "projectIds": ["project_ids-4"],
            "issueTypeIds": ["issue_type_ids-5"],
        },
        {"context": {"id": "1"}},
    ),
    _case(
        "jira.update_custom_field_context",
        {
            "field_id": "field_id-1",
            "context_id": 10002,
            "name": "name-3",
            "description": "description-4",
        },
        None,
        "PUT",
        f"{PLATFORM}/field/field_id-1/context/10002",
        None,
        {"name": "name-3", "description": "description-4"},
        {"updated_context_id": 10002},
    ),
    _case(
        "jira.delete_custom_field_context",
        {"field_id": "field_id-1", "context_id": 10002},
        None,
        "DELETE",
        f"{PLATFORM}/field/field_id-1/context/10002",
        None,
        None,
        {"deleted_context_id": 10002},
    ),
    _case(
        "jira.list_custom_field_context_defaults",
        {"field_id": "field_id-1", "context_ids": [12]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/field/field_id-1/context/defaultValues",
        {"contextId": ["12"], "maxResults": "50"},
        None,
        {"default_values": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.set_custom_field_context_defaults",
        {"field_id": "field_id-1", "default_values": [{"k": "v2"}]},
        None,
        "PUT",
        f"{PLATFORM}/field/field_id-1/context/defaultValues",
        None,
        {"defaultValues": [{"k": "v2"}]},
        {"updated_field_id": "field_id-1"},
    ),
    _case(
        "jira.list_custom_field_context_issue_types",
        {"field_id": "field_id-1", "context_ids": [12]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/field/field_id-1/context/issuetypemapping",
        {"contextId": ["12"], "maxResults": "50"},
        None,
        {"mappings": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.list_custom_field_context_projects",
        {"field_id": "field_id-1", "context_ids": [12]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/field/field_id-1/context/projectmapping",
        {"contextId": ["12"], "maxResults": "50"},
        None,
        {"mappings": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.find_custom_field_contexts_for_projects",
        {"field_id": "field_id-1", "mappings": [{"k": "v2"}]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "POST",
        f"{PLATFORM}/field/field_id-1/context/mapping",
        {"maxResults": "50"},
        {"mappings": [{"k": "v2"}]},
        {"contexts": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.add_custom_field_context_issue_types",
        {
            "field_id": "field_id-1",
            "context_id": 10002,
            "issue_type_ids": ["issue_type_ids-3"],
        },
        None,
        "PUT",
        f"{PLATFORM}/field/field_id-1/context/10002/issuetype",
        None,
        {"issueTypeIds": ["issue_type_ids-3"]},
        {"updated_context_id": 10002},
    ),
    _case(
        "jira.remove_custom_field_context_issue_types",
        {
            "field_id": "field_id-1",
            "context_id": 10002,
            "issue_type_ids": ["issue_type_ids-3"],
        },
        None,
        "POST",
        f"{PLATFORM}/field/field_id-1/context/10002/issuetype/remove",
        None,
        {"issueTypeIds": ["issue_type_ids-3"]},
        {"updated_context_id": 10002},
    ),
    _case(
        "jira.assign_custom_field_context_projects",
        {
            "field_id": "field_id-1",
            "context_id": 10002,
            "project_ids": ["project_ids-3"],
        },
        None,
        "PUT",
        f"{PLATFORM}/field/field_id-1/context/10002/project",
        None,
        {"projectIds": ["project_ids-3"]},
        {"updated_context_id": 10002},
    ),
    _case(
        "jira.remove_custom_field_context_projects",
        {
            "field_id": "field_id-1",
            "context_id": 10002,
            "project_ids": ["project_ids-3"],
        },
        None,
        "POST",
        f"{PLATFORM}/field/field_id-1/context/10002/project/remove",
        None,
        {"projectIds": ["project_ids-3"]},
        {"updated_context_id": 10002},
    ),
    _case(
        "jira.get_custom_field_option",
        {"option_id": "option_id-1"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/customFieldOption/option_id-1",
        None,
        None,
        {"option": {"id": "1"}},
    ),
    _case(
        "jira.list_custom_field_options",
        {
            "field_id": "field_id-1",
            "context_id": 10002,
            "option_id": 10003,
            "only_options": True,
        },
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/field/field_id-1/context/10002/option",
        {"optionId": "10003", "onlyOptions": "true", "maxResults": "50"},
        None,
        {"options": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.create_custom_field_options",
        {"field_id": "field_id-1", "context_id": 10002, "options": [{"k": "v3"}]},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/field/field_id-1/context/10002/option",
        None,
        {"options": [{"k": "v3"}]},
        {"options": {"id": "1"}},
    ),
    _case(
        "jira.update_custom_field_options",
        {"field_id": "field_id-1", "context_id": 10002, "options": [{"k": "v3"}]},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/field/field_id-1/context/10002/option",
        None,
        {"options": [{"k": "v3"}]},
        {"options": {"id": "1"}},
    ),
    _case(
        "jira.reorder_custom_field_options",
        {
            "field_id": "field_id-1",
            "context_id": 10002,
            "option_ids": ["option_ids-3"],
            "after": "after-4",
            "position": "First",
        },
        None,
        "PUT",
        f"{PLATFORM}/field/field_id-1/context/10002/option/move",
        None,
        {
            "customFieldOptionIds": ["option_ids-3"],
            "after": "after-4",
            "position": "First",
        },
        {"updated_context_id": 10002},
    ),
    _case(
        "jira.delete_custom_field_option",
        {"field_id": "field_id-1", "context_id": 10002, "option_id": 10003},
        None,
        "DELETE",
        f"{PLATFORM}/field/field_id-1/context/10002/option/10003",
        None,
        None,
        {"deleted_option_id": 10003},
    ),
    _case(
        "jira.replace_custom_field_option",
        {
            "field_id": "field_id-1",
            "context_id": 10002,
            "option_id": 10003,
            "replace_with": 10004,
            "jql": "jql-5",
        },
        None,
        "DELETE",
        f"{PLATFORM}/field/field_id-1/context/10002/option/10003/issue",
        {"replaceWith": "10004", "jql": "jql-5"},
        None,
        {"replaced_option_id": 10003},
    ),
    _case(
        "jira.list_field_schemes",
        {"project_ids": [11], "query": "query-2"},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/config/fieldschemes",
        {"projectId": ["11"], "query": "query-2", "maxResults": "50"},
        None,
        {"field_schemes": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.create_field_scheme",
        {"name": "name-1", "description": "description-2"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/config/fieldschemes",
        None,
        {"name": "name-1", "description": "description-2"},
        {"field_scheme": {"id": "1"}},
    ),
    _case(
        "jira.get_field_scheme",
        {"scheme_id": 10001},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/config/fieldschemes/10001",
        None,
        None,
        {"field_scheme": {"id": "1"}},
    ),
    _case(
        "jira.update_field_scheme",
        {"scheme_id": 10001, "name": "name-2", "description": "description-3"},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/config/fieldschemes/10001",
        None,
        {"name": "name-2", "description": "description-3"},
        {"field_scheme": {"id": "1"}},
    ),
    _case(
        "jira.delete_field_scheme",
        {"scheme_id": 10001},
        {"id": "1"},
        "DELETE",
        f"{PLATFORM}/config/fieldschemes/10001",
        None,
        None,
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.clone_field_scheme",
        {"scheme_id": 10001, "name": "name-2", "description": "description-3"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/config/fieldschemes/10001/clone",
        None,
        {"name": "name-2", "description": "description-3"},
        {"field_scheme": {"id": "1"}},
    ),
    _case(
        "jira.list_field_scheme_fields",
        {"scheme_id": 10001, "field_ids": ["field_ids-2"]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/config/fieldschemes/10001/fields",
        {"fieldId": ["field_ids-2"], "maxResults": "50"},
        None,
        {"fields": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.get_field_scheme_field_parameters",
        {"scheme_id": 10001, "field_id": "field_id-2"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/config/fieldschemes/10001/fields/field_id-2/parameters",
        None,
        None,
        {"parameters": {"id": "1"}},
    ),
    _case(
        "jira.list_field_scheme_projects",
        {"scheme_id": 10001, "project_ids": [12]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/config/fieldschemes/10001/projects",
        {"projectId": ["12"], "maxResults": "50"},
        None,
        {"projects": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.list_projects_with_field_schemes",
        {"project_ids": [11]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/config/fieldschemes/projects",
        {"projectId": ["11"], "maxResults": "50"},
        None,
        {"projects": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.update_field_scheme_fields",
        {"associations": {"k": "v1"}},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/config/fieldschemes/fields",
        None,
        {"k": "v1"},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.remove_field_scheme_fields",
        {"associations": {"k": "v1"}},
        {"id": "1"},
        "DELETE",
        f"{PLATFORM}/config/fieldschemes/fields",
        None,
        {"k": "v1"},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.update_field_scheme_field_parameters",
        {"parameters": {"k": "v1"}},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/config/fieldschemes/fields/parameters",
        None,
        {"k": "v1"},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.remove_field_scheme_field_parameters",
        {"parameters": {"k": "v1"}},
        {"id": "1"},
        "DELETE",
        f"{PLATFORM}/config/fieldschemes/fields/parameters",
        None,
        {"k": "v1"},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.assign_field_scheme_projects",
        {"associations": {"k": "v1"}},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/config/fieldschemes/projects",
        None,
        {"k": "v1"},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.get_issue_navigator_default_columns",
        {},
        [{"id": "1"}],
        "GET",
        f"{PLATFORM}/settings/columns",
        None,
        None,
        {"columns": [{"id": "1"}]},
    ),
    _case(
        "jira.set_issue_navigator_default_columns",
        {"columns": ["columns-1"]},
        None,
        "PUT",
        f"{PLATFORM}/settings/columns",
        None,
        {"columns": ["columns-1"]},
        {"updated_columns": ["columns-1"]},
    ),
    _case(
        "jira.list_screens",
        {"ids": [11], "query": "query-2", "scope": ["scope-3"], "order_by": "name"},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/screens",
        {
            "id": ["11"],
            "queryString": "query-2",
            "scope": ["scope-3"],
            "orderBy": "name",
            "maxResults": "50",
        },
        None,
        {"screens": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.create_screen",
        {"name": "name-1", "description": "description-2"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/screens",
        None,
        {"name": "name-1", "description": "description-2"},
        {"screen": {"id": "1"}},
    ),
    _case(
        "jira.update_screen",
        {"screen_id": 10001, "name": "name-2", "description": "description-3"},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/screens/10001",
        None,
        {"name": "name-2", "description": "description-3"},
        {"screen": {"id": "1"}},
    ),
    _case(
        "jira.delete_screen",
        {"screen_id": 10001},
        None,
        "DELETE",
        f"{PLATFORM}/screens/10001",
        None,
        None,
        {"deleted_screen_id": 10001},
    ),
    _case(
        "jira.list_screens_for_field",
        {"field_id": "field_id-1", "expand": ["expand-2"]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/field/field_id-1/screens",
        {"expand": "expand-2", "maxResults": "50"},
        None,
        {"screens": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.add_field_to_default_screen",
        {"field_id": "field_id-1"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/screens/addToDefault/field_id-1",
        None,
        None,
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.list_screen_available_fields",
        {"screen_id": 10001},
        [{"id": "1"}],
        "GET",
        f"{PLATFORM}/screens/10001/availableFields",
        None,
        None,
        {"fields": [{"id": "1"}]},
    ),
    _case(
        "jira.list_screen_tabs",
        {"screen_id": 10001, "project_key": "project_key-2"},
        [{"id": "1"}],
        "GET",
        f"{PLATFORM}/screens/10001/tabs",
        {"projectKey": "project_key-2"},
        None,
        {"tabs": [{"id": "1"}]},
    ),
    _case(
        "jira.bulk_list_screen_tabs",
        {"screen_ids": [11], "tab_ids": [12]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/screens/tabs",
        {"screenId": ["11"], "tabId": ["12"], "maxResult": "50"},
        None,
        {"tabs": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.create_screen_tab",
        {"screen_id": 10001, "name": "name-2"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/screens/10001/tabs",
        None,
        {"name": "name-2"},
        {"tab": {"id": "1"}},
    ),
    _case(
        "jira.rename_screen_tab",
        {"screen_id": 10001, "tab_id": 10002, "name": "name-3"},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/screens/10001/tabs/10002",
        None,
        {"name": "name-3"},
        {"tab": {"id": "1"}},
    ),
    _case(
        "jira.delete_screen_tab",
        {"screen_id": 10001, "tab_id": 10002},
        None,
        "DELETE",
        f"{PLATFORM}/screens/10001/tabs/10002",
        None,
        None,
        {"deleted_tab_id": 10002},
    ),
    _case(
        "jira.move_screen_tab",
        {"screen_id": 10001, "tab_id": 10002, "position": 10003},
        None,
        "POST",
        f"{PLATFORM}/screens/10001/tabs/10002/move/10003",
        None,
        None,
        {"moved_tab_id": 10002},
    ),
    _case(
        "jira.list_screen_tab_fields",
        {"screen_id": 10001, "tab_id": 10002, "project_key": "project_key-3"},
        [{"id": "1"}],
        "GET",
        f"{PLATFORM}/screens/10001/tabs/10002/fields",
        {"projectKey": "project_key-3"},
        None,
        {"fields": [{"id": "1"}]},
    ),
    _case(
        "jira.add_screen_tab_field",
        {
            "screen_id": 10001,
            "tab_id": 10002,
            "skip_field_association": True,
            "field_id": "field_id-4",
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/screens/10001/tabs/10002/fields",
        {"skipFieldAssociation": "true"},
        {"fieldId": "field_id-4"},
        {"field": {"id": "1"}},
    ),
    _case(
        "jira.remove_screen_tab_field",
        {"screen_id": 10001, "tab_id": 10002, "field_id": "field_id-3"},
        None,
        "DELETE",
        f"{PLATFORM}/screens/10001/tabs/10002/fields/field_id-3",
        None,
        None,
        {"deleted_field_id": "field_id-3"},
    ),
    _case(
        "jira.move_screen_tab_field",
        {
            "screen_id": 10001,
            "tab_id": 10002,
            "field_id": "field_id-3",
            "after": "after-4",
            "position": "Earlier",
        },
        None,
        "POST",
        f"{PLATFORM}/screens/10001/tabs/10002/fields/field_id-3/move",
        None,
        {"after": "after-4", "position": "Earlier"},
        {"moved_field_id": "field_id-3"},
    ),
    _case(
        "jira.list_screen_schemes",
        {"ids": [11], "query": "query-2", "order_by": "name", "expand": ["expand-4"]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/screenscheme",
        {
            "id": ["11"],
            "queryString": "query-2",
            "orderBy": "name",
            "expand": "expand-4",
            "maxResults": "50",
        },
        None,
        {"screen_schemes": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.create_screen_scheme",
        {"name": "name-1", "screens": {"k": "v2"}, "description": "description-3"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/screenscheme",
        None,
        {"name": "name-1", "screens": {"k": "v2"}, "description": "description-3"},
        {"screen_scheme": {"id": "1"}},
    ),
    _case(
        "jira.update_screen_scheme",
        {
            "screen_scheme_id": "screen_scheme_id-1",
            "name": "name-2",
            "description": "description-3",
            "screens": {"k": "v4"},
        },
        None,
        "PUT",
        f"{PLATFORM}/screenscheme/screen_scheme_id-1",
        None,
        {"name": "name-2", "description": "description-3", "screens": {"k": "v4"}},
        {"updated_screen_scheme_id": "screen_scheme_id-1"},
    ),
    _case(
        "jira.delete_screen_scheme",
        {"screen_scheme_id": "screen_scheme_id-1"},
        None,
        "DELETE",
        f"{PLATFORM}/screenscheme/screen_scheme_id-1",
        None,
        None,
        {"deleted_screen_scheme_id": "screen_scheme_id-1"},
    ),
    _case(
        "jira.list_permission_schemes",
        {"expand": ["expand-1"]},
        {"permissionSchemes": [{"id": "1"}]},
        "GET",
        f"{PLATFORM}/permissionscheme",
        {"expand": "expand-1"},
        None,
        {"permission_schemes": [{"id": "1"}]},
    ),
    _case(
        "jira.get_permission_scheme",
        {"scheme_id": 10001, "expand": ["expand-2"]},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/permissionscheme/10001",
        {"expand": "expand-2"},
        None,
        {"permission_scheme": {"id": "1"}},
    ),
    _case(
        "jira.create_permission_scheme",
        {
            "name": "name-1",
            "description": "description-2",
            "permissions": [{"k": "v3"}],
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/permissionscheme",
        None,
        {
            "name": "name-1",
            "description": "description-2",
            "permissions": [{"k": "v3"}],
        },
        {"permission_scheme": {"id": "1"}},
    ),
    _case(
        "jira.update_permission_scheme",
        {
            "scheme_id": 10001,
            "name": "name-2",
            "description": "description-3",
            "permissions": [{"k": "v4"}],
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/permissionscheme/10001",
        None,
        {
            "name": "name-2",
            "description": "description-3",
            "permissions": [{"k": "v4"}],
        },
        {"permission_scheme": {"id": "1"}},
    ),
    _case(
        "jira.delete_permission_scheme",
        {"scheme_id": 10001},
        None,
        "DELETE",
        f"{PLATFORM}/permissionscheme/10001",
        None,
        None,
        {"deleted_scheme_id": 10001},
    ),
    _case(
        "jira.list_permission_scheme_grants",
        {"scheme_id": 10001, "expand": ["expand-2"]},
        {"permissions": [{"id": "1"}]},
        "GET",
        f"{PLATFORM}/permissionscheme/10001/permission",
        {"expand": "expand-2"},
        None,
        {"grants": [{"id": "1"}]},
    ),
    _case(
        "jira.get_permission_scheme_grant",
        {"scheme_id": 10001, "grant_id": 10002, "expand": ["expand-3"]},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/permissionscheme/10001/permission/10002",
        {"expand": "expand-3"},
        None,
        {"grant": {"id": "1"}},
    ),
    _case(
        "jira.create_permission_scheme_grant",
        {"scheme_id": 10001, "permission": "permission-2", "holder": {"k": "v3"}},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/permissionscheme/10001/permission",
        None,
        {"permission": "permission-2", "holder": {"k": "v3"}},
        {"grant": {"id": "1"}},
    ),
    _case(
        "jira.delete_permission_scheme_grant",
        {"scheme_id": 10001, "grant_id": 10002},
        None,
        "DELETE",
        f"{PLATFORM}/permissionscheme/10001/permission/10002",
        None,
        None,
        {"deleted_grant_id": 10002},
    ),
    _case(
        "jira.get_project_permission_scheme",
        {"project_id_or_key": "project_id_or_key-1", "expand": ["expand-2"]},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/project/project_id_or_key-1/permissionscheme",
        {"expand": "expand-2"},
        None,
        {"permission_scheme": {"id": "1"}},
    ),
    _case(
        "jira.assign_project_permission_scheme",
        {"project_id_or_key": "project_id_or_key-1", "scheme_id": 10002},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/project/project_id_or_key-1/permissionscheme",
        None,
        {"id": 10002},
        {"permission_scheme": {"id": "1"}},
    ),
    _case(
        "jira.get_project_issue_security_scheme",
        {"project_id_or_key": "project_id_or_key-1"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/project/project_id_or_key-1/issuesecuritylevelscheme",
        None,
        None,
        {"security_scheme": {"id": "1"}},
    ),
    _case(
        "jira.list_project_security_levels",
        {"project_id_or_key": "project_id_or_key-1"},
        {"levels": [{"id": "1"}]},
        "GET",
        f"{PLATFORM}/project/project_id_or_key-1/securitylevel",
        None,
        None,
        {"levels": [{"id": "1"}]},
    ),
    _case(
        "jira.list_notification_schemes",
        {
            "ids": ["ids-1"],
            "project_ids": ["project_ids-2"],
            "only_default": True,
            "expand": ["expand-4"],
        },
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/notificationscheme",
        {
            "id": ["ids-1"],
            "projectId": ["project_ids-2"],
            "onlyDefault": "true",
            "expand": "expand-4",
            "maxResults": "50",
        },
        None,
        {"notification_schemes": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.get_notification_scheme",
        {"scheme_id": "scheme_id-1", "expand": ["expand-2"]},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/notificationscheme/scheme_id-1",
        {"expand": "expand-2"},
        None,
        {"notification_scheme": {"id": "1"}},
    ),
    _case(
        "jira.create_notification_scheme",
        {"name": "name-1", "description": "description-2", "events": [{"k": "v3"}]},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/notificationscheme",
        None,
        {
            "name": "name-1",
            "description": "description-2",
            "notificationSchemeEvents": [{"k": "v3"}],
        },
        {"notification_scheme": {"id": "1"}},
    ),
    _case(
        "jira.update_notification_scheme",
        {"scheme_id": "scheme_id-1", "name": "name-2", "description": "description-3"},
        None,
        "PUT",
        f"{PLATFORM}/notificationscheme/scheme_id-1",
        None,
        {"name": "name-2", "description": "description-3"},
        {"updated_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.add_notification_scheme_notifications",
        {"scheme_id": "scheme_id-1", "events": [{"k": "v2"}]},
        None,
        "PUT",
        f"{PLATFORM}/notificationscheme/scheme_id-1/notification",
        None,
        {"notificationSchemeEvents": [{"k": "v2"}]},
        {"updated_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.delete_notification_scheme",
        {"scheme_id": "scheme_id-1"},
        None,
        "DELETE",
        f"{PLATFORM}/notificationscheme/scheme_id-1",
        None,
        None,
        {"deleted_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.remove_notification_scheme_notification",
        {"scheme_id": "scheme_id-1", "notification_id": "notification_id-2"},
        None,
        "DELETE",
        f"{PLATFORM}/notificationscheme/scheme_id-1/notification/notification_id-2",
        None,
        None,
        {"deleted_notification_id": "notification_id-2"},
    ),
    _case(
        "jira.list_notification_scheme_projects",
        {"scheme_ids": ["scheme_ids-1"], "project_ids": ["project_ids-2"]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/notificationscheme/project",
        {
            "notificationSchemeId": ["scheme_ids-1"],
            "projectId": ["project_ids-2"],
            "maxResults": "50",
        },
        None,
        {"mappings": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.list_issue_security_schemes",
        {},
        {"issueSecuritySchemes": [{"id": "1"}]},
        "GET",
        f"{PLATFORM}/issuesecurityschemes",
        None,
        None,
        {"security_schemes": [{"id": "1"}]},
    ),
    _case(
        "jira.search_issue_security_schemes",
        {"ids": ["ids-1"], "project_ids": ["project_ids-2"]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/issuesecurityschemes/search",
        {"id": ["ids-1"], "projectId": ["project_ids-2"], "maxResults": "50"},
        None,
        {"security_schemes": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.get_issue_security_scheme",
        {"scheme_id": "scheme_id-1"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/issuesecurityschemes/scheme_id-1",
        None,
        None,
        {"security_scheme": {"id": "1"}},
    ),
    _case(
        "jira.create_issue_security_scheme",
        {"name": "name-1", "description": "description-2", "levels": [{"k": "v3"}]},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/issuesecurityschemes",
        None,
        {"name": "name-1", "description": "description-2", "levels": [{"k": "v3"}]},
        {"security_scheme": {"id": "1"}},
    ),
    _case(
        "jira.update_issue_security_scheme",
        {"scheme_id": "scheme_id-1", "name": "name-2", "description": "description-3"},
        None,
        "PUT",
        f"{PLATFORM}/issuesecurityschemes/scheme_id-1",
        None,
        {"name": "name-2", "description": "description-3"},
        {"updated_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.delete_issue_security_scheme",
        {"scheme_id": "scheme_id-1"},
        None,
        "DELETE",
        f"{PLATFORM}/issuesecurityschemes/scheme_id-1",
        None,
        None,
        {"deleted_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.list_issue_security_levels",
        {"ids": ["ids-1"], "scheme_ids": ["scheme_ids-2"], "only_default": True},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/issuesecurityschemes/level",
        {
            "id": ["ids-1"],
            "schemeId": ["scheme_ids-2"],
            "onlyDefault": "true",
            "maxResults": "50",
        },
        None,
        {"levels": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.get_issue_security_level",
        {"level_id": "level_id-1"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/securitylevel/level_id-1",
        None,
        None,
        {"level": {"id": "1"}},
    ),
    _case(
        "jira.add_issue_security_levels",
        {"scheme_id": "scheme_id-1", "levels": [{"k": "v2"}]},
        None,
        "PUT",
        f"{PLATFORM}/issuesecurityschemes/scheme_id-1/level",
        None,
        {"levels": [{"k": "v2"}]},
        {"updated_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.update_issue_security_level",
        {
            "scheme_id": "scheme_id-1",
            "level_id": "level_id-2",
            "name": "name-3",
            "description": "description-4",
        },
        None,
        "PUT",
        f"{PLATFORM}/issuesecurityschemes/scheme_id-1/level/level_id-2",
        None,
        {"name": "name-3", "description": "description-4"},
        {"updated_level_id": "level_id-2"},
    ),
    _case(
        "jira.remove_issue_security_level",
        {
            "scheme_id": "scheme_id-1",
            "level_id": "level_id-2",
            "replace_with": "replace_with-3",
        },
        None,
        "DELETE",
        f"{PLATFORM}/issuesecurityschemes/scheme_id-1/level/level_id-2",
        {"replaceWith": "replace_with-3"},
        None,
        {"deleted_level_id": "level_id-2"},
    ),
    _case(
        "jira.set_default_issue_security_levels",
        {"defaults": [{"k": "v1"}]},
        None,
        "PUT",
        f"{PLATFORM}/issuesecurityschemes/level/default",
        None,
        {"defaultValues": [{"k": "v1"}]},
        {"updated_defaults": [{"k": "v1"}]},
    ),
    _case(
        "jira.list_issue_security_level_members",
        {
            "ids": ["ids-1"],
            "scheme_ids": ["scheme_ids-2"],
            "level_ids": ["level_ids-3"],
            "expand": ["expand-4"],
        },
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/issuesecurityschemes/level/member",
        {
            "id": ["ids-1"],
            "schemeId": ["scheme_ids-2"],
            "levelId": ["level_ids-3"],
            "expand": "expand-4",
            "maxResults": "50",
        },
        None,
        {"members": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.list_issue_security_scheme_members",
        {
            "scheme_id": "scheme_id-1",
            "level_ids": ["level_ids-2"],
            "expand": ["expand-3"],
        },
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/issuesecurityschemes/scheme_id-1/members",
        {
            "issueSecurityLevelId": ["level_ids-2"],
            "expand": "expand-3",
            "maxResults": "50",
        },
        None,
        {"members": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.add_issue_security_level_members",
        {
            "scheme_id": "scheme_id-1",
            "level_id": "level_id-2",
            "members": [{"k": "v3"}],
        },
        None,
        "PUT",
        f"{PLATFORM}/issuesecurityschemes/scheme_id-1/level/level_id-2/member",
        None,
        {"members": [{"k": "v3"}]},
        {"updated_level_id": "level_id-2"},
    ),
    _case(
        "jira.remove_issue_security_level_member",
        {
            "scheme_id": "scheme_id-1",
            "level_id": "level_id-2",
            "member_id": "member_id-3",
        },
        None,
        "DELETE",
        f"{PLATFORM}/issuesecurityschemes/scheme_id-1/level/level_id-2/member/member_id-3",
        None,
        None,
        {"deleted_member_id": "member_id-3"},
    ),
    _case(
        "jira.list_issue_security_scheme_projects",
        {"scheme_ids": ["scheme_ids-1"], "project_ids": ["project_ids-2"]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/issuesecurityschemes/project",
        {
            "issueSecuritySchemeId": ["scheme_ids-1"],
            "projectId": ["project_ids-2"],
            "maxResults": "50",
        },
        None,
        {"mappings": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.assign_issue_security_scheme_to_project",
        {
            "project_id": "project_id-1",
            "scheme_id": "scheme_id-2",
            "level_mappings": [{"k": "v3"}],
        },
        None,
        "PUT",
        f"{PLATFORM}/issuesecurityschemes/project",
        None,
        {
            "projectId": "project_id-1",
            "schemeId": "scheme_id-2",
            "oldToNewSecurityLevelMappings": [{"k": "v3"}],
        },
        {"assigned_scheme_id": "scheme_id-2"},
    ),
    _case(
        "jira.list_priority_schemes",
        {
            "priority_ids": [11],
            "scheme_ids": [12],
            "scheme_name": "scheme_name-3",
            "only_default": True,
            "order_by": "name",
            "expand": ["expand-6"],
        },
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/priorityscheme",
        {
            "priorityId": ["11"],
            "schemeId": ["12"],
            "schemeName": "scheme_name-3",
            "onlyDefault": "true",
            "orderBy": "name",
            "expand": "expand-6",
            "maxResults": "50",
        },
        None,
        {"priority_schemes": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.create_priority_scheme",
        {
            "name": "name-1",
            "default_priority_id": 10002,
            "priority_ids": [13],
            "description": "description-4",
            "project_ids": [15],
            "mappings": {"k": "v6"},
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/priorityscheme",
        None,
        {
            "name": "name-1",
            "defaultPriorityId": 10002,
            "priorityIds": [13],
            "description": "description-4",
            "projectIds": [15],
            "mappings": {"k": "v6"},
        },
        {"priority_scheme": {"id": "1"}},
    ),
    _case(
        "jira.update_priority_scheme",
        {
            "scheme_id": "scheme_id-1",
            "name": "name-2",
            "description": "description-3",
            "default_priority_id": 10004,
            "priorities": {"k": "v5"},
            "projects": {"k": "v6"},
            "mappings": {"k": "v7"},
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/priorityscheme/scheme_id-1",
        None,
        {
            "name": "name-2",
            "description": "description-3",
            "defaultPriorityId": 10004,
            "priorities": {"k": "v5"},
            "projects": {"k": "v6"},
            "mappings": {"k": "v7"},
        },
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.delete_priority_scheme",
        {"scheme_id": "scheme_id-1"},
        None,
        "DELETE",
        f"{PLATFORM}/priorityscheme/scheme_id-1",
        None,
        None,
        {"deleted_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.list_priority_scheme_priorities",
        {"scheme_id": "scheme_id-1"},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/priorityscheme/scheme_id-1/priorities",
        {"maxResults": "50"},
        None,
        {"priorities": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.list_priority_scheme_projects",
        {"scheme_id": "scheme_id-1", "project_ids": [12], "query": "query-3"},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/priorityscheme/scheme_id-1/projects",
        {"projectId": ["12"], "query": "query-3", "maxResults": "50"},
        None,
        {"projects": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.list_available_priorities_for_scheme",
        {"scheme_id": "scheme_id-1", "query": "query-2", "exclude": ["exclude-3"]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/priorityscheme/priorities/available",
        {
            "schemeId": "scheme_id-1",
            "query": "query-2",
            "exclude": ["exclude-3"],
            "maxResults": "50",
        },
        None,
        {"priorities": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.suggest_priority_scheme_mappings",
        {
            "scheme_id": 10001,
            "priorities": {"k": "v2"},
            "projects": {"k": "v3"},
            "start_at": 10004,
            "max_results": 10005,
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/priorityscheme/mappings",
        None,
        {
            "schemeId": 10001,
            "priorities": {"k": "v2"},
            "projects": {"k": "v3"},
            "startAt": 10004,
            "maxResults": 100,
        },
        {"suggestions": {"id": "1"}},
    ),
    _case(
        "jira.list_issue_type_schemes",
        {"ids": [11], "order_by": "name", "expand": ["expand-3"], "query": "query-4"},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/issuetypescheme",
        {
            "id": ["11"],
            "orderBy": "name",
            "expand": "expand-3",
            "queryString": "query-4",
            "maxResults": "50",
        },
        None,
        {"issue_type_schemes": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.create_issue_type_scheme",
        {
            "name": "name-1",
            "issue_type_ids": ["issue_type_ids-2"],
            "default_issue_type_id": "default_issue_type_id-3",
            "description": "description-4",
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/issuetypescheme",
        None,
        {
            "name": "name-1",
            "issueTypeIds": ["issue_type_ids-2"],
            "defaultIssueTypeId": "default_issue_type_id-3",
            "description": "description-4",
        },
        {"issue_type_scheme": {"id": "1"}},
    ),
    _case(
        "jira.list_issue_type_scheme_items",
        {"scheme_ids": [11]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/issuetypescheme/mapping",
        {"issueTypeSchemeId": ["11"], "maxResults": "50"},
        None,
        {"items": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.list_issue_type_schemes_for_projects",
        {"project_ids": [11]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/issuetypescheme/project",
        {"projectId": ["11"], "maxResults": "50"},
        None,
        {"schemes": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.assign_issue_type_scheme_to_project",
        {"scheme_id": "scheme_id-1", "project_id": "project_id-2"},
        None,
        "PUT",
        f"{PLATFORM}/issuetypescheme/project",
        None,
        {"issueTypeSchemeId": "scheme_id-1", "projectId": "project_id-2"},
        {"assigned_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.update_issue_type_scheme",
        {
            "scheme_id": "scheme_id-1",
            "name": "name-2",
            "description": "description-3",
            "default_issue_type_id": "default_issue_type_id-4",
        },
        None,
        "PUT",
        f"{PLATFORM}/issuetypescheme/scheme_id-1",
        None,
        {
            "name": "name-2",
            "description": "description-3",
            "defaultIssueTypeId": "default_issue_type_id-4",
        },
        {"updated_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.delete_issue_type_scheme",
        {"scheme_id": "scheme_id-1"},
        None,
        "DELETE",
        f"{PLATFORM}/issuetypescheme/scheme_id-1",
        None,
        None,
        {"deleted_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.add_issue_types_to_issue_type_scheme",
        {"scheme_id": "scheme_id-1", "issue_type_ids": ["issue_type_ids-2"]},
        None,
        "PUT",
        f"{PLATFORM}/issuetypescheme/scheme_id-1/issuetype",
        None,
        {"issueTypeIds": ["issue_type_ids-2"]},
        {"updated_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.reorder_issue_type_scheme_issue_types",
        {
            "scheme_id": "scheme_id-1",
            "issue_type_ids": ["issue_type_ids-2"],
            "after": "after-3",
            "position": "First",
        },
        None,
        "PUT",
        f"{PLATFORM}/issuetypescheme/scheme_id-1/issuetype/move",
        None,
        {"issueTypeIds": ["issue_type_ids-2"], "after": "after-3", "position": "First"},
        {"updated_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.remove_issue_type_from_issue_type_scheme",
        {"scheme_id": "scheme_id-1", "issue_type_id": "issue_type_id-2"},
        None,
        "DELETE",
        f"{PLATFORM}/issuetypescheme/scheme_id-1/issuetype/issue_type_id-2",
        None,
        None,
        {"deleted_issue_type_id": "issue_type_id-2"},
    ),
    _case(
        "jira.list_issue_type_screen_schemes",
        {"ids": [11], "query": "query-2", "order_by": "name", "expand": ["expand-4"]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/issuetypescreenscheme",
        {
            "id": ["11"],
            "queryString": "query-2",
            "orderBy": "name",
            "expand": "expand-4",
            "maxResults": "50",
        },
        None,
        {"issue_type_screen_schemes": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.create_issue_type_screen_scheme",
        {"name": "name-1", "mappings": [{"k": "v2"}], "description": "description-3"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/issuetypescreenscheme",
        None,
        {
            "name": "name-1",
            "issueTypeMappings": [{"k": "v2"}],
            "description": "description-3",
        },
        {"issue_type_screen_scheme": {"id": "1"}},
    ),
    _case(
        "jira.list_issue_type_screen_scheme_items",
        {"scheme_ids": [11]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/issuetypescreenscheme/mapping",
        {"issueTypeScreenSchemeId": ["11"], "maxResults": "50"},
        None,
        {"items": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.list_issue_type_screen_schemes_for_projects",
        {"project_ids": [11]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/issuetypescreenscheme/project",
        {"projectId": ["11"], "maxResults": "50"},
        None,
        {"schemes": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.assign_issue_type_screen_scheme_to_project",
        {"scheme_id": "scheme_id-1", "project_id": "project_id-2"},
        None,
        "PUT",
        f"{PLATFORM}/issuetypescreenscheme/project",
        None,
        {"issueTypeScreenSchemeId": "scheme_id-1", "projectId": "project_id-2"},
        {"assigned_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.update_issue_type_screen_scheme",
        {"scheme_id": "scheme_id-1", "name": "name-2", "description": "description-3"},
        None,
        "PUT",
        f"{PLATFORM}/issuetypescreenscheme/scheme_id-1",
        None,
        {"name": "name-2", "description": "description-3"},
        {"updated_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.delete_issue_type_screen_scheme",
        {"scheme_id": "scheme_id-1"},
        None,
        "DELETE",
        f"{PLATFORM}/issuetypescreenscheme/scheme_id-1",
        None,
        None,
        {"deleted_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.append_issue_type_screen_scheme_mappings",
        {"scheme_id": "scheme_id-1", "mappings": [{"k": "v2"}]},
        None,
        "PUT",
        f"{PLATFORM}/issuetypescreenscheme/scheme_id-1/mapping",
        None,
        {"issueTypeMappings": [{"k": "v2"}]},
        {"updated_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.set_issue_type_screen_scheme_default",
        {"scheme_id": "scheme_id-1", "screen_scheme_id": "screen_scheme_id-2"},
        None,
        "PUT",
        f"{PLATFORM}/issuetypescreenscheme/scheme_id-1/mapping/default",
        None,
        {"screenSchemeId": "screen_scheme_id-2"},
        {"updated_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.remove_issue_type_screen_scheme_mappings",
        {"scheme_id": "scheme_id-1", "issue_type_ids": ["issue_type_ids-2"]},
        None,
        "POST",
        f"{PLATFORM}/issuetypescreenscheme/scheme_id-1/mapping/remove",
        None,
        {"issueTypeIds": ["issue_type_ids-2"]},
        {"updated_scheme_id": "scheme_id-1"},
    ),
    _case(
        "jira.list_issue_type_screen_scheme_projects",
        {"scheme_id": "scheme_id-1", "query": "query-2"},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/issuetypescreenscheme/scheme_id-1/project",
        {"query": "query-2", "maxResults": "50"},
        None,
        {"projects": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.search_workflows",
        {
            "query": "query-1",
            "order_by": "order_by-2",
            "scope": "scope-3",
            "is_active": True,
            "project_id": 10005,
            "expand": ["expand-6"],
        },
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/workflows/search",
        {
            "queryString": "query-1",
            "orderBy": "order_by-2",
            "scope": "scope-3",
            "isActive": "true",
            "projectId": "10005",
            "expand": "expand-6",
            "maxResults": "50",
        },
        None,
        {"workflows": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.bulk_get_workflows",
        {
            "workflow_ids": ["workflow_ids-1"],
            "workflow_names": ["workflow_names-2"],
            "project_and_issue_types": [{"k": "v3"}],
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/workflows",
        None,
        {
            "workflowIds": ["workflow_ids-1"],
            "workflowNames": ["workflow_names-2"],
            "projectAndIssueTypes": [{"k": "v3"}],
        },
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.preview_workflows",
        {
            "project_id": "project_id-1",
            "issue_type_ids": ["issue_type_ids-2"],
            "workflow_ids": ["workflow_ids-3"],
            "workflow_names": ["workflow_names-4"],
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/workflows/preview",
        None,
        {
            "projectId": "project_id-1",
            "issueTypeIds": ["issue_type_ids-2"],
            "workflowIds": ["workflow_ids-3"],
            "workflowNames": ["workflow_names-4"],
        },
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.get_workflow_capabilities",
        {
            "workflow_id": "workflow_id-1",
            "project_id": "project_id-2",
            "issue_type_id": "issue_type_id-3",
        },
        {"id": "1"},
        "GET",
        f"{PLATFORM}/workflows/capabilities",
        {
            "workflowId": "workflow_id-1",
            "projectId": "project_id-2",
            "issueTypeId": "issue_type_id-3",
        },
        None,
        {"capabilities": {"id": "1"}},
    ),
    _case(
        "jira.create_workflows",
        {"scope": {"k": "v1"}, "statuses": [{"k": "v2"}], "workflows": [{"k": "v3"}]},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/workflows/create",
        None,
        {"scope": {"k": "v1"}, "statuses": [{"k": "v2"}], "workflows": [{"k": "v3"}]},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.validate_create_workflows",
        {"payload": {"k": "v1"}, "validation_options": {"k": "v2"}},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/workflows/create/validation",
        None,
        {"payload": {"k": "v1"}, "validationOptions": {"k": "v2"}},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.update_workflows",
        {"statuses": [{"k": "v1"}], "workflows": [{"k": "v2"}]},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/workflows/update",
        None,
        {"statuses": [{"k": "v1"}], "workflows": [{"k": "v2"}]},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.validate_update_workflows",
        {"payload": {"k": "v1"}, "validation_options": {"k": "v2"}},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/workflows/update/validation",
        None,
        {"payload": {"k": "v1"}, "validationOptions": {"k": "v2"}},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.copy_workflow",
        {
            "workflow_id": "workflow_id-1",
            "workflow_name": "workflow_name-2",
            "description": "description-3",
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/workflows/copy",
        None,
        {
            "workflowId": "workflow_id-1",
            "workflowName": "workflow_name-2",
            "description": "description-3",
        },
        {"workflow": {"id": "1"}},
    ),
    _case(
        "jira.delete_inactive_workflow",
        {"workflow_id": "workflow_id-1"},
        None,
        "DELETE",
        f"{PLATFORM}/workflow/workflow_id-1",
        None,
        None,
        {"deleted_workflow_id": "workflow_id-1"},
    ),
    _case(
        "jira.get_default_workflow_editor",
        {},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/workflows/defaultEditor",
        None,
        None,
        {"editor": {"id": "1"}},
    ),
    _case(
        "jira.list_workflow_history",
        {"expand": ["expand-1"], "workflow_id": "workflow_id-2"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/workflow/history/list",
        {"expand": "expand-1"},
        {"workflowId": "workflow_id-2"},
        {"history": {"id": "1"}},
    ),
    _case(
        "jira.get_workflow_history_version",
        {"workflow_id": "workflow_id-1", "version": 10002},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/workflow/history",
        None,
        {"workflowId": "workflow_id-1", "version": 10002},
        {"workflow": {"id": "1"}},
    ),
    _case(
        "jira.list_workflow_project_usages",
        {"workflow_id": "workflow_id-1"},
        {"projects": {"values": [{"id": "1"}], "nextPageToken": "t2"}},
        "GET",
        f"{PLATFORM}/workflow/workflow_id-1/projectUsages",
        {"maxResults": "50"},
        None,
        {"projects": [{"id": "1"}], "next_page_token": "t2"},
    ),
    _case(
        "jira.list_workflow_scheme_usages",
        {"workflow_id": "workflow_id-1"},
        {"workflowSchemes": {"values": [{"id": "1"}], "nextPageToken": "t2"}},
        "GET",
        f"{PLATFORM}/workflow/workflow_id-1/workflowSchemes",
        {"maxResults": "50"},
        None,
        {"workflow_schemes": [{"id": "1"}], "next_page_token": "t2"},
    ),
    _case(
        "jira.list_workflow_issue_type_usages",
        {"workflow_id": "workflow_id-1", "project_id": 10002},
        {"issueTypes": {"values": [{"id": "1"}], "nextPageToken": "t2"}},
        "GET",
        f"{PLATFORM}/workflow/workflow_id-1/project/10002/issueTypeUsages",
        {"maxResults": "50"},
        None,
        {"issue_types": [{"id": "1"}], "next_page_token": "t2"},
    ),
    _case(
        "jira.list_workflow_transition_rules",
        {
            "types": ["types-1"],
            "keys": ["keys-2"],
            "workflow_names": ["workflow_names-3"],
            "with_tags": ["with_tags-4"],
            "draft": True,
            "expand": ["expand-6"],
        },
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/workflow/rule/config",
        {
            "types": ["types-1"],
            "keys": ["keys-2"],
            "workflowNames": ["workflow_names-3"],
            "withTags": ["with_tags-4"],
            "draft": "true",
            "expand": "expand-6",
            "maxResults": "10",
        },
        None,
        {"workflows": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.update_workflow_transition_rules",
        {"workflows": [{"k": "v1"}]},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/workflow/rule/config",
        None,
        {"workflows": [{"k": "v1"}]},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.list_workflow_schemes",
        {},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/workflowscheme",
        {"maxResults": "50"},
        None,
        {"workflow_schemes": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.get_workflow_scheme",
        {"scheme_id": 10001, "return_draft_if_exists": True},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/workflowscheme/10001",
        {"returnDraftIfExists": "true"},
        None,
        {"workflow_scheme": {"id": "1"}},
    ),
    _case(
        "jira.create_workflow_scheme",
        {
            "name": "name-1",
            "description": "description-2",
            "default_workflow": "default_workflow-3",
            "issue_type_mappings": {"k": "v4"},
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/workflowscheme",
        None,
        {
            "name": "name-1",
            "description": "description-2",
            "defaultWorkflow": "default_workflow-3",
            "issueTypeMappings": {"k": "v4"},
        },
        {"workflow_scheme": {"id": "1"}},
    ),
    _case(
        "jira.update_workflow_scheme",
        {
            "scheme_id": 10001,
            "name": "name-2",
            "description": "description-3",
            "default_workflow": "default_workflow-4",
            "issue_type_mappings": {"k": "v5"},
            "update_draft_if_needed": True,
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/workflowscheme/10001",
        None,
        {
            "name": "name-2",
            "description": "description-3",
            "defaultWorkflow": "default_workflow-4",
            "issueTypeMappings": {"k": "v5"},
            "updateDraftIfNeeded": True,
        },
        {"workflow_scheme": {"id": "1"}},
    ),
    _case(
        "jira.delete_workflow_scheme",
        {"scheme_id": 10001},
        None,
        "DELETE",
        f"{PLATFORM}/workflowscheme/10001",
        None,
        None,
        {"deleted_scheme_id": 10001},
    ),
    _case(
        "jira.bulk_get_workflow_schemes",
        {"scheme_ids": ["scheme_ids-1"], "project_ids": ["project_ids-2"]},
        [{"id": "1"}],
        "POST",
        f"{PLATFORM}/workflowscheme/read",
        None,
        {"workflowSchemeIds": ["scheme_ids-1"], "projectIds": ["project_ids-2"]},
        {"workflow_schemes": [{"id": "1"}]},
    ),
    _case(
        "jira.update_workflow_scheme_mappings",
        {
            "scheme_id": "scheme_id-1",
            "name": "name-2",
            "description": "description-3",
            "version": {"k": "v4"},
            "default_workflow_id": "default_workflow_id-5",
            "workflows_for_issue_types": [{"k": "v6"}],
            "status_mappings_by_workflows": [{"k": "v7"}],
            "status_mappings_by_issue_type_override": [{"k": "v8"}],
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/workflowscheme/update",
        None,
        {
            "id": "scheme_id-1",
            "name": "name-2",
            "description": "description-3",
            "version": {"k": "v4"},
            "defaultWorkflowId": "default_workflow_id-5",
            "workflowsForIssueTypes": [{"k": "v6"}],
            "statusMappingsByWorkflows": [{"k": "v7"}],
            "statusMappingsByIssueTypeOverride": [{"k": "v8"}],
        },
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.get_required_workflow_scheme_mappings",
        {
            "scheme_id": "scheme_id-1",
            "workflows_for_issue_types": [{"k": "v2"}],
            "default_workflow_id": "default_workflow_id-3",
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/workflowscheme/update/mappings",
        None,
        {
            "id": "scheme_id-1",
            "workflowsForIssueTypes": [{"k": "v2"}],
            "defaultWorkflowId": "default_workflow_id-3",
        },
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.switch_project_workflow_scheme",
        {
            "project_id": "project_id-1",
            "target_scheme_id": "target_scheme_id-2",
            "mappings_by_issue_type_override": [{"k": "v3"}],
        },
        None,
        "POST",
        f"{PLATFORM}/workflowscheme/project/switch",
        None,
        {
            "projectId": "project_id-1",
            "targetSchemeId": "target_scheme_id-2",
            "mappingsByIssueTypeOverride": [{"k": "v3"}],
        },
        {"switched_project_id": "project_id-1"},
    ),
    _case(
        "jira.list_workflow_scheme_project_usages",
        {"scheme_id": 10001},
        {"projects": {"values": [{"id": "1"}], "nextPageToken": "t2"}},
        "GET",
        f"{PLATFORM}/workflowscheme/10001/projectUsages",
        {"maxResults": "50"},
        None,
        {"projects": [{"id": "1"}], "next_page_token": "t2"},
    ),
    _case(
        "jira.get_workflow_scheme_default_workflow",
        {"scheme_id": 10001, "return_draft_if_exists": True},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/workflowscheme/10001/default",
        {"returnDraftIfExists": "true"},
        None,
        {"default_workflow": {"id": "1"}},
    ),
    _case(
        "jira.set_workflow_scheme_default_workflow",
        {"scheme_id": 10001, "workflow": "workflow-2", "update_draft_if_needed": True},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/workflowscheme/10001/default",
        None,
        {"workflow": "workflow-2", "updateDraftIfNeeded": True},
        {"workflow_scheme": {"id": "1"}},
    ),
    _case(
        "jira.reset_workflow_scheme_default_workflow",
        {"scheme_id": 10001, "update_draft_if_needed": True},
        {"id": "1"},
        "DELETE",
        f"{PLATFORM}/workflowscheme/10001/default",
        {"updateDraftIfNeeded": "true"},
        None,
        {"workflow_scheme": {"id": "1"}},
    ),
    _case(
        "jira.get_workflow_scheme_issue_type",
        {
            "scheme_id": 10001,
            "issue_type_id": "issue_type_id-2",
            "return_draft_if_exists": True,
        },
        {"id": "1"},
        "GET",
        f"{PLATFORM}/workflowscheme/10001/issuetype/issue_type_id-2",
        {"returnDraftIfExists": "true"},
        None,
        {"mapping": {"id": "1"}},
    ),
    _case(
        "jira.set_workflow_scheme_issue_type",
        {
            "scheme_id": 10001,
            "issue_type_id": "issue_type_id-2",
            "workflow": "workflow-3",
            "update_draft_if_needed": True,
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/workflowscheme/10001/issuetype/issue_type_id-2",
        None,
        {"workflow": "workflow-3", "updateDraftIfNeeded": True},
        {"workflow_scheme": {"id": "1"}},
    ),
    _case(
        "jira.delete_workflow_scheme_issue_type",
        {
            "scheme_id": 10001,
            "issue_type_id": "issue_type_id-2",
            "update_draft_if_needed": True,
        },
        {"id": "1"},
        "DELETE",
        f"{PLATFORM}/workflowscheme/10001/issuetype/issue_type_id-2",
        {"updateDraftIfNeeded": "true"},
        None,
        {"workflow_scheme": {"id": "1"}},
    ),
    _case(
        "jira.get_workflow_scheme_workflow",
        {
            "scheme_id": 10001,
            "workflow_name": "workflow_name-2",
            "return_draft_if_exists": True,
        },
        {"id": "1"},
        "GET",
        f"{PLATFORM}/workflowscheme/10001/workflow",
        {"workflowName": "workflow_name-2", "returnDraftIfExists": "true"},
        None,
        {"mapping": {"id": "1"}},
    ),
    _case(
        "jira.set_workflow_scheme_workflow",
        {
            "scheme_id": 10001,
            "workflow_name": "workflow_name-2",
            "issue_types": ["issue_types-3"],
            "default_mapping": True,
            "update_draft_if_needed": True,
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/workflowscheme/10001/workflow",
        {"workflowName": "workflow_name-2"},
        {
            "issueTypes": ["issue_types-3"],
            "defaultMapping": True,
            "updateDraftIfNeeded": True,
        },
        {"workflow_scheme": {"id": "1"}},
    ),
    _case(
        "jira.delete_workflow_scheme_workflow",
        {
            "scheme_id": 10001,
            "workflow_name": "workflow_name-2",
            "update_draft_if_needed": True,
        },
        {"id": "1"},
        "DELETE",
        f"{PLATFORM}/workflowscheme/10001/workflow",
        {"workflowName": "workflow_name-2", "updateDraftIfNeeded": "true"},
        None,
        {"workflow_scheme": {"id": "1"}},
    ),
    _case(
        "jira.list_workflow_scheme_project_associations",
        {"project_ids": [11]},
        {"values": [{"id": "1"}]},
        "GET",
        f"{PLATFORM}/workflowscheme/project",
        {"projectId": ["11"]},
        None,
        {"associations": [{"id": "1"}]},
    ),
    _case(
        "jira.assign_workflow_scheme_to_project",
        {"project_id": "project_id-1", "scheme_id": "scheme_id-2"},
        None,
        "PUT",
        f"{PLATFORM}/workflowscheme/project",
        None,
        {"projectId": "project_id-1", "workflowSchemeId": "scheme_id-2"},
        {"assigned_project_id": "project_id-1"},
    ),
    _case(
        "jira.create_workflow_scheme_draft",
        {"scheme_id": 10001},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/workflowscheme/10001/createdraft",
        None,
        None,
        {"draft": {"id": "1"}},
    ),
    _case(
        "jira.get_workflow_scheme_draft",
        {"scheme_id": 10001},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/workflowscheme/10001/draft",
        None,
        None,
        {"draft": {"id": "1"}},
    ),
    _case(
        "jira.update_workflow_scheme_draft",
        {
            "scheme_id": 10001,
            "name": "name-2",
            "description": "description-3",
            "default_workflow": "default_workflow-4",
            "issue_type_mappings": {"k": "v5"},
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/workflowscheme/10001/draft",
        None,
        {
            "name": "name-2",
            "description": "description-3",
            "defaultWorkflow": "default_workflow-4",
            "issueTypeMappings": {"k": "v5"},
        },
        {"draft": {"id": "1"}},
    ),
    _case(
        "jira.delete_workflow_scheme_draft",
        {"scheme_id": 10001},
        None,
        "DELETE",
        f"{PLATFORM}/workflowscheme/10001/draft",
        None,
        None,
        {"deleted_scheme_id": 10001},
    ),
    _case(
        "jira.publish_workflow_scheme_draft",
        {"scheme_id": 10001, "validate_only": True, "status_mappings": [{"k": "v3"}]},
        None,
        "POST",
        f"{PLATFORM}/workflowscheme/10001/draft/publish",
        {"validateOnly": "true"},
        {"statusMappings": [{"k": "v3"}]},
        {"published_scheme_id": 10001},
    ),
    _case(
        "jira.get_workflow_scheme_draft_default_workflow",
        {"scheme_id": 10001},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/workflowscheme/10001/draft/default",
        None,
        None,
        {"default_workflow": {"id": "1"}},
    ),
    _case(
        "jira.set_workflow_scheme_draft_default_workflow",
        {"scheme_id": 10001, "workflow": "workflow-2"},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/workflowscheme/10001/draft/default",
        None,
        {"workflow": "workflow-2"},
        {"draft": {"id": "1"}},
    ),
    _case(
        "jira.reset_workflow_scheme_draft_default_workflow",
        {"scheme_id": 10001},
        {"id": "1"},
        "DELETE",
        f"{PLATFORM}/workflowscheme/10001/draft/default",
        None,
        None,
        {"draft": {"id": "1"}},
    ),
    _case(
        "jira.get_workflow_scheme_draft_issue_type",
        {"scheme_id": 10001, "issue_type_id": "issue_type_id-2"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/workflowscheme/10001/draft/issuetype/issue_type_id-2",
        None,
        None,
        {"mapping": {"id": "1"}},
    ),
    _case(
        "jira.set_workflow_scheme_draft_issue_type",
        {
            "scheme_id": 10001,
            "issue_type_id": "issue_type_id-2",
            "workflow": "workflow-3",
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/workflowscheme/10001/draft/issuetype/issue_type_id-2",
        None,
        {"workflow": "workflow-3"},
        {"draft": {"id": "1"}},
    ),
    _case(
        "jira.delete_workflow_scheme_draft_issue_type",
        {"scheme_id": 10001, "issue_type_id": "issue_type_id-2"},
        {"id": "1"},
        "DELETE",
        f"{PLATFORM}/workflowscheme/10001/draft/issuetype/issue_type_id-2",
        None,
        None,
        {"draft": {"id": "1"}},
    ),
    _case(
        "jira.get_workflow_scheme_draft_workflow",
        {"scheme_id": 10001, "workflow_name": "workflow_name-2"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/workflowscheme/10001/draft/workflow",
        {"workflowName": "workflow_name-2"},
        None,
        {"mapping": {"id": "1"}},
    ),
    _case(
        "jira.set_workflow_scheme_draft_workflow",
        {
            "scheme_id": 10001,
            "workflow_name": "workflow_name-2",
            "issue_types": ["issue_types-3"],
            "default_mapping": True,
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/workflowscheme/10001/draft/workflow",
        {"workflowName": "workflow_name-2"},
        {"issueTypes": ["issue_types-3"], "defaultMapping": True},
        {"draft": {"id": "1"}},
    ),
    _case(
        "jira.delete_workflow_scheme_draft_workflow",
        {"scheme_id": 10001, "workflow_name": "workflow_name-2"},
        None,
        "DELETE",
        f"{PLATFORM}/workflowscheme/10001/draft/workflow",
        {"workflowName": "workflow_name-2"},
        None,
        {"deleted_workflow_name": "workflow_name-2"},
    ),
    _case(
        "jira.get_statuses_by_ids",
        {"ids": ["ids-1"]},
        [{"id": "1"}],
        "GET",
        f"{PLATFORM}/statuses",
        {"id": ["ids-1"]},
        None,
        {"statuses": [{"id": "1"}]},
    ),
    _case(
        "jira.get_statuses_by_names",
        {"names": ["names-1"], "project_id": "project_id-2"},
        [{"id": "1"}],
        "GET",
        f"{PLATFORM}/statuses/byNames",
        {"name": ["names-1"], "projectId": "project_id-2"},
        None,
        {"statuses": [{"id": "1"}]},
    ),
    _case(
        "jira.create_statuses",
        {"scope": {"k": "v1"}, "statuses": [{"k": "v2"}]},
        [{"id": "1"}],
        "POST",
        f"{PLATFORM}/statuses",
        None,
        {"scope": {"k": "v1"}, "statuses": [{"k": "v2"}]},
        {"statuses": [{"id": "1"}]},
    ),
    _case(
        "jira.update_statuses",
        {"statuses": [{"k": "v1"}]},
        None,
        "PUT",
        f"{PLATFORM}/statuses",
        None,
        {"statuses": [{"k": "v1"}]},
        {"updated_statuses": [{"k": "v1"}]},
    ),
    _case(
        "jira.delete_statuses",
        {"ids": ["ids-1"]},
        None,
        "DELETE",
        f"{PLATFORM}/statuses",
        {"id": ["ids-1"]},
        None,
        {"deleted_ids": ["ids-1"]},
    ),
    _case(
        "jira.list_status_project_usages",
        {"status_id": "status_id-1"},
        {"projects": {"values": [{"id": "1"}], "nextPageToken": "t2"}},
        "GET",
        f"{PLATFORM}/statuses/status_id-1/projectUsages",
        {"maxResults": "50"},
        None,
        {"projects": [{"id": "1"}], "next_page_token": "t2"},
    ),
    _case(
        "jira.list_status_issue_type_usages",
        {"status_id": "status_id-1", "project_id": "project_id-2"},
        {"issueTypes": {"values": [{"id": "1"}], "nextPageToken": "t2"}},
        "GET",
        f"{PLATFORM}/statuses/status_id-1/project/project_id-2/issueTypeUsages",
        {"maxResults": "50"},
        None,
        {"issue_types": [{"id": "1"}], "next_page_token": "t2"},
    ),
    _case(
        "jira.list_status_workflow_usages",
        {"status_id": "status_id-1"},
        {"workflows": {"values": [{"id": "1"}], "nextPageToken": "t2"}},
        "GET",
        f"{PLATFORM}/statuses/status_id-1/workflowUsages",
        {"maxResults": "50"},
        None,
        {"workflows": [{"id": "1"}], "next_page_token": "t2"},
    ),
    _case(
        "jira.create_priority",
        {
            "name": "name-1",
            "status_color": "status_color-2",
            "description": "description-3",
            "icon_url": "icon_url-4",
            "avatar_id": 10005,
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/priority",
        None,
        {
            "name": "name-1",
            "statusColor": "status_color-2",
            "description": "description-3",
            "iconUrl": "icon_url-4",
            "avatarId": 10005,
        },
        {"priority": {"id": "1"}},
    ),
    _case(
        "jira.update_priority",
        {
            "priority_id": "priority_id-1",
            "name": "name-2",
            "status_color": "status_color-3",
            "description": "description-4",
            "icon_url": "icon_url-5",
            "avatar_id": 10006,
        },
        None,
        "PUT",
        f"{PLATFORM}/priority/priority_id-1",
        None,
        {
            "name": "name-2",
            "statusColor": "status_color-3",
            "description": "description-4",
            "iconUrl": "icon_url-5",
            "avatarId": 10006,
        },
        {"updated_priority_id": "priority_id-1"},
    ),
    _case(
        "jira.delete_priority",
        {"priority_id": "priority_id-1"},
        None,
        "DELETE",
        f"{PLATFORM}/priority/priority_id-1",
        None,
        None,
        {"deleted_priority_id": "priority_id-1"},
    ),
    _case(
        "jira.set_default_priority",
        {"priority_id": "priority_id-1"},
        None,
        "PUT",
        f"{PLATFORM}/priority/default",
        None,
        {"id": "priority_id-1"},
        {"default_priority_id": "priority_id-1"},
    ),
    _case(
        "jira.move_priorities",
        {"ids": ["ids-1"], "after": "after-2", "position": "First"},
        None,
        "PUT",
        f"{PLATFORM}/priority/move",
        None,
        {"ids": ["ids-1"], "after": "after-2", "position": "First"},
        {"moved_ids": ["ids-1"]},
    ),
    _case(
        "jira.create_resolution",
        {"name": "name-1", "description": "description-2"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/resolution",
        None,
        {"name": "name-1", "description": "description-2"},
        {"resolution": {"id": "1"}},
    ),
    _case(
        "jira.update_resolution",
        {
            "resolution_id": "resolution_id-1",
            "name": "name-2",
            "description": "description-3",
        },
        None,
        "PUT",
        f"{PLATFORM}/resolution/resolution_id-1",
        None,
        {"name": "name-2", "description": "description-3"},
        {"updated_resolution_id": "resolution_id-1"},
    ),
    _case(
        "jira.delete_resolution",
        {"resolution_id": "resolution_id-1", "replace_with": "replace_with-2"},
        None,
        "DELETE",
        f"{PLATFORM}/resolution/resolution_id-1",
        {"replaceWith": "replace_with-2"},
        None,
        {"deleted_resolution_id": "resolution_id-1"},
    ),
    _case(
        "jira.set_default_resolution",
        {"resolution_id": "resolution_id-1"},
        None,
        "PUT",
        f"{PLATFORM}/resolution/default",
        None,
        {"id": "resolution_id-1"},
        {"default_resolution_id": "resolution_id-1"},
    ),
    _case(
        "jira.move_resolutions",
        {"ids": ["ids-1"], "after": "after-2", "position": "First"},
        None,
        "PUT",
        f"{PLATFORM}/resolution/move",
        None,
        {"ids": ["ids-1"], "after": "after-2", "position": "First"},
        {"moved_ids": ["ids-1"]},
    ),
    _case(
        "jira.create_issue_type",
        {"name": "name-1", "description": "description-2", "hierarchy_level": 10003},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/issuetype",
        None,
        {"name": "name-1", "description": "description-2", "hierarchyLevel": 10003},
        {"issue_type": {"id": "1"}},
    ),
    _case(
        "jira.update_issue_type",
        {
            "issue_type_id": "issue_type_id-1",
            "name": "name-2",
            "description": "description-3",
            "avatar_id": 10004,
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/issuetype/issue_type_id-1",
        None,
        {"name": "name-2", "description": "description-3", "avatarId": 10004},
        {"issue_type": {"id": "1"}},
    ),
    _case(
        "jira.delete_issue_type",
        {
            "issue_type_id": "issue_type_id-1",
            "alternative_issue_type_id": "alternative_issue_type_id-2",
        },
        None,
        "DELETE",
        f"{PLATFORM}/issuetype/issue_type_id-1",
        {"alternativeIssueTypeId": "alternative_issue_type_id-2"},
        None,
        {"deleted_issue_type_id": "issue_type_id-1"},
    ),
    _case(
        "jira.list_issue_types_for_project",
        {"project_id": 10001, "level": 10002},
        [{"id": "1"}],
        "GET",
        f"{PLATFORM}/issuetype/project",
        {"projectId": "10001", "level": "10002"},
        None,
        {"issue_types": [{"id": "1"}]},
    ),
    _case(
        "jira.list_issue_type_property_keys",
        {"issue_type_id": "issue_type_id-1"},
        {"keys": [{"key": "k1"}]},
        "GET",
        f"{PLATFORM}/issuetype/issue_type_id-1/properties",
        None,
        None,
        {"keys": ["k1"]},
    ),
    _case(
        "jira.get_issue_type_property",
        {"issue_type_id": "issue_type_id-1", "property_key": "property_key-2"},
        {"key": "k", "value": 1},
        "GET",
        f"{PLATFORM}/issuetype/issue_type_id-1/properties/property_key-2",
        None,
        None,
        {"key": "k", "value": 1},
    ),
    _case(
        "jira.set_issue_type_property",
        {
            "issue_type_id": "issue_type_id-1",
            "property_key": "property_key-2",
            "value": {"n": 1},
        },
        None,
        "PUT",
        f"{PLATFORM}/issuetype/issue_type_id-1/properties/property_key-2",
        None,
        {"n": 1},
        {"key": "property_key-2", "value": {"n": 1}},
    ),
    _case(
        "jira.delete_issue_type_property",
        {"issue_type_id": "issue_type_id-1", "property_key": "property_key-2"},
        None,
        "DELETE",
        f"{PLATFORM}/issuetype/issue_type_id-1/properties/property_key-2",
        None,
        None,
        {"deleted_key": "property_key-2"},
    ),
    _case(
        "jira.list_application_properties",
        {
            "key": "key-1",
            "permission_level": "permission_level-2",
            "key_filter": "key_filter-3",
        },
        [{"id": "1"}],
        "GET",
        f"{PLATFORM}/application-properties",
        {
            "key": "key-1",
            "permissionLevel": "permission_level-2",
            "keyFilter": "key_filter-3",
        },
        None,
        {"properties": [{"id": "1"}]},
    ),
    _case(
        "jira.list_advanced_settings",
        {},
        [{"id": "1"}],
        "GET",
        f"{PLATFORM}/application-properties/advanced-settings",
        None,
        None,
        {"properties": [{"id": "1"}]},
    ),
    _case(
        "jira.set_application_property",
        {"property_id": "property_id-1", "value": "value-2"},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/application-properties/property_id-1",
        None,
        {"value": "value-2"},
        {"property": {"id": "1"}},
    ),
    _case(
        "jira.get_announcement_banner",
        {},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/announcementBanner",
        None,
        None,
        {"banner": {"id": "1"}},
    ),
    _case(
        "jira.set_announcement_banner",
        {
            "message": "message-1",
            "is_enabled": True,
            "is_dismissible": True,
            "visibility": "public",
        },
        None,
        "PUT",
        f"{PLATFORM}/announcementBanner",
        None,
        {
            "message": "message-1",
            "isEnabled": True,
            "isDismissible": True,
            "visibility": "public",
        },
        {"updated_message": "message-1"},
    ),
    _case(
        "jira.list_time_tracking_providers",
        {},
        [{"id": "1"}],
        "GET",
        f"{PLATFORM}/configuration/timetracking/list",
        None,
        None,
        {"providers": [{"id": "1"}]},
    ),
    _case(
        "jira.select_time_tracking_provider",
        {"key": "key-1", "name": "name-2", "url": "url-3"},
        None,
        "PUT",
        f"{PLATFORM}/configuration/timetracking",
        None,
        {"key": "key-1", "name": "name-2", "url": "url-3"},
        {"selected_key": "key-1"},
    ),
    _case(
        "jira.set_time_tracking_settings",
        {
            "working_hours_per_day": 1.5,
            "working_days_per_week": 1.5,
            "time_format": "pretty",
            "default_unit": "minute",
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/configuration/timetracking/options",
        None,
        {
            "workingHoursPerDay": 1.5,
            "workingDaysPerWeek": 1.5,
            "timeFormat": "pretty",
            "defaultUnit": "minute",
        },
        {"settings": {"id": "1"}},
    ),
    _case(
        "jira.get_license",
        {},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/instance/license",
        None,
        None,
        {"license": {"id": "1"}},
    ),
    _case(
        "jira.get_approximate_license_count",
        {},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/license/approximateLicenseCount",
        None,
        None,
        {"license_count": {"id": "1"}},
    ),
    _case(
        "jira.get_approximate_application_license_count",
        {"application_key": "jira-core"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/license/approximateLicenseCount/product/jira-core",
        None,
        None,
        {"license_count": {"id": "1"}},
    ),
    _case(
        "jira.list_all_permissions",
        {},
        {"permissions": [{"id": "1"}]},
        "GET",
        f"{PLATFORM}/permissions",
        None,
        None,
        {"permissions": [{"id": "1"}]},
    ),
    _case(
        "jira.list_events",
        {},
        [{"id": "1"}],
        "GET",
        f"{PLATFORM}/events",
        None,
        None,
        {"events": [{"id": "1"}]},
    ),
    _case(
        "jira.list_classification_levels",
        {"status": ["status-1"], "order_by": "rank"},
        {"classifications": [{"id": "1"}]},
        "GET",
        f"{PLATFORM}/classification-levels",
        {"status": ["status-1"], "orderBy": "rank"},
        None,
        {"classifications": [{"id": "1"}]},
    ),
    _case(
        "jira.list_system_avatars",
        {"type": "issuetype"},
        {"system": [{"id": "1"}]},
        "GET",
        f"{PLATFORM}/avatar/issuetype/system",
        None,
        None,
        {"avatars": [{"id": "1"}]},
    ),
    _case(
        "jira.list_avatars",
        {"type": "project", "entity_id": "entity_id-2"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/universal_avatar/type/project/owner/entity_id-2",
        None,
        None,
        {"avatars": {"id": "1"}},
    ),
    _case(
        "jira.delete_avatar",
        {"type": "project", "entity_id": "entity_id-2", "avatar_id": 10003},
        None,
        "DELETE",
        f"{PLATFORM}/universal_avatar/type/project/owner/entity_id-2/avatar/10003",
        None,
        None,
        {"deleted_avatar_id": 10003},
    ),
    _case(
        "jira.list_all_project_roles",
        {},
        [{"id": "1"}],
        "GET",
        f"{PLATFORM}/role",
        None,
        None,
        {"roles": [{"id": "1"}]},
    ),
    _case(
        "jira.get_role",
        {"role_id": 10001},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/role/10001",
        None,
        None,
        {"role": {"id": "1"}},
    ),
    _case(
        "jira.create_project_role",
        {"name": "name-1", "description": "description-2"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/role",
        None,
        {"name": "name-1", "description": "description-2"},
        {"role": {"id": "1"}},
    ),
    _case(
        "jira.update_project_role",
        {"role_id": 10001, "name": "name-2", "description": "description-3"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/role/10001",
        None,
        {"name": "name-2", "description": "description-3"},
        {"role": {"id": "1"}},
    ),
    _case(
        "jira.replace_project_role",
        {"role_id": 10001, "name": "name-2", "description": "description-3"},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/role/10001",
        None,
        {"name": "name-2", "description": "description-3"},
        {"role": {"id": "1"}},
    ),
    _case(
        "jira.delete_project_role",
        {"role_id": 10001, "swap_role_id": 10002},
        None,
        "DELETE",
        f"{PLATFORM}/role/10001",
        {"swap": "10002"},
        None,
        {"deleted_role_id": 10001},
    ),
    _case(
        "jira.list_role_default_actors",
        {"role_id": 10001},
        {"actors": [{"id": "1"}]},
        "GET",
        f"{PLATFORM}/role/10001/actors",
        None,
        None,
        {"actors": [{"id": "1"}]},
    ),
    _case(
        "jira.add_role_default_actors",
        {
            "role_id": 10001,
            "account_ids": ["account_ids-2"],
            "group_ids": ["group_ids-3"],
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/role/10001/actors",
        None,
        {"user": ["account_ids-2"], "groupId": ["group_ids-3"]},
        {"role": {"id": "1"}},
    ),
    _case(
        "jira.remove_role_default_actor",
        {"role_id": 10001, "account_id": "account_id-2", "group_id": "group_id-3"},
        {"id": "1"},
        "DELETE",
        f"{PLATFORM}/role/10001/actors",
        {"user": "account_id-2", "groupId": "group_id-3"},
        None,
        {"role": {"id": "1"}},
    ),
    _case(
        "jira.set_project_role_actors",
        {
            "project_id_or_key": "project_id_or_key-1",
            "role_id": 10002,
            "categorised_actors": {"k": "v3"},
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/project/project_id_or_key-1/role/10002",
        None,
        {"categorisedActors": {"k": "v3"}},
        {"role": {"id": "1"}},
    ),
    _case(
        "jira.list_all_users_default",
        {"expand": ["expand-1"]},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/users",
        {"expand": "expand-1", "maxResults": "50"},
        None,
        {"users": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.find_user_keys_by_query",
        {"query": "query-1"},
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/user/search/query/key",
        {"query": "query-1", "maxResult": "50"},
        None,
        {"users": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.get_account_ids_for_users",
        {"usernames": ["usernames-1"], "keys": ["keys-2"]},
        [{"id": "1"}],
        "GET",
        f"{PLATFORM}/user/bulk/migration",
        {"username": ["usernames-1"], "key": ["keys-2"]},
        None,
        {"users": [{"id": "1"}]},
    ),
    _case(
        "jira.create_user",
        {
            "email_address": "email_address-1",
            "products": ["products-2"],
            "display_name": "display_name-3",
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/user",
        None,
        {
            "emailAddress": "email_address-1",
            "products": ["products-2"],
            "displayName": "display_name-3",
        },
        {"user": {"id": "1"}},
    ),
    _case(
        "jira.delete_user",
        {"account_id": "account_id-1"},
        None,
        "DELETE",
        f"{PLATFORM}/user",
        {"accountId": "account_id-1"},
        None,
        {"deleted_account_id": "account_id-1"},
    ),
    _case(
        "jira.set_user_default_columns",
        {"account_id": "account_id-1", "columns": ["columns-2"]},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/user/columns",
        {"accountId": "account_id-1"},
        {"columns": ["columns-2"]},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.reset_user_default_columns",
        {"account_id": "account_id-1"},
        None,
        "DELETE",
        f"{PLATFORM}/user/columns",
        {"accountId": "account_id-1"},
        None,
        {"reset_account_id": "account_id-1"},
    ),
    _case(
        "jira.set_project_avatar",
        {"project_id_or_key": "PROJ", "avatar_id": "avatar_id-2"},
        None,
        "PUT",
        f"{PLATFORM}/project/PROJ/avatar",
        None,
        {"id": "avatar_id-2"},
        {"updated_project_id_or_key": "PROJ"},
    ),
    _case(
        "jira.delete_project_avatar",
        {"project_id_or_key": "PROJ", "avatar_id": 10002},
        None,
        "DELETE",
        f"{PLATFORM}/project/PROJ/avatar/10002",
        None,
        None,
        {"deleted_avatar_id": 10002},
    ),
    _case(
        "jira.get_project_classification_config",
        {"project_id_or_key": "PROJ"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/project/PROJ/classification-config",
        None,
        None,
        {"classification_config": {"id": "1"}},
    ),
    _case(
        "jira.get_project_default_classification",
        {"project_id_or_key": "PROJ"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/project/PROJ/classification-level/default",
        None,
        None,
        {"classification": {"id": "1"}},
    ),
    _case(
        "jira.set_project_default_classification",
        {"project_id_or_key": "PROJ", "classification_id": "classification_id-2"},
        None,
        "PUT",
        f"{PLATFORM}/project/PROJ/classification-level/default",
        None,
        {"id": "classification_id-2"},
        {"updated_project_id_or_key": "PROJ"},
    ),
    _case(
        "jira.remove_project_default_classification",
        {"project_id_or_key": "PROJ"},
        None,
        "DELETE",
        f"{PLATFORM}/project/PROJ/classification-level/default",
        None,
        None,
        {"cleared_project_id_or_key": "PROJ"},
    ),
    _case(
        "jira.get_project_email",
        {"project_id": 10001},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/project/10001/email",
        None,
        None,
        {"email": {"id": "1"}},
    ),
    _case(
        "jira.set_project_email",
        {"project_id": 10001, "email_address": "email_address-2"},
        None,
        "PUT",
        f"{PLATFORM}/project/10001/email",
        None,
        {"emailAddress": "email_address-2"},
        {"updated_project_id": 10001},
    ),
    _case(
        "jira.get_accessible_project_type",
        {"project_type_key": "software"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/project/type/software/accessible",
        None,
        None,
        {"project_type": {"id": "1"}},
    ),
    _case(
        "jira.delete_project_async",
        {"project_id_or_key": "PROJ"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/project/PROJ/delete",
        None,
        None,
        {"task": {"id": "1"}},
    ),
    _case(
        "jira.find_components_for_projects",
        {
            "project_ids_or_keys": ["project_ids_or_keys-1"],
            "order_by": "name",
            "query": "query-3",
        },
        {"values": [{"id": "1"}], "startAt": 0, "maxResults": 1, "total": 1},
        "GET",
        f"{PLATFORM}/component",
        {
            "projectIdsOrKeys": ["project_ids_or_keys-1"],
            "orderBy": "name",
            "query": "query-3",
            "maxResults": "50",
        },
        None,
        {"components": [{"id": "1"}], "next_start_at": None},
    ),
    _case(
        "jira.create_project_from_template",
        {"details": {"k": "v1"}, "template": {"k": "v2"}},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/project-template",
        None,
        {"details": {"k": "v1"}, "template": {"k": "v2"}},
        {"task": {"id": "1"}},
    ),
    _case(
        "jira.get_live_project_template",
        {"project_id": "project_id-1", "template_key": "template_key-2"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/project-template/live-template",
        {"projectId": "project_id-1", "templateKey": "template_key-2"},
        None,
        {"template": {"id": "1"}},
    ),
    _case(
        "jira.save_project_template",
        {
            "template_name": "template_name-1",
            "template_description": "template_description-2",
            "template_from_project": {"k": "v3"},
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/project-template/save-template",
        None,
        {
            "templateName": "template_name-1",
            "templateDescription": "template_description-2",
            "templateFromProjectRequest": {"k": "v3"},
        },
        {"template": {"id": "1"}},
    ),
    _case(
        "jira.edit_project_template",
        {
            "template_key": "template_key-1",
            "template_name": "template_name-2",
            "template_description": "template_description-3",
            "template_generation_options": {"k": "v4"},
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/project-template/edit-template",
        None,
        {
            "templateKey": "template_key-1",
            "templateName": "template_name-2",
            "templateDescription": "template_description-3",
            "templateGenerationOptions": {"k": "v4"},
        },
        {"template": {"id": "1"}},
    ),
    _case(
        "jira.delete_project_template",
        {"template_key": "template_key-1"},
        {"id": "1"},
        "DELETE",
        f"{PLATFORM}/project-template/remove-template",
        {"templateKey": "template_key-1"},
        None,
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.list_policies",
        {},
        {"values": [{"id": "1"}], "nextPageCursor": "c2", "isLast": False},
        "GET",
        f"{PLATFORM}/policies",
        {"maxResults": "50"},
        None,
        {"policies": [{"id": "1"}], "next_cursor": "c2"},
    ),
    _case(
        "jira.get_project_policy_state",
        {"project_id_or_key": "PROJ"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/policies/project/PROJ",
        None,
        None,
        {"policy_state": {"id": "1"}},
    ),
    _case(
        "jira.list_project_policy_rules",
        {"project_id_or_key": "PROJ", "rule_type_ids": ["rule_type_ids-2"]},
        [{"id": "1"}],
        "GET",
        f"{PLATFORM}/policies/project/PROJ/rules",
        {"ruleTypeIds": ["rule_type_ids-2"]},
        None,
        {"rules": [{"id": "1"}]},
    ),
    _case(
        "jira.set_project_policies",
        {"project_id_or_key": "PROJ", "policy_ids": ["policy_ids-2"]},
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/policies/project/PROJ/policies",
        None,
        {"policyIds": ["policy_ids-2"]},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.validate_project_policies",
        {"project_id_or_key": "PROJ", "policy_ids": ["policy_ids-2"]},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/policies/project/PROJ/validate",
        None,
        {"policyIds": ["policy_ids-2"]},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.apply_policy_to_projects",
        {"policy_id": "policy_id-1", "project_ids": ["project_ids-2"]},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/policies/policy_id-1/apply",
        None,
        {"projectIds": ["project_ids-2"]},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.remove_policy_from_projects",
        {"policy_id": "policy_id-1", "project_ids": ["project_ids-2"]},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/policies/policy_id-1/remove",
        None,
        {"projectIds": ["project_ids-2"]},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.list_plans",
        {"include_trashed": True, "include_archived": True},
        {"values": [{"id": "1"}], "nextPageCursor": "c2", "last": False},
        "GET",
        f"{PLATFORM}/plans/plan",
        {"includeTrashed": "true", "includeArchived": "true", "maxResults": "50"},
        None,
        {"plans": [{"id": "1"}], "next_cursor": "c2"},
    ),
    _case(
        "jira.get_plan",
        {"plan_id": 10001, "use_group_id": True},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/plans/plan/10001",
        {"useGroupId": "true"},
        None,
        {"plan": {"id": "1"}},
    ),
    _case(
        "jira.create_plan",
        {
            "use_group_id": True,
            "name": "name-2",
            "issue_sources": [{"k": "v3"}],
            "scheduling": {"k": "v4"},
            "lead_account_id": "lead_account_id-5",
            "permissions": [{"k": "v6"}],
            "exclusion_rules": {"k": "v7"},
            "cross_project_releases": [{"k": "v8"}],
            "custom_fields": [{"k": "v9"}],
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/plans/plan",
        {"useGroupId": "true"},
        {
            "name": "name-2",
            "issueSources": [{"k": "v3"}],
            "scheduling": {"k": "v4"},
            "leadAccountId": "lead_account_id-5",
            "permissions": [{"k": "v6"}],
            "exclusionRules": {"k": "v7"},
            "crossProjectReleases": [{"k": "v8"}],
            "customFields": [{"k": "v9"}],
        },
        {"plan_id": {"id": "1"}},
    ),
    _case(
        "jira.update_plan",
        {"plan_id": 10001, "use_group_id": True, "operations": [{"k": "v3"}]},
        None,
        "PUT",
        f"{PLATFORM}/plans/plan/10001",
        {"useGroupId": "true"},
        [{"k": "v3"}],
        {"updated_plan_id": 10001},
    ),
    _case(
        "jira.archive_plan",
        {"plan_id": 10001},
        None,
        "PUT",
        f"{PLATFORM}/plans/plan/10001/archive",
        None,
        None,
        {"archived_plan_id": 10001},
    ),
    _case(
        "jira.trash_plan",
        {"plan_id": 10001},
        None,
        "PUT",
        f"{PLATFORM}/plans/plan/10001/trash",
        None,
        None,
        {"trashed_plan_id": 10001},
    ),
    _case(
        "jira.duplicate_plan",
        {"plan_id": 10001, "name": "name-2"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/plans/plan/10001/duplicate",
        None,
        {"name": "name-2"},
        {"plan_id": {"id": "1"}},
    ),
    _case(
        "jira.list_plan_teams",
        {"plan_id": 10001},
        {"values": [{"id": "1"}], "nextPageCursor": "c2", "last": False},
        "GET",
        f"{PLATFORM}/plans/plan/10001/team",
        {"maxResults": "50"},
        None,
        {"teams": [{"id": "1"}], "next_cursor": "c2"},
    ),
    _case(
        "jira.add_atlassian_team_to_plan",
        {
            "plan_id": 10001,
            "team_id": "team_id-2",
            "planning_style": "Scrum",
            "capacity": 1.5,
            "issue_source_id": 10005,
            "sprint_length": 10006,
        },
        None,
        "POST",
        f"{PLATFORM}/plans/plan/10001/team/atlassian",
        None,
        {
            "id": "team_id-2",
            "planningStyle": "Scrum",
            "capacity": 1.5,
            "issueSourceId": 10005,
            "sprintLength": 10006,
        },
        {"added_team_id": "team_id-2"},
    ),
    _case(
        "jira.get_plan_atlassian_team",
        {"plan_id": 10001, "team_id": "team_id-2"},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/plans/plan/10001/team/atlassian/team_id-2",
        None,
        None,
        {"team": {"id": "1"}},
    ),
    _case(
        "jira.update_plan_atlassian_team",
        {"plan_id": 10001, "team_id": "team_id-2", "operations": [{"k": "v3"}]},
        None,
        "PUT",
        f"{PLATFORM}/plans/plan/10001/team/atlassian/team_id-2",
        None,
        [{"k": "v3"}],
        {"updated_team_id": "team_id-2"},
    ),
    _case(
        "jira.remove_atlassian_team_from_plan",
        {"plan_id": 10001, "team_id": "team_id-2"},
        None,
        "DELETE",
        f"{PLATFORM}/plans/plan/10001/team/atlassian/team_id-2",
        None,
        None,
        {"removed_team_id": "team_id-2"},
    ),
    _case(
        "jira.create_plan_only_team",
        {
            "plan_id": 10001,
            "name": "name-2",
            "planning_style": "Scrum",
            "capacity": 1.5,
            "issue_source_id": 10005,
            "member_account_ids": ["member_account_ids-6"],
            "sprint_length": 10007,
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/plans/plan/10001/team/planonly",
        None,
        {
            "name": "name-2",
            "planningStyle": "Scrum",
            "capacity": 1.5,
            "issueSourceId": 10005,
            "memberAccountIds": ["member_account_ids-6"],
            "sprintLength": 10007,
        },
        {"team_id": {"id": "1"}},
    ),
    _case(
        "jira.get_plan_only_team",
        {"plan_id": 10001, "team_id": 10002},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/plans/plan/10001/team/planonly/10002",
        None,
        None,
        {"team": {"id": "1"}},
    ),
    _case(
        "jira.update_plan_only_team",
        {"plan_id": 10001, "team_id": 10002, "operations": [{"k": "v3"}]},
        None,
        "PUT",
        f"{PLATFORM}/plans/plan/10001/team/planonly/10002",
        None,
        [{"k": "v3"}],
        {"updated_team_id": 10002},
    ),
    _case(
        "jira.delete_plan_only_team",
        {"plan_id": 10001, "team_id": 10002},
        None,
        "DELETE",
        f"{PLATFORM}/plans/plan/10001/team/planonly/10002",
        None,
        None,
        {"deleted_team_id": 10002},
    ),
    _case(
        "jira.archive_issues_by_jql",
        {"jql": "jql-1"},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/issue/archive",
        None,
        {"jql": "jql-1"},
        {"task": {"id": "1"}},
    ),
    _case(
        "jira.export_archived_issues",
        {
            "projects": ["projects-1"],
            "issue_types": [12],
            "reporters": ["reporters-3"],
            "archived_by": ["archived_by-4"],
            "archived_date_range": {"k": "v5"},
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/issues/archive/export",
        None,
        {
            "projects": ["projects-1"],
            "issueTypes": [12],
            "reporters": ["reporters-3"],
            "archivedBy": ["archived_by-4"],
            "archivedDateRange": {"k": "v5"},
        },
        {"task": {"id": "1"}},
    ),
    _case(
        "jira.get_issue_limit_report",
        {"is_returning_keys": True},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/issue/limit/report",
        {"isReturningKeys": "true"},
        None,
        {"report": {"id": "1"}},
    ),
    _case(
        "jira.get_issue_adf_limit_report",
        {"is_returning_keys": True, "field_types": ["field_types-2"]},
        {"id": "1"},
        "GET",
        f"{PLATFORM}/issue/limit/adf/report",
        {"isReturningKeys": "true", "fieldType": ["field_types-2"]},
        None,
        {"report": {"id": "1"}},
    ),
    _case(
        "jira.bulk_delete_worklogs",
        {
            "issue_id_or_key": "PROJ-1",
            "adjust_estimate": "leave",
            "override_editable_flag": True,
            "worklog_ids": [14],
        },
        None,
        "DELETE",
        f"{PLATFORM}/issue/PROJ-1/worklog",
        {"adjustEstimate": "leave", "overrideEditableFlag": "true"},
        {"ids": [14]},
        {"deleted_worklog_ids": [14]},
    ),
    _case(
        "jira.bulk_move_worklogs",
        {
            "issue_id_or_key": "PROJ-1",
            "adjust_estimate": "leave",
            "override_editable_flag": True,
            "worklog_ids": [14],
            "target_issue_id_or_key": "target_issue_id_or_key-5",
        },
        None,
        "POST",
        f"{PLATFORM}/issue/PROJ-1/worklog/move",
        {"adjustEstimate": "leave", "overrideEditableFlag": "true"},
        {"ids": [14], "issueIdOrKey": "target_issue_id_or_key-5"},
        {"moved_worklog_ids": [14]},
    ),
    _case(
        "jira.bulk_set_issues_properties",
        {"issue_ids": [11], "properties": {"k": "v2"}},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/issue/properties",
        None,
        {"entitiesIds": [11], "properties": {"k": "v2"}},
        {"task": {"id": "1"}},
    ),
    _case(
        "jira.bulk_set_issue_properties_by_issue",
        {"issues": [{"k": "v1"}]},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/issue/properties/multi",
        None,
        {"issues": [{"k": "v1"}]},
        {"task": {"id": "1"}},
    ),
    _case(
        "jira.bulk_set_issue_property",
        {
            "property_key": "property_key-1",
            "value": {"k": "v2"},
            "expression": "expression-3",
            "filter": {"k": "v4"},
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/issue/properties/property_key-1",
        None,
        {"value": {"k": "v2"}, "expression": "expression-3", "filter": {"k": "v4"}},
        {"task": {"id": "1"}},
    ),
    _case(
        "jira.bulk_delete_issue_property",
        {
            "property_key": "property_key-1",
            "issue_ids": [12],
            "current_value": {"k": "v3"},
        },
        {"id": "1"},
        "DELETE",
        f"{PLATFORM}/issue/properties/property_key-1",
        None,
        {"entityIds": [12], "currentValue": {"k": "v3"}},
        {"task": {"id": "1"}},
    ),
    _case(
        "jira.bulk_move_issues",
        {"target_to_sources_mapping": {"k": "v1"}, "send_bulk_notification": True},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/bulk/issues/move",
        None,
        {"targetToSourcesMapping": {"k": "v1"}, "sendBulkNotification": True},
        {"task": {"id": "1"}},
    ),
    _case(
        "jira.bulk_edit_dashboards",
        {
            "action": "changeOwner",
            "dashboard_ids": [12],
            "change_owner_details": {"k": "v3"},
            "permission_details": {"k": "v4"},
            "extend_admin_permissions": True,
        },
        {"id": "1"},
        "PUT",
        f"{PLATFORM}/dashboard/bulk/edit",
        None,
        {
            "action": "changeOwner",
            "entityIds": [12],
            "changeOwnerDetails": {"k": "v3"},
            "permissionDetails": {"k": "v4"},
            "extendAdminPermissions": True,
        },
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.start_agent_sessions_batch",
        {"client_mutation_id": "client_mutation_id-1", "invocations": [{"k": "v2"}]},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/agents/bulk/invoke/batch",
        None,
        {"clientMutationId": "client_mutation_id-1", "invocations": [{"k": "v2"}]},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.start_agent_sessions_uniform",
        {
            "client_mutation_id": "client_mutation_id-1",
            "agent_id": "agent_id-2",
            "issue_ids": ["issue_ids-3"],
            "user_prompt": "user_prompt-4",
        },
        {"id": "1"},
        "POST",
        f"{PLATFORM}/agents/bulk/invoke/uniform",
        None,
        {
            "clientMutationId": "client_mutation_id-1",
            "agentId": "agent_id-2",
            "issueIds": ["issue_ids-3"],
            "userPrompt": "user_prompt-4",
        },
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.list_invalid_jql_searches",
        {"account_id": "account_id-1"},
        {"entries": [{"id": "1"}], "nextPageToken": "t2"},
        "GET",
        f"{PLATFORM}/invalid-jqls-access-log",
        {"userAccountId": "account_id-1", "maxResults": "50"},
        None,
        {"entries": [{"id": "1"}], "next_page_token": "t2"},
    ),
    _case(
        "jira.convert_jql_user_identifiers",
        {"queries": ["queries-1"]},
        {"id": "1"},
        "POST",
        f"{PLATFORM}/jql/pdcleaner",
        None,
        {"queryStrings": ["queries-1"]},
        {"result": {"id": "1"}},
    ),
    _case(
        "jira.sanitize_jql",
        {"queries": [{"k": "v1"}]},
        {"queries": [{"id": "1"}]},
        "POST",
        f"{PLATFORM}/jql/sanitize",
        None,
        {"queries": [{"k": "v1"}]},
        {"queries": [{"id": "1"}]},
    ),
    _case(
        "jira.list_board_projects_full",
        {"board_id": 84},
        {"values": [{"id": "1"}]},
        "GET",
        f"{AGILE}/board/84/project/full",
        None,
        None,
        {"projects": [{"id": "1"}]},
    ),
]


class TestExpandedCapabilities:
    @pytest.mark.parametrize(
        "cap,params,body,method,url,query,sent,expect", EXPANDED_CASES
    )
    def test_request_and_shape(
        self, cap, params, body, method, url, query, sent, expect
    ):
        response = (
            FakeResponse(204) if body is None else FakeResponse(200, json_body=body)
        )
        session = fake_session([response])
        result = _adapter_with(session).execute(cap, params, OAUTH_CREDS)
        call = session.request.call_args
        assert call.args[0] == method
        assert call.args[1] == url
        sent_params = call.kwargs.get("params") or {}
        for key, value in (query or {}).items():
            assert sent_params.get(key) == value, key
        if sent is not None:
            assert call.kwargs.get("json") == sent
        for key, value in (expect or {}).items():
            assert result[key] == value, key

    def test_every_new_capability_has_a_case(self):
        from capabilities import CAPABILITIES

        covered = {case.values[0] for case in EXPANDED_CASES}
        multi_call = {
            "jira.get_time_tracking_settings",
            "jira.get_version_issue_counts",
            "jira.get_attachment_content",
            "jira.get_attachment_thumbnail",
        }
        older = {
            "jira.get_myself",
            "jira.list_accessible_resources",
            "jira.list_projects",
            "jira.get_project",
            "jira.list_project_components",
            "jira.list_project_versions",
            "jira.search_issues",
            "jira.get_issue",
            "jira.list_transitions",
            "jira.list_issue_types",
            "jira.list_priorities",
            "jira.list_statuses",
            "jira.list_issue_link_types",
            "jira.list_fields",
            "jira.list_labels",
            "jira.search_users",
            "jira.list_comments",
            "jira.get_comment",
            "jira.list_worklogs",
            "jira.list_watchers",
            "jira.list_attachments",
            "jira.create_issue",
            "jira.update_issue",
            "jira.delete_issue",
            "jira.assign_issue",
            "jira.transition_issue",
            "jira.add_comment",
            "jira.update_comment",
            "jira.delete_comment",
            "jira.add_watcher",
            "jira.remove_watcher",
            "jira.create_worklog",
            "jira.update_worklog",
            "jira.delete_worklog",
            "jira.create_issue_link",
            "jira.delete_issue_link",
            "jira.add_attachment",
            "jira.delete_attachment",
        }
        declared = {c["capability_id"] for c in CAPABILITIES}
        assert declared - older - multi_call == covered

    def test_basic_auth_uses_agile_root(self):
        session = fake_session([_ok({"id": 84})])
        _adapter_with(session).execute("jira.get_board", {"board_id": 84}, BASIC_CREDS)
        assert session.request.call_args.args[1] == (
            "https://acme.atlassian.net/rest/agile/1.0/board/84"
        )

    def test_issue_reads_annotate_priority(self):
        session = fake_session([_ok(ISSUE_PAGE)])
        result = _adapter_with(session).execute(
            "jira.list_sprint_issues", {"sprint_id": 37}, OAUTH_CREDS
        )
        assert result["issues"][0]["priority_label"] == "high"


class TestExpandedMultiCall:
    def test_time_tracking_settings(self):
        session = fake_session(
            {
                ("GET", "/configuration/timetracking"): _ok({"key": "JIRA"}),
                ("GET", "/configuration/timetracking/options"): _ok(
                    {"workingHoursPerDay": 8}
                ),
            }
        )
        result = _adapter_with(session).execute(
            "jira.get_time_tracking_settings", {}, OAUTH_CREDS
        )
        assert result == {
            "provider": {"key": "JIRA"},
            "options": {"workingHoursPerDay": 8},
        }

    def test_update_dashboard_keeps_current_sharing(self):
        session = fake_session(
            {
                ("GET", "/dashboard/1"): _ok(
                    {
                        "id": "1",
                        "sharePermissions": [
                            {"id": 10, "type": "global"},
                            {
                                "type": "project",
                                "project": {"id": "10000", "key": "PROJ"},
                            },
                            {
                                "type": "group",
                                "group": {"name": "devs", "groupId": "g-1"},
                            },
                        ],
                        "editPermissions": [
                            {
                                "type": "projectRole",
                                "project": {"id": "10000"},
                                "role": {"id": 10002, "name": "Admins"},
                            },
                            {"type": "user", "user": {"accountId": "u1"}},
                        ],
                    }
                ),
                ("PUT", "/dashboard/1"): _ok({"id": "1", "name": "Renamed"}),
            }
        )
        result = _adapter_with(session).execute(
            "jira.update_dashboard",
            {"dashboard_id": "1", "name": "Renamed"},
            OAUTH_CREDS,
        )
        put = session.request.call_args
        assert put.args[0] == "PUT"
        assert put.kwargs["json"] == {
            "name": "Renamed",
            "sharePermissions": [
                {"type": "global"},
                {"type": "project", "project": {"id": "10000"}},
                {"type": "group", "group": {"groupId": "g-1"}},
            ],
            "editPermissions": [
                {
                    "type": "projectRole",
                    "project": {"id": "10000"},
                    "role": {"id": 10002},
                },
                {"type": "user", "user": {"accountId": "u1"}},
            ],
        }
        assert result == {"dashboard": {"id": "1", "name": "Renamed"}}

    def test_update_dashboard_keeps_only_omitted_list(self):
        session = fake_session(
            {
                ("GET", "/dashboard/1"): _ok(
                    {
                        "sharePermissions": [{"type": "global"}],
                        "editPermissions": [
                            {"type": "user", "user": {"accountId": "u1"}}
                        ],
                    }
                ),
                ("PUT", "/dashboard/1"): _ok({"id": "1"}),
            }
        )
        _adapter_with(session).execute(
            "jira.update_dashboard",
            {"dashboard_id": "1", "name": "Renamed", "share_permissions": []},
            OAUTH_CREDS,
        )
        assert session.request.call_args.kwargs["json"] == {
            "name": "Renamed",
            "sharePermissions": [],
            "editPermissions": [{"type": "user", "user": {"accountId": "u1"}}],
        }

    def test_version_issue_counts(self):
        session = fake_session(
            {
                ("GET", "/version/10000/relatedIssueCounts"): _ok(
                    {
                        "issuesFixedCount": 4,
                        "issuesAffectedCount": 1,
                        "issueCountWithCustomFieldsShowingVersion": 3,
                        "customFieldUsage": [
                            {
                                "customFieldId": 10010,
                                "fieldName": "Target",
                                "issueCountWithVersionInCustomField": 3,
                            }
                        ],
                    }
                ),
                ("GET", "/version/10000/unresolvedIssueCount"): _ok(
                    {"issuesCount": 4, "issuesUnresolvedCount": 2}
                ),
            }
        )
        result = _adapter_with(session).execute(
            "jira.get_version_issue_counts", {"version_id": "10000"}, OAUTH_CREDS
        )
        assert result["issues_fixed_count"] == 4
        assert result["issues_unresolved_count"] == 2
        assert result["issue_count_with_custom_fields_showing_version"] == 3
        assert result["custom_field_usage"][0]["fieldName"] == "Target"


class TestExpandedValidation:
    @pytest.mark.parametrize(
        "cap,params",
        [
            ("jira.bulk_create_issues", {"issues": []}),
            ("jira.bulk_create_issues", {"issues": [{"summary": "x"}] * 51}),
            ("jira.notify_issue", {"issue_id_or_key": "PROJ-1", "subject": "x"}),
            ("jira.delete_remote_link", {"issue_id_or_key": "PROJ-1"}),
            (
                "jira.set_issue_property",
                {"issue_id_or_key": "P-1", "property_key": "k"},
            ),
            ("jira.parse_jql", {"queries": ["x"], "validation": "loose"}),
            ("jira.analyse_jira_expressions", {"expressions": ["x"], "check": "all"}),
            ("jira.check_permissions", {}),
            ("jira.search_fields", {"trashed": True, "types": ["custom"]}),
            ("jira.search_fields", {"trashed": True, "project_ids": [10000]}),
            ("jira.register_webhooks", {"url": "http://insecure", "webhooks": [{}]}),
            ("jira.register_webhooks", {"url": "https://ok.example", "webhooks": []}),
            ("jira.update_project", {"project_id_or_key": "PROJ"}),
            (
                "jira.set_project_feature",
                {"project_id_or_key": "P", "feature_key": "f", "state": "ON"},
            ),
            (
                "jira.remove_project_role_actor",
                {"project_id_or_key": "P", "role_id": 1},
            ),
            ("jira.add_project_role_actors", {"project_id_or_key": "P", "role_id": 1}),
            ("jira.move_version", {"version_id": "1", "position": "Middle"}),
            ("jira.find_assignable_users", {"query": "a"}),
            ("jira.find_users_with_permissions", {"permissions": ["EDIT_ISSUES"]}),
            ("jira.add_filter_share_permission", {"filter_id": "1", "type": "world"}),
            ("jira.set_default_share_scope", {"scope": "EVERYONE"}),
            ("jira.list_dashboards", {"filter": "all"}),
            ("jira.add_dashboard_gadget", {"dashboard_id": "1"}),
            (
                "jira.add_dashboard_gadget",
                {"dashboard_id": "1", "module_key": "m", "uri": "u"},
            ),
            (
                "jira.add_dashboard_gadget",
                {"dashboard_id": "1", "module_key": "m", "color": "pink"},
            ),
            ("jira.create_board", {"name": "b", "type": "agility", "filter_id": 1}),
            ("jira.list_board_sprints", {"board_id": 1, "state": ["done"]}),
            ("jira.toggle_board_feature", {"board_id": 1, "feature": "ESTIMATION"}),
            ("jira.update_sprint", {"sprint_id": 1}),
            ("jira.update_sprint", {"sprint_id": 1, "state": "started"}),
            ("jira.update_epic", {"epic_id_or_key": "P-5"}),
            ("jira.rank_epic", {"epic_id_or_key": "P-5"}),
            ("jira.rank_issues", {"issues": ["P-1"]}),
            (
                "jira.rank_issues",
                {"issues": ["P-1"], "rank_before_issue": "a", "rank_after_issue": "b"},
            ),
            (
                "jira.bulk_edit_issues",
                {"issue_ids_or_keys": ["P-1"], "selected_actions": ["x"]},
            ),
        ],
    )
    def test_rejects_bad_input_without_calling_jira(self, cap, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(cap, params, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_path_segments_are_escaped(self):
        session = fake_session([_ok({"key": "k", "value": 1})])
        _adapter_with(session).execute(
            "jira.get_issue_property",
            {"issue_id_or_key": "../../admin", "property_key": "a/b?c"},
            OAUTH_CREDS,
        )
        url = session.request.call_args.args[1]
        assert url == f"{PLATFORM}/issue/..%2F..%2Fadmin/properties/a%2Fb%3Fc"

    @pytest.mark.parametrize("value", ["..", ".", ""])
    def test_dot_path_segments_are_rejected(self, value):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "jira.delete_issue_property",
                {"issue_id_or_key": "PROJ-1", "property_key": value},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_remote_link_delete_prefers_link_id(self):
        session = fake_session([FakeResponse(204)])
        result = _adapter_with(session).execute(
            "jira.delete_remote_link",
            {"issue_id_or_key": "PROJ-1", "link_id": "7", "global_id": "g"},
            OAUTH_CREDS,
        )
        assert (
            session.request.call_args.args[1] == f"{PLATFORM}/issue/PROJ-1/remotelink/7"
        )
        assert result == {"deleted_link_id": "7"}

    def test_move_to_board_backlog_with_rank(self):
        session = fake_session([FakeResponse(204)])
        _adapter_with(session).execute(
            "jira.move_issues_to_backlog",
            {"issues": ["PROJ-1"], "board_id": 84, "rank_after_issue": "PROJ-2"},
            OAUTH_CREDS,
        )
        call = session.request.call_args
        assert call.args[1] == f"{AGILE}/backlog/84/issue"
        assert call.kwargs["json"] == {"issues": ["PROJ-1"], "rankAfterIssue": "PROJ-2"}

    def test_bulk_create_reports_partial_errors(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "issues": [{"key": "PROJ-1"}],
                        "errors": [{"failedElementNumber": 1, "status": 400}],
                    },
                )
            ]
        )
        result = _adapter_with(session).execute(
            "jira.bulk_create_issues",
            {
                "issues": [
                    {"project_id_or_key": "PROJ", "summary": "a", "issue_type": "Task"},
                    {"project_id_or_key": "PROJ", "summary": "b", "issue_type": "Nope"},
                ]
            },
            OAUTH_CREDS,
        )
        assert result["errors"][0]["failedElementNumber"] == 1

    def test_agile_404_maps_to_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"errorMessages": ["x"]})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "jira.get_sprint", {"sprint_id": 9}, OAUTH_CREDS
            )
        assert exc.value.code == NOT_FOUND


class TestFieldAdmin:
    def test_update_custom_field_requires_a_change(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "jira.update_custom_field", {"field_id": "customfield_1"}, OAUTH_CREDS
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_custom_field_context_path_is_escaped(self):
        session = fake_session([FakeResponse(204)])
        _adapter_with(session).execute(
            "jira.delete_custom_field_context",
            {"field_id": "../field", "context_id": "1?x=2"},
            OAUTH_CREDS,
        )
        assert session.request.call_args.args[1] == (
            f"{PLATFORM}/field/..%2Ffield/context/1%3Fx%3D2"
        )


class TestNotificationSchemes:
    def test_update_requires_a_change(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "jira.update_notification_scheme", {"scheme_id": "1"}, OAUTH_CREDS
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_missing_scheme_maps_to_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"errorMessages": ["x"]})])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "jira.get_notification_scheme", {"scheme_id": "9"}, OAUTH_CREDS
            )
        assert exc.value.code == NOT_FOUND


class TestWorkflowUsages:
    def test_token_page_without_usages(self):
        session = fake_session([_ok({"workflowId": "w1"})])
        result = _adapter_with(session).execute(
            "jira.list_workflow_project_usages", {"workflow_id": "w1"}, OAUTH_CREDS
        )
        assert result == {"projects": [], "next_page_token": None}

    def test_bulk_get_workflows_requires_a_selector(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("jira.bulk_get_workflows", {}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestIssueTypeProperties:
    def test_set_requires_value(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "jira.set_issue_type_property",
                {"issue_type_id": "1", "property_key": "k"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestPlans:
    def test_update_plan_sends_json_patch(self):
        session = fake_session([FakeResponse(204)])
        ops = [{"op": "replace", "path": "/name", "value": "Q3"}]
        result = _adapter_with(session).execute(
            "jira.update_plan", {"plan_id": 7, "operations": ops}, OAUTH_CREDS
        )
        call = session.request.call_args
        assert call.args[1] == f"{PLATFORM}/plans/plan/7"
        assert call.kwargs["json"] == ops
        assert call.kwargs["headers"]["Content-Type"] == "application/json-patch+json"
        assert result == {"updated_plan_id": 7}

    def test_cursor_page_last(self):
        session = fake_session(
            [_ok({"values": [], "nextPageCursor": "", "last": True, "total": 0})]
        )
        result = _adapter_with(session).execute("jira.list_plans", {}, OAUTH_CREDS)
        assert result == {"plans": [], "next_cursor": None, "is_last": True, "total": 0}


class TestAgentSessions:
    def test_uniform_requires_client_mutation_id(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "jira.start_agent_sessions_uniform",
                {"agent_id": "a", "issue_ids": ["1"]},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestAttachmentTransfer:
    def test_add_attachment_sends_multipart(self):
        session = fake_session([_ok([{"id": "a9", "filename": "notes.txt"}])])
        result = _adapter_with(session).execute(
            "jira.add_attachment",
            {
                "issue_id_or_key": "PROJ-1",
                "file": base64.b64encode(b"hello").decode(),
                "filename": "notes.txt",
                "content_type": "text/plain",
            },
            OAUTH_CREDS,
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{PLATFORM}/issue/PROJ-1/attachments")
        assert call.kwargs["files"] == {"file": ("notes.txt", b"hello", "text/plain")}
        assert "json" not in call.kwargs
        assert call.kwargs["headers"]["X-Atlassian-Token"] == "no-check"
        assert "Content-Type" not in call.kwargs["headers"]
        assert result == {"attachments": [{"id": "a9", "filename": "notes.txt"}]}

    def test_add_attachment_defaults_filename_and_type(self):
        session = fake_session([_ok([])])
        _adapter_with(session).execute(
            "jira.add_attachment",
            {"issue_id_or_key": "PROJ-1", "file": base64.b64encode(b"x").decode()},
            OAUTH_CREDS,
        )
        assert session.request.call_args.kwargs["files"] == {
            "file": ("attachment", b"x", "application/octet-stream")
        }

    @pytest.mark.parametrize(
        "file",
        ["not base64!", base64.b64encode(b"x" * (2 * 1024 * 1024 + 1)).decode()],
    )
    def test_add_attachment_rejects_bad_content(self, file):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "jira.add_attachment",
                {"issue_id_or_key": "PROJ-1", "file": file},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_get_attachment_content(self):
        session = fake_session(
            {
                ("GET", "/attachment/a1"): _ok(
                    {
                        "id": "a1",
                        "filename": "f.png",
                        "mimeType": "image/png",
                        "size": 4,
                    }
                ),
                ("GET", "/attachment/content/a1"): FakeResponse(
                    200, content=b"\x89PNG"
                ),
            }
        )
        result = _adapter_with(session).execute(
            "jira.get_attachment_content", {"attachment_id": "a1"}, OAUTH_CREDS
        )
        call = session.request.call_args
        assert call.args == ("GET", f"{PLATFORM}/attachment/content/a1")
        assert call.kwargs["params"] == {"redirect": "false"}
        assert call.kwargs["headers"]["Accept"] == "*/*"
        assert result == {
            "attachment_id": "a1",
            "filename": "f.png",
            "mime_type": "image/png",
            "size": 4,
            "content_base64": base64.b64encode(b"\x89PNG").decode(),
        }

    def test_get_attachment_content_rejects_large_file(self):
        session = fake_session(
            [_ok({"id": "a1", "filename": "big.zip", "size": 50 * 1024 * 1024})]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "jira.get_attachment_content", {"attachment_id": "a1"}, OAUTH_CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 1

    def test_get_attachment_thumbnail(self):
        session = fake_session(
            [FakeResponse(200, content=b"GIF8", headers={"Content-Type": "image/gif"})]
        )
        result = _adapter_with(session).execute(
            "jira.get_attachment_thumbnail",
            {
                "attachment_id": "a1",
                "width": 64,
                "height": 48,
                "fallback_to_default": False,
            },
            OAUTH_CREDS,
        )
        call = session.request.call_args
        assert call.args == ("GET", f"{PLATFORM}/attachment/thumbnail/a1")
        assert call.kwargs["params"] == {
            "redirect": "false",
            "width": "64",
            "height": "48",
            "fallbackToDefault": "false",
        }
        assert result == {
            "attachment_id": "a1",
            "mime_type": "image/gif",
            "size": 4,
            "content_base64": base64.b64encode(b"GIF8").decode(),
        }


class TestSchemaMatchesHandlerBounds:
    @pytest.mark.parametrize(
        "cap,default,maximum",
        [
            ("jira.list_workflow_transition_rules", "10", "50"),
            ("jira.list_dashboards", "20", "1000"),
            ("jira.find_users_for_picker", "50", "1000"),
            ("jira.find_users_and_groups", "50", "1000"),
            ("jira.find_groups", "50", "1000"),
            ("jira.list_all_users_default", "50", "1000"),
            ("jira.list_failed_webhooks", "100", "100"),
        ],
    )
    def test_max_results_bounds(self, cap, default, maximum):
        from capabilities import CAPABILITIES

        prop = next(
            c["parameter_schema"]["properties"]["max_results"]
            for c in CAPABILITIES
            if c["capability_id"] == cap
        )
        assert (str(prop["default"]), str(prop["maximum"])) == (default, maximum)
        required = {
            "jira.find_users_for_picker": {"query": "a"},
            "jira.find_users_and_groups": {"query": "a"},
            "jira.list_workflow_transition_rules": {"types": ["postfunction"]},
        }.get(cap, {})
        sent = []
        for extra in ({}, {"max_results": 100000}):
            session = fake_session([_ok({"values": [], "users": [], "groups": []})])
            _adapter_with(session).execute(cap, {**required, **extra}, OAUTH_CREDS)
            sent.append(session.request.call_args.kwargs["params"]["maxResults"])
        assert sent == [default, maximum]

    def test_suggest_priority_scheme_mappings_clamps(self):
        session = fake_session([_ok({"values": []})])
        _adapter_with(session).execute(
            "jira.suggest_priority_scheme_mappings",
            {"scheme_id": 1, "max_results": 5000},
            OAUTH_CREDS,
        )
        assert session.request.call_args.kwargs["json"]["maxResults"] == 100


class TestArrayItemSchemas:
    @staticmethod
    def _items(cap, prop):
        from capabilities import CAPABILITIES

        schema = next(
            c["parameter_schema"] for c in CAPABILITIES if c["capability_id"] == cap
        )
        return schema["properties"][prop]["items"]

    @pytest.mark.parametrize(
        "cap,prop,required",
        [
            (
                "jira.bulk_create_issues",
                "issues",
                ["project_id_or_key", "summary", "issue_type"],
            ),
            (
                "jira.bulk_transition_issues",
                "transitions",
                ["issue_ids_or_keys", "transition_id"],
            ),
            ("jira.check_permissions", "project_permissions", ["permissions"]),
            ("jira.register_webhooks", "webhooks", ["events", "jql_filter"]),
            ("jira.update_dashboard", "share_permissions", ["type"]),
            ("jira.create_filter", "edit_permissions", ["type"]),
        ],
    )
    def test_items_declare_required_fields(self, cap, prop, required):
        items = self._items(cap, prop)
        assert items["required"] == required
        assert set(required) <= set(items["properties"])

    def test_bulk_create_binds_project_allowlist(self):
        items = self._items("jira.bulk_create_issues", "issues")
        assert items["properties"]["project_id_or_key"]["x-enum-from"] == (
            "jira.list_projects"
        )
