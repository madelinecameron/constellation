"""Pinecone provider adapter -- pure business logic.

Capability map:
    Indexes:      list_indexes, describe_index, create_index,
                  create_index_for_model, configure_index, delete_index
    Collections:  list_collections, describe_collection, create_collection,
                  delete_collection
    Backups:      list_backups, list_index_backups, create_backup,
                  describe_backup, delete_backup, create_index_from_backup,
                  list_restore_jobs, describe_restore_job,
                  list_backup_schedules, create_backup_schedule,
                  describe_backup_schedule, update_backup_schedule,
                  delete_backup_schedule, list_backup_schedule_history
    Data plane:   describe_index_stats, upsert_vectors, upsert_records,
                  query_vectors, search_records, fetch_vectors,
                  fetch_vectors_by_metadata, update_vector, delete_vectors,
                  list_vector_ids, list_namespaces, create_namespace,
                  describe_namespace, delete_namespace
    Aliases:      list_namespace_aliases, create_namespace_alias,
                  describe_namespace_alias, repoint_namespace_alias,
                  delete_namespace_alias
    Documents:    upsert_documents, search_documents, fetch_documents,
                  update_documents, delete_documents, list_documents
    Imports:      start_import, list_imports, describe_import, cancel_import
    Inference:    embed, rerank, list_models, describe_model
    Assistants:   list_assistants, create_assistant, describe_assistant,
                  update_assistant, delete_assistant, list_assistant_files,
                  describe_assistant_file, upload_assistant_file,
                  upsert_assistant_file, delete_assistant_file,
                  list_assistant_operations, describe_assistant_operation,
                  chat_assistant, chat_completion_assistant,
                  retrieve_assistant_context, evaluate_alignment
    Metrics:      discover_metrics_targets
    Workspaces:   list_workspaces, create_workspace, describe_workspace,
                  delete_workspace
    Nexus:        get_nexus_identity, get_nexus_project, list_nexus_connectors,
                  describe_nexus_connector, delete_nexus_connector,
                  start_nexus_connector_oauth, create_nexus_connector,
                  list_nexus_connector_items, list_context_connectors,
                  update_context_connector, list_contexts, create_context,
                  describe_context, update_context, delete_context,
                  get_context_manifest, get_context_task_stats,
                  get_curation_ledger, curate_context, delete_curated_sources,
                  optimize_context, explore_context, profile_context,
                  import_context_sources, upload_context_source,
                  list_source_files, get_source_stats,
                  get_source_manifest, read_source_file, delete_source_file,
                  list_knowledge_files, get_knowledge_stats,
                  read_knowledge_file, query_nexus, describe_nexus_query,
                  cancel_nexus_query, get_nexus_query_trace,
                  create_nexus_query_feedback, list_nexus_models,
                  list_nexus_sessions, describe_nexus_session,
                  delete_nexus_session, get_nexus_task_stats,
                  list_manifest_templates, list_nexus_tasks,
                  describe_nexus_task, cancel_nexus_task, list_nexus_task_files,
                  get_nexus_task_file_metadata, read_nexus_task_file,
                  delete_nexus_task_file

Notes:
    - Two API tiers. Control plane lives at https://api.pinecone.io. Data
      plane lives at the per-index host returned by describe_index. Vector
      ops accept an `index_name` and the adapter resolves the host once per
      request via describe_index. Assistant data calls resolve the
      assistant host the same way via describe_assistant, and Nexus calls
      resolve the workspace host via describe_workspace.
    - Capabilities that predate this module's API pin send API version
      2025-04; capabilities added later send 2026-07, which is where their
      endpoints are defined.
    - Auth header is `Api-Key: pcsk_...` (NOT `Authorization: Bearer`).
    - upsert_records uses NDJSON request body. upload_assistant_file,
      upsert_assistant_file and upload_context_source send multipart, with
      the file given inline as UTF-8 text or base64. Everything else is JSON.
    - discover_metrics_targets calls /metrics/discovery. The API routes that
      path; /metrics/discover from the OpenAPI file is not routed.
    - 401/403 -> INVALID_TOKEN, 404 -> NOT_FOUND, 429 -> RATE_LIMITED,
      5xx -> UPSTREAM_ERROR. All handled by HTTPClient.
"""

import base64
import json
import re
from typing import Any
from urllib.parse import quote, urlparse

