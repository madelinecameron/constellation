"""Docker Hub provider adapter -- pure business logic.

Auth model:
    Docker Hub's management API (hub.docker.com/v2) takes a short-lived
    bearer JWT. The JWT is minted by POSTing the operator's username +
    Personal Access Token to /v2/auth/token. The PAT itself is what the
    operator can rotate; the JWT is a derived access token (10 minute TTL).
    The adapter caches JWTs keyed by (username, sha256(pat)) and re-mints on
    cache miss or 401.

    The Registry API (registry-1.docker.io/v2) used by get_image_manifest
    uses a different bearer flow: anonymous token from auth.docker.io for
    public repos.

Capability map:
    Identity:    whoami, list_namespaces, list_orgs
    Repos:       list_repositories, get_repository, check_repository,
                 create_repository, update_repository,
                 set_repository_visibility, delete_repository,
                 search_repositories, get_repository_download_count,
                 update_repository_immutable_tags,
                 verify_repository_immutable_tags, assign_repository_team
    Tags:        list_tags, get_tag, check_tag, check_repository_tags,
                 delete_tag, get_image_manifest
    Org/Teams:   list_org_teams, get_org_team, create_org_team,
                 update_org_team, delete_org_team, list_team_members,
                 add_team_member, remove_team_member
    Members:     list_org_members, export_org_members, update_org_member_role,
                 remove_org_member
    Invites:     list_org_invites, create_org_invites, resend_org_invite,
                 cancel_org_invite
    Org admin:   get_org_settings, update_org_settings, list_org_access_tokens,
                 get_org_access_token, update_org_access_token,
                 delete_org_access_token
    Audit logs:  list_audit_logs, list_audit_log_actions
    Webhooks:    list_repository_webhooks, create_repository_webhook,
                 delete_repository_webhook
    Security:    list_repository_vulnerabilities (Docker Scout)
    Access:      list_personal_access_tokens, get_personal_access_token,
                 update_personal_access_token, delete_personal_access_token,
                 list_repository_collaborators

Not covered:
    POST /v2/access-tokens and POST /v2/orgs/{org}/access-tokens mint new
    credentials whose only useful output is the one-time plaintext token,
    which this connector never returns to an agent.
    /v2/scim/2.0/* needs the org's SCIM provisioning token, not a user PAT.
    GET .../tags stays on the /v2/repositories route because the documented
    namespace route does not take the ``name`` filter list_tags exposes.
"""

import hashlib
import threading
import time
from typing import Any, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

HUB_API_BASE = "https://hub.docker.com"
REGISTRY_BASE = "https://registry-1.docker.io"
REGISTRY_AUTH = "https://auth.docker.io"

# Keep the cached JWT under the 10 minute access token TTL.
_JWT_TTL_SECONDS = 8 * 60

_MANIFEST_ACCEPT = ", ".join(
    [
        "application/vnd.docker.distribution.manifest.v2+json",
        "application/vnd.oci.image.manifest.v1+json",
        "application/vnd.docker.distribution.manifest.list.v2+json",
    ]
)


