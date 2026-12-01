"""Tests for the PyPI adapter."""

import base64
import hashlib
import json
import socket

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NO_VERIFY_METHOD,
    NOT_FOUND,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import PyPIAdapter, _pinned_session


def _adapter_with(session) -> PyPIAdapter:
    adapter = PyPIAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url="", session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _creds() -> dict:
    return {
        "api_token": "pypi-AgEIcHlwaS5vcmcCJDExMTExMTExLTExMTEtMTExMS0xMTExLTExMTExMTExMTExMQACGn"
    }


def _call(session, idx: int = 0):
    return session.request.call_args_list[idx]


_DNS = {"example.com": "93.184.215.14", "cdn.example.net": "151.101.1.1"}


@pytest.fixture(autouse=True)
def _fake_dns(monkeypatch):
    def getaddrinfo(host, port, *args, **kwargs):
        ip = _DNS.get(host, host)
        family = socket.AF_INET6 if ":" in ip else socket.AF_INET
        return [(family, socket.SOCK_STREAM, 6, "", (ip, port))]

    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)


_UPLOAD = {"project_name": "demo", "version": "1.0", "filetype": "bdist_wheel"}


def _scoped_token_for(projects: list) -> str:
    """Build a pypi-... token whose decoded body contains a projects caveat."""
    body = json.dumps({"version": 1, "permissions": {"projects": projects}}).encode(
        "utf-8"
    )
    suffix = base64.urlsafe_b64encode(body).decode("ascii").rstrip("=")
    return f"pypi-{suffix}"


# ---- get_project / get_release / list_releases ----------------------------