from clawband_connector import (
    BAD_REQUEST,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

CONTROL_BASE = "https://api.pinecone.io"
ASSISTANT_CONTROL_BASE = f"{CONTROL_BASE}/assistant"
EVALUATION_BASES = {
    "us": "https://prod-1-data.ke.pinecone.io/assistant",
    "eu": "https://prod-eu-data.ke.pinecone.io/assistant",
}
API_VERSION = "2025-04"
LATEST_API_VERSION = "2026-07"

_PINECONE_HOST = re.compile(r"^[a-z0-9.-]+\.pinecone\.io$")


class PineconeAdapter:
    def __init__(self) -> None:
        self._http_factory = lambda base_url=CONTROL_BASE, session=None: HTTPClient(
            base_url=base_url, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # indexes
            "pinecone.list_indexes": self._list_indexes,
            "pinecone.describe_index": self._describe_index,
            "pinecone.create_index": self._create_index,
            "pinecone.create_index_for_model": self._create_index_for_model,
            "pinecone.configure_index": self._configure_index,
            "pinecone.delete_index": self._delete_index,
            # collections
            "pinecone.list_collections": self._list_collections,
            "pinecone.describe_collection": self._describe_collection,
            "pinecone.create_collection": self._create_collection,
            "pinecone.delete_collection": self._delete_collection,
            # backups and restore
            "pinecone.list_backups": self._list_backups,
            "pinecone.list_index_backups": self._list_index_backups,
            "pinecone.create_backup": self._create_backup,
            "pinecone.describe_backup": self._describe_backup,
            "pinecone.delete_backup": self._delete_backup,
            "pinecone.create_index_from_backup": self._create_index_from_backup,
            "pinecone.list_restore_jobs": self._list_restore_jobs,
            "pinecone.describe_restore_job": self._describe_restore_job,
            "pinecone.list_backup_schedules": self._list_backup_schedules,
            "pinecone.create_backup_schedule": self._create_backup_schedule,
            "pinecone.describe_backup_schedule": self._describe_backup_schedule,
            "pinecone.update_backup_schedule": self._update_backup_schedule,
            "pinecone.delete_backup_schedule": self._delete_backup_schedule,
            "pinecone.list_backup_schedule_history": (
                self._list_backup_schedule_history
            ),
            # data plane
            "pinecone.describe_index_stats": self._describe_index_stats,
            "pinecone.upsert_vectors": self._upsert_vectors,
            "pinecone.upsert_records": self._upsert_records,
            "pinecone.query_vectors": self._query_vectors,
            "pinecone.search_records": self._search_records,
            "pinecone.fetch_vectors": self._fetch_vectors,
            "pinecone.fetch_vectors_by_metadata": self._fetch_vectors_by_metadata,
            "pinecone.update_vector": self._update_vector,
            "pinecone.delete_vectors": self._delete_vectors,
            "pinecone.list_vector_ids": self._list_vector_ids,
            "pinecone.list_namespaces": self._list_namespaces,
            "pinecone.create_namespace": self._create_namespace,
            "pinecone.describe_namespace": self._describe_namespace,
            "pinecone.delete_namespace": self._delete_namespace,
            # namespace aliases
            "pinecone.list_namespace_aliases": self._list_namespace_aliases,
            "pinecone.create_namespace_alias": self._create_namespace_alias,
            "pinecone.describe_namespace_alias": self._describe_namespace_alias,
            "pinecone.repoint_namespace_alias": self._repoint_namespace_alias,
            "pinecone.delete_namespace_alias": self._delete_namespace_alias,
            # documents
            "pinecone.upsert_documents": self._upsert_documents,
            "pinecone.search_documents": self._search_documents,
            "pinecone.fetch_documents": self._fetch_documents,
            "pinecone.update_documents": self._update_documents,
            "pinecone.delete_documents": self._delete_documents,
            "pinecone.list_documents": self._list_documents,
            # bulk imports
            "pinecone.start_import": self._start_import,
            "pinecone.list_imports": self._list_imports,
            "pinecone.describe_import": self._describe_import,
            "pinecone.cancel_import": self._cancel_import,
            # inference
            "pinecone.embed": self._embed,
            "pinecone.rerank": self._rerank,
            "pinecone.list_models": self._list_models,
            "pinecone.describe_model": self._describe_model,
            # assistants
            "pinecone.list_assistants": self._list_assistants,
            "pinecone.create_assistant": self._create_assistant,
            "pinecone.describe_assistant": self._describe_assistant,
            "pinecone.update_assistant": self._update_assistant,
            "pinecone.delete_assistant": self._delete_assistant,
            "pinecone.list_assistant_files": self._list_assistant_files,
            "pinecone.describe_assistant_file": self._describe_assistant_file,
            "pinecone.delete_assistant_file": self._delete_assistant_file,
            "pinecone.upload_assistant_file": self._upload_assistant_file,
            "pinecone.upsert_assistant_file": self._upsert_assistant_file,
            "pinecone.list_assistant_operations": self._list_assistant_operations,
            "pinecone.describe_assistant_operation": (
                self._describe_assistant_operation
            ),
            "pinecone.chat_assistant": self._chat_assistant,
            "pinecone.chat_completion_assistant": self._chat_completion_assistant,
            "pinecone.retrieve_assistant_context": self._retrieve_assistant_context,
            "pinecone.evaluate_alignment": self._evaluate_alignment,
            # metrics
            "pinecone.discover_metrics_targets": self._discover_metrics_targets,
            # nexus
            "pinecone.list_workspaces": self._list_workspaces,
            "pinecone.create_workspace": self._create_workspace,
            "pinecone.describe_workspace": self._describe_workspace,
            "pinecone.delete_workspace": self._delete_workspace,
            "pinecone.get_nexus_identity": self._get_nexus_identity,
            "pinecone.get_nexus_project": self._get_nexus_project,
            "pinecone.list_nexus_connectors": self._list_nexus_connectors,
            "pinecone.describe_nexus_connector": self._describe_nexus_connector,
            "pinecone.delete_nexus_connector": self._delete_nexus_connector,
            "pinecone.start_nexus_connector_oauth": self._start_nexus_connector_oauth,
            "pinecone.create_nexus_connector": self._create_nexus_connector,
            "pinecone.list_nexus_connector_items": self._list_nexus_connector_items,
            "pinecone.list_context_connectors": self._list_context_connectors,
            "pinecone.update_context_connector": self._update_context_connector,
            "pinecone.list_contexts": self._list_contexts,
            "pinecone.create_context": self._create_context,
            "pinecone.describe_context": self._describe_context,
            "pinecone.update_context": self._update_context,
            "pinecone.delete_context": self._delete_context,
            "pinecone.get_context_manifest": self._get_context_manifest,
            "pinecone.get_context_task_stats": self._get_context_task_stats,
            "pinecone.get_curation_ledger": self._get_curation_ledger,
            "pinecone.curate_context": self._curate_context,
            "pinecone.delete_curated_sources": self._delete_curated_sources,
            "pinecone.optimize_context": self._optimize_context,
            "pinecone.explore_context": self._explore_context,
            "pinecone.profile_context": self._profile_context,
            "pinecone.import_context_sources": self._import_context_sources,
            "pinecone.upload_context_source": self._upload_context_source,
            "pinecone.list_source_files": self._list_source_files,
            "pinecone.get_source_stats": self._get_source_stats,
            "pinecone.get_source_manifest": self._get_source_manifest,
            "pinecone.read_source_file": self._read_source_file,
            "pinecone.delete_source_file": self._delete_source_file,
            "pinecone.list_knowledge_files": self._list_knowledge_files,
            "pinecone.get_knowledge_stats": self._get_knowledge_stats,
            "pinecone.read_knowledge_file": self._read_knowledge_file,
            "pinecone.query_nexus": self._query_nexus,
            "pinecone.describe_nexus_query": self._describe_nexus_query,
            "pinecone.cancel_nexus_query": self._cancel_nexus_query,
            "pinecone.get_nexus_query_trace": self._get_nexus_query_trace,
            "pinecone.create_nexus_query_feedback": self._create_nexus_query_feedback,
            "pinecone.list_nexus_models": self._list_nexus_models,
            "pinecone.list_nexus_sessions": self._list_nexus_sessions,
            "pinecone.describe_nexus_session": self._describe_nexus_session,
            "pinecone.delete_nexus_session": self._delete_nexus_session,
            "pinecone.get_nexus_task_stats": self._get_nexus_task_stats,
            "pinecone.list_manifest_templates": self._list_manifest_templates,
            "pinecone.list_nexus_tasks": self._list_nexus_tasks,
            "pinecone.describe_nexus_task": self._describe_nexus_task,
            "pinecone.cancel_nexus_task": self._cancel_nexus_task,
            "pinecone.list_nexus_task_files": self._list_nexus_task_files,
            "pinecone.get_nexus_task_file_metadata": self._get_nexus_task_file_metadata,
            "pinecone.read_nexus_task_file": self._read_nexus_task_file,
            "pinecone.delete_nexus_task_file": self._delete_nexus_task_file,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "pinecone.list_indexes", credentials)

    # ---- auth / clients ----------------------------------------------------

    def _api_key(self, credentials: dict) -> str:
        api_key = credentials.get("api_key") or credentials.get("access_token")
        if not api_key:
            raise ExecutionError(BAD_REQUEST, "missing api_key in credentials")
        return api_key

    def _auth_headers(self, credentials: dict, version: str = API_VERSION) -> dict:
        return {
            "Api-Key": self._api_key(credentials),
            "X-Pinecone-API-Version": version,
        }

    def _latest_headers(self, credentials: dict, body: bool = False) -> dict:
        headers = self._auth_headers(credentials, LATEST_API_VERSION)
        if body:
            headers["Content-Type"] = "application/json"
        return headers

    def _control(self, credentials: dict) -> HTTPClient:
        return self._http_factory(base_url=CONTROL_BASE)

    def _data(self, host: str) -> HTTPClient:
        base = host if host.startswith("http") else f"https://{host}"
        return self._http_factory(base_url=base)

    def _index_data(self, params: dict, credentials: dict) -> HTTPClient:
        _required(params, "index_name")
        return self._data(self._resolve_host(params["index_name"], credentials))

    def _assistant_data(self, assistant_name: str, credentials: dict) -> HTTPClient:
        assistant = self._describe_assistant(
            {"assistant_name": assistant_name}, credentials
        )
        host = assistant.get("host") or ""
        hostname = urlparse(host if "://" in host else f"https://{host}").hostname
        if not hostname or not _PINECONE_HOST.fullmatch(hostname):
            raise ExecutionError(
                UPSTREAM_ERROR,
                f"no valid host returned for assistant '{assistant_name}'",
            )
        return self._http_factory(base_url=f"https://{hostname}/assistant")

    def _resolve_host(self, index_name: str, credentials: dict) -> str:
        idx = self._describe_index({"index_name": index_name}, credentials)
        host = idx.get("host") or (idx.get("index") or {}).get("host")
        if not host:
            raise ExecutionError(
                UPSTREAM_ERROR, f"no host returned for index '{index_name}'"
            )
        hostname = urlparse(host if "://" in host else f"https://{host}").hostname
        if not hostname or not _PINECONE_HOST.fullmatch(hostname):
            raise ExecutionError(
                UPSTREAM_ERROR, f"no valid host returned for index '{index_name}'"
            )
        return hostname

    def _json(self, resp: Any) -> dict:
        if resp is None or not getattr(resp, "content", b""):
            return {}
        try:
            return resp.json()
        except ValueError as e:
            text = getattr(resp, "text", "")
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON response: {text[:200]}"
            ) from e

    # ---- indexes (control plane) -------------------------------------------

    def _list_indexes(self, params: dict, credentials: dict) -> dict:
        http = self._control(credentials)
        resp = http.get("/indexes", headers=self._auth_headers(credentials))
        payload = self._json(resp) or {}
        return {"indexes": payload.get("indexes") or []}

    def _describe_index(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        http = self._control(credentials)
        resp = http.get(
            f"/indexes/{_seg(params['index_name'])}",
            headers=self._auth_headers(credentials),
        )
        return self._json(resp) or {}

    def _create_index(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "spec"):
            _required(params, field)
        body = _pick(
            params,
            (
                "name",
                "dimension",
                "metric",
                "vector_type",
                "deletion_protection",
                "tags",
                "spec",
            ),
        )
        http = self._control(credentials)
        resp = http.post(
            "/indexes",
            json=body,
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/json",
            },
        )
        return self._json(resp) or {}

    def _create_index_for_model(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "cloud", "region", "embed"):
            _required(params, field)
        body = _pick(
            params,
            ("name", "cloud", "region", "deletion_protection", "tags", "embed"),
        )
        http = self._control(credentials)
        resp = http.post(
            "/indexes/create-for-model",
            json=body,
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/json",
            },
        )
        return self._json(resp) or {}

    def _configure_index(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        body = _pick(params, ("deletion_protection", "tags", "spec", "embed"))
        http = self._control(credentials)
        resp = http.patch(
            f"/indexes/{_seg(params['index_name'])}",
            json=body,
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/json",
            },
        )
        return self._json(resp) or {}

    def _delete_index(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        http = self._control(credentials)
        http.delete(
            f"/indexes/{_seg(params['index_name'])}",
            headers=self._auth_headers(credentials),
        )
        return {"deleted": params["index_name"]}

    # ---- collections (control plane) ---------------------------------------

    def _list_collections(self, params: dict, credentials: dict) -> dict:
        http = self._control(credentials)
        resp = http.get("/collections", headers=self._auth_headers(credentials))
        payload = self._json(resp) or {}
        return {"collections": payload.get("collections") or []}

    def _create_collection(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "source"):
            _required(params, field)
        body = _pick(params, ("name", "source"))
        http = self._control(credentials)
        resp = http.post(
            "/collections",
            json=body,
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/json",
            },
        )
        return self._json(resp) or {}

    def _delete_collection(self, params: dict, credentials: dict) -> dict:
        _required(params, "collection_name")
        http = self._control(credentials)
        http.delete(
            f"/collections/{_seg(params['collection_name'])}",
            headers=self._auth_headers(credentials),
        )
        return {"deleted": params["collection_name"]}

    # ---- data plane --------------------------------------------------------

    def _describe_index_stats(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        host = self._resolve_host(params["index_name"], credentials)
        body = _pick(params, ("filter",))
        http = self._data(host)
        resp = http.post(
            "/describe_index_stats",
            json=body,
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/json",
            },
        )
        return self._json(resp) or {}

    def _upsert_vectors(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        _required(params, "vectors")
        host = self._resolve_host(params["index_name"], credentials)
        body = {"vectors": params["vectors"]}
        if "namespace" in params and params["namespace"] is not None:
            body["namespace"] = params["namespace"]
        http = self._data(host)
        resp = http.post(
            "/vectors/upsert",
            json=body,
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/json",
            },
        )
        return self._json(resp) or {}

    def _upsert_records(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        _required(params, "records")
        host = self._resolve_host(params["index_name"], credentials)
        namespace = params.get("namespace") or "__default__"
        ndjson = "\n".join(
            json.dumps(rec, separators=(",", ":")) for rec in params["records"]
        )
        http = self._data(host)
        resp = http.post(
            f"/records/namespaces/{_seg(namespace)}/upsert",
            data=ndjson,
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/x-ndjson",
            },
        )
        return self._json(resp) or {}

    def _query_vectors(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        _required(params, "top_k")
        host = self._resolve_host(params["index_name"], credentials)
        body = _pick(
            params,
            (
                "namespace",
                "top_k",
                "vector",
                "sparse_vector",
                "id",
                "filter",
                "include_metadata",
                "include_values",
            ),
        )
        # Pinecone uses camelCase for these fields on the data plane.
        if "top_k" in body:
            body["topK"] = body.pop("top_k")
        if "include_metadata" in body:
            body["includeMetadata"] = body.pop("include_metadata")
        if "include_values" in body:
            body["includeValues"] = body.pop("include_values")
        if "sparse_vector" in body:
            body["sparseVector"] = body.pop("sparse_vector")
        http = self._data(host)
        resp = http.post(
            "/query",
            json=body,
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/json",
            },
        )
        return self._json(resp) or {}

    def _search_records(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        _required(params, "query")
        host = self._resolve_host(params["index_name"], credentials)
        namespace = params.get("namespace") or "__default__"
        body = _pick(params, ("query", "rerank", "fields"))
        http = self._data(host)
        resp = http.post(
            f"/records/namespaces/{_seg(namespace)}/search",
            json=body,
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/json",
            },
        )
        return self._json(resp) or {}

    def _fetch_vectors(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        _required(params, "ids")
        host = self._resolve_host(params["index_name"], credentials)
        query: list[tuple[str, str]] = [("ids", v) for v in params["ids"]]
        if params.get("namespace"):
            query.append(("namespace", params["namespace"]))
        http = self._data(host)
        resp = http.get(
            "/vectors/fetch",
            params=query,
            headers=self._auth_headers(credentials),
        )
        return self._json(resp) or {}

    def _update_vector(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        bulk = bool(params.get("filter"))
        if bulk == bool(params.get("id")):
            raise ExecutionError(
                BAD_REQUEST, "update_vector requires exactly one of: id, filter"
            )
        if bulk and (params.get("values") or params.get("sparse_values")):
            raise ExecutionError(
                BAD_REQUEST, "update by filter can only set metadata, not values"
            )
        if not bulk and params.get("dry_run"):
            raise ExecutionError(BAD_REQUEST, "dry_run only applies with filter")
        host = self._resolve_host(params["index_name"], credentials)
        body = _pick(
            params,
            (
                "id",
                "namespace",
                "values",
                "sparse_values",
                "set_metadata",
                "filter",
                "dry_run",
            ),
        )
        if "sparse_values" in body:
            body["sparseValues"] = body.pop("sparse_values")
        if "set_metadata" in body:
            body["setMetadata"] = body.pop("set_metadata")
        if "dry_run" in body:
            body["dryRun"] = body.pop("dry_run")
        version = LATEST_API_VERSION if bulk else API_VERSION
        http = self._data(host)
        resp = http.post(
            "/vectors/update",
            json=body,
            headers={
                **self._auth_headers(credentials, version),
                "Content-Type": "application/json",
            },
        )
        return self._json(resp) or {}

    def _delete_vectors(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        if not (params.get("ids") or params.get("filter") or params.get("delete_all")):
            raise ExecutionError(
                BAD_REQUEST,
                "delete_vectors requires one of: ids, filter, delete_all=true",
            )
        host = self._resolve_host(params["index_name"], credentials)
        body = _pick(params, ("ids", "namespace", "filter", "delete_all"))
        if "delete_all" in body:
            body["deleteAll"] = body.pop("delete_all")
        http = self._data(host)
        resp = http.post(
            "/vectors/delete",
            json=body,
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/json",
            },
        )
        return self._json(resp) or {}

    def _list_vector_ids(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        host = self._resolve_host(params["index_name"], credentials)
        query = _pick(params, ("namespace", "prefix", "limit", "pagination_token"))
        if "pagination_token" in query:
            query["paginationToken"] = query.pop("pagination_token")
        http = self._data(host)
        resp = http.get(
            "/vectors/list",
            params=query,
            headers=self._auth_headers(credentials),
        )
        return self._json(resp) or {}

    def _list_namespaces(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        host = self._resolve_host(params["index_name"], credentials)
        query = _pick(params, ("limit", "pagination_token", "prefix"))
        if "pagination_token" in query:
            query["paginationToken"] = query.pop("pagination_token")
        version = LATEST_API_VERSION if "prefix" in query else API_VERSION
        http = self._data(host)
        resp = http.get(
            "/namespaces",
            params=query,
            headers=self._auth_headers(credentials, version),
        )
        return self._json(resp) or {}

    def _delete_namespace(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        _required(params, "namespace")
        host = self._resolve_host(params["index_name"], credentials)
        http = self._data(host)
        http.delete(
            f"/namespaces/{_seg(params['namespace'])}",
            headers=self._auth_headers(credentials),
        )
        return {"deleted": params["namespace"]}

    # ---- inference (control plane) -----------------------------------------

    def _embed(self, params: dict, credentials: dict) -> dict:
        for field in ("model", "inputs"):
            _required(params, field)
        body = _pick(params, ("model", "inputs", "parameters"))
        http = self._control(credentials)
        resp = http.post(
            "/embed",
            json=body,
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/json",
            },
        )
        return self._json(resp) or {}

    def _rerank(self, params: dict, credentials: dict) -> dict:
        for field in ("model", "query", "documents"):
            _required(params, field)
        body = _pick(
            params,
            (
                "model",
                "query",
                "documents",
                "top_n",
                "return_documents",
                "rank_fields",
                "parameters",
            ),
        )
        http = self._control(credentials)
        resp = http.post(
            "/rerank",
            json=body,
            headers={
                **self._auth_headers(credentials),
                "Content-Type": "application/json",
            },
        )
        return self._json(resp) or {}

    # ---- collections (describe) --------------------------------------------

    def _describe_collection(self, params: dict, credentials: dict) -> dict:
        _required(params, "collection_name")
        http = self._control(credentials)
        resp = http.get(
            f"/collections/{_seg(params['collection_name'])}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {}

    # ---- backups and restore (control plane) -------------------------------

    def _list_backups(self, params: dict, credentials: dict) -> dict:
        http = self._control(credentials)
        resp = http.get(
            "/backups",
            params=_page_query(params),
            headers=self._latest_headers(credentials),
        )
        return _list_shape(self._json(resp))

    def _list_index_backups(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        query = _page_query(params)
        if params.get("include_deleted") is not None:
            query["include_deleted"] = str(bool(params["include_deleted"])).lower()
        http = self._control(credentials)
        resp = http.get(
            f"/indexes/{_seg(params['index_name'])}/backups",
            params=query,
            headers=self._latest_headers(credentials),
        )
        return _list_shape(self._json(resp))

    def _create_backup(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        http = self._control(credentials)
        resp = http.post(
            f"/indexes/{_seg(params['index_name'])}/backups",
            json=_pick(params, ("name", "description")),
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _describe_backup(self, params: dict, credentials: dict) -> dict:
        _required(params, "backup_id")
        http = self._control(credentials)
        resp = http.get(
            f"/backups/{_seg(params['backup_id'])}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {}

    def _delete_backup(self, params: dict, credentials: dict) -> dict:
        _required(params, "backup_id")
        http = self._control(credentials)
        http.delete(
            f"/backups/{_seg(params['backup_id'])}",
            headers=self._latest_headers(credentials),
        )
        return {"deleted": params["backup_id"]}

    def _create_index_from_backup(self, params: dict, credentials: dict) -> dict:
        for field in ("backup_id", "name"):
            _required(params, field)
        body = _pick(params, ("name", "tags", "deletion_protection", "read_capacity"))
        http = self._control(credentials)
        resp = http.post(
            f"/backups/{_seg(params['backup_id'])}/create-index",
            json=body,
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _list_restore_jobs(self, params: dict, credentials: dict) -> dict:
        http = self._control(credentials)
        resp = http.get(
            "/restore-jobs",
            params=_page_query(params),
            headers=self._latest_headers(credentials),
        )
        return _list_shape(self._json(resp))

    def _describe_restore_job(self, params: dict, credentials: dict) -> dict:
        _required(params, "job_id")
        http = self._control(credentials)
        resp = http.get(
            f"/restore-jobs/{_seg(params['job_id'])}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {}

    def _list_backup_schedules(self, params: dict, credentials: dict) -> dict:
        _required(params, "index_name")
        http = self._control(credentials)
        resp = http.get(
            f"/indexes/{_seg(params['index_name'])}/backup-schedules",
            params=_page_query(params),
            headers=self._latest_headers(credentials),
        )
        return _list_shape(self._json(resp))

    def _create_backup_schedule(self, params: dict, credentials: dict) -> dict:
        for field in ("index_name", "name", "frequency", "expire_after_days"):
            _required(params, field)
        body = {
            "name": params["name"],
            "schedule": {"type": "time-based", "frequency": params["frequency"]},
            "retention": {"expire_after_days": params["expire_after_days"]},
        }
        http = self._control(credentials)
        resp = http.post(
            f"/indexes/{_seg(params['index_name'])}/backup-schedules",
            json=body,
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _describe_backup_schedule(self, params: dict, credentials: dict) -> dict:
        _required(params, "schedule_id")
        http = self._control(credentials)
        resp = http.get(
            f"/backup-schedules/{_seg(params['schedule_id'])}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {}

    def _update_backup_schedule(self, params: dict, credentials: dict) -> dict:
        _required(params, "schedule_id")
        body = _pick(params, ("frequency", "enabled"))
        if params.get("expire_after_days") is not None:
            body["retention"] = {"expire_after_days": params["expire_after_days"]}
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_backup_schedule requires one of: frequency, enabled, "
                "expire_after_days",
            )
        http = self._control(credentials)
        resp = http.patch(
            f"/backup-schedules/{_seg(params['schedule_id'])}",
            json=body,
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _delete_backup_schedule(self, params: dict, credentials: dict) -> dict:
        _required(params, "schedule_id")
        http = self._control(credentials)
        http.delete(
            f"/backup-schedules/{_seg(params['schedule_id'])}",
            headers=self._latest_headers(credentials),
        )
        return {"deleted": params["schedule_id"]}

    def _list_backup_schedule_history(self, params: dict, credentials: dict) -> dict:
        _required(params, "schedule_id")
        http = self._control(credentials)
        resp = http.get(
            f"/backup-schedules/{_seg(params['schedule_id'])}/history",
            params=_page_query(params),
            headers=self._latest_headers(credentials),
        )
        return _list_shape(self._json(resp))

    # ---- data plane: metadata fetch and namespaces -------------------------

    def _fetch_vectors_by_metadata(self, params: dict, credentials: dict) -> dict:
        _required(params, "filter")
        http = self._index_data(params, credentials)
        body = _pick(params, ("namespace", "filter", "limit", "pagination_token"))
        if "pagination_token" in body:
            body["paginationToken"] = body.pop("pagination_token")
        resp = http.post(
            "/vectors/fetch_by_metadata",
            json=body,
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _create_namespace(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        http = self._index_data(params, credentials)
        resp = http.post(
            "/namespaces",
            json=_pick(params, ("name", "schema")),
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _describe_namespace(self, params: dict, credentials: dict) -> dict:
        _required(params, "namespace")
        http = self._index_data(params, credentials)
        resp = http.get(
            f"/namespaces/{_seg(params['namespace'])}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {}

    # ---- data plane: namespace aliases -------------------------------------

    def _list_namespace_aliases(self, params: dict, credentials: dict) -> dict:
        http = self._index_data(params, credentials)
        query = _page_query(params)
        query.update(_pick(params, ("prefix", "target_namespace")))
        resp = http.get(
            "/namespace-aliases",
            params=query,
            headers=self._latest_headers(credentials),
        )
        payload = self._json(resp) or {}
        return {
            "namespace_aliases": payload.get("namespace_aliases") or [],
            "pagination": payload.get("pagination"),
            "total_count": payload.get("total_count"),
        }

    def _create_namespace_alias(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "target_namespace"):
            _required(params, field)
        http = self._index_data(params, credentials)
        resp = http.post(
            "/namespace-aliases",
            json=_pick(params, ("name", "target_namespace")),
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _describe_namespace_alias(self, params: dict, credentials: dict) -> dict:
        _required(params, "alias_name")
        http = self._index_data(params, credentials)
        resp = http.get(
            f"/namespace-aliases/{_seg(params['alias_name'])}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {}

    def _repoint_namespace_alias(self, params: dict, credentials: dict) -> dict:
        for field in ("alias_name", "target_namespace"):
            _required(params, field)
        http = self._index_data(params, credentials)
        resp = http.patch(
            f"/namespace-aliases/{_seg(params['alias_name'])}",
            json={"target_namespace": params["target_namespace"]},
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _delete_namespace_alias(self, params: dict, credentials: dict) -> dict:
        _required(params, "alias_name")
        http = self._index_data(params, credentials)
        http.delete(
            f"/namespace-aliases/{_seg(params['alias_name'])}",
            headers=self._latest_headers(credentials),
        )
        return {"deleted": params["alias_name"]}

    # ---- data plane: documents ---------------------------------------------

    def _documents_call(
        self, action: str, body: dict, params: dict, credentials: dict
    ) -> dict:
        http = self._index_data(params, credentials)
        namespace = params.get("namespace") or "__default__"
        resp = http.post(
            f"/namespaces/{_seg(namespace)}/documents/{action}",
            json=body,
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _upsert_documents(self, params: dict, credentials: dict) -> dict:
        _required(params, "documents")
        return self._documents_call(
            "upsert", {"documents": params["documents"]}, params, credentials
        )

    def _search_documents(self, params: dict, credentials: dict) -> dict:
        for field in ("score_by", "top_k"):
            _required(params, field)
        body = _pick(params, ("score_by", "top_k", "include_fields", "filter"))
        return self._documents_call("search", body, params, credentials)

    def _fetch_documents(self, params: dict, credentials: dict) -> dict:
        if not (params.get("ids") or params.get("filter")):
            raise ExecutionError(
                BAD_REQUEST, "fetch_documents requires one of: ids, filter"
            )
        body = _pick(
            params, ("ids", "filter", "include_fields", "pagination_token", "limit")
        )
        return self._documents_call("fetch", body, params, credentials)

    def _update_documents(self, params: dict, credentials: dict) -> dict:
        if bool(params.get("documents")) == bool(params.get("filter")):
            raise ExecutionError(
                BAD_REQUEST,
                "update_documents requires exactly one of: documents, filter",
            )
        if params.get("filter") and not (
            params.get("set_fields") or params.get("remove_fields")
        ):
            raise ExecutionError(
                BAD_REQUEST, "update by filter requires set_fields or remove_fields"
            )
        body = _pick(params, ("documents", "filter", "set_fields", "remove_fields"))
        return self._documents_call("update", body, params, credentials)

    def _delete_documents(self, params: dict, credentials: dict) -> dict:
        if not (params.get("ids") or params.get("filter") or params.get("delete_all")):
            raise ExecutionError(
                BAD_REQUEST,
                "delete_documents requires one of: ids, filter, delete_all=true",
            )
        body = _pick(params, ("ids", "filter", "delete_all"))
        return self._documents_call("delete", body, params, credentials)

    def _list_documents(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ("prefix", "limit", "pagination_token"))
        return self._documents_call("list", body, params, credentials)

    # ---- data plane: bulk imports ------------------------------------------

    def _start_import(self, params: dict, credentials: dict) -> dict:
        _required(params, "uri")
        http = self._index_data(params, credentials)
        body: dict = {"uri": params["uri"]}
        if params.get("integration_id"):
            body["integrationId"] = params["integration_id"]
        if params.get("error_mode"):
            body["errorMode"] = {"onError": params["error_mode"]}
        resp = http.post(
            "/bulk/imports",
            json=body,
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _list_imports(self, params: dict, credentials: dict) -> dict:
        http = self._index_data(params, credentials)
        resp = http.get(
            "/bulk/imports",
            params=_page_query(params),
            headers=self._latest_headers(credentials),
        )
        return _list_shape(self._json(resp))

    def _describe_import(self, params: dict, credentials: dict) -> dict:
        _required(params, "import_id")
        http = self._index_data(params, credentials)
        resp = http.get(
            f"/bulk/imports/{_seg(params['import_id'])}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {}

    def _cancel_import(self, params: dict, credentials: dict) -> dict:
        _required(params, "import_id")
        http = self._index_data(params, credentials)
        http.delete(
            f"/bulk/imports/{_seg(params['import_id'])}",
            headers=self._latest_headers(credentials),
        )
        return {"cancelled": params["import_id"]}

    # ---- inference: models -------------------------------------------------

    def _list_models(self, params: dict, credentials: dict) -> dict:
        http = self._control(credentials)
        resp = http.get(
            "/models",
            params=_pick(params, ("type", "vector_type")),
            headers=self._latest_headers(credentials),
        )
        payload = self._json(resp) or {}
        return {"models": payload.get("models") or []}

    def _describe_model(self, params: dict, credentials: dict) -> dict:
        _required(params, "model_name")
        http = self._control(credentials)
        resp = http.get(
            f"/models/{_seg(params['model_name'])}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {}

    # ---- assistants (control plane) ----------------------------------------

    def _assistant_control(self) -> HTTPClient:
        return self._http_factory(base_url=ASSISTANT_CONTROL_BASE)

    def _list_assistants(self, params: dict, credentials: dict) -> dict:
        resp = self._assistant_control().get(
            "/assistants",
            params=_pick(params, ("limit", "pagination_token")),
            headers=self._latest_headers(credentials),
        )
        payload = self._json(resp) or {}
        return {
            "assistants": payload.get("assistants") or [],
            "pagination": payload.get("pagination"),
        }

    def _create_assistant(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        resp = self._assistant_control().post(
            "/assistants",
            json=_pick(params, ("name", "instructions", "metadata", "region")),
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _describe_assistant(self, params: dict, credentials: dict) -> dict:
        _required(params, "assistant_name")
        resp = self._assistant_control().get(
            f"/assistants/{_seg(params['assistant_name'])}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {}

    def _update_assistant(self, params: dict, credentials: dict) -> dict:
        _required(params, "assistant_name")
        body = _pick(params, ("instructions", "metadata"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_assistant requires one of: instructions, metadata"
            )
        resp = self._assistant_control().patch(
            f"/assistants/{_seg(params['assistant_name'])}",
            json=body,
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _delete_assistant(self, params: dict, credentials: dict) -> dict:
        _required(params, "assistant_name")
        self._assistant_control().delete(
            f"/assistants/{_seg(params['assistant_name'])}",
            headers=self._latest_headers(credentials),
        )
        return {"deleted": params["assistant_name"]}

    # ---- assistants (data plane) -------------------------------------------

    def _list_assistant_files(self, params: dict, credentials: dict) -> dict:
        _required(params, "assistant_name")
        http = self._assistant_data(params["assistant_name"], credentials)
        query = _pick(params, ("limit", "pagination_token"))
        if params.get("filter"):
            query["filter"] = json.dumps(params["filter"], separators=(",", ":"))
        resp = http.get(
            f"/files/{_seg(params['assistant_name'])}",
            params=query,
            headers=self._latest_headers(credentials),
        )
        payload = self._json(resp) or {}
        return {
            # signed_url: pre-signed download link that grants file access
            "files": [
                scrub.drop(f, ["signed_url"]) for f in payload.get("files") or []
            ],
            "pagination": payload.get("pagination"),
        }

    def _describe_assistant_file(self, params: dict, credentials: dict) -> dict:
        for field in ("assistant_name", "file_id"):
            _required(params, field)
        http = self._assistant_data(params["assistant_name"], credentials)
        resp = http.get(
            f"/files/{_seg(params['assistant_name'])}/{_seg(params['file_id'])}",
            headers=self._latest_headers(credentials),
        )
        # signed_url: pre-signed download link that grants file access
        return scrub.drop(self._json(resp) or {}, ["signed_url"])

    def _delete_assistant_file(self, params: dict, credentials: dict) -> dict:
        for field in ("assistant_name", "file_id"):
            _required(params, field)
        http = self._assistant_data(params["assistant_name"], credentials)
        resp = http.delete(
            f"/files/{_seg(params['assistant_name'])}/{_seg(params['file_id'])}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {"deleted": params["file_id"]}

    def _send_assistant_file(
        self, method: str, path: str, params: dict, credentials: dict
    ) -> dict:
        _required(params, "file_name")
        http = self._assistant_data(params["assistant_name"], credentials)
        files = {"file": (params["file_name"], _upload_bytes(params))}
        if params.get("metadata") is not None:
            files["metadata"] = (None, json.dumps(params["metadata"]))
        query = {}
        if params.get("multimodal") is not None:
            query["multimodal"] = "true" if params["multimodal"] else "false"
        resp = http.request(
            method,
            path,
            params=query,
            files=files,
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {}

    def _upload_assistant_file(self, params: dict, credentials: dict) -> dict:
        _required(params, "assistant_name")
        path = f"/files/{_seg(params['assistant_name'])}"
        return self._send_assistant_file("POST", path, params, credentials)

    def _upsert_assistant_file(self, params: dict, credentials: dict) -> dict:
        for field in ("assistant_name", "file_id"):
            _required(params, field)
        path = f"/files/{_seg(params['assistant_name'])}/{_seg(params['file_id'])}"
        return self._send_assistant_file("PUT", path, params, credentials)

    def _list_assistant_operations(self, params: dict, credentials: dict) -> dict:
        _required(params, "assistant_name")
        http = self._assistant_data(params["assistant_name"], credentials)
        query = _pick(params, ("operation_type", "status", "limit", "pagination_token"))
        resp = http.get(
            f"/operations/{_seg(params['assistant_name'])}",
            params=query,
            headers=self._latest_headers(credentials),
        )
        payload = self._json(resp) or {}
        return {
            "operations": payload.get("operations") or [],
            "pagination": payload.get("pagination"),
        }

    def _describe_assistant_operation(self, params: dict, credentials: dict) -> dict:
        for field in ("assistant_name", "operation_id"):
            _required(params, field)
        http = self._assistant_data(params["assistant_name"], credentials)
        name, op = _seg(params["assistant_name"]), _seg(params["operation_id"])
        resp = http.get(
            f"/operations/{name}/{op}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {}

    def _assistant_chat(
        self, suffix: str, keys: tuple[str, ...], params: dict, credentials: dict
    ) -> dict:
        _required(params, "assistant_name")
        http = self._assistant_data(params["assistant_name"], credentials)
        body = _pick(params, keys)
        body["stream"] = False
        resp = http.post(
            f"/chat/{_seg(params['assistant_name'])}{suffix}",
            json=body,
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _chat_assistant(self, params: dict, credentials: dict) -> dict:
        _required(params, "messages")
        keys = (
            "messages",
            "model",
            "temperature",
            "filter",
            "json_response",
            "include_highlights",
            "context_options",
        )
        return self._assistant_chat("", keys, params, credentials)

    def _chat_completion_assistant(self, params: dict, credentials: dict) -> dict:
        _required(params, "messages")
        keys = ("messages", "model", "temperature", "filter")
        return self._assistant_chat("/chat/completions", keys, params, credentials)

    def _retrieve_assistant_context(self, params: dict, credentials: dict) -> dict:
        _required(params, "assistant_name")
        if bool(params.get("query")) == bool(params.get("messages")):
            raise ExecutionError(
                BAD_REQUEST,
                "retrieve_assistant_context requires exactly one of: query, messages",
            )
        http = self._assistant_data(params["assistant_name"], credentials)
        body = _pick(
            params,
            (
                "query",
                "messages",
                "filter",
                "top_k",
                "snippet_size",
                "multimodal",
                "include_binary_content",
            ),
        )
        resp = http.post(
            f"/chat/{_seg(params['assistant_name'])}/context",
            json=body,
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _evaluate_alignment(self, params: dict, credentials: dict) -> dict:
        for field in ("question", "answer", "ground_truth_answer"):
            _required(params, field)
        region = params.get("region") or "us"
        base = EVALUATION_BASES.get(region)
        if not base:
            raise ExecutionError(BAD_REQUEST, f"unsupported region: {region}")
        http = self._http_factory(base_url=base)
        resp = http.post(
            "/evaluation/metrics/alignment",
            json=_pick(params, ("question", "answer", "ground_truth_answer")),
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    # ---- metrics -----------------------------------------------------------

    def _discover_metrics_targets(self, params: dict, credentials: dict) -> dict:
        _required(params, "project_id")
        http = self._control(credentials)
        resp = http.get(
            f"/prometheus/projects/{_seg(params['project_id'])}/metrics/discovery",
            headers={
                "Authorization": f"Bearer {self._api_key(credentials)}",
                "X-Pinecone-API-Version": LATEST_API_VERSION,
            },
        )
        payload = self._json(resp)
        return {"targets": payload if isinstance(payload, list) else []}

    # ---- nexus workspaces (control plane) ----------------------------------

    def _list_workspaces(self, params: dict, credentials: dict) -> dict:
        http = self._control(credentials)
        resp = http.get(
            "/workspaces",
            params=_page_query(params),
            headers=self._latest_headers(credentials),
        )
        payload = self._json(resp) or {}
        return {
            "workspaces": payload.get("workspaces") or [],
            "pagination": payload.get("pagination"),
        }

    def _create_workspace(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "byoc_environment"):
            _required(params, field)
        body = {
            "name": params["name"],
            "spec": {"byoc": {"environment": params["byoc_environment"]}},
        }
        http = self._control(credentials)
        resp = http.post(
            "/workspaces",
            json=body,
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp) or {}

    def _describe_workspace(self, params: dict, credentials: dict) -> dict:
        _required(params, "workspace_name")
        http = self._control(credentials)
        resp = http.get(
            f"/workspaces/{_seg(params['workspace_name'])}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {}

    def _delete_workspace(self, params: dict, credentials: dict) -> dict:
        _required(params, "workspace_name")
        http = self._control(credentials)
        http.delete(
            f"/workspaces/{_seg(params['workspace_name'])}",
            headers=self._latest_headers(credentials),
        )
        return {"deleted": params["workspace_name"]}

    # ---- nexus (workspace data plane) --------------------------------------

    def _nexus(self, params: dict, credentials: dict) -> HTTPClient:
        _required(params, "workspace_name")
        workspace = self._describe_workspace(
            {"workspace_name": params["workspace_name"]}, credentials
        )
        host = workspace.get("host") or ""
        hostname = urlparse(host if "://" in host else f"https://{host}").hostname
        if not hostname or not _PINECONE_HOST.fullmatch(hostname):
            raise ExecutionError(
                UPSTREAM_ERROR,
                f"no valid host returned for workspace '{params['workspace_name']}'",
            )
        return self._http_factory(base_url=f"https://{hostname}/api")

    def _nexus_get(
        self, path: str, params: dict, credentials: dict, query: Any = None
    ) -> Any:
        http = self._nexus(params, credentials)
        resp = http.get(path, params=query, headers=self._latest_headers(credentials))
        return self._json(resp)

    def _nexus_send(
        self, method: str, path: str, body: Any, params: dict, credentials: dict
    ) -> Any:
        http = self._nexus(params, credentials)
        resp = http.request(
            method,
            path,
            json=body,
            headers=self._latest_headers(credentials, body=True),
        )
        return self._json(resp)

    def _nexus_read(self, path: str, params: dict, credentials: dict) -> dict:
        http = self._nexus(params, credentials)
        resp = http.get(path, headers=self._latest_headers(credentials))
        raw = resp.content or b""
        try:
            content, encoding = raw.decode("utf-8"), "utf8"
        except UnicodeDecodeError:
            content, encoding = base64.b64encode(raw).decode("ascii"), "base64"
        return {
            "path": params["path"],
            "content": content,
            "encoding": encoding,
            "content_type": resp.headers.get(
                "Content-Type", "application/octet-stream"
            ),
            "size": len(raw),
        }

    def _get_nexus_identity(self, params: dict, credentials: dict) -> dict:
        return self._nexus_get("/auth", params, credentials) or {}

    def _get_nexus_project(self, params: dict, credentials: dict) -> dict:
        return self._nexus_get("/project", params, credentials) or {}

    def _list_nexus_connectors(self, params: dict, credentials: dict) -> dict:
        payload = self._nexus_get(
            "/connectors", params, credentials, query=_pick(params, ("kind",))
        )
        return {"connectors": _as_list(payload)}

    def _describe_nexus_connector(self, params: dict, credentials: dict) -> dict:
        _required(params, "connector_id")
        return (
            self._nexus_get(
                f"/connectors/{_seg(params['connector_id'])}", params, credentials
            )
            or {}
        )

    def _delete_nexus_connector(self, params: dict, credentials: dict) -> dict:
        _required(params, "connector_id")
        http = self._nexus(params, credentials)
        resp = http.delete(
            f"/connectors/{_seg(params['connector_id'])}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {"deleted": params["connector_id"]}

    def _start_nexus_connector_oauth(self, params: dict, credentials: dict) -> dict:
        _required(params, "provider")
        return (
            self._nexus_get(
                f"/connectors/oauth/{_seg(params['provider'])}/start",
                params,
                credentials,
                query=_pick(params, ("return_to",)),
            )
            or {}
        )

    def _create_nexus_connector(self, params: dict, credentials: dict) -> dict:
        for field in ("provider", "provider_api_key"):
            _required(params, field)
        body = {"api_key": params["provider_api_key"]}
        if params.get("account_label"):
            body["account_label"] = params["account_label"]
        payload = self._nexus_send(
            "POST",
            f"/connectors/keys/{_seg(params['provider'])}",
            body,
            params,
            credentials,
        )
        # api_key: the third-party provider secret, should it ever be echoed
        return scrub.drop(payload or {}, ["api_key"])

    def _list_nexus_connector_items(self, params: dict, credentials: dict) -> dict:
        _required(params, "connector_id")
        return (
            self._nexus_get(
                f"/connectors/{_seg(params['connector_id'])}/items",
                params,
                credentials,
                query=_pick(params, ("folder",)),
            )
            or {}
        )

    def _list_context_connectors(self, params: dict, credentials: dict) -> dict:
        _required(params, "context")
        payload = self._nexus_get(
            f"/contexts/{_seg(params['context'])}/connectors", params, credentials
        )
        return {"connectors": _as_list(payload)}

    def _update_context_connector(self, params: dict, credentials: dict) -> dict:
        for field in ("context", "connector_id"):
            _required(params, field)
        if params.get("enabled") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: enabled")
        ctx, conn = _seg(params["context"]), _seg(params["connector_id"])
        return (
            self._nexus_send(
                "PUT",
                f"/contexts/{ctx}/connectors/{conn}",
                {"enabled": bool(params["enabled"])},
                params,
                credentials,
            )
            or {}
        )

    def _list_contexts(self, params: dict, credentials: dict) -> dict:
        contexts = _as_list(self._nexus_get("/contexts", params, credentials))
        # pinecone_api_key: project key the context was provisioned with
        return {"contexts": [scrub.drop(c, ["pinecone_api_key"]) for c in contexts]}

    def _create_context(self, params: dict, credentials: dict) -> dict:
        for field in ("slug", "name"):
            _required(params, field)
        body = _pick(
            params, ("slug", "name", "description", "guide", "manifest", "kind")
        )
        if params.get("provision_with_api_key"):
            body["pinecone_api_key"] = self._api_key(credentials)
        out = self._nexus_send("POST", "/contexts", body, params, credentials)
        # pinecone_api_key: project key the context was provisioned with
        return scrub.drop(out or {}, ["pinecone_api_key"])

    def _describe_context(self, params: dict, credentials: dict) -> dict:
        _required(params, "context")
        out = self._nexus_get(
            f"/contexts/{_seg(params['context'])}", params, credentials
        )
        # pinecone_api_key: project key the context was provisioned with
        return scrub.drop(out or {}, ["pinecone_api_key"])

    def _update_context(self, params: dict, credentials: dict) -> dict:
        _required(params, "context")
        body = _pick(params, ("new_slug", "name", "description", "guide", "manifest"))
        if "new_slug" in body:
            body["slug"] = body.pop("new_slug")
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_context requires one of: new_slug, name, description, "
                "guide, manifest",
            )
        return (
            self._nexus_send(
                "PUT", f"/contexts/{_seg(params['context'])}", body, params, credentials
            )
            or {}
        )

    def _delete_context(self, params: dict, credentials: dict) -> dict:
        _required(params, "context")
        http = self._nexus(params, credentials)
        http.delete(
            f"/contexts/{_seg(params['context'])}",
            headers=self._latest_headers(credentials),
        )
        return {"deleted": params["context"]}

    def _context_get(self, suffix: str, params: dict, credentials: dict) -> Any:
        _required(params, "context")
        return self._nexus_get(
            f"/contexts/{_seg(params['context'])}{suffix}", params, credentials
        )

    def _get_context_manifest(self, params: dict, credentials: dict) -> dict:
        return {"manifest": self._context_get("/manifest", params, credentials)}

    def _get_context_task_stats(self, params: dict, credentials: dict) -> dict:
        return self._context_get("/tasks/stats", params, credentials) or {}

    def _get_curation_ledger(self, params: dict, credentials: dict) -> dict:
        return self._context_get("/curate", params, credentials) or {}

    def _context_workflow(
        self, suffix: str, keys: tuple[str, ...], params: dict, credentials: dict
    ) -> dict:
        _required(params, "context")
        return (
            self._nexus_send(
                "POST",
                f"/contexts/{_seg(params['context'])}{suffix}",
                _pick(params, keys),
                params,
                credentials,
            )
            or {}
        )

    def _curate_context(self, params: dict, credentials: dict) -> dict:
        keys = ("force", "batch_size", "scope", "trigger", "model")
        return self._context_workflow("/curate", keys, params, credentials)

    def _delete_curated_sources(self, params: dict, credentials: dict) -> dict:
        _required(params, "sources")
        out = self._context_workflow(
            "/curate/delete-sources", ("sources",), params, credentials
        )
        return out or {"deleted": params["sources"]}

    def _optimize_context(self, params: dict, credentials: dict) -> dict:
        keys = (
            "eval_pass_rate_threshold",
            "retrieval_p90_latency_ms",
            "optimize_timeout_seconds",
            "max_iterations",
            "max_tool_turns",
            "models",
            "candidate_queries",
        )
        return self._context_workflow("/optimize", keys, params, credentials)

    def _explore_context(self, params: dict, credentials: dict) -> dict:
        return self._context_workflow("/explore", ("guide",), params, credentials)

    def _profile_context(self, params: dict, credentials: dict) -> dict:
        return self._context_workflow("/profile", ("manifest",), params, credentials)

    def _import_context_sources(self, params: dict, credentials: dict) -> dict:
        _required(params, "connector_id")
        keys = ("connector_id", "folder", "files", "item_type", "path")
        return self._context_workflow("/import", keys, params, credentials)

    def _upload_context_source(self, params: dict, credentials: dict) -> dict:
        for field in ("context", "file_name"):
            _required(params, field)
        http = self._nexus(params, credentials)
        resp = http.post(
            f"/contexts/{_seg(params['context'])}/import/upload",
            params=_pick(params, ("path",)),
            files={"file": (params["file_name"], _upload_bytes(params))},
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {}

    def _tree_list(self, prefix: str, params: dict, credentials: dict) -> dict:
        path = f"{prefix}/list"
        if params.get("path"):
            path = f"{path}/{_tree_path(params['path'])}"
        query = _pick(params, ("offset", "limit"))
        return self._nexus_get(path, params, credentials, query=query) or {}

    def _list_source_files(self, params: dict, credentials: dict) -> dict:
        _required(params, "context")
        prefix = f"/contexts/{_seg(params['context'])}/source"
        return self._tree_list(prefix, params, credentials)

    def _get_source_stats(self, params: dict, credentials: dict) -> dict:
        return self._context_get("/source/stats", params, credentials) or {}

    def _get_source_manifest(self, params: dict, credentials: dict) -> dict:
        return self._context_get("/source/manifest", params, credentials) or {}

    def _read_source_file(self, params: dict, credentials: dict) -> dict:
        for field in ("context", "path"):
            _required(params, field)
        ctx, path = _seg(params["context"]), _tree_path(params["path"])
        return self._nexus_read(
            f"/contexts/{ctx}/source/read/{path}", params, credentials
        )

    def _delete_source_file(self, params: dict, credentials: dict) -> dict:
        for field in ("context", "path"):
            _required(params, field)
        ctx, path = _seg(params["context"]), _tree_path(params["path"])
        http = self._nexus(params, credentials)
        resp = http.delete(
            f"/contexts/{ctx}/source/delete/{path}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {"deleted": True, "path": params["path"]}

    def _list_knowledge_files(self, params: dict, credentials: dict) -> dict:
        _required(params, "context")
        prefix = f"/contexts/{_seg(params['context'])}/knowledge"
        return self._tree_list(prefix, params, credentials)

    def _get_knowledge_stats(self, params: dict, credentials: dict) -> dict:
        return self._context_get("/knowledge/stats", params, credentials) or {}

    def _read_knowledge_file(self, params: dict, credentials: dict) -> dict:
        for field in ("context", "path"):
            _required(params, field)
        ctx, path = _seg(params["context"]), _tree_path(params["path"])
        return self._nexus_read(
            f"/contexts/{ctx}/knowledge/read/{path}", params, credentials
        )

    def _query_nexus(self, params: dict, credentials: dict) -> dict:
        _required(params, "ask")
        body = _pick(
            params,
            (
                "ask",
                "scope",
                "session_id",
                "previous_query_id",
                "workflow",
                "system_prompt",
                "guardrails",
                "shape",
                "model",
                "models",
                "tools",
                "background",
                "timeout_seconds",
                "max_steps",
                "thinking_level",
                "compose",
                "retrieval_only",
                "pointers_only",
                "chunks_only",
                "artifacts_only",
                "max_retrieved",
                "max_retrieved_chars",
                "comparison_group",
            ),
        )
        body["stream"] = False
        return self._nexus_send("POST", "/query", body, params, credentials) or {}

    def _describe_nexus_query(self, params: dict, credentials: dict) -> dict:
        _required(params, "query_id")
        return (
            self._nexus_get(f"/queries/{_seg(params['query_id'])}", params, credentials)
            or {}
        )

    def _cancel_nexus_query(self, params: dict, credentials: dict) -> dict:
        _required(params, "query_id")
        return (
            self._nexus_send(
                "POST",
                f"/queries/{_seg(params['query_id'])}/cancel",
                None,
                params,
                credentials,
            )
            or {}
        )

    def _get_nexus_query_trace(self, params: dict, credentials: dict) -> dict:
        _required(params, "query_id")
        return (
            self._nexus_get(
                f"/queries/{_seg(params['query_id'])}/trace", params, credentials
            )
            or {}
        )

    def _create_nexus_query_feedback(self, params: dict, credentials: dict) -> dict:
        for field in ("query_id", "rating"):
            _required(params, field)
        self._nexus_send(
            "POST",
            f"/queries/{_seg(params['query_id'])}/feedback",
            _pick(params, ("rating", "comment")),
            params,
            credentials,
        )
        return {"query_id": params["query_id"], "rating": params["rating"]}

    def _list_nexus_models(self, params: dict, credentials: dict) -> dict:
        return self._nexus_get("/models", params, credentials) or {}

    def _list_nexus_sessions(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("limit",))
        if params.get("queries_active") is not None:
            query["queries_active"] = str(bool(params["queries_active"])).lower()
        payload = self._nexus_get("/sessions", params, credentials, query=query) or {}
        return {
            "sessions": payload.get("sessions") or [],
            "queries_active": payload.get("queries_active"),
        }

    def _describe_nexus_session(self, params: dict, credentials: dict) -> dict:
        _required(params, "session_id")
        return (
            self._nexus_get(
                f"/sessions/{_seg(params['session_id'])}", params, credentials
            )
            or {}
        )

    def _delete_nexus_session(self, params: dict, credentials: dict) -> dict:
        _required(params, "session_id")
        http = self._nexus(params, credentials)
        resp = http.delete(
            f"/sessions/{_seg(params['session_id'])}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {"deleted": True}

    def _get_nexus_task_stats(self, params: dict, credentials: dict) -> dict:
        return self._nexus_get("/stats", params, credentials) or {}

    def _list_manifest_templates(self, params: dict, credentials: dict) -> dict:
        return self._nexus_get("/manifest/templates", params, credentials) or {}

    def _list_nexus_tasks(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params, ("workflow", "state", "context", "q", "limit", "page", "offset")
        )
        payload = self._nexus_get("/tasks", params, credentials, query=query) or {}
        return {
            "items": payload.get("items") or [],
            "total": payload.get("total"),
            "limit": payload.get("limit"),
            "offset": payload.get("offset"),
            "page": payload.get("page"),
            "pages": payload.get("pages"),
        }

    def _describe_nexus_task(self, params: dict, credentials: dict) -> dict:
        _required(params, "task_id")
        return (
            self._nexus_get(
                f"/tasks/{_seg(params['task_id'])}",
                params,
                credentials,
                query=_pick(params, ("steps_limit",)),
            )
            or {}
        )

    def _cancel_nexus_task(self, params: dict, credentials: dict) -> dict:
        _required(params, "task_id")
        body = _pick(params, ("reason", "target")) or None
        http = self._nexus(params, credentials)
        resp = http.delete(
            f"/tasks/{_seg(params['task_id'])}",
            json=body,
            headers=self._latest_headers(credentials, body=body is not None),
        )
        return self._json(resp) or {"cancelled": params["task_id"]}

    def _list_nexus_task_files(self, params: dict, credentials: dict) -> dict:
        _required(params, "task_id")
        prefix = f"/tasks/{_seg(params['task_id'])}/files"
        return self._tree_list(prefix, params, credentials)

    def _get_nexus_task_file_metadata(self, params: dict, credentials: dict) -> dict:
        for field in ("task_id", "path"):
            _required(params, field)
        task, path = _seg(params["task_id"]), _tree_path(params["path"])
        return (
            self._nexus_get(f"/tasks/{task}/files/metadata/{path}", params, credentials)
            or {}
        )

    def _read_nexus_task_file(self, params: dict, credentials: dict) -> dict:
        for field in ("task_id", "path"):
            _required(params, field)
        task, path = _seg(params["task_id"]), _tree_path(params["path"])
        return self._nexus_read(f"/tasks/{task}/files/read/{path}", params, credentials)

    def _delete_nexus_task_file(self, params: dict, credentials: dict) -> dict:
        for field in ("task_id", "path"):
            _required(params, field)
        task, path = _seg(params["task_id"]), _tree_path(params["path"])
        http = self._nexus(params, credentials)
        resp = http.delete(
            f"/tasks/{task}/files/delete/{path}",
            headers=self._latest_headers(credentials),
        )
        return self._json(resp) or {"deleted": True, "path": params["path"]}


# ---- module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _pick(params: dict, keys: tuple[str, ...]) -> dict:
    return {k: params[k] for k in keys if k in params and params[k] is not None}


def _seg(value: Any) -> str:
    text = str(value)
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _tree_path(value: Any) -> str:
    parts = str(value).strip("/").split("/")
    if any(part == "" for part in parts):
        raise ExecutionError(BAD_REQUEST, f"invalid file path: {value!r}")
    return "/".join(_seg(part) for part in parts)


def _upload_bytes(params: dict) -> bytes:
    content = _required(params, "content")
    if params.get("content_encoding") == "base64":
        try:
            return base64.b64decode(content, validate=True)
        except ValueError as e:
            raise ExecutionError(BAD_REQUEST, f"invalid base64 content: {e}") from e
    return str(content).encode("utf-8")


def _as_list(payload: Any) -> list:
    return payload if isinstance(payload, list) else []


def _page_query(params: dict) -> dict:
    query = _pick(params, ("limit",))
    if params.get("pagination_token"):
        query["paginationToken"] = params["pagination_token"]
    return query


def _list_shape(payload: Any) -> dict:
    payload = payload or {}
    return {"data": payload.get("data") or [], "pagination": payload.get("pagination")}
