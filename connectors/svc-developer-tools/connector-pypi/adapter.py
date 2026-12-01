"""PyPI provider adapter -- pure business logic.

Capability map:
    Read (public):    get_project, get_release, list_releases,
                      list_release_files, get_latest_version, simple_index,
                      search_xmlrpc, get_project_stats, list_user_projects,
                      get_vulnerabilities, list_classifiers, list_journal,
                      get_file_core_metadata, get_file_provenance,
                      get_index_stats, get_download_history,
                      list_new_projects, list_project_roles
    XML-RPC (public): get_last_serial, list_changelog_since_serial
    Token (parsed):   list_my_projects
    Write (Basic):    yank_release, unyank_release, delete_release,
                      upload_release

Notes:
    - Read endpoints (pypi.org/pypi/<name>/json, simple/, stats) are
      unauthenticated. Writes hit upload.pypi.org/legacy/ with HTTP Basic
      auth (username '__token__', password = the pypi-... macaroon).
    - The legacy upload endpoint requires multipart/form-data, including
      for the :action=yank/unyank/remove_pkg "JSON-ish" calls.
    - XML-RPC lives at pypi.org/pypi. Only the supported mirroring methods
      (changelog_last_serial, changelog_since_serial) are exposed; PyPI
      rate-limits XML-RPC heavily and faults on the retired methods.
    - Token scope is encoded inside the macaroon body. ``list_my_projects``
      base64-decodes the token suffix and scans for the ``projects`` caveat
      without an upstream call.
"""

import base64
import hashlib
import ipaddress
import json
import re
import socket
import xmlrpc.client
from email.parser import HeaderParser
from typing import Any
from urllib.parse import quote, urljoin, urlsplit, urlunsplit

import requests
from requests.adapters import HTTPAdapter

from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NO_VERIFY_METHOD,
    NOT_FOUND,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)

PYPI_BASE = "https://pypi.org"
UPLOAD_BASE = "https://upload.pypi.org"
PYPISTATS_BASE = "https://pypistats.org"
FILES_HOST = "files.pythonhosted.org"

_FILENAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+!-]*$")
_PYTHON_VERSION_RE = re.compile(r"^[0-9]+(\.[0-9]+)?$")
_DOWNLOAD_BREAKDOWNS = ("overall", "python_major", "python_minor", "system")
_DOWNLOAD_OS = ("windows", "linux", "darwin", "other")
_DEFAULT_METADATA_VERSION = "2.1"
_REDIRECT_STATUSES = (301, 302, 303, 307, 308)
_MAX_REDIRECTS = 5
_NAT64 = ipaddress.ip_network("64:ff9b::/96")
_MULTI_USE_METADATA = {
    "Classifier",
    "Dynamic",
    "License-File",
    "Obsoletes-Dist",
    "Platform",
    "Project-URL",
    "Provides-Dist",
    "Provides-Extra",
    "Requires-Dist",
    "Requires-External",
    "Supported-Platform",
}