class DockerHubAdapter:
    def __init__(self) -> None:
        self._http_factory = lambda session=None: HTTPClient(
            base_url="", session=session
        )
        self._jwt_cache: dict[str, tuple[str, float]] = {}
        self._cache_lock = threading.Lock()

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "docker_hub.whoami": self._whoami,
            "docker_hub.list_namespaces": self._list_namespaces,
            "docker_hub.list_repositories": self._list_repositories,
            "docker_hub.get_repository": self._get_repository,
            "docker_hub.create_repository": self._create_repository,
            "docker_hub.update_repository": self._update_repository,
            "docker_hub.set_repository_visibility": self._set_repository_visibility,
            "docker_hub.delete_repository": self._delete_repository,
            "docker_hub.list_tags": self._list_tags,
            "docker_hub.get_tag": self._get_tag,
            "docker_hub.delete_tag": self._delete_tag,
            "docker_hub.search_repositories": self._search_repositories,
            "docker_hub.list_orgs": self._list_orgs,
            "docker_hub.list_org_teams": self._list_org_teams,
            "docker_hub.list_team_members": self._list_team_members,
            "docker_hub.get_image_manifest": self._get_image_manifest,
            "docker_hub.list_repository_vulnerabilities": self._list_repository_vulnerabilities,
            "docker_hub.get_repository_download_count": self._get_repository_download_count,
            "docker_hub.list_repository_webhooks": self._list_repository_webhooks,
            "docker_hub.create_repository_webhook": self._create_repository_webhook,
            "docker_hub.delete_repository_webhook": self._delete_repository_webhook,
            "docker_hub.list_personal_access_tokens": self._list_personal_access_tokens,
            "docker_hub.list_repository_collaborators": self._list_repository_collaborators,
            "docker_hub.check_repository": self._check_repository,
            "docker_hub.check_tag": self._check_tag,
            "docker_hub.check_repository_tags": self._check_repository_tags,
            "docker_hub.update_repository_immutable_tags": self._update_repository_immutable_tags,
            "docker_hub.verify_repository_immutable_tags": self._verify_repository_immutable_tags,
            "docker_hub.assign_repository_team": self._assign_repository_team,
            "docker_hub.get_org_team": self._get_org_team,
            "docker_hub.create_org_team": self._create_org_team,
            "docker_hub.update_org_team": self._update_org_team,
            "docker_hub.delete_org_team": self._delete_org_team,
            "docker_hub.add_team_member": self._add_team_member,
            "docker_hub.remove_team_member": self._remove_team_member,
            "docker_hub.list_org_members": self._list_org_members,
            "docker_hub.export_org_members": self._export_org_members,
            "docker_hub.update_org_member_role": self._update_org_member_role,
            "docker_hub.remove_org_member": self._remove_org_member,
            "docker_hub.list_org_invites": self._list_org_invites,
            "docker_hub.create_org_invites": self._create_org_invites,
            "docker_hub.resend_org_invite": self._resend_org_invite,
            "docker_hub.cancel_org_invite": self._cancel_org_invite,
            "docker_hub.get_org_settings": self._get_org_settings,
            "docker_hub.update_org_settings": self._update_org_settings,
            "docker_hub.list_org_access_tokens": self._list_org_access_tokens,
            "docker_hub.get_org_access_token": self._get_org_access_token,
            "docker_hub.update_org_access_token": self._update_org_access_token,
            "docker_hub.delete_org_access_token": self._delete_org_access_token,
            "docker_hub.list_audit_logs": self._list_audit_logs,
            "docker_hub.list_audit_log_actions": self._list_audit_log_actions,
            "docker_hub.get_personal_access_token": self._get_personal_access_token,
            "docker_hub.update_personal_access_token": self._update_personal_access_token,
            "docker_hub.delete_personal_access_token": self._delete_personal_access_token,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "docker_hub.whoami", credentials)

    # ---- auth + request plumbing ------------------------------------------

    def _credential_key(self, credentials: dict) -> tuple[str, str]:
        username = credentials.get("username")
        pat = credentials.get("personal_access_token") or credentials.get("api_key")
        if not username or not pat:
            raise ExecutionError(
                BAD_REQUEST,
                "missing credentials: username and personal_access_token required",
            )
        digest = hashlib.sha256(pat.encode("utf-8")).hexdigest()
        return username, digest

    def _mint_jwt(self, username: str, pat: str) -> str:
        http = self._http_factory()
        resp = http.post(
            f"{HUB_API_BASE}/v2/auth/token",
            json={"identifier": username, "secret": pat},
            headers={"Content-Type": "application/json"},
        )
        try:
            payload = resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON login response: {resp.text[:200]}"
            ) from e
        token = payload.get("access_token")
        if not token:
            raise ExecutionError(INVALID_TOKEN, "docker hub login returned no token")
        return token

    def _get_jwt(self, credentials: dict, force_refresh: bool = False) -> str:
        username, digest = self._credential_key(credentials)
        cache_key = f"{username}:{digest}"
        now = time.time()
        if not force_refresh:
            with self._cache_lock:
                hit = self._jwt_cache.get(cache_key)
                if hit and hit[1] > now:
                    return hit[0]
        pat = credentials.get("personal_access_token") or credentials.get("api_key")
        token = self._mint_jwt(username, pat)
        with self._cache_lock:
            self._jwt_cache[cache_key] = (token, now + _JWT_TTL_SECONDS)
        return token

    def _send(
        self,
        method: str,
        path: str,
        credentials: dict,
        *,
        params: Optional[dict] = None,
        json_body: Optional[dict] = None,
        extra_ok_statuses: tuple[int, ...] = (),
    ) -> Any:
        url = f"{HUB_API_BASE}{path}"
        http = self._http_factory()

        def attempt(jwt: str) -> Any:
            return http.request(
                method,
                url,
                headers={"Authorization": f"Bearer {jwt}"},
                params=_clean(params),
                json=json_body,
                extra_ok_statuses=extra_ok_statuses,
            )

        jwt = self._get_jwt(credentials)
        try:
            return attempt(jwt)
        except ExecutionError as e:
            # On INVALID_TOKEN re-mint once and retry. The PAT may still be
            # valid while the cached JWT has expired or been revoked.
            if e.code != INVALID_TOKEN:
                raise
            return attempt(self._get_jwt(credentials, force_refresh=True))

    def _hub_request(
        self,
        method: str,
        path: str,
        credentials: dict,
        *,
        params: Optional[dict] = None,
        json_body: Optional[dict] = None,
        raw: bool = False,
    ) -> Any:
        resp = self._send(method, path, credentials, params=params, json_body=json_body)
        if raw:
            return resp.text
        if not resp.content:
            return None
        try:
            return resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON response: {resp.text[:200]}"
            ) from e

    def _hub_exists(self, path: str, credentials: dict) -> bool:
        # 403 means the resource is hidden from this caller; only 401 is an
        # auth failure on these HEAD routes.
        resp = self._send("HEAD", path, credentials, extra_ok_statuses=(403, 404))
        return 200 <= resp.status_code < 300

    # ---- identity ----------------------------------------------------------

    def _whoami(self, params: dict, credentials: dict) -> dict:
        payload = self._hub_request("GET", "/v2/user/", credentials) or {}
        # /v2/user/ echoes neither the PAT nor JWT, but it does expose internal
        # auth-adjacent fields (gravatar_email, profile_url). Drop the few
        # account-recovery hints; ID and username are the product.
        return {
            "user": scrub.drop(
                payload,
                ["gravatar_email", "gravatar_url", "profile_url"],
            )
        }

    def _list_namespaces(self, params: dict, credentials: dict) -> dict:
        payload = (
            self._hub_request("GET", "/v2/repositories/namespaces/", credentials) or {}
        )
        return {"namespaces": payload.get("namespaces", [])}

    def _list_orgs(self, params: dict, credentials: dict) -> dict:
        payload = self._hub_request("GET", "/v2/user/orgs/", credentials) or {}
        return {
            "count": payload.get("count"),
            "next": payload.get("next"),
            "previous": payload.get("previous"),
            "results": payload.get("results", []),
        }

    # ---- repositories ------------------------------------------------------

    def _list_repositories(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        page_params = _pick(params, ("page", "page_size", "name", "ordering"))
        payload = (
            self._hub_request(
                "GET",
                f"/v2/namespaces/{namespace}/repositories",
                credentials,
                params=page_params,
            )
            or {}
        )
        return payload

    def _get_repository(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        payload = (
            self._hub_request(
                "GET", f"/v2/namespaces/{namespace}/repositories/{name}", credentials
            )
            or {}
        )
        return {"repository": payload}

    def _create_repository(self, params: dict, credentials: dict) -> dict:
        namespace = _required(params, "namespace")
        name = _required(params, "name")
        path_namespace = _seg(namespace)
        body = {
            "namespace": namespace,
            "name": name,
            "description": params.get("description", ""),
            "full_description": params.get("full_description", ""),
            "is_private": bool(params.get("is_private", False)),
        }
        payload = (
            self._hub_request(
                "POST",
                f"/v2/namespaces/{path_namespace}/repositories",
                credentials,
                json_body=body,
            )
            or {}
        )
        return {"repository": payload}

    def _update_repository(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        body = _pick(params, ("description", "full_description"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_repository requires at least one of description, full_description",
            )
        payload = (
            self._hub_request(
                "PATCH",
                f"/v2/repositories/{namespace}/{name}/",
                credentials,
                json_body=body,
            )
            or {}
        )
        return {"repository": payload}

    def _set_repository_visibility(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        if "is_private" not in params:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: is_private")
        body = {"is_private": bool(params["is_private"])}
        self._hub_request(
            "POST",
            f"/v2/repositories/{namespace}/{name}/privacy/",
            credentials,
            json_body=body,
        )
        return {"ok": True}

    def _delete_repository(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        self._hub_request(
            "DELETE", f"/v2/repositories/{namespace}/{name}/", credentials
        )
        return {"ok": True}

    def _search_repositories(self, params: dict, credentials: dict) -> dict:
        query = _required(params, "query")
        search_params = {"query": query, **_pick(params, ("page", "page_size"))}
        payload = (
            self._hub_request(
                "GET",
                "/v2/search/repositories/",
                credentials,
                params=search_params,
            )
            or {}
        )
        return payload

    def _get_repository_download_count(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        payload = (
            self._hub_request(
                "GET", f"/v2/namespaces/{namespace}/repositories/{name}", credentials
            )
            or {}
        )
        return {
            "pull_count": payload.get("pull_count"),
            "last_updated": payload.get("last_updated"),
        }

    # ---- tags --------------------------------------------------------------

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        query = _pick(params, ("page", "page_size", "name"))
        payload = (
            self._hub_request(
                "GET",
                f"/v2/repositories/{namespace}/{name}/tags/",
                credentials,
                params=query,
            )
            or {}
        )
        return payload

    def _get_tag(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        tag = _seg(_required(params, "tag"))
        payload = (
            self._hub_request(
                "GET",
                f"/v2/namespaces/{namespace}/repositories/{name}/tags/{tag}",
                credentials,
            )
            or {}
        )
        return {"tag": payload}

    def _delete_tag(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        tag = _seg(_required(params, "tag"))
        self._hub_request(
            "DELETE",
            f"/v2/repositories/{namespace}/{name}/tags/{tag}/",
            credentials,
        )
        return {"ok": True}

    # ---- org / teams -------------------------------------------------------

    def _list_org_teams(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        query = _pick(params, ("page", "page_size", "username", "search"))
        payload = (
            self._hub_request(
                "GET", f"/v2/orgs/{org}/groups/", credentials, params=query
            )
            or {}
        )
        return payload

    def _list_team_members(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        team = _seg(_required(params, "team_name"))
        query = _pick(params, ("page", "page_size", "search"))
        payload = (
            self._hub_request(
                "GET",
                f"/v2/orgs/{org}/groups/{team}/members/",
                credentials,
                params=query,
            )
            or {}
        )
        if isinstance(payload, list):
            return {"results": payload}
        return payload

    def _get_org_team(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        team = _seg(_required(params, "team_name"))
        payload = (
            self._hub_request("GET", f"/v2/orgs/{org}/groups/{team}", credentials) or {}
        )
        return {"team": payload}

    def _create_org_team(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        body = {"name": _required(params, "name")}
        body.update(_pick(params, ("description",)))
        payload = (
            self._hub_request(
                "POST", f"/v2/orgs/{org}/groups", credentials, json_body=body
            )
            or {}
        )
        return {"team": payload}

    def _update_org_team(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        team = _seg(_required(params, "team_name"))
        body = _pick(params, ("name", "description", "role"))
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_org_team requires at least one of name, description, role",
            )
        payload = (
            self._hub_request(
                "PATCH",
                f"/v2/orgs/{org}/groups/{team}",
                credentials,
                json_body=body,
            )
            or {}
        )
        return {"team": payload}

    def _delete_org_team(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        team = _seg(_required(params, "team_name"))
        self._hub_request("DELETE", f"/v2/orgs/{org}/groups/{team}", credentials)
        return {"ok": True}

    def _add_team_member(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        team = _seg(_required(params, "team_name"))
        member = _required(params, "member")
        self._hub_request(
            "POST",
            f"/v2/orgs/{org}/groups/{team}/members",
            credentials,
            json_body={"member": member},
        )
        return {"ok": True}

    def _remove_team_member(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        team = _seg(_required(params, "team_name"))
        username = _seg(_required(params, "username"))
        self._hub_request(
            "DELETE",
            f"/v2/orgs/{org}/groups/{team}/members/{username}",
            credentials,
        )
        return {"ok": True}

    # ---- org members -------------------------------------------------------

    def _list_org_members(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        query = _pick(
            params, ("search", "invites", "type", "role", "page", "page_size")
        )
        if "invites" in query:
            query["invites"] = "true" if query["invites"] else "false"
        payload = (
            self._hub_request(
                "GET", f"/v2/orgs/{org}/members", credentials, params=query
            )
            or {}
        )
        return payload

    def _export_org_members(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        text = self._hub_request(
            "GET", f"/v2/orgs/{org}/members/export", credentials, raw=True
        )
        return {"csv": text or ""}

    def _update_org_member_role(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        username = _seg(_required(params, "username"))
        role = _required(params, "role")
        payload = (
            self._hub_request(
                "PUT",
                f"/v2/orgs/{org}/members/{username}",
                credentials,
                json_body={"role": role},
            )
            or {}
        )
        return {"member": payload}

    def _remove_org_member(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        username = _seg(_required(params, "username"))
        self._hub_request("DELETE", f"/v2/orgs/{org}/members/{username}", credentials)
        return {"ok": True}

    # ---- org invites -------------------------------------------------------

    def _list_org_invites(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        payload = self._hub_request("GET", f"/v2/orgs/{org}/invites", credentials) or {}
        return {"data": payload.get("data", []) or []}

    def _create_org_invites(self, params: dict, credentials: dict) -> dict:
        org = _required(params, "org_name")
        invitees = _required(params, "invitees")
        if (
            not isinstance(invitees, list)
            or not invitees
            or not all(isinstance(i, str) and i for i in invitees)
        ):
            raise ExecutionError(
                BAD_REQUEST, "invitees must be a non-empty list of strings"
            )
        body = {"org": org, "invitees": invitees}
        body.update(_pick(params, ("team", "role")))
        if "dry_run" in params:
            body["dry_run"] = bool(params["dry_run"])
        payload = (
            self._hub_request("POST", "/v2/invites/bulk", credentials, json_body=body)
            or {}
        )
        return {"invitees": payload.get("invitees", []) or []}

    def _org_invite_id(self, params: dict, credentials: dict) -> str:
        # /v2/invites/{id} takes no org, so bind the invite to org_name here
        # to keep an org_name policy pin meaningful.
        org = _required(params, "org_name")
        invite_id = _required(params, "invite_id")
        payload = (
            self._hub_request("GET", f"/v2/orgs/{_seg(org)}/invites", credentials) or {}
        )
        if not any(i.get("id") == invite_id for i in payload.get("data", []) or []):
            raise ExecutionError(
                NOT_FOUND, f"invite {invite_id} is not pending in org {org}"
            )
        return _seg(invite_id)

    def _resend_org_invite(self, params: dict, credentials: dict) -> dict:
        invite_id = self._org_invite_id(params, credentials)
        self._hub_request("PATCH", f"/v2/invites/{invite_id}/resend", credentials)
        return {"ok": True}

    def _cancel_org_invite(self, params: dict, credentials: dict) -> dict:
        invite_id = self._org_invite_id(params, credentials)
        self._hub_request("DELETE", f"/v2/invites/{invite_id}", credentials)
        return {"ok": True}

    # ---- org settings ------------------------------------------------------

    def _get_org_settings(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        payload = (
            self._hub_request("GET", f"/v2/orgs/{org}/settings", credentials) or {}
        )
        return {"settings": payload}

    def _update_org_settings(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        restricted = {}
        for key in ("enabled", "allow_official_images", "allow_verified_publishers"):
            if key not in params:
                raise ExecutionError(BAD_REQUEST, f"missing required parameter: {key}")
            restricted[key] = bool(params[key])
        payload = (
            self._hub_request(
                "PUT",
                f"/v2/orgs/{org}/settings",
                credentials,
                json_body={"restricted_images": restricted},
            )
            or {}
        )
        return {"settings": payload}

    # ---- org access tokens -------------------------------------------------

    def _list_org_access_tokens(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        query = _pick(params, ("page", "page_size"))
        payload = (
            self._hub_request(
                "GET", f"/v2/orgs/{org}/access-tokens", credentials, params=query
            )
            or {}
        )
        # token: OAT plaintext, never returned to the agent.
        results = [
            scrub.drop(item, ["token"]) for item in payload.get("results", []) or []
        ]
        return {
            "total": payload.get("total"),
            "next": payload.get("next"),
            "previous": payload.get("previous"),
            "results": results,
        }

    def _get_org_access_token(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        token_id = _seg(_required(params, "access_token_id"))
        payload = (
            self._hub_request(
                "GET", f"/v2/orgs/{org}/access-tokens/{token_id}", credentials
            )
            or {}
        )
        # token: OAT plaintext, never returned to the agent.
        return {"access_token": scrub.drop(payload, ["token"])}

    def _update_org_access_token(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        token_id = _seg(_required(params, "access_token_id"))
        body = _pick(params, ("label", "description", "resources"))
        if "is_active" in params:
            body["is_active"] = bool(params["is_active"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_org_access_token requires at least one of label, "
                "description, resources, is_active",
            )
        payload = (
            self._hub_request(
                "PATCH",
                f"/v2/orgs/{org}/access-tokens/{token_id}",
                credentials,
                json_body=body,
            )
            or {}
        )
        # token: OAT plaintext, never returned to the agent.
        return {"access_token": scrub.drop(payload, ["token"])}

    def _delete_org_access_token(self, params: dict, credentials: dict) -> dict:
        org = _seg(_required(params, "org_name"))
        token_id = _seg(_required(params, "access_token_id"))
        self._hub_request(
            "DELETE", f"/v2/orgs/{org}/access-tokens/{token_id}", credentials
        )
        return {"ok": True}

    # ---- audit logs --------------------------------------------------------

    def _list_audit_logs(self, params: dict, credentials: dict) -> dict:
        account = _seg(_required(params, "account"))
        query = _pick(
            params, ("action", "name", "actor", "from", "to", "page", "page_size")
        )
        payload = (
            self._hub_request(
                "GET", f"/v2/auditlogs/{account}", credentials, params=query
            )
            or {}
        )
        return {"logs": payload.get("logs", []) or []}

    def _list_audit_log_actions(self, params: dict, credentials: dict) -> dict:
        account = _seg(_required(params, "account"))
        payload = (
            self._hub_request("GET", f"/v2/auditlogs/{account}/actions", credentials)
            or {}
        )
        return {"actions": payload.get("actions", {}) or {}}

    # ---- registry: image manifest -----------------------------------------

    def _registry_token(self, namespace: str, name: str) -> str:
        http = self._http_factory()
        resp = http.get(
            f"{REGISTRY_AUTH}/token",
            params={
                "service": "registry.docker.io",
                "scope": f"repository:{namespace}/{name}:pull",
            },
        )
        try:
            payload = resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR,
                f"registry auth non-JSON: {resp.text[:200]}",
            ) from e
        token = payload.get("token") or payload.get("access_token")
        if not token:
            raise ExecutionError(
                UPSTREAM_ERROR, "registry token endpoint returned no token"
            )
        return token

    def _get_image_manifest(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        tag = _seg(_required(params, "tag"))
        token = self._registry_token(namespace, name)
        http = self._http_factory()
        resp = http.get(
            f"{REGISTRY_BASE}/v2/{namespace}/{name}/manifests/{tag}",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": _MANIFEST_ACCEPT,
            },
        )
        try:
            payload = resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON manifest: {resp.text[:200]}"
            ) from e
        return {"manifest": payload}

    # ---- vulnerabilities ---------------------------------------------------

    def _list_repository_vulnerabilities(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        query = _pick(params, ("page",))
        payload = (
            self._hub_request(
                "GET",
                f"/v2/repositories/{namespace}/{name}/scout/",
                credentials,
                params=query,
            )
            or {}
        )
        return payload

    # ---- webhooks ----------------------------------------------------------

    def _list_repository_webhooks(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        query = _pick(params, ("page", "page_size"))
        payload = (
            self._hub_request(
                "GET",
                f"/v2/repositories/{namespace}/{name}/webhooks/",
                credentials,
                params=query,
            )
            or {}
        )
        # Webhook list items can include hook_url / signing tokens depending
        # on Docker Hub's response shape. Drop any secret-shaped fields so an
        # agent can't replay the webhook signature offline.
        results = [
            scrub.drop(item, ["hook_url_token", "secret", "token"])
            for item in payload.get("results", []) or []
        ]
        return {
            "count": payload.get("count"),
            "next": payload.get("next"),
            "previous": payload.get("previous"),
            "results": results,
        }

    def _create_repository_webhook(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        webhook_name = _required(params, "name")
        webhook_url = _required(params, "webhook_url")
        body = {
            "name": webhook_name,
            "webhook_url": webhook_url,
        }
        if "expect_final_callback" in params:
            body["expect_final_callback"] = bool(params["expect_final_callback"])
        payload = (
            self._hub_request(
                "POST",
                f"/v2/repositories/{namespace}/{name}/webhooks/",
                credentials,
                json_body=body,
            )
            or {}
        )
        # Create response can echo a freshly minted signing secret. Strip it
        # before returning -- the operator can rotate by recreating.
        return {"webhook": scrub.drop(payload, ["hook_url_token", "secret", "token"])}

    def _delete_repository_webhook(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        webhook_id = _seg(_required(params, "webhook_id"))
        self._hub_request(
            "DELETE",
            f"/v2/repositories/{namespace}/{name}/webhooks/{webhook_id}/",
            credentials,
        )
        return {"ok": True}

    # ---- access tokens / collaborators ------------------------------------

    def _list_personal_access_tokens(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("page", "page_size"))
        payload = (
            self._hub_request("GET", "/v2/access-tokens/", credentials, params=query)
            or {}
        )
        # Docker Hub never returns the PAT plaintext on list, but defensively
        # drop any token-shaped field so a future API change doesn't leak the
        # caller's own credentials back through this capability.
        results = [
            scrub.drop(item, ["token", "secret"])
            for item in payload.get("results", []) or []
        ]
        return {
            "count": payload.get("count"),
            "next": payload.get("next"),
            "previous": payload.get("previous"),
            "results": results,
        }

    def _list_repository_collaborators(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        payload = (
            self._hub_request(
                "GET",
                f"/v2/repositories/{namespace}/{name}/collaborators/",
                credentials,
            )
            or {}
        )
        if isinstance(payload, list):
            return {"results": payload}
        return payload

    def _get_personal_access_token(self, params: dict, credentials: dict) -> dict:
        token_uuid = _seg(_required(params, "uuid"))
        payload = (
            self._hub_request("GET", f"/v2/access-tokens/{token_uuid}", credentials)
            or {}
        )
        # token: PAT plaintext, never returned to the agent.
        return {"access_token": scrub.drop(payload, ["token", "secret"])}

    def _update_personal_access_token(self, params: dict, credentials: dict) -> dict:
        token_uuid = _seg(_required(params, "uuid"))
        body = _pick(params, ("token_label",))
        if "is_active" in params:
            body["is_active"] = bool(params["is_active"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_personal_access_token requires token_label or is_active",
            )
        payload = (
            self._hub_request(
                "PATCH",
                f"/v2/access-tokens/{token_uuid}",
                credentials,
                json_body=body,
            )
            or {}
        )
        # token: PAT plaintext, never returned to the agent.
        return {"access_token": scrub.drop(payload, ["token", "secret"])}

    def _delete_personal_access_token(self, params: dict, credentials: dict) -> dict:
        token_uuid = _seg(_required(params, "uuid"))
        self._hub_request("DELETE", f"/v2/access-tokens/{token_uuid}", credentials)
        return {"ok": True}

    # ---- repositories: documented namespace routes -------------------------

    def _check_repository(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        exists = self._hub_exists(
            f"/v2/namespaces/{namespace}/repositories/{name}", credentials
        )
        return {"exists": exists}

    def _check_tag(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        tag = _seg(_required(params, "tag"))
        exists = self._hub_exists(
            f"/v2/namespaces/{namespace}/repositories/{name}/tags/{tag}",
            credentials,
        )
        return {"exists": exists}

    def _check_repository_tags(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        has_tags = self._hub_exists(
            f"/v2/namespaces/{namespace}/repositories/{name}/tags", credentials
        )
        return {"has_tags": has_tags}

    def _update_repository_immutable_tags(
        self, params: dict, credentials: dict
    ) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        if "immutable_tags" not in params:
            raise ExecutionError(
                BAD_REQUEST, "missing required parameter: immutable_tags"
            )
        rules = params.get("immutable_tags_rules") or []
        if not isinstance(rules, list) or not all(isinstance(r, str) for r in rules):
            raise ExecutionError(
                BAD_REQUEST, "immutable_tags_rules must be a list of strings"
            )
        body = {
            "immutable_tags": bool(params["immutable_tags"]),
            "immutable_tags_rules": rules,
        }
        payload = (
            self._hub_request(
                "PATCH",
                f"/v2/namespaces/{namespace}/repositories/{name}/immutabletags",
                credentials,
                json_body=body,
            )
            or {}
        )
        return {"repository": payload}

    def _verify_repository_immutable_tags(
        self, params: dict, credentials: dict
    ) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        regex = _required(params, "regex")
        payload = (
            self._hub_request(
                "POST",
                f"/v2/namespaces/{namespace}/repositories/{name}/immutabletags/verify",
                credentials,
                json_body={"regex": regex},
            )
            or {}
        )
        return {"tags": payload.get("tags", []) or []}

    def _assign_repository_team(self, params: dict, credentials: dict) -> dict:
        namespace = _seg(_required(params, "namespace"))
        name = _seg(_required(params, "repository_name"))
        group_id = _int_param(params, "group_id")
        permission = _required(params, "permission")
        if permission not in ("read", "write", "admin"):
            raise ExecutionError(
                BAD_REQUEST, "permission must be one of read, write, admin"
            )
        payload = (
            self._hub_request(
                "POST",
                f"/v2/repositories/{namespace}/{name}/groups",
                credentials,
                json_body={"group_id": group_id, "permission": permission},
            )
            or {}
        )
        return {"assignment": payload}


# ---- module helpers --------------------------------------------------------


def _seg(value: Any) -> str:
    text = str(value)
    if text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _int_param(params: dict, name: str) -> int:
    value = _required(params, name)
    if isinstance(value, bool):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value)
    raise ExecutionError(BAD_REQUEST, f"{name} must be an integer")


def _pick(params: dict, keys: tuple[str, ...]) -> dict:
    return {k: params[k] for k in keys if k in params and params[k] is not None}


def _clean(params: Optional[dict]) -> Optional[dict]:
    if not params:
        return None
    return {k: v for k, v in params.items() if v is not None}
