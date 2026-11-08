"""Tests for the Linear adapter."""

import pytest
from adapter import API_URL, LinearAdapter
from capabilities import CAPABILITIES
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from clawband_connector.testing import FakeResponse, fake_session


OAUTH_CREDS = {"access_token": "oauth-token"}
KEY_CREDS = {"api_key": "lin_api_xyz"}


def _adapter_with(session) -> LinearAdapter:
    adapter = LinearAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url="",
        session=bound,
        max_retries=0,
        backoff_base=0,
        backoff_max=0,
    )
    return adapter


# ── HTTP / GraphQL error mapping ─────────────────────────────────


class TestGraphQLErrors:
    def test_401_raises_invalid_token(self):
        adapter = _adapter_with(fake_session([FakeResponse(401, json_body={})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.list_teams", {}, OAUTH_CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_429_raises_rate_limited(self):
        adapter = _adapter_with(fake_session([FakeResponse(429, json_body={})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.list_teams", {}, OAUTH_CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_raises_upstream(self):
        adapter = _adapter_with(fake_session([FakeResponse(500, json_body={})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.list_teams", {}, OAUTH_CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_graphql_authentication_error(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "errors": [
                            {
                                "message": "Authentication required",
                                "extensions": {"code": "AUTHENTICATION_ERROR"},
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.list_teams", {}, OAUTH_CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_graphql_ratelimited_extension(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "errors": [
                            {
                                "message": "you are being rate limited",
                                "extensions": {"type": "ratelimited"},
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.list_teams", {}, OAUTH_CREDS)
        assert exc.value.code == RATE_LIMITED

    def test_graphql_not_found(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"errors": [{"message": "Entity not found"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.list_teams", {}, OAUTH_CREDS)
        assert exc.value.code == NOT_FOUND

    def test_graphql_other_error_upstream(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"errors": [{"message": "Something weird went wrong"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.list_teams", {}, OAUTH_CREDS)
        assert exc.value.code == UPSTREAM_ERROR

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.nope", {}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_credentials(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.list_teams", {}, {})
        assert exc.value.code == INVALID_TOKEN


# ── Auth header shape ────────────────────────────────────────────


class TestAuthHeaders:
    def test_oauth_uses_bearer_prefix(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"teams": {"nodes": []}}})]
        )
        adapter = _adapter_with(session)
        adapter.execute("linear.list_teams", {}, OAUTH_CREDS)
        headers = session.request.call_args[1]["headers"]
        assert headers["Authorization"] == "Bearer oauth-token"

    def test_personal_key_has_no_prefix(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"teams": {"nodes": []}}})]
        )
        adapter = _adapter_with(session)
        adapter.execute("linear.list_teams", {}, KEY_CREDS)
        headers = session.request.call_args[1]["headers"]
        assert headers["Authorization"] == "lin_api_xyz"


# ── Capabilities ─────────────────────────────────────────────────


class TestListTeams:
    def test_returns_teams(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "teams": {
                                "nodes": [
                                    {"id": "t1", "key": "ENG", "name": "Engineering"}
                                ],
                                "pageInfo": {"hasNextPage": False, "endCursor": None},
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("linear.list_teams", {"limit": 10}, OAUTH_CREDS)
        assert len(result["teams"]) == 1
        assert result["teams"][0]["key"] == "ENG"


class TestListProjects:
    def test_workspace_scope(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {"projects": {"nodes": [{"id": "p1", "name": "Q3"}]}}
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("linear.list_projects", {}, OAUTH_CREDS)
        assert result["projects"][0]["id"] == "p1"
        sent = session.request.call_args[1]["json"]
        assert "team_id" not in (sent.get("variables") or {})

    def test_team_scope(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "team": {
                                "projects": {"nodes": [{"id": "p2", "name": "Roadmap"}]}
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("linear.list_projects", {"team_id": "t1"}, OAUTH_CREDS)
        assert result["projects"][0]["id"] == "p2"
        assert session.request.call_args[1]["json"]["variables"]["team_id"] == "t1"

    def test_team_not_found(self):
        session = fake_session([FakeResponse(200, json_body={"data": {"team": None}})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.list_projects", {"team_id": "missing"}, OAUTH_CREDS)
        assert exc.value.code == NOT_FOUND


class TestListIssues:
    def test_builds_filter(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "issues": {"nodes": [{"id": "i1", "identifier": "ENG-1"}]}
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "linear.list_issues",
            {
                "team_id": "t1",
                "project_id": "p1",
                "state_id": "s1",
                "assignee_id": "u1",
            },
            OAUTH_CREDS,
        )
        sent = session.request.call_args[1]["json"]["variables"]
        assert sent["filter"]["team"]["id"]["eq"] == "t1"
        assert sent["filter"]["project"]["id"]["eq"] == "p1"
        assert sent["filter"]["state"]["id"]["eq"] == "s1"
        assert sent["filter"]["assignee"]["id"]["eq"] == "u1"

    def test_no_filter_when_unfiltered(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"issues": {"nodes": []}}})]
        )
        adapter = _adapter_with(session)
        adapter.execute("linear.list_issues", {}, OAUTH_CREDS)
        sent = session.request.call_args[1]["json"]["variables"]
        assert "filter" not in sent


class TestGetIssue:
    def test_returns_issue(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "issue": {
                                "id": "i1",
                                "identifier": "ENG-1",
                                "title": "Bug",
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("linear.get_issue", {"issue_id": "ENG-1"}, OAUTH_CREDS)
        assert result["issue"]["identifier"] == "ENG-1"

    def test_not_found(self):
        session = fake_session([FakeResponse(200, json_body={"data": {"issue": None}})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.get_issue", {"issue_id": "x"}, OAUTH_CREDS)
        assert exc.value.code == NOT_FOUND

    def test_missing_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.get_issue", {}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST


class TestCreateIssue:
    def test_creates_issue(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "issueCreate": {
                                "success": True,
                                "issue": {
                                    "id": "i1",
                                    "identifier": "ENG-2",
                                    "title": "New",
                                },
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.create_issue",
            {
                "team_id": "t1",
                "title": "New",
                "description": "details",
                "priority": 2,
                "label_ids": ["l1", "l2"],
            },
            OAUTH_CREDS,
        )
        assert result["issue"]["identifier"] == "ENG-2"
        sent_input = session.request.call_args[1]["json"]["variables"]["input"]
        assert sent_input == {
            "teamId": "t1",
            "title": "New",
            "description": "details",
            "priority": 2,
            "labelIds": ["l1", "l2"],
        }

    def test_success_false_raises(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {"issueCreate": {"success": False, "issue": None}}
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.create_issue", {"team_id": "t1", "title": "x"}, OAUTH_CREDS
            )
        assert exc.value.code == UPSTREAM_ERROR

    def test_missing_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.create_issue", {"team_id": "t1"}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST


class TestUpdateIssue:
    def test_updates(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "issueUpdate": {
                                "success": True,
                                "issue": {
                                    "id": "i1",
                                    "identifier": "ENG-3",
                                    "title": "Renamed",
                                },
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.update_issue",
            {"issue_id": "i1", "title": "Renamed", "state_id": "s2"},
            OAUTH_CREDS,
        )
        assert result["issue"]["title"] == "Renamed"
        sent = session.request.call_args[1]["json"]["variables"]
        assert sent["id"] == "i1"
        assert sent["input"] == {"title": "Renamed", "stateId": "s2"}

    def test_no_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.update_issue", {"issue_id": "i1"}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.update_issue", {"title": "x"}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListWorkflowStates:
    def test_returns_states(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "team": {
                                "states": {
                                    "nodes": [
                                        {
                                            "id": "s1",
                                            "name": "Todo",
                                            "type": "unstarted",
                                        },
                                        {
                                            "id": "s2",
                                            "name": "In Progress",
                                            "type": "started",
                                        },
                                    ]
                                }
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.list_workflow_states", {"team_id": "t1"}, OAUTH_CREDS
        )
        assert len(result["workflow_states"]) == 2
        assert result["workflow_states"][1]["name"] == "In Progress"

    def test_missing_team_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.list_workflow_states", {}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST


class TestListUsers:
    def test_active_filter_default(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"users": {"nodes": []}}})]
        )
        adapter = _adapter_with(session)
        adapter.execute("linear.list_users", {}, OAUTH_CREDS)
        sent = session.request.call_args[1]["json"]["variables"]
        assert sent["filter"] == {"active": {"eq": True}}

    def test_include_disabled(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"users": {"nodes": []}}})]
        )
        adapter = _adapter_with(session)
        adapter.execute("linear.list_users", {"include_disabled": True}, OAUTH_CREDS)
        sent = session.request.call_args[1]["json"]["variables"]
        assert "filter" not in sent

    def test_include_archived_sends_include_flags(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"users": {"nodes": []}}})]
        )
        adapter = _adapter_with(session)
        adapter.execute("linear.list_users", {"include_archived": True}, OAUTH_CREDS)
        sent = session.request.call_args[1]["json"]
        assert "includeDisabled: $includeDisabled" in sent["query"]
        assert sent["variables"] == {
            "first": 50,
            "includeDisabled": True,
            "includeArchived": True,
        }


_PAGED_LISTS = [
    ("linear.list_users", {}, ["users"], "users", {}),
    (
        "linear.list_workflow_states",
        {"team_id": "t1"},
        ["team", "states"],
        "workflow_states",
        {"team_id": "t1"},
    ),
    ("linear.list_labels", {}, ["issueLabels"], "labels", {}),
    (
        "linear.list_labels",
        {"team_id": "t1"},
        ["team", "labels"],
        "labels",
        {"team_id": "t1"},
    ),
    (
        "linear.list_cycles",
        {"team_id": "t1"},
        ["team", "cycles"],
        "cycles",
        {"team_id": "t1"},
    ),
    (
        "linear.list_project_milestones",
        {"project_id": "p1"},
        ["project", "projectMilestones"],
        "milestones",
        {"id": "p1"},
    ),
    ("linear.list_documents", {}, ["documents"], "documents", {}),
    (
        "linear.list_documents",
        {"project_id": "p1"},
        ["project", "documents"],
        "documents",
        {"id": "p1"},
    ),
    (
        "linear.list_comments",
        {"issue_id": "ENG-1"},
        ["issue", "comments"],
        "comments",
        {"id": "ENG-1"},
    ),
    (
        "linear.list_attachments",
        {"issue_id": "ENG-1"},
        ["issue", "attachments"],
        "attachments",
        {"id": "ENG-1"},
    ),
]


def _nest(path: list, leaf: dict) -> dict:
    for key in reversed(path):
        leaf = {key: leaf}
    return leaf


class TestPagedLists:
    @pytest.mark.parametrize("capability,params,path,key,id_vars", _PAGED_LISTS)
    def test_sends_first_and_after(self, capability, params, path, key, id_vars):
        page_info = {"hasNextPage": True, "endCursor": "c2"}
        result, session = _run(
            capability,
            {**params, "first": 7, "after": "c1"},
            _nest(path, {"nodes": [{"id": "n1"}], "pageInfo": page_info}),
        )
        sent = _sent(session)
        assert f"{path[-1]}(" in sent["query"]
        assert "after: $after" in sent["query"]
        assert "pageInfo { hasNextPage endCursor }" in sent["query"]
        variables = {k: v for k, v in sent["variables"].items() if k != "filter"}
        assert variables == {**id_vars, "first": 7, "after": "c1"}
        assert result[key] == [{"id": "n1"}]
        assert result["page_info"] == page_info

    @pytest.mark.parametrize("capability,params,path,key,id_vars", _PAGED_LISTS)
    def test_limit_is_alias_for_first(self, capability, params, path, key, id_vars):
        _, session = _run(
            capability, {**params, "limit": 9}, _nest(path, {"nodes": []})
        )
        variables = _sent(session)["variables"]
        assert variables["first"] == 9
        assert "after" not in variables


class TestCreateComment:
    def test_creates_comment(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "commentCreate": {
                                "success": True,
                                "comment": {"id": "c1", "body": "hi"},
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.create_comment",
            {"issue_id": "i1", "body": "hi"},
            OAUTH_CREDS,
        )
        assert result["comment"]["id"] == "c1"

    def test_missing_body(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.create_comment", {"issue_id": "i1"}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSearchIssues:
    def test_searches(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "searchIssues": {
                                "nodes": [
                                    {
                                        "id": "i1",
                                        "identifier": "ENG-5",
                                        "title": "Match",
                                    }
                                ]
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.search_issues", {"term": "deploy"}, OAUTH_CREDS
        )
        assert result["issues"][0]["identifier"] == "ENG-5"
        sent = session.request.call_args[1]["json"]["variables"]
        assert sent["term"] == "deploy"
        assert "filter" not in sent

    def test_team_scoped(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": {"searchIssues": {"nodes": []}}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "linear.search_issues", {"term": "x", "team_id": "t1"}, OAUTH_CREDS
        )
        sent = session.request.call_args[1]["json"]
        assert sent["variables"]["teamId"] == "t1"
        assert "filter" not in sent["variables"]
        assert "searchIssues(" in sent["query"]
        assert "issueSearch" not in sent["query"]

    def test_missing_term(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.search_issues", {}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST


class TestPriorityLabel:
    """Canonical priority labels surface alongside Linear's native int.
    Linear scale: 0=None, 1=urgent, 2=high, 3=normal, 4=low. We override
    Linear's own `priorityLabel` (which uses "Urgent"/"Medium"/etc.) so the
    label format matches sibling task connectors."""

    @pytest.mark.parametrize(
        "native,expected",
        [
            (0, "none"),
            (1, "urgent"),
            (2, "high"),
            (3, "normal"),
            (4, "low"),
            ("1", "urgent"),
            (None, None),
            (5, None),
            ("garbage", None),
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
                        "data": {
                            "issue": {
                                "id": "i1",
                                "identifier": "ENG-1",
                                "priority": 1,
                                "priorityLabel": "Urgent",
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("linear.get_issue", {"issue_id": "i1"}, OAUTH_CREDS)
        assert result["issue"]["priority_label"] == "urgent"

    def test_get_issue_priority_none(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "issue": {
                                "id": "i1",
                                "identifier": "ENG-1",
                                "priority": 0,
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("linear.get_issue", {"issue_id": "i1"}, OAUTH_CREDS)
        assert result["issue"]["priority_label"] == "none"

    def test_list_issues_labels_each_issue(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "issues": {
                                "nodes": [
                                    {"id": "i1", "priority": 1},
                                    {"id": "i2", "priority": 3},
                                    {"id": "i3", "priority": 4},
                                ]
                            }
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("linear.list_issues", {}, OAUTH_CREDS)
        assert result["issues"][0]["priority_label"] == "urgent"
        assert result["issues"][1]["priority_label"] == "normal"
        assert result["issues"][2]["priority_label"] == "low"

    def test_search_issues_labels_each(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "searchIssues": {"nodes": [{"id": "i1", "priority": 2}]}
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("linear.search_issues", {"term": "bug"}, OAUTH_CREDS)
        assert result["issues"][0]["priority_label"] == "high"


def _gql_ok(data: dict) -> FakeResponse:
    return FakeResponse(200, json_body={"data": data})


class TestViewer:
    def test_returns_viewer(self):
        session = fake_session([_gql_ok({"viewer": {"id": "u1", "email": "a@b"}})])
        adapter = _adapter_with(session)
        result = adapter.execute("linear.viewer", {}, OAUTH_CREDS)
        assert result["viewer"]["id"] == "u1"


class TestVerify:
    def test_verify_issues_one_viewer_query(self):
        session = fake_session([_gql_ok({"viewer": {"id": "u1"}})])
        adapter = _adapter_with(session)

        result = adapter.verify(OAUTH_CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "linear.viewer"
        assert session.request.call_count == 1
        assert session.request.call_args.args == ("POST", API_URL)
        assert "viewer" in session.request.call_args.kwargs["json"]["query"]

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={})])
        adapter = _adapter_with(session)

        result = adapter.verify(OAUTH_CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_not_destructive(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "linear.viewer")
        assert not cap.get("destructive", False)


class TestProjectMutations:
    def test_get_project(self):
        session = fake_session([_gql_ok({"project": {"id": "p1", "name": "P"}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.get_project", {"project_id": "p1"}, OAUTH_CREDS
        )
        assert result["project"]["id"] == "p1"

    def test_get_project_missing(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.get_project", {}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_project_not_found(self):
        session = fake_session([_gql_ok({"project": None})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.get_project", {"project_id": "missing"}, OAUTH_CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_create_project(self):
        session = fake_session(
            [_gql_ok({"projectCreate": {"success": True, "project": {"id": "p1"}}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.create_project",
            {"name": "P", "team_ids": ["t1"]},
            OAUTH_CREDS,
        )
        assert result["project"]["id"] == "p1"

    def test_create_project_requires_name_and_team_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.create_project", {"name": "P"}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update_project(self):
        session = fake_session(
            [_gql_ok({"projectUpdate": {"success": True, "project": {"id": "p1"}}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.update_project",
            {"project_id": "p1", "name": "N"},
            OAUTH_CREDS,
        )
        assert result["project"]["id"] == "p1"

    def test_update_project_no_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.update_project", {"project_id": "p1"}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_archive_project(self):
        session = fake_session(
            [_gql_ok({"projectArchive": {"success": True, "entity": {"id": "p1"}}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.archive_project",
            {"project_id": "p1"},
            OAUTH_CREDS,
        )
        assert result["archived_project_id"] == "p1"


class TestIssueMutations:
    def test_archive_issue(self):
        session = fake_session([_gql_ok({"issueArchive": {"success": True}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.archive_issue",
            {"issue_id": "i1"},
            OAUTH_CREDS,
        )
        assert result["archived_issue_id"] == "i1"

    def test_add_label(self):
        session = fake_session([_gql_ok({"issueAddLabel": {"success": True}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.add_label_to_issue",
            {"issue_id": "i1", "label_id": "lbl1"},
            OAUTH_CREDS,
        )
        assert result["issue_id"] == "i1"
        assert result["label_id"] == "lbl1"

    def test_remove_label(self):
        session = fake_session([_gql_ok({"issueRemoveLabel": {"success": True}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.remove_label_from_issue",
            {"issue_id": "i1", "label_id": "lbl1"},
            OAUTH_CREDS,
        )
        assert result["label_id"] == "lbl1"

    def test_subscribe_issue(self):
        session = fake_session([_gql_ok({"issueSubscribe": {"success": True}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.subscribe_issue",
            {"issue_id": "i1"},
            OAUTH_CREDS,
        )
        assert result["subscribed_issue_id"] == "i1"

    def test_unsubscribe_issue(self):
        session = fake_session([_gql_ok({"issueUnsubscribe": {"success": True}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.unsubscribe_issue",
            {"issue_id": "i1"},
            OAUTH_CREDS,
        )
        assert result["unsubscribed_issue_id"] == "i1"


class TestLabels:
    def test_list_labels_workspace(self):
        session = fake_session(
            [_gql_ok({"issueLabels": {"nodes": [{"id": "lbl1", "name": "bug"}]}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("linear.list_labels", {}, OAUTH_CREDS)
        assert result["labels"][0]["id"] == "lbl1"

    def test_list_labels_team(self):
        session = fake_session(
            [_gql_ok({"team": {"labels": {"nodes": [{"id": "lbl1", "name": "bug"}]}}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("linear.list_labels", {"team_id": "t1"}, OAUTH_CREDS)
        assert result["labels"][0]["name"] == "bug"

    def test_create_label(self):
        session = fake_session(
            [
                _gql_ok(
                    {
                        "issueLabelCreate": {
                            "success": True,
                            "issueLabel": {"id": "lbl1", "name": "bug"},
                        }
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.create_label",
            {"name": "bug", "team_id": "t1", "color": "#f00"},
            OAUTH_CREDS,
        )
        assert result["label"]["id"] == "lbl1"


class TestGetUserAndCycles:
    def test_get_user(self):
        session = fake_session([_gql_ok({"user": {"id": "u1", "name": "Alice"}})])
        adapter = _adapter_with(session)
        result = adapter.execute("linear.get_user", {"user_id": "u1"}, OAUTH_CREDS)
        assert result["user"]["name"] == "Alice"

    def test_list_cycles(self):
        session = fake_session(
            [
                _gql_ok(
                    {"team": {"cycles": {"nodes": [{"id": "c1", "name": "Cycle 1"}]}}}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("linear.list_cycles", {"team_id": "t1"}, OAUTH_CREDS)
        assert result["cycles"][0]["id"] == "c1"

    def test_list_project_milestones(self):
        session = fake_session(
            [
                _gql_ok(
                    {
                        "project": {
                            "projectMilestones": {"nodes": [{"id": "m1", "name": "M1"}]}
                        }
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.list_project_milestones",
            {"project_id": "p1"},
            OAUTH_CREDS,
        )
        assert result["milestones"][0]["id"] == "m1"

    def test_list_documents(self):
        session = fake_session(
            [_gql_ok({"documents": {"nodes": [{"id": "d1", "title": "Doc"}]}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("linear.list_documents", {}, OAUTH_CREDS)
        assert result["documents"][0]["id"] == "d1"

    def test_list_documents_by_project(self):
        session = fake_session(
            [
                _gql_ok(
                    {
                        "project": {
                            "documents": {"nodes": [{"id": "d1", "title": "Doc"}]}
                        }
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.list_documents", {"project_id": "p1"}, OAUTH_CREDS
        )
        assert result["documents"][0]["id"] == "d1"


class TestCommentsExtra:
    def test_list_comments(self):
        session = fake_session(
            [_gql_ok({"issue": {"comments": {"nodes": [{"id": "c1", "body": "hi"}]}}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.list_comments", {"issue_id": "i1"}, OAUTH_CREDS
        )
        assert result["comments"][0]["id"] == "c1"

    def test_update_comment(self):
        session = fake_session(
            [
                _gql_ok(
                    {
                        "commentUpdate": {
                            "success": True,
                            "comment": {"id": "c1", "body": "edited"},
                        }
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.update_comment",
            {"comment_id": "c1", "body": "edited"},
            OAUTH_CREDS,
        )
        assert result["comment"]["body"] == "edited"

    def test_delete_comment(self):
        session = fake_session([_gql_ok({"commentDelete": {"success": True}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.delete_comment",
            {"comment_id": "c1"},
            OAUTH_CREDS,
        )
        assert result["deleted_comment_id"] == "c1"


class TestAttachments:
    def test_list(self):
        session = fake_session(
            [
                _gql_ok(
                    {
                        "issue": {
                            "attachments": {
                                "nodes": [{"id": "a1", "title": "T", "url": "u"}]
                            }
                        }
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.list_attachments", {"issue_id": "i1"}, OAUTH_CREDS
        )
        assert result["attachments"][0]["id"] == "a1"

    def test_create(self):
        session = fake_session(
            [
                _gql_ok(
                    {
                        "attachmentCreate": {
                            "success": True,
                            "attachment": {"id": "a1", "title": "T", "url": "u"},
                        }
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.create_attachment",
            {"issue_id": "i1", "url": "u", "title": "T"},
            OAUTH_CREDS,
        )
        assert result["attachment"]["id"] == "a1"

    def test_delete(self):
        session = fake_session([_gql_ok({"attachmentDelete": {"success": True}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "linear.delete_attachment",
            {"attachment_id": "a1"},
            OAUTH_CREDS,
        )
        assert result["deleted_attachment_id"] == "a1"


# ── Coverage expansion ──────────────────────────────────────────


def _sent(session, index: int = -1) -> dict:
    return session.request.call_args_list[index][1]["json"]


def _run(capability: str, params: dict, *responses: dict):
    session = fake_session([_gql_ok(r) for r in responses])
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, OAUTH_CREDS)
    return result, session


_ID_MUTATIONS = [
    ("linear.unarchive_issue", "issue_id", "issueUnarchive", "unarchived_issue_id"),
    ("linear.delete_issue_relation", "relation_id", "issueRelationDelete", None),
    ("linear.delete_reaction", "reaction_id", "reactionDelete", "deleted_reaction_id"),
    ("linear.delete_label", "label_id", "issueLabelDelete", "deleted_label_id"),
    (
        "linear.archive_workflow_state",
        "state_id",
        "workflowStateArchive",
        "archived_state_id",
    ),
    ("linear.delete_team", "team_id", "teamDelete", "deleted_team_id"),
    ("linear.unarchive_team", "team_id", "teamUnarchive", "unarchived_team_id"),
    ("linear.archive_cycle", "cycle_id", "cycleArchive", "archived_cycle_id"),
    ("linear.delete_project", "project_id", "projectDelete", "deleted_project_id"),
    (
        "linear.unarchive_project",
        "project_id",
        "projectUnarchive",
        "unarchived_project_id",
    ),
    (
        "linear.delete_project_label",
        "label_id",
        "projectLabelDelete",
        "deleted_project_label_id",
    ),
    (
        "linear.delete_project_milestone",
        "milestone_id",
        "projectMilestoneDelete",
        "deleted_milestone_id",
    ),
    (
        "linear.archive_project_update",
        "update_id",
        "projectUpdateArchive",
        "archived_update_id",
    ),
    (
        "linear.unarchive_project_update",
        "update_id",
        "projectUpdateUnarchive",
        "unarchived_update_id",
    ),
    (
        "linear.delete_project_relation",
        "relation_id",
        "projectRelationDelete",
        "deleted_relation_id",
    ),
    (
        "linear.archive_project_status",
        "status_id",
        "projectStatusArchive",
        "archived_status_id",
    ),
    (
        "linear.unarchive_project_status",
        "status_id",
        "projectStatusUnarchive",
        "unarchived_status_id",
    ),
    ("linear.delete_document", "document_id", "documentDelete", "deleted_document_id"),
    (
        "linear.unarchive_document",
        "document_id",
        "documentUnarchive",
        "unarchived_document_id",
    ),
    (
        "linear.archive_initiative",
        "initiative_id",
        "initiativeArchive",
        "archived_initiative_id",
    ),
    (
        "linear.unarchive_initiative",
        "initiative_id",
        "initiativeUnarchive",
        "unarchived_initiative_id",
    ),
    (
        "linear.delete_initiative",
        "initiative_id",
        "initiativeDelete",
        "deleted_initiative_id",
    ),
    (
        "linear.archive_initiative_update",
        "update_id",
        "initiativeUpdateArchive",
        "archived_update_id",
    ),
    (
        "linear.unarchive_initiative_update",
        "update_id",
        "initiativeUpdateUnarchive",
        "unarchived_update_id",
    ),
    (
        "linear.archive_notification",
        "notification_id",
        "notificationArchive",
        "archived_notification_id",
    ),
    (
        "linear.unarchive_notification",
        "notification_id",
        "notificationUnarchive",
        "unarchived_notification_id",
    ),
    ("linear.delete_custom_view", "view_id", "customViewDelete", "deleted_view_id"),
    ("linear.delete_favorite", "favorite_id", "favoriteDelete", "deleted_favorite_id"),
    ("linear.delete_template", "template_id", "templateDelete", "deleted_template_id"),
    ("linear.delete_emoji", "emoji_id", "emojiDelete", "deleted_emoji_id"),
    (
        "linear.delete_initiative_label",
        "label_id",
        "initiativeLabelDelete",
        "deleted_initiative_label_id",
    ),
    (
        "linear.delete_initiative_relation",
        "relation_id",
        "initiativeRelationDelete",
        "deleted_relation_id",
    ),
    ("linear.suspend_user", "user_id", "userSuspend", "suspended_user_id"),
    ("linear.unsuspend_user", "user_id", "userUnsuspend", "unsuspended_user_id"),
    ("linear.delete_webhook", "webhook_id", "webhookDelete", "deleted_webhook_id"),
    (
        "linear.delete_organization_invite",
        "invite_id",
        "organizationInviteDelete",
        "deleted_invite_id",
    ),
    (
        "linear.resend_organization_invite",
        "invite_id",
        "resendOrganizationInvite",
        "resent_invite_id",
    ),
    (
        "linear.archive_release_stage",
        "stage_id",
        "releaseStageArchive",
        "archived_stage_id",
    ),
    (
        "linear.unarchive_release_stage",
        "stage_id",
        "releaseStageUnarchive",
        "unarchived_stage_id",
    ),
    (
        "linear.delete_release_note",
        "release_note_id",
        "releaseNoteDelete",
        "deleted_release_note_id",
    ),
    (
        "linear.delete_triage_responsibility",
        "responsibility_id",
        "triageResponsibilityDelete",
        "deleted_responsibility_id",
    ),
    (
        "linear.delete_email_intake_address",
        "intake_address_id",
        "emailIntakeAddressDelete",
        "deleted_intake_address_id",
    ),
    (
        "linear.delete_external_link",
        "link_id",
        "entityExternalLinkDelete",
        "deleted_link_id",
    ),
    (
        "linear.archive_integration",
        "integration_id",
        "integrationArchive",
        "archived_integration_id",
    ),
    (
        "linear.delete_integration_template",
        "integration_template_id",
        "integrationTemplateDelete",
        "deleted_integration_template_id",
    ),
    ("linear.delete_agent_skill", "skill_id", "agentSkillDelete", "deleted_skill_id"),
]


class TestIdMutations:
    @pytest.mark.parametrize("capability,param,op,result_key", _ID_MUTATIONS)
    def test_sends_id_and_shapes_result(self, capability, param, op, result_key):
        result, session = _run(capability, {param: "x1"}, {op: {"success": True}})
        sent = _sent(session)
        assert f"{op}(id: $id)" in sent["query"]
        assert sent["query"].lstrip().startswith("mutation")
        assert sent["variables"] == {"id": "x1"}
        expected_key = result_key or "deleted_relation_id"
        assert result[expected_key] == "x1"

    @pytest.mark.parametrize("capability,param,op,result_key", _ID_MUTATIONS)
    def test_missing_id_is_bad_request(self, capability, param, op, result_key):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("capability,param,op,result_key", _ID_MUTATIONS)
    def test_success_false_is_upstream(self, capability, param, op, result_key):
        session = fake_session([_gql_ok({op: {"success": False}})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {param: "x1"}, OAUTH_CREDS)
        assert exc.value.code == UPSTREAM_ERROR


_FETCHES = [
    ("linear.get_issue_relation", "relation_id", "issueRelation", "relation"),
    ("linear.get_comment", "comment_id", "comment", "comment"),
    ("linear.get_label", "label_id", "issueLabel", "label"),
    ("linear.get_workflow_state", "state_id", "workflowState", "workflow_state"),
    ("linear.get_team", "team_id", "team", "team"),
    ("linear.get_cycle", "cycle_id", "cycle", "cycle"),
    ("linear.get_project_label", "label_id", "projectLabel", "project_label"),
    ("linear.get_project_milestone", "milestone_id", "projectMilestone", "milestone"),
    ("linear.get_project_update", "update_id", "projectUpdate", "project_update"),
    ("linear.get_project_status", "status_id", "projectStatus", "project_status"),
    ("linear.get_document", "document_id", "document", "document"),
    ("linear.get_initiative", "initiative_id", "initiative", "initiative"),
    (
        "linear.get_initiative_update",
        "update_id",
        "initiativeUpdate",
        "initiative_update",
    ),
    ("linear.get_attachment", "attachment_id", "attachment", "attachment"),
    ("linear.get_notification", "notification_id", "notification", "notification"),
    (
        "linear.get_notification_subscription",
        "subscription_id",
        "notificationSubscription",
        "subscription",
    ),
    ("linear.get_custom_view", "view_id", "customView", "custom_view"),
    ("linear.get_favorite", "favorite_id", "favorite", "favorite"),
    ("linear.get_template", "template_id", "template", "template"),
    ("linear.get_emoji", "emoji_id", "emoji", "emoji"),
    ("linear.get_initiative_label", "label_id", "initiativeLabel", "initiative_label"),
    (
        "linear.get_initiative_relation",
        "relation_id",
        "initiativeRelation",
        "initiative_relation",
    ),
    (
        "linear.get_initiative_project_link",
        "link_id",
        "initiativeToProject",
        "initiative_to_project",
    ),
    ("linear.get_webhook", "webhook_id", "webhook", "webhook"),
    ("linear.get_organization_invite", "invite_id", "organizationInvite", "invite"),
    ("linear.get_customer_status", "status_id", "customerStatus", "customer_status"),
    ("linear.get_customer_tier", "tier_id", "customerTier", "customer_tier"),
    ("linear.get_release_stage", "stage_id", "releaseStage", "release_stage"),
    (
        "linear.get_issue_release_link",
        "link_id",
        "issueToRelease",
        "issue_release_link",
    ),
    ("linear.get_time_schedule", "schedule_id", "timeSchedule", "time_schedule"),
    (
        "linear.get_triage_responsibility",
        "responsibility_id",
        "triageResponsibility",
        "triage_responsibility",
    ),
    (
        "linear.get_email_intake_address",
        "intake_address_id",
        "emailIntakeAddress",
        "email_intake_address",
    ),
    ("linear.get_external_link", "link_id", "entityExternalLink", "external_link"),
    ("linear.get_external_user", "external_user_id", "externalUser", "external_user"),
    ("linear.get_usage_alert", "alert_id", "usageAlert", "usage_alert"),
    ("linear.get_integration", "integration_id", "integration", "integration"),
    (
        "linear.get_integration_template",
        "integration_template_id",
        "integrationTemplate",
        "integration_template",
    ),
    (
        "linear.get_integration_settings",
        "settings_id",
        "integrationsSettings",
        "integration_settings",
    ),
    ("linear.get_agent_skill", "skill_id", "agentSkill", "agent_skill"),
    ("linear.get_agent_activity", "activity_id", "agentActivity", "agent_activity"),
]


_ENTITY_UPDATES = [
    (
        "linear.update_customer_status",
        "status_id",
        {"display_name": "Paying", "position": 2},
        "customerStatusUpdate",
        "CustomerStatusUpdateInput",
        "status",
        {"displayName": "Paying", "position": 2},
        "customer_status",
    ),
    (
        "linear.update_release_pipeline",
        "pipeline_id",
        {"name": "Web", "team_ids": ["t1"], "auto_generate_release_notes": True},
        "releasePipelineUpdate",
        "ReleasePipelineUpdateInput",
        "releasePipeline",
        {
            "name": "Web",
            "teamIds": ["t1"],
            "autoGenerateReleaseNotesOnCompletion": True,
        },
        "release_pipeline",
    ),
    (
        "linear.update_time_schedule",
        "schedule_id",
        {
            "name": "On call",
            "entries": [
                {
                    "starts_at": "2026-11-01T00:00:00Z",
                    "ends_at": "2026-11-02T00:00:00Z",
                    "user_email": "a@example.com",
                }
            ],
        },
        "timeScheduleUpdate",
        "TimeScheduleUpdateInput",
        "timeSchedule",
        {
            "name": "On call",
            "entries": [
                {
                    "startsAt": "2026-11-01T00:00:00Z",
                    "endsAt": "2026-11-02T00:00:00Z",
                    "userEmail": "a@example.com",
                }
            ],
        },
        "time_schedule",
    ),
    (
        "linear.update_git_automation",
        "automation_id",
        {"event": "merge", "state_id": "s1", "target_branch_id": "b1"},
        "gitAutomationStateUpdate",
        "GitAutomationStateUpdateInput",
        "gitAutomationState",
        {"event": "merge", "stateId": "s1", "targetBranchId": "b1"},
        "git_automation",
    ),
    (
        "linear.update_git_target_branch",
        "target_branch_id",
        {"branch_pattern": "release/.*", "is_regex": True},
        "gitAutomationTargetBranchUpdate",
        "GitAutomationTargetBranchUpdateInput",
        "targetBranch",
        {"branchPattern": "release/.*", "isRegex": True},
        "target_branch",
    ),
    (
        "linear.update_agent_skill",
        "skill_id",
        {"title": "Triage", "body": "Steps", "team_id": "t1"},
        "agentSkillUpdate",
        "AgentSkillUpdateInput",
        "agentSkill",
        {"title": "Triage", "body": "Steps", "teamId": "t1"},
        "agent_skill",
    ),
]


class TestEntityUpdates:
    @pytest.mark.parametrize(
        "capability,id_param,params,op,input_type,key,expected,result_key",
        _ENTITY_UPDATES,
    )
    def test_maps_input(
        self, capability, id_param, params, op, input_type, key, expected, result_key
    ):
        result, session = _run(
            capability,
            {id_param: "x1", **params},
            {op: {"success": True, key: {"id": "x1"}}},
        )
        sent = _sent(session)
        assert sent["query"].lstrip().startswith("mutation")
        assert f"{op}(id: $id, input: $input)" in sent["query"]
        assert f"$input: {input_type}!" in sent["query"]
        assert sent["variables"] == {"id": "x1", "input": expected}
        assert result[result_key] == {"id": "x1"}

    @pytest.mark.parametrize(
        "capability,id_param,params,op,input_type,key,expected,result_key",
        _ENTITY_UPDATES,
    )
    def test_needs_a_field(
        self, capability, id_param, params, op, input_type, key, expected, result_key
    ):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {id_param: "x1"}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST


class TestFetchById:
    @pytest.mark.parametrize("capability,param,field,result_key", _FETCHES)
    def test_returns_entity(self, capability, param, field, result_key):
        result, session = _run(capability, {param: "x1"}, {field: {"id": "x1"}})
        sent = _sent(session)
        assert sent["query"].lstrip().startswith("query")
        assert f"{field}(id: $id)" in sent["query"]
        assert sent["variables"] == {"id": "x1"}
        assert result[result_key] == {"id": "x1"}

    @pytest.mark.parametrize("capability,param,field,result_key", _FETCHES)
    def test_null_is_not_found(self, capability, param, field, result_key):
        session = fake_session([_gql_ok({field: None})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {param: "missing"}, OAUTH_CREDS)
        assert exc.value.code == NOT_FOUND


class TestIssueExtras:
    def test_delete_issue_permanently(self):
        result, session = _run(
            "linear.delete_issue",
            {"issue_id": "ENG-1", "permanently_delete": True},
            {"issueDelete": {"success": True}},
        )
        sent = _sent(session)
        assert (
            "issueDelete(id: $id, permanentlyDelete: $permanentlyDelete)"
            in (sent["query"])
        )
        assert sent["variables"] == {"id": "ENG-1", "permanentlyDelete": True}
        assert result == {"deleted_issue_id": "ENG-1"}

    def test_delete_issue_defaults_to_trash(self):
        _, session = _run(
            "linear.delete_issue",
            {"issue_id": "ENG-1"},
            {"issueDelete": {"success": True}},
        )
        assert _sent(session)["variables"] == {"id": "ENG-1"}

    def test_batch_create_maps_each_issue(self):
        result, session = _run(
            "linear.batch_create_issues",
            {
                "issues": [
                    {"title": "A", "team_id": "t1", "priority": 2},
                    {"title": "B", "team_id": "t1", "parent_id": "p1"},
                ]
            },
            {
                "issueBatchCreate": {
                    "success": True,
                    "issues": [{"id": "i1", "priority": 2}, {"id": "i2"}],
                }
            },
        )
        sent = _sent(session)
        assert "issueBatchCreate(input: $input)" in sent["query"]
        assert sent["variables"]["input"]["issues"] == [
            {"title": "A", "teamId": "t1", "priority": 2},
            {"title": "B", "teamId": "t1", "parentId": "p1"},
        ]
        assert result["issues"][0]["priority_label"] == "high"
        assert result["issues"][1]["id"] == "i2"

    def test_batch_create_rejects_issue_without_team(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.batch_create_issues", {"issues": [{"title": "A"}]}, OAUTH_CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_batch_update(self):
        result, session = _run(
            "linear.batch_update_issues",
            {"issue_ids": ["u1", "u2"], "state_id": "s1", "added_label_ids": ["l1"]},
            {"issueBatchUpdate": {"success": True, "issues": [{"id": "u1"}]}},
        )
        sent = _sent(session)
        assert "issueBatchUpdate(ids: $ids, input: $input)" in sent["query"]
        assert "$ids: [UUID!]!" in sent["query"]
        assert sent["variables"] == {
            "ids": ["u1", "u2"],
            "input": {"stateId": "s1", "addedLabelIds": ["l1"]},
        }
        assert result["issues"] == [{"id": "u1"}]

    def test_batch_update_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.batch_update_issues", {"issue_ids": ["u1"]}, OAUTH_CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_reminder(self):
        result, session = _run(
            "linear.set_issue_reminder",
            {"issue_id": "ENG-1", "reminder_at": "2026-11-01T09:00:00Z"},
            {"issueReminder": {"success": True, "issue": {"id": "i1"}}},
        )
        sent = _sent(session)
        assert "issueReminder(id: $id, reminderAt: $reminderAt)" in sent["query"]
        assert sent["variables"]["reminderAt"] == "2026-11-01T09:00:00Z"
        assert result["issue"]["id"] == "i1"

    def test_find_by_branch(self):
        result, session = _run(
            "linear.find_issue_by_branch",
            {"branch_name": "eng-1-fix"},
            {"issueVcsBranchSearch": {"id": "i1", "priority": 1}},
        )
        sent = _sent(session)
        assert "issueVcsBranchSearch(branchName: $branchName)" in sent["query"]
        assert sent["variables"] == {"branchName": "eng-1-fix"}
        assert result["issue"]["priority_label"] == "urgent"

    def test_find_by_branch_not_found(self):
        session = fake_session([_gql_ok({"issueVcsBranchSearch": None})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.find_issue_by_branch", {"branch_name": "nope"}, OAUTH_CREDS
            )
        assert exc.value.code == NOT_FOUND

    def test_list_priorities(self):
        result, session = _run(
            "linear.list_issue_priorities",
            {},
            {"issuePriorityValues": [{"priority": 3, "label": "Medium"}]},
        )
        assert "issuePriorityValues" in _sent(session)["query"]
        assert result["priorities"] == [
            {"priority": 3, "label": "Medium", "priority_label": "normal"}
        ]

    def test_history_paginates(self):
        result, session = _run(
            "linear.list_issue_history",
            {"issue_id": "ENG-1", "first": 10, "after": "c1"},
            {
                "issue": {
                    "history": {
                        "nodes": [{"id": "h1"}],
                        "pageInfo": {"hasNextPage": True, "endCursor": "c2"},
                    }
                }
            },
        )
        sent = _sent(session)
        assert "history(first: $first, after: $after)" in sent["query"]
        assert sent["variables"] == {"id": "ENG-1", "first": 10, "after": "c1"}
        assert result["history"] == [{"id": "h1"}]
        assert result["page_info"]["endCursor"] == "c2"

    def test_history_issue_not_found(self):
        session = fake_session([_gql_ok({"issue": None})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.list_issue_history", {"issue_id": "x"}, OAUTH_CREDS)
        assert exc.value.code == NOT_FOUND

    def test_sub_issues(self):
        result, session = _run(
            "linear.list_sub_issues",
            {"issue_id": "ENG-1"},
            {"issue": {"children": {"nodes": [{"id": "c1", "priority": 4}]}}},
        )
        assert "children(first: $first, after: $after)" in _sent(session)["query"]
        assert result["issues"][0]["priority_label"] == "low"

    def test_list_relations_both_directions(self):
        result, session = _run(
            "linear.list_issue_relations",
            {"issue_id": "ENG-1", "first": 5},
            {
                "issue": {
                    "relations": {"nodes": [{"id": "r1", "type": "blocks"}]},
                    "inverseRelations": {"nodes": [{"id": "r2", "type": "related"}]},
                }
            },
        )
        assert _sent(session)["variables"] == {"id": "ENG-1", "first": 5}
        assert result["relations"][0]["id"] == "r1"
        assert result["inverse_relations"][0]["id"] == "r2"

    def test_create_relation(self):
        result, session = _run(
            "linear.create_issue_relation",
            {"issue_id": "ENG-1", "related_issue_id": "ENG-2", "type": "blocks"},
            {"issueRelationCreate": {"success": True, "issueRelation": {"id": "r1"}}},
        )
        sent = _sent(session)
        assert "issueRelationCreate(input: $input)" in sent["query"]
        assert sent["variables"]["input"] == {
            "issueId": "ENG-1",
            "relatedIssueId": "ENG-2",
            "type": "blocks",
        }
        assert result["relation"]["id"] == "r1"

    def test_create_relation_rejects_unknown_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.create_issue_relation",
                {"issue_id": "a", "related_issue_id": "b", "type": "parent"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_relation(self):
        result, session = _run(
            "linear.update_issue_relation",
            {"relation_id": "r1", "type": "duplicate"},
            {"issueRelationUpdate": {"success": True, "issueRelation": {"id": "r1"}}},
        )
        sent = _sent(session)
        assert sent["variables"] == {"id": "r1", "input": {"type": "duplicate"}}
        assert result["relation"]["id"] == "r1"


class TestExistingIssueFixes:
    def test_get_issue_accepts_id_or_identifier(self):
        result, session = _run(
            "linear.get_issue",
            {"id_or_identifier": "ENG-9"},
            {"issue": {"id": "i9", "identifier": "ENG-9"}},
        )
        assert _sent(session)["variables"] == {"id": "ENG-9"}
        assert result["issue"]["identifier"] == "ENG-9"

    def test_create_issue_sends_parent_cycle_estimate_milestone(self):
        _, session = _run(
            "linear.create_issue",
            {
                "title": "T",
                "team_id": "t1",
                "parent_id": "p1",
                "cycle_id": "c1",
                "estimate": 3,
                "project_milestone_id": "m1",
            },
            {"issueCreate": {"success": True, "issue": {"id": "i1"}}},
        )
        sent = _sent(session)["variables"]["input"]
        assert sent["parentId"] == "p1"
        assert sent["cycleId"] == "c1"
        assert sent["estimate"] == 3
        assert sent["projectMilestoneId"] == "m1"

    def test_update_issue_additive_labels(self):
        _, session = _run(
            "linear.update_issue",
            {"issue_id": "i1", "added_label_ids": ["l1"], "removed_label_ids": ["l2"]},
            {"issueUpdate": {"success": True, "issue": {"id": "i1"}}},
        )
        assert _sent(session)["variables"]["input"] == {
            "addedLabelIds": ["l1"],
            "removedLabelIds": ["l2"],
        }

    def test_list_issues_extra_filters_and_cursor(self):
        result, session = _run(
            "linear.list_issues",
            {"cycle_id": "c1", "label_id": "l1", "parent_id": "p1", "after": "cur"},
            {
                "issues": {
                    "nodes": [],
                    "pageInfo": {"hasNextPage": False, "endCursor": None},
                }
            },
        )
        sent = _sent(session)["variables"]
        assert sent["filter"]["cycle"] == {"id": {"eq": "c1"}}
        assert sent["filter"]["labels"] == {"some": {"id": {"eq": "l1"}}}
        assert sent["filter"]["parent"] == {"id": {"eq": "p1"}}
        assert sent["after"] == "cur"
        assert result["page_info"] == {"hasNextPage": False, "endCursor": None}

    def test_list_teams_cursor(self):
        _, session = _run(
            "linear.list_teams", {"first": 5, "after": "c"}, {"teams": {"nodes": []}}
        )
        assert _sent(session)["variables"] == {"first": 5, "after": "c"}

    def test_list_attachments_selects_only_real_fields(self):
        _, session = _run(
            "linear.list_attachments",
            {"issue_id": "i1"},
            {"issue": {"attachments": {"nodes": []}}},
        )
        assert "iconUrl" not in _sent(session)["query"]

    def test_create_comment_reply(self):
        _, session = _run(
            "linear.create_comment",
            {"issue_id": "i1", "body": "b", "parent_id": "c0"},
            {"commentCreate": {"success": True, "comment": {"id": "c1"}}},
        )
        assert _sent(session)["variables"]["input"]["parentId"] == "c0"


class TestProjectStateCompat:
    def test_state_resolves_to_status_id(self):
        result, session = _run(
            "linear.update_project",
            {"project_id": "p1", "state": "completed"},
            {
                "projectStatuses": {
                    "nodes": [
                        {"id": "st1", "type": "started"},
                        {"id": "st2", "type": "completed"},
                    ]
                }
            },
            {"projectUpdate": {"success": True, "project": {"id": "p1"}}},
        )
        assert "projectStatuses" in _sent(session, 0)["query"]
        sent = _sent(session, 1)
        assert sent["variables"]["input"] == {"statusId": "st2"}
        assert "state" not in sent["variables"]["input"]
        assert result["project"]["id"] == "p1"

    def test_status_id_wins_over_state(self):
        _, session = _run(
            "linear.create_project",
            {"name": "P", "team_ids": ["t1"], "state": "started", "status_id": "st9"},
            {"projectCreate": {"success": True, "project": {"id": "p1"}}},
        )
        assert session.request.call_count == 1
        assert _sent(session)["variables"]["input"]["statusId"] == "st9"

    def test_unknown_state_is_bad_request(self):
        session = fake_session([_gql_ok({"projectStatuses": {"nodes": []}})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.update_project",
                {"project_id": "p1", "state": "bogus"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestCommentsAndReactions:
    def test_resolve_with_resolving_comment(self):
        result, session = _run(
            "linear.resolve_comment",
            {"comment_id": "c1", "resolving_comment_id": "c2"},
            {"commentResolve": {"success": True, "comment": {"id": "c1"}}},
        )
        sent = _sent(session)
        assert (
            "commentResolve(id: $id, resolvingCommentId: $resolvingCommentId)"
            in (sent["query"])
        )
        assert sent["variables"] == {"id": "c1", "resolvingCommentId": "c2"}
        assert result["comment"]["id"] == "c1"

    def test_unresolve(self):
        result, session = _run(
            "linear.unresolve_comment",
            {"comment_id": "c1"},
            {"commentUnresolve": {"success": True, "comment": {"id": "c1"}}},
        )
        assert _sent(session)["variables"] == {"id": "c1"}
        assert result["comment"]["id"] == "c1"

    def test_create_reaction_on_comment(self):
        result, session = _run(
            "linear.create_reaction",
            {"emoji": "thumbsup", "comment_id": "c1"},
            {"reactionCreate": {"success": True, "reaction": {"id": "re1"}}},
        )
        assert _sent(session)["variables"]["input"] == {
            "emoji": "thumbsup",
            "commentId": "c1",
        }
        assert result["reaction"]["id"] == "re1"

    @pytest.mark.parametrize(
        "params",
        [{"emoji": "x"}, {"emoji": "x", "issue_id": "i1", "comment_id": "c1"}],
    )
    def test_reaction_needs_exactly_one_target(self, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.create_reaction", params, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST


class TestLabelsAndStates:
    def test_update_label(self):
        result, session = _run(
            "linear.update_label",
            {"label_id": "l1", "name": "Bug", "parent_id": "g1"},
            {"issueLabelUpdate": {"success": True, "issueLabel": {"id": "l1"}}},
        )
        assert _sent(session)["variables"] == {
            "id": "l1",
            "input": {"name": "Bug", "parentId": "g1"},
        }
        assert result["label"]["id"] == "l1"

    @pytest.mark.parametrize(
        "capability,op",
        [
            ("linear.retire_label", "issueLabelRetire"),
            ("linear.restore_label", "issueLabelRestore"),
        ],
    )
    def test_retire_and_restore(self, capability, op):
        result, session = _run(
            capability,
            {"label_id": "l1"},
            {op: {"success": True, "issueLabel": {"id": "l1", "retiredAt": None}}},
        )
        assert f"{op}(id: $id)" in _sent(session)["query"]
        assert result["label"]["id"] == "l1"

    def test_create_label_group(self):
        _, session = _run(
            "linear.create_label",
            {"name": "Area", "is_group": True},
            {"issueLabelCreate": {"success": True, "issueLabel": {"id": "g1"}}},
        )
        assert _sent(session)["variables"]["input"] == {"name": "Area", "isGroup": True}

    def test_create_workflow_state(self):
        result, session = _run(
            "linear.create_workflow_state",
            {"team_id": "t1", "name": "Review", "type": "started", "color": "#fff"},
            {"workflowStateCreate": {"success": True, "workflowState": {"id": "s1"}}},
        )
        assert _sent(session)["variables"]["input"] == {
            "teamId": "t1",
            "name": "Review",
            "type": "started",
            "color": "#fff",
        }
        assert result["workflow_state"]["id"] == "s1"

    def test_create_workflow_state_requires_color(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.create_workflow_state",
                {"team_id": "t1", "name": "R", "type": "started"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_workflow_state(self):
        result, session = _run(
            "linear.update_workflow_state",
            {"state_id": "s1", "position": 2.5},
            {"workflowStateUpdate": {"success": True, "workflowState": {"id": "s1"}}},
        )
        assert _sent(session)["variables"] == {"id": "s1", "input": {"position": 2.5}}
        assert result["workflow_state"]["id"] == "s1"


class TestTeams:
    def test_create_team_copies_settings(self):
        result, session = _run(
            "linear.create_team",
            {"name": "Ops", "key": "OPS", "copy_settings_from_team_id": "t1"},
            {"teamCreate": {"success": True, "team": {"id": "t2"}}},
        )
        sent = _sent(session)
        assert "teamCreate(input: $input, copySettingsFromTeamId:" in sent["query"]
        assert sent["variables"] == {
            "input": {"name": "Ops", "key": "OPS"},
            "copySettingsFromTeamId": "t1",
        }
        assert result["team"]["id"] == "t2"

    def test_update_team(self):
        _, session = _run(
            "linear.update_team",
            {"team_id": "t1", "cycles_enabled": True, "cycle_duration": 2},
            {"teamUpdate": {"success": True, "team": {"id": "t1"}}},
        )
        assert _sent(session)["variables"] == {
            "id": "t1",
            "input": {"cyclesEnabled": True, "cycleDuration": 2},
        }

    def test_private_only_on_update(self):
        _, session = _run(
            "linear.create_team",
            {"name": "Ops", "private": True},
            {"teamCreate": {"success": True, "team": {"id": "t2"}}},
        )
        assert _sent(session)["variables"]["input"] == {"name": "Ops"}
        _, session = _run(
            "linear.update_team",
            {"team_id": "t1", "private": True},
            {"teamUpdate": {"success": True, "team": {"id": "t1"}}},
        )
        assert _sent(session)["variables"]["input"] == {"private": True}

    def test_update_team_needs_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.update_team", {"team_id": "t1"}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_list_memberships(self):
        result, session = _run(
            "linear.list_team_memberships",
            {"team_id": "t1"},
            {"team": {"memberships": {"nodes": [{"id": "m1", "owner": True}]}}},
        )
        assert _sent(session)["variables"] == {"id": "t1", "first": 50}
        assert result["memberships"][0]["owner"] is True

    def test_add_member(self):
        result, session = _run(
            "linear.add_team_member",
            {"team_id": "t1", "user_id": "u1"},
            {"teamMembershipCreate": {"success": True, "teamMembership": {"id": "m1"}}},
        )
        assert _sent(session)["variables"]["input"] == {
            "teamId": "t1",
            "userId": "u1",
        }
        assert result["membership"]["id"] == "m1"

    def test_update_membership(self):
        result, session = _run(
            "linear.update_team_membership",
            {"membership_id": "m1", "sort_order": 2.5},
            {"teamMembershipUpdate": {"success": True, "teamMembership": {"id": "m1"}}},
        )
        assert _sent(session)["variables"] == {"id": "m1", "input": {"sortOrder": 2.5}}
        assert result["membership"]["id"] == "m1"

    def test_remove_member(self):
        result, session = _run(
            "linear.remove_team_member",
            {"membership_id": "m1", "also_leave_parent_teams": True},
            {"teamMembershipDelete": {"success": True}},
        )
        assert _sent(session)["variables"] == {
            "id": "m1",
            "alsoLeaveParentTeams": True,
        }
        assert result == {"removed_membership_id": "m1"}


class TestCycles:
    def test_update_cycle(self):
        result, session = _run(
            "linear.update_cycle",
            {"cycle_id": "c1", "name": "Sprint 9", "ends_at": "2026-11-10T00:00:00Z"},
            {"cycleUpdate": {"success": True, "cycle": {"id": "c1"}}},
        )
        assert _sent(session)["variables"] == {
            "id": "c1",
            "input": {"name": "Sprint 9", "endsAt": "2026-11-10T00:00:00Z"},
        }
        assert result["cycle"]["id"] == "c1"

    def test_shift_cycles(self):
        result, session = _run(
            "linear.shift_cycles",
            {"cycle_id": "c1", "days_to_shift": -2},
            {"cycleShiftAll": {"success": True, "cycle": {"id": "c1"}}},
        )
        assert _sent(session)["variables"] == {"input": {"id": "c1", "daysToShift": -2}}
        assert result["cycle"]["id"] == "c1"

    def test_start_upcoming(self):
        result, session = _run(
            "linear.start_upcoming_cycle",
            {"cycle_id": "c2"},
            {"cycleStartUpcomingCycleToday": {"success": True, "cycle": {"id": "c2"}}},
        )
        assert "cycleStartUpcomingCycleToday(id: $id)" in _sent(session)["query"]
        assert result["cycle"]["id"] == "c2"


class TestProjectsExtra:
    @pytest.mark.parametrize(
        "capability,op",
        [
            ("linear.add_project_label", "projectAddLabel"),
            ("linear.remove_project_label", "projectRemoveLabel"),
        ],
    )
    def test_project_label_toggle(self, capability, op):
        result, session = _run(
            capability,
            {"project_id": "p1", "label_id": "pl1"},
            {op: {"success": True, "project": {"id": "p1"}}},
        )
        sent = _sent(session)
        assert f"{op}(id: $id, labelId: $labelId)" in sent["query"]
        assert sent["variables"] == {"id": "p1", "labelId": "pl1"}
        assert result == {"project_id": "p1", "label_id": "pl1"}

    def test_search_projects(self):
        result, session = _run(
            "linear.search_projects",
            {"query": "roadmap", "team_id": "t1", "include_archived": True},
            {"searchProjects": {"nodes": [{"id": "p1"}], "pageInfo": {}}},
        )
        sent = _sent(session)
        assert "searchProjects(" in sent["query"]
        assert sent["variables"] == {
            "term": "roadmap",
            "teamId": "t1",
            "includeArchived": True,
            "first": 25,
        }
        assert result["projects"] == [{"id": "p1"}]

    def test_search_projects_needs_query(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.search_projects", {}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_create_project_extra_fields(self):
        _, session = _run(
            "linear.create_project",
            {"name": "P", "team_ids": ["t1"], "priority": 1, "label_ids": ["pl1"]},
            {"projectCreate": {"success": True, "project": {"id": "p1"}}},
        )
        sent = _sent(session)["variables"]["input"]
        assert sent["priority"] == 1
        assert sent["labelIds"] == ["pl1"]

    def test_list_project_labels(self):
        result, session = _run(
            "linear.list_project_labels",
            {"first": 10},
            {"projectLabels": {"nodes": [{"id": "pl1"}], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {"first": 10}
        assert result["project_labels"] == [{"id": "pl1"}]

    def test_create_project_label(self):
        result, session = _run(
            "linear.create_project_label",
            {"name": "Q4", "color": "#000"},
            {"projectLabelCreate": {"success": True, "projectLabel": {"id": "pl1"}}},
        )
        assert _sent(session)["variables"]["input"] == {"name": "Q4", "color": "#000"}
        assert result["project_label"]["id"] == "pl1"

    def test_update_project_label(self):
        result, session = _run(
            "linear.update_project_label",
            {"label_id": "pl1", "name": "Q1"},
            {"projectLabelUpdate": {"success": True, "projectLabel": {"id": "pl1"}}},
        )
        assert _sent(session)["variables"] == {"id": "pl1", "input": {"name": "Q1"}}
        assert result["project_label"]["id"] == "pl1"

    @pytest.mark.parametrize(
        "capability,op",
        [
            ("linear.retire_project_label", "projectLabelRetire"),
            ("linear.restore_project_label", "projectLabelRestore"),
        ],
    )
    def test_retire_restore_project_label(self, capability, op):
        result, session = _run(
            capability,
            {"label_id": "pl1"},
            {op: {"success": True, "projectLabel": {"id": "pl1"}}},
        )
        assert f"{op}(id: $id)" in _sent(session)["query"]
        assert result["project_label"]["id"] == "pl1"

    def test_create_milestone(self):
        result, session = _run(
            "linear.create_project_milestone",
            {"project_id": "p1", "name": "Beta", "target_date": "2026-12-01"},
            {
                "projectMilestoneCreate": {
                    "success": True,
                    "projectMilestone": {"id": "m1"},
                }
            },
        )
        assert _sent(session)["variables"]["input"] == {
            "projectId": "p1",
            "name": "Beta",
            "targetDate": "2026-12-01",
        }
        assert result["milestone"]["id"] == "m1"

    def test_update_milestone_can_move_project(self):
        _, session = _run(
            "linear.update_project_milestone",
            {"milestone_id": "m1", "project_id": "p2"},
            {
                "projectMilestoneUpdate": {
                    "success": True,
                    "projectMilestone": {"id": "m1"},
                }
            },
        )
        assert _sent(session)["variables"] == {
            "id": "m1",
            "input": {"projectId": "p2"},
        }

    def test_list_project_updates_scoped(self):
        result, session = _run(
            "linear.list_project_updates",
            {"project_id": "p1"},
            {"project": {"projectUpdates": {"nodes": [{"id": "pu1"}]}}},
        )
        sent = _sent(session)
        assert "project(id: $id)" in sent["query"]
        assert sent["variables"] == {"id": "p1", "first": 25}
        assert result["project_updates"] == [{"id": "pu1"}]

    def test_list_project_updates_workspace(self):
        _, session = _run(
            "linear.list_project_updates", {}, {"projectUpdates": {"nodes": []}}
        )
        sent = _sent(session)
        assert "project(id:" not in sent["query"]
        assert sent["variables"] == {"first": 25}

    def test_create_project_update(self):
        result, session = _run(
            "linear.create_project_update",
            {"project_id": "p1", "body": "On track", "health": "onTrack"},
            {"projectUpdateCreate": {"success": True, "projectUpdate": {"id": "pu1"}}},
        )
        assert _sent(session)["variables"]["input"] == {
            "projectId": "p1",
            "body": "On track",
            "health": "onTrack",
        }
        assert result["project_update"]["id"] == "pu1"

    def test_update_project_update(self):
        result, session = _run(
            "linear.update_project_update",
            {"update_id": "pu1", "health": "atRisk"},
            {"projectUpdateUpdate": {"success": True, "projectUpdate": {"id": "pu1"}}},
        )
        assert _sent(session)["variables"] == {
            "id": "pu1",
            "input": {"health": "atRisk"},
        }
        assert result["project_update"]["id"] == "pu1"

    def test_list_project_relations(self):
        result, session = _run(
            "linear.list_project_relations",
            {"project_id": "p1"},
            {"project": {"relations": {"nodes": [{"id": "pr1"}]}}},
        )
        assert "relations(first: $first, after: $after)" in _sent(session)["query"]
        assert result["relations"] == [{"id": "pr1"}]

    def test_list_project_relations_workspace(self):
        result, session = _run(
            "linear.list_project_relations",
            {},
            {"projectRelations": {"nodes": [{"id": "pr1"}]}},
        )
        assert "projectRelations(" in _sent(session)["query"]
        assert result["relations"] == [{"id": "pr1"}]

    def test_list_project_statuses(self):
        result, session = _run(
            "linear.list_project_statuses",
            {},
            {"projectStatuses": {"nodes": [{"id": "st1", "type": "started"}]}},
        )
        assert result["project_statuses"][0]["type"] == "started"

    def test_create_project_status(self):
        result, session = _run(
            "linear.create_project_status",
            {"name": "QA", "type": "started", "color": "#123", "position": 3},
            {"projectStatusCreate": {"success": True, "status": {"id": "st9"}}},
        )
        sent = _sent(session)
        assert "status {" in sent["query"]
        assert sent["variables"]["input"] == {
            "name": "QA",
            "type": "started",
            "color": "#123",
            "position": 3,
        }
        assert result["project_status"]["id"] == "st9"

    def test_update_project_status(self):
        result, session = _run(
            "linear.update_project_status",
            {"status_id": "st9", "name": "Testing"},
            {"projectStatusUpdate": {"success": True, "status": {"id": "st9"}}},
        )
        assert _sent(session)["variables"] == {
            "id": "st9",
            "input": {"name": "Testing"},
        }
        assert result["project_status"]["id"] == "st9"


class TestDocuments:
    def test_create_document_in_project(self):
        result, session = _run(
            "linear.create_document",
            {"title": "Spec", "content": "# Hi", "project_id": "p1"},
            {"documentCreate": {"success": True, "document": {"id": "d1"}}},
        )
        assert _sent(session)["variables"]["input"] == {
            "title": "Spec",
            "content": "# Hi",
            "projectId": "p1",
        }
        assert result["document"]["id"] == "d1"

    def test_update_document(self):
        result, session = _run(
            "linear.update_document",
            {"document_id": "d1", "content": "new"},
            {"documentUpdate": {"success": True, "document": {"id": "d1"}}},
        )
        assert _sent(session)["variables"] == {"id": "d1", "input": {"content": "new"}}
        assert result["document"]["id"] == "d1"

    def test_get_document_includes_content(self):
        _, session = _run(
            "linear.get_document", {"document_id": "d1"}, {"document": {"id": "d1"}}
        )
        assert "content" in _sent(session)["query"]

    def test_search_documents(self):
        result, session = _run(
            "linear.search_documents",
            {"query": "onboarding", "first": 5, "after": "c"},
            {"searchDocuments": {"nodes": [{"id": "d1"}], "pageInfo": {}}},
        )
        sent = _sent(session)
        assert "searchDocuments(" in sent["query"]
        assert sent["variables"] == {"term": "onboarding", "first": 5, "after": "c"}
        assert result["documents"] == [{"id": "d1"}]


class TestInitiatives:
    def test_list_by_status(self):
        result, session = _run(
            "linear.list_initiatives",
            {"status": "Active"},
            {"initiatives": {"nodes": [{"id": "in1"}], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {
            "first": 50,
            "filter": {"status": {"eq": "Active"}},
        }
        assert result["initiatives"] == [{"id": "in1"}]

    def test_create(self):
        result, session = _run(
            "linear.create_initiative",
            {"name": "Growth", "owner_id": "u1", "status": "Planned"},
            {"initiativeCreate": {"success": True, "initiative": {"id": "in1"}}},
        )
        assert _sent(session)["variables"]["input"] == {
            "name": "Growth",
            "ownerId": "u1",
            "status": "Planned",
        }
        assert result["initiative"]["id"] == "in1"

    def test_update(self):
        result, session = _run(
            "linear.update_initiative",
            {"initiative_id": "in1", "target_date": "2027-01-01"},
            {"initiativeUpdate": {"success": True, "initiative": {"id": "in1"}}},
        )
        assert _sent(session)["variables"] == {
            "id": "in1",
            "input": {"targetDate": "2027-01-01"},
        }
        assert result["initiative"]["id"] == "in1"

    def test_list_projects(self):
        result, session = _run(
            "linear.list_initiative_projects",
            {"initiative_id": "in1"},
            {"initiative": {"projects": {"nodes": [{"id": "p1"}]}}},
        )
        assert _sent(session)["variables"] == {"id": "in1", "first": 50}
        assert result["projects"] == [{"id": "p1"}]

    def test_add_project(self):
        result, session = _run(
            "linear.add_project_to_initiative",
            {"initiative_id": "in1", "project_id": "p1"},
            {
                "initiativeToProjectCreate": {
                    "success": True,
                    "initiativeToProject": {"id": "itp1"},
                }
            },
        )
        assert _sent(session)["variables"]["input"] == {
            "initiativeId": "in1",
            "projectId": "p1",
        }
        assert result["initiative_to_project"]["id"] == "itp1"

    def test_remove_project_looks_up_link(self):
        result, session = _run(
            "linear.remove_project_from_initiative",
            {"initiative_id": "in1", "project_id": "p1"},
            {
                "project": {
                    "initiativeToProjects": {
                        "nodes": [
                            {"id": "itp0", "initiative": {"id": "other"}},
                            {"id": "itp1", "initiative": {"id": "in1"}},
                        ]
                    }
                }
            },
            {"initiativeToProjectDelete": {"success": True}},
        )
        assert _sent(session, 0)["variables"] == {"id": "p1"}
        assert _sent(session, 1)["variables"] == {"id": "itp1"}
        assert result["deleted_initiative_to_project_id"] == "itp1"

    def test_remove_project_not_linked(self):
        session = fake_session(
            [_gql_ok({"project": {"initiativeToProjects": {"nodes": []}}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.remove_project_from_initiative",
                {"initiative_id": "in1", "project_id": "p1"},
                OAUTH_CREDS,
            )
        assert exc.value.code == NOT_FOUND
        assert session.request.call_count == 1

    def test_list_updates_scoped(self):
        result, session = _run(
            "linear.list_initiative_updates",
            {"initiative_id": "in1"},
            {"initiative": {"initiativeUpdates": {"nodes": [{"id": "iu1"}]}}},
        )
        assert _sent(session)["variables"] == {"id": "in1", "first": 25}
        assert result["initiative_updates"] == [{"id": "iu1"}]

    def test_create_update(self):
        result, session = _run(
            "linear.create_initiative_update",
            {"initiative_id": "in1", "body": "Good", "health": "onTrack"},
            {
                "initiativeUpdateCreate": {
                    "success": True,
                    "initiativeUpdate": {"id": "iu1"},
                }
            },
        )
        assert _sent(session)["variables"]["input"] == {
            "initiativeId": "in1",
            "body": "Good",
            "health": "onTrack",
        }
        assert result["initiative_update"]["id"] == "iu1"

    def test_update_update(self):
        result, session = _run(
            "linear.update_initiative_update",
            {"update_id": "iu1", "body": "Edited"},
            {
                "initiativeUpdateUpdate": {
                    "success": True,
                    "initiativeUpdate": {"id": "iu1"},
                }
            },
        )
        assert _sent(session)["variables"] == {
            "id": "iu1",
            "input": {"body": "Edited"},
        }
        assert result["initiative_update"]["id"] == "iu1"


class TestAttachmentsExtra:
    def test_update_attachment(self):
        result, session = _run(
            "linear.update_attachment",
            {"attachment_id": "a1", "title": "T", "metadata": {"k": "v"}},
            {"attachmentUpdate": {"success": True, "attachment": {"id": "a1"}}},
        )
        assert _sent(session)["variables"] == {
            "id": "a1",
            "input": {"title": "T", "metadata": {"k": "v"}},
        }
        assert result["attachment"]["id"] == "a1"

    def test_list_for_url(self):
        result, session = _run(
            "linear.list_attachments_for_url",
            {"url": "https://github.com/o/r/pull/1"},
            {"attachmentsForURL": {"nodes": [{"id": "a1"}], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {
            "url": "https://github.com/o/r/pull/1",
            "first": 50,
        }
        assert result["attachments"] == [{"id": "a1"}]

    def test_link_url(self):
        result, session = _run(
            "linear.link_url_to_issue",
            {"issue_id": "ENG-1", "url": "https://example.com", "title": "Ex"},
            {"attachmentLinkURL": {"success": True, "attachment": {"id": "a1"}}},
        )
        sent = _sent(session)
        assert (
            "attachmentLinkURL(issueId: $issueId, url: $url, title: $title)"
            in (sent["query"])
        )
        assert sent["variables"] == {
            "issueId": "ENG-1",
            "url": "https://example.com",
            "title": "Ex",
        }
        assert result["attachment"]["id"] == "a1"


class TestWorkspace:
    def test_organization(self):
        result, session = _run(
            "linear.get_organization",
            {},
            {"organization": {"id": "o1", "name": "Acme"}},
        )
        query = _sent(session)["query"]
        assert "organization {" in query
        assert "securitySettings" in query
        assert "allowMembersToInvite" not in query
        assert result["organization"]["name"] == "Acme"

    @pytest.mark.parametrize(
        "capability,params,field,deprecated,replacement",
        [
            ("linear.get_team", {"team_id": "t1"}, "team", "private", "visibility"),
            (
                "linear.get_user_settings",
                {},
                "userSettings",
                "unsubscribedFrom",
                "autoAssignToSelf",
            ),
        ],
    )
    def test_skips_deprecated_fields(
        self, capability, params, field, deprecated, replacement
    ):
        _, session = _run(capability, params, {field: {"id": "x1"}})
        words = _sent(session)["query"].split()
        assert deprecated not in words
        assert replacement in words

    def test_rate_limit_status(self):
        result, session = _run(
            "linear.get_rate_limit_status",
            {},
            {"rateLimitStatus": {"kind": "api", "limits": [{"type": "requests"}]}},
        )
        assert "rateLimitStatus" in _sent(session)["query"]
        assert result["rate_limit"]["kind"] == "api"

    def test_semantic_search(self):
        result, session = _run(
            "linear.semantic_search",
            {"query": "login bugs", "types": ["issue"], "max_results": 5},
            {"semanticSearch": {"results": [{"id": "i1", "type": "issue"}]}},
        )
        assert _sent(session)["variables"] == {
            "query": "login bugs",
            "types": ["issue"],
            "maxResults": 5,
        }
        assert result["results"] == [{"id": "i1", "type": "issue"}]


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler_and_scope_option(self):
        from capabilities import CAPABILITIES, _SCOPE_OPTIONS

        listed = {c for option in _SCOPE_OPTIONS for c in option["capabilities"]}
        for cap in CAPABILITIES:
            cid = cap["capability_id"]
            assert cid in listed, cid
            adapter = _adapter_with(fake_session([_gql_ok({}), _gql_ok({})]))
            try:
                adapter.execute(cid, {}, OAUTH_CREDS)
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message, cid

    def test_writes_are_destructive(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            scope = cap["required_scopes"][0]
            verb = cap["capability_id"].split(".", 1)[1].split("_", 1)[0]
            is_write = scope in {"write", "timeSchedule:write"} or (
                scope == "admin" and verb not in {"list", "get"}
            )
            assert bool(cap.get("destructive")) == is_write, cap["capability_id"]

    def test_param_descriptions_are_short_ui_copy(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"]["properties"].items():
                text = prop.get("description", "")
                assert len(text) <= 100, (cap["capability_id"], name)
                assert "\u2014" not in text and "\u2013" not in text, name


class TestNotifications:
    def test_list_filters_by_type(self):
        result, session = _run(
            "linear.list_notifications",
            {"type": "issueAssignedToYou", "include_archived": True, "first": 10},
            {"notifications": {"nodes": [{"id": "n1"}], "pageInfo": {}}},
        )
        sent = _sent(session)
        assert "notifications(" in sent["query"]
        assert "... on IssueNotification" in sent["query"]
        assert sent["variables"] == {
            "first": 10,
            "filter": {"type": {"eq": "issueAssignedToYou"}},
            "includeArchived": True,
        }
        assert result["notifications"] == [{"id": "n1"}]

    def test_inbox_unread_only(self):
        result, session = _run(
            "linear.list_inbox_notifications",
            {"unread_only": True},
            {"inboxNotifications": {"nodes": [{"id": "n1"}], "pageInfo": {}}},
        )
        assert "inboxNotifications(" in _sent(session)["query"]
        assert _sent(session)["variables"] == {"first": 50, "unreadOnly": True}
        assert result["notifications"] == [{"id": "n1"}]

    def test_update_marks_read(self):
        result, session = _run(
            "linear.update_notification",
            {"notification_id": "n1", "read_at": "2026-10-28T10:00:00Z"},
            {"notificationUpdate": {"success": True, "notification": {"id": "n1"}}},
        )
        assert _sent(session)["variables"] == {
            "id": "n1",
            "input": {"readAt": "2026-10-28T10:00:00Z"},
        }
        assert result["notification"]["id"] == "n1"

    def test_update_without_fields_is_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.update_notification", {"notification_id": "n1"}, OAUTH_CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_mark_read_all_for_issue_defaults_to_now(self):
        result, session = _run(
            "linear.mark_notifications_read",
            {"issue_id": "ENG-1"},
            {
                "notificationMarkReadAll": {
                    "success": True,
                    "notifications": [{"id": "n1"}, {"id": "n2"}],
                }
            },
        )
        sent = _sent(session)
        assert (
            "notificationMarkReadAll(input: $input, readAt: $readAt)" in (sent["query"])
        )
        assert sent["variables"]["input"] == {"issueId": "ENG-1"}
        assert sent["variables"]["readAt"].endswith("Z")
        assert result == {"notification_ids": ["n1", "n2"]}

    def test_snooze_all(self):
        _, session = _run(
            "linear.snooze_notifications",
            {"project_id": "p1", "snoozed_until_at": "2026-11-01T09:00:00Z"},
            {"notificationSnoozeAll": {"success": True, "notifications": []}},
        )
        assert _sent(session)["variables"] == {
            "input": {"projectId": "p1"},
            "snoozedUntilAt": "2026-11-01T09:00:00Z",
        }

    def test_unsnooze_all(self):
        _, session = _run(
            "linear.unsnooze_notifications",
            {"notification_id": "n1"},
            {"notificationUnsnoozeAll": {"success": True, "notifications": []}},
        )
        sent = _sent(session)
        assert "unsnoozedAt: $unsnoozedAt" in sent["query"]
        assert sent["variables"]["input"] == {"id": "n1"}

    @pytest.mark.parametrize(
        "capability,op",
        [
            ("linear.archive_notifications", "notificationArchiveAll"),
            ("linear.mark_notifications_unread", "notificationMarkUnreadAll"),
        ],
    )
    def test_batch_without_time(self, capability, op):
        result, session = _run(
            capability,
            {"initiative_update_id": "iu1"},
            {op: {"success": True, "notifications": [{"id": "n1"}]}},
        )
        sent = _sent(session)
        assert f"{op}(input: $input)" in sent["query"]
        assert sent["variables"] == {"input": {"initiativeUpdateId": "iu1"}}
        assert result == {"notification_ids": ["n1"]}

    def test_batch_needs_exactly_one_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.archive_notifications",
                {"issue_id": "ENG-1", "project_id": "p1"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestNotificationSubscriptions:
    def test_list(self):
        result, session = _run(
            "linear.list_notification_subscriptions",
            {},
            {"notificationSubscriptions": {"nodes": [{"id": "s1"}], "pageInfo": {}}},
        )
        assert "notificationSubscriptions(" in _sent(session)["query"]
        assert result["subscriptions"] == [{"id": "s1"}]

    def test_create_for_team_view(self):
        result, session = _run(
            "linear.create_notification_subscription",
            {"team_id": "t1", "context_view_type": "triage", "active": True},
            {
                "notificationSubscriptionCreate": {
                    "success": True,
                    "notificationSubscription": {"id": "s1"},
                }
            },
        )
        assert _sent(session)["variables"]["input"] == {
            "teamId": "t1",
            "active": True,
            "contextViewType": "triage",
        }
        assert result["subscription"]["id"] == "s1"

    def test_create_needs_one_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.create_notification_subscription", {}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        _, session = _run(
            "linear.update_notification_subscription",
            {"subscription_id": "s1", "active": False},
            {
                "notificationSubscriptionUpdate": {
                    "success": True,
                    "notificationSubscription": {"id": "s1"},
                }
            },
        )
        assert _sent(session)["variables"] == {
            "id": "s1",
            "input": {"active": False},
        }


class TestCustomViews:
    def test_list_filters(self):
        result, session = _run(
            "linear.list_custom_views",
            {"team_id": "t1", "shared": True},
            {"customViews": {"nodes": [{"id": "v1"}], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {
            "first": 50,
            "filter": {"team": {"id": {"eq": "t1"}}, "shared": {"eq": True}},
        }
        assert result["custom_views"] == [{"id": "v1"}]

    def test_view_issues(self):
        result, session = _run(
            "linear.list_custom_view_issues",
            {"view_id": "v1"},
            {
                "customView": {
                    "issues": {"nodes": [{"id": "i1", "priority": 1}], "pageInfo": {}}
                }
            },
        )
        assert _sent(session)["variables"] == {"id": "v1", "first": 50}
        assert result["issues"][0]["priority_label"] == "urgent"

    def test_has_subscribers(self):
        result, session = _run(
            "linear.custom_view_has_subscribers",
            {"view_id": "v1"},
            {"customViewHasSubscribers": {"hasSubscribers": True}},
        )
        assert "customViewHasSubscribers(id: $id)" in _sent(session)["query"]
        assert result == {"view_id": "v1", "has_subscribers": True}

    def test_create(self):
        result, session = _run(
            "linear.create_custom_view",
            {
                "name": "My bugs",
                "shared": False,
                "filter_data": {"labels": {"name": {"eq": "Bug"}}},
            },
            {"customViewCreate": {"success": True, "customView": {"id": "v1"}}},
        )
        assert _sent(session)["variables"]["input"] == {
            "name": "My bugs",
            "shared": False,
            "filterData": {"labels": {"name": {"eq": "Bug"}}},
        }
        assert result["custom_view"]["id"] == "v1"

    def test_update(self):
        _, session = _run(
            "linear.update_custom_view",
            {"view_id": "v1", "name": "Renamed"},
            {"customViewUpdate": {"success": True, "customView": {"id": "v1"}}},
        )
        assert _sent(session)["variables"] == {
            "id": "v1",
            "input": {"name": "Renamed"},
        }


_INTERNAL_INPUTS = [
    ("linear.create_document", ["team_id", "initiative_id", "parent_document_id"]),
    ("linear.update_document", ["team_id", "initiative_id", "parent_document_id"]),
    ("linear.create_favorite", ["initiative_id", "initiative_label_id"]),
    ("linear.create_custom_view", ["initiative_filter_data"]),
    (
        "linear.update_custom_view",
        ["project_id", "initiative_id", "initiative_filter_data"],
    ),
    ("linear.update_user_settings", ["priority_inbox_enabled"]),
    ("linear.create_team", ["private"]),
    ("linear.add_team_member", ["owner"]),
    ("linear.update_team_membership", ["owner"]),
]


class TestInternalInputsHidden:
    @pytest.mark.parametrize("capability,names", _INTERNAL_INPUTS)
    def test_not_in_schema(self, capability, names):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        props = cap["parameter_schema"]["properties"]
        assert not set(names) & set(props)

    def test_document_parent_params_not_sent(self):
        _, session = _run(
            "linear.create_document",
            {"title": "Spec", "project_id": "p1", "team_id": "t1"},
            {"documentCreate": {"success": True, "document": {"id": "d1"}}},
        )
        assert _sent(session)["variables"]["input"] == {
            "title": "Spec",
            "projectId": "p1",
        }

    def test_custom_view_update_ignores_project(self):
        _, session = _run(
            "linear.update_custom_view",
            {"view_id": "v1", "name": "N", "project_id": "p1"},
            {"customViewUpdate": {"success": True, "customView": {"id": "v1"}}},
        )
        assert _sent(session)["variables"]["input"] == {"name": "N"}


class TestFavorites:
    def test_list(self):
        result, session = _run(
            "linear.list_favorites",
            {},
            {"favorites": {"nodes": [{"id": "f1"}], "pageInfo": {}}},
        )
        assert "favorites(first: $first" in _sent(session)["query"]
        assert result["favorites"] == [{"id": "f1"}]

    def test_create_project_favorite_in_folder(self):
        result, session = _run(
            "linear.create_favorite",
            {"project_id": "p1", "parent_id": "f0"},
            {"favoriteCreate": {"success": True, "favorite": {"id": "f1"}}},
        )
        assert _sent(session)["variables"]["input"] == {
            "projectId": "p1",
            "parentId": "f0",
        }
        assert result["favorite"]["id"] == "f1"

    def test_create_needs_one_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.create_favorite",
                {"project_id": "p1", "issue_id": "ENG-1"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        _, session = _run(
            "linear.update_favorite",
            {"favorite_id": "f1", "sort_order": 2.5},
            {"favoriteUpdate": {"success": True, "favorite": {"id": "f1"}}},
        )
        assert _sent(session)["variables"] == {
            "id": "f1",
            "input": {"sortOrder": 2.5},
        }


class TestTemplates:
    def test_list_all(self):
        result, session = _run(
            "linear.list_templates", {}, {"templates": [{"id": "tp1"}]}
        )
        assert "templates {" in _sent(session)["query"]
        assert result["templates"] == [{"id": "tp1"}]

    def test_list_filtered_uses_template_search(self):
        result, session = _run(
            "linear.list_templates",
            {"type": "issue", "team_id": "t1"},
            {"templateSearch": [{"id": "tp1"}]},
        )
        sent = _sent(session)
        assert "templateSearch(filter: $filter" in sent["query"]
        assert sent["variables"] == {
            "filter": {"type": {"eq": "issue"}, "team": {"id": {"eq": "t1"}}}
        }
        assert result["templates"] == [{"id": "tp1"}]

    def test_create(self):
        result, session = _run(
            "linear.create_template",
            {
                "type": "issue",
                "name": "Bug report",
                "team_id": "t1",
                "template_data": {"title": "Bug: "},
            },
            {"templateCreate": {"success": True, "template": {"id": "tp1"}}},
        )
        assert _sent(session)["variables"]["input"] == {
            "type": "issue",
            "name": "Bug report",
            "teamId": "t1",
            "templateData": {"title": "Bug: "},
        }
        assert result["template"]["id"] == "tp1"

    def test_update(self):
        _, session = _run(
            "linear.update_template",
            {"template_id": "tp1", "name": "Bug"},
            {"templateUpdate": {"success": True, "template": {"id": "tp1"}}},
        )
        assert _sent(session)["variables"] == {"id": "tp1", "input": {"name": "Bug"}}


class TestEmojis:
    def test_list_by_name(self):
        result, session = _run(
            "linear.list_emojis",
            {"name": "shipit"},
            {"emojis": {"nodes": [{"id": "e1"}], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {
            "first": 50,
            "filter": {"name": {"eq": "shipit"}},
        }
        assert result["emojis"] == [{"id": "e1"}]

    def test_create(self):
        result, session = _run(
            "linear.create_emoji",
            {"name": "shipit", "url": "https://example.com/s.png"},
            {"emojiCreate": {"success": True, "emoji": {"id": "e1"}}},
        )
        assert _sent(session)["variables"] == {
            "input": {"name": "shipit", "url": "https://example.com/s.png"}
        }
        assert result["emoji"]["id"] == "e1"


class TestInitiativeLabels:
    def test_list(self):
        result, session = _run(
            "linear.list_initiative_labels",
            {"include_archived": False},
            {"initiativeLabels": {"nodes": [{"id": "il1"}], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {"first": 50, "includeArchived": False}
        assert result["initiative_labels"] == [{"id": "il1"}]

    def test_create(self):
        _, session = _run(
            "linear.create_initiative_label",
            {"name": "Q4", "color": "#ff0000"},
            {"initiativeLabelCreate": {"success": True, "initiativeLabel": {}}},
        )
        assert _sent(session)["variables"] == {
            "input": {"name": "Q4", "color": "#ff0000"}
        }

    def test_update(self):
        _, session = _run(
            "linear.update_initiative_label",
            {"label_id": "il1", "name": "Q1"},
            {"initiativeLabelUpdate": {"success": True, "initiativeLabel": {}}},
        )
        assert _sent(session)["variables"] == {"id": "il1", "input": {"name": "Q1"}}

    @pytest.mark.parametrize(
        "capability,op",
        [
            ("linear.retire_initiative_label", "initiativeLabelRetire"),
            ("linear.restore_initiative_label", "initiativeLabelRestore"),
        ],
    )
    def test_retire_restore(self, capability, op):
        result, session = _run(
            capability,
            {"label_id": "il1"},
            {op: {"success": True, "initiativeLabel": {"id": "il1"}}},
        )
        assert f"{op}(id: $id)" in _sent(session)["query"]
        assert result["initiative_label"]["id"] == "il1"

    @pytest.mark.parametrize(
        "capability,op",
        [
            ("linear.add_initiative_label", "initiativeAddLabel"),
            ("linear.remove_initiative_label", "initiativeRemoveLabel"),
        ],
    )
    def test_apply_label(self, capability, op):
        result, session = _run(
            capability,
            {"initiative_id": "in1", "label_id": "il1"},
            {op: {"success": True, "initiative": {"id": "in1"}}},
        )
        sent = _sent(session)
        assert f"{op}(id: $id, labelId: $labelId)" in sent["query"]
        assert sent["variables"] == {"id": "in1", "labelId": "il1"}
        assert result["initiative"]["id"] == "in1"


class TestInitiativeRelations:
    def test_list(self):
        result, session = _run(
            "linear.list_initiative_relations",
            {},
            {"initiativeRelations": {"nodes": [{"id": "r1"}], "pageInfo": {}}},
        )
        assert "initiativeRelations(" in _sent(session)["query"]
        assert result["initiative_relations"] == [{"id": "r1"}]

    def test_create(self):
        result, session = _run(
            "linear.create_initiative_relation",
            {"initiative_id": "in1", "related_initiative_id": "in2"},
            {
                "initiativeRelationCreate": {
                    "success": True,
                    "initiativeRelation": {"id": "r1"},
                }
            },
        )
        assert _sent(session)["variables"] == {
            "input": {"initiativeId": "in1", "relatedInitiativeId": "in2"}
        }
        assert result["initiative_relation"]["id"] == "r1"

    def test_update_requires_sort_order(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.update_initiative_relation", {"relation_id": "r1"}, OAUTH_CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        _, session = _run(
            "linear.update_initiative_relation",
            {"relation_id": "r1", "sort_order": 0},
            {"initiativeRelationUpdate": {"success": True, "initiativeRelation": {}}},
        )
        assert _sent(session)["variables"] == {"id": "r1", "input": {"sortOrder": 0}}


class TestInitiativeAndProjectExtras:
    def test_reorder_initiative_project(self):
        result, session = _run(
            "linear.reorder_initiative_project",
            {"link_id": "l1", "sort_order": 3},
            {
                "initiativeToProjectUpdate": {
                    "success": True,
                    "initiativeToProject": {"id": "l1"},
                }
            },
        )
        assert _sent(session)["variables"] == {"id": "l1", "input": {"sortOrder": 3}}
        assert result["initiative_to_project"]["id"] == "l1"

    def test_remind_initiative_update(self):
        result, session = _run(
            "linear.remind_initiative_update",
            {"initiative_id": "in1", "user_id": "u1"},
            {"createInitiativeUpdateReminder": {"success": True}},
        )
        sent = _sent(session)
        assert (
            "createInitiativeUpdateReminder(initiativeId: $initiativeId, "
            "userId: $userId)" in sent["query"]
        )
        assert sent["variables"] == {"initiativeId": "in1", "userId": "u1"}
        assert result == {"initiative_id": "in1", "reminded": True}

    def test_remind_project_update_defaults_to_lead(self):
        result, session = _run(
            "linear.remind_project_update",
            {"project_id": "p1"},
            {"createProjectUpdateReminder": {"success": True}},
        )
        assert _sent(session)["variables"] == {"projectId": "p1"}
        assert result == {"project_id": "p1", "reminded": True}

    def test_disable_project_sync(self):
        result, session = _run(
            "linear.disable_project_sync",
            {"project_id": "p1", "sync_source": "jira"},
            {"projectExternalSyncDisable": {"success": True, "project": {"id": "p1"}}},
        )
        assert _sent(session)["variables"] == {"projectId": "p1", "syncSource": "jira"}
        assert result["project"]["id"] == "p1"


class TestIssueSharingAndSync:
    @pytest.mark.parametrize(
        "capability,op",
        [
            ("linear.share_issue", "issueShare"),
            ("linear.unshare_issue", "issueUnshare"),
        ],
    )
    def test_share(self, capability, op):
        result, session = _run(
            capability,
            {"issue_id": "ENG-1", "user_id": "u1"},
            {op: {"success": True, "issue": {"id": "i1", "priority": 2}}},
        )
        sent = _sent(session)
        assert f"{op}(id: $id, userId: $userId)" in sent["query"]
        assert sent["variables"] == {"id": "ENG-1", "userId": "u1"}
        assert result["issue"]["priority_label"] == "high"

    def test_disable_issue_sync(self):
        result, session = _run(
            "linear.disable_issue_sync",
            {"attachment_id": "a1"},
            {"issueExternalSyncDisable": {"success": True, "issue": {"id": "i1"}}},
        )
        assert _sent(session)["variables"] == {"attachmentId": "a1"}
        assert result["issue"]["id"] == "i1"

    def test_figma_search(self):
        result, session = _run(
            "linear.find_issues_by_figma_file",
            {"file_key": "AbC123"},
            {"issueFigmaFileKeySearch": {"nodes": [{"id": "i1"}], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {"fileKey": "AbC123", "first": 50}
        assert result["issues"] == [{"id": "i1"}]


class TestWorkspaceComments:
    def test_list_all_filters(self):
        result, session = _run(
            "linear.list_all_comments",
            {"user_id": "u1", "document_id": "d1", "body_contains": "ship"},
            {"comments": {"nodes": [{"id": "c1"}], "pageInfo": {}}},
        )
        sent = _sent(session)
        assert "comments(" in sent["query"]
        assert sent["variables"]["filter"] == {
            "user": {"id": {"eq": "u1"}},
            "documentContent": {"document": {"id": {"eq": "d1"}}},
            "body": {"containsIgnoreCase": "ship"},
        }
        assert result["comments"] == [{"id": "c1"}]

    def test_comment_on_project_update(self):
        result, session = _run(
            "linear.create_update_comment",
            {"project_update_id": "pu1", "body": "Nice"},
            {"commentCreate": {"success": True, "comment": {"id": "c1"}}},
        )
        assert _sent(session)["variables"] == {
            "input": {"projectUpdateId": "pu1", "body": "Nice"}
        }
        assert result["comment"]["id"] == "c1"

    def test_update_comment_needs_one_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.create_update_comment", {"body": "x"}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_document_comment_resolves_content_id(self):
        result, session = _run(
            "linear.create_document_comment",
            {"document_id": "d1", "body": "Typo", "quoted_text": "teh"},
            {"document": {"id": "d1", "documentContentId": "dc1"}},
            {"commentCreate": {"success": True, "comment": {"id": "c1"}}},
        )
        assert _sent(session, 0)["variables"] == {"id": "d1"}
        assert _sent(session, 1)["variables"] == {
            "input": {"documentContentId": "dc1", "body": "Typo", "quotedText": "teh"}
        }
        assert result["comment"]["id"] == "c1"


class TestTeamAndDocumentExtras:
    def test_administrable_teams(self):
        result, session = _run(
            "linear.list_administrable_teams",
            {},
            {"administrableTeams": {"nodes": [{"id": "t1"}], "pageInfo": {}}},
        )
        assert "administrableTeams(" in _sent(session)["query"]
        assert result["teams"] == [{"id": "t1"}]

    def test_delete_team_cycles(self):
        result, session = _run(
            "linear.delete_team_cycles",
            {"team_id": "t1"},
            {"teamCyclesDelete": {"success": True, "team": {"id": "t1"}}},
        )
        assert "teamCyclesDelete(id: $id)" in _sent(session)["query"]
        assert result["team"]["id"] == "t1"

    def test_document_history(self):
        result, session = _run(
            "linear.get_document_history",
            {"document_id": "d1"},
            {"document": {"id": "d1", "documentContentId": "dc1"}},
            {"documentContentHistory": {"success": True, "history": [{"id": "h1"}]}},
        )
        assert _sent(session, 1)["variables"] == {"id": "dc1"}
        assert result == {"document_id": "d1", "history": [{"id": "h1"}]}

    def test_document_without_content_is_not_found(self):
        session = fake_session([_gql_ok({"document": {"id": "d1"}})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.get_document_history", {"document_id": "d1"}, OAUTH_CREDS
            )
        assert exc.value.code == NOT_FOUND


class TestUsersAndSettings:
    def test_get_settings_skips_calendar_hash(self):
        result, session = _run(
            "linear.get_user_settings", {}, {"userSettings": {"id": "us1"}}
        )
        assert "calendarHash" not in _sent(session)["query"]
        assert result["user_settings"]["id"] == "us1"

    def test_update_settings_looks_up_id(self):
        result, session = _run(
            "linear.update_user_settings",
            {"subscribed_to_changelog": False},
            {"userSettings": {"id": "us1"}},
            {"userSettingsUpdate": {"success": True, "userSettings": {"id": "us1"}}},
        )
        assert _sent(session, 1)["variables"] == {
            "id": "us1",
            "input": {"subscribedToChangelog": False},
        }
        assert result["user_settings"]["id"] == "us1"

    def test_update_user(self):
        result, session = _run(
            "linear.update_user",
            {"user_id": "u1", "status_label": "On leave", "title": "Eng"},
            {"userUpdate": {"success": True, "user": {"id": "u1"}}},
        )
        sent = _sent(session)
        assert "inviteHash" not in sent["query"]
        assert sent["variables"] == {
            "id": "u1",
            "input": {"title": "Eng", "statusLabel": "On leave"},
        }
        assert result["user"]["id"] == "u1"

    def test_change_role(self):
        result, session = _run(
            "linear.change_user_role",
            {"user_id": "u1", "role": "admin"},
            {"userChangeRole": {"success": True}},
        )
        sent = _sent(session)
        assert "userChangeRole(id: $id, role: $role)" in sent["query"]
        assert sent["variables"] == {"id": "u1", "role": "admin"}
        assert result == {"user_id": "u1", "role": "admin"}


class TestWebhooks:
    def test_list_never_selects_secret(self):
        result, session = _run(
            "linear.list_webhooks",
            {},
            {"webhooks": {"nodes": [{"id": "w1"}], "pageInfo": {}}},
        )
        assert "secret" not in _sent(session)["query"]
        assert result["webhooks"] == [{"id": "w1"}]

    def test_create(self):
        result, session = _run(
            "linear.create_webhook",
            {
                "url": "https://hooks.example.com/linear",
                "resource_types": ["Issue", "Comment"],
                "team_id": "t1",
                "secret": "s3cr3t",
            },
            {"webhookCreate": {"success": True, "webhook": {"id": "w1"}}},
        )
        sent = _sent(session)
        assert sent["variables"]["input"] == {
            "url": "https://hooks.example.com/linear",
            "resourceTypes": ["Issue", "Comment"],
            "secret": "s3cr3t",
            "teamId": "t1",
        }
        assert "secret" not in sent["query"].split("webhook {", 1)[1]
        assert result["webhook"]["id"] == "w1"

    def test_create_needs_team_or_all_public(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.create_webhook",
                {"url": "https://x", "resource_types": ["Issue"]},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        _, session = _run(
            "linear.update_webhook",
            {"webhook_id": "w1", "enabled": False},
            {"webhookUpdate": {"success": True, "webhook": {"id": "w1"}}},
        )
        assert _sent(session)["variables"] == {"id": "w1", "input": {"enabled": False}}


class TestAuditAndInvites:
    def test_audit_entries_filters(self):
        result, session = _run(
            "linear.list_audit_entries",
            {
                "type": "userLogin",
                "actor_id": "u1",
                "created_after": "2026-10-01T00:00:00Z",
            },
            {"auditEntries": {"nodes": [{"id": "ae1"}], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {
            "first": 50,
            "filter": {
                "type": {"eq": "userLogin"},
                "actor": {"id": {"eq": "u1"}},
                "createdAt": {"gt": "2026-10-01T00:00:00Z"},
            },
        }
        assert result["audit_entries"] == [{"id": "ae1"}]

    def test_audit_entry_types(self):
        result, session = _run(
            "linear.list_audit_entry_types",
            {},
            {"auditEntryTypes": [{"type": "userLogin", "description": "Login"}]},
        )
        sent = _sent(session)
        assert "auditEntryTypes {" in sent["query"]
        assert not sent.get("variables")
        assert result["audit_entry_types"][0]["type"] == "userLogin"

    def test_list_invites(self):
        result, session = _run(
            "linear.list_organization_invites",
            {},
            {"organizationInvites": {"nodes": [{"id": "oi1"}], "pageInfo": {}}},
        )
        assert "organizationInvites(" in _sent(session)["query"]
        assert result["invites"] == [{"id": "oi1"}]

    def test_create_invite(self):
        result, session = _run(
            "linear.create_organization_invite",
            {"email": "new@example.com", "role": "guest", "team_ids": ["t1"]},
            {
                "organizationInviteCreate": {
                    "success": True,
                    "organizationInvite": {"id": "oi1"},
                }
            },
        )
        assert _sent(session)["variables"] == {
            "input": {"email": "new@example.com", "role": "guest", "teamIds": ["t1"]}
        }
        assert result["invite"]["id"] == "oi1"

    def test_update_invite(self):
        _, session = _run(
            "linear.update_organization_invite",
            {"invite_id": "oi1", "team_ids": []},
            {"organizationInviteUpdate": {"success": True, "organizationInvite": {}}},
        )
        assert _sent(session)["variables"] == {"id": "oi1", "input": {"teamIds": []}}


class TestCustomers:
    def test_list_filters(self):
        result, session = _run(
            "linear.list_customers",
            {"name_contains": "acme", "domain": "acme.com", "tier_id": "ct1"},
            {"customers": {"nodes": [{"id": "c1"}], "pageInfo": {}}},
        )
        sent = _sent(session)
        assert "customers(" in sent["query"]
        assert sent["variables"] == {
            "first": 50,
            "filter": {
                "name": {"containsIgnoreCase": "acme"},
                "domains": {"some": {"eq": "acme.com"}},
                "tier": {"id": {"eq": "ct1"}},
            },
        }
        assert result["customers"] == [{"id": "c1"}]

    def test_get_includes_needs(self):
        result, session = _run(
            "linear.get_customer",
            {"customer_id": "acme"},
            {"customer": {"id": "c1", "needs": []}},
        )
        sent = _sent(session)
        assert "customer(id: $id)" in sent["query"]
        assert "needs {" in sent["query"]
        assert sent["variables"] == {"id": "acme"}
        assert result["customer"]["id"] == "c1"

    def test_create(self):
        result, session = _run(
            "linear.create_customer",
            {"name": "Acme", "domains": ["acme.com"], "revenue": 1000},
            {"customerCreate": {"success": True, "customer": {"id": "c1"}}},
        )
        sent = _sent(session)
        assert "customerCreate(input: $input)" in sent["query"]
        assert sent["variables"] == {
            "input": {"name": "Acme", "domains": ["acme.com"], "revenue": 1000}
        }
        assert result["customer"]["id"] == "c1"

    def test_update_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.update_customer", {"customer_id": "c1"}, OAUTH_CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_upsert_by_external_id(self):
        _, session = _run(
            "linear.upsert_customer",
            {"external_id": "crm-1", "name": "Acme", "tier_name": "Enterprise"},
            {"customerUpsert": {"success": True, "customer": {"id": "c1"}}},
        )
        assert _sent(session)["variables"] == {
            "input": {"externalId": "crm-1", "name": "Acme", "tierName": "Enterprise"}
        }

    def test_upsert_rejects_tier_id_and_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.upsert_customer",
                {"external_id": "x", "tier_id": "t", "tier_name": "T"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_merge(self):
        result, session = _run(
            "linear.merge_customers",
            {"source_customer_id": "c2", "target_customer_id": "c1"},
            {"customerMerge": {"success": True, "customer": {"id": "c1"}}},
        )
        sent = _sent(session)
        assert "customerMerge(sourceCustomerId: $sourceCustomerId" in sent["query"]
        assert sent["variables"] == {"sourceCustomerId": "c2", "targetCustomerId": "c1"}
        assert result == {"customer": {"id": "c1"}, "merged_customer_id": "c2"}

    def test_merge_rejects_same_customer(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.merge_customers",
                {"source_customer_id": "c1", "target_customer_id": "c1"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,op,key",
        [
            ("linear.unsync_customer", "customerUnsync", "customer"),
            ("linear.delete_customer", "customerDelete", "deleted_customer_id"),
        ],
    )
    def test_by_id(self, capability, op, key):
        result, session = _run(
            capability,
            {"customer_id": "c1"},
            {op: {"success": True, "customer": {"id": "c1"}}},
        )
        assert f"{op}(id: $id)" in _sent(session)["query"]
        assert key in result


class TestCustomerNeeds:
    def test_list_filters(self):
        result, session = _run(
            "linear.list_customer_needs",
            {"customer_id": "c1", "important_only": True, "include_archived": True},
            {"customerNeeds": {"nodes": [{"id": "n1"}], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {
            "first": 50,
            "filter": {"customer": {"id": {"eq": "c1"}}, "priority": {"eq": 1}},
            "includeArchived": True,
        }
        assert result["customer_needs"] == [{"id": "n1"}]

    def test_get(self):
        result, session = _run(
            "linear.get_customer_need",
            {"need_id": "n1"},
            {"customerNeed": {"id": "n1"}},
        )
        assert "customerNeed(id: $id)" in _sent(session)["query"]
        assert result["customer_need"]["id"] == "n1"

    def test_create(self):
        result, session = _run(
            "linear.create_customer_need",
            {
                "customer_id": "c1",
                "issue_id": "ENG-1",
                "body": "Need SSO",
                "priority": 1,
            },
            {"customerNeedCreate": {"success": True, "need": {"id": "n1"}}},
        )
        assert _sent(session)["variables"] == {
            "input": {
                "customerId": "c1",
                "issueId": "ENG-1",
                "body": "Need SSO",
                "priority": 1,
            }
        }
        assert result["customer_need"]["id"] == "n1"

    def test_create_needs_issue_or_attachment(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.create_customer_need", {"customer_id": "c1"}, OAUTH_CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_from_attachment(self):
        _, session = _run(
            "linear.create_customer_need_from_attachment",
            {"attachment_id": "a1"},
            {"customerNeedCreateFromAttachment": {"success": True, "need": {}}},
        )
        assert _sent(session)["variables"] == {"input": {"attachmentId": "a1"}}

    def test_update_returns_related_ids(self):
        result, session = _run(
            "linear.update_customer_need",
            {"need_id": "n1", "priority": 1, "apply_priority_to_related_needs": True},
            {
                "customerNeedUpdate": {
                    "success": True,
                    "need": {"id": "n1"},
                    "updatedRelatedNeeds": [{"id": "n2"}],
                }
            },
        )
        assert _sent(session)["variables"] == {
            "id": "n1",
            "input": {"priority": 1, "applyPriorityToRelatedNeeds": True},
            "clearAttachment": False,
        }
        assert result["updated_related_need_ids"] == ["n2"]

    def test_delete_keep_attachment(self):
        result, session = _run(
            "linear.delete_customer_need",
            {"need_id": "n1", "keep_attachment": True},
            {"customerNeedDelete": {"success": True}},
        )
        sent = _sent(session)
        assert (
            "customerNeedDelete(id: $id, keepAttachment: $keepAttachment)"
            in (sent["query"])
        )
        assert sent["variables"] == {"id": "n1", "keepAttachment": True}
        assert result == {"deleted_need_id": "n1"}

    @pytest.mark.parametrize(
        "capability,op",
        [
            ("linear.archive_customer_need", "customerNeedArchive"),
            ("linear.unarchive_customer_need", "customerNeedUnarchive"),
        ],
    )
    def test_archive(self, capability, op):
        _, session = _run(capability, {"need_id": "n1"}, {op: {"success": True}})
        assert f"{op}(id: $id)" in _sent(session)["query"]


class TestCustomerStatusesAndTiers:
    @pytest.mark.parametrize(
        "capability,field,key",
        [
            ("linear.list_customer_statuses", "customerStatuses", "customer_statuses"),
            ("linear.list_customer_tiers", "customerTiers", "customer_tiers"),
        ],
    )
    def test_list(self, capability, field, key):
        result, session = _run(
            capability, {}, {field: {"nodes": [{"id": "x1"}], "pageInfo": {}}}
        )
        assert f"{field}(" in _sent(session)["query"]
        assert result[key] == [{"id": "x1"}]

    @pytest.mark.parametrize(
        "capability,op,key",
        [
            ("linear.create_customer_status", "customerStatusCreate", "status"),
            ("linear.create_customer_tier", "customerTierCreate", "tier"),
        ],
    )
    def test_create(self, capability, op, key):
        _, session = _run(
            capability,
            {"display_name": "Active", "color": "#00ff00"},
            {op: {"success": True, key: {"id": "x1"}}},
        )
        assert _sent(session)["variables"] == {
            "input": {"displayName": "Active", "color": "#00ff00"}
        }

    def test_create_needs_a_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.create_customer_tier", {"color": "#fff"}, OAUTH_CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_tier(self):
        result, session = _run(
            "linear.update_customer_tier",
            {"tier_id": "t1", "position": 2},
            {"customerTierUpdate": {"success": True, "tier": {"id": "t1"}}},
        )
        assert _sent(session)["variables"] == {"id": "t1", "input": {"position": 2}}
        assert result["customer_tier"]["id"] == "t1"

    @pytest.mark.parametrize(
        "capability,param,op",
        [
            ("linear.delete_customer_status", "status_id", "customerStatusDelete"),
            ("linear.delete_customer_tier", "tier_id", "customerTierDelete"),
        ],
    )
    def test_delete(self, capability, param, op):
        result, session = _run(capability, {param: "x1"}, {op: {"success": True}})
        assert f"{op}(id: $id)" in _sent(session)["query"]
        assert list(result.values()) == ["x1"]


class TestReleasePipelines:
    def test_list_filters(self):
        result, session = _run(
            "linear.list_release_pipelines",
            {"team_id": "t1", "type": "scheduled", "is_production": False},
            {"releasePipelines": {"nodes": [{"id": "rp1"}], "pageInfo": {}}},
        )
        sent = _sent(session)
        assert "releasePipelines(" in sent["query"]
        assert sent["variables"] == {
            "first": 50,
            "filter": {
                "teams": {"some": {"id": {"eq": "t1"}}},
                "type": {"eq": "scheduled"},
                "isProduction": {"eq": False},
            },
        }
        assert result["release_pipelines"] == [{"id": "rp1"}]

    def test_get_includes_stages(self):
        result, session = _run(
            "linear.get_release_pipeline",
            {"pipeline_id": "web"},
            {"releasePipeline": {"id": "rp1"}},
        )
        sent = _sent(session)
        assert "releasePipeline(id: $id)" in sent["query"]
        assert "stages { nodes {" in sent["query"]
        assert result["release_pipeline"]["id"] == "rp1"

    def test_create(self):
        result, session = _run(
            "linear.create_release_pipeline",
            {"name": "Web", "type": "continuous", "auto_generate_release_notes": True},
            {
                "releasePipelineCreate": {
                    "success": True,
                    "releasePipeline": {"id": "rp1"},
                }
            },
        )
        assert _sent(session)["variables"] == {
            "input": {
                "name": "Web",
                "type": "continuous",
                "autoGenerateReleaseNotesOnCompletion": True,
            }
        }
        assert result["release_pipeline"]["id"] == "rp1"

    @pytest.mark.parametrize(
        "capability,op,key",
        [
            (
                "linear.archive_release_pipeline",
                "releasePipelineArchive",
                "archived_pipeline_id",
            ),
            (
                "linear.unarchive_release_pipeline",
                "releasePipelineUnarchive",
                "unarchived_pipeline_id",
            ),
            (
                "linear.delete_release_pipeline",
                "releasePipelineDelete",
                "deleted_pipeline_id",
            ),
        ],
    )
    def test_by_id(self, capability, op, key):
        result, session = _run(
            capability, {"pipeline_id": "rp1"}, {op: {"success": True}}
        )
        assert f"{op}(id: $id)" in _sent(session)["query"]
        assert result == {key: "rp1"}


class TestReleaseStages:
    def test_list_workspace_by_type(self):
        result, session = _run(
            "linear.list_release_stages",
            {"type": "started"},
            {"releaseStages": {"nodes": [{"id": "s1"}], "pageInfo": {}}},
        )
        sent = _sent(session)
        assert "releaseStages(" in sent["query"]
        assert sent["variables"]["filter"] == {"type": {"eq": "started"}}
        assert result["release_stages"] == [{"id": "s1"}]

    def test_list_for_pipeline_filters_type_locally(self):
        result, session = _run(
            "linear.list_release_stages",
            {"pipeline_id": "rp1", "type": "started"},
            {
                "releasePipeline": {
                    "stages": {
                        "nodes": [
                            {"id": "s1", "type": "started"},
                            {"id": "s2", "type": "planned"},
                        ],
                        "pageInfo": {},
                    }
                }
            },
        )
        sent = _sent(session)
        assert "releasePipeline(id: $id)" in sent["query"]
        assert sent["variables"] == {"first": 50, "id": "rp1"}
        assert result["release_stages"] == [{"id": "s1", "type": "started"}]

    def test_create_requires_position(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.create_release_stage",
                {
                    "pipeline_id": "rp1",
                    "name": "QA",
                    "color": "#fff",
                    "type": "started",
                },
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create(self):
        _, session = _run(
            "linear.create_release_stage",
            {
                "pipeline_id": "rp1",
                "name": "QA",
                "color": "#fff",
                "type": "started",
                "position": 0,
            },
            {"releaseStageCreate": {"success": True, "releaseStage": {"id": "s1"}}},
        )
        assert _sent(session)["variables"] == {
            "input": {
                "pipelineId": "rp1",
                "type": "started",
                "name": "QA",
                "color": "#fff",
                "position": 0,
            }
        }

    def test_update(self):
        _, session = _run(
            "linear.update_release_stage",
            {"stage_id": "s1", "frozen": True},
            {"releaseStageUpdate": {"success": True, "releaseStage": {}}},
        )
        assert _sent(session)["variables"] == {"id": "s1", "input": {"frozen": True}}


class TestReleases:
    def test_list_filters(self):
        result, session = _run(
            "linear.list_releases",
            {
                "pipeline_id": "rp1",
                "stage_type": "completed",
                "has_release_notes": False,
            },
            {"releases": {"nodes": [{"id": "r1"}], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {
            "first": 50,
            "filter": {
                "pipeline": {"id": {"eq": "rp1"}},
                "stage": {"type": {"eq": "completed"}},
                "hasReleaseNotes": {"eq": False},
            },
        }
        assert result["releases"] == [{"id": "r1"}]

    def test_search(self):
        result, session = _run(
            "linear.search_releases",
            {"query": "v1.2", "pipeline_id": "rp1"},
            {"releaseSearch": [{"id": "r1"}]},
        )
        sent = _sent(session)
        assert "releaseSearch(term: $term" in sent["query"]
        assert sent["variables"] == {
            "first": 25,
            "term": "v1.2",
            "filter": {"pipeline": {"id": {"eq": "rp1"}}},
        }
        assert result["releases"] == [{"id": "r1"}]

    def test_get(self):
        result, session = _run(
            "linear.get_release",
            {"release_id": "r1"},
            {"release": {"id": "r1"}},
        )
        assert "currentProgress" in _sent(session)["query"]
        assert result["release"]["id"] == "r1"

    def test_list_issues(self):
        result, session = _run(
            "linear.list_release_issues",
            {"release_id": "r1"},
            {
                "release": {
                    "issues": {"nodes": [{"id": "i1", "priority": 1}], "pageInfo": {}}
                }
            },
        )
        assert "release(id: $id)" in _sent(session)["query"]
        assert result["issues"][0]["priority_label"] == "urgent"

    def test_create(self):
        result, session = _run(
            "linear.create_release",
            {"pipeline_id": "rp1", "name": "1.2", "version": "v1.2.0"},
            {"releaseCreate": {"success": True, "release": {"id": "r1"}}},
        )
        assert _sent(session)["variables"] == {
            "input": {"pipelineId": "rp1", "name": "1.2", "version": "v1.2.0"}
        }
        assert result["release"]["id"] == "r1"

    def test_update(self):
        _, session = _run(
            "linear.update_release",
            {"release_id": "r1", "stage_id": "s2"},
            {"releaseUpdate": {"success": True, "release": {}}},
        )
        assert _sent(session)["variables"] == {"id": "r1", "input": {"stageId": "s2"}}

    def test_complete_with_notes_and_links(self):
        _, session = _run(
            "linear.complete_release",
            {
                "pipeline_id": "rp1",
                "version": "v1.2.0",
                "release_notes": {"content": "Fixes", "title": "1.2"},
                "links": [{"url": "https://ci.example.com/1", "label": "CI"}],
            },
            {"releaseComplete": {"success": True, "release": {"id": "r1"}}},
        )
        sent = _sent(session)
        assert "releaseComplete(input: $input)" in sent["query"]
        assert sent["variables"] == {
            "input": {
                "pipelineId": "rp1",
                "version": "v1.2.0",
                "releaseNotes": {"content": "Fixes", "title": "1.2"},
                "links": [{"url": "https://ci.example.com/1", "label": "CI"}],
            }
        }

    def test_update_by_pipeline(self):
        _, session = _run(
            "linear.update_release_by_pipeline",
            {"pipeline_id": "rp1", "stage": "QA"},
            {"releaseUpdateByPipeline": {"success": True, "release": {}}},
        )
        assert _sent(session)["variables"] == {
            "input": {"pipelineId": "rp1", "stage": "QA"}
        }

    def test_sync_maps_references(self):
        _, session = _run(
            "linear.sync_release",
            {
                "pipeline_id": "rp1",
                "commit_sha": "abc",
                "issue_references": [{"identifier": "ENG-1", "commit_sha": "abc"}],
                "pull_request_references": [
                    {"repository_owner": "acme", "repository_name": "web", "number": 7}
                ],
                "repository": {
                    "owner": "acme",
                    "name": "web",
                    "provider": "github",
                    "url": "https://github.com/acme/web",
                },
            },
            {"releaseSync": {"success": True, "release": {"id": "r1"}}},
        )
        assert _sent(session)["variables"] == {
            "input": {
                "pipelineId": "rp1",
                "commitSha": "abc",
                "issueReferences": [{"identifier": "ENG-1", "commitSha": "abc"}],
                "pullRequestReferences": [
                    {"repositoryOwner": "acme", "repositoryName": "web", "number": 7}
                ],
                "repository": {
                    "owner": "acme",
                    "name": "web",
                    "provider": "github",
                    "url": "https://github.com/acme/web",
                },
            }
        }

    @pytest.mark.parametrize(
        "capability,op,key",
        [
            ("linear.archive_release", "releaseArchive", "archived_release_id"),
            ("linear.unarchive_release", "releaseUnarchive", "unarchived_release_id"),
            ("linear.delete_release", "releaseDelete", "deleted_release_id"),
        ],
    )
    def test_by_id(self, capability, op, key):
        result, session = _run(
            capability, {"release_id": "r1"}, {op: {"success": True}}
        )
        assert f"{op}(id: $id)" in _sent(session)["query"]
        assert result == {key: "r1"}


class TestReleaseNotes:
    def test_list(self):
        result, session = _run(
            "linear.list_release_notes",
            {"release_id": "r1"},
            {"releaseNotes": {"nodes": [{"id": "rn1"}], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {
            "first": 50,
            "filter": {"release": {"id": {"eq": "r1"}}},
        }
        assert result["release_notes"] == [{"id": "rn1"}]

    def test_get_includes_content(self):
        _, session = _run(
            "linear.get_release_note",
            {"release_note_id": "rn1"},
            {"releaseNote": {"id": "rn1"}},
        )
        assert "documentContent { content }" in _sent(session)["query"]

    def test_create_with_range(self):
        result, session = _run(
            "linear.create_release_note",
            {
                "pipeline_id": "rp1",
                "range_from_release_id": "r1",
                "range_to_release_id": "r3",
                "content": "Notes",
            },
            {"releaseNoteCreate": {"success": True, "releaseNote": {"id": "rn1"}}},
        )
        assert _sent(session)["variables"] == {
            "input": {
                "pipelineId": "rp1",
                "content": "Notes",
                "rangeFromReleaseId": "r1",
                "rangeToReleaseId": "r3",
            }
        }
        assert result["release_note"]["id"] == "rn1"

    @pytest.mark.parametrize(
        "params",
        [
            {"pipeline_id": "rp1"},
            {
                "pipeline_id": "rp1",
                "release_ids": ["r1"],
                "range_from_release_id": "r1",
            },
            {"pipeline_id": "rp1", "range_from_release_id": "r1"},
        ],
    )
    def test_create_rejects_bad_coverage(self, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.create_release_note", params, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        _, session = _run(
            "linear.update_release_note",
            {"release_note_id": "rn1", "title": "Oct"},
            {"releaseNoteUpdate": {"success": True, "releaseNote": {}}},
        )
        assert _sent(session)["variables"] == {"id": "rn1", "input": {"title": "Oct"}}


class TestIssueReleases:
    def test_list_issue_releases(self):
        result, session = _run(
            "linear.list_issue_releases",
            {"issue_id": "ENG-1"},
            {"issue": {"releases": {"nodes": [{"id": "r1"}], "pageInfo": {}}}},
        )
        sent = _sent(session)
        assert "issue(id: $id)" in sent["query"]
        assert "releases(" in sent["query"]
        assert result["releases"] == [{"id": "r1"}]

    def test_list_links(self):
        result, session = _run(
            "linear.list_issue_release_links",
            {"first": 10, "after": "c1"},
            {"issueToReleases": {"nodes": [{"id": "l1"}], "pageInfo": {}}},
        )
        sent = _sent(session)
        assert "issueToReleases(first: $first, after: $after" in sent["query"]
        assert sent["variables"]["first"] == 10
        assert sent["variables"]["after"] == "c1"
        assert result["issue_release_links"] == [{"id": "l1"}]

    def test_add(self):
        result, session = _run(
            "linear.add_issue_to_release",
            {"issue_id": "ENG-1", "release_id": "r1"},
            {"issueToReleaseCreate": {"success": True, "issueToRelease": {"id": "l1"}}},
        )
        assert _sent(session)["variables"] == {
            "input": {"issueId": "ENG-1", "releaseId": "r1"}
        }
        assert result["issue_release_link"]["id"] == "l1"

    def test_remove_by_issue_and_release(self):
        result, session = _run(
            "linear.remove_issue_from_release",
            {"issue_id": "ENG-1", "release_id": "r1"},
            {"issueToReleaseDeleteByIssueAndRelease": {"success": True}},
        )
        sent = _sent(session)
        assert "issueToReleaseDeleteByIssueAndRelease(" in sent["query"]
        assert sent["variables"] == {"issueId": "ENG-1", "releaseId": "r1"}
        assert result == {"removed_issue_id": "ENG-1", "release_id": "r1"}

    def test_remove_by_link(self):
        result, session = _run(
            "linear.remove_issue_from_release",
            {"link_id": "l1"},
            {"issueToReleaseDelete": {"success": True}},
        )
        assert "issueToReleaseDelete(id: $id)" in _sent(session)["query"]
        assert result == {"deleted_link_id": "l1"}

    def test_remove_needs_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.remove_issue_from_release", {"issue_id": "ENG-1"}, OAUTH_CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestTimeSchedules:
    def test_list(self):
        result, session = _run(
            "linear.list_time_schedules",
            {"first": 5},
            {"timeSchedules": {"nodes": [{"id": "ts1"}], "pageInfo": {}}},
        )
        sent = _sent(session)
        assert "timeSchedules(" in sent["query"]
        assert sent["variables"] == {"first": 5}
        assert result["time_schedules"] == [{"id": "ts1"}]

    def test_create_maps_entries(self):
        result, session = _run(
            "linear.create_time_schedule",
            {
                "name": "Primary",
                "entries": [
                    {
                        "starts_at": "2026-11-01T00:00:00Z",
                        "ends_at": "2026-11-08T00:00:00Z",
                        "user_id": "u1",
                    }
                ],
            },
            {"timeScheduleCreate": {"success": True, "timeSchedule": {"id": "ts1"}}},
        )
        assert _sent(session)["variables"] == {
            "input": {
                "name": "Primary",
                "entries": [
                    {
                        "startsAt": "2026-11-01T00:00:00Z",
                        "endsAt": "2026-11-08T00:00:00Z",
                        "userId": "u1",
                    }
                ],
            }
        }
        assert result["time_schedule"]["id"] == "ts1"

    def test_create_requires_entries(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.create_time_schedule", {"name": "P"}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_upsert_external(self):
        _, session = _run(
            "linear.upsert_external_time_schedule",
            {"external_id": "pd-1", "name": "PagerDuty", "entries": []},
            {"timeScheduleUpsertExternal": {"success": True, "timeSchedule": {}}},
        )
        sent = _sent(session)
        assert "timeScheduleUpsertExternal(externalId: $externalId" in sent["query"]
        assert sent["variables"] == {
            "externalId": "pd-1",
            "input": {"name": "PagerDuty", "entries": []},
        }

    def test_refresh(self):
        _, session = _run(
            "linear.refresh_time_schedule",
            {"schedule_id": "ts1"},
            {"timeScheduleRefreshIntegrationSchedule": {"success": True}},
        )
        assert (
            "timeScheduleRefreshIntegrationSchedule(id: $id)"
            in (_sent(session)["query"])
        )

    def test_writes_use_time_schedule_scope(self):
        from capabilities import CAPABILITIES

        scopes = {
            c["capability_id"]: c["required_scopes"]
            for c in CAPABILITIES
            if "time_schedule" in c["capability_id"]
        }
        assert scopes["linear.list_time_schedules"] == ["read"]
        assert scopes["linear.create_time_schedule"] == ["timeSchedule:write"]
        assert scopes["linear.delete_time_schedule"] == ["timeSchedule:write"]


class TestTriageResponsibilities:
    def test_create_with_users(self):
        result, session = _run(
            "linear.create_triage_responsibility",
            {"team_id": "t1", "action": "assign", "user_ids": ["u1", "u2"]},
            {
                "triageResponsibilityCreate": {
                    "success": True,
                    "triageResponsibility": {"id": "tr1"},
                }
            },
        )
        assert _sent(session)["variables"] == {
            "input": {
                "teamId": "t1",
                "action": "assign",
                "manualSelection": {"userIds": ["u1", "u2"]},
            }
        }
        assert result["triage_responsibility"]["id"] == "tr1"

    def test_update_schedule(self):
        _, session = _run(
            "linear.update_triage_responsibility",
            {"responsibility_id": "tr1", "time_schedule_id": "ts1"},
            {"triageResponsibilityUpdate": {"success": True}},
        )
        assert _sent(session)["variables"] == {
            "id": "tr1",
            "input": {"timeScheduleId": "ts1"},
        }

    def test_list(self):
        result, session = _run(
            "linear.list_triage_responsibilities",
            {"first": 10, "after": "c1"},
            {"triageResponsibilities": {"nodes": [{"id": "tr1"}], "pageInfo": {}}},
        )
        sent = _sent(session)
        assert "triageResponsibilities(first: $first, after: $after" in sent["query"]
        assert sent["variables"]["first"] == 10
        assert sent["variables"]["after"] == "c1"
        assert result["triage_responsibilities"] == [{"id": "tr1"}]


class TestGitAutomation:
    def test_list_for_team(self):
        result, session = _run(
            "linear.list_git_automations",
            {"team_id": "t1"},
            {
                "team": {
                    "gitAutomationStates": {"nodes": [{"id": "g1"}], "pageInfo": {}}
                }
            },
        )
        sent = _sent(session)
        assert "gitAutomationStates(" in sent["query"]
        assert sent["variables"] == {"first": 50, "id": "t1"}
        assert result["git_automations"] == [{"id": "g1"}]

    def test_create(self):
        result, session = _run(
            "linear.create_git_automation",
            {"team_id": "t1", "event": "merge", "state_id": "s1"},
            {
                "gitAutomationStateCreate": {
                    "success": True,
                    "gitAutomationState": {"id": "g1"},
                }
            },
        )
        assert _sent(session)["variables"] == {
            "input": {"teamId": "t1", "event": "merge", "stateId": "s1"}
        }
        assert result["git_automation"]["id"] == "g1"

    def test_create_target_branch(self):
        result, session = _run(
            "linear.create_git_target_branch",
            {"team_id": "t1", "branch_pattern": "release/.*", "is_regex": True},
            {
                "gitAutomationTargetBranchCreate": {
                    "success": True,
                    "targetBranch": {"id": "b1"},
                }
            },
        )
        assert _sent(session)["variables"] == {
            "input": {"teamId": "t1", "branchPattern": "release/.*", "isRegex": True}
        }
        assert result["target_branch"]["id"] == "b1"

    @pytest.mark.parametrize(
        "capability,param,op",
        [
            (
                "linear.delete_git_automation",
                "automation_id",
                "gitAutomationStateDelete",
            ),
            (
                "linear.delete_git_target_branch",
                "target_branch_id",
                "gitAutomationTargetBranchDelete",
            ),
        ],
    )
    def test_delete(self, capability, param, op):
        result, session = _run(capability, {param: "x1"}, {op: {"success": True}})
        assert f"{op}(id: $id)" in _sent(session)["query"]
        assert list(result.values()) == ["x1"]


class TestEmailIntake:
    def test_list(self):
        result, session = _run(
            "linear.list_email_intake_addresses",
            {},
            {"emailIntakeAddresses": {"nodes": [{"id": "e1"}], "pageInfo": {}}},
        )
        assert "emailIntakeAddresses(" in _sent(session)["query"]
        assert result["email_intake_addresses"] == [{"id": "e1"}]

    def test_create(self):
        _, session = _run(
            "linear.create_email_intake_address",
            {"team_id": "t1", "reopen_on_reply": True},
            {"emailIntakeAddressCreate": {"success": True, "emailIntakeAddress": {}}},
        )
        assert _sent(session)["variables"] == {
            "input": {"teamId": "t1", "reopenOnReply": True}
        }

    def test_create_needs_team_or_template(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.create_email_intake_address", {}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        _, session = _run(
            "linear.update_email_intake_address",
            {"intake_address_id": "e1", "enabled": False},
            {"emailIntakeAddressUpdate": {"success": True, "emailIntakeAddress": {}}},
        )
        assert _sent(session)["variables"] == {"id": "e1", "input": {"enabled": False}}

    def test_rotate_returns_new_address(self):
        result, session = _run(
            "linear.rotate_email_intake_address",
            {"intake_address_id": "e1"},
            {
                "emailIntakeAddressRotate": {
                    "success": True,
                    "emailIntakeAddress": {"id": "e1", "emailAddress": "n@x"},
                }
            },
        )
        assert "emailIntakeAddressRotate(id: $id)" in _sent(session)["query"]
        assert result["email_intake_address"]["emailAddress"] == "n@x"

    def test_refresh_domain(self):
        result, session = _run(
            "linear.refresh_email_intake_domain",
            {"intake_address_id": "e1"},
            {"emailIntakeAddressRefreshSesDomainStatus": {"success": True}},
        )
        assert (
            "emailIntakeAddressRefreshSesDomainStatus(id: $id)"
            in (_sent(session)["query"])
        )
        assert result == {"refreshed_intake_address_id": "e1"}


class TestExternalLinks:
    @pytest.mark.parametrize(
        "param,parent,field",
        [
            ("project_id", "project", "externalLinks"),
            ("initiative_id", "initiative", "links"),
            ("release_id", "release", "links"),
        ],
    )
    def test_list(self, param, parent, field):
        result, session = _run(
            "linear.list_external_links",
            {param: "x1"},
            {parent: {field: {"nodes": [{"id": "l1"}], "pageInfo": {}}}},
        )
        sent = _sent(session)
        assert f"{parent}(id: $id)" in sent["query"]
        assert f"{field}(" in sent["query"]
        assert result["external_links"] == [{"id": "l1"}]

    def test_list_needs_one_parent(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.list_external_links",
                {"project_id": "p1", "release_id": "r1"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create(self):
        result, session = _run(
            "linear.create_external_link",
            {"url": "https://figma.com/x", "label": "Design", "project_id": "p1"},
            {
                "entityExternalLinkCreate": {
                    "success": True,
                    "entityExternalLink": {"id": "l1"},
                }
            },
        )
        assert _sent(session)["variables"] == {
            "input": {
                "url": "https://figma.com/x",
                "label": "Design",
                "projectId": "p1",
            }
        }
        assert result["external_link"]["id"] == "l1"

    def test_update(self):
        _, session = _run(
            "linear.update_external_link",
            {"link_id": "l1", "label": "Specs"},
            {"entityExternalLinkUpdate": {"success": True}},
        )
        assert _sent(session)["variables"] == {"id": "l1", "input": {"label": "Specs"}}


class TestMembershipsAndSlas:
    def test_all_memberships(self):
        result, session = _run(
            "linear.list_all_team_memberships",
            {},
            {"teamMemberships": {"nodes": [{"id": "m1"}], "pageInfo": {}}},
        )
        assert "teamMemberships(" in _sent(session)["query"]
        assert result["memberships"] == [{"id": "m1"}]

    def test_sla_configurations(self):
        result, session = _run(
            "linear.list_sla_configurations",
            {"team_id": "t1"},
            {"slaConfigurations": [{"id": "sla1"}]},
        )
        sent = _sent(session)
        assert "slaConfigurations(teamId: $teamId)" in sent["query"]
        assert sent["variables"] == {"teamId": "t1"}
        assert result["sla_configurations"] == [{"id": "sla1"}]


class TestAttachmentLinks:
    @pytest.mark.parametrize(
        "capability,op,params,variables",
        [
            (
                "linear.link_github_pr_to_issue",
                "attachmentLinkGitHubPR",
                {"url": "https://github.com/a/b/pull/1", "link_kind": "closes"},
                {"url": "https://github.com/a/b/pull/1", "linkKind": "closes"},
            ),
            (
                "linear.link_gitlab_mr_to_issue",
                "attachmentLinkGitLabMR",
                {
                    "url": "https://gitlab.com/a/b/-/merge_requests/3",
                    "project_path": "a/b",
                    "number": 3,
                },
                {
                    "url": "https://gitlab.com/a/b/-/merge_requests/3",
                    "projectPathWithNamespace": "a/b",
                    "number": 3,
                },
            ),
            (
                "linear.link_jira_issue_to_issue",
                "attachmentLinkJiraIssue",
                {"jira_issue_id": "PROJ-1"},
                {"jiraIssueId": "PROJ-1"},
            ),
            (
                "linear.link_discord_message_to_issue",
                "attachmentLinkDiscord",
                {
                    "url": "https://discord.com/x",
                    "channel_id": "c1",
                    "message_id": "m1",
                },
                {"url": "https://discord.com/x", "channelId": "c1", "messageId": "m1"},
            ),
            (
                "linear.link_intercom_conversation_to_issue",
                "attachmentLinkIntercom",
                {"conversation_id": "ic1", "part_id": "p1"},
                {"conversationId": "ic1", "partId": "p1"},
            ),
            (
                "linear.link_github_issue_to_issue",
                "attachmentLinkGitHubIssue",
                {"url": "https://github.com/a/b/issues/2"},
                {"url": "https://github.com/a/b/issues/2"},
            ),
            (
                "linear.link_slack_message_to_issue",
                "attachmentLinkSlack",
                {
                    "url": "https://x.slack.com/archives/C1/p1",
                    "sync_to_comment_thread": True,
                },
                {
                    "url": "https://x.slack.com/archives/C1/p1",
                    "syncToCommentThread": True,
                },
            ),
            (
                "linear.link_front_conversation_to_issue",
                "attachmentLinkFront",
                {"conversation_id": "cnv_1"},
                {"conversationId": "cnv_1"},
            ),
            (
                "linear.link_zendesk_ticket_to_issue",
                "attachmentLinkZendesk",
                {"ticket_id": "42", "url": "https://x.zendesk.com/agent/tickets/42"},
                {"ticketId": "42", "url": "https://x.zendesk.com/agent/tickets/42"},
            ),
            (
                "linear.link_salesforce_case_to_issue",
                "attachmentLinkSalesforce",
                {"url": "https://x.my.salesforce.com/500xx"},
                {"url": "https://x.my.salesforce.com/500xx"},
            ),
        ],
    )
    def test_link(self, capability, op, params, variables):
        result, session = _run(
            capability,
            {"issue_id": "ENG-1", "title": "Ref", **params},
            {op: {"success": True, "attachment": {"id": "a1"}}},
        )
        sent = _sent(session)
        assert f"{op}(" in sent["query"]
        assert sent["variables"] == {"issueId": "ENG-1", "title": "Ref", **variables}
        assert result["attachment"]["id"] == "a1"

    @pytest.mark.parametrize(
        "capability,missing",
        [
            ("linear.link_github_issue_to_issue", {}),
            ("linear.link_slack_message_to_issue", {}),
            ("linear.link_front_conversation_to_issue", {}),
            ("linear.link_zendesk_ticket_to_issue", {"url": "https://x.zendesk.com"}),
            ("linear.link_salesforce_case_to_issue", {}),
        ],
    )
    def test_link_requires_target(self, capability, missing):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, {"issue_id": "ENG-1", **missing}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_link_requires_service_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.link_discord_message_to_issue",
                {"issue_id": "ENG-1", "url": "https://discord.com/x"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_every_service_has_a_capability(self):
        from adapter import _ATTACHMENT_LINKS
        from capabilities import CAPABILITIES

        ids = {c["capability_id"] for c in CAPABILITIES}
        for service in _ATTACHMENT_LINKS:
            assert f"linear.link_{service}_to_issue" in ids

    def test_sync_to_slack(self):
        result, session = _run(
            "linear.sync_attachment_to_slack",
            {"attachment_id": "a1"},
            {"attachmentSyncToSlack": {"success": True, "attachment": {"id": "a1"}}},
        )
        assert "attachmentSyncToSlack(id: $id)" in _sent(session)["query"]
        assert result["attachment"]["id"] == "a1"

    def test_list_all(self):
        result, session = _run(
            "linear.list_all_attachments",
            {"source_type": "zendesk", "url_contains": "acme"},
            {"attachments": {"nodes": [{"id": "a1"}], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {
            "first": 50,
            "filter": {"url": {"contains": "acme"}, "sourceType": {"eq": "zendesk"}},
        }
        assert result["attachments"] == [{"id": "a1"}]


class TestProjectRelationExtras:
    def test_create(self):
        result, session = _run(
            "linear.create_project_relation",
            {
                "project_id": "p1",
                "related_project_id": "p2",
                "type": "dependency",
                "anchor_type": "end",
                "related_anchor_type": "start",
            },
            {
                "projectRelationCreate": {
                    "success": True,
                    "projectRelation": {"id": "r1"},
                }
            },
        )
        assert _sent(session)["variables"] == {
            "input": {
                "projectId": "p1",
                "relatedProjectId": "p2",
                "type": "dependency",
                "anchorType": "end",
                "relatedAnchorType": "start",
            }
        }
        assert result["project_relation"]["id"] == "r1"

    def test_create_rejects_self_relation(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.create_project_relation",
                {
                    "project_id": "p1",
                    "related_project_id": "p1",
                    "type": "t",
                    "anchor_type": "a",
                    "related_anchor_type": "b",
                },
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_and_update(self):
        result, session = _run(
            "linear.get_project_relation",
            {"relation_id": "r1"},
            {"projectRelation": {"id": "r1"}},
        )
        assert "projectRelation(id: $id)" in _sent(session)["query"]
        assert result["project_relation"]["id"] == "r1"
        _, session = _run(
            "linear.update_project_relation",
            {"relation_id": "r1", "anchor_type": "start"},
            {"projectRelationUpdate": {"success": True, "projectRelation": {}}},
        )
        assert _sent(session)["variables"] == {
            "id": "r1",
            "input": {"anchorType": "start"},
        }


class TestMiscWorkspace:
    def test_external_users(self):
        result, session = _run(
            "linear.list_external_users",
            {},
            {"externalUsers": {"nodes": [{"id": "x1"}], "pageInfo": {}}},
        )
        assert "externalUsers(" in _sent(session)["query"]
        assert result["external_users"] == [{"id": "x1"}]

    def test_set_notification_channel(self):
        result, session = _run(
            "linear.set_notification_channel",
            {"category": "mentions", "channel": "email", "subscribe": False},
            {
                "notificationCategoryChannelSubscriptionUpdate": {
                    "success": True,
                    "userSettings": {"id": "us1"},
                }
            },
        )
        sent = _sent(session)
        assert "notificationCategoryChannelSubscriptionUpdate(" in sent["query"]
        assert sent["variables"] == {
            "category": "mentions",
            "channel": "email",
            "subscribe": False,
        }
        assert result == {
            "category": "mentions",
            "channel": "email",
            "subscribed": False,
        }

    def test_set_notification_channel_needs_bool(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.set_notification_channel",
                {"category": "mentions", "channel": "email"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_resend_invite_by_email(self):
        result, session = _run(
            "linear.resend_organization_invite_by_email",
            {"email": "a@example.com"},
            {"resendOrganizationInviteByEmail": {"success": True}},
        )
        sent = _sent(session)
        assert "resendOrganizationInviteByEmail(email: $email)" in sent["query"]
        assert result == {"resent_invite_email": "a@example.com"}


class TestWorkspaceAdmin:
    def test_update_organization(self):
        result, session = _run(
            "linear.update_organization",
            {"name": "Acme", "project_update_reminders_day": "Friday"},
            {"organizationUpdate": {"success": True, "organization": {"id": "o1"}}},
        )
        sent = _sent(session)
        assert "organizationUpdate(input: $input)" in sent["query"]
        assert sent["variables"] == {
            "input": {"name": "Acme", "projectUpdateRemindersDay": "Friday"}
        }
        assert result["organization"]["id"] == "o1"

    def test_update_organization_needs_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.update_organization", {}, OAUTH_CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_csv_export(self):
        result, session = _run(
            "linear.export_workspace_csv",
            {"include_private_team_ids": ["t1"]},
            {"createCsvExportReport": {"success": True}},
        )
        sent = _sent(session)
        assert "createCsvExportReport(" in sent["query"]
        assert sent["variables"] == {"includePrivateTeamIds": ["t1"]}
        assert result == {"export_requested": True}

    def test_sessions(self):
        result, session = _run(
            "linear.list_user_sessions",
            {"user_id": "u1"},
            {"userSessions": [{"id": "s1", "isCurrentSession": False}]},
        )
        assert "userSessions(id: $id)" in _sent(session)["query"]
        assert result["sessions"][0]["id"] == "s1"

    def test_viewer_sessions(self):
        result, session = _run(
            "linear.list_sessions", {}, {"authenticationSessions": [{"id": "s1"}]}
        )
        assert "authenticationSessions" in _sent(session)["query"]
        assert result["sessions"] == [{"id": "s1"}]

    def test_revoke_session(self):
        result, session = _run(
            "linear.revoke_user_session",
            {"user_id": "u1", "session_id": "s1"},
            {"userRevokeSession": {"success": True}},
        )
        sent = _sent(session)
        assert "userRevokeSession(id: $id, sessionId: $sessionId)" in sent["query"]
        assert result == {"user_id": "u1", "revoked_session_id": "s1"}

    def test_revoke_all(self):
        _, session = _run(
            "linear.revoke_all_user_sessions",
            {"user_id": "u1"},
            {"userRevokeAllSessions": {"success": True}},
        )
        assert "userRevokeAllSessions(id: $id)" in _sent(session)["query"]

    def test_quotas(self):
        result, session = _run(
            "linear.list_quotas",
            {"scope": "team"},
            {"quotas": {"nodes": [{"key": "issues"}], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {
            "first": 50,
            "filter": {"scope": {"eq": "team"}},
        }
        assert result["quotas"] == [{"key": "issues"}]

    def test_usage_alerts(self):
        result, session = _run(
            "linear.list_usage_alerts",
            {"first": 10, "after": "c1"},
            {"usageAlerts": {"nodes": [{"id": "ua1"}], "pageInfo": {}}},
        )
        sent = _sent(session)
        assert "usageAlerts(first: $first, after: $after" in sent["query"]
        assert sent["variables"]["first"] == 10
        assert sent["variables"]["after"] == "c1"
        assert result["usage_alerts"] == [{"id": "ua1"}]


class TestWorkspaceConnections:
    @pytest.mark.parametrize(
        "capability,field,key",
        [
            (
                "linear.list_integration_templates",
                "integrationTemplates",
                "integration_templates",
            ),
            ("linear.list_agent_sessions", "agentSessions", "agent_sessions"),
        ],
    )
    def test_lists_paginate(self, capability, field, key):
        page_info = {"hasNextPage": True, "endCursor": "c2"}
        result, session = _run(
            capability,
            {"first": 5, "after": "c1", "include_archived": True},
            {field: {"nodes": [{"id": "n1"}], "pageInfo": page_info}},
        )
        sent = _sent(session)
        assert f"{field}(first: $first, after: $after" in sent["query"]
        assert sent["variables"] == {"first": 5, "after": "c1", "includeArchived": True}
        assert result[key] == [{"id": "n1"}]
        assert result["page_info"] == page_info


class TestIntegrations:
    def test_list_filters_service(self):
        result, session = _run(
            "linear.list_integrations",
            {"service": "github"},
            {
                "integrations": {
                    "nodes": [
                        {"id": "g", "service": "github"},
                        {"id": "s", "service": "slack"},
                    ],
                    "pageInfo": {},
                }
            },
        )
        sent = _sent(session)
        assert "integrations(first: $first, after: $after" in sent["query"]
        assert sent["variables"] == {"first": 50}
        assert result["integrations"] == [{"id": "g", "service": "github"}]

    def test_service_filter_pages_until_match(self):
        result, session = _run(
            "linear.list_integrations",
            {"service": "github", "first": 1},
            {
                "integrations": {
                    "nodes": [{"id": "s", "service": "slack"}],
                    "pageInfo": {"hasNextPage": True, "endCursor": "c1"},
                }
            },
            {
                "integrations": {
                    "nodes": [{"id": "g", "service": "github"}],
                    "pageInfo": {"hasNextPage": True, "endCursor": "c2"},
                }
            },
        )
        assert session.request.call_count == 2
        assert _sent(session, 1)["variables"] == {"first": 1, "after": "c1"}
        assert result["integrations"] == [{"id": "g", "service": "github"}]
        assert result["page_info"] == {"hasNextPage": True, "endCursor": "c2"}

    def test_service_filter_stops_at_last_page(self):
        result, session = _run(
            "linear.list_integrations",
            {"service": "github"},
            {
                "integrations": {
                    "nodes": [{"id": "s", "service": "slack"}],
                    "pageInfo": {"hasNextPage": False, "endCursor": "c1"},
                }
            },
        )
        assert session.request.call_count == 1
        assert result["integrations"] == []
        assert result["page_info"]["hasNextPage"] is False

    def test_check_scopes(self):
        result, session = _run(
            "linear.check_integration_scopes",
            {"integration_id": "i1", "scopes": ["repo"]},
            {
                "integrationHasScopes": {
                    "hasAllScopes": False,
                    "missingScopes": ["repo"],
                }
            },
        )
        assert _sent(session)["variables"] == {
            "integrationId": "i1",
            "scopes": ["repo"],
        }
        assert result == {"has_all_scopes": False, "missing_scopes": ["repo"]}

    def test_delete_skip_installation(self):
        result, session = _run(
            "linear.delete_integration",
            {"integration_id": "i1", "skip_installation_deletion": True},
            {"integrationDelete": {"success": True}},
        )
        sent = _sent(session)
        assert "skipInstallationDeletion: $skipInstallationDeletion" in sent["query"]
        assert result == {"deleted_integration_id": "i1"}

    def test_create_template_link(self):
        _, session = _run(
            "linear.create_integration_template",
            {"integration_id": "i1", "template_id": "tp1", "foreign_entity_id": "C1"},
            {"integrationTemplateCreate": {"success": True, "integrationTemplate": {}}},
        )
        assert _sent(session)["variables"] == {
            "input": {
                "integrationId": "i1",
                "templateId": "tp1",
                "foreignEntityId": "C1",
            }
        }

    def test_templates_for_integration(self):
        result, session = _run(
            "linear.list_templates_for_integration",
            {"integration_type": "slack"},
            {"templatesForIntegration": [{"id": "tp1"}]},
        )
        assert _sent(session)["variables"] == {"type": "slack"}
        assert result["templates"] == [{"id": "tp1"}]

    def test_create_settings_for_project(self):
        _, session = _run(
            "linear.create_integration_settings",
            {"project_id": "p1", "slack_project_update_created": True},
            {
                "integrationsSettingsCreate": {
                    "success": True,
                    "integrationsSettings": {},
                }
            },
        )
        assert _sent(session)["variables"] == {
            "input": {"projectId": "p1", "slackProjectUpdateCreated": True}
        }

    def test_create_settings_needs_one_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.create_integration_settings",
                {"team_id": "t1", "project_id": "p1"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_settings(self):
        _, session = _run(
            "linear.update_integration_settings",
            {"settings_id": "is1", "slack_issue_sla_breached": False},
            {
                "integrationsSettingsUpdate": {
                    "success": True,
                    "integrationsSettings": {},
                }
            },
        )
        assert _sent(session)["variables"] == {
            "id": "is1",
            "input": {"slackIssueSlaBreached": False},
        }


class TestAgents:
    def test_list_skills(self):
        result, session = _run(
            "linear.list_agent_skills",
            {"shared": True, "team_id": "t1"},
            {"agentSkills": {"nodes": [{"id": "sk1"}], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {
            "first": 50,
            "filter": {"team": {"id": {"eq": "t1"}}, "shared": {"eq": True}},
        }
        assert result["agent_skills"] == [{"id": "sk1"}]

    def test_create_skill(self):
        result, session = _run(
            "linear.create_agent_skill",
            {"title": "Triage", "body": "Label bugs"},
            {"agentSkillCreate": {"success": True, "agentSkill": {"id": "sk1"}}},
        )
        assert _sent(session)["variables"] == {
            "input": {"title": "Triage", "body": "Label bugs"}
        }
        assert result["agent_skill"]["id"] == "sk1"

    def test_list_activities_for_session(self):
        result, session = _run(
            "linear.list_agent_activities",
            {"session_id": "as1"},
            {"agentActivities": {"nodes": [{"id": "aa1"}], "pageInfo": {}}},
        )
        sent = _sent(session)
        assert "... on AgentActivityThoughtContent" in sent["query"]
        assert sent["variables"]["filter"] == {"agentSessionId": {"eq": "as1"}}
        assert result["agent_activities"] == [{"id": "aa1"}]

    def test_get_session(self):
        result, session = _run(
            "linear.get_agent_session",
            {"session_id": "as1"},
            {"agentSession": {"id": "as1"}},
        )
        assert "agentSession(id: $id)" in _sent(session)["query"]
        assert result["agent_session"]["id"] == "as1"


class TestWorkspaceWideLists:
    def test_all_issue_relations(self):
        result, session = _run(
            "linear.list_all_issue_relations",
            {"include_archived": True, "first": 10},
            {"issueRelations": {"nodes": [{"id": "r1"}], "pageInfo": {}}},
        )
        sent = _sent(session)
        assert "issueRelations(first: $first" in sent["query"]
        assert sent["variables"] == {"first": 10, "includeArchived": True}
        assert result["relations"] == [{"id": "r1"}]

    def test_all_workflow_states_filters(self):
        result, session = _run(
            "linear.list_all_workflow_states",
            {"team_id": "t1", "type": "started"},
            {"workflowStates": {"nodes": [{"id": "s1"}], "pageInfo": {}}},
        )
        sent = _sent(session)
        assert "workflowStates(" in sent["query"]
        assert "$filter: WorkflowStateFilter" in sent["query"]
        assert sent["variables"]["filter"] == {
            "team": {"id": {"eq": "t1"}},
            "type": {"eq": "started"},
        }
        assert result["workflow_states"] == [{"id": "s1"}]

    def test_all_workflow_states_unfiltered(self):
        _, session = _run(
            "linear.list_all_workflow_states",
            {},
            {"workflowStates": {"nodes": [], "pageInfo": {}}},
        )
        assert _sent(session)["variables"] == {"first": 50}


class TestInboxNotification:
    def test_mark_read(self):
        result, session = _run(
            "linear.update_inbox_notification",
            {"notification_id": "n1", "read": True},
            {
                "inboxNotificationUpdate": {
                    "success": True,
                    "notification": {"id": "n1"},
                    "updatedNotifications": [{"id": "n1"}, {"id": "n2"}],
                }
            },
        )
        sent = _sent(session)
        assert "inboxNotificationUpdate(id: $id, input: $input)" in sent["query"]
        assert sent["variables"] == {"id": "n1", "input": {"read": True}}
        assert result["notification"]["id"] == "n1"
        assert [n["id"] for n in result["updated_notifications"]] == ["n1", "n2"]

    def test_unsnooze_sends_null(self):
        _, session = _run(
            "linear.update_inbox_notification",
            {"notification_id": "n1", "unsnooze": True},
            {"inboxNotificationUpdate": {"success": True, "notification": {}}},
        )
        assert _sent(session)["variables"]["input"] == {"snoozedUntilAt": None}

    def test_snooze_and_unsnooze_conflict(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.update_inbox_notification",
                {
                    "notification_id": "n1",
                    "snoozed_until_at": "2026-11-01T00:00:00Z",
                    "unsnooze": True,
                },
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_needs_a_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.update_inbox_notification",
                {"notification_id": "n1"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestAccountExtras:
    def test_dependency_metadata_defaults_ecosystem(self):
        result, session = _run(
            "linear.get_dependency_package_metadata",
            {"packages": [{"name": "react", "version": "18.3.1"}]},
            {
                "dependencyPackageMetadata": [
                    {"name": "react", "version": "18.3.1", "license": "MIT"}
                ]
            },
        )
        sent = _sent(session)
        assert "dependencyPackageMetadata(packages: $packages)" in sent["query"]
        assert sent["variables"] == {
            "packages": [{"ecosystem": "npm", "name": "react", "version": "18.3.1"}]
        }
        assert result["packages"][0]["license"] == "MIT"

    def test_disconnect_external_user(self):
        result, session = _run(
            "linear.disconnect_external_user",
            {"service": "jira", "integration_id": "i1"},
            {"userExternalUserDisconnect": {"success": True}},
        )
        sent = _sent(session)
        assert (
            "userExternalUserDisconnect(service: $service, "
            "workspaceIntegrationId: $workspaceIntegrationId)" in sent["query"]
        )
        assert sent["variables"] == {"service": "jira", "workspaceIntegrationId": "i1"}
        assert result == {"disconnected_service": "jira"}

    def test_request_integration(self):
        result, session = _run(
            "linear.request_integration",
            {"name": "Basecamp", "email": "ops@example.com"},
            {"integrationRequest": {"success": True}},
        )
        sent = _sent(session)
        assert "integrationRequest(input: $input)" in sent["query"]
        assert sent["variables"] == {
            "input": {"name": "Basecamp", "email": "ops@example.com"}
        }
        assert result == {"requested_integration": "Basecamp"}

    def test_request_integration_failure(self):
        session = fake_session([_gql_ok({"integrationRequest": {"success": False}})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.request_integration", {"name": "Basecamp"}, OAUTH_CREDS
            )
        assert exc.value.code == UPSTREAM_ERROR


class TestIntegrationMaintenance:
    def test_archived_integrations(self):
        result, session = _run(
            "linear.list_archived_integrations",
            {},
            {"archivedIntegrations": [{"id": "g1", "service": "github"}]},
        )
        assert "archivedIntegrations {" in _sent(session)["query"]
        assert result["integrations"] == [{"id": "g1", "service": "github"}]

    def test_refresh_github_import_uses_id_arg(self):
        result, session = _run(
            "linear.refresh_github_import",
            {"integration_id": "i1"},
            {
                "integrationGithubImportRefresh": {
                    "success": True,
                    "integration": {"id": "i1"},
                }
            },
        )
        sent = _sent(session)
        assert "integrationGithubImportRefresh(id: $id)" in sent["query"]
        assert sent["variables"] == {"id": "i1"}
        assert result["integration"]["id"] == "i1"

    def test_remove_code_access(self):
        result, session = _run(
            "linear.remove_github_code_access",
            {"integration_id": "i1"},
            {"integrationGithubRemoveCodeAccess": {"action": "InstallBasicApp"}},
        )
        sent = _sent(session)
        assert "integrationGithubRemoveCodeAccess(integrationId:" in sent["query"]
        assert sent["variables"] == {"integrationId": "i1"}
        assert result == {"integration_id": "i1", "next_action": "InstallBasicApp"}

    def test_gitlab_connection_failure_is_reported(self):
        result, session = _run(
            "linear.test_gitlab_connection",
            {"integration_id": "i1"},
            {
                "integrationGitlabTestConnection": {
                    "success": False,
                    "error": "connect ETIMEDOUT",
                    "errorRequest": "GET /api/v4/user",
                    "errorResponseBody": None,
                }
            },
        )
        query = _sent(session)["query"]
        assert "integrationGitlabTestConnection(integrationId:" in query
        assert "errorResponseHeaders" not in query
        assert result["connected"] is False
        assert result["error"] == "connect ETIMEDOUT"
        assert result["error_request"] == "GET /api/v4/user"

    def test_gitlab_rotation_settings(self):
        _, session = _run(
            "linear.set_gitlab_token_rotation",
            {"integration_id": "i1", "enabled": False},
            {
                "integrationGitlabUpdateRotationSettings": {
                    "success": True,
                    "integration": {"id": "i1"},
                }
            },
        )
        sent = _sent(session)
        assert (
            "integrationGitlabUpdateRotationSettings(integrationId: $integrationId, "
            "enabled: $enabled)" in sent["query"]
        )
        assert sent["variables"] == {"integrationId": "i1", "enabled": False}

    def test_gitlab_rotation_needs_enabled(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.set_gitlab_token_rotation",
                {"integration_id": "i1"},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_rotate_gitlab_token_selects_no_token(self):
        result, session = _run(
            "linear.rotate_gitlab_token",
            {"integration_id": "i1"},
            {"integrationGitlabRotate": {"success": True, "integration": {"id": "i1"}}},
        )
        query = _sent(session)["query"]
        assert "integrationGitlabRotate(integrationId: $integrationId)" in query
        assert "token" not in query.lower()
        assert result["integration"]["id"] == "i1"

    def test_refresh_slack_team_name(self):
        result, session = _run(
            "linear.refresh_slack_team_name",
            {"integration_id": "i1"},
            {
                "integrationSlackOrAsksUpdateSlackTeamName": {
                    "success": True,
                    "name": "Acme HQ",
                }
            },
        )
        assert "integrationSlackOrAsksUpdateSlackTeamName(" in _sent(session)["query"]
        assert result == {"integration_id": "i1", "slack_team_name": "Acme HQ"}

    def test_refresh_google_sheets(self):
        _, session = _run(
            "linear.refresh_google_sheets",
            {"integration_id": "i1", "export_type": "issues"},
            {"refreshGoogleSheetsData": {"success": True, "integration": {}}},
        )
        sent = _sent(session)
        assert "refreshGoogleSheetsData(id: $id, type: $type)" in sent["query"]
        assert sent["variables"] == {"id": "i1", "type": "issues"}

    def test_disconnect_intercom(self):
        result, session = _run(
            "linear.disconnect_intercom",
            {},
            {"integrationIntercomDelete": {"success": True}},
        )
        assert "integrationIntercomDelete" in _sent(session)["query"]
        assert result == {"disconnected_service": "intercom"}

    def test_disconnect_intercom_failure(self):
        session = fake_session(
            [_gql_ok({"integrationIntercomDelete": {"success": False}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("linear.disconnect_intercom", {}, OAUTH_CREDS)
        assert exc.value.code == UPSTREAM_ERROR

    def test_unlink_identity_provider(self):
        result, session = _run(
            "linear.unlink_user_identity_provider",
            {"user_id": "u1"},
            {"userUnlinkFromIdentityProvider": {"success": True}},
        )
        sent = _sent(session)
        assert "userUnlinkFromIdentityProvider(id: $id)" in sent["query"]
        assert result == {"unlinked_user_id": "u1"}


class TestOrganizationSettings:
    def test_nested_settings_are_mapped(self):
        _, session = _run(
            "linear.update_organization",
            {
                "pull_request_issue_mode": "suggest",
                "auth_settings": {
                    "allowed_auth_services": ["google"],
                    "disable_auth_service_bypass": True,
                },
                "security_settings": {"invitations_role": "admin"},
            },
            {"organizationUpdate": {"success": True, "organization": {"id": "o1"}}},
        )
        assert _sent(session)["variables"] == {
            "input": {
                "pullRequestIssueMode": "suggest",
                "authSettings": {
                    "allowedAuthServices": ["google"],
                    "disableAuthServiceBypass": True,
                },
                "securitySettings": {"invitationsRole": "admin"},
            }
        }

    def test_empty_nested_settings_are_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "linear.update_organization",
                {"auth_settings": {}, "security_settings": {}},
                OAUTH_CREDS,
            )
        assert exc.value.code == BAD_REQUEST
