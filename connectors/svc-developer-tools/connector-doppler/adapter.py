"""Doppler adapter — pure business logic for the Doppler REST API.

Covers the Doppler v3 REST API reachable with a workplace token: workplace,
activity logs, projects (members, roles, tags), environments, configs
(locking, inheritance, trusted IPs, logs), secrets, service tokens,
webhooks, integrations and syncs, users, groups, workplace roles, service
accounts (tokens, identities), and change requests with their policies.

Auth
----
``Authorization: Bearer <token>`` where ``<token>`` is a Doppler workplace,
service-account or personal token. Token prefix tells you the type:
``dp.sa.*`` (service account, recommended), ``dp.pt.*`` (personal),
``dp.st.*`` (service token bound to one config).

Credentials shape: ``{"service_account_token": "dp.sa..."}``. The frontend
field is labeled "service_account_token" per the provider config, but in
practice any of the three token prefixes is accepted by Doppler.

Wire quirks
-----------
- Doppler's REST endpoints use ``project`` and ``config`` as **query string
  params** on GETs/DELETEs, not path segments. POSTs that mutate take the
  same fields in the JSON body.
- ``update_secrets`` is a bulk upsert: missing keys are left alone, and
  setting a key to ``null`` deletes it. Operators that want "replace whole
  config" must explicitly list deletions.
- Secrets responses contain ``raw`` (literal) and ``computed`` (after
  Doppler reference resolution); the adapter returns both shapes.
- Service-account tokens cannot create new service accounts — only
  read/write within their scoped configs. That's a provider limit, not
  ours.

Response scrubbing
------------------
Doppler is a secrets store, so this is one of the cases the platform spec
calls out explicitly: per-capability allowlist for endpoints that
legitimately return secret values.

  - ``list_secrets`` / ``get_secret``: secret values pass through. These
    are the *product* of the capability; an agent granted them needs the
    values to do its job. Capability-level deny is the gate.
  - ``list_service_tokens``: token values are never returned by Doppler
    (only slugs/names/access). The adapter still scrubs any ``key`` /
    ``token`` fields defensively in case of upstream regression.

See ``specs/connector-response-scrubbing.md`` for the rule.

"""

from typing import Any, Optional
from urllib.parse import quote

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

BASE_URL = "https://api.doppler.com"


