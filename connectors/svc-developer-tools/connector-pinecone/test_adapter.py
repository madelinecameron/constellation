"""Tests for the Pinecone adapter."""

import json

import pytest
from clawband_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import (
    API_VERSION,
    ASSISTANT_CONTROL_BASE,
    CONTROL_BASE,
    EVALUATION_BASES,
    LATEST_API_VERSION,
    PineconeAdapter,
)


_HOST = "test-abc.svc.us-east1.pinecone.io"


def _adapter_with(session) -> PineconeAdapter:
    adapter = PineconeAdapter()
    bound = session
    adapter._http_factory = lambda base_url=CONTROL_BASE, session=None: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"api_key": "pcsk_test_value"}


def _describe_response(host: str = _HOST) -> FakeResponse:
    return FakeResponse(
        200,
        json_body={"name": "test", "host": host, "metric": "cosine", "dimension": 4},
    )


def _request_kwargs(session, call_index: int = -1) -> dict:
    return session.request.call_args_list[call_index].kwargs


def _request_args(session, call_index: int = -1):
    return session.request.call_args_list[call_index].args


# ---- request plumbing ------------------------------------------------------


class TestPlumbing:
    def test_includes_api_key_header(self):
        session = fake_session([FakeResponse(200, json_body={"indexes": []})])
        adapter = _adapter_with(session)
        adapter.execute("pinecone.list_indexes", {}, _credentials())
        headers = _request_kwargs(session)["headers"]
        assert headers["Api-Key"] == "pcsk_test_value"
        assert "X-Pinecone-API-Version" in headers
        # Auth must NOT be Bearer.
        assert "Authorization" not in headers

    def test_missing_api_key_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pinecone.list_indexes", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability_raises(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pinecone.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_non_json_response_maps_upstream(self):
        session = fake_session([FakeResponse(200, text="<html/>")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pinecone.list_indexes", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR

    def test_access_token_credentials_accepted(self):
        session = fake_session([FakeResponse(200, json_body={"indexes": []})])
        adapter = _adapter_with(session)
        adapter.execute("pinecone.list_indexes", {}, {"access_token": "pcsk_alt"})
        headers = _request_kwargs(session)["headers"]
        assert headers["Api-Key"] == "pcsk_alt"


# ---- indexes (control plane) ----------------------------------------------


class TestIndexes:
    def test_list_indexes_shape(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"indexes": [{"name": "foo", "host": "h.example"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("pinecone.list_indexes", {}, _credentials())
        assert out["indexes"][0]["name"] == "foo"
        method, url = _request_args(session)[:2]
        assert method == "GET"
        assert url == f"{CONTROL_BASE}/indexes"

    def test_list_indexes_empty_payload_returns_empty_list(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.execute("pinecone.list_indexes", {}, _credentials())
        assert out == {"indexes": []}

    def test_describe_index_requires_name(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pinecone.describe_index", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_describe_index_happy_path(self):
        session = fake_session([_describe_response()])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.describe_index", {"index_name": "test"}, _credentials()
        )
        assert out["host"] == _HOST
        method, url = _request_args(session)[:2]
        assert method == "GET"
        assert url.endswith("/indexes/test")

    def test_create_index_requires_name_and_spec(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pinecone.create_index", {"name": "x"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_index_happy_path(self):
        session = fake_session(
            [
                FakeResponse(
                    201, json_body={"name": "test", "status": {"state": "Initializing"}}
                )
            ]
        )
        adapter = _adapter_with(session)
        body = {
            "name": "test",
            "dimension": 1536,
            "metric": "cosine",
            "spec": {"serverless": {"cloud": "aws", "region": "us-east-1"}},
        }
        out = adapter.execute("pinecone.create_index", body, _credentials())
        assert out["name"] == "test"
        sent = _request_kwargs(session)["json"]
        assert sent["name"] == "test"
        assert sent["dimension"] == 1536
        assert sent["spec"]["serverless"]["cloud"] == "aws"

    def test_create_index_for_model_requires_fields(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.create_index_for_model",
                {"name": "x", "cloud": "aws", "region": "us-east-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_index_for_model_happy_path(self):
        session = fake_session([FakeResponse(201, json_body={"name": "rag"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.create_index_for_model",
            {
                "name": "rag",
                "cloud": "aws",
                "region": "us-east-1",
                "embed": {
                    "model": "multilingual-e5-large",
                    "field_map": {"text": "chunk_text"},
                },
            },
            _credentials(),
        )
        assert out["name"] == "rag"
        method, url = _request_args(session)[:2]
        assert method == "POST"
        assert url.endswith("/indexes/create-for-model")

    def test_configure_index_requires_name(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.configure_index",
                {"deletion_protection": "disabled"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_configure_index_happy_path(self):
        session = fake_session([FakeResponse(200, json_body={"name": "test"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.configure_index",
            {"index_name": "test", "deletion_protection": "enabled"},
            _credentials(),
        )
        method, url = _request_args(session)[:2]
        assert method == "PATCH"
        assert url.endswith("/indexes/test")
        sent = _request_kwargs(session)["json"]
        assert sent == {"deletion_protection": "enabled"}

    def test_delete_index_happy_path(self):
        session = fake_session([FakeResponse(202, json_body=None, content=b"")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.delete_index",
            {"index_name": "test"},
            _credentials(),
        )
        assert out == {"deleted": "test"}
        method, url = _request_args(session)[:2]
        assert method == "DELETE"
        assert url.endswith("/indexes/test")


# ---- collections ----------------------------------------------------------


class TestCollections:
    def test_list_collections(self):
        session = fake_session(
            [FakeResponse(200, json_body={"collections": [{"name": "snap"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("pinecone.list_collections", {}, _credentials())
        assert out["collections"][0]["name"] == "snap"

    def test_create_collection_requires_fields(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.create_collection", {"name": "snap"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_collection_happy_path(self):
        session = fake_session([FakeResponse(201, json_body={"name": "snap"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.create_collection",
            {"name": "snap", "source": "idx"},
            _credentials(),
        )
        sent = _request_kwargs(session)["json"]
        assert sent == {"name": "snap", "source": "idx"}

    def test_delete_collection_happy_path(self):
        session = fake_session([FakeResponse(202, json_body=None, content=b"")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.delete_collection",
            {"collection_name": "snap"},
            _credentials(),
        )
        assert out == {"deleted": "snap"}


# ---- data plane: host resolution -------------------------------------------


class TestHostResolution:
    def test_data_call_resolves_host_via_describe(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(200, json_body={"totalVectorCount": 5}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.describe_index_stats",
            {"index_name": "test"},
            _credentials(),
        )
        assert out["totalVectorCount"] == 5
        assert len(session.request.call_args_list) == 2
        second_url = _request_args(session, call_index=1)[1]
        assert _HOST in second_url

    def test_index_host_starting_with_http_gets_https_scheme(self):
        host = "http-logs-abc123.svc.aped-4627-b74a.pinecone.io"
        session = fake_session(
            [
                _describe_response(host),
                FakeResponse(200, json_body={"totalVectorCount": 5}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.describe_index_stats",
            {"index_name": "http-logs"},
            _credentials(),
        )
        assert _request_args(session, call_index=1)[1].startswith(f"https://{host}/")

    def test_missing_host_in_describe_raises_upstream(self):
        session = fake_session([FakeResponse(200, json_body={"name": "test"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.describe_index_stats",
                {"index_name": "test"},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR

    @pytest.mark.parametrize(
        "host", ["evil.example.com", "https://evil.example.com", "169.254.169.254"]
    )
    def test_rejects_non_pinecone_index_host(self, host):
        session = fake_session([_describe_response(host)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.describe_index_stats",
                {"index_name": "test"},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert len(session.request.call_args_list) == 1


# ---- data plane: vectors --------------------------------------------------


class TestVectors:
    def test_upsert_vectors_requires_fields(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.upsert_vectors",
                {"index_name": "test"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_upsert_vectors_happy_path(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(200, json_body={"upsertedCount": 2}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.upsert_vectors",
            {
                "index_name": "test",
                "namespace": "ns1",
                "vectors": [
                    {"id": "a", "values": [0.1, 0.2]},
                    {"id": "b", "values": [0.3, 0.4]},
                ],
            },
            _credentials(),
        )
        assert out["upsertedCount"] == 2
        body = _request_kwargs(session, call_index=1)["json"]
        assert body["namespace"] == "ns1"
        assert len(body["vectors"]) == 2

    def test_query_vectors_camelcases_fields(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(200, json_body={"matches": []}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.query_vectors",
            {
                "index_name": "test",
                "top_k": 3,
                "vector": [0.1, 0.2],
                "include_metadata": True,
                "include_values": False,
                "sparse_vector": {"indices": [0], "values": [1.0]},
            },
            _credentials(),
        )
        body = _request_kwargs(session, call_index=1)["json"]
        assert body["topK"] == 3
        assert body["includeMetadata"] is True
        assert body["includeValues"] is False
        assert body["sparseVector"] == {"indices": [0], "values": [1.0]}
        assert "top_k" not in body and "include_metadata" not in body

    def test_query_vectors_requires_top_k(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.query_vectors",
                {"index_name": "test"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_fetch_vectors_uses_get_with_ids_query(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(200, json_body={"vectors": {"a": {"id": "a"}}}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.fetch_vectors",
            {"index_name": "test", "ids": ["a", "b"], "namespace": "ns1"},
            _credentials(),
        )
        assert "a" in out["vectors"]
        method, url = _request_args(session, call_index=1)[:2]
        assert method == "GET"
        assert "/vectors/fetch" in url
        params = _request_kwargs(session, call_index=1)["params"]
        assert ("ids", "a") in params and ("ids", "b") in params
        assert ("namespace", "ns1") in params

    def test_update_vector_camelcases_fields(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(200, json_body={}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.update_vector",
            {
                "index_name": "test",
                "id": "a",
                "values": [0.1],
                "sparse_values": {"indices": [0], "values": [1.0]},
                "set_metadata": {"x": 1},
            },
            _credentials(),
        )
        body = _request_kwargs(session, call_index=1)["json"]
        assert body["sparseValues"] == {"indices": [0], "values": [1.0]}
        assert body["setMetadata"] == {"x": 1}
        assert "sparse_values" not in body and "set_metadata" not in body

    def test_delete_vectors_requires_one_selector(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.delete_vectors",
                {"index_name": "test"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_vectors_with_ids(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(200, json_body={}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.delete_vectors",
            {"index_name": "test", "ids": ["a"], "namespace": "ns1"},
            _credentials(),
        )
        body = _request_kwargs(session, call_index=1)["json"]
        assert body["ids"] == ["a"]
        assert body["namespace"] == "ns1"

    def test_delete_vectors_delete_all_camelcases(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(200, json_body={}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.delete_vectors",
            {"index_name": "test", "delete_all": True, "namespace": "ns1"},
            _credentials(),
        )
        body = _request_kwargs(session, call_index=1)["json"]
        assert body["deleteAll"] is True
        assert "delete_all" not in body

    def test_list_vector_ids_camelcases_pagination(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(200, json_body={"vectors": [{"id": "a"}]}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.list_vector_ids",
            {
                "index_name": "test",
                "prefix": "doc#",
                "limit": 10,
                "pagination_token": "tok",
            },
            _credentials(),
        )
        params = _request_kwargs(session, call_index=1)["params"]
        assert params["paginationToken"] == "tok"
        assert params["prefix"] == "doc#"
        assert "pagination_token" not in params


# ---- data plane: records --------------------------------------------------


class TestRecords:
    def test_upsert_records_uses_ndjson(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(200, json_body={"upsertedCount": 2}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.upsert_records",
            {
                "index_name": "test",
                "namespace": "ns1",
                "records": [
                    {"_id": "1", "chunk_text": "alpha"},
                    {"_id": "2", "chunk_text": "beta"},
                ],
            },
            _credentials(),
        )
        kwargs = _request_kwargs(session, call_index=1)
        assert kwargs["headers"]["Content-Type"] == "application/x-ndjson"
        body = kwargs["data"]
        lines = body.split("\n")
        assert len(lines) == 2
        assert json.loads(lines[0])["_id"] == "1"
        url = _request_args(session, call_index=1)[1]
        assert "/records/namespaces/ns1/upsert" in url

    def test_upsert_records_default_namespace(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(200, json_body={"upsertedCount": 1}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.upsert_records",
            {"index_name": "test", "records": [{"_id": "1"}]},
            _credentials(),
        )
        url = _request_args(session, call_index=1)[1]
        assert "/records/namespaces/__default__/upsert" in url

    def test_search_records_default_namespace(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(200, json_body={"result": {"hits": []}}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.search_records",
            {
                "index_name": "test",
                "query": {"inputs": {"text": "hello"}, "top_k": 5},
            },
            _credentials(),
        )
        url = _request_args(session, call_index=1)[1]
        assert "/records/namespaces/__default__/search" in url


# ---- namespaces -----------------------------------------------------------


class TestNamespaces:
    def test_list_namespaces_camelcases_pagination(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(200, json_body={"namespaces": [{"name": "ns1"}]}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_namespaces",
            {"index_name": "test", "pagination_token": "tok", "limit": 5},
            _credentials(),
        )
        assert out["namespaces"][0]["name"] == "ns1"
        params = _request_kwargs(session, call_index=1)["params"]
        assert params["paginationToken"] == "tok"
        assert "pagination_token" not in params

    def test_delete_namespace_happy_path(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(202, json_body=None, content=b""),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.delete_namespace",
            {"index_name": "test", "namespace": "ns1"},
            _credentials(),
        )
        assert out == {"deleted": "ns1"}
        method, url = _request_args(session, call_index=1)[:2]
        assert method == "DELETE"
        assert url.endswith("/namespaces/ns1")


# ---- inference ------------------------------------------------------------


class TestInference:
    def test_embed_requires_fields(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.embed", {"model": "multilingual-e5-large"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_embed_happy_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"values": [0.1]}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.embed",
            {
                "model": "multilingual-e5-large",
                "inputs": [{"text": "hello"}],
                "parameters": {"input_type": "passage"},
            },
            _credentials(),
        )
        assert out["data"][0]["values"] == [0.1]
        method, url = _request_args(session)[:2]
        assert method == "POST"
        assert url == f"{CONTROL_BASE}/embed"

    def test_rerank_requires_fields(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.rerank",
                {"model": "bge-reranker-v2-m3", "query": "hi"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_rerank_happy_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"index": 0, "score": 0.9}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.rerank",
            {
                "model": "bge-reranker-v2-m3",
                "query": "hi",
                "documents": [{"text": "a"}, {"text": "b"}],
                "top_n": 1,
            },
            _credentials(),
        )
        assert out["data"][0]["score"] == 0.9


# ---- backups and restore --------------------------------------------------

_ASSISTANT_HOST = "https://prod-1-data.ke.pinecone.io"


def _assistant_response(host: str = _ASSISTANT_HOST) -> FakeResponse:
    return FakeResponse(
        200, json_body={"name": "helper", "status": "Ready", "host": host}
    )


def _call(session, call_index: int = -1):
    method, url = _request_args(session, call_index)[:2]
    return method, url, _request_kwargs(session, call_index)


class TestDescribeCollection:
    def test_describe_collection(self):
        session = fake_session([FakeResponse(200, json_body={"name": "snap"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.describe_collection",
            {"collection_name": "snap"},
            _credentials(),
        )
        assert out["name"] == "snap"
        method, url, kwargs = _call(session)
        assert method == "GET"
        assert url == f"{CONTROL_BASE}/collections/snap"
        assert kwargs["headers"]["X-Pinecone-API-Version"] == LATEST_API_VERSION

    def test_path_segments_are_escaped(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.describe_collection",
            {"collection_name": "a/../b"},
            _credentials(),
        )
        url = _request_args(session)[1]
        assert url == f"{CONTROL_BASE}/collections/a%2F..%2Fb"

    def test_dot_segment_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.describe_collection",
                {"collection_name": ".."},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestBackups:
    def test_list_backups_shapes_and_paginates(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"backup_id": "b1"}],
                        "pagination": {"next": "tok2"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_backups",
            {"limit": 5, "pagination_token": "tok"},
            _credentials(),
        )
        assert out == {"data": [{"backup_id": "b1"}], "pagination": {"next": "tok2"}}
        method, url, kwargs = _call(session)
        assert method == "GET"
        assert url == f"{CONTROL_BASE}/backups"
        assert kwargs["params"] == {"limit": 5, "paginationToken": "tok"}

    def test_list_index_backups_include_deleted(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_index_backups",
            {"index_name": "test", "include_deleted": True},
            _credentials(),
        )
        assert out == {"data": [], "pagination": None}
        _, url, kwargs = _call(session)
        assert url == f"{CONTROL_BASE}/indexes/test/backups"
        assert kwargs["params"] == {"include_deleted": "true"}

    def test_create_backup(self):
        session = fake_session(
            [FakeResponse(201, json_body={"backup_id": "b1", "status": "Pending"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.create_backup",
            {"index_name": "test", "name": "nightly", "description": "d"},
            _credentials(),
        )
        assert out["backup_id"] == "b1"
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{CONTROL_BASE}/indexes/test/backups"
        assert kwargs["json"] == {"name": "nightly", "description": "d"}

    def test_describe_backup(self):
        session = fake_session([FakeResponse(200, json_body={"backup_id": "b1"})])
        adapter = _adapter_with(session)
        adapter.execute("pinecone.describe_backup", {"backup_id": "b1"}, _credentials())
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"{CONTROL_BASE}/backups/b1"

    def test_delete_backup(self):
        session = fake_session([FakeResponse(202, json_body=None, content=b"")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.delete_backup", {"backup_id": "b1"}, _credentials()
        )
        assert out == {"deleted": "b1"}
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url == f"{CONTROL_BASE}/backups/b1"

    def test_create_index_from_backup(self):
        session = fake_session(
            [FakeResponse(202, json_body={"restore_job_id": "r1", "index_id": "i1"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.create_index_from_backup",
            {"backup_id": "b1", "name": "restored", "deletion_protection": "enabled"},
            _credentials(),
        )
        assert out["restore_job_id"] == "r1"
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{CONTROL_BASE}/backups/b1/create-index"
        assert kwargs["json"] == {"name": "restored", "deletion_protection": "enabled"}

    def test_create_index_from_backup_requires_name(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.create_index_from_backup",
                {"backup_id": "b1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_restore_jobs(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"restore_job_id": "r1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("pinecone.list_restore_jobs", {}, _credentials())
        assert out["data"][0]["restore_job_id"] == "r1"
        assert _request_args(session)[1] == f"{CONTROL_BASE}/restore-jobs"

    def test_describe_restore_job(self):
        session = fake_session(
            [FakeResponse(200, json_body={"restore_job_id": "r1", "status": "Done"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.describe_restore_job", {"job_id": "r1"}, _credentials()
        )
        assert out["status"] == "Done"
        assert _request_args(session)[1] == f"{CONTROL_BASE}/restore-jobs/r1"


class TestBackupSchedules:
    def test_list_backup_schedules(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"schedule_id": "s1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_backup_schedules", {"index_name": "test"}, _credentials()
        )
        assert out["data"][0]["schedule_id"] == "s1"
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"{CONTROL_BASE}/indexes/test/backup-schedules"

    def test_create_backup_schedule_builds_nested_body(self):
        session = fake_session([FakeResponse(200, json_body={"schedule_id": "s1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.create_backup_schedule",
            {
                "index_name": "test",
                "name": "nightly",
                "frequency": "daily",
                "expire_after_days": 30,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{CONTROL_BASE}/indexes/test/backup-schedules"
        assert kwargs["json"] == {
            "name": "nightly",
            "schedule": {"type": "time-based", "frequency": "daily"},
            "retention": {"expire_after_days": 30},
        }

    def test_describe_backup_schedule(self):
        session = fake_session([FakeResponse(200, json_body={"schedule_id": "s1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.describe_backup_schedule", {"schedule_id": "s1"}, _credentials()
        )
        assert _request_args(session)[1] == f"{CONTROL_BASE}/backup-schedules/s1"

    def test_update_backup_schedule(self):
        session = fake_session([FakeResponse(200, json_body={"enabled": False})])
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.update_backup_schedule",
            {"schedule_id": "s1", "enabled": False, "expire_after_days": 7},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "PATCH"
        assert url == f"{CONTROL_BASE}/backup-schedules/s1"
        assert kwargs["json"] == {
            "enabled": False,
            "retention": {"expire_after_days": 7},
        }

    def test_update_backup_schedule_requires_a_change(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.update_backup_schedule",
                {"schedule_id": "s1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_backup_schedule(self):
        session = fake_session([FakeResponse(204, json_body=None, content=b"")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.delete_backup_schedule", {"schedule_id": "s1"}, _credentials()
        )
        assert out == {"deleted": "s1"}
        assert _request_args(session)[0] == "DELETE"

    def test_list_backup_schedule_history(self):
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "h"}]})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_backup_schedule_history",
            {"schedule_id": "s1", "pagination_token": "t"},
            _credentials(),
        )
        assert out["data"] == [{"id": "h"}]
        _, url, kwargs = _call(session)
        assert url == f"{CONTROL_BASE}/backup-schedules/s1/history"
        assert kwargs["params"] == {"paginationToken": "t"}


# ---- data plane: metadata fetch, namespaces, aliases -----------------------


class TestNamespacesExtended:
    def test_fetch_vectors_by_metadata(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(200, json_body={"vectors": {"a": {"id": "a"}}}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.fetch_vectors_by_metadata",
            {
                "index_name": "test",
                "namespace": "ns1",
                "filter": {"genre": {"$eq": "drama"}},
                "pagination_token": "tok",
            },
            _credentials(),
        )
        assert "a" in out["vectors"]
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"https://{_HOST}/vectors/fetch_by_metadata"
        assert kwargs["json"] == {
            "namespace": "ns1",
            "filter": {"genre": {"$eq": "drama"}},
            "paginationToken": "tok",
        }
        assert kwargs["headers"]["X-Pinecone-API-Version"] == LATEST_API_VERSION

    def test_fetch_vectors_by_metadata_requires_filter(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.fetch_vectors_by_metadata",
                {"index_name": "test"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_namespace(self):
        session = fake_session(
            [_describe_response(), FakeResponse(200, json_body={"name": "ns2"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.create_namespace",
            {"index_name": "test", "name": "ns2"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"https://{_HOST}/namespaces"
        assert kwargs["json"] == {"name": "ns2"}

    def test_describe_namespace(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(200, json_body={"name": "ns1", "record_count": "5"}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.describe_namespace",
            {"index_name": "test", "namespace": "ns1"},
            _credentials(),
        )
        assert out["record_count"] == "5"
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"https://{_HOST}/namespaces/ns1"

    def test_list_namespace_aliases(self):
        session = fake_session(
            [
                _describe_response(),
                FakeResponse(
                    200,
                    json_body={
                        "namespace_aliases": [{"name": "live"}],
                        "total_count": 1,
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_namespace_aliases",
            {"index_name": "test", "target_namespace": "ns1", "limit": 10},
            _credentials(),
        )
        assert out == {
            "namespace_aliases": [{"name": "live"}],
            "pagination": None,
            "total_count": 1,
        }
        _, url, kwargs = _call(session)
        assert url == f"https://{_HOST}/namespace-aliases"
        assert kwargs["params"] == {"limit": 10, "target_namespace": "ns1"}

    def test_create_namespace_alias(self):
        session = fake_session(
            [_describe_response(), FakeResponse(200, json_body={"name": "live"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.create_namespace_alias",
            {"index_name": "test", "name": "live", "target_namespace": "ns1"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"https://{_HOST}/namespace-aliases"
        assert kwargs["json"] == {"name": "live", "target_namespace": "ns1"}

    def test_describe_namespace_alias(self):
        session = fake_session(
            [_describe_response(), FakeResponse(200, json_body={"name": "live"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.describe_namespace_alias",
            {"index_name": "test", "alias_name": "live"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"https://{_HOST}/namespace-aliases/live"

    def test_repoint_namespace_alias(self):
        session = fake_session(
            [_describe_response(), FakeResponse(200, json_body={"name": "live"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.repoint_namespace_alias",
            {"index_name": "test", "alias_name": "live", "target_namespace": "ns2"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "PATCH"
        assert url == f"https://{_HOST}/namespace-aliases/live"
        assert kwargs["json"] == {"target_namespace": "ns2"}

    def test_delete_namespace_alias(self):
        session = fake_session([_describe_response(), FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.delete_namespace_alias",
            {"index_name": "test", "alias_name": "live"},
            _credentials(),
        )
        assert out == {"deleted": "live"}
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url == f"https://{_HOST}/namespace-aliases/live"


# ---- data plane: documents -------------------------------------------------


class TestDocuments:
    def _run(self, capability, params, body=None):
        session = fake_session(
            [_describe_response(), FakeResponse(200, json_body=body or {"ok": 1})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            capability, {"index_name": "test", **params}, _credentials()
        )
        return out, _call(session)

    def test_upsert_documents(self):
        out, (method, url, kwargs) = self._run(
            "pinecone.upsert_documents",
            {"namespace": "ns1", "documents": [{"_id": "d1", "body": "hi"}]},
            body={"upserted_count": 1},
        )
        assert out == {"upserted_count": 1}
        assert method == "POST"
        assert url == f"https://{_HOST}/namespaces/ns1/documents/upsert"
        assert kwargs["json"] == {"documents": [{"_id": "d1", "body": "hi"}]}

    def test_search_documents_default_namespace(self):
        _, (_, url, kwargs) = self._run(
            "pinecone.search_documents",
            {
                "score_by": [{"type": "text", "field": "body", "query": "hi"}],
                "top_k": 3,
                "include_fields": ["body"],
            },
        )
        assert url == f"https://{_HOST}/namespaces/__default__/documents/search"
        assert kwargs["json"]["top_k"] == 3
        assert kwargs["json"]["include_fields"] == ["body"]

    def test_fetch_documents_by_ids(self):
        _, (_, url, kwargs) = self._run(
            "pinecone.fetch_documents", {"ids": ["d1", "d2"]}
        )
        assert url.endswith("/documents/fetch")
        assert kwargs["json"] == {"ids": ["d1", "d2"]}

    def test_fetch_documents_requires_selector(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.fetch_documents", {"index_name": "test"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_documents_by_filter(self):
        _, (_, url, kwargs) = self._run(
            "pinecone.update_documents",
            {"filter": {"genre": {"$eq": "x"}}, "set_fields": {"reviewed": True}},
        )
        assert url.endswith("/documents/update")
        assert kwargs["json"] == {
            "filter": {"genre": {"$eq": "x"}},
            "set_fields": {"reviewed": True},
        }

    @pytest.mark.parametrize(
        "params",
        [
            {},
            {"documents": [{"_id": "d1"}], "filter": {"x": 1}, "set_fields": {"a": 1}},
            {"filter": {"x": 1}},
            {"filter": {"x": 1}, "set_fields": {}, "remove_fields": []},
        ],
    )
    def test_update_documents_rejects_bad_selector(self, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.update_documents",
                {"index_name": "test", **params},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_delete_documents_delete_all(self):
        _, (_, url, kwargs) = self._run(
            "pinecone.delete_documents", {"delete_all": True}
        )
        assert url.endswith("/documents/delete")
        assert kwargs["json"] == {"delete_all": True}

    def test_delete_documents_requires_selector(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.delete_documents", {"index_name": "test"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_documents(self):
        _, (_, url, kwargs) = self._run(
            "pinecone.list_documents",
            {"prefix": "doc#", "limit": 10, "pagination_token": "t"},
        )
        assert url.endswith("/documents/list")
        assert kwargs["json"] == {
            "prefix": "doc#",
            "limit": 10,
            "pagination_token": "t",
        }


# ---- data plane: bulk imports ---------------------------------------------


class TestImports:
    def test_start_import_camelcases_body(self):
        session = fake_session(
            [_describe_response(), FakeResponse(200, json_body={"id": "101"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.start_import",
            {
                "index_name": "test",
                "uri": "s3://bucket/path/",
                "integration_id": "int1",
                "error_mode": "abort",
            },
            _credentials(),
        )
        assert out["id"] == "101"
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"https://{_HOST}/bulk/imports"
        assert kwargs["json"] == {
            "uri": "s3://bucket/path/",
            "integrationId": "int1",
            "errorMode": {"onError": "abort"},
        }

    def test_list_imports(self):
        session = fake_session(
            [_describe_response(), FakeResponse(200, json_body={"data": [{"id": "1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_imports",
            {"index_name": "test", "pagination_token": "t"},
            _credentials(),
        )
        assert out["data"] == [{"id": "1"}]
        _, url, kwargs = _call(session)
        assert url == f"https://{_HOST}/bulk/imports"
        assert kwargs["params"] == {"paginationToken": "t"}

    def test_describe_import(self):
        session = fake_session(
            [_describe_response(), FakeResponse(200, json_body={"id": "1"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.describe_import",
            {"index_name": "test", "import_id": "1"},
            _credentials(),
        )
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"https://{_HOST}/bulk/imports/1"

    def test_cancel_import(self):
        session = fake_session([_describe_response(), FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.cancel_import",
            {"index_name": "test", "import_id": "1"},
            _credentials(),
        )
        assert out == {"cancelled": "1"}
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url == f"https://{_HOST}/bulk/imports/1"


# ---- inference: models ----------------------------------------------------


class TestModels:
    def test_list_models_with_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body={"models": [{"model": "m1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_models",
            {"type": "embed", "vector_type": "dense"},
            _credentials(),
        )
        assert out == {"models": [{"model": "m1"}]}
        method, url, kwargs = _call(session)
        assert method == "GET"
        assert url == f"{CONTROL_BASE}/models"
        assert kwargs["params"] == {"type": "embed", "vector_type": "dense"}

    def test_describe_model(self):
        session = fake_session([FakeResponse(200, json_body={"model": "m1"})])
        adapter = _adapter_with(session)
        adapter.execute("pinecone.describe_model", {"model_name": "m1"}, _credentials())
        assert _request_args(session)[1] == f"{CONTROL_BASE}/models/m1"


# ---- assistants -----------------------------------------------------------


class TestAssistantsControl:
    def test_list_assistants(self):
        session = fake_session(
            [FakeResponse(200, json_body={"assistants": [{"name": "helper"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_assistants",
            {"limit": 5, "pagination_token": "tok"},
            _credentials(),
        )
        assert out == {"assistants": [{"name": "helper"}], "pagination": None}
        method, url, kwargs = _call(session)
        assert method == "GET"
        assert url == f"{ASSISTANT_CONTROL_BASE}/assistants"
        assert kwargs["params"] == {"limit": 5, "pagination_token": "tok"}

    def test_create_assistant(self):
        session = fake_session([FakeResponse(200, json_body={"name": "helper"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.create_assistant",
            {"name": "helper", "instructions": "be brief", "region": "eu"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{ASSISTANT_CONTROL_BASE}/assistants"
        assert kwargs["json"] == {
            "name": "helper",
            "instructions": "be brief",
            "region": "eu",
        }

    def test_describe_assistant(self):
        session = fake_session([_assistant_response()])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.describe_assistant", {"assistant_name": "helper"}, _credentials()
        )
        assert out["host"] == _ASSISTANT_HOST
        assert (
            _request_args(session)[1] == f"{ASSISTANT_CONTROL_BASE}/assistants/helper"
        )

    def test_update_assistant(self):
        session = fake_session([FakeResponse(200, json_body={"name": "helper"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.update_assistant",
            {"assistant_name": "helper", "metadata": {"team": "ops"}},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert method == "PATCH"
        assert url == f"{ASSISTANT_CONTROL_BASE}/assistants/helper"
        assert kwargs["json"] == {"metadata": {"team": "ops"}}

    def test_update_assistant_requires_a_change(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.update_assistant",
                {"assistant_name": "helper"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_assistant(self):
        session = fake_session([FakeResponse(200, json_body=None, content=b"")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.delete_assistant", {"assistant_name": "helper"}, _credentials()
        )
        assert out == {"deleted": "helper"}
        assert _request_args(session)[0] == "DELETE"


class TestAssistantsData:
    def test_list_files_resolves_host_and_scrubs_signed_url(self):
        session = fake_session(
            [
                _assistant_response(),
                FakeResponse(
                    200,
                    json_body={
                        "files": [
                            {"id": "f1", "name": "a.pdf", "signed_url": "https://x"}
                        ]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_assistant_files",
            {"assistant_name": "helper", "filter": {"team": "ops"}},
            _credentials(),
        )
        assert out["files"] == [{"id": "f1", "name": "a.pdf"}]
        _, url, kwargs = _call(session)
        assert url == f"{_ASSISTANT_HOST}/assistant/files/helper"
        assert kwargs["params"] == {"filter": '{"team":"ops"}'}

    def test_describe_file_scrubs_signed_url(self):
        session = fake_session(
            [
                _assistant_response(),
                FakeResponse(200, json_body={"id": "f1", "signed_url": "https://x"}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.describe_assistant_file",
            {"assistant_name": "helper", "file_id": "f1"},
            _credentials(),
        )
        assert out == {"id": "f1"}
        assert (
            _request_args(session)[1] == f"{_ASSISTANT_HOST}/assistant/files/helper/f1"
        )

    def test_delete_file(self):
        session = fake_session(
            [_assistant_response(), FakeResponse(204, json_body=None, content=b"")]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.delete_assistant_file",
            {"assistant_name": "helper", "file_id": "f1"},
            _credentials(),
        )
        assert out == {"deleted": "f1"}
        method, url, _ = _call(session)
        assert method == "DELETE"
        assert url == f"{_ASSISTANT_HOST}/assistant/files/helper/f1"

    def test_delete_file_returns_operation(self):
        operation = {"id": "op1", "operation_type": "delete", "status": "Processing"}
        session = fake_session(
            [_assistant_response(), FakeResponse(202, json_body=operation)]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.delete_assistant_file",
            {"assistant_name": "helper", "file_id": "f1"},
            _credentials(),
        )
        assert out == operation

    def test_upload_file_sends_multipart(self):
        operation = {"id": "op1", "operation_type": "upload", "file_id": "f9"}
        session = fake_session(
            [_assistant_response(), FakeResponse(202, json_body=operation)]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.upload_assistant_file",
            {
                "assistant_name": "helper",
                "file_name": "notes.md",
                "content": "# Notes",
                "metadata": {"team": "ops"},
                "multimodal": False,
            },
            _credentials(),
        )
        assert out == operation
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{_ASSISTANT_HOST}/assistant/files/helper")
        assert kwargs["params"] == {"multimodal": "false"}
        assert kwargs["files"] == {
            "file": ("notes.md", b"# Notes"),
            "metadata": (None, '{"team": "ops"}'),
        }
        assert "json" not in kwargs
        assert "Content-Type" not in kwargs["headers"]
        assert kwargs["headers"]["X-Pinecone-API-Version"] == LATEST_API_VERSION

    def test_upsert_file_decodes_base64(self):
        session = fake_session(
            [_assistant_response(), FakeResponse(202, json_body={"id": "op2"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.upsert_assistant_file",
            {
                "assistant_name": "helper",
                "file_id": "doc-1",
                "file_name": "a.pdf",
                "content": "JVBERi0=",
                "content_encoding": "base64",
                "multimodal": True,
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "PUT",
            f"{_ASSISTANT_HOST}/assistant/files/helper/doc-1",
        )
        assert kwargs["files"] == {"file": ("a.pdf", b"%PDF-")}
        assert kwargs["params"] == {"multimodal": "true"}

    def test_upload_file_rejects_bad_base64(self):
        session = fake_session([_assistant_response()])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.upload_assistant_file",
                {
                    "assistant_name": "helper",
                    "file_name": "a.pdf",
                    "content": "not base64!",
                    "content_encoding": "base64",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_non_pinecone_host(self):
        session = fake_session([_assistant_response("https://evil.example.com")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.list_assistant_files",
                {"assistant_name": "helper"},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert len(session.request.call_args_list) == 1

    def test_list_operations(self):
        session = fake_session(
            [
                _assistant_response(),
                FakeResponse(200, json_body={"operations": [{"id": "o1"}]}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_assistant_operations",
            {"assistant_name": "helper", "status": "Failed"},
            _credentials(),
        )
        assert out == {"operations": [{"id": "o1"}], "pagination": None}
        _, url, kwargs = _call(session)
        assert url == f"{_ASSISTANT_HOST}/assistant/operations/helper"
        assert kwargs["params"] == {"status": "Failed"}

    def test_describe_operation(self):
        session = fake_session(
            [_assistant_response(), FakeResponse(200, json_body={"id": "o1"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.describe_assistant_operation",
            {"assistant_name": "helper", "operation_id": "o1"},
            _credentials(),
        )
        url = _request_args(session)[1]
        assert url == f"{_ASSISTANT_HOST}/assistant/operations/helper/o1"

    def test_chat_forces_non_streaming(self):
        session = fake_session(
            [
                _assistant_response(),
                FakeResponse(200, json_body={"message": {"content": "hi"}}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.chat_assistant",
            {
                "assistant_name": "helper",
                "messages": [{"role": "user", "content": "hello"}],
                "model": "gpt-4.1",
                "include_highlights": True,
                "stream": True,
            },
            _credentials(),
        )
        assert out["message"]["content"] == "hi"
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{_ASSISTANT_HOST}/assistant/chat/helper"
        assert kwargs["json"] == {
            "messages": [{"role": "user", "content": "hello"}],
            "model": "gpt-4.1",
            "include_highlights": True,
            "stream": False,
        }

    def test_chat_completion(self):
        session = fake_session(
            [_assistant_response(), FakeResponse(200, json_body={"choices": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.chat_completion_assistant",
            {
                "assistant_name": "helper",
                "messages": [{"role": "user", "content": "hello"}],
                "temperature": 0.2,
            },
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{_ASSISTANT_HOST}/assistant/chat/helper/chat/completions"
        assert kwargs["json"]["temperature"] == 0.2
        assert kwargs["json"]["stream"] is False

    def test_chat_requires_messages(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.chat_assistant", {"assistant_name": "helper"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_retrieve_context(self):
        session = fake_session(
            [_assistant_response(), FakeResponse(200, json_body={"snippets": []})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.retrieve_assistant_context",
            {"assistant_name": "helper", "query": "pricing", "top_k": 4},
            _credentials(),
        )
        assert out == {"snippets": []}
        _, url, kwargs = _call(session)
        assert url == f"{_ASSISTANT_HOST}/assistant/chat/helper/context"
        assert kwargs["json"] == {"query": "pricing", "top_k": 4}

    def test_retrieve_context_requires_exactly_one_input(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.retrieve_assistant_context",
                {
                    "assistant_name": "helper",
                    "query": "a",
                    "messages": [{"role": "user", "content": "b"}],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestEvaluation:
    def test_evaluate_alignment_eu(self):
        session = fake_session(
            [FakeResponse(200, json_body={"metrics": {"correctness": 1.0}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.evaluate_alignment",
            {
                "question": "q",
                "answer": "a",
                "ground_truth_answer": "g",
                "region": "eu",
            },
            _credentials(),
        )
        assert out["metrics"]["correctness"] == 1.0
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{EVALUATION_BASES['eu']}/evaluation/metrics/alignment"
        assert kwargs["json"] == {
            "question": "q",
            "answer": "a",
            "ground_truth_answer": "g",
        }

    def test_evaluate_alignment_rejects_unknown_region(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.evaluate_alignment",
                {
                    "question": "q",
                    "answer": "a",
                    "ground_truth_answer": "g",
                    "region": "mars",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestMetrics:
    def test_discover_metrics_targets_uses_bearer(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"targets": ["https://t"], "labels": {}}])]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.discover_metrics_targets", {"project_id": "p1"}, _credentials()
        )
        assert out == {"targets": [{"targets": ["https://t"], "labels": {}}]}
        method, url, kwargs = _call(session)
        assert method == "GET"
        assert url == f"{CONTROL_BASE}/prometheus/projects/p1/metrics/discovery"
        assert kwargs["headers"]["Authorization"] == "Bearer pcsk_test_value"
        assert "Api-Key" not in kwargs["headers"]


class TestConfigureIndexEmbed:
    def test_configure_index_passes_embed(self):
        session = fake_session([FakeResponse(200, json_body={"name": "test"})])
        adapter = _adapter_with(session)
        embed = {"model": "llama-text-embed-v2", "field_map": {"text": "chunk"}}
        adapter.execute(
            "pinecone.configure_index",
            {"index_name": "test", "embed": embed},
            _credentials(),
        )
        assert _request_kwargs(session)["json"] == {"embed": embed}


class TestVectorsLatest:
    def test_update_vector_by_filter_uses_latest_version(self):
        session = fake_session(
            [_describe_response(), FakeResponse(200, json_body={"matchedRecords": 3})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.update_vector",
            {
                "index_name": "test",
                "filter": {"genre": {"$eq": "drama"}},
                "set_metadata": {"year": 2020},
                "dry_run": True,
            },
            _credentials(),
        )
        assert out == {"matchedRecords": 3}
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"https://{_HOST}/vectors/update"
        assert kwargs["json"] == {
            "filter": {"genre": {"$eq": "drama"}},
            "setMetadata": {"year": 2020},
            "dryRun": True,
        }
        assert kwargs["headers"]["X-Pinecone-API-Version"] == LATEST_API_VERSION

    def test_update_vector_by_id_keeps_pinned_version(self):
        session = fake_session([_describe_response(), FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.update_vector", {"index_name": "test", "id": "a"}, _credentials()
        )
        assert _request_kwargs(session)["headers"]["X-Pinecone-API-Version"] == (
            API_VERSION
        )

    @pytest.mark.parametrize(
        "params",
        [
            {"index_name": "test"},
            {"index_name": "test", "id": "a", "filter": {"x": 1}},
            {"index_name": "test", "filter": {"x": 1}, "values": [0.1]},
            {"index_name": "test", "id": "a", "dry_run": True},
        ],
    )
    def test_update_vector_rejects_bad_selector(self, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pinecone.update_vector", params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_list_namespaces_prefix_uses_latest_version(self):
        session = fake_session(
            [_describe_response(), FakeResponse(200, json_body={"namespaces": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.list_namespaces",
            {"index_name": "test", "prefix": "tenant-"},
            _credentials(),
        )
        kwargs = _request_kwargs(session)
        assert kwargs["params"] == {"prefix": "tenant-"}
        assert kwargs["headers"]["X-Pinecone-API-Version"] == LATEST_API_VERSION


# ---- nexus ----------------------------------------------------------------

_WORKSPACE_HOST = "prod-c01b5b5.wksp.aws-us-east-1-b921.byoc.pinecone.io"
_NEXUS = f"https://{_WORKSPACE_HOST}/api"


def _workspace_response(host: str = _WORKSPACE_HOST) -> FakeResponse:
    return FakeResponse(
        200, json_body={"name": "prod", "host": host, "status": {"ready": True}}
    )


def _nexus_session(body=None, **kw) -> object:
    return fake_session(
        [_workspace_response(), FakeResponse(200, json_body=body or {}, **kw)]
    )


class TestWorkspaces:
    def test_list_workspaces(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"workspaces": [{"name": "prod"}], "pagination": None},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_workspaces",
            {"limit": 5, "pagination_token": "t"},
            _credentials(),
        )
        assert out == {"workspaces": [{"name": "prod"}], "pagination": None}
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{CONTROL_BASE}/workspaces")
        assert kwargs["params"] == {"limit": 5, "paginationToken": "t"}
        assert kwargs["headers"]["X-Pinecone-API-Version"] == LATEST_API_VERSION

    def test_create_workspace_builds_byoc_spec(self):
        session = fake_session([FakeResponse(201, json_body={"name": "prod"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.create_workspace",
            {"name": "prod", "byoc_environment": "aws-us-east-1-b921.byoc"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{CONTROL_BASE}/workspaces")
        assert kwargs["json"] == {
            "name": "prod",
            "spec": {"byoc": {"environment": "aws-us-east-1-b921.byoc"}},
        }

    def test_describe_and_delete_workspace(self):
        session = fake_session([_workspace_response(), FakeResponse(202, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.describe_workspace", {"workspace_name": "prod"}, _credentials()
        )
        assert out["host"] == _WORKSPACE_HOST
        assert _call(session)[:2] == ("GET", f"{CONTROL_BASE}/workspaces/prod")
        out = adapter.execute(
            "pinecone.delete_workspace", {"workspace_name": "prod"}, _credentials()
        )
        assert out == {"deleted": "prod"}
        assert _call(session)[:2] == ("DELETE", f"{CONTROL_BASE}/workspaces/prod")


class TestNexusHost:
    def test_rejects_non_pinecone_workspace_host(self):
        session = fake_session([_workspace_response("evil.example.com")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.list_contexts", {"workspace_name": "prod"}, _credentials()
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_requires_workspace_name(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pinecone.list_contexts", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_uses_api_key_header_on_workspace_host(self):
        session = _nexus_session({"user": "u"})
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.get_nexus_identity", {"workspace_name": "prod"}, _credentials()
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{_NEXUS}/auth")
        assert kwargs["headers"]["Api-Key"] == "pcsk_test_value"
        assert kwargs["headers"]["X-Pinecone-API-Version"] == LATEST_API_VERSION

    @pytest.mark.parametrize("path", ["../secrets", "a//b", "a/./b", ""])
    def test_rejects_unsafe_tree_paths(self, path):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.read_source_file",
                {"workspace_name": "prod", "context": "docs", "path": path},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


_NEXUS_CASES = [
    ("get_nexus_project", {}, "GET", "/project", None, None),
    (
        "describe_nexus_connector",
        {"connector_id": "c1"},
        "GET",
        "/connectors/c1",
        None,
        None,
    ),
    (
        "start_nexus_connector_oauth",
        {"provider": "box", "return_to": "/ctx"},
        "GET",
        "/connectors/oauth/box/start",
        {"return_to": "/ctx"},
        None,
    ),
    (
        "list_nexus_connector_items",
        {"connector_id": "c1", "folder": "f9"},
        "GET",
        "/connectors/c1/items",
        {"folder": "f9"},
        None,
    ),
    (
        "update_context_connector",
        {"context": "docs", "connector_id": "c1", "enabled": False},
        "PUT",
        "/contexts/docs/connectors/c1",
        None,
        {"enabled": False},
    ),
    ("describe_context", {"context": "docs"}, "GET", "/contexts/docs", None, None),
    (
        "get_context_task_stats",
        {"context": "docs"},
        "GET",
        "/contexts/docs/tasks/stats",
        None,
        None,
    ),
    (
        "get_curation_ledger",
        {"context": "docs"},
        "GET",
        "/contexts/docs/curate",
        None,
        None,
    ),
    (
        "curate_context",
        {"context": "docs", "force": True, "batch_size": 10},
        "POST",
        "/contexts/docs/curate",
        None,
        {"force": True, "batch_size": 10},
    ),
    (
        "optimize_context",
        {"context": "docs", "max_iterations": 5, "models": ["m1"]},
        "POST",
        "/contexts/docs/optimize",
        None,
        {"max_iterations": 5, "models": ["m1"]},
    ),
    (
        "explore_context",
        {"context": "docs", "guide": "focus on APIs"},
        "POST",
        "/contexts/docs/explore",
        None,
        {"guide": "focus on APIs"},
    ),
    (
        "profile_context",
        {"context": "docs", "manifest": {"version": 1}},
        "POST",
        "/contexts/docs/profile",
        None,
        {"manifest": {"version": 1}},
    ),
    (
        "import_context_sources",
        {"context": "docs", "connector_id": "c1", "item_type": "file", "files": ["a"]},
        "POST",
        "/contexts/docs/import",
        None,
        {"connector_id": "c1", "item_type": "file", "files": ["a"]},
    ),
    (
        "list_source_files",
        {"context": "docs", "limit": 50},
        "GET",
        "/contexts/docs/source/list",
        {"limit": 50},
        None,
    ),
    (
        "list_source_files",
        {"context": "docs", "path": "guides/api docs"},
        "GET",
        "/contexts/docs/source/list/guides/api%20docs",
        {},
        None,
    ),
    (
        "get_source_stats",
        {"context": "docs"},
        "GET",
        "/contexts/docs/source/stats",
        None,
        None,
    ),
    (
        "get_source_manifest",
        {"context": "docs"},
        "GET",
        "/contexts/docs/source/manifest",
        None,
        None,
    ),
    (
        "list_knowledge_files",
        {"context": "docs", "path": "topics"},
        "GET",
        "/contexts/docs/knowledge/list/topics",
        {},
        None,
    ),
    (
        "get_knowledge_stats",
        {"context": "docs"},
        "GET",
        "/contexts/docs/knowledge/stats",
        None,
        None,
    ),
    ("describe_nexus_query", {"query_id": "q1"}, "GET", "/queries/q1", None, None),
    (
        "cancel_nexus_query",
        {"query_id": "q1"},
        "POST",
        "/queries/q1/cancel",
        None,
        None,
    ),
    (
        "get_nexus_query_trace",
        {"query_id": "q1"},
        "GET",
        "/queries/q1/trace",
        None,
        None,
    ),
    ("list_nexus_models", {}, "GET", "/models", None, None),
    (
        "describe_nexus_session",
        {"session_id": "ses_1"},
        "GET",
        "/sessions/ses_1",
        None,
        None,
    ),
    ("get_nexus_task_stats", {}, "GET", "/stats", None, None),
    ("list_manifest_templates", {}, "GET", "/manifest/templates", None, None),
    (
        "describe_nexus_task",
        {"task_id": "t1", "steps_limit": 3},
        "GET",
        "/tasks/t1",
        {"steps_limit": 3},
        None,
    ),
    (
        "list_nexus_task_files",
        {"task_id": "t1"},
        "GET",
        "/tasks/t1/files/list",
        {},
        None,
    ),
    (
        "list_nexus_task_files",
        {"task_id": "t1", "path": "out/run"},
        "GET",
        "/tasks/t1/files/list/out/run",
        {},
        None,
    ),
    (
        "get_nexus_task_file_metadata",
        {"task_id": "t1", "path": "out/a.md"},
        "GET",
        "/tasks/t1/files/metadata/out/a.md",
        None,
        None,
    ),
]


class TestNexusRequests:
    @pytest.mark.parametrize(
        "name,extra,method,path,query,body",
        _NEXUS_CASES,
        ids=[f"{c[0]}:{c[3]}" for c in _NEXUS_CASES],
    )
    def test_request_shape(self, name, extra, method, path, query, body):
        session = _nexus_session({"ok": True})
        adapter = _adapter_with(session)
        out = adapter.execute(
            f"pinecone.{name}", {"workspace_name": "prod", **extra}, _credentials()
        )
        assert out == {"ok": True}
        assert _call(session, 0)[:2] == ("GET", f"{CONTROL_BASE}/workspaces/prod")
        got_method, url, kwargs = _call(session)
        assert (got_method, url) == (method, f"{_NEXUS}{path}")
        if query is not None:
            assert kwargs["params"] == query
        if body is not None:
            assert kwargs["json"] == body


class TestNexusShaping:
    def test_list_contexts_wraps_array(self):
        session = fake_session(
            [
                _workspace_response(),
                FakeResponse(200, json_body=[{"slug": "docs", "name": "Docs"}]),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_contexts", {"workspace_name": "prod"}, _credentials()
        )
        assert out == {"contexts": [{"slug": "docs", "name": "Docs"}]}
        assert _call(session)[:2] == ("GET", f"{_NEXUS}/contexts")

    def test_list_nexus_connectors_wraps_array_and_filters_kind(self):
        session = fake_session(
            [_workspace_response(), FakeResponse(200, json_body=[{"id": "c1"}])]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_nexus_connectors",
            {"workspace_name": "prod", "kind": "work"},
            _credentials(),
        )
        assert out == {"connectors": [{"id": "c1"}]}
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{_NEXUS}/connectors")
        assert kwargs["params"] == {"kind": "work"}

    def test_list_context_connectors_wraps_array(self):
        session = fake_session(
            [
                _workspace_response(),
                FakeResponse(200, json_body=[{"id": "c1", "enabled": True}]),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_context_connectors",
            {"workspace_name": "prod", "context": "docs"},
            _credentials(),
        )
        assert out == {"connectors": [{"id": "c1", "enabled": True}]}
        assert _call(session)[1] == f"{_NEXUS}/contexts/docs/connectors"

    def test_create_nexus_connector_sends_key_and_scrubs_echo(self):
        session = _nexus_session({"id": "c1", "provider": "box", "api_key": "leak"})
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.create_nexus_connector",
            {
                "workspace_name": "prod",
                "provider": "box",
                "provider_api_key": "box-secret",
                "account_label": "team",
            },
            _credentials(),
        )
        assert out == {"id": "c1", "provider": "box"}
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{_NEXUS}/connectors/keys/box")
        assert kwargs["json"] == {"api_key": "box-secret", "account_label": "team"}

    def test_delete_nexus_connector(self):
        session = _nexus_session({"deleted": "c1"})
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.delete_nexus_connector",
            {"workspace_name": "prod", "connector_id": "c1"},
            _credentials(),
        )
        assert out == {"deleted": "c1"}
        assert _call(session)[:2] == ("DELETE", f"{_NEXUS}/connectors/c1")

    def test_update_context_connector_requires_enabled(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.update_context_connector",
                {"workspace_name": "prod", "context": "docs", "connector_id": "c1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_context_only_sends_key_when_asked(self):
        session = _nexus_session({"slug": "docs"})
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.create_context",
            {
                "workspace_name": "prod",
                "slug": "docs",
                "name": "Docs",
                "kind": "search",
            },
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{_NEXUS}/contexts")
        assert kwargs["json"] == {"slug": "docs", "name": "Docs", "kind": "search"}

        session = _nexus_session({"slug": "docs"})
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.create_context",
            {
                "workspace_name": "prod",
                "slug": "docs",
                "name": "Docs",
                "provision_with_api_key": True,
            },
            _credentials(),
        )
        assert _call(session)[2]["json"]["pinecone_api_key"] == "pcsk_test_value"

    def test_context_responses_drop_api_key(self):
        echoed = {"slug": "docs", "pinecone_api_key": "pcsk_test_value"}
        for capability, params, body in (
            ("pinecone.create_context", {"slug": "docs", "name": "Docs"}, echoed),
            ("pinecone.describe_context", {"context": "docs"}, echoed),
            ("pinecone.list_contexts", {}, [echoed]),
        ):
            session = _nexus_session(body)
            adapter = _adapter_with(session)
            out = adapter.execute(
                capability, {"workspace_name": "prod", **params}, _credentials()
            )
            assert "pcsk_test_value" not in json.dumps(out), capability

    def test_upload_context_source_sends_multipart(self):
        session = _nexus_session({"task_id": "t1", "state": "importing"})
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.upload_context_source",
            {
                "workspace_name": "prod",
                "context": "docs",
                "file_name": "guide.md",
                "content": "hello",
                "path": "manuals",
            },
            _credentials(),
        )
        assert out == {"task_id": "t1", "state": "importing"}
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{_NEXUS}/contexts/docs/import/upload")
        assert kwargs["params"] == {"path": "manuals"}
        assert kwargs["files"] == {"file": ("guide.md", b"hello")}
        assert "Content-Type" not in kwargs["headers"]

    def test_update_context_maps_new_slug(self):
        session = _nexus_session({"slug": "docs-v2"})
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.update_context",
            {"workspace_name": "prod", "context": "docs", "new_slug": "docs-v2"},
            _credentials(),
        )
        method, url, kwargs = _call(session)
        assert (method, url) == ("PUT", f"{_NEXUS}/contexts/docs")
        assert kwargs["json"] == {"slug": "docs-v2"}

    def test_update_context_requires_a_change(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.update_context",
                {"workspace_name": "prod", "context": "docs"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_context(self):
        session = fake_session([_workspace_response(), FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.delete_context",
            {"workspace_name": "prod", "context": "docs"},
            _credentials(),
        )
        assert out == {"deleted": "docs"}
        assert _call(session)[:2] == ("DELETE", f"{_NEXUS}/contexts/docs")

    def test_get_context_manifest_wraps_nullable(self):
        session = fake_session([_workspace_response(), FakeResponse(200, text="null")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.get_context_manifest",
            {"workspace_name": "prod", "context": "docs"},
            _credentials(),
        )
        assert out == {"manifest": None}
        assert _call(session)[1] == f"{_NEXUS}/contexts/docs/manifest"

    def test_delete_curated_sources(self):
        session = fake_session([_workspace_response(), FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.delete_curated_sources",
            {"workspace_name": "prod", "context": "docs", "sources": ["a.md"]},
            _credentials(),
        )
        assert out == {"deleted": ["a.md"]}
        method, url, kwargs = _call(session)
        assert (method, url) == (
            "POST",
            f"{_NEXUS}/contexts/docs/curate/delete-sources",
        )
        assert kwargs["json"] == {"sources": ["a.md"]}

    def test_read_source_file_returns_text(self):
        session = fake_session(
            [
                _workspace_response(),
                FakeResponse(
                    200, content=b"# Title", headers={"Content-Type": "text/markdown"}
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.read_source_file",
            {"workspace_name": "prod", "context": "docs", "path": "guides/a.md"},
            _credentials(),
        )
        assert out == {
            "path": "guides/a.md",
            "content": "# Title",
            "encoding": "utf8",
            "content_type": "text/markdown",
            "size": 7,
        }
        assert _call(session)[:2] == (
            "GET",
            f"{_NEXUS}/contexts/docs/source/read/guides/a.md",
        )

    def test_read_knowledge_file_returns_base64_for_binary(self):
        session = fake_session(
            [_workspace_response(), FakeResponse(200, content=b"\xff\xd8\xff")]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.read_knowledge_file",
            {"workspace_name": "prod", "context": "docs", "path": "img.jpg"},
            _credentials(),
        )
        assert out["encoding"] == "base64"
        assert out["content"] == "/9j/"
        assert out["content_type"] == "application/octet-stream"
        assert _call(session)[1] == f"{_NEXUS}/contexts/docs/knowledge/read/img.jpg"

    def test_read_nexus_task_file(self):
        session = fake_session(
            [_workspace_response(), FakeResponse(200, content=b"done")]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.read_nexus_task_file",
            {"workspace_name": "prod", "task_id": "t1", "path": "out/log.txt"},
            _credentials(),
        )
        assert out["content"] == "done"
        assert _call(session)[1] == f"{_NEXUS}/tasks/t1/files/read/out/log.txt"

    def test_delete_source_file(self):
        session = _nexus_session({"deleted": True, "path": "a.md"})
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.delete_source_file",
            {"workspace_name": "prod", "context": "docs", "path": "a.md"},
            _credentials(),
        )
        assert out == {"deleted": True, "path": "a.md"}
        assert _call(session)[:2] == (
            "DELETE",
            f"{_NEXUS}/contexts/docs/source/delete/a.md",
        )

    def test_delete_nexus_task_file(self):
        session = _nexus_session({"deleted": True, "path": "out/a"})
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.delete_nexus_task_file",
            {"workspace_name": "prod", "task_id": "t1", "path": "out/a"},
            _credentials(),
        )
        assert _call(session)[:2] == ("DELETE", f"{_NEXUS}/tasks/t1/files/delete/out/a")

    def test_query_nexus_forces_non_streaming(self):
        session = _nexus_session({"id": "q1", "status": "completed"})
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.query_nexus",
            {
                "workspace_name": "prod",
                "ask": "How do I rotate keys?",
                "scope": ["docs"],
                "compose": False,
                "retrieval_only": True,
            },
            _credentials(),
        )
        assert out["id"] == "q1"
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{_NEXUS}/query")
        assert kwargs["json"] == {
            "ask": "How do I rotate keys?",
            "scope": ["docs"],
            "compose": False,
            "retrieval_only": True,
            "stream": False,
        }

    def test_query_nexus_requires_ask(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pinecone.query_nexus", {"workspace_name": "prod"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_query_feedback(self):
        session = fake_session([_workspace_response(), FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.create_nexus_query_feedback",
            {"workspace_name": "prod", "query_id": "q1", "rating": "up"},
            _credentials(),
        )
        assert out == {"query_id": "q1", "rating": "up"}
        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{_NEXUS}/queries/q1/feedback")
        assert kwargs["json"] == {"rating": "up"}

    def test_list_nexus_sessions(self):
        session = _nexus_session({"sessions": [{"id": "ses_1"}], "queries_active": 2})
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_nexus_sessions",
            {"workspace_name": "prod", "limit": 10, "queries_active": True},
            _credentials(),
        )
        assert out == {"sessions": [{"id": "ses_1"}], "queries_active": 2}
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{_NEXUS}/sessions")
        assert kwargs["params"] == {"limit": 10, "queries_active": "true"}

    def test_delete_nexus_session(self):
        session = _nexus_session({"deleted": True})
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.delete_nexus_session",
            {"workspace_name": "prod", "session_id": "ses_1"},
            _credentials(),
        )
        assert out == {"deleted": True}
        assert _call(session)[:2] == ("DELETE", f"{_NEXUS}/sessions/ses_1")

    def test_list_nexus_tasks_shapes_page(self):
        session = _nexus_session(
            {"items": [{"id": "t1"}], "total": 1, "limit": 30, "offset": 0}
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.list_nexus_tasks",
            {"workspace_name": "prod", "workflow": "curate", "state": "running"},
            _credentials(),
        )
        assert out["items"] == [{"id": "t1"}]
        assert out["total"] == 1
        method, url, kwargs = _call(session)
        assert (method, url) == ("GET", f"{_NEXUS}/tasks")
        assert kwargs["params"] == {"workflow": "curate", "state": "running"}

    def test_cancel_nexus_task_with_reason(self):
        session = fake_session([_workspace_response(), FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pinecone.cancel_nexus_task",
            {"workspace_name": "prod", "task_id": "t1", "reason": "stale"},
            _credentials(),
        )
        assert out == {"cancelled": "t1"}
        method, url, kwargs = _call(session)
        assert (method, url) == ("DELETE", f"{_NEXUS}/tasks/t1")
        assert kwargs["json"] == {"reason": "stale"}

    def test_cancel_nexus_task_without_body(self):
        session = fake_session([_workspace_response(), FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.cancel_nexus_task",
            {"workspace_name": "prod", "task_id": "t1"},
            _credentials(),
        )
        kwargs = _request_kwargs(session)
        assert kwargs.get("json") is None
        assert "Content-Type" not in kwargs["headers"]

    def test_path_ids_are_escaped(self):
        session = _nexus_session({"id": "q"})
        adapter = _adapter_with(session)
        adapter.execute(
            "pinecone.describe_nexus_query",
            {"workspace_name": "prod", "query_id": "a/b?c"},
            _credentials(),
        )
        assert _call(session)[1] == f"{_NEXUS}/queries/a%2Fb%3Fc"


# ---- verify ---------------------------------------------------------------


class TestVerify:
    def test_verify_probes_list_indexes(self):
        session = fake_session([FakeResponse(200, json_body={"indexes": []})])
        adapter = _adapter_with(session)
        adapter.verify(_credentials())
        assert session.request.call_count == 1
        method, url = _request_args(session)[:2]
        assert method == "GET"
        assert url == f"{CONTROL_BASE}/indexes"

    def test_verify_valid_token(self):
        session = fake_session([FakeResponse(200, json_body={"indexes": []})])
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is True
        assert out["error_code"] == ""
        assert out["upstream_error"] == ""
        assert out["verified_capability_id"] == "pinecone.list_indexes"

    def test_verify_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"error": "nope"})])
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is False
        assert out["error_code"] == INVALID_TOKEN
        assert out["verified_capability_id"] == "pinecone.list_indexes"
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "pinecone.list_indexes"
        )
        assert not cap.get("destructive")


# ---- capabilities sanity --------------------------------------------------


class TestCapabilitiesDeclaration:
    def test_descriptions_are_short_no_em_dash(self):
        from capabilities import CAPABILITIES

        for c in CAPABILITIES:
            assert len(c["description"]) <= 100, c["capability_id"]
            assert "—" not in c["description"], c["capability_id"]
            assert "–" not in c["description"], c["capability_id"]

    def test_every_dispatched_capability_declared(self):
        from capabilities import CAPABILITIES

        declared = {c["capability_id"] for c in CAPABILITIES}
        expected = {
            "pinecone.cancel_import",
            "pinecone.cancel_nexus_query",
            "pinecone.cancel_nexus_task",
            "pinecone.chat_assistant",
            "pinecone.chat_completion_assistant",
            "pinecone.configure_index",
            "pinecone.create_assistant",
            "pinecone.create_backup",
            "pinecone.create_backup_schedule",
            "pinecone.create_collection",
            "pinecone.create_context",
            "pinecone.create_index",
            "pinecone.create_index_for_model",
            "pinecone.create_index_from_backup",
            "pinecone.create_namespace",
            "pinecone.create_namespace_alias",
            "pinecone.create_nexus_connector",
            "pinecone.create_nexus_query_feedback",
            "pinecone.create_workspace",
            "pinecone.curate_context",
            "pinecone.delete_assistant",
            "pinecone.delete_assistant_file",
            "pinecone.delete_backup",
            "pinecone.delete_backup_schedule",
            "pinecone.delete_collection",
            "pinecone.delete_context",
            "pinecone.delete_curated_sources",
            "pinecone.delete_documents",
            "pinecone.delete_index",
            "pinecone.delete_namespace",
            "pinecone.delete_namespace_alias",
            "pinecone.delete_nexus_connector",
            "pinecone.delete_nexus_session",
            "pinecone.delete_nexus_task_file",
            "pinecone.delete_source_file",
            "pinecone.delete_vectors",
            "pinecone.delete_workspace",
            "pinecone.describe_assistant",
            "pinecone.describe_assistant_file",
            "pinecone.describe_assistant_operation",
            "pinecone.describe_backup",
            "pinecone.describe_backup_schedule",
            "pinecone.describe_collection",
            "pinecone.describe_context",
            "pinecone.describe_import",
            "pinecone.describe_index",
            "pinecone.describe_index_stats",
            "pinecone.describe_model",
            "pinecone.describe_namespace",
            "pinecone.describe_namespace_alias",
            "pinecone.describe_nexus_connector",
            "pinecone.describe_nexus_query",
            "pinecone.describe_nexus_session",
            "pinecone.describe_nexus_task",
            "pinecone.describe_restore_job",
            "pinecone.describe_workspace",
            "pinecone.discover_metrics_targets",
            "pinecone.embed",
            "pinecone.evaluate_alignment",
            "pinecone.explore_context",
            "pinecone.fetch_documents",
            "pinecone.fetch_vectors",
            "pinecone.fetch_vectors_by_metadata",
            "pinecone.get_context_manifest",
            "pinecone.get_context_task_stats",
            "pinecone.get_curation_ledger",
            "pinecone.get_knowledge_stats",
            "pinecone.get_nexus_identity",
            "pinecone.get_nexus_project",
            "pinecone.get_nexus_query_trace",
            "pinecone.get_nexus_task_file_metadata",
            "pinecone.get_nexus_task_stats",
            "pinecone.get_source_manifest",
            "pinecone.get_source_stats",
            "pinecone.import_context_sources",
            "pinecone.list_assistant_files",
            "pinecone.list_assistant_operations",
            "pinecone.list_assistants",
            "pinecone.list_backup_schedule_history",
            "pinecone.list_backup_schedules",
            "pinecone.list_backups",
            "pinecone.list_collections",
            "pinecone.list_context_connectors",
            "pinecone.list_contexts",
            "pinecone.list_documents",
            "pinecone.list_imports",
            "pinecone.list_index_backups",
            "pinecone.list_indexes",
            "pinecone.list_knowledge_files",
            "pinecone.list_manifest_templates",
            "pinecone.list_models",
            "pinecone.list_namespace_aliases",
            "pinecone.list_namespaces",
            "pinecone.list_nexus_connector_items",
            "pinecone.list_nexus_connectors",
            "pinecone.list_nexus_models",
            "pinecone.list_nexus_sessions",
            "pinecone.list_nexus_task_files",
            "pinecone.list_nexus_tasks",
            "pinecone.list_restore_jobs",
            "pinecone.list_source_files",
            "pinecone.list_vector_ids",
            "pinecone.list_workspaces",
            "pinecone.optimize_context",
            "pinecone.profile_context",
            "pinecone.query_nexus",
            "pinecone.query_vectors",
            "pinecone.read_knowledge_file",
            "pinecone.read_nexus_task_file",
            "pinecone.read_source_file",
            "pinecone.repoint_namespace_alias",
            "pinecone.rerank",
            "pinecone.retrieve_assistant_context",
            "pinecone.search_documents",
            "pinecone.search_records",
            "pinecone.start_import",
            "pinecone.start_nexus_connector_oauth",
            "pinecone.update_assistant",
            "pinecone.update_backup_schedule",
            "pinecone.update_context",
            "pinecone.update_context_connector",
            "pinecone.update_documents",
            "pinecone.update_vector",
            "pinecone.upload_assistant_file",
            "pinecone.upload_context_source",
            "pinecone.upsert_assistant_file",
            "pinecone.upsert_documents",
            "pinecone.upsert_records",
            "pinecone.upsert_vectors",
        }
        assert declared == expected

    def test_destructive_flags(self):
        from capabilities import CAPABILITIES

        flags = {c["capability_id"]: c.get("destructive", False) for c in CAPABILITIES}
        for name in (
            "upload_assistant_file",
            "upsert_assistant_file",
            "upload_context_source",
        ):
            assert flags[f"pinecone.{name}"] is True, name
        for name in ("explore_context", "profile_context"):
            assert flags[f"pinecone.{name}"] is False, name

    def test_every_declared_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        for c in CAPABILITIES:
            session = fake_session([])
            session.request.side_effect = None
            session.request.return_value = FakeResponse(404, json_body={})
            adapter = _adapter_with(session)
            try:
                adapter.execute(c["capability_id"], {}, _credentials())
            except ExecutionError as e:
                assert "unknown capability" not in e.message, c["capability_id"]

    def test_param_descriptions_are_short_ui_copy(self):
        from capabilities import CAPABILITIES

        def walk(node, cid):
            if isinstance(node, dict):
                desc = node.get("description")
                if isinstance(desc, str):
                    assert len(desc) <= 100, (cid, desc)
                    assert "—" not in desc and "–" not in desc, cid
                for value in node.values():
                    walk(value, cid)
            elif isinstance(node, list):
                for item in node:
                    walk(item, cid)

        for c in CAPABILITIES:
            walk(c["parameter_schema"], c["capability_id"])
