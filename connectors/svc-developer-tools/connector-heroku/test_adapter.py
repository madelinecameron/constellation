"""Tests for the Heroku adapter."""

from string import Formatter

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import _ROUTES, ACCEPT_HEADER, API_BASE, HerokuAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> HerokuAdapter:
    adapter = HerokuAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "heroku-test-token"}


def _headers_from_call(session, index: int = 0) -> dict:
    return session.request.call_args_list[index].kwargs["headers"]


# ---- request plumbing ------------------------------------------------------


class TestPlumbing:
    def test_sends_bearer_and_accept_headers(self):
        session = fake_session([FakeResponse(200, json_body={"email": "u@x.com"})])
        adapter = _adapter_with(session)
        adapter.execute("heroku.get_account", {}, _credentials())
        headers = _headers_from_call(session)
        assert headers["Authorization"] == "Bearer heroku-test-token"
        assert headers["Accept"] == ACCEPT_HEADER
        assert headers["Accept"] == "application/vnd.heroku+json; version=3"

    def test_accepts_api_key_alias_for_token(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute("heroku.get_account", {}, {"api_key": "alias-token"})
        assert _headers_from_call(session)["Authorization"] == "Bearer alias-token"

    def test_missing_credentials_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.get_account", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability_raises(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_401_maps_to_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"id": "unauthorized"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.get_account", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_429_maps_to_rate_limited(self):
        session = fake_session(
            [FakeResponse(429, json_body={"id": "too_many_requests"})] * 4
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.get_account", {}, _credentials())
        assert exc.value.code == RATE_LIMITED

    def test_5xx_maps_to_upstream_error(self):
        session = fake_session(
            [FakeResponse(503, json_body={"id": "service_unavailable"})] * 4
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.get_account", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR

    def test_range_header_passed_through(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body=[], headers={"Next-Range": "id abc..; max=100;"}
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.list_apps", {"range": "id ..; max=10;"}, _credentials()
        )
        headers = _headers_from_call(session)
        assert headers["Range"] == "id ..; max=10;"
        assert out["next_range"] == "id abc..; max=100;"


# ---- apps ------------------------------------------------------------------


class TestApps:
    def test_list_apps(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"name": "myapp"}], headers={})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("heroku.list_apps", {}, _credentials())
        assert out["apps"][0]["name"] == "myapp"
        method, url = session.request.call_args.args
        assert method == "GET"
        assert url.endswith("/apps")

    def test_get_app(self):
        session = fake_session(
            [FakeResponse(200, json_body={"name": "myapp", "id": "u1"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("heroku.get_app", {"app": "myapp"}, _credentials())
        assert out["app"]["name"] == "myapp"

    def test_get_app_requires_app(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.get_app", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_app(self):
        session = fake_session(
            [FakeResponse(201, json_body={"name": "fresh", "id": "u2"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.create_app",
            {"name": "fresh", "region": "us", "stack": "heroku-24"},
            _credentials(),
        )
        assert out["app"]["name"] == "fresh"
        body = session.request.call_args.kwargs["json"]
        assert body["name"] == "fresh"
        assert body["region"] == "us"

    def test_update_app(self):
        session = fake_session([FakeResponse(200, json_body={"name": "renamed"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.update_app",
            {"app": "myapp", "name": "renamed", "maintenance": True},
            _credentials(),
        )
        assert out["app"]["name"] == "renamed"
        body = session.request.call_args.kwargs["json"]
        assert body["maintenance"] is True

    def test_delete_app_happy_path(self):
        session = fake_session([FakeResponse(200, json_body={"id": "u2"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.delete_app",
            {"app": "myapp"},
            _credentials(),
        )
        assert out["app"]["id"] == "u2"


# ---- config vars -----------------------------------------------------------


class TestConfigVars:
    def test_get_config_vars_masks_values(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "DATABASE_URL": "postgres://user:supersecret@host/db",
                        "API_KEY": "abcd",
                        "EMPTY": None,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.get_config_vars", {"app": "myapp"}, _credentials()
        )
        masked = out["config_vars"]
        assert masked["DATABASE_URL"].startswith("***")
        assert masked["DATABASE_URL"].endswith("/db")
        assert "supersecret" not in masked["DATABASE_URL"]
        assert masked["API_KEY"] == "***"
        assert masked["EMPTY"] is None

    def test_update_config_vars_requires_vars(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "heroku.update_config_vars", {"app": "myapp"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_config_vars_rejects_non_object(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "heroku.update_config_vars",
                {"app": "myapp", "vars": "FOO=bar"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_config_vars_happy_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"NEW": "value-that-is-long"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.update_config_vars",
            {"app": "myapp", "vars": {"NEW": "value-that-is-long"}},
            _credentials(),
        )
        assert out["config_vars"]["NEW"].startswith("***")
        assert "value-that-is-long" not in out["config_vars"]["NEW"]


# ---- dynos ----------------------------------------------------------------


class TestDynos:
    def test_list_dynos(self):
        session = fake_session([FakeResponse(200, json_body=[{"name": "web.1"}])])
        adapter = _adapter_with(session)
        out = adapter.execute("heroku.list_dynos", {"app": "myapp"}, _credentials())
        assert out["dynos"][0]["name"] == "web.1"

    def test_restart_all_dynos(self):
        session = fake_session([FakeResponse(202, json_body=None)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.restart_dynos",
            {"app": "myapp"},
            _credentials(),
        )
        assert out["restarted"] is True
        assert session.request.call_args.args[1].endswith("/apps/myapp/dynos")

    def test_restart_named_dyno(self):
        session = fake_session([FakeResponse(202, json_body=None)])
        adapter = _adapter_with(session)
        adapter.execute(
            "heroku.restart_dynos",
            {"app": "myapp", "dyno": "web.1"},
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith("/apps/myapp/dynos/web.1")

    def test_run_one_off_dyno_requires_command(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.run_one_off_dyno", {"app": "myapp"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_run_one_off_dyno_happy_path(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"id": "d1", "attach_url": "rendezvous://x"},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.run_one_off_dyno",
            {"app": "myapp", "command": "rake db:migrate", "attach": True},
            _credentials(),
        )
        assert out["dyno"]["id"] == "d1"
        body = session.request.call_args.kwargs["json"]
        assert body["command"] == "rake db:migrate"
        assert body["attach"] is True


# ---- formation -------------------------------------------------------------


class TestFormation:
    def test_scale_requires_updates(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.scale_formation", {"app": "myapp"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_scale_rejects_empty_updates(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "heroku.scale_formation",
                {"app": "myapp", "updates": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_scale_happy_path(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"type": "web", "quantity": 2}])]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.scale_formation",
            {"app": "myapp", "updates": [{"type": "web", "quantity": 2}]},
            _credentials(),
        )
        assert out["formation"][0]["quantity"] == 2


# ---- releases --------------------------------------------------------------


class TestReleases:
    def test_list_releases(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": "r1", "description": "Deploy abc"}],
                    headers={"Next-Range": "version 5..; max=10;"},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("heroku.list_releases", {"app": "myapp"}, _credentials())
        assert out["releases"][0]["id"] == "r1"
        assert out["next_range"] == "version 5..; max=10;"

    def test_rollback_happy_path(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "r2", "description": "Rollback to r1"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.rollback_release",
            {"app": "myapp", "release_id": "r1"},
            _credentials(),
        )
        assert out["release"]["id"] == "r2"
        body = session.request.call_args.kwargs["json"]
        assert body["release"] == "r1"


# ---- builds ----------------------------------------------------------------


class TestBuilds:
    def test_create_build_requires_source_url(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.create_build", {"app": "myapp"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_build_happy_path(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "b1", "status": "pending"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.create_build",
            {
                "app": "myapp",
                "source_url": "https://example.com/src.tar.gz",
                "version": "deadbeef",
            },
            _credentials(),
        )
        assert out["build"]["id"] == "b1"
        body = session.request.call_args.kwargs["json"]
        assert body["source_blob"]["url"] == "https://example.com/src.tar.gz"
        assert body["source_blob"]["version"] == "deadbeef"

    def test_get_build(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "b1", "status": "succeeded"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.get_build",
            {"app": "myapp", "build_id": "b1"},
            _credentials(),
        )
        assert out["build"]["status"] == "succeeded"


# ---- addons ----------------------------------------------------------------


class TestAddons:
    def test_list_addons(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "a1", "name": "postgres"}])]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("heroku.list_addons", {"app": "myapp"}, _credentials())
        assert out["addons"][0]["id"] == "a1"

    def test_provision_addon_requires_plan(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.provision_addon", {"app": "myapp"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_provision_addon_happy_path(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "a1", "plan": {"name": "essential-0"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.provision_addon",
            {"app": "myapp", "plan": "heroku-postgresql:essential-0"},
            _credentials(),
        )
        assert out["addon"]["id"] == "a1"

    def test_destroy_addon_happy_path(self):
        session = fake_session([FakeResponse(200, json_body={"id": "a1"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.destroy_addon",
            {"app": "myapp", "addon_id": "a1"},
            _credentials(),
        )
        assert out["addon"]["id"] == "a1"


# ---- logs ------------------------------------------------------------------


class TestLogs:
    def test_fetch_logs_two_step(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "logplex_url": "https://logplex.example.com/sessions/abc"
                    },
                ),
                FakeResponse(200, text="2026-01-01 line one\n2026-01-01 line two\n"),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.fetch_logs",
            {"app": "myapp", "lines": 50, "source": "app"},
            _credentials(),
        )
        assert out["lines"] == [
            "2026-01-01 line one",
            "2026-01-01 line two",
        ]

    def test_fetch_logs_sends_dyno_filter_as_dyno_name(self):
        session = fake_session(
            [
                FakeResponse(201, json_body={"logplex_url": "https://logplex/x"}),
                FakeResponse(200, text="line\n"),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "heroku.fetch_logs",
            {"app": "myapp", "dyno": "web.1", "type": "web", "lines": 10},
            _credentials(),
        )
        first = session.request.call_args_list[0]
        assert first.args[0] == "POST"
        assert first.args[1].endswith("/apps/myapp/log-sessions")
        assert first.kwargs["json"] == {
            "dyno_name": "web.1",
            "type": "web",
            "lines": 10,
        }

    def test_fetch_logs_missing_logplex_url(self):
        session = fake_session([FakeResponse(201, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.fetch_logs", {"app": "myapp"}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- domains ---------------------------------------------------------------


class TestDomains:
    def test_list_domains(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"hostname": "www.example.com"}])]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("heroku.list_domains", {"app": "myapp"}, _credentials())
        assert out["domains"][0]["hostname"] == "www.example.com"

    def test_add_domain_requires_hostname(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.add_domain", {"app": "myapp"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_add_domain_happy_path(self):
        session = fake_session(
            [FakeResponse(201, json_body={"hostname": "www.example.com"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.add_domain",
            {"app": "myapp", "hostname": "www.example.com"},
            _credentials(),
        )
        assert out["domain"]["hostname"] == "www.example.com"


# ---- collaborators ---------------------------------------------------------


class TestCollaborators:
    def test_list_collaborators(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"user": {"email": "team@example.com"}}])]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.list_collaborators", {"app": "myapp"}, _credentials()
        )
        assert out["collaborators"][0]["user"]["email"] == "team@example.com"


# ---- account & verify ------------------------------------------------------


class TestAccountAndVerify:
    def test_get_account_drops_sensitive_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "email": "u@example.com",
                        "sms_number": "+15555550100",
                        "two_factor_authentication": True,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("heroku.get_account", {}, _credentials())
        assert out["account"]["email"] == "u@example.com"
        assert "sms_number" not in out["account"]
        assert "two_factor_authentication" not in out["account"]

    def test_verify_valid_token(self):
        session = fake_session(
            [FakeResponse(200, json_body={"email": "u@example.com"})]
        )
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is True
        assert out["error_code"] == ""
        assert out["upstream_error"] == ""
        assert out["verified_capability_id"] == "heroku.get_account"
        assert _headers_from_call(session)["Accept"] == ACCEPT_HEADER
        assert session.request.call_count == 1
        assert session.request.call_args.args == ("GET", API_BASE + "/account")

    def test_verify_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"id": "unauthorized"})])
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is False
        assert out["error_code"] == INVALID_TOKEN
        assert out["verified_capability_id"] == "heroku.get_account"
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "heroku.get_account"
        )
        assert not cap.get("destructive")


# ---- declared routes -------------------------------------------------------


def _run_route_case(name, params, method, path, json_body, response, key, query):
    session = fake_session([FakeResponse(200, json_body=response)])
    adapter = _adapter_with(session)
    out = adapter.execute(f"heroku.{name}", params, _credentials())
    call = session.request.call_args
    assert call.args == (method, API_BASE + path)
    assert call.kwargs.get("json") == json_body
    assert call.kwargs.get("params") == query
    return out[key]


def _walk_schema(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk_schema(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk_schema(value)


class TestRouteContract:
    def test_every_capability_has_a_handler(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        declared = {c["capability_id"] for c in CAPABILITIES}
        for cap_id in declared:
            try:
                adapter.execute(cap_id, {}, _credentials())
            except ExecutionError as e:
                assert "unknown capability" not in e.message, cap_id
            except Exception:
                pass
        assert set(_ROUTES) <= declared

    def test_capability_ids_unique(self):
        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))

    def test_route_path_params_are_required(self):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        for cap_id, route in _ROUTES.items():
            schema = by_id[cap_id]["parameter_schema"]
            required = set(schema.get("required", []))
            props = set(schema["properties"])
            for _, field, _, _ in Formatter().parse(route.path):
                if field:
                    assert field in required, (cap_id, field)
            assert set(route.required) <= required, cap_id
            assert set(route.body) <= props, cap_id
            assert set(route.query) <= props, cap_id
            if route.paginated:
                assert "range" in props, cap_id

    def test_enum_sources_exist(self):
        declared = {c["capability_id"] for c in CAPABILITIES}
        for cap in CAPABILITIES:
            for node in _walk_schema(cap["parameter_schema"]):
                source = node.get("x-enum-from")
                if source:
                    assert source in declared, (cap["capability_id"], source)

    def test_new_descriptions_are_short_ui_copy(self):
        route_ids = set(_ROUTES)
        for cap in CAPABILITIES:
            if cap["capability_id"] not in route_ids:
                continue
            for node in _walk_schema(cap["parameter_schema"]):
                desc = node.get("description")
                if isinstance(desc, str):
                    assert len(desc) <= 100, (cap["capability_id"], desc)
                    assert "—" not in desc and "–" not in desc

    def test_path_segments_are_escaped(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "heroku.get_app_feature",
            {"app": "my/app", "feature": "a b"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == API_BASE + "/apps/my%2Fapp/features/a%20b"

    def test_dot_segments_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.get_app", {"app": ".."}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_route_missing_path_param(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.get_app_feature", {"app": "x"}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_route_missing_required_body_field(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "heroku.update_app_feature",
                {"app": "x", "feature": "f"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_paginated_route_passes_range_and_next_range(self):
        session = fake_session(
            [FakeResponse(200, json_body=[], headers={"Next-Range": "id x..;"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.list_stacks", {"range": "id ..; max=5;"}, _credentials()
        )
        assert _headers_from_call(session)["Range"] == "id ..; max=5;"
        assert out == {"stacks": [], "next_range": "id x..;"}

    def test_empty_body_defaults(self):
        session = fake_session([FakeResponse(202, json_body=None)])
        adapter = _adapter_with(session)
        out = adapter.execute("heroku.disable_acm", {"app": "x"}, _credentials())
        assert out == {"app": {}}


# ---- apps and platform -----------------------------------------------------

APPS_PLATFORM_CASES = [
    (
        "list_user_apps",
        {"user": "~"},
        "GET",
        "/users/~/apps",
        None,
        [{"id": "a"}],
        "apps",
        None,
    ),
    (
        "filter_apps",
        {"app_ids": ["a1", "a2"]},
        "POST",
        "/filters/apps",
        {"in": {"id": ["a1", "a2"]}},
        [{"id": "a1"}],
        "apps",
        None,
    ),
    (
        "enable_acm",
        {"app": "myapp"},
        "POST",
        "/apps/myapp/acm",
        None,
        {"acm": True},
        "app",
        None,
    ),
    (
        "disable_acm",
        {"app": "myapp"},
        "DELETE",
        "/apps/myapp/acm",
        None,
        {"acm": False},
        "app",
        None,
    ),
    (
        "refresh_acm",
        {"app": "myapp"},
        "PATCH",
        "/apps/myapp/acm",
        None,
        {"acm": True},
        "app",
        None,
    ),
    (
        "list_app_features",
        {"app": "myapp"},
        "GET",
        "/apps/myapp/features",
        None,
        [{"name": "f"}],
        "features",
        None,
    ),
    (
        "get_app_feature",
        {"app": "myapp", "feature": "runtime-dyno-metadata"},
        "GET",
        "/apps/myapp/features/runtime-dyno-metadata",
        None,
        {"name": "runtime-dyno-metadata"},
        "feature",
        None,
    ),
    (
        "update_app_feature",
        {"app": "myapp", "feature": "f", "enabled": False},
        "PATCH",
        "/apps/myapp/features/f",
        {"enabled": False},
        {"enabled": False},
        "feature",
        None,
    ),
    (
        "create_app_setup",
        {
            "source_url": "https://example.com/src.tgz",
            "source_version": "abc",
            "app": {"name": "fresh"},
            "overrides": {"env": {"A": "1"}},
        },
        "POST",
        "/app-setups",
        {
            "source_blob": {"url": "https://example.com/src.tgz", "version": "abc"},
            "app": {"name": "fresh"},
            "overrides": {"env": {"A": "1"}},
        },
        {"id": "s1", "status": "pending"},
        "app_setup",
        None,
    ),
    (
        "get_app_setup",
        {"app_setup_id": "s1"},
        "GET",
        "/app-setups/s1",
        None,
        {"id": "s1"},
        "app_setup",
        None,
    ),
    (
        "list_app_transfers",
        {},
        "GET",
        "/account/app-transfers",
        None,
        [{"id": "t1"}],
        "app_transfers",
        None,
    ),
    (
        "get_app_transfer",
        {"transfer": "t1"},
        "GET",
        "/account/app-transfers/t1",
        None,
        {"id": "t1"},
        "app_transfer",
        None,
    ),
    (
        "create_app_transfer",
        {"app": "myapp", "recipient": "b@example.com", "silent": True},
        "POST",
        "/account/app-transfers",
        {"app": "myapp", "recipient": "b@example.com", "silent": True},
        {"id": "t1"},
        "app_transfer",
        None,
    ),
    (
        "update_app_transfer",
        {"transfer": "t1", "state": "accepted"},
        "PATCH",
        "/account/app-transfers/t1",
        {"state": "accepted"},
        {"id": "t1", "state": "accepted"},
        "app_transfer",
        None,
    ),
    (
        "delete_app_transfer",
        {"transfer": "t1"},
        "DELETE",
        "/account/app-transfers/t1",
        None,
        {"id": "t1"},
        "app_transfer",
        None,
    ),
    (
        "list_stacks",
        {},
        "GET",
        "/stacks",
        None,
        [{"name": "heroku-24"}],
        "stacks",
        None,
    ),
    (
        "get_stack",
        {"stack": "heroku-24"},
        "GET",
        "/stacks/heroku-24",
        None,
        {"name": "heroku-24"},
        "stack",
        None,
    ),
    (
        "list_app_available_stacks",
        {"app": "myapp"},
        "GET",
        "/apps/myapp/available-stacks",
        None,
        [{"name": "heroku-24"}],
        "stacks",
        None,
    ),
    ("list_regions", {}, "GET", "/regions", None, [{"name": "us"}], "regions", None),
    (
        "get_region",
        {"region": "eu"},
        "GET",
        "/regions/eu",
        None,
        {"name": "eu"},
        "region",
        None,
    ),
    (
        "list_generations",
        {},
        "GET",
        "/generations",
        None,
        [{"name": "fir"}],
        "generations",
        None,
    ),
    (
        "get_generation",
        {"generation": "fir"},
        "GET",
        "/generations/fir",
        None,
        {"name": "fir"},
        "generation",
        None,
    ),
    (
        "list_dyno_sizes",
        {},
        "GET",
        "/dyno-sizes",
        None,
        [{"name": "basic"}],
        "dyno_sizes",
        None,
    ),
    (
        "get_dyno_size",
        {"dyno_size": "basic"},
        "GET",
        "/dyno-sizes/basic",
        None,
        {"name": "basic"},
        "dyno_size",
        None,
    ),
    (
        "list_app_dyno_sizes",
        {"app": "myapp"},
        "GET",
        "/apps/myapp/available-dyno-sizes",
        None,
        [{"name": "basic"}],
        "dyno_sizes",
        None,
    ),
]


@pytest.mark.parametrize(
    "name,params,method,path,json_body,response,key,query",
    APPS_PLATFORM_CASES,
    ids=[c[0] for c in APPS_PLATFORM_CASES],
)
def test_apps_platform_routes(
    name, params, method, path, json_body, response, key, query
):
    assert (
        _run_route_case(name, params, method, path, json_body, response, key, query)
        == response
    )


class TestAppsPlatformExtras:
    def test_create_app_sends_feature_flags(self):
        session = fake_session([FakeResponse(201, json_body={"name": "x"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "heroku.create_app",
            {"name": "x", "feature_flags": ["spaces-dns-discovery"]},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"]["feature_flags"] == [
            "spaces-dns-discovery"
        ]

    def test_filter_apps_requires_ids(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.filter_apps", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- dynos, formation, releases and builds ---------------------------------

RUNTIME_CASES = [
    (
        "get_dyno",
        {"app": "a", "dyno": "web.1"},
        "GET",
        "/apps/a/dynos/web.1",
        None,
        {"name": "web.1"},
        "dyno",
        None,
    ),
    (
        "stop_dyno",
        {"app": "a", "dyno": "web.1"},
        "POST",
        "/apps/a/dynos/web.1/actions/stop",
        None,
        {},
        "dyno",
        None,
    ),
    (
        "restart_process_type",
        {"app": "a", "process_type": "web"},
        "DELETE",
        "/apps/a/formations/web",
        None,
        {},
        "dynos",
        None,
    ),
    (
        "stop_process_type",
        {"app": "a", "process_type": "web"},
        "POST",
        "/apps/a/formations/web/actions/stop",
        None,
        {},
        "dynos",
        None,
    ),
    (
        "list_formation",
        {"app": "a"},
        "GET",
        "/apps/a/formation",
        None,
        [{"type": "web"}],
        "formation",
        None,
    ),
    (
        "get_formation",
        {"app": "a", "process_type": "web"},
        "GET",
        "/apps/a/formation/web",
        None,
        {"type": "web"},
        "formation",
        None,
    ),
    (
        "update_formation",
        {"app": "a", "process_type": "web", "quantity": 3, "size": "standard-2x"},
        "PATCH",
        "/apps/a/formation/web",
        {"quantity": 3, "dyno_size": {"name": "standard-2x"}},
        {"type": "web", "quantity": 3},
        "formation",
        None,
    ),
    (
        "get_release",
        {"app": "a", "release": "12"},
        "GET",
        "/apps/a/releases/12",
        None,
        {"version": 12},
        "release",
        None,
    ),
    (
        "create_release",
        {"app": "a", "slug": "s1", "description": "manual"},
        "POST",
        "/apps/a/releases",
        {"slug": "s1", "description": "manual"},
        {"id": "r9"},
        "release",
        None,
    ),
    (
        "list_builds",
        {"app": "a"},
        "GET",
        "/apps/a/builds",
        None,
        [{"id": "b1"}],
        "builds",
        None,
    ),
    (
        "cancel_build",
        {"app": "a", "build_id": "b1"},
        "DELETE",
        "/apps/a/builds/b1",
        None,
        {"id": "b1"},
        "build",
        None,
    ),
    (
        "clear_build_cache",
        {"app": "a"},
        "DELETE",
        "/apps/a/build-cache",
        None,
        {},
        "build_cache",
        None,
    ),
    (
        "list_buildpack_installations",
        {"app": "a"},
        "GET",
        "/apps/a/buildpack-installations",
        None,
        [{"ordinal": 0}],
        "buildpack_installations",
        None,
    ),
    (
        "update_buildpack_installations",
        {"app": "a", "buildpacks": ["heroku/nodejs", "heroku/python"]},
        "PUT",
        "/apps/a/buildpack-installations",
        {"updates": [{"buildpack": "heroku/nodejs"}, {"buildpack": "heroku/python"}]},
        [{"ordinal": 0}, {"ordinal": 1}],
        "buildpack_installations",
        None,
    ),
    (
        "get_slug",
        {"app": "a", "slug_id": "s1"},
        "GET",
        "/apps/a/slugs/s1",
        None,
        {"id": "s1"},
        "slug",
        None,
    ),
    (
        "create_slug",
        {"app": "a", "process_types": {"web": "./bin/web"}, "commit": "abc"},
        "POST",
        "/apps/a/slugs",
        {"process_types": {"web": "./bin/web"}, "commit": "abc"},
        {"id": "s1", "blob": {"method": "put", "url": "https://s3.example/x"}},
        "slug",
        None,
    ),
    (
        "create_source",
        {},
        "POST",
        "/sources",
        None,
        {"source_blob": {"get_url": "g", "put_url": "p"}},
        "source",
        None,
    ),
    (
        "get_oci_image",
        {"app": "a", "oci_image": "o1"},
        "GET",
        "/apps/a/oci-images/o1",
        None,
        {"id": "o1"},
        "oci_image",
        None,
    ),
    (
        "create_oci_image",
        {"app": "a", "digest": "sha256:1", "architecture": "arm64"},
        "POST",
        "/apps/a/oci-images",
        {"digest": "sha256:1", "architecture": "arm64"},
        {"id": "o1"},
        "oci_image",
        None,
    ),
]


@pytest.mark.parametrize(
    "name,params,method,path,json_body,response,key,query",
    RUNTIME_CASES,
    ids=[c[0] for c in RUNTIME_CASES],
)
def test_runtime_routes(name, params, method, path, json_body, response, key, query):
    assert (
        _run_route_case(name, params, method, path, json_body, response, key, query)
        == response
    )


class TestRuntimeExtras:
    def test_release_config_vars_are_masked(self):
        session = fake_session(
            [FakeResponse(200, json_body={"SECRET": "s3cr3t-value-1234", "X": "ab"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.get_release_config_vars",
            {"app": "a", "release": "r1"},
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith(
            "/apps/a/releases/r1/config-vars"
        )
        assert out["config_vars"] == {"SECRET": "***1234", "X": "***"}

    def test_update_formation_needs_a_change(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "heroku.update_formation",
                {"app": "a", "process_type": "web"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_release_needs_slug_or_image(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("heroku.create_release", {"app": "a"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update_buildpacks_rejects_non_list(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "heroku.update_buildpack_installations",
                {"app": "a", "buildpacks": "heroku/nodejs"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_run_one_off_dyno_sends_type_and_tty(self):
        session = fake_session([FakeResponse(201, json_body={"id": "d1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "heroku.run_one_off_dyno",
            {"app": "a", "command": "ls", "type": "run", "force_no_tty": True},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["type"] == "run"
        assert body["force_no_tty"] is True


# ---- add-ons ---------------------------------------------------------------

ADDON_CASES = [
    ("list_all_addons", {}, "GET", "/addons", None, [{"id": "ad1"}], "addons", None),
    (
        "get_addon",
        {"addon": "ad1"},
        "GET",
        "/addons/ad1",
        None,
        {"id": "ad1"},
        "addon",
        None,
    ),
    (
        "get_app_addon",
        {"app": "a", "addon": "ad1"},
        "GET",
        "/apps/a/addons/ad1",
        None,
        {"id": "ad1"},
        "addon",
        None,
    ),
    (
        "update_addon",
        {"app": "a", "addon": "ad1", "plan": "heroku-redis:premium-0"},
        "PATCH",
        "/apps/a/addons/ad1",
        {"plan": "heroku-redis:premium-0"},
        {"id": "ad1"},
        "addon",
        None,
    ),
    (
        "list_user_addons",
        {"user": "u@example.com"},
        "GET",
        "/users/u%40example.com/addons",
        None,
        [],
        "addons",
        None,
    ),
    (
        "resolve_addon",
        {"addon": "DATABASE", "app": "a"},
        "POST",
        "/actions/addons/resolve",
        {"addon": "DATABASE", "app": "a"},
        [{"id": "ad1"}],
        "addons",
        None,
    ),
    (
        "list_addon_attachments",
        {},
        "GET",
        "/addon-attachments",
        None,
        [{"id": "at1"}],
        "attachments",
        None,
    ),
    (
        "get_addon_attachment",
        {"attachment": "at1"},
        "GET",
        "/addon-attachments/at1",
        None,
        {"id": "at1"},
        "attachment",
        None,
    ),
    (
        "create_addon_attachment",
        {"addon": "ad1", "app": "b", "name": "SHARED_DB"},
        "POST",
        "/addon-attachments",
        {"addon": "ad1", "app": "b", "name": "SHARED_DB"},
        {"id": "at2"},
        "attachment",
        None,
    ),
    (
        "delete_addon_attachment",
        {"attachment": "at2"},
        "DELETE",
        "/addon-attachments/at2",
        None,
        {"id": "at2"},
        "attachment",
        None,
    ),
    (
        "list_addon_attachments_for_addon",
        {"addon": "ad1"},
        "GET",
        "/addons/ad1/addon-attachments",
        None,
        [{"id": "at1"}],
        "attachments",
        None,
    ),
    (
        "list_app_addon_attachments",
        {"app": "a"},
        "GET",
        "/apps/a/addon-attachments",
        None,
        [{"id": "at1"}],
        "attachments",
        None,
    ),
    (
        "get_app_addon_attachment",
        {"app": "a", "attachment": "DATABASE"},
        "GET",
        "/apps/a/addon-attachments/DATABASE",
        None,
        {"id": "at1"},
        "attachment",
        None,
    ),
    (
        "resolve_addon_attachment",
        {"addon_attachment": "DATABASE"},
        "POST",
        "/actions/addon-attachments/resolve",
        {"addon_attachment": "DATABASE"},
        [{"id": "at1"}],
        "attachments",
        None,
    ),
    (
        "list_addon_services",
        {},
        "GET",
        "/addon-services",
        None,
        [{"name": "heroku-redis"}],
        "addon_services",
        None,
    ),
    (
        "get_addon_service",
        {"addon_service": "heroku-redis"},
        "GET",
        "/addon-services/heroku-redis",
        None,
        {"name": "heroku-redis"},
        "addon_service",
        None,
    ),
    (
        "list_addon_plans",
        {"addon_service": "heroku-redis"},
        "GET",
        "/addon-services/heroku-redis/plans",
        None,
        [{"name": "mini"}],
        "plans",
        None,
    ),
    (
        "get_addon_plan",
        {"addon_service": "heroku-redis", "plan": "mini"},
        "GET",
        "/addon-services/heroku-redis/plans/mini",
        None,
        {"name": "mini"},
        "plan",
        None,
    ),
    (
        "get_plan",
        {"plan": "heroku-redis:mini"},
        "GET",
        "/plans/heroku-redis%3Amini",
        None,
        {"name": "mini"},
        "plan",
        None,
    ),
    (
        "list_addon_region_capabilities",
        {},
        "GET",
        "/addon-region-capabilities",
        None,
        [{"id": "rc1"}],
        "region_capabilities",
        None,
    ),
    (
        "list_addon_service_region_capabilities",
        {"addon_service": "heroku-redis"},
        "GET",
        "/addon-services/heroku-redis/region-capabilities",
        None,
        [{"id": "rc1"}],
        "region_capabilities",
        None,
    ),
    (
        "list_region_addon_capabilities",
        {"region": "eu"},
        "GET",
        "/regions/eu/addon-region-capabilities",
        None,
        [{"id": "rc1"}],
        "region_capabilities",
        None,
    ),
]


@pytest.mark.parametrize(
    "name,params,method,path,json_body,response,key,query",
    ADDON_CASES,
    ids=[c[0] for c in ADDON_CASES],
)
def test_addon_routes(name, params, method, path, json_body, response, key, query):
    assert (
        _run_route_case(name, params, method, path, json_body, response, key, query)
        == response
    )


class TestAddonExtras:
    def test_addon_config_values_are_masked(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"name": "URL", "value": "redis://:pw-secret@host:6379"},
                        {"name": "SHORT", "value": "ab"},
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.get_addon_config", {"addon": "ad1"}, _credentials()
        )
        assert session.request.call_args.args[1].endswith("/addons/ad1/config")
        assert out["config"] == [
            {"name": "URL", "value": "***6379"},
            {"name": "SHORT", "value": "***"},
        ]

    def test_provision_addon_sends_attachment_and_confirm(self):
        session = fake_session([FakeResponse(201, json_body={"id": "ad1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "heroku.provision_addon",
            {
                "app": "a",
                "plan": "heroku-redis:mini",
                "attachment_name": "CACHE",
                "confirm": "a",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["attachment"] == {"name": "CACHE"}
        assert body["confirm"] == "a"


# ---- domains, certificates, drains and webhooks ----------------------------

EDGE_CASES = [
    (
        "get_domain",
        {"app": "a", "domain": "www.example.com"},
        "GET",
        "/apps/a/domains/www.example.com",
        None,
        {"id": "d1"},
        "domain",
        None,
    ),
    (
        "update_domain",
        {"app": "a", "domain": "www.example.com", "sni_endpoint": "tokyo-1"},
        "PATCH",
        "/apps/a/domains/www.example.com",
        {"sni_endpoint": "tokyo-1"},
        {"id": "d1"},
        "domain",
        None,
    ),
    (
        "delete_domain",
        {"app": "a", "domain": "d1"},
        "DELETE",
        "/apps/a/domains/d1",
        None,
        {"id": "d1"},
        "domain",
        None,
    ),
    (
        "list_sni_endpoints",
        {"app": "a"},
        "GET",
        "/apps/a/sni-endpoints",
        None,
        [{"name": "tokyo-1"}],
        "sni_endpoints",
        None,
    ),
    (
        "get_sni_endpoint",
        {"app": "a", "sni_endpoint": "tokyo-1"},
        "GET",
        "/apps/a/sni-endpoints/tokyo-1",
        None,
        {"name": "tokyo-1"},
        "sni_endpoint",
        None,
    ),
    (
        "create_sni_endpoint",
        {"app": "a", "certificate_chain": "CERT", "private_key": "KEY"},
        "POST",
        "/apps/a/sni-endpoints",
        {"certificate_chain": "CERT", "private_key": "KEY"},
        {"name": "tokyo-1"},
        "sni_endpoint",
        None,
    ),
    (
        "update_sni_endpoint",
        {
            "app": "a",
            "sni_endpoint": "tokyo-1",
            "certificate_chain": "C2",
            "private_key": "K2",
        },
        "PATCH",
        "/apps/a/sni-endpoints/tokyo-1",
        {"certificate_chain": "C2", "private_key": "K2"},
        {"name": "tokyo-1"},
        "sni_endpoint",
        None,
    ),
    (
        "delete_sni_endpoint",
        {"app": "a", "sni_endpoint": "tokyo-1"},
        "DELETE",
        "/apps/a/sni-endpoints/tokyo-1",
        None,
        {"name": "tokyo-1"},
        "sni_endpoint",
        None,
    ),
    (
        "list_log_drains",
        {"app": "a"},
        "GET",
        "/apps/a/log-drains",
        None,
        [{"id": "l1", "url": "https://logs.example.com"}],
        "log_drains",
        None,
    ),
    (
        "get_log_drain",
        {"app": "a", "log_drain": "l1"},
        "GET",
        "/apps/a/log-drains/l1",
        None,
        {"id": "l1", "url": "syslog://h:514"},
        "log_drain",
        None,
    ),
    (
        "create_log_drain",
        {"app": "a", "url": "https://logs.example.com/in"},
        "POST",
        "/apps/a/log-drains",
        {"url": "https://logs.example.com/in"},
        {"id": "l1", "url": "https://logs.example.com/in"},
        "log_drain",
        None,
    ),
    (
        "delete_log_drain",
        {"app": "a", "log_drain": "l1"},
        "DELETE",
        "/apps/a/log-drains/l1",
        None,
        {"id": "l1", "url": "https://x"},
        "log_drain",
        None,
    ),
    (
        "list_addon_log_drains",
        {"addon": "ad1"},
        "GET",
        "/addons/ad1/log-drains",
        None,
        [{"id": "l2", "url": "https://x"}],
        "log_drains",
        None,
    ),
    (
        "update_addon_log_drain",
        {"addon": "ad1", "log_drain": "l2", "url": "https://y"},
        "PUT",
        "/addons/ad1/log-drains/l2",
        {"url": "https://y"},
        {"id": "l2", "url": "https://y"},
        "log_drain",
        None,
    ),
    (
        "list_app_telemetry_drains",
        {"app": "a"},
        "GET",
        "/apps/a/telemetry-drains",
        None,
        [{"id": "t1"}],
        "telemetry_drains",
        None,
    ),
    (
        "get_telemetry_drain",
        {"telemetry_drain": "t1"},
        "GET",
        "/telemetry-drains/t1",
        None,
        {"id": "t1"},
        "telemetry_drain",
        None,
    ),
    (
        "update_telemetry_drain",
        {"telemetry_drain": "t1", "signals": ["logs"]},
        "PATCH",
        "/telemetry-drains/t1",
        {"signals": ["logs"]},
        {"id": "t1"},
        "telemetry_drain",
        None,
    ),
    (
        "delete_telemetry_drain",
        {"telemetry_drain": "t1"},
        "DELETE",
        "/telemetry-drains/t1",
        None,
        {"id": "t1"},
        "telemetry_drain",
        None,
    ),
    (
        "list_app_webhooks",
        {"app": "a"},
        "GET",
        "/apps/a/webhooks",
        None,
        [{"id": "w1"}],
        "webhooks",
        None,
    ),
    (
        "get_app_webhook",
        {"app": "a", "webhook_id": "w1"},
        "GET",
        "/apps/a/webhooks/w1",
        None,
        {"id": "w1"},
        "webhook",
        None,
    ),
    (
        "create_app_webhook",
        {
            "app": "a",
            "url": "https://hook.example.com",
            "include": ["api:release"],
            "level": "notify",
            "secret": "s",
        },
        "POST",
        "/apps/a/webhooks",
        {
            "url": "https://hook.example.com",
            "include": ["api:release"],
            "level": "notify",
            "secret": "s",
        },
        {"id": "w1"},
        "webhook",
        None,
    ),
    (
        "update_app_webhook",
        {"app": "a", "webhook_id": "w1", "level": "sync"},
        "PATCH",
        "/apps/a/webhooks/w1",
        {"level": "sync"},
        {"id": "w1"},
        "webhook",
        None,
    ),
    (
        "delete_app_webhook",
        {"app": "a", "webhook_id": "w1"},
        "DELETE",
        "/apps/a/webhooks/w1",
        None,
        {"id": "w1"},
        "webhook",
        None,
    ),
    (
        "list_app_webhook_deliveries",
        {"app": "a"},
        "GET",
        "/apps/a/webhook-deliveries",
        None,
        [{"id": "dv1"}],
        "deliveries",
        None,
    ),
    (
        "get_app_webhook_delivery",
        {"app": "a", "delivery_id": "dv1"},
        "GET",
        "/apps/a/webhook-deliveries/dv1",
        None,
        {"id": "dv1"},
        "delivery",
        None,
    ),
    (
        "list_app_webhook_events",
        {"app": "a"},
        "GET",
        "/apps/a/webhook-events",
        None,
        [{"id": "e1"}],
        "events",
        None,
    ),
    (
        "get_app_webhook_event",
        {"app": "a", "event_id": "e1"},
        "GET",
        "/apps/a/webhook-events/e1",
        None,
        {"id": "e1"},
        "event",
        None,
    ),
]


@pytest.mark.parametrize(
    "name,params,method,path,json_body,response,key,query",
    EDGE_CASES,
    ids=[c[0] for c in EDGE_CASES],
)
def test_edge_routes(name, params, method, path, json_body, response, key, query):
    assert (
        _run_route_case(name, params, method, path, json_body, response, key, query)
        == response
    )


class TestEdgeExtras:
    def test_update_domain_can_unbind_sni(self):
        session = fake_session([FakeResponse(200, json_body={"id": "d1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "heroku.update_domain",
            {"app": "a", "domain": "d1", "sni_endpoint": None},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {"sni_endpoint": None}

    def test_update_domain_requires_sni_endpoint_key(self):
        session = fake_session([FakeResponse(200, json_body={"id": "d1"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "heroku.update_domain", {"app": "a", "domain": "d1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_log_drain_query_and_path_tokens_are_redacted(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "l1",
                            "url": "https://http-intake.logs.datadoghq.com/api/v2/logs"
                            "?dd-api-key=abc123secret&ddsource=heroku",
                        },
                        {
                            "id": "l2",
                            "url": "https://endpoint1.collection.sumologic.com"
                            "/receiver/v1/http/ZaVnC4dhaV3_aBcD9fGhIjKlMn0pQ==",
                        },
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("heroku.list_log_drains", {"app": "a"}, _credentials())
        assert out["log_drains"][0]["url"] == (
            "https://http-intake.logs.datadoghq.com/api/v2/logs"
            "?dd-api-key=***&ddsource=***"
        )
        assert out["log_drains"][1]["url"] == (
            "https://endpoint1.collection.sumologic.com/receiver/v1/http/***"
        )
        assert "abc123secret" not in str(out)

    def test_log_drain_url_credentials_are_redacted(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "l1",
                            "url": "https://user:hunter2@logs.example.com:8443/x",
                        },
                        {"id": "l2", "url": "syslog+tls://logs.example.com:6514"},
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("heroku.list_log_drains", {"app": "a"}, _credentials())
        assert out["log_drains"][0]["url"] == "https://***@logs.example.com:8443/x"
        assert out["log_drains"][1]["url"] == "syslog+tls://logs.example.com:6514"

    def test_create_telemetry_drain_body_and_header_masking(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "t1",
                        "exporter": {
                            "type": "otlphttp",
                            "endpoint": "https://otel.example.com",
                            "headers": {"x-api-key": "secret-key-value"},
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.create_telemetry_drain",
            {
                "owner_type": "app",
                "owner_id": "app-uuid",
                "signals": ["traces", "logs"],
                "exporter_type": "otlphttp",
                "endpoint": "https://otel.example.com",
                "headers": {"x-api-key": "secret-key-value"},
            },
            _credentials(),
        )
        method, url = session.request.call_args.args
        assert (method, url) == ("POST", API_BASE + "/telemetry-drains")
        assert session.request.call_args.kwargs["json"] == {
            "owner": {"id": "app-uuid", "type": "app"},
            "signals": ["traces", "logs"],
            "exporter": {
                "type": "otlphttp",
                "endpoint": "https://otel.example.com",
                "headers": {"x-api-key": "secret-key-value"},
            },
        }
        assert out["telemetry_drain"]["exporter"]["headers"] == {"x-api-key": "***"}

    def test_create_telemetry_drain_requires_endpoint(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "heroku.create_telemetry_drain",
                {
                    "owner_type": "app",
                    "owner_id": "x",
                    "signals": ["logs"],
                    "exporter_type": "otlp",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- collaborators, account, billing and OAuth -----------------------------

ACCOUNT_CASES = [
    (
        "get_collaborator",
        {"app": "a", "collaborator": "c1"},
        "GET",
        "/apps/a/collaborators/c1",
        None,
        {"id": "c1"},
        "collaborator",
        None,
    ),
    (
        "add_collaborator",
        {"app": "a", "user": "b@example.com", "silent": True},
        "POST",
        "/apps/a/collaborators",
        {"user": "b@example.com", "silent": True},
        {"id": "c2"},
        "collaborator",
        None,
    ),
    (
        "remove_collaborator",
        {"app": "a", "collaborator": "c2"},
        "DELETE",
        "/apps/a/collaborators/c2",
        None,
        {"id": "c2"},
        "collaborator",
        None,
    ),
    (
        "update_account",
        {"name": "Jo", "beta": True},
        "PATCH",
        "/account",
        {"name": "Jo", "beta": True},
        {"name": "Jo"},
        "account",
        None,
    ),
    (
        "get_user",
        {"user": "~"},
        "GET",
        "/users/~",
        None,
        {"email": "u@example.com"},
        "account",
        None,
    ),
    (
        "update_user",
        {"user": "~", "allow_tracking": False},
        "PATCH",
        "/users/~",
        {"allow_tracking": False},
        {"email": "u"},
        "account",
        None,
    ),
    (
        "list_account_features",
        {},
        "GET",
        "/account/features",
        None,
        [{"name": "f"}],
        "features",
        None,
    ),
    (
        "get_account_feature",
        {"feature": "f"},
        "GET",
        "/account/features/f",
        None,
        {"name": "f"},
        "feature",
        None,
    ),
    (
        "update_account_feature",
        {"feature": "f", "enabled": True},
        "PATCH",
        "/account/features/f",
        {"enabled": True},
        {"name": "f"},
        "feature",
        None,
    ),
    ("list_keys", {}, "GET", "/account/keys", None, [{"id": "k1"}], "keys", None),
    (
        "get_key",
        {"key": "k1"},
        "GET",
        "/account/keys/k1",
        None,
        {"id": "k1"},
        "key",
        None,
    ),
    (
        "get_rate_limits",
        {},
        "GET",
        "/account/rate-limits",
        None,
        {"remaining": 4500},
        "rate_limit",
        None,
    ),
    (
        "get_account_delinquency",
        {},
        "GET",
        "/account/delinquency",
        None,
        {"scheduled_suspension_time": None},
        "delinquency",
        None,
    ),
    (
        "list_invoices",
        {},
        "GET",
        "/account/invoices",
        None,
        [{"number": 9}],
        "invoices",
        None,
    ),
    (
        "get_invoice",
        {"invoice": 9},
        "GET",
        "/account/invoices/9",
        None,
        {"number": 9},
        "invoice",
        None,
    ),
    (
        "get_invoice_address",
        {},
        "GET",
        "/account/invoice-address",
        None,
        {"city": "Oslo"},
        "invoice_address",
        None,
    ),
    (
        "update_invoice_address",
        {"city": "Oslo", "country": "NO", "use_invoice_address": True},
        "PUT",
        "/account/invoice-address",
        {"city": "Oslo", "country": "NO", "use_invoice_address": True},
        {"city": "Oslo"},
        "invoice_address",
        None,
    ),
    (
        "list_credits",
        {},
        "GET",
        "/account/credits",
        None,
        [{"id": "cr1"}],
        "credits",
        None,
    ),
    (
        "get_credit",
        {"credit": "cr1"},
        "GET",
        "/account/credits/cr1",
        None,
        {"id": "cr1"},
        "credit",
        None,
    ),
    (
        "create_credit",
        {"code1": "PROMO"},
        "POST",
        "/account/credits",
        {"code1": "PROMO"},
        {"id": "cr2"},
        "credit",
        None,
    ),
    (
        "get_user_preferences",
        {},
        "GET",
        "/users/~/preferences",
        None,
        {"timezone": "UTC"},
        "preferences",
        None,
    ),
    (
        "update_user_preferences",
        {
            "timezone": "UTC",
            "default_organization": "acme",
            "dismissed_sms_banner": True,
        },
        "PATCH",
        "/users/~/preferences",
        {
            "timezone": "UTC",
            "default-organization": "acme",
            "dismissed-sms-banner": True,
        },
        {"timezone": "UTC"},
        "preferences",
        None,
    ),
    (
        "list_oauth_sessions",
        {},
        "GET",
        "/oauth/sessions",
        None,
        [{"id": "s1"}],
        "sessions",
        None,
    ),
    (
        "get_oauth_session",
        {"session_id": "s1"},
        "GET",
        "/oauth/sessions/s1",
        None,
        {"id": "s1"},
        "session",
        None,
    ),
    (
        "delete_oauth_session",
        {"session_id": "s1"},
        "DELETE",
        "/oauth/sessions/s1",
        None,
        {"id": "s1"},
        "session",
        None,
    ),
    (
        "revoke_oauth_token",
        {"token_id": "t1"},
        "DELETE",
        "/oauth/tokens/t1",
        None,
        {"id": "t1"},
        "token",
        None,
    ),
    (
        "delete_oauth_client",
        {"client_id": "c1"},
        "DELETE",
        "/oauth/clients/c1",
        None,
        {"id": "c1"},
        "client",
        None,
    ),
    (
        "update_oauth_client",
        {"client_id": "c1", "name": "new"},
        "PATCH",
        "/oauth/clients/c1",
        {"name": "new"},
        {"id": "c1", "name": "new"},
        "client",
        None,
    ),
    (
        "delete_oauth_authorization",
        {"authorization_id": "au1"},
        "DELETE",
        "/oauth/authorizations/au1",
        None,
        {"id": "au1"},
        "authorization",
        None,
    ),
]


@pytest.mark.parametrize(
    "name,params,method,path,json_body,response,key,query",
    ACCOUNT_CASES,
    ids=[c[0] for c in ACCOUNT_CASES],
)
def test_account_routes(name, params, method, path, json_body, response, key, query):
    assert (
        _run_route_case(name, params, method, path, json_body, response, key, query)
        == response
    )


class TestAccountExtras:
    def test_get_user_drops_sensitive_fields(self):
        session = fake_session(
            [FakeResponse(200, json_body={"email": "u", "sms_number": "+1555"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("heroku.get_user", {"user": "~"}, _credentials())
        assert out["account"] == {"email": "u"}

    def test_update_account_drops_sensitive_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"email": "u", "two_factor_authentication": True},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("heroku.update_account", {"beta": False}, _credentials())
        assert out["account"] == {"email": "u"}

    def test_oauth_authorizations_drop_token_values(self):
        auth = {
            "id": "au1",
            "access_token": {"id": "t1", "token": "HRKU-secret", "expires_in": 100},
            "refresh_token": {"id": "t2", "token": "refresh-secret"},
            "grant": {"id": "g1", "code": "grant-code"},
            "client": {"id": "c1", "name": "cli", "secret": "client-secret"},
        }
        session = fake_session([FakeResponse(200, json_body=[auth])])
        adapter = _adapter_with(session)
        out = adapter.execute("heroku.list_oauth_authorizations", {}, _credentials())
        scrubbed = out["authorizations"][0]
        assert scrubbed["access_token"] == {"id": "t1", "expires_in": 100}
        assert scrubbed["refresh_token"] == {"id": "t2"}
        assert scrubbed["grant"] == {"id": "g1"}
        assert scrubbed["client"] == {"id": "c1", "name": "cli"}
        assert "HRKU-secret" not in str(out)

    def test_get_oauth_authorization_drops_token_values(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "au1", "access_token": {"id": "t1", "token": "x"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.get_oauth_authorization",
            {"authorization_id": "au1"},
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith("/oauth/authorizations/au1")
        assert out["authorization"]["access_token"] == {"id": "t1"}

    def test_revoke_oauth_token_drops_token_values(self):
        token = {
            "id": "t1",
            "access_token": {"id": "a1", "token": "HRKU-secret"},
            "refresh_token": {"id": "r1", "token": "refresh-secret"},
            "grant": {"id": "g1", "code": "grant-code"},
            "client": {"id": "c1", "secret": "client-secret"},
        }
        session = fake_session([FakeResponse(200, json_body=token)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.revoke_oauth_token", {"token_id": "t1"}, _credentials()
        )
        assert session.request.call_args.args[0] == "DELETE"
        assert session.request.call_args.args[1].endswith("/oauth/tokens/t1")
        assert out["token"] == {
            "id": "t1",
            "access_token": {"id": "a1"},
            "refresh_token": {"id": "r1"},
            "grant": {"id": "g1"},
            "client": {"id": "c1"},
        }

    def test_oauth_clients_drop_secret(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "c1", "secret": "shh"}])]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("heroku.list_oauth_clients", {}, _credentials())
        assert session.request.call_args.args[1].endswith("/oauth/clients")
        assert out["clients"] == [{"id": "c1"}]

    def test_get_oauth_client_drops_secret(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "c1", "secret": "shh"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.get_oauth_client", {"client_id": "c1"}, _credentials()
        )
        assert out["client"] == {"id": "c1"}


# ---- pipelines, review apps and CI -----------------------------------------

PIPELINE_CASES = [
    (
        "list_pipelines",
        {},
        "GET",
        "/pipelines",
        None,
        [{"id": "p1"}],
        "pipelines",
        None,
    ),
    (
        "get_pipeline",
        {"pipeline": "p1"},
        "GET",
        "/pipelines/p1",
        None,
        {"id": "p1"},
        "pipeline",
        None,
    ),
    (
        "create_pipeline",
        {"name": "web", "owner_id": "team-1", "owner_type": "team"},
        "POST",
        "/pipelines",
        {"name": "web", "owner": {"id": "team-1", "type": "team"}},
        {"id": "p1"},
        "pipeline",
        None,
    ),
    (
        "update_pipeline",
        {"pipeline": "p1", "name": "api"},
        "PATCH",
        "/pipelines/p1",
        {"name": "api"},
        {"id": "p1"},
        "pipeline",
        None,
    ),
    (
        "delete_pipeline",
        {"pipeline": "p1"},
        "DELETE",
        "/pipelines/p1",
        None,
        {"id": "p1"},
        "pipeline",
        None,
    ),
    (
        "transfer_pipeline",
        {"pipeline": "p1", "owner_id": "u1", "owner_type": "user"},
        "POST",
        "/pipeline-transfers",
        {"pipeline": {"id": "p1"}, "new_owner": {"id": "u1", "type": "user"}},
        {"pipeline": {"id": "p1"}},
        "transfer",
        None,
    ),
    (
        "get_pipeline_stack",
        {"pipeline": "p1"},
        "GET",
        "/pipelines/p1/pipeline-stack",
        None,
        {"stack": {"name": "heroku-24"}},
        "stack",
        None,
    ),
    (
        "list_pipeline_couplings",
        {},
        "GET",
        "/pipeline-couplings",
        None,
        [{"id": "c1"}],
        "couplings",
        None,
    ),
    (
        "list_pipeline_couplings_for_pipeline",
        {"pipeline": "p1"},
        "GET",
        "/pipelines/p1/pipeline-couplings",
        None,
        [{"id": "c1"}],
        "couplings",
        None,
    ),
    (
        "list_my_pipeline_couplings",
        {},
        "GET",
        "/users/~/pipeline-couplings",
        None,
        [{"id": "c1"}],
        "couplings",
        None,
    ),
    (
        "get_pipeline_coupling",
        {"coupling": "c1"},
        "GET",
        "/pipeline-couplings/c1",
        None,
        {"id": "c1"},
        "coupling",
        None,
    ),
    (
        "get_app_pipeline_coupling",
        {"app": "a"},
        "GET",
        "/apps/a/pipeline-couplings",
        None,
        {"id": "c1"},
        "coupling",
        None,
    ),
    (
        "create_pipeline_coupling",
        {"app": "a", "pipeline": "p1", "stage": "staging"},
        "POST",
        "/pipeline-couplings",
        {"app": "a", "pipeline": "p1", "stage": "staging"},
        {"id": "c1"},
        "coupling",
        None,
    ),
    (
        "update_pipeline_coupling",
        {"coupling": "c1", "stage": "production"},
        "PATCH",
        "/pipeline-couplings/c1",
        {"stage": "production"},
        {"id": "c1"},
        "coupling",
        None,
    ),
    (
        "delete_pipeline_coupling",
        {"coupling": "c1"},
        "DELETE",
        "/pipeline-couplings/c1",
        None,
        {"id": "c1"},
        "coupling",
        None,
    ),
    (
        "list_pipeline_latest_builds",
        {"pipeline": "p1"},
        "GET",
        "/pipelines/p1/latest-builds",
        None,
        [{"id": "b1"}],
        "builds",
        None,
    ),
    (
        "list_pipeline_latest_deployments",
        {"pipeline": "p1"},
        "GET",
        "/pipelines/p1/latest-deployments",
        None,
        [{"id": "r1"}],
        "deployments",
        None,
    ),
    (
        "list_pipeline_latest_releases",
        {"pipeline": "p1"},
        "GET",
        "/pipelines/p1/latest-releases",
        None,
        [{"id": "r1"}],
        "releases",
        None,
    ),
    (
        "create_pipeline_promotion",
        {"pipeline": "p1", "source_app_id": "s", "target_app_ids": ["t1", "t2"]},
        "POST",
        "/pipeline-promotions",
        {
            "pipeline": {"id": "p1"},
            "source": {"app": {"id": "s"}},
            "targets": [{"app": {"id": "t1"}}, {"app": {"id": "t2"}}],
        },
        {"id": "pr1"},
        "promotion",
        None,
    ),
    (
        "get_pipeline_promotion",
        {"promotion_id": "pr1"},
        "GET",
        "/pipeline-promotions/pr1",
        None,
        {"id": "pr1"},
        "promotion",
        None,
    ),
    (
        "list_pipeline_promotion_targets",
        {"promotion_id": "pr1"},
        "GET",
        "/pipeline-promotions/pr1/promotion-targets",
        None,
        [{"id": "pt1"}],
        "targets",
        None,
    ),
    (
        "list_review_apps",
        {"pipeline": "p1"},
        "GET",
        "/pipelines/p1/review-apps",
        None,
        [{"id": "ra1"}],
        "review_apps",
        None,
    ),
    (
        "get_review_app",
        {"review_app_id": "ra1"},
        "GET",
        "/review-apps/ra1",
        None,
        {"id": "ra1"},
        "review_app",
        None,
    ),
    (
        "get_app_review_app",
        {"app": "a"},
        "GET",
        "/apps/a/review-app",
        None,
        {"id": "ra1"},
        "review_app",
        None,
    ),
    (
        "create_review_app",
        {
            "pipeline": "p1",
            "branch": "feat",
            "source_url": "https://x/src.tgz",
            "pr_number": 7,
        },
        "POST",
        "/review-apps",
        {
            "pipeline": "p1",
            "branch": "feat",
            "pr_number": 7,
            "source_blob": {"url": "https://x/src.tgz"},
        },
        {"id": "ra1"},
        "review_app",
        None,
    ),
    (
        "delete_review_app",
        {"review_app_id": "ra1"},
        "DELETE",
        "/review-apps/ra1",
        None,
        {"id": "ra1"},
        "review_app",
        None,
    ),
    (
        "get_review_app_config",
        {"pipeline": "p1"},
        "GET",
        "/pipelines/p1/review-app-config",
        None,
        {"repo": {"id": 1}},
        "review_app_config",
        None,
    ),
    (
        "enable_review_app_config",
        {
            "pipeline": "p1",
            "repo": "acme/web",
            "automatic_review_apps": True,
            "deploy_target_id": "eu",
        },
        "POST",
        "/pipelines/p1/review-app-config",
        {
            "repo": "acme/web",
            "automatic_review_apps": True,
            "deploy_target": {"id": "eu", "type": "region"},
        },
        {"repo": {"id": 1}},
        "review_app_config",
        None,
    ),
    (
        "update_review_app_config",
        {"pipeline": "p1", "stale_days": 5, "destroy_stale_apps": True},
        "PATCH",
        "/pipelines/p1/review-app-config",
        {"stale_days": 5, "destroy_stale_apps": True},
        {"repo": {"id": 1}},
        "review_app_config",
        None,
    ),
    (
        "disable_review_app_config",
        {"pipeline": "p1"},
        "DELETE",
        "/pipelines/p1/review-app-config",
        None,
        {"repo": {"id": 1}},
        "review_app_config",
        None,
    ),
    (
        "create_test_run",
        {
            "pipeline": "p1",
            "commit_branch": "main",
            "commit_message": "fix",
            "commit_sha": "abc",
            "source_blob_url": "https://x/src.tgz",
        },
        "POST",
        "/test-runs",
        {
            "pipeline": "p1",
            "commit_branch": "main",
            "commit_message": "fix",
            "commit_sha": "abc",
            "source_blob_url": "https://x/src.tgz",
        },
        {"id": "tr1"},
        "test_run",
        None,
    ),
    (
        "get_test_run",
        {"test_run_id": "tr1"},
        "GET",
        "/test-runs/tr1",
        None,
        {"id": "tr1"},
        "test_run",
        None,
    ),
    (
        "update_test_run",
        {"test_run_id": "tr1", "status": "cancelled", "message": "stop"},
        "PATCH",
        "/test-runs/tr1",
        {"status": "cancelled", "message": "stop"},
        {"id": "tr1"},
        "test_run",
        None,
    ),
    (
        "list_pipeline_test_runs",
        {"pipeline": "p1"},
        "GET",
        "/pipelines/p1/test-runs",
        None,
        [{"id": "tr1"}],
        "test_runs",
        None,
    ),
    (
        "get_pipeline_test_run",
        {"pipeline": "p1", "number": 4},
        "GET",
        "/pipelines/p1/test-runs/4",
        None,
        {"number": 4},
        "test_run",
        None,
    ),
    (
        "list_test_cases",
        {"test_run_id": "tr1"},
        "GET",
        "/test-runs/tr1/test-cases",
        None,
        [{"id": "tc1"}],
        "test_cases",
        None,
    ),
    (
        "list_test_nodes",
        {"test_run_id": "tr1"},
        "GET",
        "/test-runs/tr1/test-nodes",
        None,
        [{"id": "tn1"}],
        "test_nodes",
        None,
    ),
]


@pytest.mark.parametrize(
    "name,params,method,path,json_body,response,key,query",
    PIPELINE_CASES,
    ids=[c[0] for c in PIPELINE_CASES],
)
def test_pipeline_routes(name, params, method, path, json_body, response, key, query):
    assert (
        _run_route_case(name, params, method, path, json_body, response, key, query)
        == response
    )


class TestPipelineExtras:
    def test_pipeline_config_vars_are_masked(self):
        session = fake_session([FakeResponse(200, json_body={"TOKEN": "abcdefgh1234"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.get_pipeline_config_vars",
            {"pipeline": "p1", "stage": "test"},
            _credentials(),
        )
        assert session.request.call_args.args[1].endswith(
            "/pipelines/p1/stage/test/config-vars"
        )
        assert out["config_vars"] == {"TOKEN": "***1234"}

    def test_update_pipeline_config_vars_sends_map_and_masks(self):
        session = fake_session(
            [FakeResponse(200, json_body={"TOKEN": "new-secret-value"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.update_pipeline_config_vars",
            {
                "pipeline": "p1",
                "stage": "review",
                "vars": {"TOKEN": "new-secret-value", "OLD": None},
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == (
            "PATCH",
            API_BASE + "/pipelines/p1/stage/review/config-vars",
        )
        assert call.kwargs["json"] == {"TOKEN": "new-secret-value", "OLD": None}
        assert out["config_vars"] == {"TOKEN": "***alue"}

    def test_update_pipeline_config_vars_rejects_non_object(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "heroku.update_pipeline_config_vars",
                {"pipeline": "p1", "stage": "test", "vars": "A=1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_promotion_with_release_and_empty_targets(self):
        session = fake_session([FakeResponse(201, json_body={"id": "pr1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "heroku.create_pipeline_promotion",
            {
                "pipeline": "p1",
                "source_app_id": "s",
                "source_release_id": "r1",
                "target_app_ids": ["t"],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["source"] == {"app": {"id": "s"}, "release": {"id": "r1"}}
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "heroku.create_pipeline_promotion",
                {"pipeline": "p1", "source_app_id": "s", "target_app_ids": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- enterprise accounts ---------------------------------------------------

ENTERPRISE_CASES = [
    (
        "list_enterprise_accounts",
        {},
        "GET",
        "/enterprise-accounts",
        None,
        [{"id": "e1"}],
        "enterprise_accounts",
        None,
    ),
    (
        "get_enterprise_account",
        {"enterprise_account": "e1"},
        "GET",
        "/enterprise-accounts/e1",
        None,
        {"id": "e1"},
        "enterprise_account",
        None,
    ),
    (
        "update_enterprise_account",
        {"enterprise_account": "e1", "required_email_domains": ["example.com"]},
        "PATCH",
        "/enterprise-accounts/e1",
        {"required_email_domains": ["example.com"]},
        {"id": "e1"},
        "enterprise_account",
        None,
    ),
    (
        "list_enterprise_members",
        {"enterprise_account": "e1"},
        "GET",
        "/enterprise-accounts/e1/members",
        None,
        [{"id": "m1"}],
        "members",
        None,
    ),
    (
        "add_enterprise_member",
        {"enterprise_account": "e1", "user": "u@example.com", "permissions": ["view"]},
        "POST",
        "/enterprise-accounts/e1/members",
        {"user": "u@example.com", "permissions": ["view"]},
        {"id": "m1"},
        "member",
        None,
    ),
    (
        "update_enterprise_member",
        {"enterprise_account": "e1", "member": "m1", "permissions": ["view", "manage"]},
        "PATCH",
        "/enterprise-accounts/e1/members/m1",
        {"permissions": ["view", "manage"]},
        {"id": "m1"},
        "member",
        None,
    ),
    (
        "remove_enterprise_member",
        {"enterprise_account": "e1", "member": "m1"},
        "DELETE",
        "/enterprise-accounts/e1/members/m1",
        None,
        {"id": "m1"},
        "member",
        None,
    ),
    (
        "get_enterprise_daily_usage",
        {"enterprise_account": "e1", "start": "2026-10-01", "end": "2026-10-07"},
        "GET",
        "/enterprise-accounts/e1/usage/daily",
        None,
        [{"date": "2026-10-01"}],
        "usage",
        {"start": "2026-10-01", "end": "2026-10-07"},
    ),
    (
        "get_enterprise_monthly_usage",
        {"enterprise_account": "e1", "start": "2026-01"},
        "GET",
        "/enterprise-accounts/e1/usage/monthly",
        None,
        [{"month": "2026-01"}],
        "usage",
        {"start": "2026-01"},
    ),
    (
        "list_enterprise_archives",
        {"enterprise_account": "e1"},
        "GET",
        "/enterprise-accounts/e1/archives",
        None,
        [{"month": "03"}],
        "archives",
        None,
    ),
    (
        "get_enterprise_archive",
        {"enterprise_account": "e1", "year": 2026, "month": "03"},
        "GET",
        "/enterprise-accounts/e1/archives/2026/03",
        None,
        {"url": "https://s3/x"},
        "archive",
        None,
    ),
    (
        "list_enterprise_events",
        {"enterprise_account": "e1", "day": "2026-10-01", "order": "desc"},
        "GET",
        "/enterprise-accounts/e1/events",
        None,
        [{"id": "ev1"}],
        "events",
        {"day": "2026-10-01", "order": "desc"},
    ),
]


@pytest.mark.parametrize(
    "name,params,method,path,json_body,response,key,query",
    ENTERPRISE_CASES,
    ids=[c[0] for c in ENTERPRISE_CASES],
)
def test_enterprise_routes(name, params, method, path, json_body, response, key, query):
    assert (
        _run_route_case(name, params, method, path, json_body, response, key, query)
        == response
    )


def test_enterprise_usage_requires_start():
    session = fake_session([])
    adapter = _adapter_with(session)
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(
            "heroku.get_enterprise_daily_usage",
            {"enterprise_account": "e1"},
            _credentials(),
        )
    assert exc.value.code == BAD_REQUEST


# ---- teams -----------------------------------------------------------------

TEAM_CASES = [
    ("list_teams", {}, "GET", "/teams", None, [{"name": "acme"}], "teams", None),
    (
        "get_team",
        {"team": "acme"},
        "GET",
        "/teams/acme",
        None,
        {"name": "acme"},
        "team",
        None,
    ),
    (
        "create_team",
        {"name": "acme"},
        "POST",
        "/teams",
        {"name": "acme"},
        {"name": "acme"},
        "team",
        None,
    ),
    (
        "update_team",
        {"team": "acme", "default": True},
        "PATCH",
        "/teams/acme",
        {"default": True},
        {"name": "acme"},
        "team",
        None,
    ),
    (
        "delete_team",
        {"team": "acme"},
        "DELETE",
        "/teams/acme",
        None,
        {"name": "acme"},
        "team",
        None,
    ),
    (
        "list_enterprise_teams",
        {"enterprise_account": "e1"},
        "GET",
        "/enterprise-accounts/e1/teams",
        None,
        [{"name": "acme"}],
        "teams",
        None,
    ),
    (
        "create_enterprise_team",
        {"enterprise_account": "e1", "name": "ops"},
        "POST",
        "/enterprise-accounts/e1/teams",
        {"name": "ops"},
        {"name": "ops"},
        "team",
        None,
    ),
    (
        "list_team_apps",
        {"team": "acme"},
        "GET",
        "/teams/acme/apps",
        None,
        [{"name": "a"}],
        "apps",
        None,
    ),
    (
        "create_team_app",
        {"name": "a", "team": "acme", "space": "prod", "internal_routing": True},
        "POST",
        "/teams/apps",
        {"name": "a", "team": "acme", "space": "prod", "internal_routing": True},
        {"name": "a"},
        "app",
        None,
    ),
    (
        "get_team_app",
        {"app": "a"},
        "GET",
        "/teams/apps/a",
        None,
        {"name": "a"},
        "app",
        None,
    ),
    (
        "lock_team_app",
        {"app": "a", "locked": True},
        "PATCH",
        "/teams/apps/a",
        {"locked": True},
        {"locked": True},
        "app",
        None,
    ),
    (
        "transfer_team_app",
        {"app": "a", "owner": "other-team"},
        "PATCH",
        "/teams/apps/a",
        {"owner": "other-team"},
        {"name": "a"},
        "app",
        None,
    ),
    (
        "list_team_app_collaborators",
        {"app": "a"},
        "GET",
        "/teams/apps/a/collaborators",
        None,
        [{"id": "c"}],
        "collaborators",
        None,
    ),
    (
        "get_team_app_collaborator",
        {"app": "a", "collaborator": "c"},
        "GET",
        "/teams/apps/a/collaborators/c",
        None,
        {"id": "c"},
        "collaborator",
        None,
    ),
    (
        "add_team_app_collaborator",
        {"app": "a", "user": "u@example.com", "permissions": ["view", "deploy"]},
        "POST",
        "/teams/apps/a/collaborators",
        {"user": "u@example.com", "permissions": ["view", "deploy"]},
        {"id": "c"},
        "collaborator",
        None,
    ),
    (
        "update_team_app_collaborator",
        {"app": "a", "collaborator": "c", "permissions": ["view"]},
        "PATCH",
        "/teams/apps/a/collaborators/c",
        {"permissions": ["view"]},
        {"id": "c"},
        "collaborator",
        None,
    ),
    (
        "remove_team_app_collaborator",
        {"app": "a", "collaborator": "c"},
        "DELETE",
        "/teams/apps/a/collaborators/c",
        None,
        {"id": "c"},
        "collaborator",
        None,
    ),
    (
        "list_team_app_permissions",
        {},
        "GET",
        "/teams/permissions",
        None,
        [{"name": "view"}],
        "permissions",
        None,
    ),
    (
        "list_team_members",
        {"team": "acme"},
        "GET",
        "/teams/acme/members",
        None,
        [{"email": "u"}],
        "members",
        None,
    ),
    (
        "add_team_member",
        {"team": "acme", "email": "u@example.com", "role": "member"},
        "POST",
        "/teams/acme/members",
        {"email": "u@example.com", "role": "member"},
        {"email": "u@example.com"},
        "member",
        None,
    ),
    (
        "set_team_member",
        {"team": "acme", "email": "u@example.com", "role": "admin"},
        "PUT",
        "/teams/acme/members",
        {"email": "u@example.com", "role": "admin"},
        {"email": "u@example.com"},
        "member",
        None,
    ),
    (
        "update_team_member",
        {
            "team": "acme",
            "email": "u@example.com",
            "role": "viewer",
            "federated": False,
        },
        "PATCH",
        "/teams/acme/members",
        {"email": "u@example.com", "role": "viewer", "federated": False},
        {"email": "u@example.com"},
        "member",
        None,
    ),
    (
        "remove_team_member",
        {"team": "acme", "member": "u@example.com"},
        "DELETE",
        "/teams/acme/members/u%40example.com",
        None,
        {"email": "u"},
        "member",
        None,
    ),
    (
        "list_team_member_apps",
        {"team": "acme", "member": "m1"},
        "GET",
        "/teams/acme/members/m1/apps",
        None,
        [{"name": "a"}],
        "apps",
        None,
    ),
    (
        "list_team_invitations",
        {"team": "acme"},
        "GET",
        "/teams/acme/invitations",
        None,
        [{"id": "i1"}],
        "invitations",
        None,
    ),
    (
        "create_team_invitation",
        {"team": "acme", "email": "n@example.com", "role": "member"},
        "PUT",
        "/teams/acme/invitations",
        {"email": "n@example.com", "role": "member"},
        {"id": "i1"},
        "invitation",
        None,
    ),
    (
        "revoke_team_invitation",
        {"team": "acme", "invitation": "i1"},
        "DELETE",
        "/teams/acme/invitations/i1",
        None,
        {"id": "i1"},
        "invitation",
        None,
    ),
    (
        "get_team_invitation",
        {"invitation_token": "tok"},
        "GET",
        "/teams/invitations/tok",
        None,
        {"id": "i1"},
        "invitation",
        None,
    ),
    (
        "accept_team_invitation",
        {"invitation_token": "tok"},
        "POST",
        "/teams/invitations/tok/accept",
        None,
        {"email": "n"},
        "member",
        None,
    ),
    (
        "list_team_invoices",
        {"team": "acme"},
        "GET",
        "/teams/acme/invoices",
        None,
        [{"number": 1}],
        "invoices",
        None,
    ),
    (
        "get_team_invoice",
        {"team": "acme", "invoice": 1},
        "GET",
        "/teams/acme/invoices/1",
        None,
        {"number": 1},
        "invoice",
        None,
    ),
    (
        "get_team_daily_usage",
        {"team": "acme", "start": "2026-10-01"},
        "GET",
        "/teams/acme/usage/daily",
        None,
        [{"date": "2026-10-01"}],
        "usage",
        {"start": "2026-10-01"},
    ),
    (
        "get_team_monthly_usage",
        {"team": "acme", "start": "2026-01", "end": "2026-03"},
        "GET",
        "/teams/acme/usage/monthly",
        None,
        [{"month": "2026-01"}],
        "usage",
        {"start": "2026-01", "end": "2026-03"},
    ),
    (
        "get_team_delinquency",
        {"team": "acme"},
        "GET",
        "/teams/acme/delinquency",
        None,
        {"scheduled_suspension_time": None},
        "delinquency",
        None,
    ),
    (
        "list_team_features",
        {"team": "acme"},
        "GET",
        "/teams/acme/features",
        None,
        [{"name": "f"}],
        "features",
        None,
    ),
    (
        "get_team_feature",
        {"team": "acme", "feature": "f"},
        "GET",
        "/teams/acme/features/f",
        None,
        {"name": "f"},
        "feature",
        None,
    ),
    (
        "get_team_preferences",
        {"team": "acme"},
        "GET",
        "/teams/acme/preferences",
        None,
        {"addons-controls": False},
        "preferences",
        None,
    ),
    (
        "update_team_preferences",
        {"team": "acme", "addons_controls": True},
        "PATCH",
        "/teams/acme/preferences",
        {"addons-controls": True},
        {"addons-controls": True},
        "preferences",
        None,
    ),
    (
        "list_team_spaces",
        {"team": "acme"},
        "GET",
        "/teams/acme/spaces",
        None,
        [{"name": "prod"}],
        "spaces",
        None,
    ),
    (
        "list_team_permissions",
        {"team": "acme"},
        "GET",
        "/teams/acme/permissions",
        None,
        [{"type": "app"}],
        "permissions",
        None,
    ),
    (
        "list_team_identity_providers",
        {"team": "acme"},
        "GET",
        "/teams/acme/identity-providers",
        None,
        [{"id": "idp"}],
        "identity_providers",
        None,
    ),
    (
        "create_team_identity_provider",
        {
            "team": "acme",
            "certificate": "PEM",
            "entity_id": "ent",
            "sso_target_url": "https://sso",
        },
        "POST",
        "/teams/acme/identity-providers",
        {"certificate": "PEM", "entity_id": "ent", "sso_target_url": "https://sso"},
        {"id": "idp"},
        "identity_provider",
        None,
    ),
    (
        "update_team_identity_provider",
        {"team": "acme", "identity_provider": "idp", "slo_target_url": "https://slo"},
        "PATCH",
        "/teams/acme/identity-providers/idp",
        {"slo_target_url": "https://slo"},
        {"id": "idp"},
        "identity_provider",
        None,
    ),
    (
        "delete_team_identity_provider",
        {"team": "acme", "identity_provider": "idp"},
        "DELETE",
        "/teams/acme/identity-providers/idp",
        None,
        {"id": "idp"},
        "identity_provider",
        None,
    ),
    (
        "list_team_addons",
        {"team": "acme"},
        "GET",
        "/teams/acme/addons",
        None,
        [{"id": "ad"}],
        "addons",
        None,
    ),
    (
        "list_team_allowed_addon_services",
        {"team": "acme"},
        "GET",
        "/teams/acme/allowed-addon-services",
        None,
        [{"id": "al"}],
        "allowed_addon_services",
        None,
    ),
    (
        "add_team_allowed_addon_service",
        {"team": "acme", "addon_service": "heroku-redis"},
        "POST",
        "/teams/acme/allowed-addon-services",
        {"addon_service": "heroku-redis"},
        [{"id": "al"}],
        "allowed_addon_services",
        None,
    ),
    (
        "remove_team_allowed_addon_service",
        {"team": "acme", "allowed_addon_service": "al"},
        "DELETE",
        "/teams/acme/allowed-addon-services/al",
        None,
        {"id": "al"},
        "allowed_addon_service",
        None,
    ),
    (
        "list_team_pipeline_couplings",
        {"team": "acme"},
        "GET",
        "/teams/acme/pipeline-couplings",
        None,
        [{"id": "c"}],
        "couplings",
        None,
    ),
    (
        "list_team_generations",
        {"team": "acme"},
        "GET",
        "/teams/acme/available-generations",
        None,
        [{"name": "fir"}],
        "generations",
        None,
    ),
]


@pytest.mark.parametrize(
    "name,params,method,path,json_body,response,key,query",
    TEAM_CASES,
    ids=[c[0] for c in TEAM_CASES],
)
def test_team_routes(name, params, method, path, json_body, response, key, query):
    assert (
        _run_route_case(name, params, method, path, json_body, response, key, query)
        == response
    )


def test_create_team_never_sends_payment_fields():
    session = fake_session([FakeResponse(201, json_body={"name": "acme"})])
    adapter = _adapter_with(session)
    adapter.execute(
        "heroku.create_team",
        {"name": "acme", "card_number": "4111111111111111", "cvv": "123"},
        _credentials(),
    )
    assert session.request.call_args.kwargs["json"] == {"name": "acme"}


# ---- private spaces and networking -----------------------------------------

SPACE_CASES = [
    ("list_spaces", {}, "GET", "/spaces", None, [{"name": "prod"}], "spaces", None),
    (
        "get_space",
        {"space": "prod"},
        "GET",
        "/spaces/prod",
        None,
        {"name": "prod"},
        "space",
        None,
    ),
    (
        "create_space",
        {"name": "prod", "team": "acme", "region": "virginia", "shield": True},
        "POST",
        "/spaces",
        {"name": "prod", "team": "acme", "region": "virginia", "shield": True},
        {"name": "prod"},
        "space",
        None,
    ),
    (
        "update_space",
        {"space": "prod", "name": "live"},
        "PATCH",
        "/spaces/prod",
        {"name": "live"},
        {"name": "live"},
        "space",
        None,
    ),
    (
        "delete_space",
        {"space": "prod"},
        "DELETE",
        "/spaces/prod",
        None,
        {"name": "prod"},
        "space",
        None,
    ),
    (
        "transfer_space",
        {"space": "prod", "new_owner": "other"},
        "POST",
        "/spaces/prod/transfer",
        {"new_owner": "other"},
        {"name": "prod"},
        "space",
        None,
    ),
    (
        "list_space_members",
        {"space": "prod"},
        "GET",
        "/spaces/prod/members",
        None,
        [{"id": "m"}],
        "members",
        None,
    ),
    (
        "get_space_member",
        {"space": "prod", "user": "u1"},
        "GET",
        "/spaces/prod/members/u1",
        None,
        {"id": "m"},
        "member",
        None,
    ),
    (
        "update_space_member",
        {"space": "prod", "user": "u1", "permissions": ["create_apps"]},
        "PATCH",
        "/spaces/prod/members/u1",
        {"permissions": [{"name": "create_apps"}]},
        {"id": "m"},
        "member",
        None,
    ),
    (
        "get_space_nat",
        {"space": "prod"},
        "GET",
        "/spaces/prod/nat",
        None,
        {"sources": ["1.2.3.4"]},
        "nat",
        None,
    ),
    (
        "get_space_topology",
        {"space": "prod"},
        "GET",
        "/spaces/prod/topology",
        None,
        {"apps": []},
        "topology",
        None,
    ),
    (
        "get_space_inbound_ruleset",
        {"space": "prod"},
        "GET",
        "/spaces/prod/inbound-ruleset",
        None,
        {"id": "rs"},
        "inbound_ruleset",
        None,
    ),
    (
        "list_space_inbound_rulesets",
        {"space": "prod"},
        "GET",
        "/spaces/prod/inbound-rulesets",
        None,
        [{"id": "rs"}],
        "inbound_rulesets",
        None,
    ),
    (
        "get_space_inbound_ruleset_version",
        {"space": "prod", "ruleset_id": "rs"},
        "GET",
        "/spaces/prod/inbound-rulesets/rs",
        None,
        {"id": "rs"},
        "inbound_ruleset",
        None,
    ),
    (
        "update_space_inbound_ruleset",
        {"space": "prod", "rules": [{"action": "allow", "source": "10.0.0.0/8"}]},
        "PUT",
        "/spaces/prod/inbound-ruleset",
        {"rules": [{"action": "allow", "source": "10.0.0.0/8"}]},
        {"id": "rs2"},
        "inbound_ruleset",
        None,
    ),
    (
        "get_space_peering_info",
        {"space": "prod"},
        "GET",
        "/spaces/prod/peering-info",
        None,
        {"aws_account_id": "1"},
        "peering_info",
        None,
    ),
    (
        "list_space_peerings",
        {"space": "prod"},
        "GET",
        "/spaces/prod/peerings",
        None,
        [{"pcx_id": "pcx-1"}],
        "peerings",
        None,
    ),
    (
        "get_space_peering",
        {"space": "prod", "pcx_id": "pcx-1"},
        "GET",
        "/spaces/prod/peerings/pcx-1",
        None,
        {"pcx_id": "pcx-1"},
        "peering",
        None,
    ),
    (
        "accept_space_peering",
        {"space": "prod", "pcx_id": "pcx-1"},
        "POST",
        "/spaces/prod/peerings/pcx-1/actions/accept",
        None,
        {"pcx_id": "pcx-1"},
        "peering",
        None,
    ),
    (
        "delete_space_peering",
        {"space": "prod", "pcx_id": "pcx-1"},
        "DELETE",
        "/spaces/prod/peerings/pcx-1",
        None,
        {"pcx_id": "pcx-1"},
        "peering",
        None,
    ),
    (
        "create_vpn_connection",
        {
            "space": "prod",
            "name": "office",
            "public_ip": "35.1.1.1",
            "routable_cidrs": ["172.16.0.0/16"],
        },
        "POST",
        "/spaces/prod/vpn-connections",
        {
            "name": "office",
            "public_ip": "35.1.1.1",
            "routable_cidrs": ["172.16.0.0/16"],
        },
        {"id": "v1"},
        "vpn_connection",
        None,
    ),
    (
        "update_vpn_connection",
        {"space": "prod", "vpn_connection": "v1", "routable_cidrs": ["172.17.0.0/16"]},
        "PATCH",
        "/spaces/prod/vpn-connections/v1",
        {"routable_cidrs": ["172.17.0.0/16"]},
        {"id": "v1"},
        "vpn_connection",
        None,
    ),
    (
        "delete_vpn_connection",
        {"space": "prod", "vpn_connection": "v1"},
        "DELETE",
        "/spaces/prod/vpn-connections/v1",
        None,
        {"id": "v1"},
        "vpn_connection",
        None,
    ),
    (
        "list_space_telemetry_drains",
        {"space": "prod"},
        "GET",
        "/spaces/prod/telemetry-drains",
        None,
        [{"id": "t"}],
        "telemetry_drains",
        None,
    ),
]


@pytest.mark.parametrize(
    "name,params,method,path,json_body,response,key,query",
    SPACE_CASES,
    ids=[c[0] for c in SPACE_CASES],
)
def test_space_routes(name, params, method, path, json_body, response, key, query):
    assert (
        _run_route_case(name, params, method, path, json_body, response, key, query)
        == response
    )


class TestSpaceExtras:
    def test_vpn_pre_shared_keys_are_removed(self):
        vpn = {
            "id": "v1",
            "tunnels": [
                {"ip": "52.1.1.1", "pre_shared_key": "psk-secret", "status": "UP"},
                {"ip": "52.1.1.2", "pre_shared_key": "psk-secret-2", "status": "UP"},
            ],
        }
        session = fake_session([FakeResponse(200, json_body=[vpn])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.list_vpn_connections", {"space": "prod"}, _credentials()
        )
        assert session.request.call_args.args[1].endswith(
            "/spaces/prod/vpn-connections"
        )
        assert out["vpn_connections"][0]["tunnels"] == [
            {"ip": "52.1.1.1", "status": "UP"},
            {"ip": "52.1.1.2", "status": "UP"},
        ]

    def test_get_vpn_connection_removes_keys(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "v1", "tunnels": [{"pre_shared_key": "x"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "heroku.get_vpn_connection",
            {"space": "prod", "vpn_connection": "v1"},
            _credentials(),
        )
        assert out["vpn_connection"]["tunnels"] == [{}]

    def test_update_space_member_rejects_non_list(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "heroku.update_space_member",
                {"space": "prod", "user": "u", "permissions": "create_apps"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_inbound_rules_must_be_list(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "heroku.update_space_inbound_ruleset",
                {"space": "prod", "rules": {"action": "allow"}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