class DopplerAdapter:
    def __init__(self, session: Optional[requests.Session] = None) -> None:
        self.http = HTTPClient(base_url=BASE_URL, session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "doppler.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "doppler.list_workplace": self._list_workplace,
            "doppler.list_projects": self._list_projects,
            "doppler.get_project": self._get_project,
            "doppler.create_project": self._create_project,
            "doppler.delete_project": self._delete_project,
            "doppler.list_configs": self._list_configs,
            "doppler.get_config": self._get_config,
            "doppler.create_config": self._create_config,
            "doppler.clone_config": self._clone_config,
            "doppler.delete_config": self._delete_config,
            "doppler.list_secret_names": self._list_secret_names,
            "doppler.list_secrets": self._list_secrets,
            "doppler.get_secret": self._get_secret,
            "doppler.update_secrets": self._update_secrets,
            "doppler.list_secret_logs": self._list_secret_logs,
            "doppler.list_environments": self._list_environments,
            "doppler.list_service_tokens": self._list_service_tokens,
            "doppler.update_workplace": self._update_workplace,
            "doppler.get_me": self._get_me,
            "doppler.revoke_token": self._revoke_token,
            "doppler.list_activity_logs": self._list_activity_logs,
            "doppler.get_activity_log": self._get_activity_log,
            "doppler.update_project": self._update_project,
            "doppler.list_project_members": self._list_project_members,
            "doppler.get_project_member": self._get_project_member,
            "doppler.add_project_member": self._add_project_member,
            "doppler.update_project_member": self._update_project_member,
            "doppler.remove_project_member": self._remove_project_member,
            "doppler.list_project_roles": self._list_project_roles,
            "doppler.list_project_permissions": self._list_project_permissions,
            "doppler.get_project_role": self._get_project_role,
            "doppler.create_project_role": self._create_project_role,
            "doppler.update_project_role": self._update_project_role,
            "doppler.delete_project_role": self._delete_project_role,
            "doppler.list_project_tags": self._list_project_tags,
            "doppler.assign_project_tag": self._assign_project_tag,
            "doppler.unassign_project_tag": self._unassign_project_tag,
            "doppler.list_tags": self._list_tags,
            "doppler.get_tag": self._get_tag,
            "doppler.create_tag": self._create_tag,
            "doppler.update_tag": self._update_tag,
            "doppler.delete_tag": self._delete_tag,
            "doppler.get_environment": self._get_environment,
            "doppler.create_environment": self._create_environment,
            "doppler.update_environment": self._update_environment,
            "doppler.delete_environment": self._delete_environment,
            "doppler.update_config": self._update_config,
            "doppler.lock_config": self._lock_config,
            "doppler.unlock_config": self._unlock_config,
            "doppler.set_config_inheritable": self._set_config_inheritable,
            "doppler.set_config_inherits": self._set_config_inherits,
            "doppler.list_trusted_ips": self._list_trusted_ips,
            "doppler.add_trusted_ip": self._add_trusted_ip,
            "doppler.delete_trusted_ip": self._delete_trusted_ip,
            "doppler.get_config_log": self._get_config_log,
            "doppler.rollback_config_log": self._rollback_config_log,
            "doppler.delete_secret": self._delete_secret,
            "doppler.update_secret_note": self._update_secret_note,
            "doppler.change_secrets": self._change_secrets,
            "doppler.download_secrets": self._download_secrets,
            "doppler.share_secret": self._share_secret,
            "doppler.revoke_dynamic_secret_lease": self._revoke_dynamic_secret_lease,
            "doppler.delete_service_token": self._delete_service_token,
            "doppler.list_webhooks": self._list_webhooks,
            "doppler.get_webhook": self._get_webhook,
            "doppler.create_webhook": self._create_webhook,
            "doppler.update_webhook": self._update_webhook,
            "doppler.delete_webhook": self._delete_webhook,
            "doppler.enable_webhook": self._enable_webhook,
            "doppler.disable_webhook": self._disable_webhook,
            "doppler.list_integrations": self._list_integrations,
            "doppler.get_integration": self._get_integration,
            "doppler.get_integration_options": self._get_integration_options,
            "doppler.create_integration": self._create_integration,
            "doppler.update_integration": self._update_integration,
            "doppler.delete_integration": self._delete_integration,
            "doppler.list_integration_members": self._list_integration_members,
            "doppler.get_integration_member": self._get_integration_member,
            "doppler.add_integration_member": self._add_integration_member,
            "doppler.update_integration_member": self._update_integration_member,
            "doppler.remove_integration_member": self._remove_integration_member,
            "doppler.get_sync": self._get_sync,
            "doppler.create_sync": self._create_sync,
            "doppler.delete_sync": self._delete_sync,
            "doppler.list_users": self._list_users,
            "doppler.get_user": self._get_user,
            "doppler.update_user": self._update_user,
            "doppler.list_invites": self._list_invites,
            "doppler.list_groups": self._list_groups,
            "doppler.get_group": self._get_group,
            "doppler.create_group": self._create_group,
            "doppler.update_group": self._update_group,
            "doppler.delete_group": self._delete_group,
            "doppler.get_group_member": self._get_group_member,
            "doppler.add_group_member": self._add_group_member,
            "doppler.remove_group_member": self._remove_group_member,
            "doppler.list_workplace_roles": self._list_workplace_roles,
            "doppler.list_workplace_permissions": self._list_workplace_permissions,
            "doppler.get_workplace_role": self._get_workplace_role,
            "doppler.create_workplace_role": self._create_workplace_role,
            "doppler.update_workplace_role": self._update_workplace_role,
            "doppler.delete_workplace_role": self._delete_workplace_role,
            "doppler.list_service_accounts": self._list_service_accounts,
            "doppler.get_service_account": self._get_service_account,
            "doppler.create_service_account": self._create_service_account,
            "doppler.update_service_account": self._update_service_account,
            "doppler.delete_service_account": self._delete_service_account,
            "doppler.list_service_account_tokens": self._list_service_account_tokens,
            "doppler.get_service_account_token": self._get_service_account_token,
            "doppler.delete_service_account_token": self._delete_service_account_token,
            "doppler.get_service_account_identity": self._get_service_account_identity,
            "doppler.list_change_requests": self._list_change_requests,
            "doppler.get_change_request": self._get_change_request,
            "doppler.create_change_request": self._create_change_request,
            "doppler.update_change_request": self._update_change_request,
            "doppler.close_change_request": self._close_change_request,
            "doppler.get_change_request_unit": self._get_change_request_unit,
            "doppler.review_change_request_unit": self._review_change_request_unit,
            "doppler.apply_change_request_unit": self._apply_change_request_unit,
            "doppler.list_change_request_policies": self._list_change_request_policies,
            "doppler.get_change_request_policy": self._get_change_request_policy,
            "doppler.create_change_request_policy": self._create_change_request_policy,
            "doppler.update_change_request_policy": self._update_change_request_policy,
            "doppler.delete_change_request_policy": self._delete_change_request_policy,
            "doppler.list_service_account_identities": self._list_service_account_identities,
            "doppler.create_service_account_identity": self._create_service_account_identity,
            "doppler.update_service_account_identity": self._update_service_account_identity,
            "doppler.delete_service_account_identity": self._delete_service_account_identity,
            "doppler.update_change_request_assignees": self._update_change_request_assignees,
            "doppler.rescind_change_request_review": self._rescind_change_request_review,
            "doppler.update_change_request_unit_status": self._update_change_request_unit_status,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Auth / request plumbing --------------------------------------------

    def _headers(self, credentials: dict) -> dict:
        token = credentials.get("service_account_token")
        if not token:
            raise ExecutionError(
                BAD_REQUEST, "missing service_account_token in credentials"
            )
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def _get_json(
        self, path: str, credentials: dict, params: Optional[dict] = None
    ) -> Any:
        return self.http.get(
            path, headers=self._headers(credentials), params=params or {}
        ).json()

    def _post_json(
        self, path: str, credentials: dict, body: Optional[dict] = None
    ) -> Any:
        resp = self.http.post(path, headers=self._headers(credentials), json=body or {})
        return resp.json() if resp.content else {}

    def _delete_json(
        self,
        path: str,
        credentials: dict,
        params: Optional[dict] = None,
        body: Optional[dict] = None,
    ) -> Any:
        # Doppler DELETEs that take a body (e.g. /v3/projects/project) use
        # JSON; ones that take a query string don't. Support both.
        kw: dict = {"headers": self._headers(credentials)}
        if params:
            kw["params"] = params
        if body is not None:
            kw["json"] = body
        resp = self.http.delete(path, **kw)
        return resp.json() if resp.content else {}

    def _put_json(
        self,
        path: str,
        credentials: dict,
        body: Optional[dict] = None,
        params: Optional[dict] = None,
    ) -> Any:
        kw: dict = {"headers": self._headers(credentials), "json": body or {}}
        if params:
            kw["params"] = params
        resp = self.http.put(path, **kw)
        return resp.json() if resp.content else {}

    def _patch_json(
        self,
        path: str,
        credentials: dict,
        body: Optional[dict] = None,
        params: Optional[dict] = None,
    ) -> Any:
        kw: dict = {"headers": self._headers(credentials), "json": body or {}}
        if params:
            kw["params"] = params
        resp = self.http.patch(path, **kw)
        return resp.json() if resp.content else {}

    def _post_query(
        self,
        path: str,
        credentials: dict,
        params: dict,
        body: Optional[dict] = None,
    ) -> Any:
        resp = self.http.post(
            path,
            headers=self._headers(credentials),
            params=params,
            json=body or {},
        )
        return resp.json() if resp.content else {}

    @staticmethod
    def _require(params: dict, *names: str) -> None:
        for n in names:
            if not params.get(n):
                raise ExecutionError(BAD_REQUEST, f"{n} is required")

    @staticmethod
    def _seg(params: dict, name: str) -> str:
        value = params.get(name)
        if not value or not isinstance(value, str):
            raise ExecutionError(BAD_REQUEST, f"{name} is required")
        if value in (".", ".."):
            raise ExecutionError(BAD_REQUEST, f"{name} is not a valid identifier")
        return quote(value, safe="")

    @staticmethod
    def _pick(params: dict, *names: str) -> dict:
        return {n: params[n] for n in names if params.get(n) is not None}

    @staticmethod
    def _paging(params: dict) -> dict:
        return {k: params[k] for k in ("page", "per_page") if params.get(k)}

    @staticmethod
    def _qbool(value: Any) -> str:
        return "true" if value else "false"

    @staticmethod
    def _pc(params: dict) -> dict:
        return {"project": params["project"], "config": params["config"]}

    # -- Workplace -----------------------------------------------------------

    def _list_workplace(self, params: dict, credentials: dict) -> dict:
        data = self._get_json("/v3/workplace", credentials)
        wp = data.get("workplace") or {}
        return {
            "workplace": {
                "id": wp.get("id"),
                "name": wp.get("name"),
                "slug": wp.get("slug"),
                "billing_email": wp.get("billing_email"),
            }
        }

    # -- Projects ------------------------------------------------------------

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        q = {}
        if params.get("page"):
            q["page"] = params["page"]
        if params.get("per_page"):
            q["per_page"] = params["per_page"]
        if params.get("tags"):
            q["tags"] = ",".join(params["tags"])
        data = self._get_json("/v3/projects", credentials, params=q)
        projects = data.get("projects") or []
        return {
            "projects": [
                {
                    "id": p.get("id"),
                    "slug": p.get("slug"),
                    "name": p.get("name"),
                    "description": p.get("description"),
                    "created_at": p.get("created_at"),
                }
                for p in projects
            ]
        }

    def _get_project(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project")
        data = self._get_json(
            "/v3/projects/project", credentials, params={"project": params["project"]}
        )
        return {"project": data.get("project") or {}}

    def _create_project(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        body: dict = {"name": params["name"]}
        if params.get("description"):
            body["description"] = params["description"]
        data = self._post_json("/v3/projects", credentials, body=body)
        return {"project": data.get("project") or data}

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project")
        # Doppler accepts ``project`` in either query or body for DELETE;
        # body is the documented path.
        self._delete_json(
            "/v3/projects/project",
            credentials,
            body={"project": params["project"]},
        )
        return {"success": True, "project": params["project"]}

    # -- Configs -------------------------------------------------------------

    def _list_configs(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project")
        q: dict = {"project": params["project"]}
        if params.get("environment"):
            q["environment"] = params["environment"]
        if params.get("page"):
            q["page"] = params["page"]
        if params.get("per_page"):
            q["per_page"] = params["per_page"]
        data = self._get_json("/v3/configs", credentials, params=q)
        configs = data.get("configs") or []
        return {
            "configs": [
                {
                    "name": c.get("name"),
                    "project": c.get("project"),
                    "environment": c.get("environment"),
                    "root": c.get("root"),
                    "locked": c.get("locked"),
                    "created_at": c.get("created_at"),
                }
                for c in configs
            ]
        }

    def _get_config(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config")
        data = self._get_json(
            "/v3/configs/config",
            credentials,
            params={"project": params["project"], "config": params["config"]},
        )
        return {"config": data.get("config") or {}}

    def _create_config(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "environment", "name")
        body = {
            "project": params["project"],
            "environment": params["environment"],
            "name": params["name"],
        }
        data = self._post_json("/v3/configs", credentials, body=body)
        return {"config": data.get("config") or data}

    def _clone_config(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config", "name")
        body = {
            "project": params["project"],
            "config": params["config"],
            "name": params["name"],
        }
        data = self._post_json("/v3/configs/config/clone", credentials, body=body)
        return {"config": data.get("config") or data}

    def _delete_config(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config")
        self._delete_json("/v3/configs/config", credentials, params=self._pc(params))
        return {
            "success": True,
            "project": params["project"],
            "config": params["config"],
        }

    # -- Secrets -------------------------------------------------------------

    def _list_secret_names(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config")
        q: dict = {"project": params["project"], "config": params["config"]}
        for flag in ("include_dynamic_secrets", "include_managed_secrets"):
            if flag in params:
                q[flag] = self._qbool(params[flag])
        data = self._get_json("/v3/configs/config/secrets/names", credentials, params=q)
        names = data.get("names")
        if names is None:
            # Doppler also returns a dict-shaped ``secrets`` map; normalize.
            secrets = data.get("secrets") or {}
            names = list(secrets.keys()) if isinstance(secrets, dict) else []
        return {"names": names}

    def _list_secrets(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config")
        q: dict = {"project": params["project"], "config": params["config"]}
        for flag in ("include_dynamic_secrets", "include_managed_secrets"):
            if flag in params:
                q[flag] = self._qbool(params[flag])
        q.update(self._pick(params, "dynamic_secrets_ttl_sec"))
        if params.get("secrets"):
            q["secrets"] = ",".join(params["secrets"])
        data = self._get_json("/v3/configs/config/secrets", credentials, params=q)
        # Doppler is a secrets store. ``secrets`` here intentionally returns
        # the raw/computed values — that's the product of this capability.
        # Capability-level deny is the gate, not response scrubbing.
        return {"secrets": data.get("secrets") or {}}

    def _get_secret(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config", "name")
        q = {
            "project": params["project"],
            "config": params["config"],
            "name": params["name"],
        }
        data = self._get_json("/v3/configs/config/secret", credentials, params=q)
        # Per-capability secret-allowlist (see module docstring): value is
        # the product, not credential echo.
        return {
            "name": data.get("name") or params["name"],
            "value": data.get("value") or {},
        }

    def _update_secrets(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config")
        secrets = params.get("secrets")
        if not isinstance(secrets, dict):
            raise ExecutionError(BAD_REQUEST, "secrets must be an object")
        if params.get("change_requests"):
            raise ExecutionError(
                BAD_REQUEST,
                "change_requests is not supported; use create_change_request",
            )
        # update_secrets is destructive when callers pass null values
        # (Doppler interprets null as delete). Treat the whole capability as
        # destructive per the spec.
        body: dict = {
            "project": params["project"],
            "config": params["config"],
            "secrets": secrets,
        }
        data = self._post_json("/v3/configs/config/secrets", credentials, body=body)
        # Same allowlist rationale as list_secrets: this is a secrets-write
        # response, the resulting state includes values.
        return {"secrets": data.get("secrets") or {}}

    def _list_secret_logs(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config")
        q: dict = {"project": params["project"], "config": params["config"]}
        if params.get("page"):
            q["page"] = params["page"]
        if params.get("per_page"):
            q["per_page"] = params["per_page"]
        data = self._get_json("/v3/configs/config/logs", credentials, params=q)
        logs = data.get("logs") or []
        return {
            "logs": [
                {
                    "id": log.get("id"),
                    "text": log.get("text"),
                    "user": log.get("user"),
                    "config": log.get("config"),
                    "created_at": log.get("created_at"),
                }
                for log in logs
            ]
        }

    # -- Environments --------------------------------------------------------

    def _list_environments(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project")
        data = self._get_json(
            "/v3/environments", credentials, params={"project": params["project"]}
        )
        envs = data.get("environments") or []
        return {
            "environments": [
                {
                    "id": e.get("id"),
                    "slug": e.get("slug"),
                    "name": e.get("name"),
                    "created_at": e.get("created_at"),
                }
                for e in envs
            ]
        }

    # -- Service tokens ------------------------------------------------------

    def _list_service_tokens(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config")
        data = self._get_json(
            "/v3/configs/config/tokens",
            credentials,
            params={"project": params["project"], "config": params["config"]},
        )
        tokens = data.get("tokens") or []
        # Defensive: Doppler documents that the token value (``key``) is only
        # returned at creation time, but scrub here in case of upstream
        # regression. The slug/name/access fields are the legitimate product.
        return {
            "tokens": [scrub.drop(t, ["key", "token", "access_token"]) for t in tokens]
        }

    # -- Workplace settings & auth -------------------------------------------

    def _update_workplace(self, params: dict, credentials: dict) -> dict:
        body = self._pick(params, "name", "billing_email", "security_email")
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "provide name, billing_email or security_email"
            )
        data = self._post_json("/v3/workplace", credentials, body=body)
        return {"workplace": data.get("workplace") or {}}

    def _get_me(self, params: dict, credentials: dict) -> dict:
        data = self._get_json("/v3/me", credentials)
        # token_preview is a truncated preview; drop any full token echo.
        return {"me": scrub.drop(data, ["token", "key"])}

    def _revoke_token(self, params: dict, credentials: dict) -> dict:
        self._require(params, "token")
        self._post_json("/v3/auth/revoke", credentials, body={"token": params["token"]})
        return {"success": True}

    # -- Activity logs -------------------------------------------------------

    def _list_activity_logs(self, params: dict, credentials: dict) -> dict:
        data = self._get_json("/v3/logs", credentials, params=self._paging(params))
        return {"logs": data.get("logs") or [], "page": data.get("page")}

    def _get_activity_log(self, params: dict, credentials: dict) -> dict:
        self._require(params, "log")
        data = self._get_json(
            "/v3/logs/log", credentials, params={"log": params["log"]}
        )
        return {"log": data.get("log") or {}}

    # -- Projects (extended) -------------------------------------------------

    def _update_project(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "name")
        body = {"project": params["project"], "name": params["name"]}
        if params.get("description") is not None:
            body["description"] = params["description"]
        data = self._post_json("/v3/projects/project", credentials, body=body)
        return {"project": data.get("project") or {}}

    def _member_path(self, params: dict) -> str:
        return f"{self._seg(params, 'member_type')}/{self._seg(params, 'member_slug')}"

    def _list_project_members(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project")
        q = {"project": params["project"], **self._paging(params)}
        data = self._get_json("/v3/projects/project/members", credentials, params=q)
        return {"members": data.get("members") or []}

    def _get_project_member(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project")
        data = self._get_json(
            f"/v3/projects/project/members/member/{self._member_path(params)}",
            credentials,
            params={"project": params["project"]},
        )
        return {"member": data.get("member") or {}}

    def _add_project_member(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "member_type", "member_slug")
        body = {"type": params["member_type"], "slug": params["member_slug"]}
        body.update(self._pick(params, "role", "environments"))
        data = self._post_query(
            "/v3/projects/project/members",
            credentials,
            {"project": params["project"]},
            body,
        )
        return {"member": data.get("member") or {}}

    def _update_project_member(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project")
        path = f"/v3/projects/project/members/member/{self._member_path(params)}"
        body = self._pick(params, "role", "environments")
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide role or environments")
        data = self._patch_json(
            path, credentials, body=body, params={"project": params["project"]}
        )
        return {"member": data.get("member") or {}}

    def _remove_project_member(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project")
        path = f"/v3/projects/project/members/member/{self._member_path(params)}"
        self._delete_json(path, credentials, params={"project": params["project"]})
        return {"success": True}

    # -- Project roles -------------------------------------------------------

    def _list_project_roles(self, params: dict, credentials: dict) -> dict:
        data = self._get_json("/v3/projects/roles", credentials)
        return {"roles": data.get("roles") or []}

    def _list_project_permissions(self, params: dict, credentials: dict) -> dict:
        data = self._get_json("/v3/projects/permissions", credentials)
        return {"permissions": data.get("permissions") or []}

    def _get_project_role(self, params: dict, credentials: dict) -> dict:
        role = self._seg(params, "role")
        data = self._get_json(f"/v3/projects/roles/role/{role}", credentials)
        return {"role": data.get("role") or {}}

    def _create_project_role(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        if not isinstance(params.get("permissions"), list):
            raise ExecutionError(BAD_REQUEST, "permissions must be an array")
        body = {"name": params["name"], "permissions": params["permissions"]}
        data = self._post_json("/v3/projects/roles", credentials, body=body)
        return {"role": data.get("role") or {}}

    def _update_project_role(self, params: dict, credentials: dict) -> dict:
        role = self._seg(params, "role")
        body = self._pick(params, "name", "permissions")
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide name or permissions")
        data = self._patch_json(f"/v3/projects/roles/role/{role}", credentials, body)
        return {"role": data.get("role") or {}}

    def _delete_project_role(self, params: dict, credentials: dict) -> dict:
        role = self._seg(params, "role")
        self._delete_json(f"/v3/projects/roles/role/{role}", credentials)
        return {"success": True, "role": params["role"]}

    # -- Project tags --------------------------------------------------------

    def _list_project_tags(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project")
        data = self._get_json(
            "/v3/projects/project/tags",
            credentials,
            params={"project": params["project"]},
        )
        return {"tags": data.get("tags") or []}

    def _assign_project_tag(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "tag")
        data = self._post_query(
            "/v3/projects/project/tags",
            credentials,
            {"project": params["project"]},
            {"tag": params["tag"]},
        )
        return {"tag": data.get("tag") or {}}

    def _unassign_project_tag(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project")
        tag = self._seg(params, "tag")
        self._delete_json(
            f"/v3/projects/project/tags/tag/{tag}",
            credentials,
            params={"project": params["project"]},
        )
        return {"success": True}

    # -- Workplace tags ------------------------------------------------------

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        data = self._get_json("/v3/workplace/tags", credentials)
        return {"tags": data.get("tags") or []}

    def _get_tag(self, params: dict, credentials: dict) -> dict:
        tag = self._seg(params, "tag")
        data = self._get_json(f"/v3/workplace/tags/tag/{tag}", credentials)
        return {"tag": data.get("tag") or {}}

    def _create_tag(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        body = self._pick(params, "name", "color", "slug")
        data = self._post_json("/v3/workplace/tags", credentials, body=body)
        return {"tag": data.get("tag") or {}}

    def _update_tag(self, params: dict, credentials: dict) -> dict:
        tag = self._seg(params, "tag")
        body = self._pick(params, "name", "color")
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide name or color")
        data = self._patch_json(f"/v3/workplace/tags/tag/{tag}", credentials, body)
        return {"tag": data.get("tag") or {}}

    def _delete_tag(self, params: dict, credentials: dict) -> dict:
        tag = self._seg(params, "tag")
        self._delete_json(f"/v3/workplace/tags/tag/{tag}", credentials)
        return {"success": True, "tag": params["tag"]}

    # -- Environments (extended) ---------------------------------------------

    def _env_query(self, params: dict) -> dict:
        self._require(params, "project", "environment")
        return {"project": params["project"], "environment": params["environment"]}

    def _get_environment(self, params: dict, credentials: dict) -> dict:
        data = self._get_json(
            "/v3/environments/environment", credentials, params=self._env_query(params)
        )
        return {"environment": data.get("environment") or {}}

    def _create_environment(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "name", "slug")
        body = self._pick(params, "name", "slug", "personal_configs")
        data = self._post_query(
            "/v3/environments", credentials, {"project": params["project"]}, body
        )
        return {"environment": data.get("environment") or {}}

    def _update_environment(self, params: dict, credentials: dict) -> dict:
        q = self._env_query(params)
        body = self._pick(params, "name", "slug", "personal_configs")
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide name, slug or personal_configs")
        data = self._put_json(
            "/v3/environments/environment", credentials, body=body, params=q
        )
        return {"environment": data.get("environment") or {}}

    def _delete_environment(self, params: dict, credentials: dict) -> dict:
        q = self._env_query(params)
        self._delete_json("/v3/environments/environment", credentials, params=q)
        return {"success": True, **q}

    # -- Configs (extended) --------------------------------------------------

    def _update_config(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config", "name")
        body = {**self._pc(params), "name": params["name"]}
        data = self._post_json("/v3/configs/config", credentials, body=body)
        return {"config": data.get("config") or {}}

    def _lock_config(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config")
        data = self._post_json(
            "/v3/configs/config/lock", credentials, body=self._pc(params)
        )
        return {"config": data.get("config") or {}}

    def _unlock_config(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config")
        data = self._post_json(
            "/v3/configs/config/unlock", credentials, body=self._pc(params)
        )
        return {"config": data.get("config") or {}}

    def _set_config_inheritable(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config")
        if not isinstance(params.get("inheritable"), bool):
            raise ExecutionError(BAD_REQUEST, "inheritable must be a boolean")
        body = {**self._pc(params), "inheritable": params["inheritable"]}
        data = self._post_json("/v3/configs/config/inheritable", credentials, body=body)
        return {"config": data.get("config") or {}}

    def _set_config_inherits(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config")
        inherits = params.get("inherits")
        if not isinstance(inherits, list):
            raise ExecutionError(BAD_REQUEST, "inherits must be an array")
        body = {**self._pc(params), "inherits": inherits}
        data = self._post_json("/v3/configs/config/inherits", credentials, body=body)
        return {"config": data.get("config") or {}}

    def _list_trusted_ips(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config")
        data = self._get_json(
            "/v3/configs/config/trusted_ips", credentials, params=self._pc(params)
        )
        return {"ips": data.get("ips") or []}

    def _add_trusted_ip(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config", "ip")
        self._post_query(
            "/v3/configs/config/trusted_ips",
            credentials,
            self._pc(params),
            {"ip": params["ip"]},
        )
        return {"success": True, "ip": params["ip"]}

    def _delete_trusted_ip(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config", "ip")
        self._delete_json(
            "/v3/configs/config/trusted_ips",
            credentials,
            params=self._pc(params),
            body={"ip": params["ip"]},
        )
        return {"success": True, "ip": params["ip"]}

    def _get_config_log(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config", "log")
        q = {**self._pc(params), "log": params["log"]}
        data = self._get_json("/v3/configs/config/logs/log", credentials, params=q)
        return {"log": self._config_log(data.get("log") or {})}

    def _rollback_config_log(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config", "log")
        q = {**self._pc(params), "log": params["log"]}
        data = self._post_query("/v3/configs/config/logs/log/rollback", credentials, q)
        return {"log": self._config_log(data.get("log") or {})}

    @staticmethod
    def _config_log(log: dict) -> dict:
        # diff entries carry the added/removed secret values; keep names only.
        diff = [
            {
                "name": d.get("name"),
                "added": "added" in d,
                "removed": "removed" in d,
            }
            for d in log.get("diff") or []
            if isinstance(d, dict)
        ]
        return {
            "id": log.get("id"),
            "text": log.get("text"),
            "rollback": log.get("rollback"),
            "user": log.get("user"),
            "project": log.get("project"),
            "environment": log.get("environment"),
            "config": log.get("config"),
            "created_at": log.get("created_at"),
            "diff": diff,
        }

    # -- Secrets (extended) --------------------------------------------------

    def _delete_secret(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config", "name")
        q = {**self._pc(params), "name": params["name"]}
        self._delete_json("/v3/configs/config/secret", credentials, params=q)
        return {"success": True, "name": params["name"]}

    def _update_secret_note(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "secret")
        if not isinstance(params.get("note"), str):
            raise ExecutionError(BAD_REQUEST, "note is required")
        data = self._post_query(
            "/v3/projects/project/note",
            credentials,
            {"project": params["project"]},
            {"secret": params["secret"], "note": params["note"]},
        )
        return {
            "secret": data.get("secret") or params["secret"],
            "note": data.get("note"),
        }

    def _change_secrets(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config")
        changes = params.get("changes")
        if not isinstance(changes, list) or not changes:
            raise ExecutionError(BAD_REQUEST, "changes must be a non-empty array")
        body = {**self._pc(params), "change_requests": changes}
        data = self._post_json("/v3/configs/config/secrets", credentials, body=body)
        # Write result echoes the resulting secret state; values are the product.
        return {"secrets": data.get("secrets") or {}}

    def _download_secrets(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config")
        fmt = params.get("format") or "json"
        q: dict = {**self._pc(params), "format": fmt}
        q.update(self._pick(params, "name_transformer", "dynamic_secrets_ttl_sec"))
        if "include_dynamic_secrets" in params:
            q["include_dynamic_secrets"] = self._qbool(
                params["include_dynamic_secrets"]
            )
        if params.get("secrets"):
            q["secrets"] = ",".join(params["secrets"])
        resp = self.http.get(
            "/v3/configs/config/secrets/download",
            headers=self._headers(credentials),
            params=q,
        )
        # Secret values are the product of this capability, as with list_secrets.
        if fmt in ("json", "dotnet-json"):
            return {"format": fmt, "secrets": resp.json() if resp.content else {}}
        return {"format": fmt, "content": resp.text}

    def _share_secret(self, params: dict, credentials: dict) -> dict:
        self._require(params, "secret")
        if params.get("expire_views") == 0:
            raise ExecutionError(BAD_REQUEST, "expire_views must be 1 to 50, or -1")
        body = {"secret": params["secret"]}
        body.update(self._pick(params, "expire_views", "expire_days"))
        data = self._post_json("/v1/share/secrets/plain", credentials, body=body)
        # The share link and its password are the product; the secret is not echoed.
        return {
            "url": data.get("url"),
            "authenticated_url": data.get("authenticated_url"),
            "password": data.get("password"),
        }

    def _revoke_dynamic_secret_lease(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config", "dynamic_secret", "lease")
        body = {
            **self._pc(params),
            "dynamic_secret": params["dynamic_secret"],
            "slug": params["lease"],
        }
        self._delete_json(
            "/v3/configs/config/dynamic_secrets/dynamic_secret/leases/lease",
            credentials,
            body=body,
        )
        return {"success": True, "lease": params["lease"]}

    # -- Service tokens (extended) -------------------------------------------

    def _delete_service_token(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config", "slug")
        body = {**self._pc(params), "slug": params["slug"]}
        self._delete_json("/v3/configs/config/tokens/token", credentials, body=body)
        return {"success": True, "slug": params["slug"]}

    # -- Webhooks ------------------------------------------------------------

    @staticmethod
    def _scrub_webhook(hook: Any) -> Any:
        # secret is the request-signing key; authentication holds bearer/basic creds.
        hook = scrub.drop(hook, ["secret"])
        if isinstance(hook, dict) and isinstance(hook.get("authentication"), dict):
            hook = {
                **hook,
                "authentication": scrub.drop(
                    hook["authentication"], ["token", "password"]
                ),
            }
        return hook

    def _webhook_query(self, params: dict) -> dict:
        self._require(params, "project")
        return {"project": params["project"]}

    def _webhook_body(self, params: dict, *extra: str) -> dict:
        body = self._pick(params, "url", "secret", "payload", "name", *extra)
        auth = params.get("authentication")
        if auth is not None:
            if not isinstance(auth, dict):
                raise ExecutionError(BAD_REQUEST, "authentication must be an object")
            body["authentication"] = auth
        if params.get("enable_configs") is not None:
            body["enableConfigs"] = params["enable_configs"]
        if params.get("disable_configs") is not None:
            body["disableConfigs"] = params["disable_configs"]
        return body

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        data = self._get_json(
            "/v3/webhooks", credentials, params=self._webhook_query(params)
        )
        return {
            "webhooks": [self._scrub_webhook(w) for w in data.get("webhooks") or []]
        }

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        q = self._webhook_query(params)
        slug = self._seg(params, "webhook")
        data = self._get_json(f"/v3/webhooks/webhook/{slug}", credentials, params=q)
        return {"webhook": self._scrub_webhook(data.get("webhook") or {})}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        q = self._webhook_query(params)
        self._require(params, "url")
        data = self._post_query(
            "/v3/webhooks", credentials, q, self._webhook_body(params)
        )
        return {"webhook": self._scrub_webhook(data.get("webhook") or data)}

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        q = self._webhook_query(params)
        slug = self._seg(params, "webhook")
        body = self._webhook_body(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        data = self._patch_json(
            f"/v3/webhooks/webhook/{slug}", credentials, body=body, params=q
        )
        return {"webhook": self._scrub_webhook(data.get("webhook") or data)}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        q = self._webhook_query(params)
        slug = self._seg(params, "webhook")
        self._delete_json(f"/v3/webhooks/webhook/{slug}", credentials, params=q)
        return {"success": True, "webhook": params["webhook"]}

    def _enable_webhook(self, params: dict, credentials: dict) -> dict:
        q = self._webhook_query(params)
        slug = self._seg(params, "webhook")
        data = self._post_query(f"/v3/webhooks/webhook/{slug}/enable", credentials, q)
        return {"webhook": self._scrub_webhook(data.get("webhook") or data)}

    def _disable_webhook(self, params: dict, credentials: dict) -> dict:
        q = self._webhook_query(params)
        slug = self._seg(params, "webhook")
        data = self._post_query(f"/v3/webhooks/webhook/{slug}/disable", credentials, q)
        return {"webhook": self._scrub_webhook(data.get("webhook") or data)}

    # -- Integrations & syncs ------------------------------------------------

    @staticmethod
    def _scrub_integration(item: Any) -> Any:
        # data carries the third-party credentials supplied at creation.
        return scrub.drop(item, ["data", "credentials"])

    def _integration_query(self, params: dict) -> dict:
        self._require(params, "integration")
        return {"integration": params["integration"]}

    def _list_integrations(self, params: dict, credentials: dict) -> dict:
        data = self._get_json("/v3/integrations", credentials)
        return {
            "integrations": [
                self._scrub_integration(i) for i in data.get("integrations") or []
            ]
        }

    def _get_integration(self, params: dict, credentials: dict) -> dict:
        data = self._get_json(
            "/v3/integrations/integration",
            credentials,
            params=self._integration_query(params),
        )
        return {"integration": self._scrub_integration(data.get("integration") or {})}

    def _get_integration_options(self, params: dict, credentials: dict) -> dict:
        data = self._get_json(
            "/v3/integrations/integration/options",
            credentials,
            params=self._integration_query(params),
        )
        return {"options": data}

    def _create_integration(self, params: dict, credentials: dict) -> dict:
        self._require(params, "type", "name")
        body = self._pick(params, "type", "name", "data")
        data = self._post_json("/v3/integrations", credentials, body=body)
        return {"integration": self._scrub_integration(data.get("integration") or {})}

    def _update_integration(self, params: dict, credentials: dict) -> dict:
        q = self._integration_query(params)
        body = self._pick(params, "name", "data")
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide name or data")
        data = self._put_json(
            "/v3/integrations/integration", credentials, body=body, params=q
        )
        return {"integration": self._scrub_integration(data.get("integration") or {})}

    def _delete_integration(self, params: dict, credentials: dict) -> dict:
        q = self._integration_query(params)
        self._delete_json("/v3/integrations/integration", credentials, params=q)
        return {"success": True, "integration": params["integration"]}

    def _list_integration_members(self, params: dict, credentials: dict) -> dict:
        q = {**self._integration_query(params), **self._paging(params)}
        data = self._get_json(
            "/v3/integrations/integration/members", credentials, params=q
        )
        return {"members": data.get("members") or []}

    def _get_integration_member(self, params: dict, credentials: dict) -> dict:
        q = self._integration_query(params)
        data = self._get_json(
            "/v3/workplace/integrations/integration/members/"
            f"{self._member_path(params)}",
            credentials,
            params=q,
        )
        return {"member": data.get("member") or {}}

    def _add_integration_member(self, params: dict, credentials: dict) -> dict:
        q = self._integration_query(params)
        self._require(params, "member_type", "member_slug", "role")
        body = {
            "type": params["member_type"],
            "slug": params["member_slug"],
            "role": params["role"],
        }
        data = self._post_query(
            "/v3/integrations/integration/members", credentials, q, body
        )
        return {"member": data.get("member") or {}}

    def _update_integration_member(self, params: dict, credentials: dict) -> dict:
        q = self._integration_query(params)
        self._require(params, "role")
        data = self._patch_json(
            f"/v3/integrations/integration/members/{self._member_path(params)}",
            credentials,
            body={"role": params["role"]},
            params=q,
        )
        return {"member": data.get("member") or {}}

    def _remove_integration_member(self, params: dict, credentials: dict) -> dict:
        q = self._integration_query(params)
        self._delete_json(
            "/v3/workplace/integrations/integration/members/"
            f"{self._member_path(params)}",
            credentials,
            params=q,
        )
        return {"success": True}

    def _get_sync(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config", "sync")
        q = {**self._pc(params), "sync": params["sync"]}
        data = self._get_json("/v3/configs/config/syncs/sync", credentials, params=q)
        return {"sync": data.get("sync") or {}}

    def _create_sync(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config", "integration")
        if not isinstance(params.get("data"), dict):
            raise ExecutionError(BAD_REQUEST, "data must be an object")
        body = self._pick(
            params, "integration", "data", "import_option", "await_initial_sync"
        )
        data = self._post_query(
            "/v3/configs/config/syncs", credentials, self._pc(params), body
        )
        return {"sync": data.get("sync") or {}}

    def _delete_sync(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "config", "sync")
        q = {
            **self._pc(params),
            "sync": params["sync"],
            "delete_from_target": self._qbool(params.get("delete_from_target")),
        }
        self._delete_json("/v3/configs/config/syncs/sync", credentials, params=q)
        return {"success": True, "sync": params["sync"]}

    # -- Workplace users & invites -------------------------------------------

    def _list_users(self, params: dict, credentials: dict) -> dict:
        q = self._pick(params, "page", "email")
        data = self._get_json("/v3/workplace/users", credentials, params=q)
        return {"users": data.get("workplace_users") or [], "page": data.get("page")}

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user = self._seg(params, "user")
        data = self._get_json(f"/v3/workplace/users/{user}", credentials)
        return {"user": data.get("workplace_user") or {}}

    def _update_user(self, params: dict, credentials: dict) -> dict:
        user = self._seg(params, "user")
        self._require(params, "access")
        data = self._patch_json(
            f"/v3/workplace/users/{user}", credentials, {"access": params["access"]}
        )
        return {"user": data.get("workplace_user") or {}}

    def _list_invites(self, params: dict, credentials: dict) -> dict:
        data = self._get_json(
            "/v3/workplace/invites", credentials, params=self._paging(params)
        )
        return {"invites": data.get("invites") or []}

    # -- Groups --------------------------------------------------------------

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        data = self._get_json(
            "/v3/workplace/groups", credentials, params=self._paging(params)
        )
        return {"groups": data.get("groups") or []}

    def _get_group(self, params: dict, credentials: dict) -> dict:
        group = self._seg(params, "group")
        data = self._get_json(f"/v3/workplace/groups/group/{group}", credentials)
        return {"group": data.get("group") or {}}

    def _create_group(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        body = self._pick(params, "name", "default_project_role")
        data = self._post_json("/v3/workplace/groups", credentials, body=body)
        return {"group": data.get("group") or {}}

    def _update_group(self, params: dict, credentials: dict) -> dict:
        group = self._seg(params, "group")
        body = self._pick(params, "name", "default_project_role")
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide name or default_project_role")
        data = self._patch_json(
            f"/v3/workplace/groups/group/{group}", credentials, body
        )
        return {"group": data.get("group") or {}}

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        group = self._seg(params, "group")
        self._delete_json(f"/v3/workplace/groups/group/{group}", credentials)
        return {"success": True, "group": params["group"]}

    def _get_group_member(self, params: dict, credentials: dict) -> dict:
        group = self._seg(params, "group")
        user = self._seg(params, "user")
        resp = self.http.get(
            f"/v3/workplace/groups/group/{group}/members/workplace_user/{user}",
            headers=self._headers(credentials),
        )
        return {"is_member": True, **(resp.json() if resp.content else {})}

    def _add_group_member(self, params: dict, credentials: dict) -> dict:
        group = self._seg(params, "group")
        self._require(params, "user")
        self._post_json(
            f"/v3/workplace/groups/group/{group}/members",
            credentials,
            body={"type": "workplace_user", "slug": params["user"]},
        )
        return {"success": True}

    def _remove_group_member(self, params: dict, credentials: dict) -> dict:
        group = self._seg(params, "group")
        user = self._seg(params, "user")
        self._delete_json(
            f"/v3/workplace/groups/group/{group}/members/workplace_user/{user}",
            credentials,
        )
        return {"success": True}

    # -- Workplace roles -----------------------------------------------------

    def _list_workplace_roles(self, params: dict, credentials: dict) -> dict:
        data = self._get_json("/v3/workplace/roles", credentials)
        return {"roles": data.get("roles") or []}

    def _list_workplace_permissions(self, params: dict, credentials: dict) -> dict:
        data = self._get_json("/v3/workplace/permissions", credentials)
        return {"permissions": data.get("permissions") or []}

    def _get_workplace_role(self, params: dict, credentials: dict) -> dict:
        role = self._seg(params, "role")
        data = self._get_json(f"/v3/workplace/roles/role/{role}", credentials)
        return {"role": data.get("role") or {}}

    def _create_workplace_role(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        if not isinstance(params.get("permissions"), list):
            raise ExecutionError(BAD_REQUEST, "permissions must be an array")
        body = {"name": params["name"], "permissions": params["permissions"]}
        data = self._post_json("/v3/workplace/roles", credentials, body=body)
        return {"role": data.get("role") or {}}

    def _update_workplace_role(self, params: dict, credentials: dict) -> dict:
        role = self._seg(params, "role")
        body = self._pick(params, "name", "permissions")
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide name or permissions")
        data = self._patch_json(f"/v3/workplace/roles/role/{role}", credentials, body)
        return {"role": data.get("role") or {}}

    def _delete_workplace_role(self, params: dict, credentials: dict) -> dict:
        role = self._seg(params, "role")
        self._delete_json(f"/v3/workplace/roles/role/{role}", credentials)
        return {"success": True, "role": params["role"]}

    # -- Service accounts ----------------------------------------------------

    def _sa_path(self, params: dict) -> str:
        sa = self._seg(params, "service_account")
        return f"/v3/workplace/service_accounts/service_account/{sa}"

    def _sa_body(self, params: dict) -> dict:
        body = self._pick(params, "name")
        if params.get("workplace_role") and params.get("permissions"):
            raise ExecutionError(
                BAD_REQUEST, "provide workplace_role or permissions, not both"
            )
        if params.get("workplace_role"):
            body["workplace_role"] = {"identifier": params["workplace_role"]}
        elif params.get("permissions"):
            body["workplace_role"] = {"permissions": params["permissions"]}
        return body

    def _list_service_accounts(self, params: dict, credentials: dict) -> dict:
        data = self._get_json(
            "/v3/workplace/service_accounts",
            credentials,
            params=self._paging(params),
        )
        return {"service_accounts": data.get("service_accounts") or []}

    def _get_service_account(self, params: dict, credentials: dict) -> dict:
        data = self._get_json(self._sa_path(params), credentials)
        return {"service_account": data.get("service_account") or {}}

    def _create_service_account(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        data = self._post_json(
            "/v3/workplace/service_accounts", credentials, body=self._sa_body(params)
        )
        return {"service_account": data.get("service_account") or {}}

    def _update_service_account(self, params: dict, credentials: dict) -> dict:
        path = self._sa_path(params)
        body = self._sa_body(params)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "provide name, workplace_role or permissions"
            )
        data = self._patch_json(path, credentials, body)
        return {"service_account": data.get("service_account") or {}}

    def _delete_service_account(self, params: dict, credentials: dict) -> dict:
        self._delete_json(self._sa_path(params), credentials)
        return {"success": True, "service_account": params["service_account"]}

    @staticmethod
    def _scrub_api_token(token: Any) -> Any:
        # api_key is the token plaintext; Doppler only returns it at creation.
        return scrub.drop(token, ["api_key", "key", "token"])

    def _list_service_account_tokens(self, params: dict, credentials: dict) -> dict:
        data = self._get_json(
            f"{self._sa_path(params)}/tokens",
            credentials,
            params=self._paging(params),
        )
        return {
            "api_tokens": [
                self._scrub_api_token(t) for t in data.get("api_tokens") or []
            ]
        }

    def _get_service_account_token(self, params: dict, credentials: dict) -> dict:
        path = f"{self._sa_path(params)}/tokens/token/{self._seg(params, 'api_token')}"
        data = self._get_json(path, credentials)
        return {"api_token": self._scrub_api_token(data.get("api_token") or {})}

    def _delete_service_account_token(self, params: dict, credentials: dict) -> dict:
        path = f"{self._sa_path(params)}/tokens/token/{self._seg(params, 'api_token')}"
        self._delete_json(path, credentials)
        return {"success": True, "api_token": params["api_token"]}

    def _identity_body(self, params: dict) -> dict:
        self._require(params, "name")
        oidc = params.get("oidc")
        if not isinstance(oidc, dict):
            raise ExecutionError(BAD_REQUEST, "oidc must be an object")
        ttl = params.get("ttl_seconds")
        if not isinstance(ttl, int) or isinstance(ttl, bool):
            raise ExecutionError(BAD_REQUEST, "ttl_seconds must be an integer")
        return {
            "name": params["name"],
            "method": "oidc",
            "config": oidc,
            "ttl_seconds": ttl,
        }

    def _list_service_account_identities(self, params: dict, credentials: dict) -> dict:
        data = self._get_json(
            f"{self._sa_path(params)}/identities",
            credentials,
            params=self._paging(params),
        )
        return {"identities": data.get("identities") or []}

    def _get_service_account_identity(self, params: dict, credentials: dict) -> dict:
        path = f"{self._sa_path(params)}/identities/identity/{self._seg(params, 'identity')}"
        data = self._get_json(path, credentials)
        return {"identity": data.get("identity") or {}}

    def _create_service_account_identity(self, params: dict, credentials: dict) -> dict:
        path = f"{self._sa_path(params)}/identities"
        data = self._post_json(path, credentials, body=self._identity_body(params))
        return {"identity": data.get("identity") or {}}

    def _update_service_account_identity(self, params: dict, credentials: dict) -> dict:
        path = f"{self._sa_path(params)}/identities/identity/{self._seg(params, 'identity')}"
        data = self._put_json(path, credentials, body=self._identity_body(params))
        return {"identity": data.get("identity") or {}}

    def _delete_service_account_identity(self, params: dict, credentials: dict) -> dict:
        path = f"{self._sa_path(params)}/identities/identity/{self._seg(params, 'identity')}"
        self._delete_json(path, credentials)
        return {"success": True, "identity": params["identity"]}

    # -- Change requests -----------------------------------------------------

    def _cr_path(self, params: dict) -> str:
        cr = self._seg(params, "change_request")
        return f"/v3/workplace/change_requests/change_request/{cr}"

    def _unit_path(self, params: dict) -> str:
        return f"{self._cr_path(params)}/units/unit/{self._seg(params, 'unit')}"

    @staticmethod
    def _reveal(params: dict) -> dict:
        return {"reveal": "true"} if params.get("reveal") else {}

    def _list_change_requests(self, params: dict, credentials: dict) -> dict:
        q = {**self._paging(params), **self._pick(params, "status", "title")}
        data = self._get_json("/v3/workplace/change_requests", credentials, params=q)
        if isinstance(data, dict):
            data = data.get("change_requests") or data.get("changeRequests") or []
        return {"change_requests": data or []}

    def _get_change_request(self, params: dict, credentials: dict) -> dict:
        data = self._get_json(
            self._cr_path(params), credentials, params=self._reveal(params)
        )
        # Secret values appear only when reveal is set; they are the product.
        return {"change_request": data.get("changeRequest") or {}}

    def _create_change_request(self, params: dict, credentials: dict) -> dict:
        self._require(params, "title")
        for field in ("assigned", "units"):
            if not isinstance(params.get(field), list):
                raise ExecutionError(BAD_REQUEST, f"{field} must be an array")
        body = self._pick(params, "title", "description", "assigned", "units")
        data = self._post_json("/v3/workplace/change_requests", credentials, body=body)
        return {"change_request": data.get("changeRequest") or {}}

    def _update_change_request(self, params: dict, credentials: dict) -> dict:
        path = self._cr_path(params)
        body = self._pick(params, "title", "description", "assigned", "units")
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to update")
        data = self._post_json(path, credentials, body=body)
        return {"change_request": data.get("changeRequest") or {}}

    def _close_change_request(self, params: dict, credentials: dict) -> dict:
        self._post_json(f"{self._cr_path(params)}/close", credentials)
        return {"success": True, "change_request": params["change_request"]}

    def _update_change_request_assignees(self, params: dict, credentials: dict) -> dict:
        path = f"{self._cr_path(params)}/assignees"
        if not isinstance(params.get("assigned"), list):
            raise ExecutionError(BAD_REQUEST, "assigned must be an array")
        data = self._put_json(path, credentials, body={"assigned": params["assigned"]})
        return {"assigned": data.get("assigned") or []}

    def _get_change_request_unit(self, params: dict, credentials: dict) -> dict:
        data = self._get_json(
            self._unit_path(params), credentials, params=self._reveal(params)
        )
        return {"unit": data.get("unit") or {}}

    def _review_change_request_unit(self, params: dict, credentials: dict) -> dict:
        data = self._post_json(f"{self._unit_path(params)}/review", credentials)
        return {"unit": data.get("unit") or {}}

    def _rescind_change_request_review(self, params: dict, credentials: dict) -> dict:
        data = self._delete_json(f"{self._unit_path(params)}/review", credentials)
        return {"unit": data.get("unit") or {}}

    def _update_change_request_unit_status(
        self, params: dict, credentials: dict
    ) -> dict:
        path = f"{self._unit_path(params)}/status"
        self._require(params, "status")
        data = self._put_json(path, credentials, body={"status": params["status"]})
        return {"unit": data.get("unit") or {}}

    def _apply_change_request_unit(self, params: dict, credentials: dict) -> dict:
        data = self._post_json(f"{self._unit_path(params)}/apply", credentials)
        return {"unit": data.get("unit") or {}}

    # -- Change request policies ---------------------------------------------

    def _policy_path(self, params: dict) -> str:
        slug = self._seg(params, "policy")
        return f"/v3/workplace/change_request_policies/change_request_policy/{slug}"

    def _policy_body(self, params: dict) -> dict:
        self._require(params, "name")
        if not isinstance(params.get("rules"), list):
            raise ExecutionError(BAD_REQUEST, "rules must be an array")
        if not isinstance(params.get("targets"), dict):
            raise ExecutionError(BAD_REQUEST, "targets must be an object")
        return self._pick(params, "name", "description", "rules", "targets")

    @staticmethod
    def _unwrap_policy(item: Any) -> Any:
        if isinstance(item, dict) and isinstance(item.get("policy"), dict):
            return item["policy"]
        return item

    def _list_change_request_policies(self, params: dict, credentials: dict) -> dict:
        data = self._get_json("/v3/workplace/change_request_policies", credentials)
        return {
            "policies": [self._unwrap_policy(p) for p in data.get("policies") or []]
        }

    def _get_change_request_policy(self, params: dict, credentials: dict) -> dict:
        data = self._get_json(self._policy_path(params), credentials)
        return {"policy": data.get("policy") or {}}

    def _create_change_request_policy(self, params: dict, credentials: dict) -> dict:
        data = self._post_json(
            "/v3/workplace/change_request_policies",
            credentials,
            body=self._policy_body(params),
        )
        return {"policy": data.get("policy") or {}}

    def _update_change_request_policy(self, params: dict, credentials: dict) -> dict:
        path = self._policy_path(params)
        data = self._post_json(path, credentials, body=self._policy_body(params))
        return {"policy": data.get("policy") or {}}

    def _delete_change_request_policy(self, params: dict, credentials: dict) -> dict:
        self._delete_json(self._policy_path(params), credentials)
        return {"success": True, "policy": params["policy"]}
