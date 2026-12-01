"""Anthropic connector adapter — pure business logic, no gRPC/proto.

Mirrors the OpenAI connector structure (svc-ai-llm/connector-openai). Auth is a
static ``x-api-key`` header plus the pinned ``anthropic-version`` header. There
are no OAuth scopes; cost containment lives at the permissioning layer.

Plain JSON endpoints are declared in ``ROUTES``; endpoints with multipart
uploads, binary downloads, JSONL bodies, or Messages-specific body shaping keep
dedicated handlers.
"""

import base64
import json
import re
import string
from dataclasses import dataclass
from typing import Callable, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.anthropic.com/v1"
ANTHROPIC_VERSION = "2023-06-01"
MANAGED_AGENTS_BETA = "managed-agents-2026-04-01"
MEMORY_BETA = "agent-memory-2026-07-22"
DREAMING_BETA = "dreaming-2026-04-21"
TUNNELS_BETA = "mcp-tunnels-2026-06-22"
MAX_DOWNLOAD_BYTES = 10 * 1024 * 1024
DEFAULT_BATCH_RESULTS = 1000

_SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@-]{0,255}$")
_BETA_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*-[0-9]{4}-[0-9]{2}-[0-9]{2}$")
_QUERY_WIRE_NAMES = {
    "created_at_gt": "created_at[gt]",
    "created_at_gte": "created_at[gte]",
    "created_at_lt": "created_at[lt]",
    "created_at_lte": "created_at[lte]",
}
_CREDENTIAL_SECRET_KEYS = (
    "token",
    "access_token",
    "refresh_token",
    "client_secret",
    "secret_value",
)
_REPO_TOKEN_KEYS = ("authorization_token",)
_WORK_SECRET_KEYS = ("secret",)
_TUNNEL_TOKEN_KEYS = ("tunnel_token",)


def _scrub_deep(payload, keys):
    if isinstance(payload, list):
        return [_scrub_deep(item, keys) for item in payload]
    if isinstance(payload, dict):
        return {k: _scrub_deep(v, keys) for k, v in scrub.drop(payload, keys).items()}
    return payload


def _scrub_credentials(payload):
    # Vault credential auth carries write-only secrets (token, secret_value, client_secret, ...).
    return _scrub_deep(payload, _CREDENTIAL_SECRET_KEYS)


def _scrub_repo_tokens(payload):
    # github_repository session resources carry the repo authorization_token.
    return _scrub_deep(payload, _REPO_TOKEN_KEYS)


def _scrub_work_secrets(payload):
    # Self-hosted work items carry the worker session secret.
    return _scrub_deep(payload, _WORK_SECRET_KEYS)


def _scrub_tunnel_token(payload):
    # rotate_token returns the new tunnel connector token.
    return _scrub_deep(payload, _TUNNEL_TOKEN_KEYS)


def _segment(params: dict, key: str) -> str:
    value = params.get(key)
    if value is None or value == "":
        raise ExecutionError(BAD_REQUEST, f"{key} is required")
    value = str(value)
    if not _SEGMENT_RE.match(value):
        raise ExecutionError(BAD_REQUEST, f"{key} contains invalid characters")
    return quote(value, safe="")


def _query_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    return value


@dataclass(frozen=True)
class _Route:
    method: str
    path: str
    beta: Optional[str] = None
    query: tuple = ()
    body: tuple = ()
    required: tuple = ()
    list_key: Optional[str] = None
    shape: Optional[Callable] = None


_PAGE = ("limit", "page")
_MA = MANAGED_AGENTS_BETA
_AGENT_FIELDS = (
    "name",
    "model",
    "description",
    "system",
    "tools",
    "skills",
    "mcp_servers",
    "multiagent",
    "execution_identity",
    "metadata",
)
_DEPLOYMENT_FIELDS = (
    "name",
    "description",
    "agent",
    "environment_id",
    "schedule",
    "initial_events",
    "resources",
    "vault_ids",
    "budget",
    "metadata",
)
_USER_PROFILE_FIELDS = ("name", "access_type", "external_user_details", "metadata")

