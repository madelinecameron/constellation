"""npm Registry provider adapter -- pure business logic.

Capability map:
    Registry:     ping, list_registry_keys
    Identity:     whoami, list_user_packages, list_user_orgs, get_user
    Profile:      get_profile, update_profile, list_tokens, revoke_token
    Packages:     get_package, get_package_version, list_versions, search
    Dist-tags:    list_dist_tags, set_dist_tag, delete_dist_tag
    Lifecycle:    deprecate_version, unpublish_version, unpublish_package
    Maintainers:  list_maintainers, add_maintainer, remove_maintainer
    Access:       get_package_access, set_package_access,
                  grant_package_access, revoke_package_access,
                  get_package_visibility, list_package_collaborators,
                  set_package_mfa
    Orgs:         list_org_members, set_org_member_role,
                  remove_org_member, list_org_packages
    Teams:        list_org_teams, list_team_members, create_team,
                  delete_team, add_team_member, remove_team_member,
                  list_team_packages
    Trust:        list_trusted_publishers, add_trusted_publisher,
                  revoke_trusted_publisher
    Downloads:    get_downloads_point, get_downloads_range,
                  get_downloads_bulk, get_version_downloads
    Security:     security_audit, bulk_advisories, get_attestations
    Stars:        star_package, unstar_package

Notes:
    - Two hosts share the same bearer token: ``registry.npmjs.org`` for
      registry CRUD and ``api.npmjs.org`` for downloads stats.
    - Auth is ``Authorization: Bearer <token>``.
    - 2FA accounts may refuse token-only writes with a 401 asking for a
      one-time password; that maps to BAD_REQUEST so the caller can retry
      with ``otp`` where the capability accepts it.
    - Unpublish requires the current ``_rev`` from a GET first; the adapter
      handles that round-trip.
    - Package names may be scoped (``@scope/name``); the slash is URL-encoded
      for path segments by ``_pkg_path``. Every param-built segment goes
      through ``_seg``, which rejects dot segments the HTTP stack would
      collapse into a different path.
"""

import re
from typing import Any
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

REGISTRY_BASE = "https://registry.npmjs.org"
API_BASE = "https://api.npmjs.org"
UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I
)
ABBREVIATED_ACCEPT = "application/vnd.npm.install-v1+json"
PROFILE_FIELDS = ("fullname", "email", "homepage", "twitter", "github", "freenode")
MFA_BODIES = {
    "none": {"publish_requires_tfa": False},
    "publish": {"publish_requires_tfa": True, "automation_token_overrides_tfa": False},
    "automation": {
        "publish_requires_tfa": True,
        "automation_token_overrides_tfa": True,
    },
}


