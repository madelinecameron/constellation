"""Tests for the Tailscale adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, TailscaleAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> TailscaleAdapter:
    adapter = TailscaleAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(tailnet: str = "acme.com") -> dict:
    return {"api_key": "tskey-api-TEST", "tailnet_name": tailnet}


# ----------------------------------------------------------------------------
# Auth + dispatch
# ----------------------------------------------------------------------------


class TestAuth:
    def test_missing_api_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.list_devices", {}, {"tailnet_name": "acme.com"})
        assert exc.value.code == BAD_REQUEST

    def test_missing_tailnet(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.list_devices", {}, {"api_key": "tskey-api-x"})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_bearer_header_used(self):
        session = fake_session([FakeResponse(200, json_body={"devices": []})])
        adapter = _adapter_with(session)
        adapter.execute("tailscale.list_devices", {}, _credentials())
        kwargs = session.request.call_args.kwargs
        assert kwargs["headers"]["Authorization"] == "Bearer tskey-api-TEST"

    def test_tailnet_url_encoded(self):
        session = fake_session([FakeResponse(200, json_body={"devices": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.list_devices", {}, _credentials(tailnet="acme corp.com")
        )
        url = session.request.call_args.args[1]
        assert "acme%20corp.com" in url
        assert "/tailnet/acme%20corp.com/devices" in url

    def test_dash_tailnet_passes_through(self):
        session = fake_session([FakeResponse(200, json_body={"devices": []})])
        adapter = _adapter_with(session)
        adapter.execute("tailscale.list_devices", {}, _credentials(tailnet="-"))
        url = session.request.call_args.args[1]
        assert "/tailnet/-/devices" in url


class TestVerify:
    def test_verify_success_issues_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"devices": []})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "tailscale.list_devices"
        assert session.request.call_count == 1
        method, url = session.request.call_args.args[:2]
        assert method == "GET"
        assert url == f"{API_BASE}/tailnet/acme.com/devices"
        assert session.request.call_args.kwargs["params"]["fields"] == "default"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"message": "bad"})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_read_only_capability(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "tailscale.list_devices"
        )
        assert not cap.get("destructive")


# ----------------------------------------------------------------------------
# Error mapping
# ----------------------------------------------------------------------------


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"message": "bad"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.list_devices", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_403_invalid_token(self):
        session = fake_session([FakeResponse(403, json_body={"message": "denied"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.list_devices", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"message": "missing"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.get_device", {"device_id": "ABC"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.list_devices", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


# ----------------------------------------------------------------------------
# Devices
# ----------------------------------------------------------------------------


class TestDevices:
    def test_list_devices_default_fields_all(self):
        session = fake_session(
            [FakeResponse(200, json_body={"devices": [{"id": "1", "name": "n1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.list_devices", {}, _credentials())
        assert result["devices"][0]["id"] == "1"
        params = session.request.call_args.kwargs.get("params")
        assert params == {"fields": "all"}

    def test_get_device(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "abc", "name": "host.example"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.get_device", {"device_id": "abc"}, _credentials()
        )
        assert result["device"]["id"] == "abc"
        url = session.request.call_args.args[1]
        assert "/device/abc" in url
        assert "/tailnet/" not in url  # device-scoped, tailnet not in path

    def test_get_device_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.get_device", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_delete_device(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.delete_device",
            {"device_id": "abc"},
            _credentials(),
        )
        assert result == {"ok": True}
        assert session.request.call_args.args[0] == "DELETE"

    def test_expire_device_key(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.expire_device_key",
            {"device_id": "abc"},
            _credentials(),
        )
        assert result == {"ok": True}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert "/device/abc/expire" in call.args[1]

    def test_authorize_device(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.authorize_device",
            {"device_id": "abc", "authorized": True},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"authorized": True}

    def test_authorize_device_requires_authorized(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.authorize_device", {"device_id": "abc"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_device_tags(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.set_device_tags",
            {"device_id": "abc", "tags": ["tag:server", "tag:prod"]},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"tags": ["tag:server", "tag:prod"]}

    def test_set_device_name(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.set_device_name",
            {"device_id": "abc", "name": "new-host"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"name": "new-host"}

    def test_get_device_routes(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "advertisedRoutes": ["10.0.0.0/24"],
                        "enabledRoutes": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.get_device_routes", {"device_id": "abc"}, _credentials()
        )
        assert result["advertisedRoutes"] == ["10.0.0.0/24"]
        assert result["enabledRoutes"] == []

    def test_set_device_routes(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "advertisedRoutes": ["10.0.0.0/24"],
                        "enabledRoutes": ["10.0.0.0/24"],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.set_device_routes",
            {"device_id": "abc", "routes": ["10.0.0.0/24"]},
            _credentials(),
        )
        assert result["enabledRoutes"] == ["10.0.0.0/24"]
        body = session.request.call_args.kwargs["json"]
        assert body == {"routes": ["10.0.0.0/24"]}


# ----------------------------------------------------------------------------
# ACL
# ----------------------------------------------------------------------------


class TestACL:
    def test_get_acl_json_returns_etag(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"acls": [{"action": "accept"}]},
                    headers={"ETag": '"abc123"'},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.get_acl", {}, _credentials())
        assert result["etag"] == '"abc123"'
        assert result["format"] == "json"
        assert isinstance(result["policy"], dict)
        assert result["policy"]["acls"][0]["action"] == "accept"

    def test_get_acl_hujson_returns_text(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    text='// comment\n{"acls":[]}',
                    headers={"ETag": '"v2"'},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.get_acl", {"format": "hujson"}, _credentials()
        )
        assert result["format"] == "hujson"
        assert "// comment" in result["policy"]
        sent = session.request.call_args.kwargs["headers"]
        assert sent["Accept"] == "application/hujson"

    def test_get_acl_details_decodes_policy_and_lint(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "acl": "Ly8gYwp7fQo=",
                        "warnings": ["group:x: user not found"],
                        "errors": None,
                    },
                    headers={"ETag": '"v3"'},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.get_acl", {"details": True}, _credentials())
        assert result == {
            "policy": "// c\n{}\n",
            "etag": '"v3"',
            "format": "hujson",
            "warnings": ["group:x: user not found"],
            "errors": [],
        }
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE}/tailnet/acme.com/acl")
        assert call.kwargs["params"] == {"details": "true"}
        assert "Accept" not in call.kwargs["headers"]

    def test_update_acl_with_etag(self):
        session = fake_session(
            [FakeResponse(200, json_body={}, headers={"ETag": '"new"'})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.update_acl",
            {
                "policy": '{"acls":[]}',
                "etag": '"old"',
                "format": "hujson",
            },
            _credentials(),
        )
        assert result == {"ok": True, "etag": '"new"'}
        sent = session.request.call_args.kwargs["headers"]
        assert sent["If-Match"] == '"old"'
        assert sent["Content-Type"] == "application/hujson"

    def test_update_acl_requires_policy(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.update_acl", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_validate_acl_ok(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.validate_acl",
            {"policy": '{"acls":[]}'},
            _credentials(),
        )
        assert result == {"ok": True}

    def test_validate_acl_lint_error(self):
        session = fake_session(
            [FakeResponse(200, json_body={"message": "rule 1: unknown action"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.validate_acl",
            {"policy": "{}"},
            _credentials(),
        )
        assert result == {"ok": False, "errors": ["rule 1: unknown action"]}


# ----------------------------------------------------------------------------
# Keys
# ----------------------------------------------------------------------------


class TestKeys:
    def test_list_keys(self):
        session = fake_session(
            [FakeResponse(200, json_body={"keys": [{"id": "k1", "description": "ci"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.list_keys", {}, _credentials())
        assert result["keys"][0]["id"] == "k1"

    def test_list_keys_drops_secret_defensively(self):
        keys = [{"id": "k1", "key": "tskey-auth-LEAKED"}, {"id": "k2"}]
        session = fake_session([FakeResponse(200, json_body={"keys": keys})])
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.list_keys", {"all": True}, _credentials())
        assert result == {"keys": [{"id": "k1"}, {"id": "k2"}]}
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE}/tailnet/acme.com/keys")

    def test_get_key_drops_secret_defensively(self):
        # If Tailscale ever leaks a "key" field, the adapter must strip it.
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "k1",
                        "description": "ci",
                        "key": "tskey-auth-LEAKED",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.get_key", {"key_id": "k1"}, _credentials())
        assert "key" not in result
        assert result["id"] == "k1"

    def test_create_auth_key_surfaces_secret(self):
        # Spec says the one-time secret MUST be returned to the caller; the
        # backend audit log redacts it downstream. Do not scrub here.
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "k2",
                        "key": "tskey-auth-ONETIME",
                        "expires": "2026-08-01T00:00:00Z",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.create_auth_key",
            {
                "description": "ci-runner",
                "reusable": True,
                "ephemeral": True,
                "preauthorized": True,
                "tags": ["tag:ci"],
                "expirySeconds": 3600,
            },
            _credentials(),
        )
        assert result["key"] == "tskey-auth-ONETIME"
        body = session.request.call_args.kwargs["json"]
        assert body["description"] == "ci-runner"
        assert body["expirySeconds"] == 3600
        create = body["capabilities"]["devices"]["create"]
        assert create == {
            "reusable": True,
            "ephemeral": True,
            "preauthorized": True,
            "tags": ["tag:ci"],
        }

    def test_create_auth_key_defaults(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "k3", "key": "tskey-auth-X"})]
        )
        adapter = _adapter_with(session)
        adapter.execute("tailscale.create_auth_key", {}, _credentials())
        body = session.request.call_args.kwargs["json"]
        assert body["expirySeconds"] == 7776000
        create = body["capabilities"]["devices"]["create"]
        assert create == {
            "reusable": False,
            "ephemeral": False,
            "preauthorized": False,
        }

    def test_revoke_key(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.revoke_key",
            {"key_id": "k1"},
            _credentials(),
        )
        assert result == {"ok": True}
        assert session.request.call_args.args[0] == "DELETE"


# ----------------------------------------------------------------------------
# Users
# ----------------------------------------------------------------------------


class TestUsers:
    def test_list_users_filters(self):
        session = fake_session([FakeResponse(200, json_body={"users": [{"id": "u1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.list_users",
            {"type": "member", "role": "admin"},
            _credentials(),
        )
        assert result["users"][0]["id"] == "u1"
        params = session.request.call_args.kwargs.get("params")
        assert params == {"type": "member", "role": "admin"}

    def test_list_users_type_and_role_all(self):
        session = fake_session([FakeResponse(200, json_body={"users": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.list_users", {"type": "all", "role": "all"}, _credentials()
        )
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE}/tailnet/acme.com/users")
        assert call.kwargs["params"] == {"type": "all", "role": "all"}

    def test_list_users_no_filters(self):
        session = fake_session([FakeResponse(200, json_body={"users": []})])
        adapter = _adapter_with(session)
        adapter.execute("tailscale.list_users", {}, _credentials())
        params = session.request.call_args.kwargs.get("params")
        assert params is None


# ----------------------------------------------------------------------------
# DNS
# ----------------------------------------------------------------------------


class TestDNS:
    def test_get_dns_settings_merges_three_calls(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"dns": ["1.1.1.1", "8.8.8.8"]}),
                FakeResponse(200, json_body={"magicDNS": True}),
                FakeResponse(200, json_body={"searchPaths": ["corp.example"]}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.get_dns_settings", {}, _credentials())
        assert result == {
            "nameservers": ["1.1.1.1", "8.8.8.8"],
            "magicDNS": True,
            "searchPaths": ["corp.example"],
        }

    def test_set_dns_nameservers(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.set_dns_nameservers",
            {"dns": ["1.1.1.1"]},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"dns": ["1.1.1.1"]}

    def test_set_dns_preferences(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.set_dns_preferences", {"magicDNS": False}, _credentials()
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"magicDNS": False}

    def test_set_dns_preferences_requires_magicdns(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.set_dns_preferences", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_set_dns_search_paths(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.set_dns_search_paths",
            {"searchPaths": ["corp.example"]},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"searchPaths": ["corp.example"]}


# ----------------------------------------------------------------------------
# Devices: key expiry, IP, posture attributes
# ----------------------------------------------------------------------------


class TestDeviceExtras:
    def test_set_device_key_expiry(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.set_device_key_expiry",
            {"device_id": "n1", "keyExpiryDisabled": True},
            _credentials(),
        )
        assert result == {"ok": True}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/device/n1/key"
        assert call.kwargs["json"] == {"keyExpiryDisabled": True}

    def test_set_device_key_expiry_requires_flag(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.set_device_key_expiry", {"device_id": "n1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_device_ip(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.set_device_ip",
            {"device_id": "n1", "ipv4": "100.80.0.1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/device/n1/ip"
        assert call.kwargs["json"] == {"ipv4": "100.80.0.1"}

    def test_get_device_posture_attributes(self):
        body = {"attributes": {"custom:ok": True}, "expiries": {}}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.get_device_posture_attributes",
            {"device_id": "n1"},
            _credentials(),
        )
        assert result == body
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE}/device/n1/attributes")

    def test_set_device_posture_attribute(self):
        body = {"attributes": {"custom:tier": "gold"}, "expiries": {}}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.set_device_posture_attribute",
            {
                "device_id": "n1",
                "attribute_key": "custom:tier",
                "value": "gold",
                "comment": "ticket 42",
            },
            _credentials(),
        )
        assert result == body
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/device/n1/attributes/custom%3Atier"
        assert call.kwargs["json"] == {"value": "gold", "comment": "ticket 42"}

    def test_set_device_posture_attribute_false_value_is_sent(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.set_device_posture_attribute",
            {"device_id": "n1", "attribute_key": "custom:ok", "value": False},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {"value": False}

    def test_set_device_posture_attribute_rejects_non_custom_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.set_device_posture_attribute",
                {"device_id": "n1", "attribute_key": "node:os", "value": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_device_posture_attribute(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.delete_device_posture_attribute",
            {"device_id": "n1", "attribute_key": "custom:tier"},
            _credentials(),
        )
        assert result == {"ok": True}
        call = session.request.call_args
        assert call.args == (
            "DELETE",
            f"{API_BASE}/device/n1/attributes/custom%3Atier",
        )

    def test_batch_update_device_posture_attributes(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        nodes = {"n1": {"custom:a": {"value": 1}, "custom:b": None}}
        result = adapter.execute(
            "tailscale.batch_update_device_posture_attributes",
            {"nodes": nodes, "comment": "sync"},
            _credentials(),
        )
        assert result == {"ok": True}
        call = session.request.call_args
        assert call.args == ("PATCH", f"{API_BASE}/tailnet/acme.com/device-attributes")
        assert call.kwargs["json"] == {"nodes": nodes, "comment": "sync"}

    def test_batch_update_rejects_non_custom_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.batch_update_device_posture_attributes",
                {"nodes": {"n1": {"node:os": None}}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ----------------------------------------------------------------------------
# Users: lookup and lifecycle
# ----------------------------------------------------------------------------


class TestUserLifecycle:
    def test_get_user(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "u1", "loginName": "a@x.com"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.get_user", {"user_id": "u1"}, _credentials()
        )
        assert result == {"user": {"id": "u1", "loginName": "a@x.com"}}
        assert session.request.call_args.args == ("GET", f"{API_BASE}/users/u1")

    def test_update_user_role(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.update_user_role",
            {"user_id": "u1", "role": "auditor"},
            _credentials(),
        )
        assert result == {"ok": True}
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/users/u1/role")
        assert call.kwargs["json"] == {"role": "auditor"}

    def test_update_user_role_rejects_unknown_role(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.update_user_role",
                {"user_id": "u1", "role": "root"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("action", ["approve", "suspend", "restore", "delete"])
    def test_user_actions(self, action):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            f"tailscale.{action}_user", {"user_id": "u/1"}, _credentials()
        )
        assert result == {"ok": True}
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/users/u%2F1/{action}")

    def test_user_action_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.suspend_user", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ----------------------------------------------------------------------------
# Invites
# ----------------------------------------------------------------------------


class TestUserInvites:
    def test_list_user_invites_drops_invite_url(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"id": "i1", "email": "a@x.com", "inviteUrl": "https://j/1"}
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.list_user_invites", {}, _credentials())
        assert result == {"invites": [{"id": "i1", "email": "a@x.com"}]}
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/tailnet/acme.com/user-invites",
        )

    def test_create_user_invites_surfaces_links(self):
        created = [{"id": "i2", "role": "admin", "inviteUrl": "https://j/2"}]
        session = fake_session([FakeResponse(200, json_body=created)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.create_user_invites",
            {"invites": [{"role": "admin", "email": "b@x.com"}, {}]},
            _credentials(),
        )
        assert result == {"invites": created}
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/tailnet/acme.com/user-invites")
        assert call.kwargs["json"] == [{"role": "admin", "email": "b@x.com"}, {}]

    def test_create_user_invites_rejects_unknown_role(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.create_user_invites",
                {"invites": [{"role": "god"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_user_invites_rejects_owner(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.create_user_invites",
                {"invites": [{"role": "owner", "email": "b@x.com"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_get_user_invite_drops_invite_url(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "i1", "inviteUrl": "https://j/1"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.get_user_invite", {"user_invite_id": "i1"}, _credentials()
        )
        assert result == {"invite": {"id": "i1"}}
        assert session.request.call_args.args == ("GET", f"{API_BASE}/user-invites/i1")

    def test_delete_user_invite(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.delete_user_invite", {"user_invite_id": "i1"}, _credentials()
        )
        assert result == {"ok": True}
        assert session.request.call_args.args == (
            "DELETE",
            f"{API_BASE}/user-invites/i1",
        )

    def test_resend_user_invite(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.resend_user_invite", {"user_invite_id": "i1"}, _credentials()
        )
        assert session.request.call_args.args == (
            "POST",
            f"{API_BASE}/user-invites/i1/resend",
        )


class TestDeviceInvites:
    def test_list_device_invites_drops_invite_url(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "d1", "inviteUrl": "https://s/1"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.list_device_invites", {"device_id": "n1"}, _credentials()
        )
        assert result == {"invites": [{"id": "d1"}]}
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/device/n1/device-invites",
        )

    def test_create_device_invites(self):
        created = [{"id": "d2", "inviteUrl": "https://s/2"}]
        session = fake_session([FakeResponse(200, json_body=created)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.create_device_invites",
            {
                "device_id": "n1",
                "invites": [{"multiUse": True, "allowExitNode": False}],
            },
            _credentials(),
        )
        assert result == {"invites": created}
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/device/n1/device-invites")
        assert call.kwargs["json"] == [{"multiUse": True, "allowExitNode": False}]

    def test_create_device_invites_requires_array(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.create_device_invites",
                {"device_id": "n1", "invites": {"multiUse": True}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_device_invite(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "d1", "inviteUrl": "https://s/1"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.get_device_invite", {"device_invite_id": "d1"}, _credentials()
        )
        assert result == {"invite": {"id": "d1"}}
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/device-invites/d1",
        )

    def test_delete_and_resend_device_invite(self):
        session = fake_session([FakeResponse(200), FakeResponse(200)])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.delete_device_invite", {"device_invite_id": "d1"}, _credentials()
        )
        adapter.execute(
            "tailscale.resend_device_invite", {"device_invite_id": "d1"}, _credentials()
        )
        calls = session.request.call_args_list
        assert calls[0].args == ("DELETE", f"{API_BASE}/device-invites/d1")
        assert calls[1].args == ("POST", f"{API_BASE}/device-invites/d1/resend")

    def test_accept_device_invite(self):
        accepted = {"device": {"id": "n9"}, "acceptedBy": {"id": 1}}
        session = fake_session([FakeResponse(200, json_body=accepted)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.accept_device_invite", {"invite": "abc123"}, _credentials()
        )
        assert result == accepted
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/device-invites/-/accept")
        assert call.kwargs["json"] == {"invite": "abc123"}


class TestSplitDNSAndConfiguration:
    def test_get_split_dns(self):
        session = fake_session(
            [FakeResponse(200, json_body={"corp.example": ["10.0.0.53"]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.get_split_dns", {}, _credentials())
        assert result == {"splitDNS": {"corp.example": ["10.0.0.53"]}}
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/tailnet/acme.com/dns/split-dns",
        )

    def test_update_split_dns_patches(self):
        body = {"corp.example": ["10.0.0.53"], "old.example": None}
        session = fake_session(
            [FakeResponse(200, json_body={"corp.example": ["10.0.0.53"]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.update_split_dns", {"splitDNS": body}, _credentials()
        )
        assert result == {"splitDNS": {"corp.example": ["10.0.0.53"]}}
        call = session.request.call_args
        assert call.args == ("PATCH", f"{API_BASE}/tailnet/acme.com/dns/split-dns")
        assert call.kwargs["json"] == body

    def test_set_split_dns_puts_empty_object(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.set_split_dns", {"splitDNS": {}}, _credentials()
        )
        assert result == {"splitDNS": {}}
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.kwargs["json"] == {}

    def test_split_dns_rejects_bad_value(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.set_split_dns",
                {"splitDNS": {"corp.example": "10.0.0.53"}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_dns_configuration(self):
        body = {"nameservers": [{"address": "1.1.1.1"}], "searchPaths": []}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.get_dns_configuration", {}, _credentials())
        assert result == body
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/tailnet/acme.com/dns/configuration",
        )

    def test_set_dns_configuration(self):
        params = {
            "nameservers": [{"address": "1.1.1.1", "useWithExitNode": True}],
            "preferences": {"magicDNS": True, "overrideLocalDNS": False},
        }
        session = fake_session([FakeResponse(200, json_body=params)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.set_dns_configuration", params, _credentials()
        )
        assert result == params
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/tailnet/acme.com/dns/configuration")
        assert call.kwargs["json"] == params

    def test_set_dns_configuration_requires_a_section(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.set_dns_configuration", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestTrustCredentials:
    def test_list_keys_all(self):
        session = fake_session([FakeResponse(200, json_body={"keys": []})])
        adapter = _adapter_with(session)
        adapter.execute("tailscale.list_keys", {"all": True}, _credentials())
        assert session.request.call_args.kwargs["params"] == {"all": "true"}

    def test_list_keys_default_sends_no_params(self):
        session = fake_session([FakeResponse(200, json_body={"keys": []})])
        adapter = _adapter_with(session)
        adapter.execute("tailscale.list_keys", {}, _credentials())
        assert session.request.call_args.kwargs["params"] is None

    def test_create_oauth_client_drops_secret(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "kc1", "key": "tskey-client-X"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.create_oauth_client",
            {"scopes": ["devices:core"], "tags": ["tag:ci"], "description": "ci"},
            _credentials(),
        )
        assert result == {"id": "kc1"}
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/tailnet/acme.com/keys")
        assert call.kwargs["json"] == {
            "keyType": "client",
            "scopes": ["devices:core"],
            "description": "ci",
            "tags": ["tag:ci"],
        }

    def test_create_oauth_client_requires_scopes(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.create_oauth_client", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_federated_identity(self):
        session = fake_session([FakeResponse(200, json_body={"id": "kf1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.create_federated_identity",
            {
                "scopes": ["auth_keys"],
                "tags": ["tag:ci"],
                "issuer": "https://token.actions.githubusercontent.com",
                "subject": "repo:acme/*",
                "customClaimRules": {"repository_owner": "acme"},
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["keyType"] == "federated"
        assert body["issuer"] == "https://token.actions.githubusercontent.com"
        assert body["subject"] == "repo:acme/*"
        assert body["customClaimRules"] == {"repository_owner": "acme"}

    def test_create_federated_identity_requires_issuer(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.create_federated_identity",
                {"scopes": ["auth_keys"], "subject": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_key_puts_and_drops_secret(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "kc1", "scopes": ["dns"], "key": "leak"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.update_key",
            {"key_id": "kc1", "keyType": "client", "scopes": ["dns"]},
            _credentials(),
        )
        assert result == {"id": "kc1", "scopes": ["dns"]}
        call = session.request.call_args
        assert call.args == ("PUT", f"{API_BASE}/tailnet/acme.com/keys/kc1")
        assert call.kwargs["json"] == {"keyType": "client", "scopes": ["dns"]}

    def test_update_key_rejects_auth_key_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.update_key",
                {"key_id": "k1", "keyType": "auth", "scopes": ["dns"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestPolicyTools:
    def test_run_acl_tests_pass(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        tests = [{"src": "a@x.com", "accept": ["tag:web:443"]}]
        result = adapter.execute(
            "tailscale.run_acl_tests", {"tests": tests}, _credentials()
        )
        assert result == {"ok": True, "errors": [], "results": []}
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/tailnet/acme.com/acl/validate")
        assert call.kwargs["json"] == tests

    def test_run_acl_tests_failure(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "message": "test(s) failed",
                        "data": [{"user": "a@x.com", "errors": ["denied"]}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.run_acl_tests", {"tests": [{"src": "a@x.com"}]}, _credentials()
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/tailnet/acme.com/acl/validate")
        assert call.kwargs["json"] == [{"src": "a@x.com"}]
        assert result["ok"] is False
        assert result["errors"] == ["test(s) failed"]
        assert result["results"][0]["user"] == "a@x.com"

    def test_preview_acl_rules(self):
        body = {"matches": [{"users": ["*"], "ports": ["*:*"]}], "type": "user"}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.preview_acl_rules",
            {"policy": '{"acls":[]}', "type": "user", "previewFor": "a@x.com"},
            _credentials(),
        )
        assert result == {
            "matches": [{"users": ["*"], "ports": ["*:*"]}],
            "type": "user",
            "previewFor": "a@x.com",
        }
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/tailnet/acme.com/acl/preview")
        assert call.kwargs["params"] == {"type": "user", "previewFor": "a@x.com"}
        assert call.kwargs["data"] == '{"acls":[]}'
        assert call.kwargs["headers"]["Content-Type"] == "application/hujson"

    def test_preview_acl_rules_rejects_bad_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.preview_acl_rules",
                {"policy": "{}", "type": "group", "previewFor": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestTailnetSettings:
    def test_get_tailnet_settings(self):
        session = fake_session(
            [FakeResponse(200, json_body={"devicesApprovalOn": True})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.get_tailnet_settings", {}, _credentials())
        assert result == {"settings": {"devicesApprovalOn": True}}
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/tailnet/acme.com/settings",
        )

    def test_update_tailnet_settings_sends_only_given_fields(self):
        session = fake_session(
            [FakeResponse(200, json_body={"devicesApprovalOn": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.update_tailnet_settings",
            {"devicesApprovalOn": False, "devicesKeyDurationDays": 30, "bogus": 1},
            _credentials(),
        )
        assert result == {"settings": {"devicesApprovalOn": False}}
        call = session.request.call_args
        assert call.args == ("PATCH", f"{API_BASE}/tailnet/acme.com/settings")
        assert call.kwargs["json"] == {
            "devicesApprovalOn": False,
            "devicesKeyDurationDays": 30,
        }

    def test_update_tailnet_settings_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.update_tailnet_settings", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestContacts:
    def test_get_contacts(self):
        body = {"account": {"email": "a@x.com", "needsVerification": False}}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.get_contacts", {}, _credentials())
        assert result == {"contacts": body}
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/tailnet/acme.com/contacts",
        )

    def test_update_contact(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.update_contact",
            {"contact_type": "security", "email": "sec@x.com"},
            _credentials(),
        )
        assert result == {"ok": True}
        call = session.request.call_args
        assert call.args == (
            "PATCH",
            f"{API_BASE}/tailnet/acme.com/contacts/security",
        )
        assert call.kwargs["json"] == {"email": "sec@x.com"}

    def test_update_contact_rejects_unknown_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.update_contact",
                {"contact_type": "../keys", "email": "a@x.com"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_resend_contact_verification(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.resend_contact_verification",
            {"contact_type": "account"},
            _credentials(),
        )
        assert session.request.call_args.args == (
            "POST",
            f"{API_BASE}/tailnet/acme.com/contacts/account/resend-verification-email",
        )


_WEBHOOK = {
    "endpointId": "w1",
    "endpointUrl": "https://hooks.example/ts",
    "subscriptions": ["nodeCreated"],
    "secret": "tskey-webhook-SECRET",
}


class TestWebhooks:
    def test_list_webhooks_drops_secret(self):
        session = fake_session([FakeResponse(200, json_body={"webhooks": [_WEBHOOK]})])
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.list_webhooks", {}, _credentials())
        assert result["webhooks"][0]["endpointId"] == "w1"
        assert "secret" not in result["webhooks"][0]
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/tailnet/acme.com/webhooks",
        )

    def test_get_webhook_drops_secret(self):
        session = fake_session([FakeResponse(200, json_body=_WEBHOOK)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.get_webhook", {"endpoint_id": "w1"}, _credentials()
        )
        assert "secret" not in result["webhook"]
        assert session.request.call_args.args == ("GET", f"{API_BASE}/webhooks/w1")

    def test_create_webhook_drops_secret(self):
        session = fake_session([FakeResponse(200, json_body=_WEBHOOK)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.create_webhook",
            {
                "endpointUrl": "https://hooks.example/ts",
                "subscriptions": ["nodeCreated"],
                "providerType": "slack",
            },
            _credentials(),
        )
        assert "secret" not in result["webhook"]
        assert result["webhook"]["endpointId"] == "w1"
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/tailnet/acme.com/webhooks")
        assert call.kwargs["json"] == {
            "endpointUrl": "https://hooks.example/ts",
            "subscriptions": ["nodeCreated"],
            "providerType": "slack",
        }

    def test_create_webhook_requires_subscriptions(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.create_webhook",
                {"endpointUrl": "https://hooks.example/ts"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_webhook_drops_secret(self):
        session = fake_session([FakeResponse(200, json_body=_WEBHOOK)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.update_webhook",
            {"endpoint_id": "w1", "subscriptions": ["userCreated"]},
            _credentials(),
        )
        assert "secret" not in result["webhook"]
        call = session.request.call_args
        assert call.args == ("PATCH", f"{API_BASE}/webhooks/w1")
        assert call.kwargs["json"] == {"subscriptions": ["userCreated"]}

    def test_delete_and_test_webhook(self):
        session = fake_session([FakeResponse(200), FakeResponse(202)])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.delete_webhook", {"endpoint_id": "w1"}, _credentials()
        )
        adapter.execute("tailscale.test_webhook", {"endpoint_id": "w1"}, _credentials())
        calls = session.request.call_args_list
        assert calls[0].args == ("DELETE", f"{API_BASE}/webhooks/w1")
        assert calls[1].args == ("POST", f"{API_BASE}/webhooks/w1/test")

    def test_rotate_webhook_secret_drops_new_secret(self):
        rotated = {**_WEBHOOK, "secret": "tskey-webhook-NEW"}
        session = fake_session([FakeResponse(200, json_body=rotated)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.rotate_webhook_secret", {"endpoint_id": "w1"}, _credentials()
        )
        assert "secret" not in result["webhook"]
        assert session.request.call_args.args == (
            "POST",
            f"{API_BASE}/webhooks/w1/rotate",
        )


_POSTURE = {
    "id": "p1",
    "provider": "kandji",
    "clientId": "c",
    "clientSecret": "provider-secret",
    "status": {"matchedCount": 3},
}


class TestPostureIntegrations:
    def test_list_drops_client_secret(self):
        session = fake_session(
            [FakeResponse(200, json_body={"integrations": [_POSTURE]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.list_posture_integrations", {}, _credentials()
        )
        assert result["integrations"][0]["id"] == "p1"
        assert "clientSecret" not in result["integrations"][0]
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/tailnet/acme.com/posture/integrations",
        )

    def test_get_drops_client_secret(self):
        session = fake_session([FakeResponse(200, json_body=_POSTURE)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.get_posture_integration",
            {"integration_id": "p1"},
            _credentials(),
        )
        assert "clientSecret" not in result["integration"]
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/posture/integrations/p1",
        )

    def test_create_sends_secret_and_drops_echo(self):
        session = fake_session([FakeResponse(200, json_body=_POSTURE)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.create_posture_integration",
            {"provider": "kandji", "clientId": "c", "clientSecret": "provider-secret"},
            _credentials(),
        )
        assert "clientSecret" not in result["integration"]
        call = session.request.call_args
        assert call.args == (
            "POST",
            f"{API_BASE}/tailnet/acme.com/posture/integrations",
        )
        assert call.kwargs["json"] == {
            "provider": "kandji",
            "clientId": "c",
            "clientSecret": "provider-secret",
        }

    def test_create_rejects_unknown_provider(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.create_posture_integration",
                {"provider": "acme"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_patches(self):
        session = fake_session([FakeResponse(200, json_body=_POSTURE)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.update_posture_integration",
            {"integration_id": "p1", "clientSecret": "rotated"},
            _credentials(),
        )
        assert "clientSecret" not in result["integration"]
        call = session.request.call_args
        assert call.args == ("PATCH", f"{API_BASE}/posture/integrations/p1")
        assert call.kwargs["json"] == {"clientSecret": "rotated"}

    def test_delete(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.delete_posture_integration",
            {"integration_id": "p1"},
            _credentials(),
        )
        assert result == {"ok": True}
        assert session.request.call_args.args == (
            "DELETE",
            f"{API_BASE}/posture/integrations/p1",
        )


class TestServices:
    _BASE = f"{API_BASE}/tailnet/acme.com/services"

    def test_list_services(self):
        session = fake_session(
            [FakeResponse(200, json_body={"vipServices": [{"name": "svc:web"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.list_services", {}, _credentials())
        assert result == {"services": [{"name": "svc:web"}]}
        assert session.request.call_args.args == ("GET", self._BASE)

    def test_get_service_quotes_name(self):
        session = fake_session([FakeResponse(200, json_body={"name": "svc:web"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.get_service", {"service_name": "svc:web"}, _credentials()
        )
        assert result == {"service": {"name": "svc:web"}}
        assert session.request.call_args.args == ("GET", f"{self._BASE}/svc%3Aweb")

    def test_upsert_service_defaults_name(self):
        session = fake_session([FakeResponse(200, json_body={"name": "svc:web"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.upsert_service",
            {"service_name": "svc:web", "ports": ["tcp:443"], "tags": ["tag:web"]},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("PUT", f"{self._BASE}/svc%3Aweb")
        assert call.kwargs["json"] == {
            "name": "svc:web",
            "ports": ["tcp:443"],
            "tags": ["tag:web"],
        }

    def test_upsert_service_rename(self):
        session = fake_session([FakeResponse(200, json_body={"name": "svc:www"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.upsert_service",
            {"service_name": "svc:web", "name": "svc:www"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {"name": "svc:www"}

    def test_delete_service(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.delete_service", {"service_name": "svc:web"}, _credentials()
        )
        assert result == {"ok": True}
        assert session.request.call_args.args == (
            "DELETE",
            f"{self._BASE}/svc%3Aweb",
        )

    def test_list_service_hosts(self):
        hosts = [{"stableNodeID": "n1", "approvalLevel": "approved:manual"}]
        session = fake_session([FakeResponse(200, json_body={"hosts": hosts})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.list_service_hosts", {"service_name": "svc:web"}, _credentials()
        )
        assert result == {"hosts": hosts}
        assert session.request.call_args.args == (
            "GET",
            f"{self._BASE}/svc%3Aweb/devices",
        )

    def test_get_service_device_approval(self):
        body = {"approved": True, "autoApproved": False}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.get_service_device_approval",
            {"service_name": "svc:web", "device_id": "n1"},
            _credentials(),
        )
        assert result == body
        assert session.request.call_args.args == (
            "GET",
            f"{self._BASE}/svc%3Aweb/device/n1/approved",
        )

    def test_set_service_device_approval(self):
        session = fake_session(
            [FakeResponse(200, json_body={"approved": False, "autoApproved": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.set_service_device_approval",
            {"service_name": "svc:web", "device_id": "n1", "approved": False},
            _credentials(),
        )
        assert result["approved"] is False
        call = session.request.call_args
        assert call.args == ("POST", f"{self._BASE}/svc%3Aweb/device/n1/approved")
        assert call.kwargs["json"] == {"approved": False}

    def test_service_requires_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.get_service", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestLogging:
    def test_list_configuration_audit_logs_filters(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"version": "1.1", "logs": [{"eventId": "e"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.list_configuration_audit_logs",
            {
                "start": "2026-10-01T00:00:00Z",
                "end": "2026-10-02T00:00:00Z",
                "event": ["NODE.CREATE", "POLICY.UPDATE"],
                "actor": ["~alice"],
            },
            _credentials(),
        )
        assert result == {"logs": [{"eventId": "e"}]}
        call = session.request.call_args
        assert call.args == (
            "GET",
            f"{API_BASE}/tailnet/acme.com/logging/configuration",
        )
        assert call.kwargs["params"] == {
            "start": "2026-10-01T00:00:00Z",
            "end": "2026-10-02T00:00:00Z",
            "actor": ["~alice"],
            "event": ["NODE.CREATE", "POLICY.UPDATE"],
        }

    def test_list_configuration_audit_logs_requires_window(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.list_configuration_audit_logs",
                {"start": "2026-10-01T00:00:00Z"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_network_flow_logs(self):
        session = fake_session(
            [FakeResponse(200, json_body={"logs": [{"nodeId": "n1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.list_network_flow_logs",
            {"start": "2026-10-01T00:00:00Z", "end": "2026-10-01T01:00:00Z"},
            _credentials(),
        )
        assert result == {"logs": [{"nodeId": "n1"}]}
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE}/tailnet/acme.com/logging/network")
        assert call.kwargs["params"]["end"] == "2026-10-01T01:00:00Z"

    def test_get_log_streaming_status(self):
        session = fake_session([FakeResponse(200, json_body={"numBytesSent": 9})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.get_log_streaming_status",
            {"log_type": "network"},
            _credentials(),
        )
        assert result == {"status": {"numBytesSent": 9}}
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/tailnet/acme.com/logging/network/stream/status",
        )

    def test_get_log_streaming_configuration_drops_secrets(self):
        body = {
            "destinationType": "s3",
            "s3Bucket": "logs",
            "token": "t",
            "s3SecretAccessKey": "s",
            "gcsCredentials": "g",
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.get_log_streaming_configuration",
            {"log_type": "configuration"},
            _credentials(),
        )
        assert result == {
            "configuration": {"destinationType": "s3", "s3Bucket": "logs"}
        }
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/tailnet/acme.com/logging/configuration/stream",
        )

    def test_log_type_is_validated_before_path_use(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.get_log_streaming_status",
                {"log_type": "../../keys"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_log_streaming_configuration(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.set_log_streaming_configuration",
            {
                "log_type": "network",
                "destinationType": "datadog",
                "url": "https://http-intake.logs.datadoghq.com",
                "token": "dd-key",
                "compressionFormat": "zstd",
            },
            _credentials(),
        )
        assert result == {"ok": True}
        call = session.request.call_args
        assert call.args == (
            "PUT",
            f"{API_BASE}/tailnet/acme.com/logging/network/stream",
        )
        assert call.kwargs["json"] == {
            "logType": "network",
            "destinationType": "datadog",
            "url": "https://http-intake.logs.datadoghq.com",
            "token": "dd-key",
            "compressionFormat": "zstd",
        }

    def test_disable_log_streaming(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.disable_log_streaming",
            {"log_type": "configuration"},
            _credentials(),
        )
        assert session.request.call_args.args == (
            "DELETE",
            f"{API_BASE}/tailnet/acme.com/logging/configuration/stream",
        )

    def test_create_aws_external_id(self):
        body = {"externalId": "ext-1", "tailscaleAwsAccountId": "123"}
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.create_aws_external_id", {"reusable": False}, _credentials()
        )
        assert result == body
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/tailnet/acme.com/aws-external-id")
        assert call.kwargs["json"] == {"reusable": False}

    def test_validate_aws_trust_policy(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.validate_aws_trust_policy",
            {"external_id": "ext-1", "roleArn": "arn:aws:iam::1:role/ts"},
            _credentials(),
        )
        assert result == {"ok": True}
        call = session.request.call_args
        assert call.args == (
            "POST",
            f"{API_BASE}/tailnet/acme.com/aws-external-id/ext-1/validate-aws-trust-policy",
        )
        assert call.kwargs["json"] == {"roleArn": "arn:aws:iam::1:role/ts"}


_OAUTH_APP = {
    "id": "app1",
    "name": "dash",
    "redirectURIs": ["https://dash.example/cb"],
    "scopes": ["devices:core:read"],
    "clientSecret": "tskey-oauthapp-SECRET",
}


class TestOAuthApps:
    _BASE = f"{API_BASE}/tailnet/acme.com/oauth-apps"

    def test_list_drops_secret(self):
        session = fake_session(
            [FakeResponse(200, json_body={"oauthApps": [_OAUTH_APP]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tailscale.list_oauth_apps", {}, _credentials())
        assert result["oauthApps"][0]["id"] == "app1"
        assert "clientSecret" not in result["oauthApps"][0]
        assert session.request.call_args.args == ("GET", self._BASE)

    def test_get_drops_secret(self):
        session = fake_session([FakeResponse(200, json_body=_OAUTH_APP)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.get_oauth_app", {"app_id": "app1"}, _credentials()
        )
        assert "clientSecret" not in result["oauthApp"]
        assert session.request.call_args.args == ("GET", f"{self._BASE}/app1")

    def test_create_surfaces_secret(self):
        session = fake_session([FakeResponse(200, json_body=_OAUTH_APP)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.create_oauth_app",
            {
                "name": "dash",
                "redirectURIs": ["https://dash.example/cb"],
                "scopes": ["devices:core:read"],
            },
            _credentials(),
        )
        assert result["oauthApp"]["clientSecret"] == "tskey-oauthapp-SECRET"
        call = session.request.call_args
        assert call.args == ("POST", self._BASE)
        assert call.kwargs["json"] == {
            "name": "dash",
            "redirectURIs": ["https://dash.example/cb"],
            "scopes": ["devices:core:read"],
        }

    def test_create_requires_redirect_uris(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.create_oauth_app",
                {"name": "dash", "scopes": ["dns"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_puts_and_drops_secret(self):
        session = fake_session([FakeResponse(200, json_body=_OAUTH_APP)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.update_oauth_app",
            {
                "app_id": "app1",
                "name": "dash",
                "redirectURIs": ["https://dash.example/cb"],
                "scopes": ["dns:read"],
                "description": "Dashboard",
            },
            _credentials(),
        )
        assert "clientSecret" not in result["oauthApp"]
        call = session.request.call_args
        assert call.args == ("PUT", f"{self._BASE}/app1")
        assert call.kwargs["json"]["description"] == "Dashboard"
        assert call.kwargs["json"]["scopes"] == ["dns:read"]

    def test_delete(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.delete_oauth_app", {"app_id": "app1"}, _credentials()
        )
        assert result == {"ok": True}
        assert session.request.call_args.args == ("DELETE", f"{self._BASE}/app1")


class TestOrganizations:
    def test_list_organization_tailnets_paginates(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "tailnets": [{"id": "t1"}],
                        "cursor": "next",
                        "totalCount": 3,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.list_organization_tailnets",
            {"limit": 1, "cursor": "abc"},
            _credentials(),
        )
        assert result == {"tailnets": [{"id": "t1"}], "cursor": "next", "totalCount": 3}
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE}/organizations/-/tailnets")
        assert call.kwargs["params"] == {"limit": 1, "cursor": "abc"}

    def test_list_organization_tailnets_last_page(self):
        session = fake_session(
            [FakeResponse(200, json_body={"tailnets": [], "cursor": ""})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.list_organization_tailnets",
            {"organization": "org/1"},
            _credentials(),
        )
        assert result["cursor"] is None
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/organizations/org%2F1/tailnets"
        assert call.kwargs["params"] is None

    def test_create_organization_tailnet_drops_client_secret(self):
        body = {
            "id": "t2",
            "displayName": "ci",
            "oauthClient": {"id": "c1", "secret": "tskey-client-ONCE"},
        }
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tailscale.create_organization_tailnet",
            {"displayName": "ci"},
            _credentials(),
        )
        assert result == {"id": "t2", "displayName": "ci", "oauthClient": {"id": "c1"}}
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/organizations/-/tailnets")
        assert call.kwargs["json"] == {"displayName": "ci"}


class TestDeviceFilters:
    def test_list_devices_filters(self):
        session = fake_session([FakeResponse(200, json_body={"devices": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.list_devices",
            {"filters": {"isEphemeral": True, "os": "linux"}, "fields": "default"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == {
            "isEphemeral": "true",
            "os": "linux",
            "fields": "default",
        }

    def test_list_devices_filters_by_two_tags(self):
        session = fake_session([FakeResponse(200, json_body={"devices": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.list_devices",
            {"filters": {"tags": ["tag:prod", "tag:subnetrouter"]}},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE}/tailnet/acme.com/devices")
        assert call.kwargs["params"] == {
            "tags": ["tag:prod", "tag:subnetrouter"],
            "fields": "all",
        }

    def test_list_devices_rejects_nested_filter_value(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.list_devices",
                {"filters": {"tags": [["tag:prod"]]}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_devices_rejects_bad_filter_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.list_devices",
                {"filters": {"fields": "all"}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        with pytest.raises(ExecutionError):
            adapter.execute(
                "tailscale.list_devices",
                {"filters": {"a&b": "x"}},
                _credentials(),
            )


class TestPathSegments:
    @pytest.mark.parametrize("bad", ["..", ".", " ", " .. "])
    def test_dot_segment_rejected_for_tailnet_scoped_id(self, bad):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.delete_oauth_app", {"app_id": bad}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_dot_segment_rejected_for_device_scoped_id(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.delete_device", {"device_id": ".."}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_dot_segment_rejected_for_service_name(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tailscale.list_service_hosts", {"service_name": ".."}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_dot_segment_rejected_for_tailnet_name(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tailscale.list_devices", {}, _credentials(tailnet=".."))
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_dots_inside_id_are_kept(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        adapter.execute(
            "tailscale.delete_device", {"device_id": "a..b"}, _credentials()
        )
        assert session.request.call_args.args == ("DELETE", f"{API_BASE}/device/a..b")


# ----------------------------------------------------------------------------
# Capability declarations
# ----------------------------------------------------------------------------

_READ_ONLY_PREFIXES = (
    "tailscale.get_",
    "tailscale.list_",
    "tailscale.validate_",
    "tailscale.run_acl_tests",
    "tailscale.preview_acl_rules",
)


class TestCapabilities:
    def test_every_capability_has_a_handler(self):
        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message

    def test_only_read_only_prefixes_have_read_effect(self):
        for cap in CAPABILITIES:
            read_only = cap["capability_id"].startswith(_READ_ONLY_PREFIXES)
            assert (cap["effect"] == "read") is read_only, cap["capability_id"]

    def test_param_descriptions_are_short_ui_copy(self):
        def walk(node, owner):
            if isinstance(node, dict):
                desc = node.get("description")
                if isinstance(desc, str):
                    assert len(desc) <= 100, (owner, desc)
                    assert "—" not in desc and "–" not in desc, owner
                for value in node.values():
                    walk(value, owner)
            elif isinstance(node, list):
                for value in node:
                    walk(value, owner)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"], cap["capability_id"])

    def test_enum_from_targets_exist(self):
        ids = {cap["capability_id"] for cap in CAPABILITIES}

        def walk(node, owner):
            if isinstance(node, dict):
                if "x-enum-from" in node:
                    assert node["x-enum-from"] in ids, owner
                for value in node.values():
                    walk(value, owner)
            elif isinstance(node, list):
                for value in node:
                    walk(value, owner)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"], cap["capability_id"])