ROUTES: dict[str, _Route] = {
    # Message Batches
    "anthropic.list_message_batches": _Route(
        "GET",
        "/messages/batches",
        query=("limit", "before_id", "after_id"),
        list_key="batches",
    ),
    "anthropic.cancel_message_batch": _Route(
        "POST", "/messages/batches/{batch_id}/cancel"
    ),
    "anthropic.delete_message_batch": _Route("DELETE", "/messages/batches/{batch_id}"),
    # Files
    "anthropic.list_files": _Route(
        "GET", "/files", query=("limit", "page", "ids", "scope_id"), list_key="files"
    ),
    "anthropic.get_file": _Route("GET", "/files/{file_id}"),
    "anthropic.delete_file": _Route("DELETE", "/files/{file_id}"),
    # Skills
    "anthropic.list_skills": _Route(
        "GET", "/skills", query=(*_PAGE, "source"), list_key="skills"
    ),
    "anthropic.get_skill": _Route("GET", "/skills/{skill_id}"),
    "anthropic.delete_skill": _Route("DELETE", "/skills/{skill_id}"),
    "anthropic.list_skill_versions": _Route(
        "GET", "/skills/{skill_id}/versions", query=_PAGE, list_key="versions"
    ),
    "anthropic.get_skill_version": _Route(
        "GET", "/skills/{skill_id}/versions/{version}"
    ),
    "anthropic.delete_skill_version": _Route(
        "DELETE", "/skills/{skill_id}/versions/{version}"
    ),
    # Managed Agents: agents
    "anthropic.list_agents": _Route(
        "GET",
        "/agents",
        beta=_MA,
        query=(*_PAGE, "include_archived", "created_at_gte", "created_at_lte"),
        list_key="agents",
    ),
    "anthropic.get_agent": _Route(
        "GET", "/agents/{agent_id}", beta=_MA, query=("version",)
    ),
    "anthropic.create_agent": _Route(
        "POST", "/agents", beta=_MA, body=_AGENT_FIELDS, required=("name", "model")
    ),
    "anthropic.update_agent": _Route(
        "POST", "/agents/{agent_id}", beta=_MA, body=("version", *_AGENT_FIELDS)
    ),
    "anthropic.archive_agent": _Route("POST", "/agents/{agent_id}/archive", beta=_MA),
    "anthropic.list_agent_versions": _Route(
        "GET",
        "/agents/{agent_id}/versions",
        beta=_MA,
        query=_PAGE,
        list_key="versions",
    ),
    # Managed Agents: environments
    "anthropic.list_environments": _Route(
        "GET",
        "/environments",
        beta=_MA,
        query=(*_PAGE, "include_archived"),
        list_key="environments",
    ),
    "anthropic.get_environment": _Route(
        "GET", "/environments/{environment_id}", beta=_MA
    ),
    "anthropic.create_environment": _Route(
        "POST",
        "/environments",
        beta=_MA,
        body=("name", "description", "config", "scope", "metadata"),
        required=("name",),
    ),
    "anthropic.update_environment": _Route(
        "POST",
        "/environments/{environment_id}",
        beta=_MA,
        body=("name", "description", "config", "scope", "metadata"),
    ),
    "anthropic.delete_environment": _Route(
        "DELETE", "/environments/{environment_id}", beta=_MA
    ),
    "anthropic.archive_environment": _Route(
        "POST", "/environments/{environment_id}/archive", beta=_MA
    ),
    "anthropic.get_environment_work_stats": _Route(
        "GET", "/environments/{environment_id}/work/stats", beta=_MA
    ),
    "anthropic.stop_environment_work": _Route(
        "POST",
        "/environments/{environment_id}/work/{work_id}/stop",
        beta=_MA,
        body=("force",),
        shape=_scrub_work_secrets,
    ),
    "anthropic.list_environment_work": _Route(
        "GET",
        "/environments/{environment_id}/work",
        beta=_MA,
        query=_PAGE,
        list_key="work",
        shape=_scrub_work_secrets,
    ),
    "anthropic.get_environment_work": _Route(
        "GET",
        "/environments/{environment_id}/work/{work_id}",
        beta=_MA,
        shape=_scrub_work_secrets,
    ),
    "anthropic.update_environment_work": _Route(
        "POST",
        "/environments/{environment_id}/work/{work_id}",
        beta=_MA,
        body=("metadata",),
        required=("metadata",),
        shape=_scrub_work_secrets,
    ),
    # Managed Agents: sessions
    "anthropic.list_sessions": _Route(
        "GET",
        "/sessions",
        beta=_MA,
        query=(
            *_PAGE,
            "order",
            "agent_id",
            "agent_version",
            "deployment_id",
            "memory_store_id",
            "include_archived",
            "statuses",
            "created_at_gt",
            "created_at_gte",
            "created_at_lt",
            "created_at_lte",
        ),
        list_key="sessions",
        shape=_scrub_repo_tokens,
    ),
    "anthropic.get_session": _Route(
        "GET", "/sessions/{session_id}", beta=_MA, shape=_scrub_repo_tokens
    ),
    "anthropic.create_session": _Route(
        "POST",
        "/sessions",
        beta=_MA,
        body=(
            "agent",
            "environment_id",
            "title",
            "resources",
            "initial_events",
            "vault_ids",
            "budget",
            "metadata",
        ),
        required=("agent", "environment_id"),
        shape=_scrub_repo_tokens,
    ),
    "anthropic.update_session": _Route(
        "POST",
        "/sessions/{session_id}",
        beta=_MA,
        body=("title", "metadata", "agent", "budget", "vault_ids"),
        shape=_scrub_repo_tokens,
    ),
    "anthropic.delete_session": _Route("DELETE", "/sessions/{session_id}", beta=_MA),
    "anthropic.archive_session": _Route(
        "POST", "/sessions/{session_id}/archive", beta=_MA, shape=_scrub_repo_tokens
    ),
    "anthropic.list_session_events": _Route(
        "GET",
        "/sessions/{session_id}/events",
        beta=_MA,
        query=(
            *_PAGE,
            "order",
            "types",
            "created_at_gt",
            "created_at_gte",
            "created_at_lt",
            "created_at_lte",
        ),
        list_key="events",
    ),
    "anthropic.send_session_events": _Route(
        "POST",
        "/sessions/{session_id}/events",
        beta=_MA,
        body=("events",),
        required=("events",),
    ),
    "anthropic.list_session_threads": _Route(
        "GET",
        "/sessions/{session_id}/threads",
        beta=_MA,
        query=(*_PAGE, "statuses"),
        list_key="threads",
    ),
    "anthropic.get_session_thread": _Route(
        "GET", "/sessions/{session_id}/threads/{thread_id}", beta=_MA
    ),
    "anthropic.archive_session_thread": _Route(
        "POST", "/sessions/{session_id}/threads/{thread_id}/archive", beta=_MA
    ),
    "anthropic.list_session_thread_events": _Route(
        "GET",
        "/sessions/{session_id}/threads/{thread_id}/events",
        beta=_MA,
        query=_PAGE,
        list_key="events",
    ),
    "anthropic.list_session_resources": _Route(
        "GET",
        "/sessions/{session_id}/resources",
        beta=_MA,
        query=_PAGE,
        list_key="resources",
        shape=_scrub_repo_tokens,
    ),
    "anthropic.get_session_resource": _Route(
        "GET",
        "/sessions/{session_id}/resources/{resource_id}",
        beta=_MA,
        shape=_scrub_repo_tokens,
    ),
    "anthropic.add_session_resource": _Route(
        "POST",
        "/sessions/{session_id}/resources",
        beta=_MA,
        body=("type", "file_id", "mount_path"),
        required=("type", "file_id"),
        shape=_scrub_repo_tokens,
    ),
    "anthropic.update_session_resource": _Route(
        "POST",
        "/sessions/{session_id}/resources/{resource_id}",
        beta=_MA,
        body=("authorization_token",),
        required=("authorization_token",),
        shape=_scrub_repo_tokens,
    ),
    "anthropic.delete_session_resource": _Route(
        "DELETE", "/sessions/{session_id}/resources/{resource_id}", beta=_MA
    ),
    # Managed Agents: deployments
    "anthropic.list_deployments": _Route(
        "GET",
        "/deployments",
        beta=_MA,
        query=(
            *_PAGE,
            "agent_id",
            "status",
            "include_archived",
            "created_at_gte",
            "created_at_lte",
        ),
        list_key="deployments",
        shape=_scrub_repo_tokens,
    ),
    "anthropic.get_deployment": _Route(
        "GET", "/deployments/{deployment_id}", beta=_MA, shape=_scrub_repo_tokens
    ),
    "anthropic.create_deployment": _Route(
        "POST",
        "/deployments",
        beta=_MA,
        body=_DEPLOYMENT_FIELDS,
        required=("name", "agent", "environment_id", "initial_events"),
        shape=_scrub_repo_tokens,
    ),
    "anthropic.update_deployment": _Route(
        "POST",
        "/deployments/{deployment_id}",
        beta=_MA,
        body=_DEPLOYMENT_FIELDS,
        shape=_scrub_repo_tokens,
    ),
    "anthropic.pause_deployment": _Route(
        "POST",
        "/deployments/{deployment_id}/pause",
        beta=_MA,
        shape=_scrub_repo_tokens,
    ),
    "anthropic.unpause_deployment": _Route(
        "POST",
        "/deployments/{deployment_id}/unpause",
        beta=_MA,
        shape=_scrub_repo_tokens,
    ),
    "anthropic.archive_deployment": _Route(
        "POST",
        "/deployments/{deployment_id}/archive",
        beta=_MA,
        shape=_scrub_repo_tokens,
    ),
    "anthropic.run_deployment": _Route(
        "POST",
        "/deployments/{deployment_id}/run",
        beta=_MA,
        shape=_scrub_repo_tokens,
    ),
    "anthropic.list_deployment_runs": _Route(
        "GET",
        "/deployment_runs",
        beta=_MA,
        query=(
            *_PAGE,
            "deployment_id",
            "has_error",
            "trigger_type",
            "created_at_gt",
            "created_at_gte",
            "created_at_lt",
            "created_at_lte",
        ),
        list_key="deployment_runs",
    ),
    "anthropic.get_deployment_run": _Route(
        "GET", "/deployment_runs/{deployment_run_id}", beta=_MA
    ),
    # Managed Agents: vaults and credentials
    "anthropic.list_vaults": _Route(
        "GET",
        "/vaults",
        beta=_MA,
        query=(*_PAGE, "include_archived"),
        list_key="vaults",
    ),
    "anthropic.get_vault": _Route("GET", "/vaults/{vault_id}", beta=_MA),
    "anthropic.create_vault": _Route(
        "POST",
        "/vaults",
        beta=_MA,
        body=("display_name", "metadata"),
        required=("display_name",),
    ),
    "anthropic.update_vault": _Route(
        "POST", "/vaults/{vault_id}", beta=_MA, body=("display_name", "metadata")
    ),
    "anthropic.delete_vault": _Route("DELETE", "/vaults/{vault_id}", beta=_MA),
    "anthropic.archive_vault": _Route("POST", "/vaults/{vault_id}/archive", beta=_MA),
    "anthropic.list_vault_credentials": _Route(
        "GET",
        "/vaults/{vault_id}/credentials",
        beta=_MA,
        query=(*_PAGE, "include_archived"),
        list_key="credentials",
        shape=_scrub_credentials,
    ),
    "anthropic.get_vault_credential": _Route(
        "GET",
        "/vaults/{vault_id}/credentials/{credential_id}",
        beta=_MA,
        shape=_scrub_credentials,
    ),
    "anthropic.create_vault_credential": _Route(
        "POST",
        "/vaults/{vault_id}/credentials",
        beta=_MA,
        body=("display_name", "auth", "metadata"),
        required=("auth",),
        shape=_scrub_credentials,
    ),
    "anthropic.update_vault_credential": _Route(
        "POST",
        "/vaults/{vault_id}/credentials/{credential_id}",
        beta=_MA,
        body=("display_name", "auth", "metadata"),
        shape=_scrub_credentials,
    ),
    "anthropic.delete_vault_credential": _Route(
        "DELETE", "/vaults/{vault_id}/credentials/{credential_id}", beta=_MA
    ),
    "anthropic.archive_vault_credential": _Route(
        "POST",
        "/vaults/{vault_id}/credentials/{credential_id}/archive",
        beta=_MA,
        shape=_scrub_credentials,
    ),
    "anthropic.validate_vault_credential": _Route(
        "POST",
        "/vaults/{vault_id}/credentials/{credential_id}/mcp_oauth_validate",
        beta=_MA,
        shape=_scrub_credentials,
    ),
    # Managed Agents: memory stores
    "anthropic.list_memory_stores": _Route(
        "GET",
        "/memory_stores",
        beta=MEMORY_BETA,
        query=(*_PAGE, "include_archived", "created_at_gte", "created_at_lte"),
        list_key="memory_stores",
    ),
    "anthropic.get_memory_store": _Route(
        "GET", "/memory_stores/{memory_store_id}", beta=MEMORY_BETA
    ),
    "anthropic.create_memory_store": _Route(
        "POST",
        "/memory_stores",
        beta=MEMORY_BETA,
        body=("name", "description", "metadata"),
        required=("name",),
    ),
    "anthropic.update_memory_store": _Route(
        "POST",
        "/memory_stores/{memory_store_id}",
        beta=MEMORY_BETA,
        body=("name", "description", "metadata"),
    ),
    "anthropic.delete_memory_store": _Route(
        "DELETE", "/memory_stores/{memory_store_id}", beta=MEMORY_BETA
    ),
    "anthropic.archive_memory_store": _Route(
        "POST", "/memory_stores/{memory_store_id}/archive", beta=MEMORY_BETA
    ),
    "anthropic.list_memories": _Route(
        "GET",
        "/memory_stores/{memory_store_id}/memories",
        beta=MEMORY_BETA,
        query=(*_PAGE, "path_prefix", "depth", "view"),
        list_key="memories",
    ),
    "anthropic.get_memory": _Route(
        "GET",
        "/memory_stores/{memory_store_id}/memories/{memory_id}",
        beta=MEMORY_BETA,
        query=("view",),
    ),
    "anthropic.create_memory": _Route(
        "POST",
        "/memory_stores/{memory_store_id}/memories",
        beta=MEMORY_BETA,
        query=("view",),
        body=("path", "content"),
        required=("path", "content"),
    ),
    "anthropic.update_memory": _Route(
        "POST",
        "/memory_stores/{memory_store_id}/memories/{memory_id}",
        beta=MEMORY_BETA,
        query=("view",),
        body=("content", "path", "precondition"),
    ),
    "anthropic.delete_memory": _Route(
        "DELETE",
        "/memory_stores/{memory_store_id}/memories/{memory_id}",
        beta=MEMORY_BETA,
        query=("expected_content_sha256",),
    ),
    "anthropic.list_memory_versions": _Route(
        "GET",
        "/memory_stores/{memory_store_id}/memory_versions",
        beta=MEMORY_BETA,
        query=(
            *_PAGE,
            "memory_id",
            "operation",
            "session_id",
            "api_key_id",
            "service_account_id",
            "created_at_gte",
            "created_at_lte",
            "view",
        ),
        list_key="memory_versions",
    ),
    "anthropic.get_memory_version": _Route(
        "GET",
        "/memory_stores/{memory_store_id}/memory_versions/{version_id}",
        beta=MEMORY_BETA,
    ),
    "anthropic.redact_memory_version": _Route(
        "POST",
        "/memory_stores/{memory_store_id}/memory_versions/{version_id}/redact",
        beta=MEMORY_BETA,
    ),
    # Dreams
    "anthropic.list_dreams": _Route(
        "GET",
        "/dreams",
        beta=DREAMING_BETA,
        query=(
            *_PAGE,
            "include_archived",
            "statuses",
            "created_at_gt",
            "created_at_lt",
        ),
        list_key="dreams",
    ),
    "anthropic.get_dream": _Route("GET", "/dreams/{dream_id}", beta=DREAMING_BETA),
    "anthropic.create_dream": _Route(
        "POST",
        "/dreams",
        beta=DREAMING_BETA,
        body=("inputs", "model", "instructions", "output_behavior"),
        required=("inputs", "model"),
    ),
    "anthropic.cancel_dream": _Route(
        "POST", "/dreams/{dream_id}/cancel", beta=DREAMING_BETA
    ),
    "anthropic.archive_dream": _Route(
        "POST", "/dreams/{dream_id}/archive", beta=DREAMING_BETA
    ),
    # MCP tunnels
    "anthropic.list_tunnels": _Route(
        "GET",
        "/tunnels",
        beta=TUNNELS_BETA,
        query=(*_PAGE, "include_archived"),
        list_key="tunnels",
    ),
    "anthropic.get_tunnel": _Route("GET", "/tunnels/{tunnel_id}", beta=TUNNELS_BETA),
    "anthropic.create_tunnel": _Route(
        "POST", "/tunnels", beta=TUNNELS_BETA, body=("display_name",)
    ),
    "anthropic.archive_tunnel": _Route(
        "POST", "/tunnels/{tunnel_id}/archive", beta=TUNNELS_BETA
    ),
    "anthropic.rotate_tunnel_token": _Route(
        "POST",
        "/tunnels/{tunnel_id}/rotate_token",
        beta=TUNNELS_BETA,
        body=("reason",),
        shape=_scrub_tunnel_token,
    ),
    "anthropic.list_tunnel_certificates": _Route(
        "GET",
        "/tunnels/{tunnel_id}/certificates",
        beta=TUNNELS_BETA,
        query=(*_PAGE, "include_archived"),
        list_key="certificates",
    ),
    "anthropic.get_tunnel_certificate": _Route(
        "GET", "/tunnels/{tunnel_id}/certificates/{certificate_id}", beta=TUNNELS_BETA
    ),
    "anthropic.create_tunnel_certificate": _Route(
        "POST",
        "/tunnels/{tunnel_id}/certificates",
        beta=TUNNELS_BETA,
        body=("ca_certificate_pem",),
        required=("ca_certificate_pem",),
    ),
    "anthropic.archive_tunnel_certificate": _Route(
        "POST",
        "/tunnels/{tunnel_id}/certificates/{certificate_id}/archive",
        beta=TUNNELS_BETA,
    ),
    # User profiles
    "anthropic.list_user_profiles": _Route(
        "GET",
        "/user_profiles",
        query=(*_PAGE, "order", "order_by", "enforcement_status"),
        list_key="user_profiles",
    ),
    "anthropic.get_user_profile": _Route("GET", "/user_profiles/{user_profile_id}"),
    "anthropic.create_user_profile": _Route(
        "POST", "/user_profiles", body=_USER_PROFILE_FIELDS
    ),
    "anthropic.update_user_profile": _Route(
        "POST", "/user_profiles/{user_profile_id}", body=_USER_PROFILE_FIELDS
    ),
    "anthropic.delete_user_profile": _Route(
        "DELETE", "/user_profiles/{user_profile_id}"
    ),
    "anthropic.create_user_profile_action_url": _Route(
        "POST",
        "/user_profiles/{user_profile_id}/action_urls",
        body=("action",),
        required=("action",),
    ),
}

