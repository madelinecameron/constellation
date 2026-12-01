"""Tests for the Airtable adapter."""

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

from adapter import API_BASE, AirtableAdapter


def _adapter_with(session) -> AirtableAdapter:
    adapter = AirtableAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"personal_access_token": "patABCDEFGHIJKLMN.abcdef"}


def _last_call(session):
    return session.request.call_args


def _query_params(session):
    return _last_call(session).kwargs.get("params")


def _body(session):
    return _last_call(session).kwargs.get("json")


def _headers(session):
    return _last_call(session).kwargs.get("headers")


def _method(session):
    return _last_call(session).args[0]


class TestAuth:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("airtable.list_bases", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("airtable.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_bearer_auth_used(self):
        session = fake_session([FakeResponse(200, json_body={"bases": []})])
        adapter = _adapter_with(session)
        adapter.execute("airtable.list_bases", {}, _credentials())
        headers = _headers(session)
        assert headers["Authorization"] == "Bearer patABCDEFGHIJKLMN.abcdef"

    def test_legacy_api_token_credential(self):
        session = fake_session([FakeResponse(200, json_body={"bases": []})])
        adapter = _adapter_with(session)
        adapter.execute("airtable.list_bases", {}, {"api_token": "patFOO.bar"})
        assert _headers(session)["Authorization"] == "Bearer patFOO.bar"


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session(
            [
                FakeResponse(
                    401, json_body={"error": {"type": "AUTHENTICATION_REQUIRED"}}
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("airtable.list_bases", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"error": "NOT_FOUND"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("airtable.list_tables", {"base_id": "appX"}, _credentials())
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("airtable.list_bases", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


class TestBasesTables:
    def test_list_bases(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "bases": [{"id": "appA", "name": "Acme"}],
                        "offset": "itr...",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("airtable.list_bases", {}, _credentials())
        assert result["bases"][0]["id"] == "appA"
        assert result["offset"] == "itr..."

    def test_list_bases_with_offset(self):
        session = fake_session([FakeResponse(200, json_body={"bases": []})])
        adapter = _adapter_with(session)
        adapter.execute("airtable.list_bases", {"offset": "itr.abc"}, _credentials())
        assert _query_params(session) == {"offset": "itr.abc"}

    def test_list_tables(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "tables": [
                            {
                                "id": "tblX",
                                "name": "Tasks",
                                "fields": [{"id": "fldA", "name": "Title"}],
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.list_tables", {"base_id": "appA"}, _credentials()
        )
        assert result["tables"][0]["id"] == "tblX"

    def test_list_tables_requires_base(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("airtable.list_tables", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestRecords:
    def test_list_records_basic(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "records": [{"id": "rec1", "fields": {"Name": "x"}}],
                        "offset": "rec.next",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.list_records",
            {"base_id": "appA", "table_id": "tblX"},
            _credentials(),
        )
        assert result["records"][0]["id"] == "rec1"
        assert result["offset"] == "rec.next"
        # No query params on the bare call.
        assert _query_params(session) is None

    def test_list_records_full_query(self):
        session = fake_session([FakeResponse(200, json_body={"records": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.list_records",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "view": "Grid view",
                "fields": ["Name", "Status"],
                "filter_by_formula": "{Status}='Active'",
                "sort": [
                    {"field": "Name", "direction": "asc"},
                    {"field": "Created"},
                ],
                "max_records": 250,
                "page_size": 50,
                "return_fields_by_field_id": True,
            },
            _credentials(),
        )
        params = _query_params(session)
        # Tuple-form preserves repeats and order.
        assert ("view", "Grid view") in params
        assert ("fields[]", "Name") in params
        assert ("fields[]", "Status") in params
        assert ("filterByFormula", "{Status}='Active'") in params
        assert ("sort[0][field]", "Name") in params
        assert ("sort[0][direction]", "asc") in params
        assert ("sort[1][field]", "Created") in params
        assert ("maxRecords", "250") in params
        assert ("pageSize", "50") in params
        assert ("returnFieldsByFieldId", "true") in params

    def test_list_records_cell_format_string_defaults_locale_and_tz(self):
        session = fake_session([FakeResponse(200, json_body={"records": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.list_records",
            {"base_id": "appA", "table_id": "tblX", "cell_format": "string"},
            _credentials(),
        )
        params = _query_params(session)
        assert ("cellFormat", "string") in params
        assert ("timeZone", "utc") in params
        assert ("userLocale", "en-us") in params

    def test_list_records_page_size_clamped(self):
        session = fake_session([FakeResponse(200, json_body={"records": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.list_records",
            {"base_id": "appA", "table_id": "tblX", "page_size": 9999},
            _credentials(),
        )
        assert ("pageSize", "100") in _query_params(session)

    def test_list_records_invalid_sort_direction(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "airtable.list_records",
                {
                    "base_id": "appA",
                    "table_id": "tblX",
                    "sort": [{"field": "Name", "direction": "sideways"}],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_record(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "rec1",
                        "createdTime": "2026-05-01T00:00:00Z",
                        "fields": {"Name": "x"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.get_record",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "record_id": "rec1",
                "return_fields_by_field_id": True,
            },
            _credentials(),
        )
        assert result["id"] == "rec1"
        assert _query_params(session) == {"returnFieldsByFieldId": "true"}

    def test_search_records_case_insensitive(self):
        session = fake_session([FakeResponse(200, json_body={"records": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.search_records",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "field": "Name",
                "query": "Alice",
            },
            _credentials(),
        )
        params = dict(
            (k, v) for k, v in _query_params(session) if k == "filterByFormula"
        )
        assert "LOWER('Alice')" in params["filterByFormula"]
        assert "LOWER({Name}&'')" in params["filterByFormula"]

    def test_search_records_escapes_quotes(self):
        session = fake_session([FakeResponse(200, json_body={"records": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.search_records",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "field": "Name",
                "query": "O'Brien",
                "case_sensitive": True,
            },
            _credentials(),
        )
        formula = next(v for k, v in _query_params(session) if k == "filterByFormula")
        assert r"O\'Brien" in formula
        assert "LOWER" not in formula


class TestCreateUpdateReplace:
    def test_create_records(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "records": [{"id": "rec1", "fields": {"Name": "Alice"}}]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.create_records",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "records": [{"fields": {"Name": "Alice"}}],
                "typecast": True,
            },
            _credentials(),
        )
        assert result["records"][0]["id"] == "rec1"
        body = _body(session)
        assert body["records"] == [{"fields": {"Name": "Alice"}}]
        assert body["typecast"] is True

    def test_create_records_caps_at_10(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "airtable.create_records",
                {
                    "base_id": "appA",
                    "table_id": "tblX",
                    "records": [{"fields": {"n": i}} for i in range(11)],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_records_uses_patch(self):
        session = fake_session([FakeResponse(200, json_body={"records": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.update_records",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "records": [{"id": "rec1", "fields": {"Name": "B"}}],
            },
            _credentials(),
        )
        assert _method(session) == "PATCH"

    def test_update_records_upsert_normalised(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "records": [{"id": "rec1"}],
                        "createdRecords": [],
                        "updatedRecords": ["rec1"],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.update_records",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "records": [{"fields": {"Email": "a@b"}}],
                "perform_upsert": {"fields_to_merge_on": ["Email"]},
            },
            _credentials(),
        )
        body = _body(session)
        assert body["performUpsert"] == {"fieldsToMergeOn": ["Email"]}
        assert result["createdRecords"] == []
        assert result["updatedRecords"] == ["rec1"]

    def test_update_records_upsert_caps_at_3(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "airtable.update_records",
                {
                    "base_id": "appA",
                    "table_id": "tblX",
                    "records": [{"fields": {}}],
                    "perform_upsert": {"fields_to_merge_on": ["A", "B", "C", "D"]},
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_replace_uses_put(self):
        session = fake_session([FakeResponse(200, json_body={"records": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.replace_records",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "records": [{"id": "rec1", "fields": {"Name": "B"}}],
            },
            _credentials(),
        )
        assert _method(session) == "PUT"


class TestDelete:
    def test_delete_uses_array_query(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "records": [
                            {"id": "rec1", "deleted": True},
                            {"id": "rec2", "deleted": True},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.delete_records",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "record_ids": ["rec1", "rec2"],
            },
            _credentials(),
        )
        assert _method(session) == "DELETE"
        params = _query_params(session)
        assert ("records[]", "rec1") in params
        assert ("records[]", "rec2") in params
        assert result["records"][0]["deleted"] is True

    def test_delete_caps_at_10(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "airtable.delete_records",
                {
                    "base_id": "appA",
                    "table_id": "tblX",
                    "record_ids": [f"rec{i}" for i in range(11)],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestSchema:
    def test_create_table(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "tblNEW",
                        "name": "Inventory",
                        "primaryFieldId": "fld1",
                        "fields": [{"id": "fld1", "name": "SKU"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.create_table",
            {
                "base_id": "appA",
                "name": "Inventory",
                "fields": [{"name": "SKU", "type": "singleLineText"}],
                "description": "Stock",
            },
            _credentials(),
        )
        assert result["id"] == "tblNEW"
        body = _body(session)
        assert body["name"] == "Inventory"
        assert body["description"] == "Stock"

    def test_create_field(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "fldNEW",
                        "name": "Status",
                        "type": "singleSelect",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.create_field",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "name": "Status",
                "type": "singleSelect",
                "options": {"choices": [{"name": "Open"}]},
            },
            _credentials(),
        )
        assert result["id"] == "fldNEW"

    def test_update_field_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "airtable.update_field",
                {
                    "base_id": "appA",
                    "table_id": "tblX",
                    "field_id": "fldA",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_field(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "fldA",
                        "name": "Renamed",
                        "type": "singleLineText",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.update_field",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "field_id": "fldA",
                "name": "Renamed",
            },
            _credentials(),
        )
        assert result["name"] == "Renamed"
        assert _method(session) == "PATCH"


class TestComments:
    def test_list_comments(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "comments": [{"id": "c1", "text": "hi"}],
                        "offset": "c.next",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.list_record_comments",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "record_id": "rec1",
                "page_size": 50,
            },
            _credentials(),
        )
        assert result["comments"][0]["id"] == "c1"
        assert result["offset"] == "c.next"
        assert _query_params(session) == {"pageSize": "50"}

    def test_create_comment(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "c1",
                        "text": "looks good",
                        "createdTime": "2026-05-29T00:00:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.create_record_comment",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "record_id": "rec1",
                "text": "looks good",
            },
            _credentials(),
        )
        assert result["id"] == "c1"
        assert _body(session) == {"text": "looks good"}


class TestWebhooks:
    def test_list_webhooks_scrubs_mac_secret(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "webhooks": [
                            {
                                "id": "ach1",
                                "notificationUrl": "https://example.com",
                                "macSecretBase64": "STOLEN_SECRET",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.list_webhooks", {"base_id": "appA"}, _credentials()
        )
        assert result["webhooks"][0]["id"] == "ach1"
        assert "macSecretBase64" not in result["webhooks"][0]

    def test_create_webhook_scrubs_mac_secret(self):
        # Airtable returns the HMAC signing secret here — an agent with this
        # value could forge incoming webhook bodies. The adapter must scrub.
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "ach1",
                        "macSecretBase64": "STOLEN_SECRET",
                        "expirationTime": "2026-06-05T00:00:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.create_webhook",
            {
                "base_id": "appA",
                "notification_url": "https://hook.example.com",
                "specification": {"options": {"filters": {}}},
            },
            _credentials(),
        )
        assert result["id"] == "ach1"
        assert "macSecretBase64" not in result
        assert result["expirationTime"] == "2026-06-05T00:00:00Z"
        body = _body(session)
        assert body["notificationUrl"] == "https://hook.example.com"
        assert body["specification"] == {"options": {"filters": {}}}

    def test_delete_webhook(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.delete_webhook",
            {"base_id": "appA", "webhook_id": "ach1"},
            _credentials(),
        )
        assert result == {"ok": True}
        assert _method(session) == "DELETE"

    def test_refresh_webhook_returns_expiration(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"expirationTime": "2026-06-12T00:00:00.000Z"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.refresh_webhook",
            {"base_id": "appA", "webhook_id": "ach1"},
            _credentials(),
        )
        assert result == {
            "webhook_id": "ach1",
            "expiration_time": "2026-06-12T00:00:00.000Z",
        }
        assert _method(session) == "POST"
        # Should hit the refresh endpoint specifically.
        call = _last_call(session)
        url = call.args[1] if len(call.args) > 1 else call.kwargs.get("url", "")
        assert url.endswith("/bases/appA/webhooks/ach1/refresh")

    def test_refresh_webhook_404_maps_to_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"error": "NOT_FOUND"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "airtable.refresh_webhook",
                {"base_id": "appA", "webhook_id": "ach_missing"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


def _url(session):
    call = _last_call(session)
    return call.args[1] if len(call.args) > 1 else call.kwargs.get("url", "")


class TestPathSegments:
    def test_table_name_is_percent_encoded(self):
        session = fake_session([FakeResponse(200, json_body={"records": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.list_records",
            {"base_id": "appA", "table_id": "Tasks/Archive ?x"},
            _credentials(),
        )
        assert _url(session) == f"{API_BASE}/appA/Tasks%2FArchive%20%3Fx"

    def test_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "airtable.get_record",
                {"base_id": "appA", "table_id": "..", "record_id": "rec1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_search_records_not_double_encoded(self):
        session = fake_session([FakeResponse(200, json_body={"records": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.search_records",
            {"base_id": "appA", "table_id": "My Tasks", "field": "Name", "query": "x"},
            _credentials(),
        )
        assert _url(session) == f"{API_BASE}/appA/My%20Tasks"


class TestRecordExtras:
    def test_list_records_metadata_params(self):
        session = fake_session([FakeResponse(200, json_body={"records": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.list_records",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "record_metadata": ["commentCount"],
                "include_date_dependency_metadata": True,
            },
            _credentials(),
        )
        params = _query_params(session)
        assert ("recordMetadata[]", "commentCount") in params
        assert ("includeDateDependencyMetadata", "true") in params

    def test_list_records_long_query_uses_post(self):
        session = fake_session([FakeResponse(200, json_body={"records": []})])
        adapter = _adapter_with(session)
        formula = "OR(" + ",".join(f"{{Name}}='v{i}'" for i in range(2000)) + ")"
        adapter.execute(
            "airtable.list_records",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "filter_by_formula": formula,
                "fields": ["Name"],
                "sort": [{"field": "Name", "direction": "desc"}],
                "page_size": 20,
                "return_fields_by_field_id": True,
            },
            _credentials(),
        )
        assert _method(session) == "POST"
        assert _url(session) == f"{API_BASE}/appA/tblX/listRecords"
        assert _body(session) == {
            "fields": ["Name"],
            "filterByFormula": formula,
            "sort": [{"field": "Name", "direction": "desc"}],
            "pageSize": 20,
            "returnFieldsByFieldId": True,
        }

    def test_get_record_cell_format_string(self):
        session = fake_session([FakeResponse(200, json_body={"id": "rec1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.get_record",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "record_id": "rec1",
                "cell_format": "string",
            },
            _credentials(),
        )
        assert _query_params(session) == {
            "cellFormat": "string",
            "timeZone": "utc",
            "userLocale": "en-us",
        }

    def test_get_record_date_dependency_metadata(self):
        session = fake_session([FakeResponse(200, json_body={"id": "rec1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.get_record",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "record_id": "rec1",
                "include_date_dependency_metadata": True,
            },
            _credentials(),
        )
        assert _url(session) == f"{API_BASE}/appA/tblX/rec1"
        assert _query_params(session) == {"includeDateDependencyMetadata": "true"}

    def test_update_records_return_fields_by_id(self):
        session = fake_session([FakeResponse(200, json_body={"records": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.update_records",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "records": [{"id": "rec1", "fields": {"a": 1}}],
                "return_fields_by_field_id": True,
            },
            _credentials(),
        )
        assert _body(session)["returnFieldsByFieldId"] is True

    def test_update_record_patch(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "rec1", "fields": {"Name": "n"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.update_record",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "record_id": "rec1",
                "fields": {"Name": "n"},
                "typecast": True,
            },
            _credentials(),
        )
        assert _method(session) == "PATCH"
        assert _url(session) == f"{API_BASE}/appA/tblX/rec1"
        assert _body(session) == {"fields": {"Name": "n"}, "typecast": True}
        assert result["fields"] == {"Name": "n"}

    def test_replace_record_put(self):
        session = fake_session([FakeResponse(200, json_body={"id": "rec1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.replace_record",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "record_id": "rec1",
                "fields": {"Name": "n"},
                "return_fields_by_field_id": True,
            },
            _credentials(),
        )
        assert _method(session) == "PUT"
        assert _body(session) == {
            "fields": {"Name": "n"},
            "returnFieldsByFieldId": True,
        }

    def test_update_record_requires_object_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "airtable.update_record",
                {
                    "base_id": "appA",
                    "table_id": "tblX",
                    "record_id": "rec1",
                    "fields": ["x"],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_record(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "rec1", "deleted": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.delete_record",
            {"base_id": "appA", "table_id": "tblX", "record_id": "rec1"},
            _credentials(),
        )
        assert _method(session) == "DELETE"
        assert _url(session) == f"{API_BASE}/appA/tblX/rec1"
        assert result == {"id": "rec1", "deleted": True}

    def test_sync_csv_posts_text_csv(self):
        session = fake_session([FakeResponse(200, json_body={"success": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.sync_csv",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "api_endpoint_sync_id": "syncABC",
                "csv": "Name,Score\nA,1\n",
            },
            _credentials(),
        )
        call = _last_call(session)
        assert _method(session) == "POST"
        assert _url(session) == f"{API_BASE}/appA/tblX/sync/syncABC"
        assert call.kwargs["data"] == b"Name,Score\nA,1\n"
        assert call.kwargs["headers"]["Content-Type"] == "text/csv"
        assert result == {"ok": True, "response": {"success": True}}

    def test_sync_csv_rejects_oversize(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "airtable.sync_csv",
                {
                    "base_id": "appA",
                    "table_id": "tblX",
                    "api_endpoint_sync_id": "syncABC",
                    "csv": "x" * (2 * 1024 * 1024 + 1),
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestCommentWrites:
    def test_create_comment_reply(self):
        session = fake_session([FakeResponse(200, json_body={"id": "com2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.create_record_comment",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "record_id": "rec1",
                "text": "agreed",
                "parent_comment_id": "com1",
            },
            _credentials(),
        )
        assert _body(session) == {"text": "agreed", "parentCommentId": "com1"}

    def test_update_comment(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "com1", "text": "edited"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.update_record_comment",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "record_id": "rec1",
                "comment_id": "com1",
                "text": "edited",
            },
            _credentials(),
        )
        assert _method(session) == "PATCH"
        assert _url(session) == f"{API_BASE}/appA/tblX/rec1/comments/com1"
        assert _body(session) == {"text": "edited"}
        assert result["text"] == "edited"

    def test_delete_comment(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "com1", "deleted": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.delete_record_comment",
            {
                "base_id": "appA",
                "table_id": "tblX",
                "record_id": "rec1",
                "comment_id": "com1",
            },
            _credentials(),
        )
        assert _method(session) == "DELETE"
        assert _url(session) == f"{API_BASE}/appA/tblX/rec1/comments/com1"
        assert result == {"id": "com1", "deleted": True}


class TestBasesWorkspaces:
    def test_get_current_user(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "usr1", "email": "a@example.com"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("airtable.get_current_user", {}, _credentials())
        assert _method(session) == "GET"
        assert _url(session) == f"{API_BASE}/meta/whoami"
        assert result == {"id": "usr1", "email": "a@example.com"}

    def test_create_base(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "appNew", "tables": [{"id": "tbl1"}]})]
        )
        adapter = _adapter_with(session)
        tables = [{"name": "T", "fields": [{"name": "Name", "type": "singleLineText"}]}]
        result = adapter.execute(
            "airtable.create_base",
            {"workspace_id": "wspA", "name": "New", "tables": tables},
            _credentials(),
        )
        assert _method(session) == "POST"
        assert _url(session) == f"{API_BASE}/meta/bases"
        assert _body(session) == {
            "workspaceId": "wspA",
            "name": "New",
            "tables": tables,
        }
        assert result["id"] == "appNew"

    def test_create_base_requires_tables(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "airtable.create_base",
                {"workspace_id": "wspA", "name": "New", "tables": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_base_with_include(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "appA", "workspaceId": "wspA"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.get_base",
            {"base_id": "appA", "include": ["collaborators", "interfaces"]},
            _credentials(),
        )
        assert _url(session) == f"{API_BASE}/meta/bases/appA"
        assert _query_params(session) == [
            ("include[]", "collaborators"),
            ("include[]", "interfaces"),
        ]
        assert result["workspaceId"] == "wspA"

    def test_get_base_rejects_unknown_include(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "airtable.get_base",
                {"base_id": "appA", "include": ["secrets"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_table(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "tblX", "name": "Renamed"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.update_table",
            {"base_id": "appA", "table_id": "tblX", "name": "Renamed"},
            _credentials(),
        )
        assert _method(session) == "PATCH"
        assert _url(session) == f"{API_BASE}/meta/bases/appA/tables/tblX"
        assert _body(session) == {"name": "Renamed"}
        assert result["name"] == "Renamed"

    def test_update_table_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "airtable.update_table",
                {"base_id": "appA", "table_id": "tblX"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_tables_visible_field_ids(self):
        session = fake_session([FakeResponse(200, json_body={"tables": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.list_tables",
            {"base_id": "appA", "include_visible_field_ids": True},
            _credentials(),
        )
        assert _query_params(session) == [("include[]", "visibleFieldIds")]

    def test_list_views(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "views": [{"id": "viw1", "name": "Grid", "type": "grid"}]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.list_views",
            {"base_id": "appA", "include_visible_field_ids": True},
            _credentials(),
        )
        assert _url(session) == f"{API_BASE}/meta/bases/appA/views"
        assert _query_params(session) == [("include[]", "visibleFieldIds")]
        assert result["views"][0]["id"] == "viw1"

    def test_get_view(self):
        session = fake_session([FakeResponse(200, json_body={"id": "viw1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.get_view",
            {"base_id": "appA", "view_id": "viw1"},
            _credentials(),
        )
        assert _url(session) == f"{API_BASE}/meta/bases/appA/views/viw1"
        assert _query_params(session) is None
        assert result["id"] == "viw1"

    def test_get_interface(self):
        session = fake_session([FakeResponse(200, json_body={"id": "pbd1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "airtable.get_interface",
            {"base_id": "appA", "page_bundle_id": "pbd1", "include": ["collaborators"]},
            _credentials(),
        )
        assert _url(session) == f"{API_BASE}/meta/bases/appA/interfaces/pbd1"
        assert _query_params(session) == [("include[]", "collaborators")]

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("airtable.get_base", {"base_id": "appA"}),
            ("airtable.get_interface", {"base_id": "appA", "page_bundle_id": "pbd1"}),
            ("airtable.get_workspace", {"workspace_id": "wspA"}),
        ],
    )
    def test_invite_links_not_requestable(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                capability, {**params, "include": ["inviteLinks"]}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_block_installations_wraps_array(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "bli1", "state": "enabled"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.list_block_installations", {"base_id": "appA"}, _credentials()
        )
        assert _url(session) == f"{API_BASE}/meta/bases/appA/blockInstallations"
        assert result == {"block_installations": [{"id": "bli1", "state": "enabled"}]}

    def test_get_workspace(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "wspA", "baseIds": ["appA"]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.get_workspace",
            {"workspace_id": "wspA", "include": ["collaborators"]},
            _credentials(),
        )
        assert _url(session) == f"{API_BASE}/meta/workspaces/wspA"
        assert _query_params(session) == [("include[]", "collaborators")]
        assert result["baseIds"] == ["appA"]


class TestWebhookPayloads:
    def test_list_webhook_payloads(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "payloads": [{"baseTransactionNumber": 4}],
                        "cursor": 5,
                        "mightHaveMore": True,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.list_webhook_payloads",
            {"base_id": "appA", "webhook_id": "ach1", "cursor": 4, "limit": 500},
            _credentials(),
        )
        assert _method(session) == "GET"
        assert _url(session) == f"{API_BASE}/bases/appA/webhooks/ach1/payloads"
        assert _query_params(session) == {"cursor": "4", "limit": "50"}
        assert result == {
            "payloads": [{"baseTransactionNumber": 4}],
            "cursor": 5,
            "mightHaveMore": True,
        }

    def test_enable_webhook_notifications(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "airtable.enable_webhook_notifications",
            {"base_id": "appA", "webhook_id": "ach1", "enable": False},
            _credentials(),
        )
        assert _method(session) == "POST"
        assert _url(session) == (
            f"{API_BASE}/bases/appA/webhooks/ach1/enableNotifications"
        )
        assert _body(session) == {"enable": False}
        assert result == {"webhook_id": "ach1", "enabled": False}

    def test_enable_webhook_notifications_requires_bool(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "airtable.enable_webhook_notifications",
                {"base_id": "appA", "webhook_id": "ach1", "enable": "yes"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verify_probes_whoami_once(self):
        session = fake_session([FakeResponse(200, json_body={"id": "usrABC"})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "airtable.get_current_user"
        assert session.request.call_count == 1
        assert _method(session) == "GET"
        assert _last_call(session).args[1] == f"{API_BASE}/meta/whoami"

    def test_verify_401_does_not_fall_back(self):
        session = fake_session([FakeResponse(401), FakeResponse(200)])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "airtable.get_current_user"
        )
        assert not cap.get("destructive")


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as e:
                assert "unknown capability" not in str(e)

    def test_destructive_flags(self):
        from capabilities import CAPABILITIES

        destructive = {c["capability_id"] for c in CAPABILITIES if c.get("destructive")}
        assert destructive == {
            "airtable.replace_records",
            "airtable.delete_records",
            "airtable.delete_webhook",
            "airtable.replace_record",
            "airtable.delete_record",
            "airtable.sync_csv",
            "airtable.delete_record_comment",
        }

    def test_field_type_enum_is_writable_types(self):
        from capabilities import _FIELD_TYPE_ENUM

        assert "multipleLookupValues" not in _FIELD_TYPE_ENUM
        assert "lookup" not in _FIELD_TYPE_ENUM
        assert "formula" not in _FIELD_TYPE_ENUM
        assert {"singleCollaborator", "multipleCollaborators"} <= set(_FIELD_TYPE_ENUM)

    def test_webhook_id_binds_to_list_webhooks(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            prop = cap["parameter_schema"]["properties"].get("webhook_id")
            if prop is not None:
                assert prop["x-enum-from"] == "airtable.list_webhooks"
