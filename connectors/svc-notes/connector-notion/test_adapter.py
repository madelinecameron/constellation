"""Tests for the Notion adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.servicer import _validate_enum_from_references
from constellation_connector.testing import FakeResponse, fake_session

from adapter import (
    API_BASE,
    LATEST_NOTION_VERSION,
    NOTION_VERSION,
    NotionAdapter,
    _NotionHTTPClient,
)

from capabilities import _NOTION_SCOPE, CAPABILITIES


CREDS = {"access_token": "secret_test-token", "token_type": "Bearer"}


def _schema(capability_id):
    return next(
        c["parameter_schema"]
        for c in CAPABILITIES
        if c["capability_id"] == capability_id
    )


def _enum_sources(schema):
    if isinstance(schema, dict):
        if "x-enum-from" in schema:
            yield schema["x-enum-from"]
        for value in schema.values():
            yield from _enum_sources(value)
    elif isinstance(schema, list):
        for value in schema:
            yield from _enum_sources(value)


def _adapter_with(session) -> NotionAdapter:
    http = _NotionHTTPClient(
        base_url=API_BASE, session=session, backoff_base=0, backoff_max=0
    )
    return NotionAdapter(http=http)


class TestDeclarations:
    def test_enum_references_resolve(self):
        _validate_enum_from_references(CAPABILITIES)

    def test_every_capability_has_a_handler(self):
        for cap in CAPABILITIES:
            adapter = _adapter_with(fake_session([FakeResponse(200, json_body={})]))
            try:
                adapter.execute(cap["capability_id"], {}, CREDS)
            except ExecutionError as e:
                assert not e.message.startswith("unknown capability"), cap

    def test_enum_sources_take_no_required_params(self):
        for cap in CAPABILITIES:
            for source in _enum_sources(cap["parameter_schema"]):
                assert _schema(source).get("required", []) == [], (
                    cap["capability_id"],
                    source,
                )

    def test_every_capability_is_in_the_scope_option(self):
        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))
        assert _NOTION_SCOPE["capabilities"] == ids


class TestRequestErrors:
    def test_401_raises_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"message": "Unauthorized"})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.search", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_403_raises_invalid_token(self):
        session = fake_session([FakeResponse(403, json_body={"message": "Forbidden"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.search", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_raises_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"message": "Not found"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.get_database", {"database_id": "db-x"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_429_raises_rate_limited(self):
        # HTTPClient retries 429; supply enough responses to exhaust retries.
        session = fake_session(
            [FakeResponse(429, json_body={"message": "rate limited"})] * 4
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.search", {}, CREDS)
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_500_raises_upstream(self):
        session = fake_session([FakeResponse(500, json_body={"message": "boom"})] * 4)
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.search", {}, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True

    def test_object_not_found_code_promotes_400_to_not_found(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={"code": "object_not_found", "message": "no such object"},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.get_database", {"database_id": "db-x"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_unauthorized_body_code_promotes_400_to_invalid_token(self):
        session = fake_session(
            [
                FakeResponse(
                    400,
                    json_body={"code": "unauthorized", "message": "nope"},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.search", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_sends_notion_version_header(self):
        session = fake_session(
            [FakeResponse(200, json_body={"results": [], "has_more": False})]
        )
        adapter = _adapter_with(session)
        adapter.execute("notion.search", {}, CREDS)
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Notion-Version"] == NOTION_VERSION
        assert headers["Authorization"] == "Bearer secret_test-token"

    def test_unknown_capability(self):
        adapter = NotionAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.nope", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verify_gets_me_once(self):
        session = fake_session([FakeResponse(200, json_body={"id": "bot1"})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is True
        assert result["verified_capability_id"] == "notion.get_me"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE}/users/me")

    def test_verify_401_has_no_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"code": "unauthorized"})])
        result = _adapter_with(session).verify(CREDS)
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_read_only(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "notion.get_me")
        assert not cap.get("destructive")


class TestSearch:
    def test_search_returns_results(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [
                            {"object": "page", "id": "p1"},
                            {"object": "database", "id": "d1"},
                        ],
                        "next_cursor": "cur1",
                        "has_more": True,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "notion.search",
            {"query": "design", "filter_value": "page", "page_size": 10},
            CREDS,
        )
        assert len(result["results"]) == 2
        assert result["next_cursor"] == "cur1"
        assert result["has_more"] is True

        body = session.request.call_args.kwargs["json"]
        assert body["query"] == "design"
        assert body["filter"] == {"value": "page", "property": "object"}
        assert body["page_size"] == 10


class TestListDatabases:
    def test_filters_to_databases(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"object": "database", "id": "db1"}],
                        "has_more": False,
                        "next_cursor": None,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("notion.list_databases", {}, CREDS)
        assert len(result["databases"]) == 1

        body = session.request.call_args.kwargs["json"]
        assert body["filter"] == {"value": "database", "property": "object"}


class TestGetDatabase:
    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "db1", "title": [{"plain_text": "Tasks"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("notion.get_database", {"database_id": "db1"}, CREDS)
        assert result["database"]["id"] == "db1"
        method, url = session.request.call_args.args
        assert method == "GET"
        assert url.endswith("/databases/db1")

    def test_missing_id(self):
        adapter = NotionAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.get_database", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestQueryDatabase:
    def test_query_with_filter_and_sorts(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"id": "p1"}],
                        "next_cursor": None,
                        "has_more": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        filter_obj = {
            "and": [
                {"property": "Status", "select": {"equals": "Done"}},
            ]
        }
        sorts = [{"property": "Created", "direction": "descending"}]
        result = adapter.execute(
            "notion.query_database",
            {
                "database_id": "db1",
                "filter": filter_obj,
                "sorts": sorts,
                "page_size": 5,
            },
            CREDS,
        )
        assert len(result["results"]) == 1

        body = session.request.call_args.kwargs["json"]
        assert body["filter"] == filter_obj
        assert body["sorts"] == sorts
        assert body["page_size"] == 5

    def test_missing_id(self):
        adapter = NotionAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.query_database", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetPage:
    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "p1", "object": "page"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("notion.get_page", {"page_id": "p1"}, CREDS)
        assert result["page"]["id"] == "p1"

    def test_rejects_path_in_page_id(self):
        session = _ok()
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "notion.get_page", {"page_id": "p1/../users"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


class TestCreatePage:
    def test_create_in_database(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "new1", "object": "page"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "notion.create_page",
            {
                "parent": {"database_id": "db1"},
                "properties": {"Name": {"title": [{"text": {"content": "Hello"}}]}},
            },
            CREDS,
        )
        assert result["page"]["id"] == "new1"
        body = session.request.call_args.kwargs["json"]
        assert body["parent"] == {"database_id": "db1"}
        assert "properties" in body

    def test_missing_parent(self):
        adapter = NotionAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.create_page", {"properties": {}}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_missing_properties(self):
        adapter = NotionAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "notion.create_page", {"parent": {"database_id": "db1"}}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestUpdatePageProperties:
    def test_update(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "p1", "object": "page"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "notion.update_page_properties",
            {
                "page_id": "p1",
                "properties": {"Status": {"select": {"name": "Done"}}},
            },
            CREDS,
        )
        assert result["page"]["id"] == "p1"
        method, url = session.request.call_args.args
        assert method == "PATCH"
        assert url.endswith("/pages/p1")


class TestArchivePage:
    def test_archive_default_true(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "p1", "archived": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("notion.archive_page", {"page_id": "p1"}, CREDS)
        assert result["page"]["archived"] is True
        body = session.request.call_args.kwargs["json"]
        assert body == {"archived": True}

    def test_restore(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "p1", "archived": False})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "notion.archive_page",
            {"page_id": "p1", "archived": False},
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"archived": False}


class TestGetBlockChildren:
    def test_returns_children(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"id": "b1", "type": "paragraph"}],
                        "next_cursor": "cur2",
                        "has_more": True,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "notion.get_block_children",
            {"block_id": "p1", "page_size": 50},
            CREDS,
        )
        assert len(result["results"]) == 1
        assert result["next_cursor"] == "cur2"
        method, url = session.request.call_args.args
        assert method == "GET"
        assert url.endswith("/blocks/p1/children")
        assert session.request.call_args.kwargs["params"] == {"page_size": 50}


class TestAppendBlockChildren:
    def test_append(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"id": "newb", "type": "paragraph"}],
                        "has_more": False,
                        "next_cursor": None,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        children = [
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": "Hi"}}]
                },
            }
        ]
        result = adapter.execute(
            "notion.append_block_children",
            {"block_id": "p1", "children": children},
            CREDS,
        )
        assert len(result["results"]) == 1
        method, _url = session.request.call_args.args
        assert method == "PATCH"
        body = session.request.call_args.kwargs["json"]
        assert body["children"] == children

    def test_missing_children(self):
        adapter = NotionAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.append_block_children", {"block_id": "p1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_children_must_be_list(self):
        adapter = NotionAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "notion.append_block_children",
                {"block_id": "p1", "children": {}},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestGetPageProperty:
    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"object": "property_item", "type": "rich_text"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "notion.get_page_property",
            {"page_id": "p1", "property_id": "abc"},
            CREDS,
        )
        assert result["property_item"]["object"] == "property_item"
        method, url = session.request.call_args.args
        assert method == "GET"
        assert url.endswith("/pages/p1/properties/abc")

    def test_missing_id(self):
        adapter = NotionAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.get_page_property", {"page_id": "p1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestPathIds:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("notion.delete_block", {"block_id": "b1/../../pages/p2"}),
            ("notion.archive_page", {"page_id": ".."}),
            ("notion.update_block", {"block_id": "..", "type_fields": {"x": {}}}),
            ("notion.query_database", {"database_id": "db1/../db2"}),
            ("notion.get_user", {"user_id": "u1?x=1"}),
            ("notion.get_page_property", {"page_id": "p1", "property_id": ".."}),
            ("notion.get_page_property", {"page_id": "p1", "property_id": "a/../b"}),
            ("notion.get_page_property", {"page_id": "p1", "property_id": "%2e%2E"}),
            ("notion.get_page_property", {"page_id": "p1", "property_id": ".%2e"}),
        ],
    )
    def test_traversal_ids_are_rejected(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_encoded_property_id_is_sent_as_is(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "notion.get_page_property",
            {"page_id": "p1", "property_id": "%3AUPp"},
            CREDS,
        )
        _method, url = session.request.call_args.args
        assert url.endswith("/pages/p1/properties/%3AUPp")


class TestUpdateBlock:
    def test_update(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "b1", "type": "paragraph"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "notion.update_block",
            {
                "block_id": "b1",
                "type_fields": {
                    "paragraph": {
                        "rich_text": [{"type": "text", "text": {"content": "updated"}}]
                    }
                },
            },
            CREDS,
        )
        assert result["block"]["id"] == "b1"
        method, url = session.request.call_args.args
        assert method == "PATCH"
        assert url.endswith("/blocks/b1")
        body = session.request.call_args.kwargs["json"]
        assert "paragraph" in body


class TestDeleteBlock:
    def test_delete(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "b1", "archived": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("notion.delete_block", {"block_id": "b1"}, CREDS)
        assert result["block"]["archived"] is True
        method, url = session.request.call_args.args
        assert method == "DELETE"
        assert url.endswith("/blocks/b1")


class TestUsers:
    def test_list_users(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"id": "u1", "name": "Mads"}],
                        "has_more": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("notion.list_users", {"page_size": 10}, CREDS)
        assert result["users"][0]["id"] == "u1"
        assert session.request.call_args.kwargs["params"]["page_size"] == 10

    def test_get_user(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "u1", "name": "Mads"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("notion.get_user", {"user_id": "u1"}, CREDS)
        assert result["user"]["id"] == "u1"

    def test_get_user_requires_id(self):
        adapter = NotionAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.get_user", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get_me(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "bot1", "type": "bot"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("notion.get_me", {}, CREDS)
        assert result["user"]["id"] == "bot1"


class TestComments:
    def test_list_comments(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "results": [{"id": "c1"}],
                        "has_more": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("notion.list_comments", {"block_id": "p1"}, CREDS)
        assert result["comments"][0]["id"] == "c1"
        assert session.request.call_args.kwargs["params"]["block_id"] == "p1"

    def test_create_comment_on_page(self):
        session = fake_session([FakeResponse(200, json_body={"id": "c1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "notion.create_comment",
            {
                "parent": {"page_id": "p1"},
                "rich_text": [{"type": "text", "text": {"content": "Looks good"}}],
            },
            CREDS,
        )
        assert result["comment"]["id"] == "c1"
        body = session.request.call_args.kwargs["json"]
        assert body["parent"] == {"page_id": "p1"}
        assert "discussion_id" not in body

    def test_create_comment_reply(self):
        session = fake_session([FakeResponse(200, json_body={"id": "c2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "notion.create_comment",
            {
                "discussion_id": "d1",
                "rich_text": [{"type": "text", "text": {"content": "ack"}}],
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["discussion_id"] == "d1"
        assert "parent" not in body

    def test_create_comment_requires_target(self):
        adapter = NotionAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "notion.create_comment",
                {
                    "rich_text": [{"type": "text", "text": {"content": "x"}}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


def _ok(body=None):
    return fake_session([FakeResponse(200, json_body=body or {"id": "x"})])


def _sent(session):
    call = session.request.call_args
    method, url = call.args
    return method, url, call.kwargs


class TestPathSegments:
    def test_rejects_slash_in_id(self):
        adapter = NotionAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.get_block", {"block_id": "b1/../users"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_rejects_dot_segment(self):
        adapter = NotionAdapter()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("notion.get_block", {"block_id": ".."}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestGetBlock:
    def test_get(self):
        session = _ok({"id": "b1", "type": "paragraph"})
        result = _adapter_with(session).execute(
            "notion.get_block", {"block_id": "b1"}, CREDS
        )
        assert result["block"]["id"] == "b1"
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/blocks/b1"
        assert kwargs["headers"]["Notion-Version"] == NOTION_VERSION

    def test_requires_id(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute("notion.get_block", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestUpdatePage:
    def test_icon_lock_and_template(self):
        session = _ok({"id": "p1"})
        result = _adapter_with(session).execute(
            "notion.update_page",
            {
                "page_id": "p1",
                "icon": {"emoji": "🚀"},
                "is_locked": True,
                "template_id": "t1",
                "silent": True,
            },
            CREDS,
        )
        assert result["page"]["id"] == "p1"
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/pages/p1")
        assert kwargs["json"] == {
            "icon": {"emoji": "🚀"},
            "is_locked": True,
            "template": {"type": "template_id", "template_id": "t1"},
            "notifications": {"mode": "silent"},
        }

    def test_default_template(self):
        session = _ok()
        _adapter_with(session).execute(
            "notion.update_page",
            {"page_id": "p1", "use_default_template": True, "erase_content": True},
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"template": {"type": "default"}, "erase_content": True}

    def test_template_conflict(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.update_page",
                {"page_id": "p1", "template_id": "t1", "use_default_template": True},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute("notion.update_page", {"page_id": "p1"}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestMovePage:
    def test_move_to_page(self):
        session = _ok({"id": "p1"})
        result = _adapter_with(session).execute(
            "notion.move_page", {"page_id": "p1", "parent_page_id": "p2"}, CREDS
        )
        assert result["page"]["id"] == "p1"
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/pages/p1/move")
        assert kwargs["json"] == {"parent": {"type": "page_id", "page_id": "p2"}}

    def test_move_to_data_source(self):
        session = _ok()
        _adapter_with(session).execute(
            "notion.move_page",
            {"page_id": "p1", "parent_data_source_id": "ds1"},
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"parent": {"type": "data_source_id", "data_source_id": "ds1"}}

    def test_requires_exactly_one_parent(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.move_page",
                {"page_id": "p1", "parent_page_id": "a", "parent_data_source_id": "b"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestPageMarkdown:
    def test_get_markdown(self):
        session = _ok({"object": "page_markdown", "markdown": "# Hi"})
        result = _adapter_with(session).execute(
            "notion.get_page_markdown",
            {"page_id": "p1", "include_transcript": True, "markdown_version": "v2"},
            CREDS,
        )
        assert result["page_markdown"]["markdown"] == "# Hi"
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url.endswith("/pages/p1/markdown")
        assert kwargs["params"] == {
            "include_transcript": "true",
            "markdown_version": "v2",
        }

    def test_update_content(self):
        session = _ok({"object": "page_markdown"})
        updates = [{"old_str": "foo", "new_str": "bar"}]
        result = _adapter_with(session).execute(
            "notion.update_page_markdown",
            {
                "page_id": "p1",
                "operation": "update_content",
                "content_updates": updates,
                "allow_deleting_content": False,
                "allow_async": True,
            },
            CREDS,
        )
        assert result["result"]["object"] == "page_markdown"
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/pages/p1/markdown")
        assert kwargs["json"] == {
            "type": "update_content",
            "update_content": {
                "content_updates": updates,
                "allow_deleting_content": False,
            },
            "allow_async": True,
        }

    def test_replace_content(self):
        session = _ok()
        _adapter_with(session).execute(
            "notion.update_page_markdown",
            {"page_id": "p1", "operation": "replace_content", "new_str": "# New"},
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {
            "type": "replace_content",
            "replace_content": {"new_str": "# New"},
        }

    def test_insert_at_start(self):
        session = _ok()
        _adapter_with(session).execute(
            "notion.update_page_markdown",
            {
                "page_id": "p1",
                "operation": "insert_content",
                "content": "Top",
                "position": "start",
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["insert_content"] == {
            "content": "Top",
            "position": {"type": "start"},
        }

    def test_replace_range(self):
        session = _ok()
        _adapter_with(session).execute(
            "notion.update_page_markdown",
            {
                "page_id": "p1",
                "operation": "replace_content_range",
                "content": "x",
                "content_range": "a...b",
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["replace_content_range"] == {
            "content": "x",
            "content_range": "a...b",
        }

    def test_unknown_operation(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.update_page_markdown",
                {"page_id": "p1", "operation": "rewrite"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_content_requires_updates(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.update_page_markdown",
                {"page_id": "p1", "operation": "update_content"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestAsyncTask:
    def test_get(self):
        session = _ok({"object": "async_task", "id": "task_1", "status": "running"})
        result = _adapter_with(session).execute(
            "notion.get_async_task", {"task_id": "task_1"}, CREDS
        )
        assert result["task"]["status"] == "running"
        method, url, _ = _sent(session)
        assert method == "GET"
        assert url.endswith("/async_tasks/task_1")


class TestCreateDatabase:
    def test_create(self):
        session = _ok({"object": "database", "id": "db9"})
        props = {"Name": {"title": {}}}
        result = _adapter_with(session).execute(
            "notion.create_database",
            {
                "parent_page_id": "p1",
                "title": [{"text": {"content": "Tasks"}}],
                "properties": props,
                "is_inline": True,
            },
            CREDS,
        )
        assert result["database"]["id"] == "db9"
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/databases"
        assert kwargs["headers"]["Notion-Version"] == NOTION_VERSION
        assert kwargs["json"] == {
            "parent": {"type": "page_id", "page_id": "p1"},
            "properties": props,
            "title": [{"text": {"content": "Tasks"}}],
            "is_inline": True,
        }

    def test_requires_properties(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.create_database", {"parent_page_id": "p1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestUpdateDatabase:
    def test_update(self):
        session = _ok({"object": "database", "id": "db1"})
        _adapter_with(session).execute(
            "notion.update_database",
            {"database_id": "db1", "properties": {"Old": None}, "archived": False},
            CREDS,
        )
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/databases/db1")
        assert kwargs["json"] == {"properties": {"Old": None}, "archived": False}

    def test_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.update_database", {"database_id": "db1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestDataSources:
    def test_list(self):
        session = _ok(
            {
                "results": [{"object": "data_source", "id": "ds1"}],
                "next_cursor": "c",
                "has_more": True,
            }
        )
        result = _adapter_with(session).execute(
            "notion.list_data_sources", {"query": "Tasks", "page_size": 5}, CREDS
        )
        assert result == {
            "data_sources": [{"object": "data_source", "id": "ds1"}],
            "next_cursor": "c",
            "has_more": True,
        }
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/search")
        assert kwargs["headers"]["Notion-Version"] == LATEST_NOTION_VERSION
        assert kwargs["json"] == {
            "filter": {"value": "data_source", "property": "object"},
            "query": "Tasks",
            "page_size": 5,
        }

    def test_get(self):
        session = _ok({"object": "data_source", "id": "ds1"})
        result = _adapter_with(session).execute(
            "notion.get_data_source", {"data_source_id": "ds1"}, CREDS
        )
        assert result["data_source"]["id"] == "ds1"
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url.endswith("/data_sources/ds1")
        assert kwargs["headers"]["Notion-Version"] == LATEST_NOTION_VERSION

    def test_query(self):
        session = _ok({"results": [{"id": "p1"}], "has_more": False})
        result = _adapter_with(session).execute(
            "notion.query_data_source",
            {
                "data_source_id": "ds1",
                "filter": {"property": "Done", "checkbox": {"equals": True}},
                "sorts": [{"timestamp": "created_time", "direction": "ascending"}],
                "filter_properties": ["title", "abc"],
                "result_type": "page",
                "is_archived": True,
                "start_cursor": "c1",
            },
            CREDS,
        )
        assert result["results"] == [{"id": "p1"}]
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/data_sources/ds1/query")
        assert kwargs["params"] == {"filter_properties": ["title", "abc"]}
        assert kwargs["json"]["result_type"] == "page"
        assert kwargs["json"]["is_archived"] is True
        assert kwargs["json"]["start_cursor"] == "c1"
        assert kwargs["json"]["filter"]["property"] == "Done"

    def test_create(self):
        session = _ok({"object": "data_source", "id": "ds2"})
        _adapter_with(session).execute(
            "notion.create_data_source",
            {"database_id": "db1", "properties": {"Name": {"title": {}}}},
            CREDS,
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/data_sources"
        assert kwargs["json"] == {
            "parent": {"type": "database_id", "database_id": "db1"},
            "properties": {"Name": {"title": {}}},
        }

    def test_update_moves_and_trashes(self):
        session = _ok({"object": "data_source", "id": "ds1"})
        _adapter_with(session).execute(
            "notion.update_data_source",
            {"data_source_id": "ds1", "in_trash": True, "parent_database_id": "db2"},
            CREDS,
        )
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/data_sources/ds1")
        assert kwargs["json"] == {
            "in_trash": True,
            "parent": {"type": "database_id", "database_id": "db2"},
        }

    def test_update_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.update_data_source", {"data_source_id": "ds1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_templates(self):
        session = _ok(
            {
                "templates": [{"id": "t1", "name": "Bug", "is_default": True}],
                "has_more": False,
                "next_cursor": None,
            }
        )
        result = _adapter_with(session).execute(
            "notion.list_data_source_templates",
            {"data_source_id": "ds1", "name": "Bug"},
            CREDS,
        )
        assert result["templates"][0]["id"] == "t1"
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url.endswith("/data_sources/ds1/templates")
        assert kwargs["params"] == {"name": "Bug"}


class TestCommentById:
    def test_get(self):
        session = _ok({"object": "comment", "id": "c1"})
        result = _adapter_with(session).execute(
            "notion.get_comment", {"comment_id": "c1"}, CREDS
        )
        assert result["comment"]["id"] == "c1"
        method, url, _ = _sent(session)
        assert method == "GET"
        assert url.endswith("/comments/c1")

    def test_update_markdown(self):
        session = _ok({"object": "comment", "id": "c1"})
        _adapter_with(session).execute(
            "notion.update_comment",
            {"comment_id": "c1", "markdown": "**done**", "markdown_version": "v2"},
            CREDS,
        )
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/comments/c1")
        assert kwargs["json"] == {"markdown": "**done**", "markdown_version": "v2"}

    def test_update_rich_text(self):
        session = _ok()
        rich_text = [{"text": {"content": "edited"}}]
        _adapter_with(session).execute(
            "notion.update_comment", {"comment_id": "c1", "rich_text": rich_text}, CREDS
        )
        assert session.request.call_args.kwargs["json"] == {"rich_text": rich_text}

    def test_update_requires_exactly_one_body(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.update_comment",
                {"comment_id": "c1", "markdown": "a", "rich_text": [{}]},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = _ok({"object": "comment", "id": "c1"})
        result = _adapter_with(session).execute(
            "notion.delete_comment", {"comment_id": "c1"}, CREDS
        )
        assert result["comment"]["id"] == "c1"
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/comments/c1")


class TestViews:
    def test_list(self):
        session = _ok({"results": [{"object": "view", "id": "v1"}], "has_more": False})
        result = _adapter_with(session).execute(
            "notion.list_views", {"database_id": "db1", "page_size": 10}, CREDS
        )
        assert result["views"] == [{"object": "view", "id": "v1"}]
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/views"
        assert kwargs["params"] == {"database_id": "db1", "page_size": 10}
        assert kwargs["headers"]["Notion-Version"] == LATEST_NOTION_VERSION

    def test_list_requires_parent(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute("notion.list_views", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = _ok({"object": "view", "id": "v1", "type": "table"})
        result = _adapter_with(session).execute(
            "notion.get_view", {"view_id": "v1"}, CREDS
        )
        assert result["view"]["type"] == "table"
        method, url, _ = _sent(session)
        assert method == "GET"
        assert url.endswith("/views/v1")

    def test_create_on_database(self):
        session = _ok({"object": "view", "id": "v2"})
        _adapter_with(session).execute(
            "notion.create_view",
            {
                "data_source_id": "ds1",
                "name": "Open",
                "type": "board",
                "database_id": "db1",
                "sorts": [{"property": "Due", "direction": "ascending"}],
            },
            CREDS,
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/views"
        assert kwargs["json"] == {
            "data_source_id": "ds1",
            "name": "Open",
            "type": "board",
            "database_id": "db1",
            "sorts": [{"property": "Due", "direction": "ascending"}],
        }

    def test_create_linked_database(self):
        session = _ok()
        _adapter_with(session).execute(
            "notion.create_view",
            {
                "data_source_id": "ds1",
                "name": "Linked",
                "type": "table",
                "new_database_page_id": "p1",
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["create_database"] == {
            "parent": {"type": "page_id", "page_id": "p1"}
        }
        assert "database_id" not in body

    def test_create_dashboard_widget(self):
        session = _ok()
        _adapter_with(session).execute(
            "notion.create_view",
            {
                "data_source_id": "ds1",
                "name": "Chart",
                "type": "chart",
                "dashboard_view_id": "dash1",
            },
            CREDS,
        )
        assert session.request.call_args.kwargs["json"]["view_id"] == "dash1"

    def test_create_requires_one_target(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.create_view",
                {
                    "data_source_id": "ds1",
                    "name": "x",
                    "type": "table",
                    "database_id": "db1",
                    "dashboard_view_id": "v1",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_clears_filter(self):
        session = _ok({"object": "view", "id": "v1"})
        _adapter_with(session).execute(
            "notion.update_view",
            {"view_id": "v1", "name": "Renamed", "clear_filter": True},
            CREDS,
        )
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/views/v1")
        assert kwargs["json"] == {"name": "Renamed", "filter": None}

    def test_update_clears_quick_filters(self):
        session = _ok({"object": "view", "id": "v1"})
        _adapter_with(session).execute(
            "notion.update_view",
            {"view_id": "v1", "clear_quick_filters": True},
            CREDS,
        )
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/views/v1")
        assert kwargs["json"] == {"quick_filters": None}

    def test_update_requires_a_field(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute("notion.update_view", {"view_id": "v1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = _ok({"object": "view", "id": "v1"})
        _adapter_with(session).execute("notion.delete_view", {"view_id": "v1"}, CREDS)
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/views/v1")

    def test_create_query(self):
        session = _ok({"object": "view_query", "id": "q1", "total_count": 3})
        result = _adapter_with(session).execute(
            "notion.create_view_query", {"view_id": "v1", "page_size": 2}, CREDS
        )
        assert result["view_query"]["id"] == "q1"
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/views/v1/queries")
        assert kwargs["json"] == {"page_size": 2}

    def test_get_query_results(self):
        session = _ok({"results": [{"id": "p1"}], "next_cursor": "n", "has_more": True})
        result = _adapter_with(session).execute(
            "notion.get_view_query_results",
            {"view_id": "v1", "query_id": "q1", "start_cursor": "c"},
            CREDS,
        )
        assert result["has_more"] is True
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url.endswith("/views/v1/queries/q1")
        assert kwargs["params"] == {"start_cursor": "c"}

    def test_delete_query(self):
        session = _ok({"object": "view_query", "id": "q1", "deleted": True})
        _adapter_with(session).execute(
            "notion.delete_view_query", {"view_id": "v1", "query_id": "q1"}, CREDS
        )
        method, url, _ = _sent(session)
        assert method == "DELETE"
        assert url.endswith("/views/v1/queries/q1")


class TestFileUploads:
    def test_create_from_url(self):
        session = _ok({"object": "file_upload", "id": "f1", "status": "pending"})
        result = _adapter_with(session).execute(
            "notion.create_file_upload",
            {"external_url": "https://example.com/a.pdf", "filename": "a.pdf"},
            CREDS,
        )
        assert result["file_upload"]["id"] == "f1"
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/file_uploads"
        assert kwargs["json"] == {
            "mode": "external_url",
            "external_url": "https://example.com/a.pdf",
            "filename": "a.pdf",
        }

    def test_create_rejects_non_https(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.create_file_upload",
                {"external_url": "http://example.com/a.pdf", "filename": "a.pdf"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = _ok({"object": "file_upload", "id": "f1", "status": "uploaded"})
        result = _adapter_with(session).execute(
            "notion.get_file_upload", {"file_upload_id": "f1"}, CREDS
        )
        assert result["file_upload"]["status"] == "uploaded"
        method, url, _ = _sent(session)
        assert method == "GET"
        assert url.endswith("/file_uploads/f1")

    def test_list(self):
        session = _ok({"results": [{"id": "f1"}], "has_more": False})
        result = _adapter_with(session).execute(
            "notion.list_file_uploads", {"status": "pending", "page_size": 5}, CREDS
        )
        assert result["file_uploads"] == [{"id": "f1"}]
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/file_uploads"
        assert kwargs["params"] == {"status": "pending", "page_size": 5}


class TestCustomEmojis:
    def test_list(self):
        session = _ok({"results": [{"id": "e1", "name": "party"}], "has_more": False})
        result = _adapter_with(session).execute(
            "notion.list_custom_emojis", {"name": "party"}, CREDS
        )
        assert result["custom_emojis"][0]["name"] == "party"
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/custom_emojis"
        assert kwargs["params"] == {"name": "party"}


class TestMeetingNotes:
    def test_create_from_file_upload(self):
        session = _ok({"object": "block", "id": "mn1", "type": "meeting_notes"})
        result = _adapter_with(session).execute(
            "notion.create_meeting_note",
            {
                "source_type": "file_upload",
                "file_upload_id": "f1",
                "page_id": "p1",
                "title": "Standup",
                "kickoff_summary": False,
            },
            CREDS,
        )
        assert result["block"]["id"] == "mn1"
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/blocks/meeting_notes"
        assert kwargs["headers"]["Notion-Version"] == LATEST_NOTION_VERSION
        assert kwargs["json"] == {
            "source": {"type": "file_upload", "file_upload_id": "f1"},
            "parent": {"type": "page_id", "page_id": "p1"},
            "title": "Standup",
            "options": {"kickoff_summary": False},
        }

    def test_create_from_block(self):
        session = _ok()
        _adapter_with(session).execute(
            "notion.create_meeting_note",
            {"source_type": "block", "block_id": "b1", "language": "en"},
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"source": {"type": "block", "block_id": "b1"}, "language": "en"}

    def test_block_source_rejects_parent(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.create_meeting_note",
                {"source_type": "block", "block_id": "b1", "page_id": "p1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_5xx_is_not_retried(self):
        session = fake_session(
            [
                FakeResponse(502, json_body={}),
                FakeResponse(200, json_body={"id": "mn1"}),
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "notion.create_meeting_note",
                {"source_type": "block", "block_id": "b1"},
                CREDS,
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_file_source_requires_page(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.create_meeting_note",
                {"source_type": "file_upload", "file_upload_id": "f1"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_query(self):
        session = _ok({"results": [{"id": "mn1"}], "has_more": False})
        result = _adapter_with(session).execute(
            "notion.query_meeting_notes",
            {
                "filter": {"property": "title", "title": {"contains": "Sync"}},
                "limit": 10,
            },
            CREDS,
        )
        assert result["meeting_notes"] == [{"id": "mn1"}]
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url.endswith("/blocks/meeting_notes/query")
        assert kwargs["json"]["limit"] == 10

    def test_query_limit_is_capped_at_50(self):
        limit = _schema("notion.query_meeting_notes")["properties"]["limit"]
        assert (limit["minimum"], limit["maximum"], limit["default"]) == (1, 50, 50)


class TestCreatePageExtras:
    def test_markdown_without_properties(self):
        session = _ok({"object": "page", "id": "p9"})
        _adapter_with(session).execute(
            "notion.create_page",
            {"parent": {"page_id": "p1"}, "markdown": "# Notes"},
            CREDS,
        )
        body = _sent(session)[2]["json"]
        assert body == {"parent": {"page_id": "p1"}, "markdown": "# Notes"}

    def test_template_without_properties_under_data_source(self):
        session = _ok({"object": "page", "id": "p9"})
        _adapter_with(session).execute(
            "notion.create_page",
            {"parent": {"data_source_id": "ds1"}, "use_default_template": True},
            CREDS,
        )
        body = _sent(session)[2]["json"]
        assert body == {
            "parent": {"data_source_id": "ds1"},
            "template": {"type": "default"},
        }

    def test_properties_must_be_an_object(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.create_page",
                {"parent": {"page_id": "p1"}, "markdown": "x", "properties": []},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_markdown_with_template_and_position(self):
        session = _ok({"object": "page", "id": "p9"})
        result = _adapter_with(session).execute(
            "notion.create_page",
            {
                "parent": {"page_id": "p1"},
                "properties": {"title": [{"text": {"content": "Notes"}}]},
                "markdown": "# Notes\n\nHello",
                "markdown_version": "v2",
                "allow_async": True,
                "template_id": "t1",
                "template_timezone": "Europe/London",
                "after_block_id": "b7",
                "silent": True,
            },
            CREDS,
        )
        assert result["page"]["id"] == "p9"
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/pages"
        body = kwargs["json"]
        assert body["markdown"] == "# Notes\n\nHello"
        assert body["markdown_version"] == "v2"
        assert body["allow_async"] is True
        assert body["template"] == {
            "type": "template_id",
            "template_id": "t1",
            "timezone": "Europe/London",
        }
        assert body["position"] == {"type": "after_block", "after_block": {"id": "b7"}}
        assert body["notifications"] == {"mode": "silent"}
        assert "children" not in body

    def test_default_template_at_page_start(self):
        session = _ok()
        _adapter_with(session).execute(
            "notion.create_page",
            {
                "parent": {"page_id": "p1"},
                "properties": {"title": []},
                "use_default_template": True,
                "position": "page_start",
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["template"] == {"type": "default"}
        assert body["position"] == {"type": "page_start"}

    @pytest.mark.parametrize(
        "extra",
        [
            {"markdown": "x", "children": []},
            {"allow_async": True},
            {"template_id": "t1", "use_default_template": True},
            {"template_timezone": "UTC"},
            {"position": "page_start", "after_block_id": "b1"},
            {"position": "middle"},
        ],
    )
    def test_rejects_conflicting_options(self, extra):
        params = {"parent": {"page_id": "p1"}, "properties": {"title": []}, **extra}
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute("notion.create_page", params, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestAppendBlockChildrenExtras:
    def test_position_start_silent(self):
        session = _ok({"results": []})
        _adapter_with(session).execute(
            "notion.append_block_children",
            {"block_id": "p1", "children": [{}], "position": "start", "silent": True},
            CREDS,
        )
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url.endswith("/blocks/p1/children")
        assert kwargs["json"] == {
            "children": [{}],
            "position": {"type": "start"},
            "notifications": {"mode": "silent"},
        }

    def test_after_and_position_conflict(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.append_block_children",
                {"block_id": "p1", "children": [{}], "after": "b1", "position": "end"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestCreateCommentExtras:
    def test_markdown_on_block_with_attachments(self):
        session = _ok({"object": "comment", "id": "c3"})
        result = _adapter_with(session).execute(
            "notion.create_comment",
            {
                "parent": {"block_id": "b1"},
                "markdown": "**Ship it**",
                "markdown_version": "v1",
                "attachment_file_upload_ids": ["f1", "f2"],
                "display_name": "custom",
                "custom_display_name": "Release bot",
            },
            CREDS,
        )
        assert result["comment"]["id"] == "c3"
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/comments"
        assert kwargs["json"] == {
            "markdown": "**Ship it**",
            "markdown_version": "v1",
            "parent": {"block_id": "b1"},
            "attachments": [
                {"type": "file_upload", "file_upload_id": "f1"},
                {"type": "file_upload", "file_upload_id": "f2"},
            ],
            "display_name": {"type": "custom", "custom": {"name": "Release bot"}},
        }

    def test_user_display_name(self):
        session = _ok()
        _adapter_with(session).execute(
            "notion.create_comment",
            {"discussion_id": "d1", "markdown": "ok", "display_name": "user"},
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["display_name"] == {"type": "user"}

    @pytest.mark.parametrize(
        "extra",
        [
            {},
            {"markdown": "x", "rich_text": [{"text": {"content": "x"}}]},
            {"markdown": "x", "display_name": "custom"},
            {"markdown": "x", "display_name": "user", "custom_display_name": "A"},
            {"markdown": "x", "attachment_file_upload_ids": ["1", "2", "3", "4"]},
        ],
    )
    def test_rejects_bad_bodies(self, extra):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.create_comment", {"parent": {"page_id": "p1"}, **extra}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestAgents:
    def test_query(self):
        session = _ok(
            {
                "object": "list",
                "results": [{"object": "agent", "id": "a1", "name": "Triage"}],
                "next_cursor": "n",
                "has_more": True,
            }
        )
        result = _adapter_with(session).execute(
            "notion.query_agents",
            {
                "query": "triage",
                "filter": {"property": "status", "status": {"in": ["active"]}},
                "sorts": [{"property": "last_run_at", "direction": "descending"}],
                "include_deleted": False,
                "page_size": 10,
            },
            CREDS,
        )
        assert result == {
            "agents": [{"object": "agent", "id": "a1", "name": "Triage"}],
            "next_cursor": "n",
            "has_more": True,
        }
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/agents/query"
        assert kwargs["headers"]["Notion-Version"] == LATEST_NOTION_VERSION
        assert kwargs["json"] == {
            "query": "triage",
            "filter": {"property": "status", "status": {"in": ["active"]}},
            "sorts": [{"property": "last_run_at", "direction": "descending"}],
            "include_deleted": False,
            "page_size": 10,
        }

    def test_get_verbose(self):
        session = _ok({"object": "agent", "id": "a1"})
        result = _adapter_with(session).execute(
            "notion.get_agent", {"agent_id": "a1", "verbose": True}, CREDS
        )
        assert result["agent"]["id"] == "a1"
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/agents/a1"
        assert kwargs["params"] == {"verbose": "true"}
        assert kwargs["headers"]["Notion-Version"] == LATEST_NOTION_VERSION

    def test_insights_window(self):
        session = _ok({"object": "agent_insights", "runs_completed": 4})
        result = _adapter_with(session).execute(
            "notion.get_agent_insights",
            {"agent_id": "notion_ai", "start_time": 100, "end_time": 200},
            CREDS,
        )
        assert result["agent_insights"]["runs_completed"] == 4
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/agents/notion_ai/insights"
        assert kwargs["params"] == {"start_time": 100, "end_time": 200}

    def test_insights_needs_both_bounds(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.get_agent_insights",
                {"agent_id": "a1", "start_time": 100},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_status(self):
        session = _ok({"agent_id": "a1", "status": "disabled"})
        result = _adapter_with(session).execute(
            "notion.update_agent_status",
            {"agent_id": "a1", "status": "disabled"},
            CREDS,
        )
        assert result["agent_status"]["status"] == "disabled"
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url == f"{API_BASE}/agents/a1/status"
        assert kwargs["json"] == {"status": "disabled"}
        assert kwargs["headers"]["Notion-Version"] == LATEST_NOTION_VERSION

    def test_update_status_rejects_unknown(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.update_agent_status",
                {"agent_id": "a1", "status": "deleted"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_credit_limit(self):
        session = _ok({"agent_id": "a1", "credit_limit": 500})
        result = _adapter_with(session).execute(
            "notion.update_agent_credit_limit",
            {"agent_id": "a1", "credit_limit": 500},
            CREDS,
        )
        assert result["agent_credit_limit"]["credit_limit"] == 500
        method, url, kwargs = _sent(session)
        assert method == "PATCH"
        assert url == f"{API_BASE}/agents/a1/credit_limit"
        assert kwargs["json"] == {"credit_limit": 500}

    def test_clear_credit_limit(self):
        session = _ok()
        _adapter_with(session).execute(
            "notion.update_agent_credit_limit",
            {"agent_id": "a1", "clear_credit_limit": True},
            CREDS,
        )
        assert session.request.call_args.kwargs["json"] == {"credit_limit": None}

    @pytest.mark.parametrize(
        "extra",
        [{}, {"credit_limit": 5, "clear_credit_limit": True}, {"credit_limit": -1}],
    )
    def test_credit_limit_validation(self, extra):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.update_agent_credit_limit", {"agent_id": "a1", **extra}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = _ok({"agent_id": "a1", "status": "deleted"})
        result = _adapter_with(session).execute(
            "notion.delete_agent", {"agent_id": "a1"}, CREDS
        )
        assert result["agent"]["status"] == "deleted"
        method, url, kwargs = _sent(session)
        assert method == "DELETE"
        assert url == f"{API_BASE}/agents/a1"
        assert kwargs["headers"]["Notion-Version"] == LATEST_NOTION_VERSION

    def test_agent_id_path_is_validated(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.delete_agent", {"agent_id": "a1/../../users"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_batch(self):
        session = _ok({"object": "async_task", "id": "t1", "status": "queued"})
        result = _adapter_with(session).execute(
            "notion.batch_manage_agents",
            {
                "operations": [
                    {"action": "update_status", "agent_id": "a1", "status": "active"},
                    {
                        "action": "update_credit_limit",
                        "agent_id": "a2",
                        "clear_credit_limit": True,
                    },
                    {"action": "delete", "agent_id": "a3"},
                ]
            },
            CREDS,
        )
        assert result["task"]["id"] == "t1"
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/agents/batch"
        assert kwargs["json"] == {
            "operations": [
                {
                    "action": "update_status",
                    "agent_id": "a1",
                    "fields": {"status": "active"},
                },
                {
                    "action": "update_credit_limit",
                    "agent_id": "a2",
                    "fields": {"credit_limit": None},
                },
                {"action": "delete", "agent_id": "a3"},
            ]
        }

    @pytest.mark.parametrize(
        "operations",
        [
            [],
            [{"action": "rename", "agent_id": "a1"}],
            [{"action": "update_status", "agent_id": "a1"}],
            [{"action": "delete"}],
            [{"action": "delete", "agent_id": "a"}] * 101,
        ],
    )
    def test_batch_validation(self, operations):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.batch_manage_agents", {"operations": operations}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


class TestSessions:
    def test_create(self):
        session = _ok({"object": "session", "id": "s1", "status": "queued"})
        result = _adapter_with(session).execute(
            "notion.create_session",
            {
                "agent_id": "a1",
                "message": "Summarize this week",
                "prompt_context": "User is on the ops team",
                "attachment_file_upload_ids": ["f1"],
                "metadata": {"source": "constellation"},
            },
            CREDS,
        )
        assert result["session"]["id"] == "s1"
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/sessions"
        assert kwargs["headers"]["Notion-Version"] == LATEST_NOTION_VERSION
        assert kwargs["json"] == {
            "agent_id": "a1",
            "message": "Summarize this week",
            "prompt_context": "User is on the ops team",
            "metadata": {"source": "constellation"},
            "attachments": [{"type": "file_upload", "file_upload": {"id": "f1"}}],
        }

    def test_create_requires_message(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute("notion.create_session", {"agent_id": "a1"}, CREDS)
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability, params",
        [
            ("notion.create_session", {"agent_id": "a1", "message": "Hi"}),
            ("notion.send_session_message", {"session_id": "s1", "message": "Hi"}),
        ],
    )
    def test_5xx_is_not_retried(self, capability, params):
        session = fake_session(
            [FakeResponse(503, json_body={}), FakeResponse(200, json_body={"id": "s1"})]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(capability, params, CREDS)
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True
        assert session.request.call_count == 1

    def test_reads_still_retry(self):
        session = fake_session(
            [FakeResponse(503, json_body={}), FakeResponse(200, json_body={"id": "s1"})]
        )
        result = _adapter_with(session).execute(
            "notion.get_session", {"session_id": "s1"}, CREDS
        )
        assert result["session"]["id"] == "s1"
        assert session.request.call_count == 2

    def test_send_message(self):
        session = _ok({"object": "session", "id": "s1"})
        _adapter_with(session).execute(
            "notion.send_session_message",
            {"session_id": "s1", "message": "And last week?"},
            CREDS,
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/sessions"
        assert kwargs["json"] == {"session_id": "s1", "message": "And last week?"}

    def test_submit_actions(self):
        session = _ok({"object": "session", "id": "s1"})
        _adapter_with(session).execute(
            "notion.submit_session_actions",
            {
                "session_id": "s1",
                "actions": [{"action_id": "act1", "option_id": "approve"}],
            },
            CREDS,
        )
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/sessions"
        assert kwargs["json"] == {
            "session_id": "s1",
            "actions": [{"action_id": "act1", "option_id": "approve"}],
        }

    def test_submit_actions_rejects_unknown_option(self):
        with pytest.raises(ExecutionError) as exc:
            NotionAdapter().execute(
                "notion.submit_session_actions",
                {
                    "session_id": "s1",
                    "actions": [{"action_id": "act1", "option_id": "maybe"}],
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = _ok({"object": "session", "id": "s1", "status": "completed"})
        result = _adapter_with(session).execute(
            "notion.get_session", {"session_id": "s1"}, CREDS
        )
        assert result["session"]["status"] == "completed"
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/sessions/s1"
        assert kwargs["headers"]["Notion-Version"] == LATEST_NOTION_VERSION

    def test_query(self):
        session = _ok(
            {
                "object": "list",
                "type": "session",
                "session": {},
                "results": [{"id": "s1"}],
                "has_more": False,
                "next_cursor": None,
            }
        )
        result = _adapter_with(session).execute(
            "notion.query_sessions",
            {
                "filter": {"property": "agent_id", "string": {"equals": "a1"}},
                "sorts": [{"property": "updated_at", "direction": "descending"}],
                "start_cursor": "c1",
            },
            CREDS,
        )
        assert result == {
            "sessions": [{"id": "s1"}],
            "next_cursor": None,
            "has_more": False,
        }
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/sessions/query"
        assert kwargs["json"] == {
            "filter": {"property": "agent_id", "string": {"equals": "a1"}},
            "sorts": [{"property": "updated_at", "direction": "descending"}],
            "start_cursor": "c1",
        }

    def test_query_events(self):
        session = _ok({"results": [{"type": "agent.message"}], "has_more": False})
        result = _adapter_with(session).execute(
            "notion.query_session_events",
            {
                "session_id": "s1",
                "filter": {
                    "property": "type",
                    "event_type": {"equals": "agent.message"},
                },
                "page_size": 50,
            },
            CREDS,
        )
        assert result["events"] == [{"type": "agent.message"}]
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/sessions/s1/events/query"
        assert kwargs["json"]["page_size"] == 50
        assert kwargs["json"]["filter"]["property"] == "type"

    def test_cancel(self):
        session = _ok({"object": "session", "id": "s1", "status": "canceled"})
        result = _adapter_with(session).execute(
            "notion.cancel_session", {"session_id": "s1", "event_id": "e4"}, CREDS
        )
        assert result["session"]["status"] == "canceled"
        method, url, kwargs = _sent(session)
        assert method == "POST"
        assert url == f"{API_BASE}/sessions/s1/cancel"
        assert kwargs["json"] == {"event_id": "e4"}

    def test_cancel_current_turn(self):
        session = _ok()
        _adapter_with(session).execute(
            "notion.cancel_session", {"session_id": "s1"}, CREDS
        )
        assert session.request.call_args.kwargs["json"] == {}


class TestSkills:
    def test_list_plugins(self):
        session = _ok(
            {
                "object": "list",
                "type": "plugin",
                "results": [{"id": "pl1", "name": "Engineering", "version_id": "v"}],
                "next_cursor": None,
                "has_more": False,
            }
        )
        result = _adapter_with(session).execute(
            "notion.list_plugins", {"page_size": 100}, CREDS
        )
        assert result["plugins"][0]["name"] == "Engineering"
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/ai/plugins"
        assert kwargs["params"] == {"page_size": 100}
        assert kwargs["headers"]["Notion-Version"] == LATEST_NOTION_VERSION

    def test_get_plugin(self):
        session = _ok({"id": "pl1", "version_id": "v", "url": "https://s3/x.tar.gz"})
        result = _adapter_with(session).execute(
            "notion.get_plugin", {"plugin_id": "pl1"}, CREDS
        )
        assert result["plugin"]["url"] == "https://s3/x.tar.gz"
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/ai/plugins/pl1"

    def test_get_skill(self):
        session = _ok({"id": "sk1", "version_id": "v", "url": "https://s3/y.tar.gz"})
        result = _adapter_with(session).execute(
            "notion.get_skill", {"skill_id": "sk1"}, CREDS
        )
        assert result["skill"]["id"] == "sk1"
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/ai/skills/sk1"
        assert kwargs["headers"]["Notion-Version"] == LATEST_NOTION_VERSION

    def test_directory_not_found_maps_to_not_found(self):
        session = fake_session(
            [
                FakeResponse(
                    404,
                    json_body={"code": "directory_not_found", "message": "missing"},
                )
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "notion.get_skill", {"skill_id": "sk1"}, CREDS
            )
        assert exc.value.code == NOT_FOUND


class TestGetPageFilterProperties:
    def test_filter_properties_sent_as_query(self):
        session = _ok({"object": "page", "id": "p1"})
        result = _adapter_with(session).execute(
            "notion.get_page",
            {"page_id": "p1", "filter_properties": ["title", "Status"]},
            CREDS,
        )
        assert result["page"]["id"] == "p1"
        method, url, kwargs = _sent(session)
        assert method == "GET"
        assert url == f"{API_BASE}/pages/p1"
        assert kwargs["params"] == {"filter_properties": ["title", "Status"]}