_PAGINATION_KEYS = ("has_more", "first_id", "last_id", "next_page", "prev_page")
_MESSAGE_OPTIONAL_FIELDS = (
    "system",
    "temperature",
    "top_p",
    "top_k",
    "tools",
    "tool_choice",
    "stop_sequences",
    "metadata",
    "thinking",
    "output_config",
    "cache_control",
    "container",
    "context_management",
    "mcp_servers",
    "diagnostics",
    "inference_geo",
    "service_tier",
    "speed",
)
_COUNT_TOKENS_OPTIONAL_FIELDS = (
    "system",
    "tools",
    "tool_choice",
    "thinking",
    "output_config",
    "cache_control",
    "context_management",
    "mcp_servers",
    "speed",
)


class AnthropicAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "anthropic.create_message": self._create_message,
            "anthropic.count_tokens": self._count_tokens,
            "anthropic.list_models": self._list_models,
            "anthropic.get_model": self._get_model,
            "anthropic.create_message_batch": self._create_message_batch,
            "anthropic.get_message_batch": self._get_message_batch,
            "anthropic.get_message_batch_results": self._get_message_batch_results,
            "anthropic.upload_file": self._upload_file,
            "anthropic.download_file": self._download_file,
            "anthropic.download_skill_version": self._download_skill_version,
            "anthropic.create_skill": self._create_skill,
            "anthropic.create_skill_version": self._create_skill_version,
        }
        handler = handlers.get(capability)
        if handler:
            return handler(params, credentials)
        route = ROUTES.get(capability)
        if route:
            return self._run_route(route, params, credentials)
        raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "anthropic.list_models", credentials, params={"limit": 1}
        )

    def _http(
        self, credentials: dict, beta: Optional[str] = None, multipart: bool = False
    ) -> tuple[HTTPClient, dict]:
        api_key = credentials.get("api_key") or credentials.get("access_token")
        if not api_key:
            raise ExecutionError(BAD_REQUEST, "api_key is required in credentials")
        headers = {
            "x-api-key": api_key,
            "anthropic-version": ANTHROPIC_VERSION,
        }
        if not multipart:
            headers["content-type"] = "application/json"
        if beta:
            headers["anthropic-beta"] = beta
        return self._http_factory(), headers

    def _run_route(self, route: _Route, params: dict, credentials: dict) -> dict:
        missing = [k for k in route.required if params.get(k) in (None, "", [])]
        if missing:
            raise ExecutionError(BAD_REQUEST, f"{', '.join(missing)} required")

        path_keys = [
            field for _, field, _, _ in string.Formatter().parse(route.path) if field
        ]
        path = route.path.format(**{k: _segment(params, k) for k in path_keys})

        query = {
            _QUERY_WIRE_NAMES.get(k, k): _query_value(params[k])
            for k in route.query
            if params.get(k) is not None
        }
        kwargs: dict = {"params": query or None}
        if route.method == "POST":
            kwargs["json"] = {
                k: params[k] for k in route.body if params.get(k) is not None
            }

        http, headers = self._http(credentials, beta=route.beta)
        resp = http.request(route.method, path, headers=headers, **kwargs)
        payload = resp.json() if resp.content else None

        if payload is None:
            if not path_keys:
                return {}
            result = {"id": params.get(path_keys[-1])}
            if route.method == "DELETE":
                result["deleted"] = True
            return result
        if route.shape:
            payload = route.shape(payload)
        if route.list_key:
            return self._shape_list(payload, route.list_key)
        return payload

    @staticmethod
    def _shape_list(payload, list_key: str) -> dict:
        if not isinstance(payload, dict):
            return {list_key: []}
        result: dict = {list_key: payload.get("data", [])}
        for key in _PAGINATION_KEYS:
            if key in payload:
                result[key] = payload[key]
        return result

    @staticmethod
    def _decode_base64(value, field: str) -> bytes:
        try:
            return base64.b64decode(value, validate=True)
        except (ValueError, TypeError) as exc:
            raise ExecutionError(BAD_REQUEST, f"{field} is not valid base64: {exc}")

    @staticmethod
    def _message_body(params: dict) -> dict:
        model = params.get("model")
        messages = params.get("messages")
        max_tokens = params.get("max_tokens")
        if not model or not messages or max_tokens is None:
            raise ExecutionError(
                BAD_REQUEST, "model, messages, and max_tokens are required"
            )

        body: dict = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "stream": False,
        }
        for key in _MESSAGE_OPTIONAL_FIELDS:
            if key in params and params[key] is not None:
                body[key] = params[key]
        return body

    def _messages_http(
        self, params: dict, credentials: dict
    ) -> tuple[HTTPClient, dict]:
        betas = params.get("betas") or []
        if not isinstance(betas, list):
            raise ExecutionError(BAD_REQUEST, "betas must be an array of strings")
        for beta in betas:
            if not isinstance(beta, str) or not _BETA_RE.match(beta):
                raise ExecutionError(BAD_REQUEST, f"invalid beta header: {beta!r}")
        http, headers = self._http(credentials, beta=",".join(betas) or None)
        profile_id = params.get("user_profile_id")
        if profile_id:
            if not _SEGMENT_RE.match(str(profile_id)):
                raise ExecutionError(
                    BAD_REQUEST, "user_profile_id contains invalid characters"
                )
            headers["anthropic-user-profile-id"] = str(profile_id)
        return http, headers

    def _binary(self, http: HTTPClient, path: str, headers: dict) -> dict:
        resp = http.get(path, headers=headers)
        content = resp.content or b""
        if len(content) > MAX_DOWNLOAD_BYTES:
            raise ExecutionError(
                BAD_REQUEST,
                f"file is {len(content)} bytes; downloads are capped at "
                f"{MAX_DOWNLOAD_BYTES} bytes",
            )
        return {
            "content_type": resp.headers.get("content-type", ""),
            "size_bytes": len(content),
            "content_base64": base64.b64encode(content).decode("ascii"),
        }

    # ── Capabilities ──────────────────────────────────────────────

    def _create_message(self, params: dict, credentials: dict) -> dict:
        body = self._message_body(params)
        http, headers = self._messages_http(params, credentials)
        return http.post_json("/messages", headers=headers, json=body)

    def _count_tokens(self, params: dict, credentials: dict) -> dict:
        # /messages/count_tokens accepts the same shape as /messages but ignores
        # max_tokens / stream. Build a minimal body without them.
        model = params.get("model")
        messages = params.get("messages")
        if not model or not messages:
            raise ExecutionError(BAD_REQUEST, "model and messages are required")
        body: dict = {"model": model, "messages": messages}
        for key in _COUNT_TOKENS_OPTIONAL_FIELDS:
            if key in params and params[key] is not None:
                body[key] = params[key]
        http, headers = self._messages_http(params, credentials)
        return http.post_json("/messages/count_tokens", headers=headers, json=body)

    def _list_models(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        query: dict = {}
        for key in ("limit", "before_id", "after_id"):
            if key in params and params[key] is not None:
                query[key] = params[key]
        payload = http.get_json("/models", headers=headers, params=query or None)
        return {"models": payload.get("data", []) if isinstance(payload, dict) else []}

    def _get_model(self, params: dict, credentials: dict) -> dict:
        model_id = _segment(params, "model_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/models/{model_id}", headers=headers)

    def _create_message_batch(self, params: dict, credentials: dict) -> dict:
        requests_list = params.get("requests")
        if not requests_list or not isinstance(requests_list, list):
            raise ExecutionError(
                BAD_REQUEST, "requests must be a non-empty array of batch entries"
            )
        http, headers = self._http(credentials)
        body = {"requests": requests_list}
        return http.post_json("/messages/batches", headers=headers, json=body)

    def _get_message_batch(self, params: dict, credentials: dict) -> dict:
        batch_id = _segment(params, "batch_id")
        http, headers = self._http(credentials)
        return http.get_json(f"/messages/batches/{batch_id}", headers=headers)

    def _get_message_batch_results(self, params: dict, credentials: dict) -> dict:
        batch_id = _segment(params, "batch_id")
        limit = params.get("limit")
        if limit is None:
            limit = DEFAULT_BATCH_RESULTS
        elif isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ExecutionError(BAD_REQUEST, "limit must be a positive integer")
        http, headers = self._http(credentials)
        resp = http.get(f"/messages/batches/{batch_id}/results", headers=headers)
        results: list = []
        size = 0
        truncated = False
        for line in (resp.text or "").splitlines():
            if not line.strip():
                continue
            size += len(line.encode("utf-8"))
            if len(results) >= limit or size > MAX_DOWNLOAD_BYTES:
                truncated = True
                break
            try:
                results.append(json.loads(line))
            except ValueError as exc:
                raise ExecutionError(
                    BAD_REQUEST, f"batch results line is not JSON: {exc}"
                )
        return {"results": results, "truncated": truncated}

    def _upload_file(self, params: dict, credentials: dict) -> dict:
        filename = params.get("filename")
        file_b64 = params.get("file_base64")
        if not filename or not file_b64:
            raise ExecutionError(BAD_REQUEST, "filename and file_base64 are required")
        file_bytes = self._decode_base64(file_b64, "file_base64")
        part = (
            (filename, file_bytes, params["mime_type"])
            if params.get("mime_type")
            else (filename, file_bytes)
        )
        data = {}
        if params.get("expires_in_seconds") is not None:
            data["expires_in_seconds"] = str(int(params["expires_in_seconds"]))
        http, headers = self._http(credentials, multipart=True)
        return http.post_json(
            "/files", headers=headers, files={"file": part}, data=data or None
        )

    def _download_file(self, params: dict, credentials: dict) -> dict:
        file_id = _segment(params, "file_id")
        http, headers = self._http(credentials)
        result = self._binary(http, f"/files/{file_id}/content", headers)
        return {"file_id": params["file_id"], **result}

    def _download_skill_version(self, params: dict, credentials: dict) -> dict:
        skill_id = _segment(params, "skill_id")
        version = _segment(params, "version")
        http, headers = self._http(credentials)
        result = self._binary(
            http, f"/skills/{skill_id}/versions/{version}/content", headers
        )
        return {"skill_id": params["skill_id"], "version": params["version"], **result}

    def _skill_files(self, params: dict) -> list:
        entries = params.get("files")
        if not entries or not isinstance(entries, list):
            raise ExecutionError(
                BAD_REQUEST, "files must be a non-empty array of {path, content_base64}"
            )
        parts = []
        for entry in entries:
            if not isinstance(entry, dict) or not entry.get("path"):
                raise ExecutionError(BAD_REQUEST, "each file needs a path")
            if entry.get("content_base64") is None:
                raise ExecutionError(
                    BAD_REQUEST, f"{entry['path']} is missing content_base64"
                )
            content = self._decode_base64(entry["content_base64"], entry["path"])
            parts.append(("files[]", (entry["path"], content)))
        return parts

    def _create_skill(self, params: dict, credentials: dict) -> dict:
        parts = self._skill_files(params)
        data = {}
        if params.get("display_name"):
            data["display_name"] = params["display_name"]
        http, headers = self._http(credentials, multipart=True)
        return http.post_json(
            "/skills", headers=headers, files=parts, data=data or None
        )

    def _create_skill_version(self, params: dict, credentials: dict) -> dict:
        skill_id = _segment(params, "skill_id")
        parts = self._skill_files(params)
        http, headers = self._http(credentials, multipart=True)
        return http.post_json(
            f"/skills/{skill_id}/versions", headers=headers, files=parts
        )
