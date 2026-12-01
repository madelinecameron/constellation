"""Tests for the Docker Hub adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import DockerHubAdapter


def _adapter_with(session) -> DockerHubAdapter:
    adapter = DockerHubAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url="", session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"username": "alice", "personal_access_token": "dckr_pat_test"}


def _login_response() -> FakeResponse:
    return FakeResponse(200, json_body={"access_token": "jwt-abc"})


def _invites_response() -> FakeResponse:
    return FakeResponse(
        200, json_body={"data": [{"id": "inv-1", "invitee": "bob", "org": "acme"}]}
    )


def _call(session, index: int) -> dict:
    return session.request.call_args_list[index]


# ---- auth + plumbing -------------------------------------------------------


class TestAuthPlumbing:
    def test_exchanges_pat_for_jwt_and_caches(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(200, json_body={"id": "u1", "username": "alice"}),
                FakeResponse(200, json_body={"id": "u1", "username": "alice"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("docker_hub.whoami", {}, _credentials())
        adapter.execute("docker_hub.whoami", {}, _credentials())
        # Three calls total: one login + two whoami (JWT was cached on second).
        assert session.request.call_count == 3
        first_call = _call(session, 0)
        assert first_call.args[0] == "POST"
        assert first_call.args[1].endswith("/v2/auth/token")
        assert first_call.kwargs["json"] == {
            "identifier": "alice",
            "secret": "dckr_pat_test",
        }
        second_call = _call(session, 1)
        assert second_call.kwargs["headers"]["Authorization"] == "Bearer jwt-abc"

    def test_remints_jwt_on_invalid_token(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(401, text="unauthorized"),
                _login_response(),
                FakeResponse(200, json_body={"id": "u1", "username": "alice"}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("docker_hub.whoami", {}, _credentials())
        assert out["user"]["username"] == "alice"
        # Should have called login twice (initial + re-mint after 401).
        login_calls = [
            c
            for c in session.request.call_args_list
            if c.args[1].endswith("/v2/auth/token")
        ]
        assert len(login_calls) == 2

    def test_missing_credentials_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("docker_hub.whoami", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_missing_username_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.whoami", {}, {"personal_access_token": "dckr_pat_x"}
            )
        assert exc.value.code == BAD_REQUEST

    def test_login_without_token_raises_invalid_token(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("docker_hub.whoami", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_login_non_json_raises_upstream(self):
        session = fake_session([FakeResponse(200, text="<html>error</html>")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("docker_hub.whoami", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR

    def test_unknown_capability_raises(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("docker_hub.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_404_maps_to_not_found(self):
        session = fake_session(
            [_login_response(), FakeResponse(404, text="repo missing")]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.get_repository",
                {"namespace": "ns", "repository_name": "missing"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND


# ---- identity --------------------------------------------------------------


class TestIdentity:
    def test_whoami_drops_account_recovery_fields(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={
                        "id": "u1",
                        "username": "alice",
                        "full_name": "Alice",
                        "gravatar_email": "alice@example.com",
                        "gravatar_url": "https://...",
                        "profile_url": "https://...",
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("docker_hub.whoami", {}, _credentials())
        assert out["user"]["username"] == "alice"
        assert "gravatar_email" not in out["user"]
        assert "gravatar_url" not in out["user"]
        assert "profile_url" not in out["user"]

    def test_list_namespaces(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(200, json_body={"namespaces": ["alice", "acme"]}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("docker_hub.list_namespaces", {}, _credentials())
        assert out["namespaces"] == ["alice", "acme"]

    def test_list_orgs(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={"count": 1, "results": [{"orgname": "acme"}]},
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("docker_hub.list_orgs", {}, _credentials())
        assert out["results"][0]["orgname"] == "acme"


# ---- repositories ----------------------------------------------------------


class TestRepositories:
    def test_list_requires_namespace(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("docker_hub.list_repositories", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list_passes_pagination(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={"count": 1, "results": [{"name": "nginx"}]},
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.list_repositories",
            {"namespace": "library", "page": 2, "page_size": 50},
            _credentials(),
        )
        assert out["results"][0]["name"] == "nginx"
        list_call = _call(session, 1)
        assert list_call.args[1].endswith("/v2/namespaces/library/repositories")
        assert list_call.kwargs["params"] == {"page": 2, "page_size": 50}

    def test_list_passes_name_and_ordering(self):
        session = fake_session(
            [_login_response(), FakeResponse(200, json_body={"results": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "docker_hub.list_repositories",
            {"namespace": "acme", "name": "web", "ordering": "-pull_count"},
            _credentials(),
        )
        assert _call(session, 1).kwargs["params"] == {
            "name": "web",
            "ordering": "-pull_count",
        }

    def test_path_segments_are_escaped(self):
        session = fake_session(
            [_login_response(), FakeResponse(200, json_body={"name": "x"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "docker_hub.get_repository",
            {"namespace": "acme", "repository_name": "a/../b?x=1"},
            _credentials(),
        )
        url = _call(session, 1).args[1]
        assert url.startswith("https://hub.docker.com/v2/namespaces/acme/repositories/")
        assert "a%2F..%2Fb%3Fx%3D1" in url

    def test_dot_segment_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.get_repository",
                {"namespace": "..", "repository_name": "web"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_repository(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={"name": "nginx", "is_private": False},
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.get_repository",
            {"namespace": "library", "repository_name": "nginx"},
            _credentials(),
        )
        assert out["repository"]["name"] == "nginx"
        call = _call(session, 1)
        assert call.args[0] == "GET"
        assert call.args[1] == (
            "https://hub.docker.com/v2/namespaces/library/repositories/nginx"
        )

    def test_create_repository(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(201, json_body={"name": "web", "namespace": "acme"}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.create_repository",
            {
                "namespace": "acme",
                "name": "web",
                "description": "API",
                "is_private": True,
            },
            _credentials(),
        )
        assert out["repository"]["name"] == "web"
        create_call = _call(session, 1)
        assert create_call.args[0] == "POST"
        assert create_call.args[1] == (
            "https://hub.docker.com/v2/namespaces/acme/repositories"
        )
        assert create_call.kwargs["json"] == {
            "namespace": "acme",
            "name": "web",
            "description": "API",
            "full_description": "",
            "is_private": True,
        }

    def test_update_repository_requires_a_field(self):
        session = fake_session([_login_response()])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.update_repository",
                {"namespace": "acme", "repository_name": "web"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_repository_patch_body(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(200, json_body={"name": "web", "description": "v2"}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.update_repository",
            {
                "namespace": "acme",
                "repository_name": "web",
                "description": "v2",
            },
            _credentials(),
        )
        assert out["repository"]["description"] == "v2"
        patch_call = _call(session, 1)
        assert patch_call.args[0] == "PATCH"
        assert patch_call.kwargs["json"] == {"description": "v2"}

    def test_set_visibility_requires_is_private(self):
        session = fake_session([_login_response()])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.set_repository_visibility",
                {"namespace": "acme", "repository_name": "web"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_visibility_happy(self):
        session = fake_session([_login_response(), FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.set_repository_visibility",
            {
                "namespace": "acme",
                "repository_name": "web",
                "is_private": True,
            },
            _credentials(),
        )
        assert out == {"ok": True}

    def test_delete_repository_happy(self):
        session = fake_session([_login_response(), FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.delete_repository",
            {
                "namespace": "acme",
                "repository_name": "web",
            },
            _credentials(),
        )
        assert out == {"ok": True}

    def test_search_repositories(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={"count": 1, "results": [{"name": "redis"}]},
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.search_repositories",
            {"query": "redis"},
            _credentials(),
        )
        assert out["results"][0]["name"] == "redis"
        search_call = _call(session, 1)
        assert search_call.kwargs["params"]["query"] == "redis"

    def test_get_repository_download_count(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={
                        "name": "web",
                        "pull_count": 42,
                        "last_updated": "2025-01-01",
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.get_repository_download_count",
            {"namespace": "acme", "repository_name": "web"},
            _credentials(),
        )
        assert out == {"pull_count": 42, "last_updated": "2025-01-01"}
        assert (
            _call(session, 1).args[1].endswith("/v2/namespaces/acme/repositories/web")
        )


# ---- tags ------------------------------------------------------------------


class TestTags:
    def test_list_tags_passes_filter(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={"count": 1, "results": [{"name": "v1.0"}]},
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.list_tags",
            {
                "namespace": "acme",
                "repository_name": "web",
                "name": "v1",
                "page_size": 50,
            },
            _credentials(),
        )
        assert out["results"][0]["name"] == "v1.0"
        list_call = _call(session, 1)
        assert list_call.kwargs["params"]["name"] == "v1"
        assert list_call.kwargs["params"]["page_size"] == 50

    def test_get_tag(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(200, json_body={"name": "latest", "digest": "sha256:..."}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.get_tag",
            {
                "namespace": "acme",
                "repository_name": "web",
                "tag": "latest",
            },
            _credentials(),
        )
        assert out["tag"]["name"] == "latest"
        call = _call(session, 1)
        assert call.args[0] == "GET"
        assert call.args[1] == (
            "https://hub.docker.com/v2/namespaces/acme/repositories/web/tags/latest"
        )

    def test_delete_tag_happy(self):
        session = fake_session([_login_response(), FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.delete_tag",
            {
                "namespace": "acme",
                "repository_name": "web",
                "tag": "old",
            },
            _credentials(),
        )
        assert out == {"ok": True}


# ---- registry: manifest ----------------------------------------------------


class TestImageManifest:
    def test_get_image_manifest_uses_registry_token(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"token": "reg-token"}),
                FakeResponse(
                    200,
                    json_body={
                        "schemaVersion": 2,
                        "config": {"digest": "sha256:abc"},
                        "layers": [],
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.get_image_manifest",
            {
                "namespace": "library",
                "repository_name": "nginx",
                "tag": "latest",
            },
            _credentials(),
        )
        assert out["manifest"]["config"]["digest"] == "sha256:abc"
        auth_call = _call(session, 0)
        assert "auth.docker.io" in auth_call.args[1]
        assert auth_call.kwargs["params"]["scope"] == "repository:library/nginx:pull"
        manifest_call = _call(session, 1)
        assert manifest_call.kwargs["headers"]["Authorization"] == "Bearer reg-token"
        assert "manifest" in manifest_call.kwargs["headers"]["Accept"]


# ---- org / teams -----------------------------------------------------------


class TestOrgs:
    def test_list_org_teams(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={"count": 1, "results": [{"id": 1, "name": "owners"}]},
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.list_org_teams",
            {"org_name": "acme"},
            _credentials(),
        )
        assert out["results"][0]["name"] == "owners"

    def test_list_team_members(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={"results": [{"username": "alice"}]},
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.list_team_members",
            {"org_name": "acme", "team_name": "owners"},
            _credentials(),
        )
        assert out["results"][0]["username"] == "alice"


# ---- vulnerabilities -------------------------------------------------------


class TestVulnerabilities:
    def test_list_repository_vulnerabilities(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={
                        "results": [
                            {
                                "tag": "latest",
                                "vulnerabilities": {"critical": 0, "high": 1},
                            }
                        ]
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.list_repository_vulnerabilities",
            {"namespace": "acme", "repository_name": "web"},
            _credentials(),
        )
        assert out["results"][0]["vulnerabilities"]["high"] == 1


# ---- webhooks --------------------------------------------------------------


class TestWebhooks:
    def test_list_webhooks_scrubs_secrets(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={
                        "count": 1,
                        "results": [
                            {
                                "id": 7,
                                "name": "ci",
                                "active": True,
                                "hook_url": "https://ci.example.com/hook",
                                "hook_url_token": "super-secret",
                                "secret": "another-secret",
                            }
                        ],
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.list_repository_webhooks",
            {"namespace": "acme", "repository_name": "web"},
            _credentials(),
        )
        assert out["results"][0]["id"] == 7
        assert "hook_url_token" not in out["results"][0]
        assert "secret" not in out["results"][0]
        # The (non-secret) URL is fine to surface; only the signing token leaks.
        assert out["results"][0]["hook_url"] == "https://ci.example.com/hook"

    def test_create_webhook_scrubs_response_secret(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    201,
                    json_body={
                        "id": 9,
                        "name": "ci",
                        "webhook_url": "https://ci.example.com/hook",
                        "secret": "leaked-on-create",
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.create_repository_webhook",
            {
                "namespace": "acme",
                "repository_name": "web",
                "name": "ci",
                "webhook_url": "https://ci.example.com/hook",
            },
            _credentials(),
        )
        assert out["webhook"]["id"] == 9
        assert "secret" not in out["webhook"]

    def test_delete_webhook_happy(self):
        session = fake_session([_login_response(), FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.delete_repository_webhook",
            {
                "namespace": "acme",
                "repository_name": "web",
                "webhook_id": 7,
            },
            _credentials(),
        )
        assert out == {"ok": True}


# ---- access tokens / collaborators ----------------------------------------


class TestAccess:
    def test_list_pats_scrubs_token_fields(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={
                        "count": 1,
                        "results": [
                            {
                                "uuid": "u-1",
                                "token_label": "ci",
                                "scopes": ["repo:read"],
                                "last_used": "2025-01-01",
                                "token": "dckr_pat_SHOULD_NEVER_LEAK",
                            }
                        ],
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.list_personal_access_tokens", {}, _credentials()
        )
        item = out["results"][0]
        assert item["token_label"] == "ci"
        assert "token" not in item

    def test_list_repository_collaborators(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={
                        "count": 1,
                        "results": [{"user": "bob", "permissions": {"read": True}}],
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.list_repository_collaborators",
            {"namespace": "alice", "repository_name": "web"},
            _credentials(),
        )
        assert out["results"][0]["user"] == "bob"


# ---- verify ----------------------------------------------------------------


class TestVerify:
    def test_verify_valid_token(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={"id": "u1", "username": "alice", "full_name": "A"},
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is True
        assert out["error_code"] == ""
        assert out["upstream_error"] == ""
        assert out["verified_capability_id"] == "docker_hub.whoami"
        # PAT -> JWT exchange, then exactly one probe request.
        assert session.request.call_count == 2
        assert _call(session, 0).args[1].endswith("/v2/auth/token")
        probe = _call(session, 1)
        assert probe.args[0] == "GET"
        assert probe.args[1] == "https://hub.docker.com/v2/user/"

    def test_whoami_returns_user(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={"id": "u1", "username": "alice", "full_name": "A"},
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("docker_hub.whoami", {}, _credentials())
        assert out["user"]["username"] == "alice"

    def test_verify_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is False
        assert out["error_code"] == INVALID_TOKEN
        assert out["verified_capability_id"] == "docker_hub.whoami"
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "docker_hub.whoami")
        assert not cap.get("destructive")


# ---- repositories: documented namespace routes ----------------------------


class TestRepositoryChecks:
    def test_check_repository_exists(self):
        session = fake_session([_login_response(), FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.check_repository",
            {"namespace": "acme", "repository_name": "web"},
            _credentials(),
        )
        assert out == {"exists": True}
        call = _call(session, 1)
        assert call.args[0] == "HEAD"
        assert call.args[1].endswith("/v2/namespaces/acme/repositories/web")

    def test_check_repository_missing(self):
        session = fake_session([_login_response(), FakeResponse(404, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.check_repository",
            {"namespace": "acme", "repository_name": "nope"},
            _credentials(),
        )
        assert out == {"exists": False}

    def test_check_tag(self):
        session = fake_session([_login_response(), FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.check_tag",
            {"namespace": "acme", "repository_name": "web", "tag": "v1"},
            _credentials(),
        )
        assert out == {"exists": True}
        call = _call(session, 1)
        assert call.args[0] == "HEAD"
        assert call.args[1].endswith("/v2/namespaces/acme/repositories/web/tags/v1")

    def test_check_repository_forbidden_is_not_visible(self):
        session = fake_session([_login_response(), FakeResponse(403, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.check_repository",
            {"namespace": "acme", "repository_name": "private"},
            _credentials(),
        )
        assert out == {"exists": False}
        assert session.request.call_count == 2

    def test_check_tag_forbidden_is_not_visible(self):
        session = fake_session([_login_response(), FakeResponse(403, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.check_tag",
            {"namespace": "acme", "repository_name": "web", "tag": "v1"},
            _credentials(),
        )
        assert out == {"exists": False}
        assert session.request.call_count == 2

    def test_check_repository_remints_on_401(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(401, text=""),
                _login_response(),
                FakeResponse(200, text=""),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.check_repository",
            {"namespace": "acme", "repository_name": "web"},
            _credentials(),
        )
        assert out == {"exists": True}
        assert _call(session, 2).args[1].endswith("/v2/auth/token")

    def test_check_repository_tags(self):
        session = fake_session([_login_response(), FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.check_repository_tags",
            {"namespace": "acme", "repository_name": "web"},
            _credentials(),
        )
        assert out == {"has_tags": True}
        call = _call(session, 1)
        assert call.args[0] == "HEAD"
        assert call.args[1] == (
            "https://hub.docker.com/v2/namespaces/acme/repositories/web/tags"
        )

    def test_check_repository_tags_empty(self):
        session = fake_session([_login_response(), FakeResponse(404, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.check_repository_tags",
            {"namespace": "acme", "repository_name": "web"},
            _credentials(),
        )
        assert out == {"has_tags": False}

    def test_check_tag_propagates_non_404(self):
        session = fake_session([_login_response(), FakeResponse(400, text="bad")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.check_tag",
                {"namespace": "acme", "repository_name": "web", "tag": "v1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestImmutableTags:
    def test_update_immutable_tags(self):
        session = fake_session(
            [_login_response(), FakeResponse(200, json_body={"name": "web"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.update_repository_immutable_tags",
            {
                "namespace": "acme",
                "repository_name": "web",
                "immutable_tags": True,
                "immutable_tags_rules": ["v.*"],
            },
            _credentials(),
        )
        assert out["repository"]["name"] == "web"
        call = _call(session, 1)
        assert call.args[0] == "PATCH"
        assert call.args[1].endswith(
            "/v2/namespaces/acme/repositories/web/immutabletags"
        )
        assert call.kwargs["json"] == {
            "immutable_tags": True,
            "immutable_tags_rules": ["v.*"],
        }

    def test_update_immutable_tags_defaults_rules_to_empty(self):
        session = fake_session([_login_response(), FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "docker_hub.update_repository_immutable_tags",
            {"namespace": "acme", "repository_name": "web", "immutable_tags": False},
            _credentials(),
        )
        assert _call(session, 1).kwargs["json"] == {
            "immutable_tags": False,
            "immutable_tags_rules": [],
        }

    def test_update_immutable_tags_requires_flag(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.update_repository_immutable_tags",
                {"namespace": "acme", "repository_name": "web"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_verify_immutable_tags(self):
        session = fake_session(
            [_login_response(), FakeResponse(200, json_body={"tags": ["v1", "v2"]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.verify_repository_immutable_tags",
            {"namespace": "acme", "repository_name": "web", "regex": "^v"},
            _credentials(),
        )
        assert out == {"tags": ["v1", "v2"]}
        call = _call(session, 1)
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/immutabletags/verify")
        assert call.kwargs["json"] == {"regex": "^v"}


class TestRepositoryTeams:
    def test_assign_repository_team(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={
                        "group_id": 5,
                        "group_name": "dev",
                        "permission": "write",
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.assign_repository_team",
            {
                "namespace": "acme",
                "repository_name": "web",
                "group_id": 5,
                "permission": "write",
            },
            _credentials(),
        )
        assert out["assignment"]["group_name"] == "dev"
        call = _call(session, 1)
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v2/repositories/acme/web/groups")
        assert call.kwargs["json"] == {"group_id": 5, "permission": "write"}

    def test_assign_repository_team_accepts_digit_string(self):
        session = fake_session([_login_response(), FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "docker_hub.assign_repository_team",
            {
                "namespace": "acme",
                "repository_name": "web",
                "group_id": "7",
                "permission": "read",
            },
            _credentials(),
        )
        assert _call(session, 1).kwargs["json"] == {"group_id": 7, "permission": "read"}

    @pytest.mark.parametrize("group_id", ["dev", True, 1.5])
    def test_assign_repository_team_rejects_non_integer_group(self, group_id):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.assign_repository_team",
                {
                    "namespace": "acme",
                    "repository_name": "web",
                    "group_id": group_id,
                    "permission": "write",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "group_id" in exc.value.message

    def test_assign_repository_team_rejects_bad_permission(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.assign_repository_team",
                {
                    "namespace": "acme",
                    "repository_name": "web",
                    "group_id": 5,
                    "permission": "owner",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- org teams: management -------------------------------------------------


class TestOrgTeamManagement:
    def test_list_org_teams_passes_filters(self):
        session = fake_session(
            [_login_response(), FakeResponse(200, json_body={"results": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "docker_hub.list_org_teams",
            {"org_name": "acme", "username": "bob", "search": "dev"},
            _credentials(),
        )
        assert _call(session, 1).kwargs["params"] == {
            "username": "bob",
            "search": "dev",
        }

    def test_list_team_members_passes_pagination(self):
        session = fake_session(
            [_login_response(), FakeResponse(200, json_body={"results": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "docker_hub.list_team_members",
            {"org_name": "acme", "team_name": "dev", "page": 2, "search": "bo"},
            _credentials(),
        )
        assert _call(session, 1).kwargs["params"] == {"page": 2, "search": "bo"}

    def test_get_org_team(self):
        session = fake_session(
            [_login_response(), FakeResponse(200, json_body={"id": 5, "name": "dev"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.get_org_team",
            {"org_name": "acme", "team_name": "dev"},
            _credentials(),
        )
        assert out["team"]["id"] == 5
        call = _call(session, 1)
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/v2/orgs/acme/groups/dev")

    def test_create_org_team(self):
        session = fake_session(
            [_login_response(), FakeResponse(201, json_body={"id": 6, "name": "ops"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.create_org_team",
            {"org_name": "acme", "name": "ops", "description": "Ops team"},
            _credentials(),
        )
        assert out["team"]["id"] == 6
        call = _call(session, 1)
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v2/orgs/acme/groups")
        assert call.kwargs["json"] == {"name": "ops", "description": "Ops team"}

    def test_update_org_team(self):
        session = fake_session(
            [_login_response(), FakeResponse(200, json_body={"name": "dev2"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.update_org_team",
            {"org_name": "acme", "team_name": "dev", "name": "dev2", "role": "editor"},
            _credentials(),
        )
        assert out["team"]["name"] == "dev2"
        call = _call(session, 1)
        assert call.args[0] == "PATCH"
        assert call.args[1].endswith("/v2/orgs/acme/groups/dev")
        assert call.kwargs["json"] == {"name": "dev2", "role": "editor"}

    def test_update_org_team_requires_a_field(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.update_org_team",
                {"org_name": "acme", "team_name": "dev"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_org_team(self):
        session = fake_session([_login_response(), FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.delete_org_team",
            {"org_name": "acme", "team_name": "dev"},
            _credentials(),
        )
        assert out == {"ok": True}
        call = _call(session, 1)
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/v2/orgs/acme/groups/dev")

    def test_add_team_member(self):
        session = fake_session([_login_response(), FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.add_team_member",
            {"org_name": "acme", "team_name": "dev", "member": "bob"},
            _credentials(),
        )
        assert out == {"ok": True}
        call = _call(session, 1)
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v2/orgs/acme/groups/dev/members")
        assert call.kwargs["json"] == {"member": "bob"}

    def test_remove_team_member(self):
        session = fake_session([_login_response(), FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.remove_team_member",
            {"org_name": "acme", "team_name": "dev", "username": "bob"},
            _credentials(),
        )
        assert out == {"ok": True}
        call = _call(session, 1)
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/v2/orgs/acme/groups/dev/members/bob")


# ---- org members -----------------------------------------------------------


class TestOrgMembers:
    def test_list_org_members_passes_filters(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={"count": 1, "results": [{"username": "bob"}]},
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.list_org_members",
            {
                "org_name": "acme",
                "search": "bo",
                "invites": True,
                "role": "owner",
                "page_size": 10,
            },
            _credentials(),
        )
        assert out["results"][0]["username"] == "bob"
        call = _call(session, 1)
        assert call.args[1].endswith("/v2/orgs/acme/members")
        assert call.kwargs["params"] == {
            "search": "bo",
            "invites": "true",
            "role": "owner",
            "page_size": 10,
        }

    def test_export_org_members_returns_csv_text(self):
        csv = "Name,Username,Email\nBob,bob,bob@example.com\n"
        session = fake_session(
            [
                _login_response(),
                FakeResponse(200, text=csv, headers={"Content-Type": "text/csv"}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.export_org_members", {"org_name": "acme"}, _credentials()
        )
        assert out == {"csv": csv}
        assert _call(session, 1).args[1].endswith("/v2/orgs/acme/members/export")

    def test_update_org_member_role(self):
        session = fake_session(
            [_login_response(), FakeResponse(200, json_body={"role": "editor"})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.update_org_member_role",
            {"org_name": "acme", "username": "bob", "role": "editor"},
            _credentials(),
        )
        assert out["member"]["role"] == "editor"
        call = _call(session, 1)
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/v2/orgs/acme/members/bob")
        assert call.kwargs["json"] == {"role": "editor"}

    def test_remove_org_member(self):
        session = fake_session([_login_response(), FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.remove_org_member",
            {"org_name": "acme", "username": "bob"},
            _credentials(),
        )
        assert out == {"ok": True}
        call = _call(session, 1)
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/v2/orgs/acme/members/bob")


# ---- org invites -----------------------------------------------------------


class TestOrgInvites:
    def test_list_org_invites(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={"data": [{"id": "inv-1", "invitee": "bob"}]},
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.list_org_invites", {"org_name": "acme"}, _credentials()
        )
        assert out["data"][0]["id"] == "inv-1"
        assert _call(session, 1).args[1].endswith("/v2/orgs/acme/invites")

    def test_create_org_invites(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    202,
                    json_body={"invitees": [{"invitee": "bob", "status": "invited"}]},
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.create_org_invites",
            {
                "org_name": "acme",
                "invitees": ["bob", "carol@example.com"],
                "team": "dev",
                "role": "member",
                "dry_run": True,
            },
            _credentials(),
        )
        assert out["invitees"][0]["invitee"] == "bob"
        call = _call(session, 1)
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/v2/invites/bulk")
        assert call.kwargs["json"] == {
            "org": "acme",
            "invitees": ["bob", "carol@example.com"],
            "team": "dev",
            "role": "member",
            "dry_run": True,
        }

    def test_create_org_invites_rejects_non_list(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.create_org_invites",
                {"org_name": "acme", "invitees": "bob"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_org_invites_rejects_empty_list(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.create_org_invites",
                {"org_name": "acme", "invitees": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_resend_org_invite(self):
        session = fake_session(
            [_login_response(), _invites_response(), FakeResponse(204, text="")]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.resend_org_invite",
            {"org_name": "acme", "invite_id": "inv-1"},
            _credentials(),
        )
        assert out == {"ok": True}
        lookup = _call(session, 1)
        assert lookup.args[0] == "GET"
        assert lookup.args[1].endswith("/v2/orgs/acme/invites")
        call = _call(session, 2)
        assert call.args[0] == "PATCH"
        assert call.args[1].endswith("/v2/invites/inv-1/resend")

    def test_cancel_org_invite(self):
        session = fake_session(
            [_login_response(), _invites_response(), FakeResponse(204, text="")]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.cancel_org_invite",
            {"org_name": "acme", "invite_id": "inv-1"},
            _credentials(),
        )
        assert out == {"ok": True}
        call = _call(session, 2)
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/v2/invites/inv-1")

    @pytest.mark.parametrize(
        "capability", ["docker_hub.cancel_org_invite", "docker_hub.resend_org_invite"]
    )
    def test_invite_from_other_org_is_rejected(self, capability):
        session = fake_session([_login_response(), _invites_response()])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                capability,
                {"org_name": "acme", "invite_id": "other-org-invite"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND
        assert session.request.call_count == 2


# ---- org settings ----------------------------------------------------------


class TestOrgSettings:
    def test_get_org_settings(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(200, json_body={"restricted_images": {"enabled": False}}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.get_org_settings", {"org_name": "acme"}, _credentials()
        )
        assert out["settings"]["restricted_images"]["enabled"] is False
        assert _call(session, 1).args[1].endswith("/v2/orgs/acme/settings")

    def test_update_org_settings(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(200, json_body={"restricted_images": {"enabled": True}}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.update_org_settings",
            {
                "org_name": "acme",
                "enabled": True,
                "allow_official_images": True,
                "allow_verified_publishers": False,
            },
            _credentials(),
        )
        assert out["settings"]["restricted_images"]["enabled"] is True
        call = _call(session, 1)
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {
            "restricted_images": {
                "enabled": True,
                "allow_official_images": True,
                "allow_verified_publishers": False,
            }
        }

    def test_update_org_settings_requires_all_flags(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.update_org_settings",
                {"org_name": "acme", "enabled": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- org access tokens -----------------------------------------------------


class TestOrgAccessTokens:
    def test_list_scrubs_token(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={
                        "total": 1,
                        "next": None,
                        "previous": None,
                        "results": [
                            {"id": "oat-1", "label": "ci", "token": "dckr_oat_X"}
                        ],
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.list_org_access_tokens",
            {"org_name": "acme", "page": 1},
            _credentials(),
        )
        assert out["total"] == 1
        assert out["results"][0]["label"] == "ci"
        assert "token" not in out["results"][0]
        call = _call(session, 1)
        assert call.args[1].endswith("/v2/orgs/acme/access-tokens")
        assert call.kwargs["params"] == {"page": 1}

    def test_get_scrubs_token(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(200, json_body={"id": "oat-1", "token": "dckr_oat_X"}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.get_org_access_token",
            {"org_name": "acme", "access_token_id": "oat-1"},
            _credentials(),
        )
        assert out["access_token"] == {"id": "oat-1"}
        assert _call(session, 1).args[1].endswith("/v2/orgs/acme/access-tokens/oat-1")

    def test_update(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={"id": "oat-1", "is_active": False, "token": "x"},
                ),
            ]
        )
        adapter = _adapter_with(session)
        resources = [
            {"type": "TYPE_REPO", "path": "acme/*", "scopes": ["scope-image-pull"]}
        ]
        out = adapter.execute(
            "docker_hub.update_org_access_token",
            {
                "org_name": "acme",
                "access_token_id": "oat-1",
                "is_active": False,
                "resources": resources,
            },
            _credentials(),
        )
        assert out["access_token"] == {"id": "oat-1", "is_active": False}
        call = _call(session, 1)
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"resources": resources, "is_active": False}

    def test_update_requires_a_field(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.update_org_access_token",
                {"org_name": "acme", "access_token_id": "oat-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([_login_response(), FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.delete_org_access_token",
            {"org_name": "acme", "access_token_id": "oat-1"},
            _credentials(),
        )
        assert out == {"ok": True}
        call = _call(session, 1)
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/v2/orgs/acme/access-tokens/oat-1")


# ---- audit logs ------------------------------------------------------------


class TestAuditLogs:
    def test_list_audit_logs_passes_filters(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={"logs": [{"action": "repo.tag.push", "actor": "bob"}]},
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.list_audit_logs",
            {
                "account": "acme",
                "action": "repo.tag.push",
                "actor": "bob",
                "from": "2025-01-01T00:00:00Z",
                "page_size": 50,
            },
            _credentials(),
        )
        assert out["logs"][0]["actor"] == "bob"
        call = _call(session, 1)
        assert call.args[1].endswith("/v2/auditlogs/acme")
        assert call.kwargs["params"] == {
            "action": "repo.tag.push",
            "actor": "bob",
            "from": "2025-01-01T00:00:00Z",
            "page_size": 50,
        }

    def test_list_audit_log_actions(self):
        actions = {"repo": {"actions": [{"name": "repo.tag.push"}]}}
        session = fake_session(
            [_login_response(), FakeResponse(200, json_body={"actions": actions})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.list_audit_log_actions", {"account": "acme"}, _credentials()
        )
        assert out == {"actions": actions}
        assert _call(session, 1).args[1].endswith("/v2/auditlogs/acme/actions")


# ---- personal access tokens: management -----------------------------------


class TestPersonalAccessTokenManagement:
    def test_get_scrubs_token(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={
                        "uuid": "u-1",
                        "token_label": "ci",
                        "token": "dckr_pat_X",
                    },
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.get_personal_access_token", {"uuid": "u-1"}, _credentials()
        )
        assert out["access_token"] == {"uuid": "u-1", "token_label": "ci"}
        assert _call(session, 1).args[1].endswith("/v2/access-tokens/u-1")

    def test_update(self):
        session = fake_session(
            [
                _login_response(),
                FakeResponse(
                    200,
                    json_body={"uuid": "u-1", "is_active": False, "token": ""},
                ),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.update_personal_access_token",
            {"uuid": "u-1", "is_active": False, "token_label": "old-ci"},
            _credentials(),
        )
        assert "token" not in out["access_token"]
        call = _call(session, 1)
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"token_label": "old-ci", "is_active": False}

    def test_update_requires_a_field(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "docker_hub.update_personal_access_token",
                {"uuid": "u-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([_login_response(), FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "docker_hub.delete_personal_access_token", {"uuid": "u-1"}, _credentials()
        )
        assert out == {"ok": True}
        call = _call(session, 1)
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/v2/access-tokens/u-1")
