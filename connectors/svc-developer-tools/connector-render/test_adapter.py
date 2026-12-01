"""Tests for the Render adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, RenderAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> RenderAdapter:
    adapter = RenderAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"api_key": "rnd-test-key"}


def _call(session, index: int = 0):
    return session.request.call_args_list[index]


# ---- request plumbing ------------------------------------------------------


class TestPlumbing:
    def test_sends_bearer_header(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("render.list_owners", {}, _credentials())
        headers = _call(session).kwargs["headers"]
        assert headers["Authorization"] == "Bearer rnd-test-key"
        assert headers["Accept"] == "application/json"

    def test_accepts_access_token_alias(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("render.list_owners", {}, {"access_token": "alias"})
        assert _call(session).kwargs["headers"]["Authorization"] == "Bearer alias"

    def test_missing_credentials_raises_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("render.list_owners", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability_raises(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("render.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_401_maps_to_invalid_token(self):
        adapter = _adapter_with(fake_session([FakeResponse(401, json_body={})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("render.list_owners", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_maps_to_not_found(self):
        adapter = _adapter_with(fake_session([FakeResponse(404, json_body={})]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "render.get_service", {"service_id": "srv-x"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND

    def test_429_maps_to_rate_limited(self):
        adapter = _adapter_with(fake_session([FakeResponse(429, json_body={})] * 4))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("render.list_owners", {}, _credentials())
        assert exc.value.code == RATE_LIMITED

    def test_5xx_maps_to_upstream_error(self):
        adapter = _adapter_with(fake_session([FakeResponse(503, json_body={})] * 4))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("render.list_owners", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR


# ---- verify ----------------------------------------------------------------


class TestVerify:
    def test_verify_issues_one_list_owners_request(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is True
        assert out["verified_capability_id"] == "render.list_owners"
        assert session.request.call_count == 1
        method, url = _call(session).args
        assert method == "GET"
        assert url == f"{API_BASE}/owners"
        assert _call(session).kwargs["params"]["limit"] == 1

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is False
        assert out["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_missing_credential_reports_upstream_not_bad_request(self):
        adapter = _adapter_with(fake_session([]))
        out = adapter.verify({})
        assert out["verified"] is False
        assert out["error_code"] == UPSTREAM_ERROR

    def test_probe_capability_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "render.list_owners"
        )
        assert not cap.get("destructive", False)


# ---- pagination / unwrap ---------------------------------------------------


class TestPagination:
    def test_list_unwraps_envelope_and_surfaces_cursor(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"service": {"id": "srv-1", "name": "a"}, "cursor": "c1"},
                        {"service": {"id": "srv-2", "name": "b"}, "cursor": "c2"},
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("render.list_services", {}, _credentials())
        assert [s["id"] for s in out["services"]] == ["srv-1", "srv-2"]
        assert out["next_cursor"] == "c2"

    def test_list_passes_limit_and_filters_as_query(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "render.list_services",
            {"limit": 50, "cursor": "abc", "type": "web_service"},
            _credentials(),
        )
        params = _call(session).kwargs["params"]
        assert params["limit"] == 50
        assert params["cursor"] == "abc"
        assert params["type"] == "web_service"

    def test_empty_list_has_null_cursor(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        out = adapter.execute("render.list_services", {}, _credentials())
        assert out["services"] == []
        assert out["next_cursor"] is None


# ---- services --------------------------------------------------------------


class TestServices:
    def test_get_service(self):
        session = fake_session([FakeResponse(200, json_body={"id": "srv-1"})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "render.get_service", {"service_id": "srv-1"}, _credentials()
        )
        assert out["service"]["id"] == "srv-1"
        method, url = _call(session).args
        assert method == "GET" and url.endswith("/services/srv-1")

    def test_scale_sends_num_instances(self):
        session = fake_session([FakeResponse(200, json_body={"id": "srv-1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "render.scale_service",
            {"service_id": "srv-1", "num_instances": 3},
            _credentials(),
        )
        assert _call(session).kwargs["json"] == {"numInstances": 3}

    def test_resume_service(self):
        session = fake_session([FakeResponse(200, json_body=None)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "render.resume_service", {"service_id": "srv-1"}, _credentials()
        )
        assert out == {"resumed": True, "service_id": "srv-1"}

    def test_create_service_requires_object_spec(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("render.create_service", {"spec": "nope"}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- deploys ---------------------------------------------------------------


class TestDeploys:
    def test_trigger_deploy_passes_optional_fields(self):
        session = fake_session([FakeResponse(201, json_body={"id": "dep-1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "render.trigger_deploy",
            {"service_id": "srv-1", "clearCache": "clear", "commitId": "abc123"},
            _credentials(),
        )
        body = _call(session).kwargs["json"]
        assert body == {"clearCache": "clear", "commitId": "abc123"}

    def test_trigger_deploy_passes_build_id_and_deploy_mode(self):
        session = fake_session(
            [
                FakeResponse(201, json_body={"id": "dep-1"}),
                FakeResponse(201, json_body={"id": "dep-2"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "render.trigger_deploy",
            {"service_id": "srv-1", "buildId": "bld-1"},
            _credentials(),
        )
        adapter.execute(
            "render.trigger_deploy",
            {"service_id": "srv-1", "deployMode": "deploy_only"},
            _credentials(),
        )
        assert _call(session, 0).kwargs["json"] == {"buildId": "bld-1"}
        assert _call(session, 1).kwargs["json"] == {"deployMode": "deploy_only"}

    def test_rollback_posts_to_service_rollback_with_deploy_id(self):
        session = fake_session([FakeResponse(201, json_body={"id": "dep-2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "render.rollback_deploy",
            {"service_id": "srv-1", "deploy_id": "dep-1"},
            _credentials(),
        )
        method, url = _call(session).args
        assert method == "POST" and url.endswith("/services/srv-1/rollback")
        assert _call(session).kwargs["json"] == {"deployId": "dep-1"}


# ---- env vars / secret files (scrubbing) -----------------------------------


class TestEnvScrubbing:
    def test_list_env_vars_masks_values(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"envVar": {"key": "API_KEY", "value": "supersecret"}},
                        {"envVar": {"key": "SHORT", "value": "ab"}},
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "render.list_env_vars", {"service_id": "srv-1"}, _credentials()
        )
        vals = {e["key"]: e["value"] for e in out["env_vars"]}
        assert vals["API_KEY"] == "***cret"
        assert vals["SHORT"] == "***"

    def test_update_env_vars_uses_put_and_masks_response(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"envVar": {"key": "API_KEY", "value": "newsecret"}}],
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "render.update_env_vars",
            {
                "service_id": "srv-1",
                "env_vars": [{"key": "API_KEY", "value": "newsecret"}],
            },
            _credentials(),
        )
        method, url = _call(session).args
        assert method == "PUT" and url.endswith("/services/srv-1/env-vars")
        assert out["env_vars"][0]["value"] == "***cret"

    def test_update_env_vars_rejects_non_list(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "render.update_env_vars",
                {"service_id": "srv-1", "env_vars": {"k": "v"}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_secret_files_drops_content(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"secretFile": {"name": "cert.pem", "content": "-----BEGIN..."}}
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "render.list_secret_files", {"service_id": "srv-1"}, _credentials()
        )
        assert out["secret_files"][0]["name"] == "cert.pem"
        assert "content" not in out["secret_files"][0]


# ---- env groups (scrubbing) ------------------------------------------------


class TestEnvGroups:
    def test_get_env_group_masks_vars_and_drops_secret_content(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "evg-1",
                        "name": "shared",
                        "envVars": [{"key": "TOKEN", "value": "longsecret"}],
                        "secretFiles": [{"name": "f", "content": "secret-bytes"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "render.get_env_group", {"env_group_id": "evg-1"}, _credentials()
        )
        eg = out["env_group"]
        assert eg["envVars"][0]["value"] == "***cret"
        assert "content" not in eg["secretFiles"][0]
        assert eg["name"] == "shared"

    def test_link_env_group(self):
        session = fake_session([FakeResponse(200, json_body=None)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "render.link_env_group",
            {"env_group_id": "evg-1", "service_id": "srv-1"},
            _credentials(),
        )
        method, url = _call(session).args
        assert method == "POST"
        assert url.endswith("/env-groups/evg-1/services/srv-1")
        assert out["link"]["service_id"] == "srv-1"


# ---- connection info (scrubbing) -------------------------------------------


class TestConnectionInfo:
    def test_postgres_connection_masks_secrets(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "externalConnectionString": "postgres://u:passw0rd@host/db",
                        "internalConnectionString": "postgres://u:passw0rd@internal/db",
                        "psqlCommand": "psql postgres://u:passw0rd@host/db",
                        "password": "passw0rd",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "render.get_postgres_connection", {"postgres_id": "dpg-1"}, _credentials()
        )
        ci = out["connection_info"]
        assert "passw0rd" not in str(ci)
        assert ci["externalConnectionString"].startswith("***")

    def test_key_value_connection_masks_secrets(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "externalConnectionString": "rediss://u:secret@host:6379",
                        "cliCommand": "redis-cli -u rediss://u:secret@host:6379",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "render.get_key_value_connection",
            {"key_value_id": "red-1"},
            _credentials(),
        )
        assert "secret" not in str(out["connection_info"])


# ---- disks -----------------------------------------------------------------


class TestDisks:
    def test_add_disk_requires_mount_path(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "render.add_disk",
                {"serviceId": "srv-1", "name": "data"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_disk_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("render.update_disk", {"disk_id": "dsk-1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_add_disk_builds_body(self):
        session = fake_session([FakeResponse(201, json_body={"id": "dsk-1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "render.add_disk",
            {
                "serviceId": "srv-1",
                "name": "data",
                "mountPath": "/var/data",
                "sizeGB": 5,
            },
            _credentials(),
        )
        assert _call(session).kwargs["json"] == {
            "serviceId": "srv-1",
            "name": "data",
            "mountPath": "/var/data",
            "sizeGB": 5,
        }


# ---- jobs / metrics --------------------------------------------------------


class TestJobsAndMetrics:
    def test_run_job_requires_start_command(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("render.run_job", {"service_id": "srv-1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_metrics_passes_resource_and_path(self):
        session = fake_session([FakeResponse(200, json_body=[{"value": 1}])])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "render.get_metrics",
            {
                "metric": "cpu",
                "resource": ["srv-1"],
                "startTime": "2026-06-17T00:00:00Z",
            },
            _credentials(),
        )
        method, url = _call(session).args
        assert method == "GET" and url.endswith("/metrics/cpu")
        params = _call(session).kwargs["params"]
        assert params["resource"] == ["srv-1"]
        assert out["metric"] == "cpu"


# ---- capability coverage ---------------------------------------------------


def test_every_declared_capability_has_a_handler():
    from capabilities import CAPABILITIES

    adapter = RenderAdapter()
    declared = {c["capability_id"] for c in CAPABILITIES}
    # Reach into execute() by routing a known-unknown to confirm the map keys
    # line up with the declarations. We assert each declared id is dispatchable
    # by checking it is not the "unknown capability" path.
    for cid in declared:
        try:
            adapter.execute(cid, {}, {})
        except ExecutionError as e:
            assert e.message != f"unknown capability: {cid}", cid


# ---- request shape for every endpoint added beyond the core set ------------

_OBJ = {"id": "x-1", "name": "n"}
_ENV_GROUP = {"id": "evg-1", "envVars": [], "secretFiles": []}

# (capability, params, upstream body, method, path, json body, query subset,
#  result key)
REQUEST_CASES = [
    # services
    (
        "list_instances",
        {"service_id": "srv-1"},
        [{"id": "i-1"}],
        "GET",
        "/services/srv-1/instances",
        None,
        None,
        "instances",
    ),
    (
        "list_service_events",
        {"service_id": "srv-1", "type": ["deploy_ended"], "limit": 5},
        [{"event": {"id": "evt-1"}, "cursor": "c"}],
        "GET",
        "/services/srv-1/events",
        None,
        {"type": ["deploy_ended"], "limit": 5},
        "events",
    ),
    (
        "get_event",
        {"event_id": "evt-1"},
        {"id": "evt-1"},
        "GET",
        "/events/evt-1",
        None,
        None,
        "event",
    ),
    (
        "get_outbound_ips",
        {"service_id": "srv-1"},
        {"type": "shared", "ips": []},
        "GET",
        "/services/srv-1/outbound-ips",
        None,
        None,
        "outbound_ips",
    ),
    (
        "purge_cache",
        {"service_id": "srv-1"},
        None,
        "POST",
        "/services/srv-1/cache/purge",
        None,
        None,
        "purged",
    ),
    (
        "preview_service",
        {"service_id": "srv-1", "imagePath": "docker.io/a:b", "plan": "starter"},
        {"service": _OBJ},
        "POST",
        "/services/srv-1/preview",
        {"imagePath": "docker.io/a:b", "plan": "starter"},
        None,
        "preview",
    ),
    (
        "update_autoscaling",
        {
            "service_id": "srv-1",
            "enabled": True,
            "min": 1,
            "max": 3,
            "criteria": {"cpu": {"enabled": True, "percentage": 70}},
        },
        {"enabled": True},
        "PUT",
        "/services/srv-1/autoscaling",
        {
            "enabled": True,
            "min": 1,
            "max": 3,
            "criteria": {"cpu": {"enabled": True, "percentage": 70}},
        },
        None,
        "autoscaling",
    ),
    (
        "delete_autoscaling",
        {"service_id": "srv-1"},
        None,
        "DELETE",
        "/services/srv-1/autoscaling",
        None,
        None,
        "deleted",
    ),
    (
        "run_cron_job",
        {"service_id": "crn-1"},
        {"id": "run-1", "status": "pending"},
        "POST",
        "/cron-jobs/crn-1/runs",
        None,
        None,
        "cron_job_run",
    ),
    (
        "cancel_cron_job_run",
        {"service_id": "crn-1"},
        None,
        "DELETE",
        "/cron-jobs/crn-1/runs",
        None,
        None,
        "canceled",
    ),
    # single env vars / secret files
    (
        "get_env_var",
        {"service_id": "srv-1", "key": "K"},
        {"key": "K", "value": "v"},
        "GET",
        "/services/srv-1/env-vars/K",
        None,
        None,
        "env_var",
    ),
    (
        "set_env_var",
        {"service_id": "srv-1", "key": "K", "value": "v"},
        {"key": "K", "value": "v"},
        "PUT",
        "/services/srv-1/env-vars/K",
        {"value": "v"},
        None,
        "env_var",
    ),
    (
        "delete_env_var",
        {"service_id": "srv-1", "key": "K"},
        None,
        "DELETE",
        "/services/srv-1/env-vars/K",
        None,
        None,
        "deleted",
    ),
    (
        "get_secret_file",
        {"service_id": "srv-1", "name": "f.pem"},
        {"name": "f.pem", "content": "c"},
        "GET",
        "/services/srv-1/secret-files/f.pem",
        None,
        None,
        "secret_file",
    ),
    (
        "set_secret_file",
        {"service_id": "srv-1", "name": "f.pem", "content": "c"},
        {"name": "f.pem", "content": "c"},
        "PUT",
        "/services/srv-1/secret-files/f.pem",
        {"content": "c"},
        None,
        "secret_file",
    ),
    (
        "delete_secret_file",
        {"service_id": "srv-1", "name": "f.pem"},
        None,
        "DELETE",
        "/services/srv-1/secret-files/f.pem",
        None,
        None,
        "deleted",
    ),
    (
        "update_secret_files",
        {"service_id": "srv-1", "secret_files": [{"name": "f", "content": "c"}]},
        [{"secretFile": {"name": "f", "content": "c"}}],
        "PUT",
        "/services/srv-1/secret-files",
        [{"name": "f", "content": "c"}],
        None,
        "secret_files",
    ),
    (
        "get_env_group_env_var",
        {"env_group_id": "evg-1", "key": "K"},
        {"key": "K", "value": "v"},
        "GET",
        "/env-groups/evg-1/env-vars/K",
        None,
        None,
        "env_var",
    ),
    (
        "set_env_group_env_var",
        {"env_group_id": "evg-1", "key": "K", "generateValue": True},
        _ENV_GROUP,
        "PUT",
        "/env-groups/evg-1/env-vars/K",
        {"generateValue": True},
        None,
        "env_group",
    ),
    (
        "delete_env_group_env_var",
        {"env_group_id": "evg-1", "key": "K"},
        None,
        "DELETE",
        "/env-groups/evg-1/env-vars/K",
        None,
        None,
        "deleted",
    ),
    (
        "get_env_group_secret_file",
        {"env_group_id": "evg-1", "name": "f"},
        {"name": "f", "content": "c"},
        "GET",
        "/env-groups/evg-1/secret-files/f",
        None,
        None,
        "secret_file",
    ),
    (
        "set_env_group_secret_file",
        {"env_group_id": "evg-1", "name": "f", "content": "c"},
        _ENV_GROUP,
        "PUT",
        "/env-groups/evg-1/secret-files/f",
        {"content": "c"},
        None,
        "env_group",
    ),
    (
        "delete_env_group_secret_file",
        {"env_group_id": "evg-1", "name": "f"},
        None,
        "DELETE",
        "/env-groups/evg-1/secret-files/f",
        None,
        None,
        "deleted",
    ),
    # headers / routes
    (
        "list_headers",
        {"service_id": "srv-1", "path": ["/*"]},
        [{"header": {"id": "hdr-1"}, "cursor": "c"}],
        "GET",
        "/services/srv-1/headers",
        None,
        {"path": ["/*"]},
        "headers",
    ),
    (
        "add_header",
        {"service_id": "srv-1", "path": "/*", "name": "X-A", "value": "1"},
        {"id": "hdr-1"},
        "POST",
        "/services/srv-1/headers",
        {"path": "/*", "name": "X-A", "value": "1"},
        None,
        "header",
    ),
    (
        "replace_headers",
        {"service_id": "srv-1", "headers": [{"path": "/*", "name": "X", "value": "1"}]},
        [{"id": "hdr-1"}],
        "PUT",
        "/services/srv-1/headers",
        [{"path": "/*", "name": "X", "value": "1"}],
        None,
        "headers",
    ),
    (
        "delete_header",
        {"service_id": "srv-1", "header_id": "hdr-1"},
        None,
        "DELETE",
        "/services/srv-1/headers/hdr-1",
        None,
        None,
        "deleted",
    ),
    (
        "list_routes",
        {"service_id": "srv-1", "type": ["redirect"]},
        [{"route": {"id": "rdr-1"}, "cursor": "c"}],
        "GET",
        "/services/srv-1/routes",
        None,
        {"type": ["redirect"]},
        "routes",
    ),
    (
        "add_route",
        {
            "service_id": "srv-1",
            "type": "redirect",
            "source": "/a",
            "destination": "/b",
            "priority": 0,
        },
        {"id": "rdr-1"},
        "POST",
        "/services/srv-1/routes",
        {"type": "redirect", "source": "/a", "destination": "/b", "priority": 0},
        None,
        "route",
    ),
    (
        "replace_routes",
        {
            "service_id": "srv-1",
            "routes": [{"type": "rewrite", "source": "/a", "destination": "/b"}],
        },
        [{"id": "rdr-1"}],
        "PUT",
        "/services/srv-1/routes",
        [{"type": "rewrite", "source": "/a", "destination": "/b"}],
        None,
        "routes",
    ),
    (
        "update_route_priority",
        {"service_id": "srv-1", "route_id": "rdr-1", "priority": 2},
        {"id": "rdr-1"},
        "PATCH",
        "/services/srv-1/routes/rdr-1",
        {"priority": 2},
        None,
        "route",
    ),
    (
        "delete_route",
        {"service_id": "srv-1", "route_id": "rdr-1"},
        None,
        "DELETE",
        "/services/srv-1/routes/rdr-1",
        None,
        None,
        "deleted",
    ),
    # postgres
    (
        "list_postgres_users",
        {"postgres_id": "dpg-1"},
        [{"username": "app"}],
        "GET",
        "/postgres/dpg-1/credentials",
        None,
        None,
        "users",
    ),
    (
        "create_postgres_user",
        {"postgres_id": "dpg-1", "username": "ro"},
        None,
        "POST",
        "/postgres/dpg-1/credentials",
        {"username": "ro"},
        None,
        "created",
    ),
    (
        "delete_postgres_user",
        {"postgres_id": "dpg-1", "username": "ro"},
        None,
        "DELETE",
        "/postgres/dpg-1/credentials/ro",
        None,
        None,
        "deleted",
    ),
    (
        "list_postgres_exports",
        {"postgres_id": "dpg-1"},
        [{"id": "exp-1"}],
        "GET",
        "/postgres/dpg-1/export",
        None,
        None,
        "exports",
    ),
    (
        "create_postgres_export",
        {"postgres_id": "dpg-1"},
        None,
        "POST",
        "/postgres/dpg-1/export",
        None,
        None,
        "export_started",
    ),
    (
        "failover_postgres",
        {"postgres_id": "dpg-1"},
        None,
        "POST",
        "/postgres/dpg-1/failover",
        None,
        None,
        "failover_started",
    ),
    (
        "get_postgres_recovery",
        {"postgres_id": "dpg-1"},
        {"recoveryStatus": "AVAILABLE"},
        "GET",
        "/postgres/dpg-1/recovery",
        None,
        None,
        "recovery",
    ),
    (
        "recover_postgres",
        {
            "postgres_id": "dpg-1",
            "restoreTime": "2026-10-01T00:00:00Z",
            "restoreName": "r",
        },
        {"id": "dpg-2"},
        "POST",
        "/postgres/dpg-1/recovery",
        {"restoreTime": "2026-10-01T00:00:00Z", "restoreName": "r"},
        None,
        "postgres",
    ),
    (
        "list_postgres_processes",
        {"postgres_id": "dpg-1"},
        {"processes": [{"pid": 1}]},
        "GET",
        "/postgres/dpg-1/query/processes",
        None,
        None,
        "processes",
    ),
    (
        "list_postgres_top_queries",
        {"postgres_id": "dpg-1"},
        {"topQueries": [{"queryId": "q"}]},
        "GET",
        "/postgres/dpg-1/query/top-queries",
        None,
        None,
        "top_queries",
    ),
    (
        "list_postgres_sizes",
        {"postgres_id": "dpg-1"},
        {"sizes": [{"Bytes": 1}]},
        "GET",
        "/postgres/dpg-1/query/sizes",
        None,
        None,
        "sizes",
    ),
    (
        "list_postgres_table_scans",
        {"postgres_id": "dpg-1"},
        {"tableScans": [{"Scans": 1}]},
        "GET",
        "/postgres/dpg-1/query/table-scans",
        None,
        None,
        "table_scans",
    ),
    # disks
    (
        "list_disk_snapshots",
        {"disk_id": "dsk-1"},
        [{"snapshotKey": "k"}],
        "GET",
        "/disks/dsk-1/snapshots",
        None,
        None,
        "snapshots",
    ),
    (
        "restore_disk_snapshot",
        {"disk_id": "dsk-1", "snapshotKey": "k"},
        {"id": "dsk-1"},
        "POST",
        "/disks/dsk-1/snapshots/restore",
        {"snapshotKey": "k"},
        None,
        "disk",
    ),
    # projects / environments
    (
        "list_projects",
        {"ownerId": ["tea-1"], "createdAfter": "2026-01-01T00:00:00Z"},
        [{"project": _OBJ, "cursor": "c"}],
        "GET",
        "/projects",
        None,
        {"ownerId": ["tea-1"], "createdAfter": "2026-01-01T00:00:00Z"},
        "projects",
    ),
    (
        "get_project",
        {"project_id": "prj-1"},
        _OBJ,
        "GET",
        "/projects/prj-1",
        None,
        None,
        "project",
    ),
    (
        "create_project",
        {"name": "p", "ownerId": "tea-1", "environments": [{"name": "prod"}]},
        _OBJ,
        "POST",
        "/projects",
        {"name": "p", "ownerId": "tea-1", "environments": [{"name": "prod"}]},
        None,
        "project",
    ),
    (
        "update_project",
        {"project_id": "prj-1", "name": "q"},
        _OBJ,
        "PATCH",
        "/projects/prj-1",
        {"name": "q"},
        None,
        "project",
    ),
    (
        "delete_project",
        {"project_id": "prj-1"},
        None,
        "DELETE",
        "/projects/prj-1",
        None,
        None,
        "deleted",
    ),
    (
        "list_environments",
        {"projectId": ["prj-1"]},
        [{"environment": _OBJ, "cursor": "c"}],
        "GET",
        "/environments",
        None,
        {"projectId": ["prj-1"]},
        "environments",
    ),
    (
        "get_environment",
        {"environment_id": "evm-1"},
        _OBJ,
        "GET",
        "/environments/evm-1",
        None,
        None,
        "environment",
    ),
    (
        "create_environment",
        {"name": "staging", "projectId": "prj-1", "protectedStatus": "protected"},
        _OBJ,
        "POST",
        "/environments",
        {"name": "staging", "projectId": "prj-1", "protectedStatus": "protected"},
        None,
        "environment",
    ),
    (
        "update_environment",
        {"environment_id": "evm-1", "networkIsolationEnabled": True},
        _OBJ,
        "PATCH",
        "/environments/evm-1",
        {"networkIsolationEnabled": True},
        None,
        "environment",
    ),
    (
        "delete_environment",
        {"environment_id": "evm-1"},
        None,
        "DELETE",
        "/environments/evm-1",
        None,
        None,
        "deleted",
    ),
    (
        "add_environment_resources",
        {"environment_id": "evm-1", "resourceIds": ["srv-1"]},
        _OBJ,
        "POST",
        "/environments/evm-1/resources",
        {"resourceIds": ["srv-1"]},
        None,
        "environment",
    ),
    (
        "remove_environment_resources",
        {"environment_id": "evm-1", "resourceIds": ["srv-1"]},
        None,
        "DELETE",
        "/environments/evm-1/resources",
        None,
        {"resourceIds": ["srv-1"]},
        "removed",
    ),
    # users / workspaces / audit logs
    (
        "get_user",
        {},
        {"id": "usr-1", "email": "a@example.com"},
        "GET",
        "/users",
        None,
        None,
        "user",
    ),
    (
        "get_owner",
        {"owner_id": "tea-1"},
        _OBJ,
        "GET",
        "/owners/tea-1",
        None,
        None,
        "owner",
    ),
    (
        "list_owner_members",
        {"owner_id": "tea-1"},
        [{"userId": "usr-1"}],
        "GET",
        "/owners/tea-1/members",
        None,
        None,
        "members",
    ),
    (
        "update_owner_member",
        {"owner_id": "tea-1", "user_id": "usr-1", "role": "DEVELOPER"},
        {"userId": "usr-1"},
        "PATCH",
        "/owners/tea-1/members/usr-1",
        {"role": "DEVELOPER"},
        None,
        "member",
    ),
    (
        "remove_owner_member",
        {"owner_id": "tea-1", "user_id": "usr-1"},
        None,
        "DELETE",
        "/owners/tea-1/members/usr-1",
        None,
        None,
        "removed",
    ),
    (
        "list_owner_audit_logs",
        {"owner_id": "tea-1", "direction": "backward"},
        [{"auditLog": {"id": "a"}, "cursor": "c"}],
        "GET",
        "/owners/tea-1/audit-logs",
        None,
        {"direction": "backward"},
        "audit_logs",
    ),
    (
        "list_organization_audit_logs",
        {"org_id": "org-1", "startTime": "2026-10-01T00:00:00Z"},
        [{"auditLog": {"id": "a"}, "cursor": "c"}],
        "GET",
        "/organizations/org-1/audit-logs",
        None,
        {"startTime": "2026-10-01T00:00:00Z"},
        "audit_logs",
    ),
    # webhooks
    (
        "list_webhooks",
        {"ownerId": ["tea-1"]},
        [{"webhook": {"id": "whk-1", "secret": "s"}, "cursor": "c"}],
        "GET",
        "/webhooks",
        None,
        {"ownerId": ["tea-1"]},
        "webhooks",
    ),
    (
        "get_webhook",
        {"webhook_id": "whk-1"},
        {"id": "whk-1"},
        "GET",
        "/webhooks/whk-1",
        None,
        None,
        "webhook",
    ),
    (
        "create_webhook",
        {
            "ownerId": "tea-1",
            "url": "https://h.example.com",
            "name": "w",
            "eventFilter": ["deploy_ended"],
        },
        {"id": "whk-1"},
        "POST",
        "/webhooks",
        {
            "ownerId": "tea-1",
            "url": "https://h.example.com",
            "name": "w",
            "eventFilter": ["deploy_ended"],
            "enabled": True,
        },
        None,
        "webhook",
    ),
    (
        "update_webhook",
        {"webhook_id": "whk-1", "enabled": False},
        {"id": "whk-1"},
        "PATCH",
        "/webhooks/whk-1",
        {"enabled": False},
        None,
        "webhook",
    ),
    (
        "delete_webhook",
        {"webhook_id": "whk-1"},
        None,
        "DELETE",
        "/webhooks/whk-1",
        None,
        None,
        "deleted",
    ),
    (
        "list_webhook_events",
        {"webhook_id": "whk-1", "sentAfter": "2026-10-01T00:00:00Z"},
        [{"webhookEvent": {"id": "e"}, "cursor": "c"}],
        "GET",
        "/webhooks/whk-1/events",
        None,
        {"sentAfter": "2026-10-01T00:00:00Z"},
        "webhook_events",
    ),
    # registry credentials
    (
        "list_registry_credentials",
        {"type": ["DOCKER"]},
        [{"id": "rgc-1", "name": "n"}],
        "GET",
        "/registrycredentials",
        None,
        {"type": ["DOCKER"]},
        "registry_credentials",
    ),
    (
        "get_registry_credential",
        {"registry_credential_id": "rgc-1"},
        {"id": "rgc-1"},
        "GET",
        "/registrycredentials/rgc-1",
        None,
        None,
        "registry_credential",
    ),
    (
        "create_registry_credential",
        {
            "registry": "DOCKER",
            "name": "n",
            "username": "u",
            "authToken": "t",
            "ownerId": "tea-1",
        },
        {"id": "rgc-1"},
        "POST",
        "/registrycredentials",
        {
            "registry": "DOCKER",
            "name": "n",
            "username": "u",
            "authToken": "t",
            "ownerId": "tea-1",
        },
        None,
        "registry_credential",
    ),
    (
        "update_registry_credential",
        {
            "registry_credential_id": "rgc-1",
            "registry": "GITHUB",
            "name": "n",
            "username": "u",
            "authToken": "t",
        },
        {"id": "rgc-1"},
        "PATCH",
        "/registrycredentials/rgc-1",
        {"registry": "GITHUB", "name": "n", "username": "u", "authToken": "t"},
        None,
        "registry_credential",
    ),
    (
        "delete_registry_credential",
        {"registry_credential_id": "rgc-1"},
        None,
        "DELETE",
        "/registrycredentials/rgc-1",
        None,
        None,
        "deleted",
    ),
    # notification settings
    (
        "get_notification_settings",
        {"owner_id": "tea-1"},
        {"ownerId": "tea-1"},
        "GET",
        "/notification-settings/owners/tea-1",
        None,
        None,
        "notification_settings",
    ),
    (
        "update_notification_settings",
        {"owner_id": "tea-1", "notificationsToSend": "failure"},
        {"ownerId": "tea-1"},
        "PATCH",
        "/notification-settings/owners/tea-1",
        {"notificationsToSend": "failure"},
        None,
        "notification_settings",
    ),
    (
        "list_notification_overrides",
        {"serviceId": ["srv-1"]},
        [{"override": {"serviceId": "srv-1"}, "cursor": "c"}],
        "GET",
        "/notification-settings/overrides",
        None,
        {"serviceId": ["srv-1"]},
        "notification_overrides",
    ),
    (
        "get_notification_override",
        {"service_id": "srv-1"},
        {"serviceId": "srv-1"},
        "GET",
        "/notification-settings/overrides/services/srv-1",
        None,
        None,
        "notification_override",
    ),
    (
        "update_notification_override",
        {"service_id": "srv-1", "notificationsToSend": "default"},
        {"serviceId": "srv-1"},
        "PATCH",
        "/notification-settings/overrides/services/srv-1",
        {"notificationsToSend": "default"},
        None,
        "notification_override",
    ),
    # maintenance
    (
        "list_maintenance",
        {"state": ["scheduled"]},
        [{"id": "mrn-1"}],
        "GET",
        "/maintenance",
        None,
        {"state": ["scheduled"]},
        "maintenance_runs",
    ),
    (
        "get_maintenance",
        {"maintenance_id": "mrn-1"},
        {"id": "mrn-1"},
        "GET",
        "/maintenance/mrn-1",
        None,
        None,
        "maintenance",
    ),
    (
        "update_maintenance",
        {"maintenance_id": "mrn-1", "scheduledAt": "2026-11-01T00:00:00Z"},
        None,
        "PATCH",
        "/maintenance/mrn-1",
        {"scheduledAt": "2026-11-01T00:00:00Z"},
        None,
        "rescheduled",
    ),
    (
        "trigger_maintenance",
        {"maintenance_id": "mrn-1"},
        None,
        "POST",
        "/maintenance/mrn-1/trigger",
        None,
        None,
        "triggered",
    ),
    # logs
    (
        "list_log_values",
        {
            "owner_id": "tea-1",
            "label": "host",
            "resource": ["srv-1"],
            "level": ["error"],
        },
        ["a.example.com"],
        "GET",
        "/logs/values",
        None,
        {
            "ownerId": "tea-1",
            "label": "host",
            "resource": ["srv-1"],
            "level": ["error"],
        },
        "values",
    ),
    (
        "get_owner_log_stream",
        {"owner_id": "tea-1"},
        {"ownerId": "tea-1"},
        "GET",
        "/logs/streams/owner/tea-1",
        None,
        None,
        "log_stream",
    ),
    (
        "update_owner_log_stream",
        {"owner_id": "tea-1", "endpoint": "h:6514", "token": "t", "preview": "drop"},
        {"ownerId": "tea-1"},
        "PUT",
        "/logs/streams/owner/tea-1",
        {"endpoint": "h:6514", "token": "t", "preview": "drop"},
        None,
        "log_stream",
    ),
    (
        "delete_owner_log_stream",
        {"owner_id": "tea-1"},
        None,
        "DELETE",
        "/logs/streams/owner/tea-1",
        None,
        None,
        "deleted",
    ),
    (
        "list_log_stream_overrides",
        {"setting": ["drop"]},
        [{"resourceId": "srv-1"}],
        "GET",
        "/logs/streams/resource",
        None,
        {"setting": ["drop"]},
        "log_stream_overrides",
    ),
    (
        "get_log_stream_override",
        {"resource_id": "srv-1"},
        {"resourceId": "srv-1"},
        "GET",
        "/logs/streams/resource/srv-1",
        None,
        None,
        "log_stream_override",
    ),
    (
        "update_log_stream_override",
        {"resource_id": "srv-1", "setting": "drop"},
        {"resourceId": "srv-1"},
        "PUT",
        "/logs/streams/resource/srv-1",
        {"setting": "drop"},
        None,
        "log_stream_override",
    ),
    (
        "delete_log_stream_override",
        {"resource_id": "srv-1"},
        None,
        "DELETE",
        "/logs/streams/resource/srv-1",
        None,
        None,
        "deleted",
    ),
    # metrics
    (
        "list_metric_filter_values",
        {"filter": "http", "service": "srv-1", "host": "a"},
        [{"filter": "host", "values": []}],
        "GET",
        "/metrics/filters/http",
        None,
        {"service": "srv-1", "host": "a"},
        "values",
    ),
    (
        "get_metrics_stream",
        {"owner_id": "tea-1"},
        {"provider": "DATADOG"},
        "GET",
        "/metrics-stream/tea-1",
        None,
        None,
        "metrics_stream",
    ),
    (
        "upsert_metrics_stream",
        {"owner_id": "tea-1", "provider": "DATADOG", "url": "https://u", "token": "t"},
        {"provider": "DATADOG"},
        "PUT",
        "/metrics-stream/tea-1",
        {"provider": "DATADOG", "url": "https://u", "token": "t"},
        None,
        "metrics_stream",
    ),
    (
        "delete_metrics_stream",
        {"owner_id": "tea-1"},
        None,
        "DELETE",
        "/metrics-stream/tea-1",
        None,
        None,
        "deleted",
    ),
    # dedicated IPs
    (
        "list_dedicated_ips",
        {"ownerId": "tea-1"},
        [{"id": "dip-1"}],
        "GET",
        "/dedicated-ips",
        None,
        {"ownerId": "tea-1"},
        "dedicated_ips",
    ),
    (
        "get_dedicated_ip",
        {"dedicated_ip_id": "dip-1"},
        {"id": "dip-1"},
        "GET",
        "/dedicated-ips/dip-1",
        None,
        None,
        "dedicated_ip",
    ),
    (
        "create_dedicated_ip",
        {"name": "n", "ownerId": "tea-1", "region": "oregon"},
        {"id": "dip-1"},
        "POST",
        "/dedicated-ips",
        {"name": "n", "ownerId": "tea-1", "region": "oregon"},
        None,
        "dedicated_ip",
    ),
    (
        "update_dedicated_ip",
        {"dedicated_ip_id": "dip-1", "environmentIds": ["evm-1"]},
        {"id": "dip-1"},
        "PATCH",
        "/dedicated-ips/dip-1",
        {"environmentIds": ["evm-1"]},
        None,
        "dedicated_ip",
    ),
    (
        "delete_dedicated_ip",
        {"dedicated_ip_id": "dip-1"},
        None,
        "DELETE",
        "/dedicated-ips/dip-1",
        None,
        None,
        "deleted",
    ),
    # blueprints
    (
        "list_blueprints",
        {"ownerId": ["tea-1"]},
        [{"blueprint": {"id": "exs-1"}, "cursor": "c"}],
        "GET",
        "/blueprints",
        None,
        {"ownerId": ["tea-1"]},
        "blueprints",
    ),
    (
        "get_blueprint",
        {"blueprint_id": "exs-1"},
        {"id": "exs-1"},
        "GET",
        "/blueprints/exs-1",
        None,
        None,
        "blueprint",
    ),
    (
        "update_blueprint",
        {"blueprint_id": "exs-1", "autoSync": False},
        {"id": "exs-1"},
        "PATCH",
        "/blueprints/exs-1",
        {"autoSync": False},
        None,
        "blueprint",
    ),
    (
        "disconnect_blueprint",
        {"blueprint_id": "exs-1"},
        None,
        "DELETE",
        "/blueprints/exs-1",
        None,
        None,
        "disconnected",
    ),
    (
        "list_blueprint_syncs",
        {"blueprint_id": "exs-1"},
        [{"sync": {"id": "s"}, "cursor": "c"}],
        "GET",
        "/blueprints/exs-1/syncs",
        None,
        None,
        "syncs",
    ),
    (
        "validate_blueprint",
        {"ownerId": "tea-1", "content": "services: []"},
        {"valid": True, "plan": {"services": []}},
        "POST",
        "/blueprints/validate",
        None,
        None,
        "validation",
    ),
    # build sources
    (
        "list_build_sources",
        {"ownerId": ["tea-1"], "includePreviews": True, "createdAfter": "t"},
        [{"buildSource": {"id": "bs-1"}, "cursor": "c"}],
        "GET",
        "/build-sources",
        None,
        {"ownerId": ["tea-1"], "includePreviews": True, "createdAfter": "t"},
        "build_sources",
    ),
    (
        "get_build_source",
        {"build_source_id": "bs-1"},
        {"id": "bs-1"},
        "GET",
        "/build-sources/bs-1",
        None,
        None,
        "build_source",
    ),
    (
        "create_build_source",
        {
            "ownerId": "tea-1",
            "name": "api",
            "git": {"runtime": "node", "repoUrl": "https://github.com/o/r"},
            "serviceIds": ["srv-1"],
        },
        {"id": "bs-1"},
        "POST",
        "/build-sources",
        {
            "ownerId": "tea-1",
            "name": "api",
            "git": {"runtime": "node", "repoUrl": "https://github.com/o/r"},
            "serviceIds": ["srv-1"],
        },
        None,
        "build_source",
    ),
    (
        "update_build_source",
        {"build_source_id": "bs-1", "git": {"branch": "main"}},
        {"id": "bs-1"},
        "PATCH",
        "/build-sources/bs-1",
        {"git": {"branch": "main"}},
        None,
        "build_source",
    ),
    (
        "delete_build_source",
        {"build_source_id": "bs-1"},
        None,
        "DELETE",
        "/build-sources/bs-1",
        None,
        None,
        "deleted",
    ),
    (
        "list_builds",
        {"build_source_id": "bs-1", "limit": 5},
        [{"build": {"id": "bld-1"}, "cursor": "c"}],
        "GET",
        "/build-sources/bs-1/builds",
        None,
        {"limit": 5},
        "builds",
    ),
    (
        "get_build",
        {"build_source_id": "bs-1", "build_id": "bld-1"},
        {"id": "bld-1"},
        "GET",
        "/build-sources/bs-1/builds/bld-1",
        None,
        None,
        "build",
    ),
    (
        "trigger_build",
        {"build_source_id": "bs-1"},
        {"id": "bld-2"},
        "POST",
        "/build-sources/bs-1/builds",
        None,
        None,
        "build",
    ),
    (
        "list_build_source_env_vars",
        {"build_source_id": "bs-1"},
        [{"envVar": {"key": "K", "value": "v"}, "cursor": "c"}],
        "GET",
        "/build-sources/bs-1/env-vars",
        None,
        None,
        "env_vars",
    ),
    (
        "update_build_source_env_vars",
        {"build_source_id": "bs-1", "env_vars": [{"key": "K", "value": "v"}]},
        [{"envVar": {"key": "K", "value": "v"}}],
        "PUT",
        "/build-sources/bs-1/env-vars",
        [{"key": "K", "value": "v"}],
        None,
        "env_vars",
    ),
    (
        "get_build_source_env_var",
        {"build_source_id": "bs-1", "key": "K"},
        {"key": "K", "value": "v"},
        "GET",
        "/build-sources/bs-1/env-vars/K",
        None,
        None,
        "env_var",
    ),
    (
        "set_build_source_env_var",
        {"build_source_id": "bs-1", "key": "K", "value": "v"},
        {"key": "K", "value": "v"},
        "PUT",
        "/build-sources/bs-1/env-vars/K",
        {"value": "v"},
        None,
        "env_var",
    ),
    (
        "delete_build_source_env_var",
        {"build_source_id": "bs-1", "key": "K"},
        None,
        "DELETE",
        "/build-sources/bs-1/env-vars/K",
        None,
        None,
        "deleted",
    ),
    (
        "list_build_source_secret_files",
        {"build_source_id": "bs-1"},
        [{"secretFile": {"name": "f", "content": "c"}, "cursor": "c"}],
        "GET",
        "/build-sources/bs-1/secret-files",
        None,
        None,
        "secret_files",
    ),
    (
        "update_build_source_secret_files",
        {"build_source_id": "bs-1", "secret_files": [{"name": "f", "content": "c"}]},
        [{"secretFile": {"name": "f", "content": "c"}}],
        "PUT",
        "/build-sources/bs-1/secret-files",
        [{"name": "f", "content": "c"}],
        None,
        "secret_files",
    ),
    (
        "get_build_source_secret_file",
        {"build_source_id": "bs-1", "name": "f"},
        {"name": "f", "content": "c"},
        "GET",
        "/build-sources/bs-1/secret-files/f",
        None,
        None,
        "secret_file",
    ),
    (
        "set_build_source_secret_file",
        {"build_source_id": "bs-1", "name": "f", "content": "c"},
        {"name": "f", "content": "c"},
        "PUT",
        "/build-sources/bs-1/secret-files/f",
        {"content": "c"},
        None,
        "secret_file",
    ),
    (
        "delete_build_source_secret_file",
        {"build_source_id": "bs-1", "name": "f"},
        None,
        "DELETE",
        "/build-sources/bs-1/secret-files/f",
        None,
        None,
        "deleted",
    ),
    (
        "link_build_source_env_group",
        {"build_source_id": "bs-1", "env_group_id": "evg-1"},
        _ENV_GROUP,
        "POST",
        "/build-sources/bs-1/env-groups/evg-1",
        None,
        None,
        "env_group",
    ),
    (
        "unlink_build_source_env_group",
        {"build_source_id": "bs-1", "env_group_id": "evg-1"},
        None,
        "DELETE",
        "/build-sources/bs-1/env-groups/evg-1",
        None,
        None,
        "unlinked",
    ),
    # workflows and tasks
    (
        "list_workflows",
        {"workflowId": ["wfl-1"], "environmentId": ["evm-1"]},
        [{"workflow": {"id": "wfl-1"}, "cursor": "c"}],
        "GET",
        "/workflows",
        None,
        {"workflowID": ["wfl-1"], "environmentId": ["evm-1"]},
        "workflows",
    ),
    (
        "get_workflow",
        {"workflow_id": "wfl-1"},
        {"id": "wfl-1"},
        "GET",
        "/workflows/wfl-1",
        None,
        None,
        "workflow",
    ),
    (
        "create_workflow",
        {
            "name": "w",
            "ownerId": "tea-1",
            "region": "oregon",
            "runCommand": "python main.py",
            "buildConfig": {"repo": "r", "buildCommand": "b", "runtime": "python"},
            "autoDeployTrigger": "off",
        },
        {"id": "wfl-1"},
        "POST",
        "/workflows",
        {
            "name": "w",
            "ownerId": "tea-1",
            "region": "oregon",
            "runCommand": "python main.py",
            "buildConfig": {"repo": "r", "buildCommand": "b", "runtime": "python"},
            "autoDeployTrigger": "off",
        },
        None,
        "workflow",
    ),
    (
        "update_workflow",
        {"workflow_id": "wfl-1", "runCommand": "go run ."},
        {"id": "wfl-1"},
        "PATCH",
        "/workflows/wfl-1",
        {"runCommand": "go run ."},
        None,
        "workflow",
    ),
    (
        "delete_workflow",
        {"workflow_id": "wfl-1"},
        None,
        "DELETE",
        "/workflows/wfl-1",
        None,
        None,
        "deleted",
    ),
    (
        "list_workflow_versions",
        {"workflowId": ["wfl-1"]},
        [{"workflowVersion": {"id": "wfv-1"}, "cursor": "c"}],
        "GET",
        "/workflowversions",
        None,
        {"workflowID": ["wfl-1"]},
        "workflow_versions",
    ),
    (
        "get_workflow_version",
        {"workflow_version_id": "wfv-1"},
        {"id": "wfv-1"},
        "GET",
        "/workflowversions/wfv-1",
        None,
        None,
        "workflow_version",
    ),
    (
        "deploy_workflow_version",
        {"workflowId": "wfl-1", "commit": "abc"},
        None,
        "POST",
        "/workflowversions",
        {"workflowId": "wfl-1", "commit": "abc"},
        None,
        "accepted",
    ),
    (
        "list_tasks",
        {"taskSlug": ["w/t"], "workflowId": ["wfl-1"]},
        [{"task": {"id": "tsk-1"}, "cursor": "c"}],
        "GET",
        "/tasks",
        None,
        {"taskSlug": ["w/t"], "workflowId": ["wfl-1"]},
        "tasks",
    ),
    (
        "get_task",
        {"task_id": "tsk-1"},
        {"id": "tsk-1"},
        "GET",
        "/tasks/tsk-1",
        None,
        None,
        "task",
    ),
    (
        "list_task_runs",
        {"rootTaskRunId": ["trn-1"]},
        [{"taskRun": {"id": "trn-2"}, "cursor": "c"}],
        "GET",
        "/task-runs",
        None,
        {"rootTaskRunId": ["trn-1"]},
        "task_runs",
    ),
    (
        "get_task_run",
        {"task_run_id": "trn-1"},
        {"id": "trn-1"},
        "GET",
        "/task-runs/trn-1",
        None,
        None,
        "task_run",
    ),
    (
        "run_task",
        {"task": "w/t", "input": {"n": 1}, "idempotencyKey": "k-1"},
        {"id": "trn-1", "status": "pending"},
        "POST",
        "/task-runs",
        {"task": "w/t", "input": {"n": 1}, "idempotencyKey": "k-1"},
        None,
        "task_run",
    ),
    (
        "cancel_task_run",
        {"task_run_id": "trn-1"},
        None,
        "DELETE",
        "/task-runs/trn-1",
        None,
        None,
        "canceled",
    ),
]


@pytest.mark.parametrize(
    "cap,params,upstream,method,path,body,query,result_key",
    REQUEST_CASES,
    ids=[c[0] for c in REQUEST_CASES],
)
def test_request_shape(cap, params, upstream, method, path, body, query, result_key):
    status = 204 if upstream is None else 200
    session = fake_session([FakeResponse(status, json_body=upstream)])
    adapter = _adapter_with(session)
    out = adapter.execute(f"render.{cap}", params, _credentials())
    call = _call(session)
    assert call.args == (method, API_BASE + path)
    if body is None:
        assert "json" not in call.kwargs
    else:
        assert call.kwargs["json"] == body
    if query:
        sent = call.kwargs["params"]
        for k, v in query.items():
            assert sent[k] == v, k
    assert result_key in out


def test_request_cases_cover_every_capability_beyond_the_core_set():
    from capabilities import CAPABILITIES

    tested = {f"render.{c[0]}" for c in REQUEST_CASES}
    core_end = [c["capability_id"] for c in CAPABILITIES].index("render.list_owners")
    added = {c["capability_id"] for c in CAPABILITIES[core_end + 1 :]}
    assert added - tested == set()


# ---- response shaping and scrubbing for the added endpoints ----------------


class TestAddedShaping:
    def _run(self, cap, params, upstream, status=200):
        session = fake_session([FakeResponse(status, json_body=upstream)])
        return _adapter_with(session).execute(f"render.{cap}", params, _credentials())

    def test_list_service_events_unwraps_and_surfaces_cursor(self):
        out = self._run(
            "list_service_events",
            {"service_id": "srv-1"},
            [{"event": {"id": "evt-1"}, "cursor": "c1"}],
        )
        assert out == {"events": [{"id": "evt-1"}], "next_cursor": "c1"}

    def test_get_env_var_masks_value(self):
        out = self._run(
            "get_env_var",
            {"service_id": "srv-1", "key": "TOKEN"},
            {"key": "TOKEN", "value": "supersecret"},
        )
        assert out["env_var"] == {"key": "TOKEN", "value": "***cret"}

    def test_set_env_var_masks_echoed_value(self):
        out = self._run(
            "set_env_var",
            {"service_id": "srv-1", "key": "TOKEN", "value": "supersecret"},
            {"key": "TOKEN", "value": "supersecret"},
        )
        assert "supersecret" not in str(out)

    def test_set_env_var_generate_value_sends_flag_only(self):
        session = fake_session([FakeResponse(200, json_body={"key": "K"})])
        _adapter_with(session).execute(
            "render.set_env_var",
            {"service_id": "srv-1", "key": "K", "value": "x", "generateValue": True},
            _credentials(),
        )
        assert _call(session).kwargs["json"] == {"generateValue": True}

    def test_set_env_var_needs_value_or_generate(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "render.set_env_var",
                {"service_id": "srv-1", "key": "K"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_secret_file_reads_and_writes_drop_content(self):
        for cap, params in (
            ("get_secret_file", {"service_id": "srv-1", "name": "f"}),
            ("set_secret_file", {"service_id": "srv-1", "name": "f", "content": "x"}),
            ("get_env_group_secret_file", {"env_group_id": "evg-1", "name": "f"}),
        ):
            out = self._run(cap, params, {"name": "f", "content": "-----BEGIN KEY"})
            assert "BEGIN" not in str(out), cap
            assert out["secret_file"]["name"] == "f"

    def test_update_secret_files_drops_content(self):
        out = self._run(
            "update_secret_files",
            {"service_id": "srv-1", "secret_files": [{"name": "f", "content": "x"}]},
            [{"secretFile": {"name": "f", "content": "private-bytes"}}],
        )
        assert out == {"secret_files": [{"name": "f"}]}

    def test_update_secret_files_rejects_non_list(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "render.update_secret_files",
                {"service_id": "srv-1", "secret_files": {"name": "f"}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_env_group_writes_scrub_the_echoed_group(self):
        group = {
            "id": "evg-1",
            "envVars": [{"key": "K", "value": "longsecret"}],
            "secretFiles": [{"name": "f", "content": "private-bytes"}],
        }
        for cap, params in (
            (
                "set_env_group_env_var",
                {"env_group_id": "evg-1", "key": "K", "value": "v"},
            ),
            (
                "set_env_group_secret_file",
                {"env_group_id": "evg-1", "name": "f", "content": "c"},
            ),
            ("link_env_group", {"env_group_id": "evg-1", "service_id": "srv-1"}),
        ):
            out = self._run(cap, params, group)
            assert "longsecret" not in str(out), cap
            assert "private-bytes" not in str(out), cap

    def test_env_group_writes_scrub_a_bare_echo(self):
        out = self._run(
            "set_env_group_env_var",
            {"env_group_id": "evg-1", "key": "K", "generateValue": True},
            {"key": "K", "value": "GENERATED_SECRET"},
        )
        assert "GENERATED_SECRET" not in str(out)
        assert out["env_group"]["key"] == "K"
        out = self._run(
            "set_env_group_secret_file",
            {"env_group_id": "evg-1", "name": "f", "content": "c"},
            {"name": "f", "content": "PRIVATE"},
        )
        assert out == {"env_group": {"name": "f"}}

    def test_postgres_exports_mask_download_url(self):
        out = self._run(
            "list_postgres_exports",
            {"postgres_id": "dpg-1"},
            [{"id": "exp-1", "url": "https://s3.example.com/dump?sig=abcdef"}],
        )
        assert out["exports"][0]["id"] == "exp-1"
        assert "sig=" not in out["exports"][0]["url"]

    def test_postgres_query_tolerates_missing_key(self):
        out = self._run("list_postgres_sizes", {"postgres_id": "dpg-1"}, {})
        assert out == {"sizes": []}

    def test_recover_postgres_requires_restore_time(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "render.recover_postgres", {"postgres_id": "dpg-1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_webhook_secret_is_masked_everywhere(self):
        hook = {"id": "whk-1", "secret": "whsec_signingkey"}
        for cap, params, body in (
            ("list_webhooks", {}, [{"webhook": hook, "cursor": "c"}]),
            ("get_webhook", {"webhook_id": "whk-1"}, hook),
            (
                "create_webhook",
                {"ownerId": "t", "url": "u", "name": "n", "eventFilter": []},
                hook,
            ),
            ("update_webhook", {"webhook_id": "whk-1", "name": "n"}, hook),
        ):
            out = self._run(cap, params, body)
            assert "signingkey" not in str(out), cap

    def test_create_webhook_keeps_explicit_disabled(self):
        session = fake_session([FakeResponse(201, json_body={"id": "whk-1"})])
        _adapter_with(session).execute(
            "render.create_webhook",
            {
                "ownerId": "t",
                "url": "u",
                "name": "n",
                "eventFilter": [],
                "enabled": False,
            },
            _credentials(),
        )
        assert _call(session).kwargs["json"]["enabled"] is False

    def test_registry_auth_token_is_dropped(self):
        cred = {"id": "rgc-1", "authToken": "ghp_secret"}
        for cap, params, body in (
            ("list_registry_credentials", {}, [cred]),
            ("get_registry_credential", {"registry_credential_id": "rgc-1"}, cred),
        ):
            out = self._run(cap, params, body)
            assert "ghp_secret" not in str(out), cap

    def test_log_and_metrics_sink_tokens_are_dropped(self):
        for cap, params, body in (
            ("get_owner_log_stream", {"owner_id": "tea-1"}, {"token": "sink-tok"}),
            (
                "list_log_stream_overrides",
                {},
                [{"resourceId": "r", "token": "sink-tok"}],
            ),
            ("get_log_stream_override", {"resource_id": "r"}, {"token": "sink-tok"}),
            ("get_metrics_stream", {"owner_id": "tea-1"}, {"token": "sink-tok"}),
        ):
            out = self._run(cap, params, body)
            assert "sink-tok" not in str(out), cap

    def test_update_calls_need_a_field(self):
        adapter = _adapter_with(fake_session([]))
        for cap, params in (
            ("update_environment", {"environment_id": "evm-1"}),
            ("update_webhook", {"webhook_id": "whk-1"}),
            ("update_notification_settings", {"owner_id": "tea-1"}),
            ("update_notification_override", {"service_id": "srv-1"}),
            ("update_dedicated_ip", {"dedicated_ip_id": "dip-1"}),
            ("update_blueprint", {"blueprint_id": "exs-1"}),
            ("upsert_metrics_stream", {"owner_id": "tea-1"}),
        ):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(f"render.{cap}", params, _credentials())
            assert exc.value.code == BAD_REQUEST, cap

    def test_list_environments_requires_project(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("render.list_environments", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_validate_blueprint_sends_multipart_yaml(self):
        session = fake_session([FakeResponse(200, json_body={"valid": False})])
        out = _adapter_with(session).execute(
            "render.validate_blueprint",
            {"ownerId": "tea-1", "content": "services: []"},
            _credentials(),
        )
        call = _call(session)
        assert call.kwargs["data"] == {"ownerId": "tea-1"}
        assert call.kwargs["files"] == {
            "file": ("render.yaml", b"services: []", "application/x-yaml")
        }
        assert "Content-Type" not in call.kwargs["headers"]
        assert out == {"validation": {"valid": False}}

    def test_build_source_env_vars_mask_values(self):
        for cap, params, body in (
            (
                "list_build_source_env_vars",
                {"build_source_id": "bs-1"},
                [{"envVar": {"key": "K", "value": "npm_longsecret"}, "cursor": "c"}],
            ),
            (
                "update_build_source_env_vars",
                {"build_source_id": "bs-1", "env_vars": [{"key": "K"}]},
                [{"envVar": {"key": "K", "value": "npm_longsecret"}}],
            ),
            (
                "get_build_source_env_var",
                {"build_source_id": "bs-1", "key": "K"},
                {"key": "K", "value": "npm_longsecret"},
            ),
            (
                "set_build_source_env_var",
                {"build_source_id": "bs-1", "key": "K", "generateValue": True},
                {"key": "K", "value": "npm_longsecret"},
            ),
        ):
            out = self._run(cap, params, body)
            assert "npm_longsecret" not in str(out), cap
            assert "'K'" in str(out), cap

    def test_build_source_secret_files_drop_content(self):
        file = {"name": "f", "content": "-----BEGIN KEY"}
        for cap, params, body in (
            (
                "list_build_source_secret_files",
                {"build_source_id": "bs-1"},
                [{"secretFile": file, "cursor": "c"}],
            ),
            (
                "update_build_source_secret_files",
                {"build_source_id": "bs-1", "secret_files": [file]},
                [{"secretFile": file}],
            ),
            (
                "get_build_source_secret_file",
                {"build_source_id": "bs-1", "name": "f"},
                file,
            ),
            (
                "set_build_source_secret_file",
                {"build_source_id": "bs-1", "name": "f", "content": "x"},
                file,
            ),
        ):
            out = self._run(cap, params, body)
            assert "BEGIN" not in str(out), cap

    def test_link_build_source_env_group_scrubs_group(self):
        group = {
            "id": "evg-1",
            "envVars": [{"key": "K", "value": "longsecret"}],
            "secretFiles": [{"name": "f", "content": "private-bytes"}],
        }
        out = self._run(
            "link_build_source_env_group",
            {"build_source_id": "bs-1", "env_group_id": "evg-1"},
            group,
        )
        assert "longsecret" not in str(out)
        assert "private-bytes" not in str(out)

    def test_build_source_writes_reject_bad_shapes(self):
        adapter = _adapter_with(fake_session([]))
        for cap, params in (
            ("create_build_source", {"ownerId": "tea-1", "name": "n"}),
            ("update_build_source", {"build_source_id": "bs-1"}),
            (
                "update_build_source_env_vars",
                {"build_source_id": "bs-1", "env_vars": {}},
            ),
            (
                "update_build_source_secret_files",
                {"build_source_id": "bs-1", "secret_files": {}},
            ),
            ("set_build_source_env_var", {"build_source_id": "bs-1", "key": "K"}),
            ("update_workflow", {"workflow_id": "wfl-1"}),
            ("create_workflow", {"name": "w", "ownerId": "tea-1"}),
            ("run_task", {"task": "w/t", "input": "bare"}),
            ("run_task", {"task": "w/t"}),
        ):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(f"render.{cap}", params, _credentials())
            assert exc.value.code == BAD_REQUEST, cap

    def test_run_task_generates_idempotency_key_and_reuses_it_on_retry(self):
        session = fake_session(
            [
                FakeResponse(503, json_body={}),
                FakeResponse(202, json_body={"id": "trn-1"}),
            ]
        )
        out = _adapter_with(session).execute(
            "render.run_task", {"task": "w/t", "input": [1, 2]}, _credentials()
        )
        first = _call(session, 0).kwargs["json"]
        second = _call(session, 1).kwargs["json"]
        assert first["idempotencyKey"] and first == second
        assert first["input"] == [1, 2]
        assert out == {
            "task_run": {"id": "trn-1"},
            "idempotency_key": first["idempotencyKey"],
        }

    def test_list_workflows_omits_unset_workflow_filter(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute("render.list_workflows", {}, _credentials())
        assert "workflowID" not in _call(session).kwargs.get("params", {})


# ---- path segment safety ---------------------------------------------------


class TestPathSegments:
    def test_ids_are_percent_encoded(self):
        session = fake_session([FakeResponse(200, json_body={"key": "K"})])
        _adapter_with(session).execute(
            "render.get_env_var",
            {"service_id": "srv-1/../../owners", "key": "A?b=c#d"},
            _credentials(),
        )
        _, url = _call(session).args
        assert (
            url
            == API_BASE + "/services/srv-1%2F..%2F..%2Fowners/env-vars/A%3Fb%3Dc%23d"
        )

    def test_dot_segments_are_rejected(self):
        adapter = _adapter_with(fake_session([]))
        for bad in (".", "..", " "):
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(
                    "render.get_service", {"service_id": bad}, _credentials()
                )
            assert exc.value.code == BAD_REQUEST

    def test_absolute_url_param_cannot_change_host(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "render.get_service",
            {"service_id": "https://evil.example.com"},
            _credentials(),
        )
        _, url = _call(session).args
        assert url.startswith(API_BASE + "/services/https%3A%2F%2Fevil")


# ---- additive params on existing capabilities ------------------------------


class TestAdditiveParams:
    def test_fetch_logs_passes_request_filters(self):
        session = fake_session([FakeResponse(200, json_body={"logs": []})])
        _adapter_with(session).execute(
            "render.fetch_logs",
            {
                "owner_id": "tea-1",
                "resource": ["srv-1"],
                "statusCode": ["500"],
                "direction": "backward",
            },
            _credentials(),
        )
        params = _call(session).kwargs["params"]
        assert params["statusCode"] == ["500"]
        assert params["direction"] == "backward"

    def test_fetch_logs_passes_sandbox_filter(self):
        session = fake_session([FakeResponse(200, json_body={"logs": []})])
        _adapter_with(session).execute(
            "render.fetch_logs",
            {"owner_id": "tea-1", "resource": ["srv-1"], "sandbox": ["sbx-1"]},
            _credentials(),
        )
        assert _call(session).kwargs["params"]["sandbox"] == ["sbx-1"]

    def test_fetch_logs_requires_resource(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("render.fetch_logs", {"owner_id": "tea-1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_metrics_accepts_service_without_resource(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute(
            "render.get_metrics", {"metric": "cpu", "service": "srv-1"}, _credentials()
        )
        params = _call(session).kwargs["params"]
        assert params == {"service": "srv-1"}

    def test_get_metrics_requires_resource_or_service(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("render.get_metrics", {"metric": "cpu"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_metrics_passes_task_run_state(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute(
            "render.get_metrics",
            {"metric": "task-runs-completed", "resource": ["wfl-1"], "state": "failed"},
            _credentials(),
        )
        method, url = _call(session).args
        assert method == "GET" and url.endswith("/metrics/task-runs-completed")
        assert _call(session).kwargs["params"]["state"] == "failed"

    def test_get_metrics_passes_quantile_and_host(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute(
            "render.get_metrics",
            {
                "metric": "http-latency",
                "resource": "srv-1",
                "quantile": 0.95,
                "host": "a",
            },
            _credentials(),
        )
        params = _call(session).kwargs["params"]
        assert params["quantile"] == 0.95 and params["host"] == "a"