class NpmAdapter:
    def __init__(self) -> None:
        self._registry_factory = lambda session=None: HTTPClient(
            base_url=REGISTRY_BASE, session=session
        )
        self._api_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "npm.whoami": self._whoami,
            "npm.list_user_packages": self._list_user_packages,
            "npm.list_user_orgs": self._list_user_orgs,
            "npm.get_package": self._get_package,
            "npm.get_package_version": self._get_package_version,
            "npm.list_versions": self._list_versions,
            "npm.list_dist_tags": self._list_dist_tags,
            "npm.set_dist_tag": self._set_dist_tag,
            "npm.delete_dist_tag": self._delete_dist_tag,
            "npm.deprecate_version": self._deprecate_version,
            "npm.unpublish_version": self._unpublish_version,
            "npm.list_maintainers": self._list_maintainers,
            "npm.add_maintainer": self._add_maintainer,
            "npm.remove_maintainer": self._remove_maintainer,
            "npm.search": self._search,
            "npm.get_downloads_point": self._get_downloads_point,
            "npm.get_downloads_range": self._get_downloads_range,
            "npm.list_org_members": self._list_org_members,
            "npm.set_org_member_role": self._set_org_member_role,
            "npm.remove_org_member": self._remove_org_member,
            "npm.get_package_access": self._get_package_access,
            "npm.set_package_access": self._set_package_access,
            "npm.grant_package_access": self._grant_package_access,
            "npm.revoke_package_access": self._revoke_package_access,
            "npm.list_org_teams": self._list_org_teams,
            "npm.list_team_members": self._list_team_members,
            "npm.security_audit": self._security_audit,
            "npm.star_package": self._star_package,
            "npm.unstar_package": self._unstar_package,
            "npm.ping": self._ping,
            "npm.list_registry_keys": self._list_registry_keys,
            "npm.get_user": self._get_user,
            "npm.get_profile": self._get_profile,
            "npm.update_profile": self._update_profile,
            "npm.list_tokens": self._list_tokens,
            "npm.revoke_token": self._revoke_token,
            "npm.unpublish_package": self._unpublish_package,
            "npm.get_package_visibility": self._get_package_visibility,
            "npm.list_package_collaborators": self._list_package_collaborators,
            "npm.set_package_mfa": self._set_package_mfa,
            "npm.list_org_packages": self._list_org_packages,
            "npm.create_team": self._create_team,
            "npm.delete_team": self._delete_team,
            "npm.add_team_member": self._add_team_member,
            "npm.remove_team_member": self._remove_team_member,
            "npm.list_team_packages": self._list_team_packages,
            "npm.list_trusted_publishers": self._list_trusted_publishers,
            "npm.add_trusted_publisher": self._add_trusted_publisher,
            "npm.revoke_trusted_publisher": self._revoke_trusted_publisher,
            "npm.get_downloads_bulk": self._get_downloads_bulk,
            "npm.get_version_downloads": self._get_version_downloads,
            "npm.bulk_advisories": self._bulk_advisories,
            "npm.get_attestations": self._get_attestations,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "npm.whoami", credentials)

    # ---- auth & request plumbing ------------------------------------------

    def _auth_headers(self, credentials: dict) -> dict:
        token = credentials.get("access_token") or credentials.get("api_key")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        return {"Authorization": f"Bearer {token}"}

    def _registry_get(self, path: str, credentials: dict, **kw: Any) -> Any:
        return self._registry_request("GET", path, credentials, **kw)

    def _registry_request(
        self,
        method: str,
        path: str,
        credentials: dict,
        otp: str | None = None,
        **kw: Any,
    ) -> Any:
        http = self._registry_factory()
        headers = self._auth_headers(credentials)
        if otp:
            headers["npm-otp"] = otp
        headers.update(kw.pop("headers", {}) or {})
        resp = http.request(
            method, path, headers=headers, extra_ok_statuses=(401,), **kw
        )
        if resp.status_code == 401:
            raise _unauthorized(resp)
        return _json(resp)

    def _api_get(self, path: str, credentials: dict, **kw: Any) -> Any:
        http = self._api_factory()
        headers = self._auth_headers(credentials)
        headers.update(kw.pop("headers", {}) or {})
        resp = http.get(path, headers=headers, **kw)
        return _json(resp)

    # ---- identity ---------------------------------------------------------

    def _whoami(self, params: dict, credentials: dict) -> dict:
        payload = self._registry_get("/-/whoami", credentials) or {}
        # Defensive: npm's /-/whoami only returns {username} today, but strip
        # any token-shaped fields if a future API rev adds them so a narrow
        # capability can't be used to read the caller's PAT back out.
        payload = scrub.drop(payload, ["token", "access_token", "api_token"])
        return {"username": payload.get("username")}

    def _list_user_packages(self, params: dict, credentials: dict) -> dict:
        username = params.get("username")
        if not username:
            who = self._registry_get("/-/whoami", credentials) or {}
            username = who.get("username")
        if not username:
            raise ExecutionError(BAD_REQUEST, "could not resolve username")
        payload = self._registry_get(f"/-/user/{_seg(username)}/package", credentials)
        return {
            "packages": [
                {"name": name, "role": role} for name, role in (payload or {}).items()
            ]
        }

    def _list_user_orgs(self, params: dict, credentials: dict) -> dict:
        payload = self._registry_get("/-/org", credentials)
        return {
            "orgs": [
                {"name": name, "role": role} for name, role in (payload or {}).items()
            ]
        }

    # ---- packages ---------------------------------------------------------

    def _get_package(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        headers = {}
        if params.get("abbreviated"):
            headers["Accept"] = ABBREVIATED_ACCEPT
        payload = self._registry_get(
            f"/{_pkg_path(name)}", credentials, headers=headers
        )
        return {"package": payload or {}}

    def _get_package_version(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        version = _required(params, "version")
        payload = self._registry_get(f"/{_pkg_path(name)}/{_seg(version)}", credentials)
        return {"manifest": payload or {}}

    def _list_versions(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        payload = self._registry_get(f"/{_pkg_path(name)}", credentials) or {}
        times = payload.get("time") or {}
        versions = list((payload.get("versions") or {}).keys())
        return {
            "versions": [{"version": v, "published_at": times.get(v)} for v in versions]
        }

    # ---- dist-tags --------------------------------------------------------

    def _list_dist_tags(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        payload = self._registry_get(
            f"/-/package/{_pkg_path(name)}/dist-tags", credentials
        )
        return {"dist_tags": payload or {}}

    def _set_dist_tag(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        tag = _required(params, "tag")
        version = _required(params, "version")
        self._registry_request(
            "PUT",
            f"/-/package/{_pkg_path(name)}/dist-tags/{_seg(tag)}",
            credentials,
            data=f'"{version}"',
            headers={"Content-Type": "application/json"},
        )
        return {"ok": True}

    def _delete_dist_tag(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        tag = _required(params, "tag")
        if tag == "latest":
            raise ExecutionError(BAD_REQUEST, "cannot delete the 'latest' dist-tag")
        self._registry_request(
            "DELETE",
            f"/-/package/{_pkg_path(name)}/dist-tags/{_seg(tag)}",
            credentials,
        )
        return {"ok": True}

    # ---- lifecycle --------------------------------------------------------

    def _deprecate_version(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        version = _required(params, "version")
        if "message" not in params:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: message")
        message = params["message"]

        doc = self._registry_get(f"/{_pkg_path(name)}", credentials) or {}
        versions = doc.get("versions") or {}
        target = versions.get(version)
        if not target:
            raise ExecutionError(UPSTREAM_ERROR, f"version not found: {version}")
        target["deprecated"] = message
        body = {
            "_id": doc.get("_id") or name,
            "name": doc.get("name") or name,
            "versions": versions,
        }
        rev = doc.get("_rev")
        if rev:
            body["_rev"] = rev
        self._registry_request(
            "PUT",
            f"/{_pkg_path(name)}",
            credentials,
            json=body,
            headers={"Content-Type": "application/json"},
        )
        return {"ok": True}

    def _unpublish_version(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        version = _required(params, "version")

        doc = self._registry_get(f"/{_pkg_path(name)}", credentials) or {}
        rev = doc.get("_rev")
        if not rev:
            raise ExecutionError(UPSTREAM_ERROR, "package has no _rev to unpublish")
        # Remove the targeted version from the doc and PUT it back.
        versions = dict(doc.get("versions") or {})
        if version not in versions:
            raise ExecutionError(UPSTREAM_ERROR, f"version not found: {version}")
        del versions[version]
        dist_tags = {
            t: v for t, v in (doc.get("dist-tags") or {}).items() if v != version
        }
        body = {
            "_id": doc.get("_id") or name,
            "_rev": rev,
            "name": doc.get("name") or name,
            "versions": versions,
            "dist-tags": dist_tags,
        }
        self._registry_request(
            "PUT",
            f"/{_pkg_path(name)}/-rev/{_seg(rev)}",
            credentials,
            json=body,
            headers={"Content-Type": "application/json"},
        )
        return {"ok": True}

    # ---- maintainers ------------------------------------------------------

    def _list_maintainers(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        payload = self._registry_get(f"/{_pkg_path(name)}", credentials) or {}
        return {"maintainers": payload.get("maintainers") or []}

    def _add_maintainer(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        username = _required(params, "username")
        # Granular tokens: PUT collaborator with read-write.
        self._registry_request(
            "PUT",
            f"/-/package/{_pkg_path(name)}/collaborators/{_seg(username)}",
            credentials,
            json={"permissions": "read-write"},
            headers={"Content-Type": "application/json"},
        )
        return {"ok": True}

    def _remove_maintainer(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        username = _required(params, "username")
        self._registry_request(
            "DELETE",
            f"/-/package/{_pkg_path(name)}/collaborators/{_seg(username)}",
            credentials,
        )
        return {"ok": True}

    # ---- search -----------------------------------------------------------

    def _search(self, params: dict, credentials: dict) -> dict:
        text = _required(params, "text")
        query = {"text": text}
        for k in ("size", "from", "quality", "popularity", "maintenance"):
            if params.get(k) is not None:
                query[k] = params[k]
        payload = self._registry_get("/-/v1/search", credentials, params=query) or {}
        return {
            "objects": payload.get("objects") or [],
            "total": payload.get("total", 0),
        }

    # ---- downloads --------------------------------------------------------

    def _get_downloads_point(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        period = _required(params, "period")
        payload = self._api_get(
            f"/downloads/point/{_seg(period, safe=':-')}/{_pkg_path(name)}",
            credentials,
        )
        return payload or {}

    def _get_downloads_range(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        start = _required(params, "start")
        end = _required(params, "end")
        payload = (
            self._api_get(
                f"/downloads/range/{quote(start, safe='-')}:"
                f"{quote(end, safe='-')}/{_pkg_path(name)}",
                credentials,
            )
            or {}
        )
        return {"downloads": payload.get("downloads") or []}

    # ---- orgs -------------------------------------------------------------

    def _list_org_members(self, params: dict, credentials: dict) -> dict:
        org = _org(params)
        payload = self._registry_get(f"/-/org/{org}/user", credentials)
        return {
            "members": [
                {"username": name, "role": role}
                for name, role in (payload or {}).items()
            ]
        }

    def _set_org_member_role(self, params: dict, credentials: dict) -> dict:
        org = _org(params)
        username = _required(params, "username")
        role = _required(params, "role")
        self._registry_request(
            "PUT",
            f"/-/org/{org}/user",
            credentials,
            json={"user": username, "role": role},
            headers={"Content-Type": "application/json"},
        )
        return {"ok": True}

    def _remove_org_member(self, params: dict, credentials: dict) -> dict:
        org = _org(params)
        username = _required(params, "username")
        self._registry_request(
            "DELETE",
            f"/-/org/{org}/user",
            credentials,
            json={"user": username},
            headers={"Content-Type": "application/json"},
        )
        return {"ok": True}

    def _list_org_teams(self, params: dict, credentials: dict) -> dict:
        org = _org(params)
        payload = self._registry_get(f"/-/org/{org}/team", credentials) or []
        return {"teams": payload if isinstance(payload, list) else []}

    def _list_team_members(self, params: dict, credentials: dict) -> dict:
        payload = self._registry_get(f"{_team_path(params)}/user", credentials) or []
        return {"members": payload if isinstance(payload, list) else []}

    # ---- access -----------------------------------------------------------

    def _get_package_access(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        payload = (
            self._registry_get(f"/-/package/{_pkg_path(name)}/access", credentials)
            or {}
        )
        # The access endpoint lists collaborators and granted permissions; if
        # the API ever echoes per-collaborator token material, strip it so a
        # narrow capability can't enumerate sibling credentials.
        payload = scrub.drop(payload, ["token", "tokens"])
        return payload

    def _set_package_access(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        access = _required(params, "access")
        if access not in ("public", "restricted"):
            raise ExecutionError(BAD_REQUEST, "access must be 'public' or 'restricted'")
        self._registry_request(
            "POST",
            f"/-/package/{_pkg_path(name)}/access",
            credentials,
            json={"access": access},
            headers={"Content-Type": "application/json"},
        )
        return {"ok": True}

    def _grant_package_access(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        permissions = _required(params, "permissions")
        if permissions not in ("read-only", "read-write"):
            raise ExecutionError(
                BAD_REQUEST, "permissions must be 'read-only' or 'read-write'"
            )
        username = params.get("username")
        org = params.get("org_name")
        team = params.get("team_name")
        if username and (org or team):
            raise ExecutionError(
                BAD_REQUEST,
                "specify either username or (org_name + team_name), not both",
            )
        if username:
            self._registry_request(
                "PUT",
                f"/-/package/{_pkg_path(name)}/collaborators/{_seg(username)}",
                credentials,
                json={"permissions": permissions},
                headers={"Content-Type": "application/json"},
            )
        elif org and team:
            self._registry_request(
                "PUT",
                f"{_team_path(params)}/package",
                credentials,
                json={"package": name, "permissions": permissions},
                headers={"Content-Type": "application/json"},
            )
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "specify either username or (org_name + team_name)",
            )
        return {"ok": True}

    def _revoke_package_access(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        username = params.get("username")
        org = params.get("org_name")
        team = params.get("team_name")
        if username and (org or team):
            raise ExecutionError(
                BAD_REQUEST,
                "specify either username or (org_name + team_name), not both",
            )
        if username:
            self._registry_request(
                "DELETE",
                f"/-/package/{_pkg_path(name)}/collaborators/{_seg(username)}",
                credentials,
            )
        elif org and team:
            self._registry_request(
                "DELETE",
                f"{_team_path(params)}/package",
                credentials,
                json={"package": name},
                headers={"Content-Type": "application/json"},
            )
        else:
            raise ExecutionError(
                BAD_REQUEST,
                "specify either username or (org_name + team_name)",
            )
        return {"ok": True}

    # ---- audit ------------------------------------------------------------

    def _security_audit(self, params: dict, credentials: dict) -> dict:
        payload = params.get("audit_payload")
        if not isinstance(payload, dict):
            raise ExecutionError(
                BAD_REQUEST, "audit_payload must be an object derived from a lockfile"
            )
        quick = bool(params.get("quick"))
        path = (
            "/-/npm/v1/security/audits/quick" if quick else "/-/npm/v1/security/audits"
        )
        result = (
            self._registry_request(
                "POST",
                path,
                credentials,
                json=payload,
                headers={"Content-Type": "application/json"},
            )
            or {}
        )
        return result

    # ---- stars ------------------------------------------------------------

    def _star_package(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        who = self._registry_get("/-/whoami", credentials) or {}
        username = who.get("username")
        if not username:
            raise ExecutionError(UPSTREAM_ERROR, "could not resolve username")
        doc = self._registry_get(f"/{_pkg_path(name)}", credentials) or {}
        users = dict(doc.get("users") or {})
        users[username] = True
        body = {
            "_id": doc.get("_id") or name,
            "name": doc.get("name") or name,
            "users": users,
        }
        rev = doc.get("_rev")
        if rev:
            body["_rev"] = rev
        self._registry_request(
            "PUT",
            f"/{_pkg_path(name)}",
            credentials,
            json=body,
            headers={"Content-Type": "application/json"},
        )
        return {"ok": True}

    def _unstar_package(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        who = self._registry_get("/-/whoami", credentials) or {}
        username = who.get("username")
        if not username:
            raise ExecutionError(UPSTREAM_ERROR, "could not resolve username")
        doc = self._registry_get(f"/{_pkg_path(name)}", credentials) or {}
        users = dict(doc.get("users") or {})
        users.pop(username, None)
        body = {
            "_id": doc.get("_id") or name,
            "name": doc.get("name") or name,
            "users": users,
        }
        rev = doc.get("_rev")
        if rev:
            body["_rev"] = rev
        self._registry_request(
            "PUT",
            f"/{_pkg_path(name)}",
            credentials,
            json=body,
            headers={"Content-Type": "application/json"},
        )
        return {"ok": True}

    # ---- registry ---------------------------------------------------------

    def _ping(self, params: dict, credentials: dict) -> dict:
        payload = self._registry_get("/-/ping", credentials)
        return {"ok": True, "details": payload or {}}

    def _list_registry_keys(self, params: dict, credentials: dict) -> dict:
        payload = self._registry_get("/-/npm/v1/keys", credentials) or {}
        return {"keys": payload.get("keys") or []}

    # ---- profile & tokens -------------------------------------------------

    def _get_user(self, params: dict, credentials: dict) -> dict:
        username = _required(params, "username")
        payload = (
            self._registry_get(
                f"/-/user/org.couchdb.user:{_seg(username)}", credentials
            )
            or {}
        )
        # password_scheme / derived_key / salt: legacy CouchDB credential fields.
        payload = scrub.drop(
            payload, ["password", "password_scheme", "derived_key", "salt", "token"]
        )
        return {"user": payload}

    def _get_profile(self, params: dict, credentials: dict) -> dict:
        payload = self._registry_get("/-/npm/v1/user", credentials) or {}
        return {"profile": _scrub_profile(payload)}

    def _update_profile(self, params: dict, credentials: dict) -> dict:
        if params.get("email") == "":
            raise ExecutionError(BAD_REQUEST, "email cannot be cleared")
        body = {
            k: (None if params[k] == "" else params[k])
            for k in PROFILE_FIELDS
            if k in params and params[k] is not None
        }
        if not body:
            raise ExecutionError(
                BAD_REQUEST, f"provide at least one of: {', '.join(PROFILE_FIELDS)}"
            )
        payload = (
            self._registry_request(
                "POST",
                "/-/npm/v1/user",
                credentials,
                json=body,
                headers={"Content-Type": "application/json"},
            )
            or {}
        )
        return {"profile": _scrub_profile(payload)}

    def _list_tokens(self, params: dict, credentials: dict) -> dict:
        try:
            page = int(params.get("page") or 0)
            per_page = int(params.get("per_page") or 25)
        except (TypeError, ValueError) as e:
            raise ExecutionError(
                BAD_REQUEST, "page and per_page must be integers"
            ) from e
        if page < 0 or not 1 <= per_page <= 100:
            raise ExecutionError(
                BAD_REQUEST, "page must be >= 0 and per_page between 1 and 100"
            )
        payload = (
            self._registry_get(
                "/-/npm/v1/tokens",
                credentials,
                params={"page": page, "perPage": per_page},
            )
            or {}
        )
        # token: the registry echoes a prefix of the secret; never return it.
        tokens = [scrub.drop(t, ["token"]) for t in payload.get("objects") or []]
        has_next = bool((payload.get("urls") or {}).get("next"))
        return {
            "tokens": tokens,
            "total": payload.get("total", len(tokens)),
            "next_page": page + 1 if has_next else None,
        }

    def _revoke_token(self, params: dict, credentials: dict) -> dict:
        key = _required(params, "token_key")
        self._registry_request(
            "DELETE", f"/-/npm/v1/tokens/token/{_seg(key)}", credentials
        )
        return {"ok": True}

    # ---- package removal --------------------------------------------------

    def _unpublish_package(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        if params.get("confirm_package_name") != name:
            raise ExecutionError(
                BAD_REQUEST, "confirm_package_name must match package_name"
            )
        doc = (
            self._registry_get(
                f"/{_pkg_path(name)}", credentials, params={"write": "true"}
            )
            or {}
        )
        rev = doc.get("_rev")
        if not rev:
            raise ExecutionError(UPSTREAM_ERROR, "package has no _rev to unpublish")
        self._registry_request(
            "DELETE", f"/{_pkg_path(name)}/-rev/{_seg(rev)}", credentials
        )
        return {"ok": True}

    # ---- access extras ----------------------------------------------------

    def _get_package_visibility(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        payload = (
            self._registry_get(f"/-/package/{_pkg_path(name)}/visibility", credentials)
            or {}
        )
        return {"public": bool(payload.get("public"))}

    def _list_package_collaborators(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        payload = self._registry_get(
            f"/-/package/{_pkg_path(name)}/collaborators", credentials
        )
        return {
            "collaborators": [
                {"username": user, "permissions": perm}
                for user, perm in (payload or {}).items()
            ]
        }

    def _set_package_mfa(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        mfa = _required(params, "mfa")
        body = MFA_BODIES.get(mfa)
        if body is None:
            raise ExecutionError(
                BAD_REQUEST, "mfa must be 'none', 'publish' or 'automation'"
            )
        self._registry_request(
            "POST",
            f"/-/package/{_pkg_path(name)}/access",
            credentials,
            json=body,
            headers={"Content-Type": "application/json"},
        )
        return {"ok": True}

    # ---- org packages & teams ---------------------------------------------

    def _list_org_packages(self, params: dict, credentials: dict) -> dict:
        scope = _org(params)
        try:
            payload = self._registry_get(f"/-/org/{scope}/package", credentials)
        except ExecutionError as e:
            if e.code != NOT_FOUND:
                raise
            payload = self._registry_get(f"/-/user/{scope}/package", credentials)
        return {
            "packages": [
                {"name": pkg, "permissions": perm}
                for pkg, perm in (payload or {}).items()
            ]
        }

    def _create_team(self, params: dict, credentials: dict) -> dict:
        org = _org(params)
        team = _required(params, "team_name")
        body = {"name": team}
        if params.get("description"):
            body["description"] = params["description"]
        payload = self._registry_request(
            "PUT",
            f"/-/org/{org}/team",
            credentials,
            json=body,
            headers={"Content-Type": "application/json"},
        )
        return {"team": payload or {"name": team}}

    def _delete_team(self, params: dict, credentials: dict) -> dict:
        self._registry_request("DELETE", _team_path(params), credentials)
        return {"ok": True}

    def _add_team_member(self, params: dict, credentials: dict) -> dict:
        username = _required(params, "username").lstrip("@")
        self._registry_request(
            "PUT",
            f"{_team_path(params)}/user",
            credentials,
            json={"user": username},
            headers={"Content-Type": "application/json"},
        )
        return {"ok": True}

    def _remove_team_member(self, params: dict, credentials: dict) -> dict:
        username = _required(params, "username").lstrip("@")
        self._registry_request(
            "DELETE",
            f"{_team_path(params)}/user",
            credentials,
            json={"user": username},
            headers={"Content-Type": "application/json"},
        )
        return {"ok": True}

    def _list_team_packages(self, params: dict, credentials: dict) -> dict:
        payload = self._registry_get(f"{_team_path(params)}/package", credentials)
        return {
            "packages": [
                {"name": pkg, "permissions": perm}
                for pkg, perm in (payload or {}).items()
            ]
        }

    # ---- trusted publishing -----------------------------------------------

    def _list_trusted_publishers(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        payload = self._registry_get(
            f"/-/package/{_pkg_path(name)}/trust", credentials, otp=params.get("otp")
        )
        return {"trusted_publishers": _as_list(payload)}

    def _add_trusted_publisher(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        config = _trust_config(params)
        permissions = []
        if params.get("allow_publish", True):
            permissions.append("createPackage")
        if params.get("allow_stage_publish"):
            permissions.append("createStagedPackage")
        if not permissions:
            raise ExecutionError(
                BAD_REQUEST, "enable allow_publish or allow_stage_publish"
            )
        config["permissions"] = permissions
        payload = self._registry_request(
            "POST",
            f"/-/package/{_pkg_path(name)}/trust",
            credentials,
            otp=params.get("otp"),
            json=[config],
            headers={"Content-Type": "application/json"},
        )
        return {"trusted_publishers": _as_list(payload)}

    def _revoke_trusted_publisher(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        trust_id = _required(params, "trust_id")
        self._registry_request(
            "DELETE",
            f"/-/package/{_pkg_path(name)}/trust/{_seg(trust_id)}",
            credentials,
            otp=params.get("otp"),
        )
        return {"ok": True}

    # ---- downloads extras -------------------------------------------------

    def _get_downloads_bulk(self, params: dict, credentials: dict) -> dict:
        names = _required(params, "package_names")
        period = _required(params, "period")
        if not isinstance(names, list) or not 1 <= len(names) <= 128:
            raise ExecutionError(
                BAD_REQUEST, "package_names must be a list of 1 to 128 names"
            )
        if any(not isinstance(n, str) or not n or n.startswith("@") for n in names):
            raise ExecutionError(
                BAD_REQUEST, "bulk downloads only support unscoped package names"
            )
        joined = ",".join(_seg(n) for n in names)
        payload = self._api_get(
            f"/downloads/point/{_seg(period)}/{joined}", credentials
        )
        if len(names) == 1:
            payload = {names[0]: payload}
        return {"downloads": payload or {}}

    def _get_version_downloads(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        payload = self._api_get(f"/versions/{_pkg_path(name)}/last-week", credentials)
        return payload or {}

    # ---- security extras --------------------------------------------------

    def _bulk_advisories(self, params: dict, credentials: dict) -> dict:
        packages = params.get("packages")
        if not isinstance(packages, dict) or not packages:
            raise ExecutionError(
                BAD_REQUEST, "packages must be a map of package name to versions"
            )
        payload = self._registry_request(
            "POST",
            "/-/npm/v1/security/advisories/bulk",
            credentials,
            json=packages,
            headers={"Content-Type": "application/json"},
        )
        return {"advisories": payload or {}}

    def _get_attestations(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "package_name")
        version = _required(params, "version")
        payload = (
            self._registry_get(
                f"/-/npm/v1/attestations/{_pkg_path(name)}@{_seg(version)}",
                credentials,
            )
            or {}
        )
        return {"attestations": payload.get("attestations") or []}


# ---- module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(value: Any, safe: str = "") -> str:
    """Quote one path segment, rejecting values that are empty or dot segments."""
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe=safe)


def _pkg_path(name: str) -> str:
    """URL-encode a package name preserving the leading @ on scoped names."""
    if name.startswith("@"):
        scope, _, rest = name[1:].partition("/")
        if rest:
            return f"@{quote(scope, safe='')}%2F{quote(rest, safe='')}"
        return f"@{quote(scope, safe='')}"
    return _seg(name)


def _org(params: dict) -> str:
    return _seg(_required(params, "org_name").lstrip("@"))


def _team_path(params: dict) -> str:
    org = _required(params, "org_name").lstrip("@")
    team = _required(params, "team_name").lstrip("@")
    if team.startswith(f"{org}:"):
        team = team[len(org) + 1 :]
    return f"/-/team/{_seg(org)}/{_seg(team)}"


def _as_list(payload: Any) -> list:
    if isinstance(payload, list):
        return payload
    return [payload] if payload else []


def _unauthorized(resp) -> ExecutionError:
    headers = {k.lower(): v for k, v in (resp.headers or {}).items()}
    text = resp.text or ""
    if "otp" in headers.get("www-authenticate", "").lower() or (
        "one-time pass" in text.lower()
    ):
        return ExecutionError(
            BAD_REQUEST,
            "npm requires a one-time password for this operation; pass otp",
        )
    return ExecutionError(INVALID_TOKEN, text[:200] or "unauthorized")


def _scrub_profile(payload: Any) -> Any:
    # token / password: never echo credential material from the profile API.
    return scrub.drop(payload, ["token", "password", "newPassword"])


def _trust_config(params: dict) -> dict:
    provider = _required(params, "provider_type")
    environment = params.get("environment")
    if provider == "github":
        repository = _required(params, "repository")
        file = _trust_file(params)
        if not file.endswith((".yml", ".yaml")):
            raise ExecutionError(BAD_REQUEST, "file must end in .yml or .yaml")
        claims = {"repository": repository, "workflow_ref": {"file": file}}
    elif provider == "gitlab":
        claims = {
            "project_path": _required(params, "project"),
            "ci_config_ref_uri": {"file": _trust_file(params)},
        }
    elif provider == "circleci":
        if environment:
            raise ExecutionError(
                BAD_REQUEST, "environment is not supported for circleci"
            )
        vcs_origin = _required(params, "circleci_vcs_origin")
        parts = vcs_origin.split("/")
        if "://" in vcs_origin or len(parts) < 3 or not all(parts):
            raise ExecutionError(
                BAD_REQUEST,
                "circleci_vcs_origin must be host/owner/repo without a scheme",
            )
        claims = {
            "oidc.circleci.com/org-id": _uuid(params, "circleci_org_id"),
            "oidc.circleci.com/project-id": _uuid(params, "circleci_project_id"),
            "oidc.circleci.com/pipeline-definition-id": _uuid(
                params, "circleci_pipeline_definition_id"
            ),
            "oidc.circleci.com/vcs-origin": vcs_origin,
        }
        context_ids = params.get("circleci_context_ids")
        if context_ids:
            if not isinstance(context_ids, list) or not all(
                isinstance(c, str) and UUID_RE.match(c) for c in context_ids
            ):
                raise ExecutionError(
                    BAD_REQUEST, "circleci_context_ids must be a list of UUIDs"
                )
            claims["oidc.circleci.com/context-ids"] = context_ids
    else:
        raise ExecutionError(
            BAD_REQUEST, "provider_type must be 'github', 'gitlab' or 'circleci'"
        )
    if environment:
        claims["environment"] = environment
    return {"type": provider, "claims": claims}


def _trust_file(params: dict) -> str:
    file = _required(params, "file")
    if "/" in file:
        raise ExecutionError(BAD_REQUEST, "file must be a file name, not a path")
    return file


def _uuid(params: dict, name: str) -> str:
    value = _required(params, name)
    if not isinstance(value, str) or not UUID_RE.match(value):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a UUID")
    return value


def _json(resp) -> Any:
    try:
        return resp.json() if resp.content else None
    except ValueError as e:
        raise ExecutionError(
            UPSTREAM_ERROR, f"non-JSON response: {resp.text[:200]}"
        ) from e
