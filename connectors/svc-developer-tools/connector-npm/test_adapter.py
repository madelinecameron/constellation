"""Tests for the npm Registry adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, REGISTRY_BASE, NpmAdapter
from capabilities import CAPABILITIES


def _adapter_with(registry_session=None, api_session=None) -> NpmAdapter:
    adapter = NpmAdapter()
    if registry_session is not None:
        bound_reg = registry_session
        adapter._registry_factory = lambda session=None: HTTPClient(
            base_url=REGISTRY_BASE, session=bound_reg, backoff_base=0, backoff_max=0
        )
    if api_session is not None:
        bound_api = api_session
        adapter._api_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=bound_api, backoff_base=0, backoff_max=0
        )
    return adapter


def _credentials() -> dict:
    return {"access_token": "npm_test"}


def _call(session, index: int = 0):
    return session.request.call_args_list[index]


# ---- request plumbing ------------------------------------------------------


class TestPlumbing:
    def test_sets_bearer_auth_header(self):
        session = fake_session([FakeResponse(200, json_body={"username": "u"})])
        adapter = _adapter_with(registry_session=session)
        adapter.execute("npm.whoami", {}, _credentials())
        headers = _call(session).kwargs["headers"]
        assert headers["Authorization"] == "Bearer npm_test"

    def test_accepts_api_key_alias(self):
        session = fake_session([FakeResponse(200, json_body={"username": "u"})])
        adapter = _adapter_with(registry_session=session)
        adapter.execute("npm.whoami", {}, {"api_key": "classic-token"})
        headers = _call(session).kwargs["headers"]
        assert headers["Authorization"] == "Bearer classic-token"

    def test_missing_token_raises_bad_request(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("npm.whoami", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability_raises_bad_request(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("npm.does_not_exist", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_non_json_response_maps_upstream(self):
        session = fake_session([FakeResponse(200, text="<html/>")])
        adapter = _adapter_with(registry_session=session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("npm.whoami", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR


# ---- identity --------------------------------------------------------------


class TestIdentity:
    def test_whoami_returns_username(self):
        session = fake_session([FakeResponse(200, json_body={"username": "alice"})])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute("npm.whoami", {}, _credentials())
        assert out == {"username": "alice"}
        assert _call(session).args[0] == "GET"
        assert _call(session).args[1].endswith("/-/whoami")

    def test_whoami_scrubs_token_fields(self):
        session = fake_session(
            [FakeResponse(200, json_body={"username": "alice", "token": "leak"})]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute("npm.whoami", {}, _credentials())
        assert "token" not in out

    def test_list_user_packages_resolves_username_from_whoami(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"username": "alice"}),
                FakeResponse(
                    200, json_body={"foo": "owner", "@scope/bar": "maintainer"}
                ),
            ]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute("npm.list_user_packages", {}, _credentials())
        names = {p["name"]: p["role"] for p in out["packages"]}
        assert names == {"foo": "owner", "@scope/bar": "maintainer"}

    def test_list_user_packages_uses_supplied_username(self):
        session = fake_session([FakeResponse(200, json_body={"foo": "owner"})])
        adapter = _adapter_with(registry_session=session)
        adapter.execute("npm.list_user_packages", {"username": "bob"}, _credentials())
        url = _call(session).args[1]
        assert url.endswith("/-/user/bob/package")

    def test_list_user_orgs_shape(self):
        session = fake_session(
            [FakeResponse(200, json_body={"acme": "owner", "widgets": "developer"})]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute("npm.list_user_orgs", {}, _credentials())
        roles = {o["name"]: o["role"] for o in out["orgs"]}
        assert roles == {"acme": "owner", "widgets": "developer"}


# ---- packages --------------------------------------------------------------


class TestPackages:
    def test_get_package_encodes_scope(self):
        session = fake_session([FakeResponse(200, json_body={"name": "@s/p"})])
        adapter = _adapter_with(registry_session=session)
        adapter.execute("npm.get_package", {"package_name": "@s/p"}, _credentials())
        url = _call(session).args[1]
        assert url.endswith("/@s%2Fp")

    def test_get_package_requires_name(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("npm.get_package", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list_versions_extracts_keys_and_times(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "versions": {"1.0.0": {}, "1.1.0": {}},
                        "time": {"1.0.0": "2025-01-01", "1.1.0": "2025-02-01"},
                    },
                )
            ]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.list_versions", {"package_name": "foo"}, _credentials()
        )
        versions = {v["version"]: v["published_at"] for v in out["versions"]}
        assert versions == {"1.0.0": "2025-01-01", "1.1.0": "2025-02-01"}


# ---- dist-tags -------------------------------------------------------------


class TestDistTags:
    def test_set_dist_tag_happy_path(self):
        session = fake_session([FakeResponse(200, json_body={"ok": True})])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.set_dist_tag",
            {
                "package_name": "foo",
                "tag": "next",
                "version": "2.0.0",
            },
            _credentials(),
        )
        assert out == {"ok": True}
        call = _call(session)
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/-/package/foo/dist-tags/next")
        assert call.kwargs["data"] == '"2.0.0"'

    def test_delete_dist_tag_rejects_latest(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.delete_dist_tag",
                {"package_name": "foo", "tag": "latest"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- lifecycle -------------------------------------------------------------


class TestLifecycle:
    def test_deprecate_requires_message(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.deprecate_version",
                {"package_name": "foo", "version": "1.0.0"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_deprecate_marks_version_and_puts_doc(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "_id": "foo",
                        "_rev": "1-abc",
                        "name": "foo",
                        "versions": {"1.0.0": {"name": "foo", "version": "1.0.0"}},
                    },
                ),
                FakeResponse(200, json_body={"ok": True}),
            ]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.deprecate_version",
            {
                "package_name": "foo",
                "version": "1.0.0",
                "message": "use bar",
            },
            _credentials(),
        )
        assert out == {"ok": True}
        put_call = _call(session, 1)
        assert put_call.args[0] == "PUT"
        body = put_call.kwargs["json"]
        assert body["versions"]["1.0.0"]["deprecated"] == "use bar"
        assert body["_rev"] == "1-abc"

    def test_deprecate_missing_version_maps_upstream(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "_id": "foo",
                        "_rev": "1-abc",
                        "name": "foo",
                        "versions": {"1.0.0": {}},
                    },
                )
            ]
        )
        adapter = _adapter_with(registry_session=session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.deprecate_version",
                {
                    "package_name": "foo",
                    "version": "9.9.9",
                    "message": "x",
                },
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR

    def test_unpublish_round_trips_rev(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "_id": "foo",
                        "_rev": "2-def",
                        "name": "foo",
                        "versions": {"1.0.0": {}, "2.0.0": {}},
                        "dist-tags": {"latest": "2.0.0", "old": "1.0.0"},
                    },
                ),
                FakeResponse(200, json_body={"ok": True}),
            ]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.unpublish_version",
            {"package_name": "foo", "version": "1.0.0"},
            _credentials(),
        )
        assert out == {"ok": True}
        put_call = _call(session, 1)
        assert put_call.args[1].endswith("/foo/-rev/2-def")
        body = put_call.kwargs["json"]
        assert "1.0.0" not in body["versions"]
        # dist-tag pointing at the removed version is dropped.
        assert "old" not in body["dist-tags"]


# ---- maintainers -----------------------------------------------------------


class TestMaintainers:
    def test_list_maintainers(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "maintainers": [{"name": "alice", "email": "a@x"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.list_maintainers", {"package_name": "foo"}, _credentials()
        )
        assert out["maintainers"][0]["name"] == "alice"

    def test_add_maintainer_happy_path(self):
        session = fake_session([FakeResponse(200, json_body={"ok": True})])
        adapter = _adapter_with(registry_session=session)
        adapter.execute(
            "npm.add_maintainer",
            {"package_name": "foo", "username": "bob"},
            _credentials(),
        )
        call = _call(session)
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/-/package/foo/collaborators/bob")
        assert call.kwargs["json"]["permissions"] == "read-write"


# ---- search ----------------------------------------------------------------


class TestSearch:
    def test_search_forwards_optional_params(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"objects": [{"package": {"name": "foo"}}], "total": 1},
                )
            ]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.search",
            {"text": "foo", "size": 5, "from": 10, "quality": 0.8},
            _credentials(),
        )
        assert out["total"] == 1
        params = _call(session).kwargs["params"]
        assert params == {"text": "foo", "size": 5, "from": 10, "quality": 0.8}

    def test_search_requires_text(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("npm.search", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- downloads -------------------------------------------------------------


class TestDownloads:
    def test_point_uses_api_host(self):
        api = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "downloads": 1234,
                        "start": "2025-01-01",
                        "end": "2025-01-07",
                        "package": "foo",
                    },
                )
            ]
        )
        adapter = _adapter_with(api_session=api)
        out = adapter.execute(
            "npm.get_downloads_point",
            {"package_name": "foo", "period": "last-week"},
            _credentials(),
        )
        assert out["downloads"] == 1234
        url = _call(api).args[1]
        assert url.startswith(API_BASE)
        assert url.endswith("/downloads/point/last-week/foo")

    def test_range_returns_downloads_list(self):
        api = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "downloads": [
                            {"day": "2025-01-01", "downloads": 1},
                            {"day": "2025-01-02", "downloads": 2},
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(api_session=api)
        out = adapter.execute(
            "npm.get_downloads_range",
            {"package_name": "foo", "start": "2025-01-01", "end": "2025-01-02"},
            _credentials(),
        )
        assert len(out["downloads"]) == 2


# ---- orgs ------------------------------------------------------------------


class TestOrgs:
    def test_list_members(self):
        session = fake_session(
            [FakeResponse(200, json_body={"alice": "owner", "bob": "developer"})]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.list_org_members", {"org_name": "acme"}, _credentials()
        )
        roles = {m["username"]: m["role"] for m in out["members"]}
        assert roles == {"alice": "owner", "bob": "developer"}

    def test_list_teams_returns_list(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"name": "core"}, {"name": "qa"}])]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.list_org_teams", {"org_name": "acme"}, _credentials()
        )
        assert [t["name"] for t in out["teams"]] == ["core", "qa"]

    def test_list_team_members(self):
        session = fake_session([FakeResponse(200, json_body=["alice", "bob"])])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.list_team_members",
            {"org_name": "acme", "team_name": "core"},
            _credentials(),
        )
        assert out["members"] == ["alice", "bob"]


# ---- access ----------------------------------------------------------------


class TestAccess:
    def test_get_access_scrubs_tokens(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "access": "restricted",
                        "collaborators": {"alice": "read-write"},
                        "token": "secret",
                    },
                )
            ]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.get_package_access", {"package_name": "@s/p"}, _credentials()
        )
        assert "token" not in out
        assert out["access"] == "restricted"

    def test_set_access_validates_value(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.set_package_access",
                {"package_name": "@s/p", "access": "open"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_access_happy_path(self):
        session = fake_session([FakeResponse(200, json_body={"ok": True})])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.set_package_access",
            {"package_name": "@s/p", "access": "public"},
            _credentials(),
        )
        assert out == {"ok": True}
        call = _call(session)
        assert call.args[0] == "POST"
        assert call.kwargs["json"]["access"] == "public"

    def test_grant_requires_grantee(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.grant_package_access",
                {
                    "package_name": "@s/p",
                    "permissions": "read-only",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_grant_rejects_both_user_and_team(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.grant_package_access",
                {
                    "package_name": "@s/p",
                    "permissions": "read-only",
                    "username": "bob",
                    "org_name": "acme",
                    "team_name": "core",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_grant_team_path(self):
        session = fake_session([FakeResponse(200, json_body={"ok": True})])
        adapter = _adapter_with(registry_session=session)
        adapter.execute(
            "npm.grant_package_access",
            {
                "package_name": "@s/p",
                "permissions": "read-write",
                "org_name": "acme",
                "team_name": "core",
            },
            _credentials(),
        )
        call = _call(session)
        assert call.args[0] == "PUT"
        assert call.args[1].endswith("/-/team/acme/core/package")
        assert call.kwargs["json"] == {
            "package": "@s/p",
            "permissions": "read-write",
        }

    def test_revoke_user_path(self):
        session = fake_session([FakeResponse(200, json_body={"ok": True})])
        adapter = _adapter_with(registry_session=session)
        adapter.execute(
            "npm.revoke_package_access",
            {"package_name": "@s/p", "username": "bob"},
            _credentials(),
        )
        call = _call(session)
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith("/-/package/@s%2Fp/collaborators/bob")


# ---- audit -----------------------------------------------------------------


class TestAudit:
    def test_audit_requires_object_payload(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.security_audit", {"audit_payload": "nope"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_audit_quick_uses_quick_endpoint(self):
        session = fake_session([FakeResponse(200, json_body={"advisories": {}})])
        adapter = _adapter_with(registry_session=session)
        adapter.execute(
            "npm.security_audit",
            {"audit_payload": {"name": "x"}, "quick": True},
            _credentials(),
        )
        call = _call(session)
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/-/npm/v1/security/audits/quick")


# ---- stars -----------------------------------------------------------------


class TestStars:
    def test_star_adds_user_to_users_map(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"username": "alice"}),
                FakeResponse(
                    200,
                    json_body={
                        "_id": "foo",
                        "_rev": "3-ghi",
                        "name": "foo",
                        "users": {"bob": True},
                    },
                ),
                FakeResponse(200, json_body={"ok": True}),
            ]
        )
        adapter = _adapter_with(registry_session=session)
        adapter.execute(
            "npm.star_package",
            {"package_name": "foo"},
            _credentials(),
        )
        put_call = _call(session, 2)
        body = put_call.kwargs["json"]
        assert body["users"] == {"bob": True, "alice": True}
        assert body["_rev"] == "3-ghi"

    def test_unstar_removes_user(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"username": "alice"}),
                FakeResponse(
                    200,
                    json_body={
                        "_id": "foo",
                        "_rev": "4-jkl",
                        "name": "foo",
                        "users": {"alice": True, "bob": True},
                    },
                ),
                FakeResponse(200, json_body={"ok": True}),
            ]
        )
        adapter = _adapter_with(registry_session=session)
        adapter.execute(
            "npm.unstar_package",
            {"package_name": "foo"},
            _credentials(),
        )
        put_call = _call(session, 2)
        assert put_call.kwargs["json"]["users"] == {"bob": True}


# ---- registry --------------------------------------------------------------


class TestRegistry:
    def test_ping(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute("npm.ping", {}, _credentials())
        assert out == {"ok": True, "details": {}}
        assert _call(session).args == ("GET", f"{REGISTRY_BASE}/-/ping")

    def test_list_registry_keys(self):
        key = {"keyid": "SHA256:abc", "keytype": "ecdsa-sha2-nistp256", "key": "MFk"}
        session = fake_session([FakeResponse(200, json_body={"keys": [key]})])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute("npm.list_registry_keys", {}, _credentials())
        assert out == {"keys": [key]}
        assert _call(session).args[1].endswith("/-/npm/v1/keys")

    def test_get_package_abbreviated_sets_accept(self):
        session = fake_session([FakeResponse(200, json_body={"name": "foo"})])
        adapter = _adapter_with(registry_session=session)
        adapter.execute(
            "npm.get_package",
            {"package_name": "foo", "abbreviated": True},
            _credentials(),
        )
        headers = _call(session).kwargs["headers"]
        assert headers["Accept"] == "application/vnd.npm.install-v1+json"


# ---- profile & tokens ------------------------------------------------------


class TestProfile:
    def test_get_user_scrubs_couch_credentials(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": "alice",
                        "derived_key": "x",
                        "salt": "y",
                        "password": "p",
                        "password_scheme": "pbkdf2",
                        "token": "t",
                    },
                )
            ]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute("npm.get_user", {"username": "alice"}, _credentials())
        assert out == {"user": {"name": "alice"}}
        assert _call(session).args[1].endswith("/-/user/org.couchdb.user:alice")

    def test_get_profile(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "name": "alice",
                        "tfa": {"mode": "auth"},
                        "token": "t",
                        "password": "p",
                        "newPassword": "n",
                    },
                )
            ]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute("npm.get_profile", {}, _credentials())
        assert out == {"profile": {"name": "alice", "tfa": {"mode": "auth"}}}
        assert _call(session).args == ("GET", f"{REGISTRY_BASE}/-/npm/v1/user")

    def test_update_profile_sends_only_given_fields(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "fullname": "Al",
                        "token": "t",
                        "password": "p",
                        "newPassword": "n",
                    },
                )
            ]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.update_profile",
            {"fullname": "Al", "homepage": "", "password": "nope"},
            _credentials(),
        )
        call = _call(session)
        assert call.args == ("POST", f"{REGISTRY_BASE}/-/npm/v1/user")
        assert call.kwargs["json"] == {"fullname": "Al", "homepage": None}
        assert out == {"profile": {"fullname": "Al"}}

    def test_update_profile_rejects_clearing_email(self):
        session = fake_session([])
        adapter = _adapter_with(registry_session=session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("npm.update_profile", {"email": ""}, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_list_tokens_rejects_non_numeric_page(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("npm.list_tokens", {"page": "two"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update_profile_requires_a_field(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("npm.update_profile", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list_tokens_scrubs_and_paginates(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "objects": [{"key": "k1", "token": "abc123", "readonly": True}],
                        "total": 30,
                        "urls": {"next": "/-/npm/v1/tokens?page=2"},
                    },
                )
            ]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.list_tokens", {"page": 1, "per_page": 10}, _credentials()
        )
        assert out == {
            "tokens": [{"key": "k1", "readonly": True}],
            "total": 30,
            "next_page": 2,
        }
        call = _call(session)
        assert call.args[1].endswith("/-/npm/v1/tokens")
        assert call.kwargs["params"] == {"page": 1, "perPage": 10}

    def test_list_tokens_last_page(self):
        session = fake_session(
            [FakeResponse(200, json_body={"objects": [], "total": 0, "urls": {}})]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute("npm.list_tokens", {}, _credentials())
        assert out["next_page"] is None

    def test_revoke_token(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.revoke_token", {"token_key": "a1b2-c3"}, _credentials()
        )
        assert out == {"ok": True}
        call = _call(session)
        assert call.args[0] == "DELETE"
        assert call.args == ("DELETE", f"{REGISTRY_BASE}/-/npm/v1/tokens/token/a1b2-c3")


# ---- package removal -------------------------------------------------------


class TestUnpublishPackage:
    def test_requires_confirmation(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.unpublish_package",
                {"package_name": "foo", "confirm_package_name": "fo"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_deletes_with_rev(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"_id": "@s/p", "_rev": "5-x"}),
                FakeResponse(200, json_body={"ok": True}),
            ]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.unpublish_package",
            {"package_name": "@s/p", "confirm_package_name": "@s/p"},
            _credentials(),
        )
        assert out == {"ok": True}
        assert _call(session, 0).kwargs["params"] == {"write": "true"}
        delete = _call(session, 1)
        assert delete.args == ("DELETE", f"{REGISTRY_BASE}/@s%2Fp/-rev/5-x")


# ---- access extras ---------------------------------------------------------


class TestAccessExtras:
    def test_visibility(self):
        session = fake_session([FakeResponse(200, json_body={"public": False})])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.get_package_visibility", {"package_name": "@s/p"}, _credentials()
        )
        assert out == {"public": False}
        assert _call(session).args[1].endswith("/-/package/@s%2Fp/visibility")

    def test_list_collaborators(self):
        session = fake_session(
            [FakeResponse(200, json_body={"alice": "read-write", "bob": "read-only"})]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.list_package_collaborators", {"package_name": "foo"}, _credentials()
        )
        assert out["collaborators"] == [
            {"username": "alice", "permissions": "read-write"},
            {"username": "bob", "permissions": "read-only"},
        ]
        assert _call(session).args[1].endswith("/-/package/foo/collaborators")

    def test_set_mfa_automation(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(registry_session=session)
        adapter.execute(
            "npm.set_package_mfa",
            {"package_name": "foo", "mfa": "automation"},
            _credentials(),
        )
        call = _call(session)
        assert call.args == ("POST", f"{REGISTRY_BASE}/-/package/foo/access")
        assert call.kwargs["json"] == {
            "publish_requires_tfa": True,
            "automation_token_overrides_tfa": True,
        }

    def test_set_mfa_rejects_unknown_level(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.set_package_mfa",
                {"package_name": "foo", "mfa": "always"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- teams -----------------------------------------------------------------


class TestTeams:
    def test_list_org_packages(self):
        session = fake_session([FakeResponse(200, json_body={"@acme/a": "write"})])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.list_org_packages", {"org_name": "@acme"}, _credentials()
        )
        assert out == {"packages": [{"name": "@acme/a", "permissions": "write"}]}
        assert _call(session).args[1].endswith("/-/org/acme/package")

    def test_create_team(self):
        session = fake_session([FakeResponse(201, json_body={"name": "core"})])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.create_team",
            {"org_name": "acme", "team_name": "core", "description": "Core devs"},
            _credentials(),
        )
        call = _call(session)
        assert call.args == ("PUT", f"{REGISTRY_BASE}/-/org/acme/team")
        assert call.kwargs["json"] == {"name": "core", "description": "Core devs"}
        assert out == {"team": {"name": "core"}}

    def test_delete_team_encodes_segments(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(registry_session=session)
        adapter.execute(
            "npm.delete_team",
            {"org_name": "acme", "team_name": "../x"},
            _credentials(),
        )
        assert _call(session).args == (
            "DELETE",
            f"{REGISTRY_BASE}/-/team/acme/..%2Fx",
        )

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("npm.delete_team", {"org_name": "acme", "team_name": ".."}),
            ("npm.delete_team", {"org_name": "acme", "team_name": "acme:.."}),
            (
                "npm.remove_team_member",
                {"org_name": "..", "team_name": "org", "username": "bob"},
            ),
            ("npm.list_org_members", {"org_name": "."}),
            ("npm.revoke_trusted_publisher", {"package_name": "foo", "trust_id": ".."}),
            ("npm.revoke_token", {"token_key": ".."}),
            ("npm.get_package_version", {"package_name": "foo", "version": ".."}),
            ("npm.get_package", {"package_name": ".."}),
            ("npm.get_downloads_bulk", {"package_names": [".."], "period": "last-day"}),
        ],
    )
    def test_rejects_dot_segments(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(registry_session=session, api_session=session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_team_name_accepts_org_prefix(self):
        session = fake_session([FakeResponse(200, json_body=["alice"])])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.list_team_members",
            {"org_name": "@acme", "team_name": "@acme:core"},
            _credentials(),
        )
        assert out == {"members": ["alice"]}
        assert _call(session).args == ("GET", f"{REGISTRY_BASE}/-/team/acme/core/user")

    def test_org_handlers_strip_at(self):
        session = fake_session([FakeResponse(200, json_body={"bob": "admin"})])
        adapter = _adapter_with(registry_session=session)
        adapter.execute("npm.list_org_members", {"org_name": "@acme"}, _credentials())
        assert _call(session).args == ("GET", f"{REGISTRY_BASE}/-/org/acme/user")

    def test_list_org_packages_falls_back_to_user_scope(self):
        session = fake_session(
            [
                FakeResponse(404, json_body={"error": "not found"}),
                FakeResponse(200, json_body={"@alice/a": "write"}),
            ]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.list_org_packages", {"org_name": "alice"}, _credentials()
        )
        assert out == {"packages": [{"name": "@alice/a", "permissions": "write"}]}
        assert _call(session, 0).args[1].endswith("/-/org/alice/package")
        assert _call(session, 1).args[1].endswith("/-/user/alice/package")

    def test_add_team_member(self):
        session = fake_session([FakeResponse(201, json_body={})])
        adapter = _adapter_with(registry_session=session)
        adapter.execute(
            "npm.add_team_member",
            {"org_name": "acme", "team_name": "core", "username": "@bob"},
            _credentials(),
        )
        call = _call(session)
        assert call.args == ("PUT", f"{REGISTRY_BASE}/-/team/acme/core/user")
        assert call.kwargs["json"] == {"user": "bob"}

    def test_remove_team_member(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(registry_session=session)
        adapter.execute(
            "npm.remove_team_member",
            {"org_name": "acme", "team_name": "core", "username": "bob"},
            _credentials(),
        )
        call = _call(session)
        assert call.args == ("DELETE", f"{REGISTRY_BASE}/-/team/acme/core/user")
        assert call.kwargs["json"] == {"user": "bob"}

    def test_list_team_packages(self):
        session = fake_session([FakeResponse(200, json_body={"@acme/a": "read"})])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.list_team_packages",
            {"org_name": "acme", "team_name": "core"},
            _credentials(),
        )
        assert out == {"packages": [{"name": "@acme/a", "permissions": "read"}]}
        assert _call(session).args[1].endswith("/-/team/acme/core/package")


# ---- trusted publishing ----------------------------------------------------


_UUID_A = "11111111-1111-4111-8111-111111111111"
_UUID_B = "22222222-2222-4222-8222-222222222222"
_UUID_C = "33333333-3333-4333-8333-333333333333"
_UUID_D = "44444444-4444-4444-8444-444444444444"
_CIRCLECI = {
    "circleci_org_id": _UUID_A,
    "circleci_project_id": _UUID_B,
    "circleci_pipeline_definition_id": _UUID_C,
    "circleci_vcs_origin": "github.com/acme/app",
}


class TestTrust:
    def test_list(self):
        entry = {"id": "t1", "type": "github", "claims": {"repository": "a/b"}}
        session = fake_session([FakeResponse(200, json_body=[entry])])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.list_trusted_publishers", {"package_name": "foo"}, _credentials()
        )
        assert out == {"trusted_publishers": [entry]}
        assert _call(session).args == ("GET", f"{REGISTRY_BASE}/-/package/foo/trust")

    def test_add_github(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": "t1"}])])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.add_trusted_publisher",
            {
                "package_name": "@s/p",
                "provider_type": "github",
                "repository": "acme/app",
                "file": "release.yml",
                "environment": "prod",
            },
            _credentials(),
        )
        call = _call(session)
        assert call.args == ("POST", f"{REGISTRY_BASE}/-/package/@s%2Fp/trust")
        assert call.kwargs["json"] == [
            {
                "type": "github",
                "claims": {
                    "repository": "acme/app",
                    "workflow_ref": {"file": "release.yml"},
                    "environment": "prod",
                },
                "permissions": ["createPackage"],
            }
        ]
        assert out == {"trusted_publishers": [{"id": "t1"}]}

    def test_add_gitlab_stage_only(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(registry_session=session)
        adapter.execute(
            "npm.add_trusted_publisher",
            {
                "package_name": "foo",
                "provider_type": "gitlab",
                "project": "grp/app",
                "file": ".gitlab-ci.yml",
                "allow_publish": False,
                "allow_stage_publish": True,
            },
            _credentials(),
        )
        body = _call(session).kwargs["json"][0]
        assert body["claims"] == {
            "project_path": "grp/app",
            "ci_config_ref_uri": {"file": ".gitlab-ci.yml"},
        }
        assert body["permissions"] == ["createStagedPackage"]

    def test_add_circleci(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(registry_session=session)
        adapter.execute(
            "npm.add_trusted_publisher",
            {
                "package_name": "foo",
                "provider_type": "circleci",
                **_CIRCLECI,
                "circleci_context_ids": [_UUID_D],
            },
            _credentials(),
        )
        claims = _call(session).kwargs["json"][0]["claims"]
        assert claims == {
            "oidc.circleci.com/org-id": _UUID_A,
            "oidc.circleci.com/project-id": _UUID_B,
            "oidc.circleci.com/pipeline-definition-id": _UUID_C,
            "oidc.circleci.com/vcs-origin": "github.com/acme/app",
            "oidc.circleci.com/context-ids": [_UUID_D],
        }

    @pytest.mark.parametrize(
        "extra",
        [
            {"circleci_org_id": "o"},
            {"circleci_vcs_origin": "github.com/acme"},
            {"circleci_vcs_origin": "https://github.com/acme/app"},
            {"circleci_context_ids": _UUID_D},
            {"circleci_context_ids": ["c1"]},
            {"environment": "prod"},
        ],
    )
    def test_add_circleci_rejects_invalid_input(self, extra):
        session = fake_session([])
        adapter = _adapter_with(registry_session=session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.add_trusted_publisher",
                {
                    "package_name": "foo",
                    "provider_type": "circleci",
                    **_CIRCLECI,
                    **extra,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    @pytest.mark.parametrize(
        "provider,extra,file",
        [
            ("github", {"repository": "acme/app"}, "release.sh"),
            ("gitlab", {"project": "grp/app"}, "ci/.gitlab-ci.yml"),
        ],
    )
    def test_add_rejects_invalid_file(self, provider, extra, file):
        session = fake_session([])
        adapter = _adapter_with(registry_session=session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.add_trusted_publisher",
                {"package_name": "foo", "provider_type": provider, "file": file}
                | extra,
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_add_sends_otp_and_wraps_single_object(self):
        session = fake_session([FakeResponse(200, json_body={"id": "t1"})])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.add_trusted_publisher",
            {
                "package_name": "foo",
                "provider_type": "github",
                "repository": "acme/app",
                "file": "release.yaml",
                "otp": "123456",
            },
            _credentials(),
        )
        assert _call(session).kwargs["headers"]["npm-otp"] == "123456"
        assert out == {"trusted_publishers": [{"id": "t1"}]}

    def test_list_wraps_single_object(self):
        entry = {"id": "t1", "type": "github"}
        session = fake_session([FakeResponse(200, json_body=entry)])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.list_trusted_publishers", {"package_name": "foo"}, _credentials()
        )
        assert out == {"trusted_publishers": [entry]}
        assert "npm-otp" not in _call(session).kwargs["headers"]

    def test_otp_required_maps_bad_request(self):
        session = fake_session(
            [
                FakeResponse(
                    401,
                    json_body={"error": "otp required"},
                    headers={"WWW-Authenticate": "OTP"},
                )
            ]
        )
        adapter = _adapter_with(registry_session=session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.revoke_trusted_publisher",
                {"package_name": "foo", "trust_id": "t1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "one-time password" in exc.value.message

    def test_otp_required_detected_from_body(self):
        body = {"error": "This operation requires a one-time password."}
        session = fake_session([FakeResponse(401, json_body=body)])
        adapter = _adapter_with(registry_session=session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.list_trusted_publishers", {"package_name": "foo"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_add_github_rejects_workflow_path(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.add_trusted_publisher",
                {
                    "package_name": "foo",
                    "provider_type": "github",
                    "repository": "acme/app",
                    "file": ".github/workflows/release.yml",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_add_requires_a_permission(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.add_trusted_publisher",
                {
                    "package_name": "foo",
                    "provider_type": "github",
                    "repository": "acme/app",
                    "file": "release.yml",
                    "allow_publish": False,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_revoke(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(registry_session=session)
        adapter.execute(
            "npm.revoke_trusted_publisher",
            {"package_name": "foo", "trust_id": "t/1"},
            _credentials(),
        )
        assert _call(session).args == (
            "DELETE",
            f"{REGISTRY_BASE}/-/package/foo/trust/t%2F1",
        )


# ---- downloads extras ------------------------------------------------------


class TestDownloadsExtras:
    def test_bulk_joins_names(self):
        api = fake_session(
            [FakeResponse(200, json_body={"a": {"downloads": 1}, "b": None})]
        )
        adapter = _adapter_with(api_session=api)
        out = adapter.execute(
            "npm.get_downloads_bulk",
            {"package_names": ["a", "b"], "period": "last-month"},
            _credentials(),
        )
        assert out == {"downloads": {"a": {"downloads": 1}, "b": None}}
        assert _call(api).args[1] == f"{API_BASE}/downloads/point/last-month/a,b"

    def test_bulk_single_name_is_keyed(self):
        api = fake_session([FakeResponse(200, json_body={"downloads": 7})])
        adapter = _adapter_with(api_session=api)
        out = adapter.execute(
            "npm.get_downloads_bulk",
            {"package_names": ["a"], "period": "last-day"},
            _credentials(),
        )
        assert out == {"downloads": {"a": {"downloads": 7}}}

    def test_bulk_rejects_scoped(self):
        adapter = _adapter_with(api_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "npm.get_downloads_bulk",
                {"package_names": ["a", "@s/p"], "period": "last-day"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_version_downloads(self):
        api = fake_session(
            [
                FakeResponse(
                    200, json_body={"package": "@s/p", "downloads": {"1.0.0": 3}}
                )
            ]
        )
        adapter = _adapter_with(api_session=api)
        out = adapter.execute(
            "npm.get_version_downloads", {"package_name": "@s/p"}, _credentials()
        )
        assert out["downloads"] == {"1.0.0": 3}
        assert _call(api).args[1] == f"{API_BASE}/versions/@s%2Fp/last-week"


# ---- security extras -------------------------------------------------------


class TestSecurityExtras:
    def test_bulk_advisories(self):
        session = fake_session(
            [FakeResponse(200, json_body={"lodash": [{"id": 1, "severity": "high"}]})]
        )
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.bulk_advisories",
            {"packages": {"lodash": ["4.17.0"]}},
            _credentials(),
        )
        call = _call(session)
        assert call.args == (
            "POST",
            f"{REGISTRY_BASE}/-/npm/v1/security/advisories/bulk",
        )
        assert call.kwargs["json"] == {"lodash": ["4.17.0"]}
        assert out["advisories"]["lodash"][0]["severity"] == "high"

    def test_bulk_advisories_requires_map(self):
        adapter = _adapter_with(registry_session=fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("npm.bulk_advisories", {"packages": []}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_attestations(self):
        att = {"predicateType": "https://slsa.dev/provenance/v1", "bundle": {}}
        session = fake_session([FakeResponse(200, json_body={"attestations": [att]})])
        adapter = _adapter_with(registry_session=session)
        out = adapter.execute(
            "npm.get_attestations",
            {"package_name": "@s/p", "version": "1.2.3"},
            _credentials(),
        )
        assert out == {"attestations": [att]}
        assert _call(session).args[1] == (
            f"{REGISTRY_BASE}/-/npm/v1/attestations/@s%2Fp@1.2.3"
        )


# ---- verify ----------------------------------------------------------------


class TestVerify:
    def test_verify_valid_token_makes_one_whoami_request(self):
        session = fake_session([FakeResponse(200, json_body={"username": "alice"})])
        adapter = _adapter_with(registry_session=session)
        out = adapter.verify(_credentials())
        assert out["verified"] is True
        assert out["error_code"] == ""
        assert out["upstream_error"] == ""
        assert out["verified_capability_id"] == "npm.whoami"
        assert session.request.call_count == 1
        assert _call(session).args[:2] == ("GET", f"{REGISTRY_BASE}/-/whoami")

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"error": "unauthorized"})])
        adapter = _adapter_with(registry_session=session)
        out = adapter.verify(_credentials())
        assert out["verified"] is False
        assert out["error_code"] == INVALID_TOKEN
        assert out["verified_capability_id"] == "npm.whoami"
        assert session.request.call_count == 1

    def test_verify_probe_is_declared_and_not_destructive(self):
        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        assert "npm.whoami" in by_id
        assert not by_id["npm.whoami"].get("destructive")


# ---- capabilities catalog --------------------------------------------------


class TestCapabilitiesCatalog:
    def test_every_dispatched_capability_is_declared(self):
        declared = {c["capability_id"] for c in CAPABILITIES}
        adapter = NpmAdapter()
        # Probe the dispatch table by calling execute with a sentinel that
        # only fails at the handler lookup step, then collect the keys from
        # the source-of-truth handler map.
        dispatched = set()
        original_execute = adapter.execute

        def _capture(capability, params, credentials):
            dispatched.add(capability)
            raise RuntimeError("stop")

        # Inspect the handlers map directly by intercepting execute.
        try:
            original_execute("npm.whoami", {}, {"access_token": "t"})
        except Exception:
            pass
        # The above only verifies whoami works; use the module-level list
        # instead by walking the adapter class definition.
        import re
        from pathlib import Path

        src = Path(__file__).parent.joinpath("adapter.py").read_text()
        ids = set(re.findall(r'"(npm\.[a-z_]+)":\s+self\._', src))
        missing = ids - declared
        assert not missing, f"undeclared capabilities: {missing}"
        extra = declared - ids
        assert not extra, f"declared but not dispatched: {extra}"

    def test_descriptions_are_ui_friendly(self):
        for cap in CAPABILITIES:
            desc = cap["description"]
            assert len(desc) <= 200, f"{cap['capability_id']} description too long"
            assert "—" not in desc, (
                f"{cap['capability_id']} description contains em-dash"
            )

    def test_param_descriptions_are_ui_copy(self):
        def walk(node, cap_id):
            if isinstance(node, dict):
                desc = node.get("description")
                if isinstance(desc, str) and node.get("type"):
                    assert len(desc) <= 100, f"{cap_id}: {desc}"
                    assert "\u2014" not in desc and "\u2013" not in desc, cap_id
                for value in node.values():
                    walk(value, cap_id)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"]["properties"], cap["capability_id"])

    def test_writes_are_not_reads(self):
        write_prefixes = ("set_", "add_", "create_", "update_")
        removal_prefixes = ("remove_", "delete_", "revoke_")
        for cap in CAPABILITIES:
            action = cap["capability_id"].split(".", 1)[1]
            if action.startswith(write_prefixes):
                assert cap["effect"] != "read", cap["capability_id"]
            if action.startswith(removal_prefixes):
                assert cap["effect"] == "destructive", cap["capability_id"]

    def test_whoami_capability_is_exposed_for_verify(self):
        ids = {c["capability_id"] for c in CAPABILITIES}
        assert "npm.whoami" in ids