class TestProjectReads:
    def test_get_project_hits_json_endpoint(self):
        session = fake_session(
            [FakeResponse(200, json_body={"info": {"name": "requests"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.get_project", {"project_name": "requests"}, {})
        assert out["info"]["name"] == "requests"
        call = _call(session)
        assert call.args[0] == "GET"
        assert call.args[1] == "https://pypi.org/pypi/requests/json"

    def test_get_project_requires_name(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pypi.get_project", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_get_release_uses_version_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"info": {"version": "2.31.0"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pypi.get_release",
            {"project_name": "requests", "version": "2.31.0"},
            {},
        )
        assert out["info"]["version"] == "2.31.0"
        assert _call(session).args[1] == "https://pypi.org/pypi/requests/2.31.0/json"

    def test_get_release_404_maps_not_found(self):
        session = fake_session(
            [
                FakeResponse(404, text="Not Found"),
                FakeResponse(404, text="x"),
                FakeResponse(404, text="x"),
                FakeResponse(404, text="x"),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.get_release",
                {"project_name": "missing", "version": "9.9.9"},
                {},
            )
        # HTTPClient maps 404 to NOT_FOUND immediately (no retry on 404).
        from constellation_connector import NOT_FOUND

        assert exc.value.code == NOT_FOUND

    def test_list_releases_flattens_releases_map(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "releases": {
                            "1.0.0": [
                                {
                                    "upload_time_iso_8601": "2024-01-01T00:00:00Z",
                                    "yanked": False,
                                }
                            ],
                            "1.1.0": [
                                {
                                    "upload_time_iso_8601": "2024-02-01T00:00:00Z",
                                    "yanked": True,
                                    "yanked_reason": "security",
                                }
                            ],
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.list_releases", {"project_name": "demo"}, {})
        by_version = {r["version"]: r for r in out["releases"]}
        assert by_version["1.0.0"]["yanked"] is False
        assert by_version["1.1.0"]["yanked"] is True
        assert by_version["1.1.0"]["yank_reason"] == "security"

    def test_list_release_files_projects_url_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "urls": [
                            {
                                "filename": "demo-1.0.0-py3-none-any.whl",
                                "url": "https://files.pythonhosted.org/...",
                                "packagetype": "bdist_wheel",
                                "python_version": "py3",
                                "size": 1234,
                                "digests": {"sha256": "abc"},
                                "yanked": False,
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pypi.list_release_files",
            {"project_name": "demo", "version": "1.0.0"},
            {},
        )
        assert out["files"][0]["filename"] == "demo-1.0.0-py3-none-any.whl"
        assert out["files"][0]["sha256"] == "abc"

    def test_get_latest_version_reads_info_block(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "info": {"version": "3.0.0"},
                        "urls": [{"upload_time_iso_8601": "2025-01-01T00:00:00Z"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.get_latest_version", {"project_name": "demo"}, {})
        assert out["version"] == "3.0.0"
        assert out["uploaded_at"] == "2025-01-01T00:00:00Z"

    def test_get_vulnerabilities_passes_through(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "vulnerabilities": [
                            {"id": "GHSA-xxxx", "link": "https://osv.dev/x"}
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pypi.get_vulnerabilities",
            {"project_name": "demo", "version": "1.0"},
            {},
        )
        assert out["vulnerabilities"][0]["id"] == "GHSA-xxxx"


# ---- simple index / search / stats ----------------------------------------


class TestIndexAndSearch:
    def test_simple_index_sends_pep691_accept(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"name": "demo", "files": [{"filename": "x"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.simple_index", {"project_name": "demo"}, {})
        assert out["name"] == "demo"
        headers = _call(session).kwargs["headers"]
        assert headers["Accept"] == "application/vnd.pypi.simple.v1+json"

    def test_search_parses_html_snippets(self):
        html = (
            '<a class="package-snippet">'
            "<h3>"
            '<span class="package-snippet__name">requests</span> '
            '<span class="package-snippet__version">2.31.0</span>'
            "</h3>"
            '<p class="package-snippet__description">HTTP for Humans</p>'
            "</a>"
        )
        session = fake_session([FakeResponse(200, text=html)])
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.search_xmlrpc", {"query": "requests"}, {})
        assert out["page"] == 1
        assert out["results"][0]["name"] == "requests"
        assert out["results"][0]["version"] == "2.31.0"
        assert out["results"][0]["summary"] == "HTTP for Humans"

    def test_search_requires_query(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pypi.search_xmlrpc", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_stats_unwraps_data_block(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": {
                            "last_day": 10,
                            "last_week": 70,
                            "last_month": 300,
                        },
                        "package": "demo",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.get_project_stats", {"project_name": "demo"}, {})
        assert out["downloads"]["last_month"] == 300
        assert out["package"] == "demo"


# ---- users / token-scope listings -----------------------------------------


class TestUserListings:
    def test_list_user_projects_parses_html(self):
        html = (
            '<a class="package-snippet">'
            '<h3 class="package-snippet__title">'
            '<span class="package-snippet__name">demo</span>'
            "</h3></a>"
            '<a class="package-snippet">'
            '<h3 class="package-snippet__title">'
            '<span class="package-snippet__name">demo2</span>'
            "</h3></a>"
        )
        session = fake_session([FakeResponse(200, text=html)])
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.list_user_projects", {"username": "alice"}, {})
        names = [p["name"] for p in out["projects"]]
        assert names == ["demo", "demo2"]
        assert _call(session).args[1] == "https://pypi.org/user/alice/"

    def test_list_my_projects_decodes_macaroon_scope(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        token = _scoped_token_for(["demo"])
        out = adapter.execute("pypi.list_my_projects", {}, {"api_token": token})
        assert out["scope"] == "project"
        assert out["projects"] == ["demo"]

    def test_list_my_projects_account_scope_when_no_caveat(self):
        # Body without "projects" caveat.
        body = json.dumps({"version": 1, "permissions": "user"}).encode("utf-8")
        suffix = base64.urlsafe_b64encode(body).decode("ascii").rstrip("=")
        session = fake_session([])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pypi.list_my_projects", {}, {"api_token": f"pypi-{suffix}"}
        )
        assert out["scope"] == "account"
        assert out["projects"] == []

    def test_list_my_projects_requires_token(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pypi.list_my_projects", {}, {})
        assert exc.value.code == BAD_REQUEST


# ---- classifiers / journal ------------------------------------------------


class TestStaticEndpoints:
    def test_list_classifiers_splits_lines(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    text="Development Status :: 4 - Beta\nLicense :: OSI Approved\n",
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.list_classifiers", {}, {})
        assert "Development Status :: 4 - Beta" in out["classifiers"]
        assert "License :: OSI Approved" in out["classifiers"]

    def test_list_journal_global_feed(self):
        rss = (
            "<rss><channel>"
            "<item><title>requests 2.31.0</title>"
            "<link>https://pypi.org/project/requests/</link>"
            "<pubDate>Mon, 01 Jan 2024 00:00:00 GMT</pubDate></item>"
            "</channel></rss>"
        )
        session = fake_session([FakeResponse(200, text=rss)])
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.list_journal", {}, {})
        assert out["items"][0]["title"] == "requests 2.31.0"
        assert _call(session).args[1] == "https://pypi.org/rss/updates.xml"

    def test_list_journal_project_feed(self):
        session = fake_session(
            [FakeResponse(200, text="<rss><channel></channel></rss>")]
        )
        adapter = _adapter_with(session)
        adapter.execute("pypi.list_journal", {"project_name": "demo"}, {})
        assert (
            _call(session).args[1] == "https://pypi.org/rss/project/demo/releases.xml"
        )


# ---- destructive writes ---------------------------------------------------


class TestYank:
    def test_yank_happy_path_hits_upload_endpoint(self):
        session = fake_session([FakeResponse(200, text="ok")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pypi.yank_release",
            {"project_name": "demo", "version": "1.0", "reason": "broken"},
            _creds(),
        )
        assert out == {"ok": True}
        call = _call(session)
        assert call.args[0] == "POST"
        assert call.args[1] == "https://upload.pypi.org/legacy/"
        assert call.kwargs["data"][":action"] == "yank"
        assert call.kwargs["data"]["name"] == "demo"
        assert call.kwargs["data"]["yank_reason"] == "broken"
        assert call.kwargs["auth"] == ("__token__", _creds()["api_token"])

    def test_yank_invalid_token_maps_to_invalid_token(self):
        session = fake_session([FakeResponse(403, text="Invalid or non-existent auth")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.yank_release",
                {"project_name": "demo", "version": "1.0"},
                _creds(),
            )
        assert exc.value.code == INVALID_TOKEN

    def test_yank_requires_token(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.yank_release",
                {"project_name": "demo", "version": "1.0"},
                {},
            )
        assert exc.value.code == BAD_REQUEST


class TestUnyank:
    def test_unyank_happy_path(self):
        session = fake_session([FakeResponse(200, text="ok")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pypi.unyank_release",
            {"project_name": "demo", "version": "1.0"},
            _creds(),
        )
        assert out == {"ok": True}
        assert _call(session).kwargs["data"][":action"] == "unyank"


class TestDelete:
    def test_delete_happy_path(self):
        session = fake_session([FakeResponse(200, text="ok")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pypi.delete_release",
            {"project_name": "demo", "version": "1.0"},
            _creds(),
        )
        assert out == {"ok": True}
        assert _call(session).kwargs["data"][":action"] == "remove_pkg"


class TestUpload:
    def test_upload_fetches_then_posts_multipart(self):
        session = fake_session(
            [
                FakeResponse(200, content=b"WHEELBYTES"),
                FakeResponse(200, text="ok"),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pypi.upload_release",
            {
                "project_name": "demo",
                "version": "1.0",
                "filetype": "bdist_wheel",
                "python_version": "py3",
                "file_url": "https://example.com/demo-1.0-py3-none-any.whl",
                "sha256_digest": "a" * 64,
            },
            _creds(),
        )
        assert out["ok"] is True
        assert out["url"] == "https://pypi.org/project/demo/1.0/"

        fetch_call = _call(session, 0)
        assert fetch_call.args[0] == "GET"
        assert fetch_call.args[1] == ("https://93.184.215.14/demo-1.0-py3-none-any.whl")
        assert fetch_call.kwargs["headers"]["Host"] == "example.com"

        upload_call = _call(session, 1)
        assert upload_call.args[1] == "https://upload.pypi.org/legacy/"
        assert upload_call.kwargs["data"]["filetype"] == "bdist_wheel"
        assert upload_call.kwargs["data"]["sha256_digest"] == "a" * 64
        files = upload_call.kwargs["files"]
        assert "content" in files
        assert files["content"][0] == "demo-1.0-py3-none-any.whl"
        assert files["content"][1] == b"WHEELBYTES"

    def test_upload_defaults_metadata_version_and_computes_digest(self):
        session = fake_session(
            [
                FakeResponse(200, content=b"WHEELBYTES"),
                FakeResponse(200, text="ok"),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pypi.upload_release",
            {
                "project_name": "demo",
                "version": "1.0",
                "filetype": "bdist_wheel",
                "file_url": "https://example.com/demo-1.0-py3-none-any.whl",
            },
            _creds(),
        )
        data = _call(session, 1).kwargs["data"]
        assert data["metadata_version"] == "2.1"
        assert data["sha256_digest"] == hashlib.sha256(b"WHEELBYTES").hexdigest()


# ---- verify ---------------------------------------------------------------


class TestVerify:
    def test_verify_well_formed_token_reports_no_verify_method(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        out = adapter.verify(_creds())
        assert out["verified"] is False
        assert out["error_code"] == NO_VERIFY_METHOD
        session.request.assert_not_called()

    def test_verify_malformed_token_is_invalid(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        out = adapter.verify({"api_token": "not-a-pypi-token"})
        assert out["verified"] is False
        assert out["error_code"] == INVALID_TOKEN
        session.request.assert_not_called()

    def test_verify_missing_token_skips_upstream(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        out = adapter.verify({})
        assert out["verified"] is False
        assert out["error_code"] == INVALID_TOKEN
        session.request.assert_not_called()


# ---- dispatch -------------------------------------------------------------


class TestDispatch:
    def test_unknown_capability_raises(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pypi.nope", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_non_json_response_maps_upstream(self):
        session = fake_session([FakeResponse(200, text="<html/>")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pypi.get_project", {"project_name": "demo"}, {})
        assert exc.value.code == UPSTREAM_ERROR


# ---- simple index additions -----------------------------------------------


class TestSimpleIndexExtras:
    def test_simple_index_exposes_versions_status_and_serial(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": "demo",
                        "files": [],
                        "versions": ["1.0", "1.1"],
                        "project-status": {"status": "archived"},
                        "meta": {"_last-serial": 42, "api-version": "1.4"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.simple_index", {"project_name": "demo"}, {})
        assert out["versions"] == ["1.0", "1.1"]
        assert out["project_status"] == "archived"
        assert out["last_serial"] == 42
        assert _call(session).args[1] == "https://pypi.org/simple/demo/"


# ---- core metadata / provenance -------------------------------------------


_WHEEL_URL = "https://files.pythonhosted.org/packages/aa/bb/demo-1.0-py3-none-any.whl"


def _release_doc(core_metadata=True, url=_WHEEL_URL) -> dict:
    return {
        "urls": [
            {
                "filename": "demo-1.0-py3-none-any.whl",
                "url": url,
                "core-metadata": {"sha256": "abc"} if core_metadata else False,
            }
        ]
    }


class TestCoreMetadata:
    def test_fetches_metadata_sidecar_and_parses_headers(self):
        metadata = (
            "Metadata-Version: 2.4\n"
            "Name: demo\n"
            "Version: 1.0\n"
            "Requires-Python: >=3.9\n"
            "Requires-Dist: requests>=2\n"
            "Requires-Dist: click\n"
            "\n"
            "Long description here.\n"
        )
        session = fake_session(
            [
                FakeResponse(200, json_body=_release_doc()),
                FakeResponse(200, text=metadata),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pypi.get_file_core_metadata",
            {
                "project_name": "demo",
                "version": "1.0",
                "filename": "demo-1.0-py3-none-any.whl",
            },
            {},
        )
        assert _call(session, 0).args[1] == "https://pypi.org/pypi/demo/1.0/json"
        assert _call(session, 1).args[0] == "GET"
        assert _call(session, 1).args[1] == f"{_WHEEL_URL}.metadata"
        meta = out["metadata"]
        assert out["filename"] == "demo-1.0-py3-none-any.whl"
        assert meta["Name"] == "demo"
        assert meta["Requires-Python"] == ">=3.9"
        assert meta["Requires-Dist"] == ["requests>=2", "click"]
        assert meta["Description"].strip() == "Long description here."

    def test_missing_core_metadata_is_not_found(self):
        from constellation_connector import NOT_FOUND

        session = fake_session(
            [FakeResponse(200, json_body=_release_doc(core_metadata=False))]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.get_file_core_metadata",
                {
                    "project_name": "demo",
                    "version": "1.0",
                    "filename": "demo-1.0-py3-none-any.whl",
                },
                {},
            )
        assert exc.value.code == NOT_FOUND
        assert session.request.call_count == 1

    def test_unknown_filename_is_not_found(self):
        from constellation_connector import NOT_FOUND

        session = fake_session([FakeResponse(200, json_body=_release_doc())])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.get_file_core_metadata",
                {"project_name": "demo", "version": "1.0", "filename": "other.whl"},
                {},
            )
        assert exc.value.code == NOT_FOUND

    def test_refuses_file_url_on_foreign_host(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=_release_doc(url="https://evil.example/demo.whl"),
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.get_file_core_metadata",
                {
                    "project_name": "demo",
                    "version": "1.0",
                    "filename": "demo-1.0-py3-none-any.whl",
                },
                {},
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_rejects_path_traversal_filename(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.get_file_core_metadata",
                {"project_name": "demo", "version": "1.0", "filename": "../x"},
                {},
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestProvenance:
    def test_provenance_hits_integrity_api_and_summarises(self):
        doc = {
            "version": 1,
            "attestation_bundles": [
                {
                    "attestations": [{"version": 1}, {"version": 1}],
                    "publisher": {"kind": "GitHub", "repository": "acme/demo"},
                }
            ],
        }
        session = fake_session([FakeResponse(200, json_body=doc)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pypi.get_file_provenance",
            {"project_name": "demo", "version": "1.0", "filename": "demo-1.0.tar.gz"},
            {},
        )
        call = _call(session)
        assert call.args[0] == "GET"
        assert call.args[1] == (
            "https://pypi.org/integrity/demo/1.0/demo-1.0.tar.gz/provenance"
        )
        assert call.kwargs["headers"]["Accept"] == (
            "application/vnd.pypi.integrity.v1+json"
        )
        assert out["attestation_count"] == 2
        assert out["publishers"] == [{"kind": "GitHub", "repository": "acme/demo"}]
        assert out["attestation_bundles"] == doc["attestation_bundles"]

    def test_provenance_rejects_dot_segment_version(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.get_file_provenance",
                {"project_name": "demo", "version": "..", "filename": "demo.tar.gz"},
                {},
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_provenance_404_maps_not_found(self):
        session = fake_session([FakeResponse(404, text="Not Found")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.get_file_provenance",
                {
                    "project_name": "demo",
                    "version": "1.0",
                    "filename": "demo-1.0.tar.gz",
                },
                {},
            )
        assert exc.value.code == NOT_FOUND


# ---- project roles ----------------------------------------------------------


class TestProjectRoles:
    def test_list_project_roles_reads_json_ownership(self):
        doc = {
            "info": {"name": "demo"},
            "ownership": {
                "organization": "acme",
                "roles": [
                    {"role": "Owner", "user": "alice"},
                    {"role": "Maintainer", "user": "bob"},
                ],
            },
        }
        session = fake_session([FakeResponse(200, json_body=doc)])
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.list_project_roles", {"project_name": "demo"}, {})
        call = _call(session)
        assert call.args[0] == "GET"
        assert call.args[1] == "https://pypi.org/pypi/demo/json"
        assert out == {
            "project_name": "demo",
            "organization": "acme",
            "roles": [
                {"role": "Owner", "username": "alice"},
                {"role": "Maintainer", "username": "bob"},
            ],
        }

    def test_list_project_roles_without_ownership_block(self):
        session = fake_session([FakeResponse(200, json_body={"info": {}})])
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.list_project_roles", {"project_name": "demo"}, {})
        assert out == {"project_name": "demo", "organization": None, "roles": []}


# ---- XML-RPC ---------------------------------------------------------------


def _xmlrpc_response(value) -> FakeResponse:
    import xmlrpc.client

    return FakeResponse(
        200, text=xmlrpc.client.dumps((value,), methodresponse=True, allow_none=True)
    )


def _xmlrpc_request(call):
    import xmlrpc.client

    params, method = xmlrpc.client.loads(call.kwargs["data"].decode("utf-8"))
    return method, params


class TestXmlRpc:
    def test_get_last_serial(self):
        session = fake_session([_xmlrpc_response(42887591)])
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.get_last_serial", {}, {})
        assert out == {"serial": 42887591}
        call = _call(session)
        assert call.args[0] == "POST"
        assert call.args[1] == "https://pypi.org/pypi"
        assert call.kwargs["headers"]["Content-Type"] == "text/xml"
        assert _xmlrpc_request(call) == ("changelog_last_serial", ())

    def test_get_last_serial_empty_response_is_upstream_error(self):
        empty = (
            "<?xml version='1.0'?><methodResponse><params></params></methodResponse>"
        )
        session = fake_session([FakeResponse(200, text=empty)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pypi.get_last_serial", {}, {})
        assert exc.value.code == UPSTREAM_ERROR

    @pytest.mark.parametrize("limit", ["abc", 0, 5001, True])
    def test_changelog_since_serial_rejects_bad_limit(self, limit):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.list_changelog_since_serial",
                {"since_serial": 1, "limit": limit},
                {},
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_changelog_since_serial_pages_by_limit(self):
        rows = [
            ["demo", "1.0", 1700000000, "new release", 11],
            ["demo", "1.0", 1700000001, "add py3 file demo-1.0.whl", 12],
            ["other", None, 1700000002, "create", 13],
        ]
        session = fake_session([_xmlrpc_response(rows)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pypi.list_changelog_since_serial",
            {"since_serial": 10, "limit": 2},
            {},
        )
        assert _xmlrpc_request(_call(session)) == ("changelog_since_serial", (10,))
        assert [e["serial"] for e in out["events"]] == [11, 12]
        assert out["events"][0] == {
            "project_name": "demo",
            "version": "1.0",
            "timestamp": 1700000000,
            "action": "new release",
            "serial": 11,
        }
        assert out["next_serial"] == 12
        assert out["has_more"] is True

    def test_changelog_since_serial_empty_keeps_cursor(self):
        session = fake_session([_xmlrpc_response([])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pypi.list_changelog_since_serial", {"since_serial": 99}, {}
        )
        assert out == {"events": [], "next_serial": 99, "has_more": False}

    def test_changelog_since_serial_requires_serial(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pypi.list_changelog_since_serial", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_xmlrpc_fault_maps_upstream_error(self):
        import xmlrpc.client

        fault = xmlrpc.client.dumps(
            xmlrpc.client.Fault(-32500, "RuntimeError: boom"), methodresponse=True
        )
        session = fake_session([FakeResponse(200, text=fault)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pypi.get_last_serial", {}, {})
        assert exc.value.code == UPSTREAM_ERROR
        assert "boom" in str(exc.value)


# ---- index stats / download history / new projects ------------------------


class TestStatsExtras:
    def test_index_stats_sends_json_accept_and_flattens(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "top_packages": {"big": {"size": 100}, "bigger": {"size": 200}},
                        "total_packages_size": 999,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.get_index_stats", {}, {})
        call = _call(session)
        assert call.args[1] == "https://pypi.org/stats/"
        assert call.kwargs["headers"]["Accept"] == "application/json"
        assert out["total_packages_size"] == 999
        assert out["top_packages"] == [
            {"name": "bigger", "size": 200},
            {"name": "big", "size": 100},
        ]

    def test_download_history_overall_default(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "package": "demo",
                        "type": "overall_downloads",
                        "data": [
                            {
                                "category": "without_mirrors",
                                "date": "2026-10-01",
                                "downloads": 5,
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pypi.get_download_history",
            {"project_name": "demo", "mirrors": False},
            {},
        )
        call = _call(session)
        assert call.args[1] == "https://pypistats.org/api/packages/demo/overall"
        assert call.kwargs["params"] == {"mirrors": "false"}
        assert out["breakdown"] == "overall"
        assert out["data"][0]["downloads"] == 5

    def test_download_history_python_minor_filter(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "pypi.get_download_history",
            {
                "project_name": "demo",
                "breakdown": "python_minor",
                "python_version": "3.12",
                "os": "linux",
            },
            {},
        )
        call = _call(session)
        assert call.args[1] == "https://pypistats.org/api/packages/demo/python_minor"
        assert call.kwargs["params"] == {"version": "3.12"}

    def test_download_history_system_filter(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "pypi.get_download_history",
            {"project_name": "demo", "breakdown": "system", "os": "darwin"},
            {},
        )
        call = _call(session)
        assert call.args[1] == "https://pypistats.org/api/packages/demo/system"
        assert call.kwargs["params"] == {"os": "darwin"}

    def test_download_history_other_os_filters_locally(self):
        rows = [
            {"category": "Linux", "date": "2026-10-01", "downloads": 9},
            {"category": "other", "date": "2026-10-01", "downloads": 2},
            {"category": "null", "date": "2026-10-01", "downloads": 1},
        ]
        session = fake_session([FakeResponse(200, json_body={"data": rows})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "pypi.get_download_history",
            {"project_name": "demo", "breakdown": "system", "os": "other"},
            {},
        )
        call = _call(session)
        assert call.args[1] == "https://pypistats.org/api/packages/demo/system"
        assert call.kwargs["params"] is None
        assert out["data"] == [
            {"category": "other", "date": "2026-10-01", "downloads": 2}
        ]

    def test_download_history_rejects_dot_segment_project(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("pypi.get_download_history", {"project_name": ".."}, {})
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_download_history_rejects_unknown_breakdown(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.get_download_history",
                {"project_name": "demo", "breakdown": "../recent"},
                {},
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_list_new_projects_reads_packages_feed(self):
        rss = (
            "<rss><channel>"
            "<item><title>newpkg added to PyPI</title>"
            "<link>https://pypi.org/project/newpkg/</link>"
            "<description>A new thing</description>"
            "<pubDate>Tue, 28 Oct 2026 00:00:00 GMT</pubDate></item>"
            "</channel></rss>"
        )
        session = fake_session([FakeResponse(200, text=rss)])
        adapter = _adapter_with(session)
        out = adapter.execute("pypi.list_new_projects", {}, {})
        assert _call(session).args[1] == "https://pypi.org/rss/packages.xml"
        assert out["items"][0]["title"] == "newpkg added to PyPI"
        assert out["items"][0]["link"] == "https://pypi.org/project/newpkg/"


class TestUploadFileUrl:
    @pytest.mark.parametrize(
        "url",
        [
            "http://example.com/demo.whl",
            "https://127.0.0.1/demo.whl",
            "https://169.254.169.254/latest/meta-data/",
            "https://10.0.0.5/demo.whl",
            "https://100.100.100.200/demo.whl",
            "https://[::ffff:127.0.0.1]/demo.whl",
            "https://[fd00:ec2::254]/demo.whl",
            "https://[::169.254.169.254]/demo.whl",
            "https://[64:ff9b::a9fe:a9fe]/demo.whl",
        ],
    )
    def test_rejects_non_public_file_url(self, url):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.upload_release", {**_UPLOAD, "file_url": url}, _creds()
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_rejects_host_resolving_to_private_address(self, monkeypatch):
        monkeypatch.setitem(_DNS, "internal.example.com", "192.168.1.10")
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.upload_release",
                {**_UPLOAD, "file_url": "https://internal.example.com/demo.whl"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_rejects_redirect_to_metadata_address(self):
        session = fake_session(
            [
                FakeResponse(
                    302,
                    headers={"Location": "http://169.254.169.254/latest/meta-data/"},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.upload_release",
                {**_UPLOAD, "file_url": "https://example.com/demo.whl"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST
        assert len(session.request.call_args_list) == 1

    def test_follows_redirect_to_public_host(self):
        session = fake_session(
            [
                FakeResponse(
                    302, headers={"Location": "https://cdn.example.net/demo.whl"}
                ),
                FakeResponse(200, content=b"WHEELBYTES"),
                FakeResponse(200, text="ok"),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pypi.upload_release",
            {**_UPLOAD, "file_url": "https://example.com/demo.whl"},
            _creds(),
        )
        assert _call(session, 1).args[1] == "https://151.101.1.1/demo.whl"
        assert _call(session, 1).kwargs["headers"]["Host"] == "cdn.example.net"
        assert _call(session, 0).kwargs["allow_redirects"] is False
        assert _call(session, 2).kwargs["files"]["content"][1] == b"WHEELBYTES"

    def test_connects_to_the_checked_address(self):
        session = fake_session(
            [FakeResponse(200, content=b"WHEELBYTES"), FakeResponse(200, text="ok")]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "pypi.upload_release",
            {**_UPLOAD, "file_url": "https://u:p@example.com:8443/a/demo.whl?x=1"},
            _creds(),
        )
        call = _call(session, 0)
        assert call.args[1] == "https://u:p@93.184.215.14:8443/a/demo.whl?x=1"
        assert call.kwargs["headers"]["Host"] == "example.com:8443"

    def test_resolves_the_idna_name_requests_sends(self, monkeypatch):
        monkeypatch.setitem(_DNS, "xn--fa-hia.example", "10.0.0.1")
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "pypi.upload_release",
                {**_UPLOAD, "file_url": "https://fa\u00df.example/demo.whl"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_pinned_session_verifies_the_original_hostname(self):
        adapter = _pinned_session("files.example.com").get_adapter("https://1.2.3.4/")
        pool_kw = adapter.poolmanager.connection_pool_kw
        assert pool_kw["server_hostname"] == "files.example.com"
        assert pool_kw["assert_hostname"] == "files.example.com"


# ---- upload metadata fields -----------------------------------------------


class TestUploadMetadata:
    def test_upload_forwards_metadata_and_attestations(self):
        session = fake_session(
            [
                FakeResponse(200, content=b"SDIST"),
                FakeResponse(200, text="ok"),
            ]
        )
        adapter = _adapter_with(session)
        attestation = {"version": 1, "envelope": {"statement": "x"}}
        adapter.execute(
            "pypi.upload_release",
            {
                "project_name": "demo",
                "version": "1.0",
                "filetype": "sdist",
                "file_url": "https://example.com/demo-1.0.tar.gz",
                "metadata_version": "2.4",
                "summary": "Demo",
                "requires_python": ">=3.9",
                "attestations": [attestation],
            },
            _creds(),
        )
        data = _call(session, 1).kwargs["data"]
        assert data["pyversion"] == "source"
        assert data["metadata_version"] == "2.4"
        assert data["summary"] == "Demo"
        assert data["requires_python"] == ">=3.9"
        assert json.loads(data["attestations"]) == [attestation]