class PyPIAdapter:
    def __init__(self) -> None:
        self._http_factory = lambda session=None: HTTPClient(
            base_url="", session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "pypi.get_project": self._get_project,
            "pypi.get_release": self._get_release,
            "pypi.list_releases": self._list_releases,
            "pypi.list_release_files": self._list_release_files,
            "pypi.get_latest_version": self._get_latest_version,
            "pypi.simple_index": self._simple_index,
            "pypi.search_xmlrpc": self._search,
            "pypi.get_project_stats": self._get_project_stats,
            "pypi.list_user_projects": self._list_user_projects,
            "pypi.list_my_projects": self._list_my_projects,
            "pypi.yank_release": self._yank_release,
            "pypi.unyank_release": self._unyank_release,
            "pypi.delete_release": self._delete_release,
            "pypi.upload_release": self._upload_release,
            "pypi.get_vulnerabilities": self._get_vulnerabilities,
            "pypi.list_classifiers": self._list_classifiers,
            "pypi.list_journal": self._list_journal,
            "pypi.get_file_core_metadata": self._get_file_core_metadata,
            "pypi.get_file_provenance": self._get_file_provenance,
            "pypi.list_project_roles": self._list_project_roles,
            "pypi.get_index_stats": self._get_index_stats,
            "pypi.get_download_history": self._get_download_history,
            "pypi.list_new_projects": self._list_new_projects,
            "pypi.get_last_serial": self._get_last_serial,
            "pypi.list_changelog_since_serial": self._list_changelog_since_serial,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        """Check the token shape without calling PyPI.

        PyPI API tokens only authenticate against the legacy upload
        endpoint, which has no read-only probe. A well-formed token is
        reported as NO_VERIFY_METHOD rather than verified.
        """
        token = credentials.get("api_token") or credentials.get("access_token")
        if not token:
            return _verify_result(
                False, "missing api_token in credentials", INVALID_TOKEN
            )
        if not token.startswith("pypi-") or len(token) <= len("pypi-"):
            return _verify_result(
                False,
                "api_token is not a PyPI token (expected pypi-...)",
                INVALID_TOKEN,
            )
        return _verify_result(
            False,
            "PyPI has no read-only endpoint that authenticates API tokens",
            NO_VERIFY_METHOD,
        )

    # ---- read: project / releases -----------------------------------------

    def _get_project(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        return self._get_json_pypi(f"/pypi/{_segment(name)}/json")

    def _get_release(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        version = _require(params, "version")
        return self._get_json_pypi(f"/pypi/{_segment(name)}/{_segment(version)}/json")

    def _list_releases(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        doc = self._get_json_pypi(f"/pypi/{_segment(name)}/json")
        releases_map = doc.get("releases") or {}
        out = []
        for version, files in releases_map.items():
            uploaded_at = ""
            yanked = False
            yank_reason = None
            if isinstance(files, list) and files:
                first = files[0]
                uploaded_at = first.get("upload_time_iso_8601") or first.get(
                    "upload_time", ""
                )
                yanked = bool(first.get("yanked", False))
                yank_reason = first.get("yanked_reason")
            out.append(
                {
                    "version": version,
                    "uploaded_at": uploaded_at,
                    "yanked": yanked,
                    "yank_reason": yank_reason,
                }
            )
        return {"releases": out}

    def _list_release_files(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        version = _require(params, "version")
        doc = self._get_json_pypi(f"/pypi/{_segment(name)}/{_segment(version)}/json")
        files = []
        for entry in doc.get("urls") or []:
            digests = entry.get("digests") or {}
            files.append(
                {
                    "filename": entry.get("filename"),
                    "url": entry.get("url"),
                    "packagetype": entry.get("packagetype"),
                    "python_version": entry.get("python_version"),
                    "size": entry.get("size"),
                    "sha256": digests.get("sha256"),
                    "yanked": bool(entry.get("yanked", False)),
                }
            )
        return {"files": files}

    def _get_latest_version(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        doc = self._get_json_pypi(f"/pypi/{_segment(name)}/json")
        info = doc.get("info") or {}
        version = info.get("version", "")
        uploaded_at = ""
        urls = doc.get("urls") or []
        if urls:
            uploaded_at = urls[0].get("upload_time_iso_8601") or urls[0].get(
                "upload_time", ""
            )
        return {"version": version, "uploaded_at": uploaded_at}

    def _simple_index(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        http = self._http_factory()
        resp = http.get(
            f"{PYPI_BASE}/simple/{_segment(name)}/",
            headers={"Accept": "application/vnd.pypi.simple.v1+json"},
        )
        try:
            doc = resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON simple index: {resp.text[:200]}"
            ) from e
        meta = doc.get("meta") or {}
        return {
            "name": doc.get("name", name),
            "files": doc.get("files", []),
            "versions": doc.get("versions", []),
            "project_status": (doc.get("project-status") or {}).get("status"),
            "last_serial": meta.get("_last-serial"),
        }

    def _get_vulnerabilities(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        version = _require(params, "version")
        doc = self._get_json_pypi(f"/pypi/{_segment(name)}/{_segment(version)}/json")
        return {"vulnerabilities": doc.get("vulnerabilities", []) or []}

    def _get_file_core_metadata(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        version = _require(params, "version")
        filename = _require_filename(params)
        entry = self._find_release_file(name, version, filename)
        if not entry.get("core-metadata"):
            raise ExecutionError(
                NOT_FOUND, f"{filename} has no core metadata file on PyPI"
            )
        url = entry.get("url") or ""
        if urlsplit(url).hostname != FILES_HOST:
            raise ExecutionError(UPSTREAM_ERROR, f"unexpected file host in {url}")
        http = self._http_factory()
        resp = http.get(f"{url}.metadata")
        return {
            "filename": filename,
            "metadata": _parse_core_metadata(resp.text or ""),
        }

    def _get_file_provenance(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        version = _require(params, "version")
        filename = _require_filename(params)
        path = (
            f"/integrity/{_segment(name)}/{_segment(version)}/"
            f"{_segment(filename)}/provenance"
        )
        http = self._http_factory()
        resp = http.get(
            f"{PYPI_BASE}{path}",
            headers={"Accept": "application/vnd.pypi.integrity.v1+json"},
        )
        try:
            doc = resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON provenance: {resp.text[:200]}"
            ) from e
        bundles = doc.get("attestation_bundles") or []
        return {
            "version": doc.get("version"),
            "publishers": [b.get("publisher") for b in bundles if b.get("publisher")],
            "attestation_count": sum(len(b.get("attestations") or []) for b in bundles),
            "attestation_bundles": bundles,
        }

    def _find_release_file(self, name: str, version: str, filename: str) -> dict:
        doc = self._get_json_pypi(f"/pypi/{_segment(name)}/{_segment(version)}/json")
        for entry in doc.get("urls") or []:
            if entry.get("filename") == filename:
                return entry
        raise ExecutionError(NOT_FOUND, f"{filename} is not a file of {name} {version}")

    def _list_project_roles(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        doc = self._get_json_pypi(f"/pypi/{_segment(name)}/json")
        ownership = doc.get("ownership") or {}
        roles = [
            {"role": row.get("role"), "username": row.get("user")}
            for row in ownership.get("roles") or []
            if isinstance(row, dict)
        ]
        return {
            "project_name": name,
            "organization": ownership.get("organization"),
            "roles": roles,
        }

    # ---- read: XML-RPC ----------------------------------------------------

    def _get_last_serial(self, params: dict, credentials: dict) -> dict:
        serial = self._xmlrpc("changelog_last_serial")
        if not isinstance(serial, int) or isinstance(serial, bool):
            raise ExecutionError(
                UPSTREAM_ERROR, f"changelog_last_serial returned {serial!r}"
            )
        return {"serial": serial}

    def _list_changelog_since_serial(self, params: dict, credentials: dict) -> dict:
        since = params.get("since_serial")
        if since is None or isinstance(since, bool):
            raise ExecutionError(
                BAD_REQUEST, "missing required parameter: since_serial"
            )
        try:
            since = int(since)
        except (TypeError, ValueError) as e:
            raise ExecutionError(BAD_REQUEST, "since_serial must be an integer") from e
        if since < 0:
            raise ExecutionError(BAD_REQUEST, "since_serial must be >= 0")
        limit = params.get("limit")
        if isinstance(limit, bool):
            raise ExecutionError(BAD_REQUEST, "limit must be an integer")
        try:
            limit = 500 if limit is None else int(limit)
        except (TypeError, ValueError) as e:
            raise ExecutionError(BAD_REQUEST, "limit must be an integer") from e
        if not 1 <= limit <= 5000:
            raise ExecutionError(BAD_REQUEST, "limit must be between 1 and 5000")
        rows = self._xmlrpc("changelog_since_serial", since) or []
        events = []
        for row in rows:
            if not isinstance(row, (list, tuple)) or len(row) < 5:
                continue
            events.append(
                {
                    "project_name": row[0],
                    "version": row[1],
                    "timestamp": row[2],
                    "action": row[3],
                    "serial": row[4],
                }
            )
        page = events[:limit]
        has_more = len(events) > limit
        next_serial = page[-1]["serial"] if page else since
        return {"events": page, "next_serial": next_serial, "has_more": has_more}

    # ---- read: search / stats / users -------------------------------------

    def _search(self, params: dict, credentials: dict) -> dict:
        query = _require(params, "query")
        page = int(params.get("page") or 1)
        http = self._http_factory()
        resp = http.get(
            f"{PYPI_BASE}/search/",
            params={"q": query, "page": page},
        )
        html = resp.text or ""
        results = _parse_search_html(html)
        return {"results": results, "page": page}

    def _get_project_stats(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        period = params.get("period") or "month"
        http = self._http_factory()
        resp = http.get(
            f"{PYPISTATS_BASE}/api/packages/{_segment(name)}/recent",
            params={"period": period},
        )
        try:
            payload = resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON stats response: {resp.text[:200]}"
            ) from e
        data = payload.get("data") or {}
        return {
            "downloads": {
                "last_day": data.get("last_day", 0),
                "last_week": data.get("last_week", 0),
                "last_month": data.get("last_month", 0),
            },
            "package": payload.get("package", name),
        }

    def _get_index_stats(self, params: dict, credentials: dict) -> dict:
        http = self._http_factory()
        resp = http.get(f"{PYPI_BASE}/stats/", headers={"Accept": "application/json"})
        try:
            doc = resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON stats response: {resp.text[:200]}"
            ) from e
        top = [
            {"name": pkg, "size": (info or {}).get("size")}
            for pkg, info in (doc.get("top_packages") or {}).items()
        ]
        top.sort(key=lambda p: p["size"] or 0, reverse=True)
        return {
            "total_packages_size": doc.get("total_packages_size"),
            "top_packages": top,
        }

    def _get_download_history(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        breakdown = params.get("breakdown") or "overall"
        if breakdown not in _DOWNLOAD_BREAKDOWNS:
            raise ExecutionError(BAD_REQUEST, f"unsupported breakdown: {breakdown}")
        query: dict = {}
        if breakdown == "overall" and params.get("mirrors") is not None:
            query["mirrors"] = "true" if params["mirrors"] else "false"
        if breakdown.startswith("python_") and params.get("python_version"):
            version = str(params["python_version"])
            if not _PYTHON_VERSION_RE.match(version):
                raise ExecutionError(
                    BAD_REQUEST, "python_version must look like '3' or '3.12'"
                )
            query["version"] = version
        os_filter = params.get("os") if breakdown == "system" else None
        if os_filter:
            if os_filter not in _DOWNLOAD_OS:
                raise ExecutionError(BAD_REQUEST, f"unsupported os: {os_filter}")
            # pypistats title-cases the os filter, so "other" never matches upstream.
            if os_filter != "other":
                query["os"] = os_filter
        http = self._http_factory()
        resp = http.get(
            f"{PYPISTATS_BASE}/api/packages/{_segment(name)}/{breakdown}",
            params=query or None,
        )
        try:
            payload = resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON stats response: {resp.text[:200]}"
            ) from e
        rows = payload.get("data") or []
        if os_filter == "other":
            rows = [row for row in rows if row.get("category") == "other"]
        return {
            "package": payload.get("package", name),
            "breakdown": breakdown,
            "data": [
                {
                    "category": row.get("category"),
                    "date": row.get("date"),
                    "downloads": row.get("downloads", 0),
                }
                for row in rows
            ],
        }

    def _list_user_projects(self, params: dict, credentials: dict) -> dict:
        username = _require(params, "username")
        http = self._http_factory()
        resp = http.get(f"{PYPI_BASE}/user/{_segment(username)}/")
        projects = _parse_user_profile_html(resp.text or "")
        return {"projects": projects}

    def _list_my_projects(self, params: dict, credentials: dict) -> dict:
        token = _require_token(credentials)
        projects, scope = _parse_token_scope(token)
        return {"projects": projects, "scope": scope}

    def _list_classifiers(self, params: dict, credentials: dict) -> dict:
        http = self._http_factory()
        resp = http.get(f"{PYPI_BASE}/pypi", params={":action": "list_classifiers"})
        text = resp.text or ""
        classifiers = [line.strip() for line in text.splitlines() if line.strip()]
        return {"classifiers": classifiers}

    def _list_journal(self, params: dict, credentials: dict) -> dict:
        project = params.get("project_name")
        if project:
            path = f"/rss/project/{_segment(project)}/releases.xml"
        else:
            path = "/rss/updates.xml"
        http = self._http_factory()
        resp = http.get(f"{PYPI_BASE}{path}")
        items = _parse_rss_items(resp.text or "")
        return {"items": items}

    def _list_new_projects(self, params: dict, credentials: dict) -> dict:
        http = self._http_factory()
        resp = http.get(f"{PYPI_BASE}/rss/packages.xml")
        return {"items": _parse_rss_items(resp.text or "")}

    # ---- write: yank / unyank / delete / upload ---------------------------

    def _yank_release(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        version = _require(params, "version")
        token = _require_token(credentials)
        form = {
            ":action": "yank",
            "protocol_version": "1",
            "name": name,
            "version": version,
        }
        reason = params.get("reason")
        if reason:
            form["yank_reason"] = reason
        self._upload_legacy(form, token, files=None)
        return {"ok": True}

    def _unyank_release(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        version = _require(params, "version")
        token = _require_token(credentials)
        form = {
            ":action": "unyank",
            "protocol_version": "1",
            "name": name,
            "version": version,
        }
        self._upload_legacy(form, token, files=None)
        return {"ok": True}

    def _delete_release(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        version = _require(params, "version")
        token = _require_token(credentials)
        form = {
            ":action": "remove_pkg",
            "protocol_version": "1",
            "name": name,
            "version": version,
        }
        self._upload_legacy(form, token, files=None)
        return {"ok": True}

    def _upload_release(self, params: dict, credentials: dict) -> dict:
        name = _require(params, "project_name")
        version = _require(params, "version")
        filetype = _require(params, "filetype")
        file_url = _require(params, "file_url")
        token = _require_token(credentials)

        python_version = params.get("python_version") or (
            "source" if filetype == "sdist" else "py3"
        )

        fetched = _fetch_public(self._http_factory, file_url)
        content = fetched.content or b""
        filename = _filename_from_url(file_url, name, version, filetype)

        form = {
            ":action": "file_upload",
            "protocol_version": "1",
            "name": name,
            "version": version,
            "filetype": filetype,
            "pyversion": python_version,
            "metadata_version": params.get("metadata_version")
            or _DEFAULT_METADATA_VERSION,
            "sha256_digest": params.get("sha256_digest")
            or hashlib.sha256(content).hexdigest(),
        }
        for field in ("summary", "requires_python"):
            if params.get(field):
                form[field] = params[field]
        attestations = params.get("attestations")
        if attestations:
            if not isinstance(attestations, list):
                raise ExecutionError(BAD_REQUEST, "attestations must be a list")
            form["attestations"] = json.dumps(attestations)

        self._upload_legacy(form, token, files={"content": (filename, content)})
        return {
            "ok": True,
            "url": f"{PYPI_BASE}/project/{name}/{version}/",
        }

    # ---- request plumbing -------------------------------------------------

    def _get_json_pypi(self, path: str) -> dict:
        http = self._http_factory()
        try:
            resp = http.get(f"{PYPI_BASE}{path}")
        except ExecutionError:
            raise
        try:
            return resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON response: {resp.text[:200]}"
            ) from e

    def _xmlrpc(self, method: str, *args: Any) -> Any:
        http = self._http_factory()
        resp = http.post(
            f"{PYPI_BASE}/pypi",
            data=xmlrpc.client.dumps(args, methodname=method).encode("utf-8"),
            headers={"Content-Type": "text/xml"},
        )
        try:
            result, _ = xmlrpc.client.loads(resp.text or "")
        except xmlrpc.client.Fault as fault:
            raise ExecutionError(
                UPSTREAM_ERROR, f"xml-rpc {method} fault: {fault.faultString[:200]}"
            ) from fault
        except Exception as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"invalid xml-rpc response: {(resp.text or '')[:200]}"
            ) from e
        return result[0] if result else None

    def _upload_legacy(self, form: dict, token: str, files: dict | None) -> Any:
        http = self._http_factory()
        kwargs: dict = {
            "data": form,
            "auth": ("__token__", token),
        }
        if files is not None:
            kwargs["files"] = files
        else:
            # The legacy endpoint demands multipart even for action-only calls;
            # send a sentinel empty multipart part so requests builds the body.
            kwargs["files"] = {":action": (None, form[":action"])}
        return http.post(f"{UPLOAD_BASE}/legacy/", **kwargs)


# ---- module helpers --------------------------------------------------------


def _require(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _segment(value: str) -> str:
    if value in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {value}")
    return quote(value, safe="")


def _require_filename(params: dict) -> str:
    filename = _require(params, "filename")
    if not _FILENAME_RE.match(filename) or ".." in filename:
        raise ExecutionError(BAD_REQUEST, f"invalid filename: {filename}")
    return filename


def _parse_core_metadata(text: str) -> dict:
    message = HeaderParser().parsestr(text)
    out: dict = {}
    for key in dict.fromkeys(message.keys()):
        values = message.get_all(key) or []
        out[key] = values if key in _MULTI_USE_METADATA else values[-1]
    body = message.get_payload()
    if isinstance(body, str) and body.strip():
        out["Description"] = body
    return out


def _verify_result(verified: bool, error: str = "", code: str = "") -> dict:
    return {
        "verified": verified,
        "upstream_error": error,
        "verified_capability_id": "",
        "error_code": code,
    }


def _require_token(credentials: dict) -> str:
    token = credentials.get("api_token") or credentials.get("access_token")
    if not token:
        raise ExecutionError(BAD_REQUEST, "missing api_token in credentials")
    return token


_SEARCH_RESULT_RE = re.compile(
    r'<span class="package-snippet__name">([^<]+)</span>\s*'
    r'<span class="package-snippet__version">([^<]*)</span>.*?'
    r'<p class="package-snippet__description">([^<]*)</p>',
    re.DOTALL,
)


def _parse_search_html(html: str) -> list:
    results = []
    for match in _SEARCH_RESULT_RE.finditer(html):
        results.append(
            {
                "name": match.group(1).strip(),
                "version": match.group(2).strip(),
                "summary": match.group(3).strip(),
            }
        )
    return results


_USER_PROJECT_RE = re.compile(
    r'<h3 class="package-snippet__title">\s*'
    r'<span class="package-snippet__name">([^<]+)</span>',
    re.DOTALL,
)


def _parse_user_profile_html(html: str) -> list:
    projects = []
    for match in _USER_PROJECT_RE.finditer(html):
        projects.append({"name": match.group(1).strip(), "role": "owner"})
    return projects


_RSS_ITEM_RE = re.compile(
    r"<item>\s*<title>([^<]*)</title>\s*<link>([^<]*)</link>.*?"
    r"<pubDate>([^<]*)</pubDate>",
    re.DOTALL,
)


def _parse_rss_items(xml: str) -> list:
    items = []
    for match in _RSS_ITEM_RE.finditer(xml):
        items.append(
            {
                "title": match.group(1).strip(),
                "link": match.group(2).strip(),
                "published_at": match.group(3).strip(),
            }
        )
    return items


def _parse_token_scope(token: str) -> tuple[list, str]:
    """Best-effort macaroon scope decode.

    PyPI tokens are ``pypi-<base64-macaroon>``. The macaroon body carries
    caveats; a project-scoped token includes a JSON caveat like
    ``{"permissions": {"projects": ["foo"]}, "version": 1}``. We base64-decode
    the suffix and grep for that shape — best-effort, no library dependency.
    """
    if not token.startswith("pypi-"):
        return [], "unknown"
    suffix = token[len("pypi-") :]
    padded = suffix + "=" * (-len(suffix) % 4)
    try:
        raw = base64.urlsafe_b64decode(padded.encode("ascii"))
    except (ValueError, base64.binascii.Error):
        return [], "unknown"
    text = raw.decode("utf-8", errors="ignore")
    match = re.search(r'"projects"\s*:\s*\[([^\]]*)\]', text)
    if not match:
        return [], "account"
    raw_list = match.group(1)
    projects = [s.strip().strip('"') for s in raw_list.split(",") if s.strip()]
    projects = [p for p in projects if p]
    return projects, "project"


def _fetch_public(http_factory, url: str):
    """GET an https URL whose host, and every redirect hop's host, is public.

    Each hop connects to the address that was checked, so a DNS answer that
    changes between the check and the connection is never used.
    """
    for _ in range(_MAX_REDIRECTS + 1):
        url = _prepared_url(url)
        parts = urlsplit(url)
        if parts.scheme != "https" or not parts.hostname:
            raise ExecutionError(BAD_REQUEST, "file_url must be an https URL")
        ip = _public_address(parts.hostname, parts.port or 443)
        userinfo, _, host = parts.netloc.rpartition("@")
        netloc = f"[{ip}]" if ip.version == 6 else str(ip)
        if parts.port:
            netloc = f"{netloc}:{parts.port}"
        if userinfo:
            netloc = f"{userinfo}@{netloc}"
        http = http_factory(session=_pinned_session(parts.hostname))
        resp = http.get(
            urlunsplit(parts._replace(netloc=netloc)),
            headers={"Host": host},
            allow_redirects=False,
            extra_ok_statuses=list(_REDIRECT_STATUSES),
        )
        if resp.status_code not in _REDIRECT_STATUSES:
            return resp
        url = urljoin(url, resp.headers.get("Location") or "")
    raise ExecutionError(BAD_REQUEST, "file_url redirected too many times")


def _prepared_url(url: str) -> str:
    """Normalise url the way requests would, including IDNA host encoding."""
    try:
        return requests.Request("GET", url).prepare().url
    except requests.RequestException as e:
        raise ExecutionError(BAD_REQUEST, f"invalid file_url: {e}") from e


def _public_address(host: str, port: int):
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError, ValueError) as e:
        raise ExecutionError(BAD_REQUEST, f"file_url host does not resolve: {e}") from e
    addresses = [ipaddress.ip_address(info[4][0].split("%", 1)[0]) for info in infos]
    if not addresses or not all(_is_public(ip) for ip in addresses):
        raise ExecutionError(
            BAD_REQUEST, "file_url must not point at a private or local address"
        )
    return addresses[0]


def _is_public(ip) -> bool:
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        elif int(ip) >> 32 == 0 or ip in _NAT64:
            ip = ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
    return ip.is_global


class _PinnedHostAdapter(HTTPAdapter):
    """Send SNI for, and verify the certificate against, ``hostname``.

    The request URL carries the already-checked IP address instead.
    """

    def __init__(self, hostname: str):
        self._tls_kw = {"server_hostname": hostname, "assert_hostname": hostname}
        super().__init__()

    def init_poolmanager(self, *args, **kwargs):
        super().init_poolmanager(*args, **kwargs, **self._tls_kw)

    def proxy_manager_for(self, proxy, **proxy_kwargs):
        return super().proxy_manager_for(proxy, **proxy_kwargs, **self._tls_kw)


def _pinned_session(hostname: str) -> requests.Session:
    session = requests.Session()
    session.mount("https://", _PinnedHostAdapter(hostname))
    return session


def _filename_from_url(url: str, name: str, version: str, filetype: str) -> str:
    tail = url.rsplit("/", 1)[-1].split("?", 1)[0]
    if tail:
        return tail
    ext = ".tar.gz" if filetype == "sdist" else "-py3-none-any.whl"
    return f"{name}-{version}{ext}"
