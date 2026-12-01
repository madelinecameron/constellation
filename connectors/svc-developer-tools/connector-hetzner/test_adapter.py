"""Tests for the Hetzner Cloud adapter."""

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

from adapter import API_BASE, STORAGE_API_BASE, HetznerAdapter


def _adapter_with(session) -> HetznerAdapter:
    adapter = HetznerAdapter()
    bound = session
    adapter._http_factory = lambda session=None, base_url=API_BASE: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"api_token": "hetzner-test-token"}


def _last_call(session):
    return session.request.call_args


def _last_method_url(session) -> tuple[str, str]:
    args = _last_call(session).args
    return args[0], args[1]


def _last_json(session) -> dict:
    return _last_call(session).kwargs.get("json")


def _last_params(session) -> dict:
    return _last_call(session).kwargs.get("params") or {}


def _last_headers(session) -> dict:
    return _last_call(session).kwargs.get("headers") or {}


# ---- request plumbing ------------------------------------------------------


class TestPlumbing:
    def test_sets_bearer_auth(self):
        session = fake_session(
            [FakeResponse(200, json_body={"servers": [], "meta": {}})]
        )
        adapter = _adapter_with(session)
        adapter.execute("hetzner.list_servers", {}, _credentials())
        headers = _last_headers(session)
        assert headers["Authorization"] == "Bearer hetzner-test-token"
        assert headers["Content-Type"] == "application/json"

    def test_missing_token_raises_bad_request(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hetzner.list_servers", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_access_token_alias_accepted(self):
        session = fake_session(
            [FakeResponse(200, json_body={"servers": [], "meta": {}})]
        )
        adapter = _adapter_with(session)
        adapter.execute("hetzner.list_servers", {}, {"access_token": "alias-token"})
        assert _last_headers(session)["Authorization"] == "Bearer alias-token"

    def test_unknown_capability_raises(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hetzner.nope", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_401_maps_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"message": "bad token"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hetzner.list_servers", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_maps_not_found(self):
        session = fake_session([FakeResponse(404, json_body={})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hetzner.get_server", {"server_id": 999}, _credentials())
        assert exc.value.code == NOT_FOUND

    def test_429_after_retries_maps_rate_limited(self):
        session = fake_session(
            [
                FakeResponse(429),
                FakeResponse(429),
                FakeResponse(429),
                FakeResponse(429),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hetzner.list_servers", {}, _credentials())
        assert exc.value.code == RATE_LIMITED

    def test_5xx_after_retries_maps_upstream(self):
        session = fake_session(
            [
                FakeResponse(503),
                FakeResponse(503),
                FakeResponse(503),
                FakeResponse(503),
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hetzner.list_servers", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR


# ---- servers ---------------------------------------------------------------


class TestServers:
    def test_list_servers_passes_filters(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "servers": [{"id": 1, "name": "web-1"}],
                        "meta": {"pagination": {"page": 1}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.list_servers",
            {"status": "running", "per_page": 25},
            _credentials(),
        )
        assert out["servers"][0]["id"] == 1
        method, url = _last_method_url(session)
        assert method == "GET"
        assert url.endswith("/servers")
        params = _last_params(session)
        assert params["status"] == "running"
        assert params["per_page"] == 25

    def test_get_server_requires_id(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hetzner.get_server", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_server_happy_path(self):
        session = fake_session(
            [FakeResponse(200, json_body={"server": {"id": 42, "name": "db"}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("hetzner.get_server", {"server_id": 42}, _credentials())
        assert out["server"]["id"] == 42
        _, url = _last_method_url(session)
        assert url.endswith("/servers/42")

    def test_create_server_requires_fields(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hetzner.create_server", {"name": "web"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_server_scrubs_root_password(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "server": {"id": 7, "name": "web-1"},
                        "action": {"id": 100},
                        "root_password": "super-secret-do-not-leak",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.create_server",
            {
                "name": "web-1",
                "server_type": "cx22",
                "image": "ubuntu-24.04",
                "location": "fsn1",
            },
            _credentials(),
        )
        assert "root_password" not in out
        assert out["server"]["id"] == 7
        assert out["action"]["id"] == 100
        body = _last_json(session)
        assert body["name"] == "web-1"
        assert body["server_type"] == "cx22"

    def test_delete_server_happy_path(self):
        session = fake_session([FakeResponse(200, json_body={"action": {"id": 99}})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.delete_server",
            {"server_id": 1},
            _credentials(),
        )
        assert out["action"]["id"] == 99
        method, url = _last_method_url(session)
        assert method == "DELETE"
        assert url.endswith("/servers/1")

    @pytest.mark.parametrize(
        "cap,verb",
        [
            ("hetzner.power_on_server", "poweron"),
            ("hetzner.power_off_server", "poweroff"),
            ("hetzner.reboot_server", "reboot"),
            ("hetzner.reset_server", "reset"),
            ("hetzner.shutdown_server", "shutdown"),
        ],
    )
    def test_power_actions(self, cap, verb):
        session = fake_session(
            [FakeResponse(200, json_body={"action": {"id": 1, "command": verb}})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(cap, {"server_id": 5}, _credentials())
        assert out["action"]["command"] == verb
        method, url = _last_method_url(session)
        assert method == "POST"
        assert url.endswith(f"/servers/5/actions/{verb}")

    def test_resize_server(self):
        session = fake_session([FakeResponse(200, json_body={"action": {"id": 2}})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.resize_server",
            {"server_id": 5, "server_type": "cx32", "upgrade_disk": True},
            _credentials(),
        )
        assert out["action"]["id"] == 2
        body = _last_json(session)
        assert body == {"server_type": "cx32", "upgrade_disk": True}
        _, url = _last_method_url(session)
        assert url.endswith("/servers/5/actions/change_type")

    def test_rebuild_server_scrubs_root_password(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "action": {"id": 3},
                        "root_password": "leak-me-not",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.rebuild_server",
            {"server_id": 5, "image": "ubuntu-24.04"},
            _credentials(),
        )
        assert "root_password" not in out
        assert out["action"]["id"] == 3


# ---- catalog ---------------------------------------------------------------


class TestCatalog:
    def test_list_server_types(self):
        session = fake_session(
            [FakeResponse(200, json_body={"server_types": [{"name": "cx22"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("hetzner.list_server_types", {}, _credentials())
        assert out["server_types"][0]["name"] == "cx22"
        _, url = _last_method_url(session)
        assert url.endswith("/server_types")

    def test_list_locations(self):
        session = fake_session(
            [FakeResponse(200, json_body={"locations": [{"name": "fsn1"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("hetzner.list_locations", {}, _credentials())
        assert out["locations"][0]["name"] == "fsn1"

    def test_list_datacenters_is_removed_upstream(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hetzner.list_datacenters", {}, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert "list_locations" in exc.value.message
        session.request.assert_not_called()

    def test_list_images_filters(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"images": [{"name": "ubuntu-24.04"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("hetzner.list_images", {"type": "system"}, _credentials())
        assert out["images"][0]["name"] == "ubuntu-24.04"
        assert _last_params(session)["type"] == "system"


# ---- ssh keys --------------------------------------------------------------


class TestSSHKeys:
    def test_list_ssh_keys(self):
        session = fake_session(
            [FakeResponse(200, json_body={"ssh_keys": [{"id": 1, "name": "ops"}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("hetzner.list_ssh_keys", {}, _credentials())
        assert out["ssh_keys"][0]["id"] == 1

    def test_create_ssh_key_requires_fields(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hetzner.create_ssh_key", {"name": "ops"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_ssh_key_happy_path(self):
        session = fake_session([FakeResponse(201, json_body={"ssh_key": {"id": 42}})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.create_ssh_key",
            {"name": "ops", "public_key": "ssh-ed25519 AAAA"},
            _credentials(),
        )
        assert out["ssh_key"]["id"] == 42

    def test_delete_ssh_key_happy_path(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.delete_ssh_key",
            {"ssh_key_id": 5},
            _credentials(),
        )
        assert out == {"deleted": True, "ssh_key_id": 5}
        method, url = _last_method_url(session)
        assert method == "DELETE"
        assert url.endswith("/ssh_keys/5")


# ---- volumes ---------------------------------------------------------------


class TestVolumes:
    def test_list_volumes(self):
        session = fake_session([FakeResponse(200, json_body={"volumes": [{"id": 1}]})])
        adapter = _adapter_with(session)
        out = adapter.execute("hetzner.list_volumes", {}, _credentials())
        assert out["volumes"][0]["id"] == 1

    def test_create_volume_requires_fields(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hetzner.create_volume", {"name": "data"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_volume_happy_path(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "volume": {"id": 99},
                        "action": {"id": 1000},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.create_volume",
            {"name": "data", "size": 40, "location": "fsn1"},
            _credentials(),
        )
        assert out["volume"]["id"] == 99
        body = _last_json(session)
        assert body == {"name": "data", "size": 40, "location": "fsn1"}

    def test_create_volume_attaches_via_assignee(self):
        session = fake_session(
            [FakeResponse(201, json_body={"volume": {"id": 99}, "action": {"id": 1}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "hetzner.create_volume",
            {"name": "data", "size": 40, "server": 5, "automount": True},
            _credentials(),
        )
        body = _last_json(session)
        assert body == {
            "name": "data",
            "size": 40,
            "automount": True,
            "assignee": {"type": "server", "id": 5},
        }
        assert "server" not in body

    def test_attach_volume(self):
        session = fake_session([FakeResponse(200, json_body={"action": {"id": 1}})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.attach_volume",
            {"volume_id": 7, "server": 3, "automount": True},
            _credentials(),
        )
        assert out["action"]["id"] == 1
        method, url = _last_method_url(session)
        assert method == "POST"
        assert url.endswith("/volumes/7/actions/attach")
        body = _last_json(session)
        assert body == {"assignee": {"type": "server", "id": 3}, "automount": True}

    def test_detach_volume(self):
        session = fake_session([FakeResponse(200, json_body={"action": {"id": 2}})])
        adapter = _adapter_with(session)
        out = adapter.execute("hetzner.detach_volume", {"volume_id": 7}, _credentials())
        assert out["action"]["id"] == 2
        _, url = _last_method_url(session)
        assert url.endswith("/volumes/7/actions/detach")

    def test_delete_volume_happy_path(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.delete_volume",
            {"volume_id": 7},
            _credentials(),
        )
        assert out == {"deleted": True, "volume_id": 7}


# ---- networks --------------------------------------------------------------


class TestNetworks:
    def test_list_networks(self):
        session = fake_session([FakeResponse(200, json_body={"networks": [{"id": 1}]})])
        adapter = _adapter_with(session)
        out = adapter.execute("hetzner.list_networks", {}, _credentials())
        assert out["networks"][0]["id"] == 1

    def test_create_network_requires_fields(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hetzner.create_network", {"name": "n"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_network_happy_path(self):
        session = fake_session([FakeResponse(201, json_body={"network": {"id": 11}})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.create_network",
            {"name": "vpc", "ip_range": "10.0.0.0/16"},
            _credentials(),
        )
        assert out["network"]["id"] == 11

    def test_delete_network_happy_path(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.delete_network",
            {"network_id": 11},
            _credentials(),
        )
        assert out == {"deleted": True, "network_id": 11}


# ---- firewalls -------------------------------------------------------------


class TestFirewalls:
    def test_list_firewalls(self):
        session = fake_session(
            [FakeResponse(200, json_body={"firewalls": [{"id": 1}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("hetzner.list_firewalls", {}, _credentials())
        assert out["firewalls"][0]["id"] == 1

    def test_create_firewall(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"firewall": {"id": 9}, "actions": []},
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.create_firewall",
            {
                "name": "web-fw",
                "rules": [{"direction": "in", "protocol": "tcp", "port": "443"}],
            },
            _credentials(),
        )
        assert out["firewall"]["id"] == 9

    def test_set_firewall_rules(self):
        session = fake_session([FakeResponse(200, json_body={"actions": [{"id": 1}]})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.set_firewall_rules",
            {
                "firewall_id": 9,
                "rules": [{"direction": "in", "protocol": "tcp", "port": "80"}],
            },
            _credentials(),
        )
        assert out["actions"][0]["id"] == 1
        _, url = _last_method_url(session)
        assert url.endswith("/firewalls/9/actions/set_rules")

    def test_apply_firewall(self):
        session = fake_session([FakeResponse(200, json_body={"actions": [{"id": 2}]})])
        adapter = _adapter_with(session)
        adapter.execute(
            "hetzner.apply_firewall_to_resources",
            {
                "firewall_id": 9,
                "apply_to": [{"type": "server", "server": {"id": 5}}],
            },
            _credentials(),
        )
        _, url = _last_method_url(session)
        assert url.endswith("/firewalls/9/actions/apply_to_resources")

    def test_remove_firewall_uses_remove_from_field(self):
        session = fake_session([FakeResponse(200, json_body={"actions": [{"id": 3}]})])
        adapter = _adapter_with(session)
        adapter.execute(
            "hetzner.remove_firewall_from_resources",
            {
                "firewall_id": 9,
                "apply_to": [{"type": "server", "server": {"id": 5}}],
            },
            _credentials(),
        )
        body = _last_json(session)
        assert "remove_from" in body
        _, url = _last_method_url(session)
        assert url.endswith("/firewalls/9/actions/remove_from_resources")


# ---- floating ips ----------------------------------------------------------


class TestFloatingIPs:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"floating_ips": [{"id": 1}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("hetzner.list_floating_ips", {}, _credentials())
        assert out["floating_ips"][0]["id"] == 1

    def test_create_requires_type(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hetzner.create_floating_ip", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_happy_path(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "floating_ip": {"id": 22},
                        "action": {"id": 100},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.create_floating_ip",
            {"type": "ipv4", "home_location": "fsn1"},
            _credentials(),
        )
        assert out["floating_ip"]["id"] == 22

    def test_assign(self):
        session = fake_session([FakeResponse(200, json_body={"action": {"id": 1}})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.assign_floating_ip",
            {"floating_ip_id": 22, "server": 5},
            _credentials(),
        )
        assert out["action"]["id"] == 1
        _, url = _last_method_url(session)
        assert url.endswith("/floating_ips/22/actions/assign")

    def test_unassign(self):
        session = fake_session([FakeResponse(200, json_body={"action": {"id": 2}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "hetzner.unassign_floating_ip",
            {"floating_ip_id": 22},
            _credentials(),
        )
        _, url = _last_method_url(session)
        assert url.endswith("/floating_ips/22/actions/unassign")


# ---- load balancers --------------------------------------------------------


class TestLoadBalancers:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"load_balancers": [{"id": 1}]})]
        )
        adapter = _adapter_with(session)
        out = adapter.execute("hetzner.list_load_balancers", {}, _credentials())
        assert out["load_balancers"][0]["id"] == 1

    def test_create_requires_fields(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hetzner.create_load_balancer", {"name": "lb"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_happy_path(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "load_balancer": {"id": 7},
                        "action": {"id": 1},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.create_load_balancer",
            {
                "name": "lb",
                "load_balancer_type": "lb11",
                "location": "fsn1",
            },
            _credentials(),
        )
        assert out["load_balancer"]["id"] == 7

    def test_create_with_primary_ips(self):
        session = fake_session(
            [FakeResponse(201, json_body={"load_balancer": {"id": 7}, "action": {}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "hetzner.create_load_balancer",
            {
                "name": "lb",
                "load_balancer_type": "lb11",
                "location": "fsn1",
                "public_net": {"ipv4": 11, "ipv6": 12},
            },
            _credentials(),
        )
        method, url = _last_method_url(session)
        assert method == "POST"
        assert url.endswith("/load_balancers")
        assert _last_json(session)["public_net"] == {"ipv4": 11, "ipv6": 12}


# ---- actions ---------------------------------------------------------------


class TestActions:
    def test_list_actions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "actions": [{"id": 1, "status": "running"}],
                        "meta": {},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.list_actions", {"id": [1, 2], "status": "running"}, _credentials()
        )
        assert out["actions"][0]["id"] == 1
        params = _last_params(session)
        assert params["id"] == [1, 2]
        assert "status" not in params

    def test_list_actions_requires_ids(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hetzner.list_actions", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_action(self):
        session = fake_session([FakeResponse(200, json_body={"action": {"id": 42}})])
        adapter = _adapter_with(session)
        out = adapter.execute("hetzner.get_action", {"action_id": 42}, _credentials())
        assert out["action"]["id"] == 42
        _, url = _last_method_url(session)
        assert url.endswith("/actions/42")


# ---- servers (extended) ----------------------------------------------------


def _ok(body: dict | None = None, status: int = 200):
    return fake_session([FakeResponse(status, json_body=body or {})])


class TestServersExtended:
    def test_update_server(self):
        session = _ok({"server": {"id": 5, "name": "web-2"}})
        out = _adapter_with(session).execute(
            "hetzner.update_server",
            {"server_id": 5, "name": "web-2", "labels": {"env": "prod"}},
            _credentials(),
        )
        assert out == {"server": {"id": 5, "name": "web-2"}}
        method, url = _last_method_url(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/servers/5"
        assert _last_json(session) == {"name": "web-2", "labels": {"env": "prod"}}

    def test_list_server_actions_for_one_server(self):
        session = _ok({"actions": [{"id": 1}], "meta": {"pagination": {}}})
        out = _adapter_with(session).execute(
            "hetzner.list_server_actions",
            {"server_id": 5, "status": "running", "id": [9]},
            _credentials(),
        )
        assert out["actions"] == [{"id": 1}]
        method, url = _last_method_url(session)
        assert method == "GET"
        assert url.endswith("/servers/5/actions")
        assert _last_params(session) == {"status": "running"}

    def test_list_server_actions_for_all_servers(self):
        session = _ok({"actions": []})
        _adapter_with(session).execute(
            "hetzner.list_server_actions", {"id": [9, 10]}, _credentials()
        )
        _, url = _last_method_url(session)
        assert url.endswith("/servers/actions")
        assert _last_params(session) == {"id": [9, 10]}

    @pytest.mark.parametrize(
        "cap,verb,params,body",
        [
            (
                "hetzner.add_server_to_placement_group",
                "add_to_placement_group",
                {"placement_group": 3},
                {"placement_group": 3},
            ),
            (
                "hetzner.remove_server_from_placement_group",
                "remove_from_placement_group",
                {},
                {},
            ),
            ("hetzner.attach_iso_to_server", "attach_iso", {"iso": "x"}, {"iso": "x"}),
            ("hetzner.detach_iso_from_server", "detach_iso", {}, {}),
            (
                "hetzner.attach_server_to_network",
                "attach_to_network",
                {"network": 4, "ip": "10.0.0.2", "alias_ips": ["10.0.0.3"]},
                {"network": 4, "ip": "10.0.0.2", "alias_ips": ["10.0.0.3"]},
            ),
            (
                "hetzner.detach_server_from_network",
                "detach_from_network",
                {"network": 4},
                {"network": 4},
            ),
            (
                "hetzner.change_server_alias_ips",
                "change_alias_ips",
                {"network": 4, "alias_ips": []},
                {"network": 4, "alias_ips": []},
            ),
            (
                "hetzner.change_server_dns_ptr",
                "change_dns_ptr",
                {"ip": "1.2.3.4", "dns_ptr": None},
                {"ip": "1.2.3.4", "dns_ptr": None},
            ),
            (
                "hetzner.change_server_protection",
                "change_protection",
                {"delete": True, "rebuild": True},
                {"delete": True, "rebuild": True},
            ),
            ("hetzner.enable_server_backup", "enable_backup", {}, {}),
            ("hetzner.disable_server_backup", "disable_backup", {}, {}),
            ("hetzner.disable_server_rescue", "disable_rescue", {}, {}),
        ],
    )
    def test_server_actions(self, cap, verb, params, body):
        session = _ok({"action": {"id": 77, "command": verb}})
        out = _adapter_with(session).execute(
            cap, {"server_id": 5, **params}, _credentials()
        )
        assert out == {"action": {"id": 77, "command": verb}}
        method, url = _last_method_url(session)
        assert method == "POST"
        assert url == f"{API_BASE}/servers/5/actions/{verb}"
        assert _last_json(session) == body

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("hetzner.add_server_to_placement_group", {"server_id": 5}),
            ("hetzner.attach_iso_to_server", {"server_id": 5}),
            ("hetzner.attach_server_to_network", {"server_id": 5}),
            ("hetzner.change_server_alias_ips", {"server_id": 5, "network": 4}),
            ("hetzner.change_server_dns_ptr", {"server_id": 5, "ip": "1.2.3.4"}),
            ("hetzner.update_server", {}),
        ],
    )
    def test_server_actions_require_fields(self, cap, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(cap, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_create_server_image(self):
        session = _ok({"image": {"id": 8}, "action": {"id": 9}}, status=201)
        out = _adapter_with(session).execute(
            "hetzner.create_server_image",
            {"server_id": 5, "description": "pre-upgrade", "type": "snapshot"},
            _credentials(),
        )
        assert out == {"image": {"id": 8}, "action": {"id": 9}}
        _, url = _last_method_url(session)
        assert url.endswith("/servers/5/actions/create_image")
        assert _last_json(session) == {"description": "pre-upgrade", "type": "snapshot"}

    def test_enable_rescue_scrubs_root_password(self):
        session = _ok({"action": {"id": 4}, "root_password": "rescue-secret"})
        out = _adapter_with(session).execute(
            "hetzner.enable_server_rescue",
            {"server_id": 5, "ssh_keys": [2]},
            _credentials(),
        )
        assert out == {"action": {"id": 4}}
        assert "rescue-secret" not in str(out)
        _, url = _last_method_url(session)
        assert url.endswith("/servers/5/actions/enable_rescue")
        assert _last_json(session) == {"ssh_keys": [2]}

    def test_get_server_metrics(self):
        session = _ok({"metrics": {"step": 60, "time_series": {}}})
        out = _adapter_with(session).execute(
            "hetzner.get_server_metrics",
            {
                "server_id": 5,
                "type": ["cpu", "disk"],
                "start": "2026-01-01T00:00:00Z",
                "end": "2026-01-02T00:00:00Z",
                "step": "60",
            },
            _credentials(),
        )
        assert out["metrics"]["step"] == 60
        method, url = _last_method_url(session)
        assert method == "GET"
        assert url.endswith("/servers/5/metrics")
        assert _last_params(session) == {
            "type": ["cpu", "disk"],
            "start": "2026-01-01T00:00:00Z",
            "end": "2026-01-02T00:00:00Z",
            "step": "60",
        }

    def test_get_server_metrics_requires_window(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "hetzner.get_server_metrics",
                {"server_id": 5, "type": ["cpu"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_path_segment_is_escaped(self):
        session = _ok({"server": {}})
        _adapter_with(session).execute(
            "hetzner.get_server", {"server_id": "../ssh_keys"}, _credentials()
        )
        _, url = _last_method_url(session)
        assert url == f"{API_BASE}/servers/..%2Fssh_keys"

    def test_dot_dot_path_segment_rejected(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "hetzner.get_server", {"server_id": ".."}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


# ---- catalog, images, isos, ssh keys (extended) ---------------------------


class TestCatalogExtended:
    @pytest.mark.parametrize(
        "cap,params,path,key",
        [
            (
                "hetzner.get_server_type",
                {"server_type_id": 1},
                "/server_types/1",
                "server_type",
            ),
            ("hetzner.get_location", {"location_id": 2}, "/locations/2", "location"),
            ("hetzner.get_pricing", {}, "/pricing", "pricing"),
            ("hetzner.get_image", {"image_id": 3}, "/images/3", "image"),
            ("hetzner.get_iso", {"iso_id": 4}, "/isos/4", "iso"),
            ("hetzner.get_ssh_key", {"ssh_key_id": 5}, "/ssh_keys/5", "ssh_key"),
        ],
    )
    def test_get_one(self, cap, params, path, key):
        session = _ok({key: {"id": 1}})
        out = _adapter_with(session).execute(cap, params, _credentials())
        assert out == {key: {"id": 1}}
        method, url = _last_method_url(session)
        assert method == "GET"
        assert url == f"{API_BASE}{path}"

    def test_list_isos_filters(self):
        session = _ok({"isos": [{"id": 1}], "meta": {}})
        out = _adapter_with(session).execute(
            "hetzner.list_isos", {"architecture": "arm", "per_page": 5}, _credentials()
        )
        assert out["isos"] == [{"id": 1}]
        _, url = _last_method_url(session)
        assert url.endswith("/isos")
        assert _last_params(session) == {"architecture": "arm", "per_page": 5}

    def test_list_ssh_keys_passes_filters(self):
        session = _ok({"ssh_keys": []})
        _adapter_with(session).execute(
            "hetzner.list_ssh_keys", {"fingerprint": "aa:bb", "page": 2}, _credentials()
        )
        assert _last_params(session) == {"fingerprint": "aa:bb", "page": 2}

    def test_list_server_types_passes_filters(self):
        session = _ok({"server_types": []})
        _adapter_with(session).execute(
            "hetzner.list_server_types", {"name": "cx22"}, _credentials()
        )
        assert _last_params(session) == {"name": "cx22"}

    def test_update_image(self):
        session = _ok({"image": {"id": 3, "type": "snapshot"}})
        out = _adapter_with(session).execute(
            "hetzner.update_image",
            {"image_id": 3, "type": "snapshot", "description": "keep"},
            _credentials(),
        )
        assert out["image"]["type"] == "snapshot"
        method, url = _last_method_url(session)
        assert method == "PUT"
        assert url.endswith("/images/3")
        assert _last_json(session) == {"type": "snapshot", "description": "keep"}

    def test_delete_image(self):
        session = fake_session([FakeResponse(204)])
        out = _adapter_with(session).execute(
            "hetzner.delete_image", {"image_id": 3}, _credentials()
        )
        assert out == {"deleted": True, "image_id": 3}
        method, url = _last_method_url(session)
        assert method == "DELETE"
        assert url.endswith("/images/3")

    def test_change_image_protection(self):
        session = _ok({"action": {"id": 1}})
        _adapter_with(session).execute(
            "hetzner.change_image_protection",
            {"image_id": 3, "delete": True},
            _credentials(),
        )
        _, url = _last_method_url(session)
        assert url.endswith("/images/3/actions/change_protection")
        assert _last_json(session) == {"delete": True}

    def test_list_image_actions(self):
        session = _ok({"actions": [{"id": 1}]})
        out = _adapter_with(session).execute(
            "hetzner.list_image_actions", {"image_id": 3}, _credentials()
        )
        assert out["actions"] == [{"id": 1}]
        _, url = _last_method_url(session)
        assert url.endswith("/images/3/actions")

    def test_update_ssh_key(self):
        session = _ok({"ssh_key": {"id": 5, "name": "laptop"}})
        out = _adapter_with(session).execute(
            "hetzner.update_ssh_key",
            {"ssh_key_id": 5, "name": "laptop"},
            _credentials(),
        )
        assert out["ssh_key"]["name"] == "laptop"
        method, url = _last_method_url(session)
        assert method == "PUT"
        assert url.endswith("/ssh_keys/5")
        assert _last_json(session) == {"name": "laptop"}


# ---- volumes, networks, firewalls, IPs, placement groups -------------------


class TestNetworkingExtended:
    @pytest.mark.parametrize(
        "cap,params,path,key",
        [
            ("hetzner.get_volume", {"volume_id": 1}, "/volumes/1", "volume"),
            ("hetzner.get_network", {"network_id": 2}, "/networks/2", "network"),
            ("hetzner.get_firewall", {"firewall_id": 3}, "/firewalls/3", "firewall"),
            (
                "hetzner.get_floating_ip",
                {"floating_ip_id": 4},
                "/floating_ips/4",
                "floating_ip",
            ),
            (
                "hetzner.get_primary_ip",
                {"primary_ip_id": 5},
                "/primary_ips/5",
                "primary_ip",
            ),
            (
                "hetzner.get_placement_group",
                {"placement_group_id": 6},
                "/placement_groups/6",
                "placement_group",
            ),
        ],
    )
    def test_get_one(self, cap, params, path, key):
        session = _ok({key: {"id": 1}})
        out = _adapter_with(session).execute(cap, params, _credentials())
        assert out == {key: {"id": 1}}
        method, url = _last_method_url(session)
        assert method == "GET"
        assert url == f"{API_BASE}{path}"

    @pytest.mark.parametrize(
        "cap,params,path,key,body",
        [
            (
                "hetzner.update_volume",
                {"volume_id": 1, "name": "data"},
                "/volumes/1",
                "volume",
                {"name": "data"},
            ),
            (
                "hetzner.update_network",
                {"network_id": 2, "expose_routes_to_vswitch": True},
                "/networks/2",
                "network",
                {"expose_routes_to_vswitch": True},
            ),
            (
                "hetzner.update_firewall",
                {"firewall_id": 3, "labels": {"a": "b"}},
                "/firewalls/3",
                "firewall",
                {"labels": {"a": "b"}},
            ),
            (
                "hetzner.update_floating_ip",
                {"floating_ip_id": 4, "description": "vip"},
                "/floating_ips/4",
                "floating_ip",
                {"description": "vip"},
            ),
            (
                "hetzner.update_primary_ip",
                {"primary_ip_id": 5, "auto_delete": True},
                "/primary_ips/5",
                "primary_ip",
                {"auto_delete": True},
            ),
            (
                "hetzner.update_placement_group",
                {"placement_group_id": 6, "name": "pg"},
                "/placement_groups/6",
                "placement_group",
                {"name": "pg"},
            ),
        ],
    )
    def test_update(self, cap, params, path, key, body):
        session = _ok({key: {"id": 9}})
        out = _adapter_with(session).execute(cap, params, _credentials())
        assert out == {key: {"id": 9}}
        method, url = _last_method_url(session)
        assert method == "PUT"
        assert url == f"{API_BASE}{path}"
        assert _last_json(session) == body

    @pytest.mark.parametrize(
        "cap,id_param,path",
        [
            ("hetzner.delete_firewall", "firewall_id", "/firewalls/3"),
            ("hetzner.delete_floating_ip", "floating_ip_id", "/floating_ips/3"),
            ("hetzner.delete_primary_ip", "primary_ip_id", "/primary_ips/3"),
            (
                "hetzner.delete_placement_group",
                "placement_group_id",
                "/placement_groups/3",
            ),
        ],
    )
    def test_delete(self, cap, id_param, path):
        session = fake_session([FakeResponse(204)])
        out = _adapter_with(session).execute(cap, {id_param: 3}, _credentials())
        assert out == {"deleted": True, id_param: 3}
        method, url = _last_method_url(session)
        assert method == "DELETE"
        assert url == f"{API_BASE}{path}"

    @pytest.mark.parametrize(
        "cap,params,path,body",
        [
            (
                "hetzner.resize_volume",
                {"volume_id": 1, "size": 50},
                "/volumes/1/actions/resize",
                {"size": 50},
            ),
            (
                "hetzner.change_volume_protection",
                {"volume_id": 1, "delete": True},
                "/volumes/1/actions/change_protection",
                {"delete": True},
            ),
            (
                "hetzner.add_network_route",
                {"network_id": 2, "destination": "10.1.0.0/24", "gateway": "10.0.0.1"},
                "/networks/2/actions/add_route",
                {"destination": "10.1.0.0/24", "gateway": "10.0.0.1"},
            ),
            (
                "hetzner.delete_network_route",
                {"network_id": 2, "destination": "10.1.0.0/24", "gateway": "10.0.0.1"},
                "/networks/2/actions/delete_route",
                {"destination": "10.1.0.0/24", "gateway": "10.0.0.1"},
            ),
            (
                "hetzner.add_network_subnet",
                {"network_id": 2, "type": "cloud", "network_zone": "eu-central"},
                "/networks/2/actions/add_subnet",
                {"type": "cloud", "network_zone": "eu-central"},
            ),
            (
                "hetzner.delete_network_subnet",
                {"network_id": 2, "ip_range": "10.0.1.0/24"},
                "/networks/2/actions/delete_subnet",
                {"ip_range": "10.0.1.0/24"},
            ),
            (
                "hetzner.change_network_ip_range",
                {"network_id": 2, "ip_range": "10.0.0.0/8"},
                "/networks/2/actions/change_ip_range",
                {"ip_range": "10.0.0.0/8"},
            ),
            (
                "hetzner.change_network_protection",
                {"network_id": 2, "delete": False},
                "/networks/2/actions/change_protection",
                {"delete": False},
            ),
            (
                "hetzner.change_floating_ip_dns_ptr",
                {"floating_ip_id": 4, "ip": "1.2.3.4", "dns_ptr": "vip.example.com"},
                "/floating_ips/4/actions/change_dns_ptr",
                {"ip": "1.2.3.4", "dns_ptr": "vip.example.com"},
            ),
            (
                "hetzner.change_floating_ip_protection",
                {"floating_ip_id": 4, "delete": True},
                "/floating_ips/4/actions/change_protection",
                {"delete": True},
            ),
            (
                "hetzner.assign_primary_ip",
                {"primary_ip_id": 5, "assignee_id": 42},
                "/primary_ips/5/actions/assign",
                {"assignee_id": 42, "assignee_type": "server"},
            ),
            (
                "hetzner.unassign_primary_ip",
                {"primary_ip_id": 5},
                "/primary_ips/5/actions/unassign",
                {},
            ),
            (
                "hetzner.change_primary_ip_dns_ptr",
                {"primary_ip_id": 5, "ip": "1.2.3.4", "dns_ptr": None},
                "/primary_ips/5/actions/change_dns_ptr",
                {"ip": "1.2.3.4", "dns_ptr": None},
            ),
            (
                "hetzner.change_primary_ip_protection",
                {"primary_ip_id": 5, "delete": True},
                "/primary_ips/5/actions/change_protection",
                {"delete": True},
            ),
        ],
    )
    def test_actions(self, cap, params, path, body):
        session = _ok({"action": {"id": 11}})
        out = _adapter_with(session).execute(cap, params, _credentials())
        assert out == {"action": {"id": 11}}
        method, url = _last_method_url(session)
        assert method == "POST"
        assert url == f"{API_BASE}{path}"
        assert _last_json(session) == body

    @pytest.mark.parametrize(
        "cap,params",
        [
            ("hetzner.resize_volume", {"volume_id": 1}),
            ("hetzner.add_network_route", {"network_id": 2, "destination": "x"}),
            ("hetzner.add_network_subnet", {"network_id": 2, "type": "cloud"}),
            ("hetzner.assign_primary_ip", {"primary_ip_id": 5}),
            ("hetzner.create_primary_ip", {"name": "ip"}),
            ("hetzner.create_placement_group", {}),
            ("hetzner.change_floating_ip_dns_ptr", {"floating_ip_id": 4, "ip": "x"}),
        ],
    )
    def test_required_fields(self, cap, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(cap, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    @pytest.mark.parametrize(
        "cap,id_param,collection",
        [
            ("hetzner.list_volume_actions", "volume_id", "volumes"),
            ("hetzner.list_network_actions", "network_id", "networks"),
            ("hetzner.list_firewall_actions", "firewall_id", "firewalls"),
            ("hetzner.list_floating_ip_actions", "floating_ip_id", "floating_ips"),
            ("hetzner.list_primary_ip_actions", "primary_ip_id", "primary_ips"),
        ],
    )
    def test_list_actions(self, cap, id_param, collection):
        session = fake_session(
            [
                FakeResponse(200, json_body={"actions": [{"id": 1}], "meta": {}}),
                FakeResponse(200, json_body={"actions": [], "meta": {}}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(cap, {id_param: 7, "sort": "id:desc"}, _credentials())
        assert out["actions"] == [{"id": 1}]
        _, url = _last_method_url(session)
        assert url == f"{API_BASE}/{collection}/7/actions"
        assert _last_params(session) == {"sort": "id:desc"}
        adapter.execute(cap, {"status": "error"}, _credentials())
        _, url = _last_method_url(session)
        assert url == f"{API_BASE}/{collection}/actions"

    def test_list_network_members(self):
        session = _ok({"members": [{"type": "server"}], "meta": {}})
        out = _adapter_with(session).execute(
            "hetzner.list_network_members",
            {"network_id": 2, "type": "server", "status": "ok"},
            _credentials(),
        )
        assert out["members"] == [{"type": "server"}]
        _, url = _last_method_url(session)
        assert url.endswith("/networks/2/members")
        assert _last_params(session) == {"type": "server", "status": "ok"}

    def test_list_primary_ips(self):
        session = _ok({"primary_ips": [{"id": 1}], "meta": {}})
        out = _adapter_with(session).execute(
            "hetzner.list_primary_ips", {"ip": "1.2.3.4"}, _credentials()
        )
        assert out["primary_ips"] == [{"id": 1}]
        _, url = _last_method_url(session)
        assert url.endswith("/primary_ips")
        assert _last_params(session) == {"ip": "1.2.3.4"}

    def test_create_primary_ip(self):
        session = _ok({"primary_ip": {"id": 1}, "action": None}, status=201)
        out = _adapter_with(session).execute(
            "hetzner.create_primary_ip",
            {"name": "ip", "type": "ipv4", "location": "fsn1", "auto_delete": False},
            _credentials(),
        )
        assert out == {"primary_ip": {"id": 1}, "action": {}}
        method, url = _last_method_url(session)
        assert method == "POST"
        assert url.endswith("/primary_ips")
        assert _last_json(session) == {
            "name": "ip",
            "type": "ipv4",
            "location": "fsn1",
            "auto_delete": False,
        }

    def test_list_placement_groups(self):
        session = _ok({"placement_groups": [{"id": 1}], "meta": {}})
        out = _adapter_with(session).execute(
            "hetzner.list_placement_groups", {"type": "spread"}, _credentials()
        )
        assert out["placement_groups"] == [{"id": 1}]
        assert _last_params(session) == {"type": "spread"}

    def test_create_placement_group_defaults_to_spread(self):
        session = _ok({"placement_group": {"id": 1}, "action": {"id": 2}}, status=201)
        out = _adapter_with(session).execute(
            "hetzner.create_placement_group", {"name": "pg"}, _credentials()
        )
        assert out == {"placement_group": {"id": 1}, "action": {"id": 2}}
        _, url = _last_method_url(session)
        assert url.endswith("/placement_groups")
        assert _last_json(session) == {"type": "spread", "name": "pg"}


# ---- load balancers and certificates ---------------------------------------


class TestLoadBalancersExtended:
    def test_get_update_delete(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"load_balancer": {"id": 3}}),
                FakeResponse(200, json_body={"load_balancer": {"id": 3, "name": "x"}}),
                FakeResponse(201, json_body={"action": {"id": 8}}),
            ]
        )
        adapter = _adapter_with(session)
        assert adapter.execute(
            "hetzner.get_load_balancer", {"load_balancer_id": 3}, _credentials()
        ) == {"load_balancer": {"id": 3}}
        assert _last_method_url(session) == ("GET", f"{API_BASE}/load_balancers/3")
        adapter.execute(
            "hetzner.update_load_balancer",
            {"load_balancer_id": 3, "name": "x"},
            _credentials(),
        )
        assert _last_method_url(session) == ("PUT", f"{API_BASE}/load_balancers/3")
        assert _last_json(session) == {"name": "x"}
        out = adapter.execute(
            "hetzner.delete_load_balancer", {"load_balancer_id": 3}, _credentials()
        )
        assert out == {"action": {"id": 8}}
        assert _last_method_url(session) == ("DELETE", f"{API_BASE}/load_balancers/3")

    @pytest.mark.parametrize(
        "cap,verb,params,body",
        [
            (
                "hetzner.add_load_balancer_service",
                "add_service",
                {"protocol": "http", "listen_port": 80, "destination_port": 8080},
                {"protocol": "http", "listen_port": 80, "destination_port": 8080},
            ),
            (
                "hetzner.update_load_balancer_service",
                "update_service",
                {"listen_port": 80, "proxyprotocol": True},
                {"listen_port": 80, "proxyprotocol": True},
            ),
            (
                "hetzner.delete_load_balancer_service",
                "delete_service",
                {"listen_port": 80},
                {"listen_port": 80},
            ),
            (
                "hetzner.add_load_balancer_target",
                "add_target",
                {"type": "server", "server": {"id": 5}, "use_private_ip": True},
                {"type": "server", "server": {"id": 5}, "use_private_ip": True},
            ),
            (
                "hetzner.remove_load_balancer_target",
                "remove_target",
                {"type": "label_selector", "label_selector": {"selector": "a=b"}},
                {"type": "label_selector", "label_selector": {"selector": "a=b"}},
            ),
            (
                "hetzner.attach_load_balancer_to_network",
                "attach_to_network",
                {"network": 4, "ip": "10.0.0.5"},
                {"network": 4, "ip": "10.0.0.5"},
            ),
            (
                "hetzner.detach_load_balancer_from_network",
                "detach_from_network",
                {"network": 4},
                {"network": 4},
            ),
            (
                "hetzner.change_load_balancer_algorithm",
                "change_algorithm",
                {"type": "least_connections"},
                {"type": "least_connections"},
            ),
            (
                "hetzner.change_load_balancer_dns_ptr",
                "change_dns_ptr",
                {"ip": "1.2.3.4", "dns_ptr": "lb.example.com"},
                {"ip": "1.2.3.4", "dns_ptr": "lb.example.com"},
            ),
            (
                "hetzner.change_load_balancer_protection",
                "change_protection",
                {"delete": True},
                {"delete": True},
            ),
            (
                "hetzner.change_load_balancer_type",
                "change_type",
                {"load_balancer_type": "lb21"},
                {"load_balancer_type": "lb21"},
            ),
            (
                "hetzner.enable_load_balancer_public_interface",
                "enable_public_interface",
                {},
                {},
            ),
            (
                "hetzner.disable_load_balancer_public_interface",
                "disable_public_interface",
                {},
                {},
            ),
        ],
    )
    def test_actions(self, cap, verb, params, body):
        session = _ok({"action": {"id": 1, "command": verb}})
        out = _adapter_with(session).execute(
            cap, {"load_balancer_id": 3, **params}, _credentials()
        )
        assert out == {"action": {"id": 1, "command": verb}}
        assert _last_method_url(session) == (
            "POST",
            f"{API_BASE}/load_balancers/3/actions/{verb}",
        )
        assert _last_json(session) == body

    @pytest.mark.parametrize(
        "cap",
        [
            "hetzner.add_load_balancer_service",
            "hetzner.update_load_balancer_service",
            "hetzner.delete_load_balancer_service",
            "hetzner.add_load_balancer_target",
            "hetzner.change_load_balancer_type",
        ],
    )
    def test_actions_require_fields(self, cap):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(cap, {"load_balancer_id": 3}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_metrics(self):
        session = _ok({"metrics": {"step": 60}})
        out = _adapter_with(session).execute(
            "hetzner.get_load_balancer_metrics",
            {
                "load_balancer_id": 3,
                "type": ["bandwidth"],
                "start": "2026-01-01T00:00:00Z",
                "end": "2026-01-01T01:00:00Z",
            },
            _credentials(),
        )
        assert out == {"metrics": {"step": 60}}
        assert _last_method_url(session) == (
            "GET",
            f"{API_BASE}/load_balancers/3/metrics",
        )
        assert _last_params(session)["type"] == ["bandwidth"]

    def test_list_actions(self):
        session = _ok({"actions": [{"id": 1}]})
        _adapter_with(session).execute(
            "hetzner.list_load_balancer_actions",
            {"load_balancer_id": 3},
            _credentials(),
        )
        assert _last_method_url(session)[1].endswith("/load_balancers/3/actions")

    def test_types(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"load_balancer_types": [{"id": 1}]}),
                FakeResponse(200, json_body={"load_balancer_type": {"id": 1}}),
            ]
        )
        adapter = _adapter_with(session)
        out = adapter.execute(
            "hetzner.list_load_balancer_types", {"name": "lb11"}, _credentials()
        )
        assert out == {"load_balancer_types": [{"id": 1}], "meta": {}}
        assert _last_params(session) == {"name": "lb11"}
        out = adapter.execute(
            "hetzner.get_load_balancer_type",
            {"load_balancer_type_id": 1},
            _credentials(),
        )
        assert out == {"load_balancer_type": {"id": 1}}
        assert _last_method_url(session)[1].endswith("/load_balancer_types/1")

    def test_list_load_balancers_paginates(self):
        session = _ok({"load_balancers": []})
        _adapter_with(session).execute(
            "hetzner.list_load_balancers", {"page": 2, "per_page": 10}, _credentials()
        )
        assert _last_params(session) == {"page": 2, "per_page": 10}


class TestCertificates:
    def test_list(self):
        session = _ok({"certificates": [{"id": 1}], "meta": {}})
        out = _adapter_with(session).execute(
            "hetzner.list_certificates", {"type": "managed"}, _credentials()
        )
        assert out["certificates"] == [{"id": 1}]
        assert _last_method_url(session) == ("GET", f"{API_BASE}/certificates")
        assert _last_params(session) == {"type": "managed"}

    def test_get(self):
        session = _ok({"certificate": {"id": 1}})
        out = _adapter_with(session).execute(
            "hetzner.get_certificate", {"certificate_id": 1}, _credentials()
        )
        assert out == {"certificate": {"id": 1}}
        assert _last_method_url(session)[1].endswith("/certificates/1")

    def test_create_uploaded_scrubs_private_key(self):
        session = _ok(
            {
                "certificate": {"id": 1, "private_key": "-----BEGIN KEY-----"},
                "action": None,
            },
            status=201,
        )
        out = _adapter_with(session).execute(
            "hetzner.create_certificate",
            {"name": "web", "certificate": "CERT", "private_key": "KEY"},
            _credentials(),
        )
        assert out == {"certificate": {"id": 1}, "action": {}}
        assert _last_method_url(session) == ("POST", f"{API_BASE}/certificates")
        assert _last_json(session) == {
            "name": "web",
            "certificate": "CERT",
            "private_key": "KEY",
        }

    def test_create_managed_requires_domains(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "hetzner.create_certificate",
                {"name": "web", "type": "managed"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_create_uploaded_requires_key(self):
        session = fake_session([])
        with pytest.raises(ExecutionError):
            _adapter_with(session).execute(
                "hetzner.create_certificate",
                {"name": "web", "certificate": "CERT"},
                _credentials(),
            )
        session.request.assert_not_called()

    def test_create_managed(self):
        session = _ok({"certificate": {"id": 2}, "action": {"id": 3}}, status=201)
        out = _adapter_with(session).execute(
            "hetzner.create_certificate",
            {"name": "web", "type": "managed", "domain_names": ["example.com"]},
            _credentials(),
        )
        assert out == {"certificate": {"id": 2}, "action": {"id": 3}}
        assert _last_json(session)["domain_names"] == ["example.com"]

    def test_update_delete_retry(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"certificate": {"id": 1}}),
                FakeResponse(204),
                FakeResponse(201, json_body={"action": {"id": 4}}),
                FakeResponse(200, json_body={"actions": []}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "hetzner.update_certificate",
            {"certificate_id": 1, "name": "n"},
            _credentials(),
        )
        assert _last_method_url(session) == ("PUT", f"{API_BASE}/certificates/1")
        assert adapter.execute(
            "hetzner.delete_certificate", {"certificate_id": 1}, _credentials()
        ) == {"deleted": True, "certificate_id": 1}
        assert _last_method_url(session) == ("DELETE", f"{API_BASE}/certificates/1")
        assert adapter.execute(
            "hetzner.retry_certificate", {"certificate_id": 1}, _credentials()
        ) == {"action": {"id": 4}}
        assert _last_method_url(session) == (
            "POST",
            f"{API_BASE}/certificates/1/actions/retry",
        )
        adapter.execute(
            "hetzner.list_certificate_actions", {"certificate_id": 1}, _credentials()
        )
        assert _last_method_url(session)[1].endswith("/certificates/1/actions")


# ---- dns zones -------------------------------------------------------------


_ZONE_WITH_TSIG = {
    "id": 9,
    "name": "example.com",
    "primary_nameservers": [
        {"address": "198.51.100.1", "port": 53, "tsig_key": "c2VjcmV0"},
    ],
}


class TestZones:
    def test_list_zones_scrubs_tsig_key(self):
        session = _ok({"zones": [_ZONE_WITH_TSIG], "meta": {}})
        out = _adapter_with(session).execute(
            "hetzner.list_zones", {"mode": "secondary"}, _credentials()
        )
        assert out["zones"][0]["primary_nameservers"] == [
            {"address": "198.51.100.1", "port": 53}
        ]
        assert "c2VjcmV0" not in str(out)
        assert _last_method_url(session) == ("GET", f"{API_BASE}/zones")
        assert _last_params(session) == {"mode": "secondary"}

    def test_get_zone_scrubs_tsig_key(self):
        session = _ok({"zone": _ZONE_WITH_TSIG})
        out = _adapter_with(session).execute(
            "hetzner.get_zone", {"zone_id": 9}, _credentials()
        )
        assert "tsig_key" not in out["zone"]["primary_nameservers"][0]
        assert _last_method_url(session) == ("GET", f"{API_BASE}/zones/9")

    def test_create_zone_defaults_to_primary(self):
        session = _ok({"zone": _ZONE_WITH_TSIG, "action": {"id": 1}}, status=201)
        out = _adapter_with(session).execute(
            "hetzner.create_zone", {"name": "example.com", "ttl": 3600}, _credentials()
        )
        assert out["action"] == {"id": 1}
        assert "c2VjcmV0" not in str(out)
        assert _last_method_url(session) == ("POST", f"{API_BASE}/zones")
        assert _last_json(session) == {
            "mode": "primary",
            "name": "example.com",
            "ttl": 3600,
        }

    def test_update_and_delete_zone(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"zone": {"id": 9}}),
                FakeResponse(201, json_body={"action": {"id": 2}}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "hetzner.update_zone",
            {"zone_id": 9, "labels": {"env": "prod"}},
            _credentials(),
        )
        assert _last_method_url(session) == ("PUT", f"{API_BASE}/zones/9")
        assert _last_json(session) == {"labels": {"env": "prod"}}
        out = adapter.execute("hetzner.delete_zone", {"zone_id": 9}, _credentials())
        assert out == {"action": {"id": 2}}
        assert _last_method_url(session) == ("DELETE", f"{API_BASE}/zones/9")

    def test_export_zone_file(self):
        session = _ok({"zonefile": "$ORIGIN example.com.\n"})
        out = _adapter_with(session).execute(
            "hetzner.export_zone_file", {"zone_id": 9}, _credentials()
        )
        assert out == {"zonefile": "$ORIGIN example.com.\n"}
        assert _last_method_url(session) == ("GET", f"{API_BASE}/zones/9/zonefile")

    @pytest.mark.parametrize(
        "cap,verb,params",
        [
            ("hetzner.import_zone_file", "import_zonefile", {"zonefile": "x"}),
            (
                "hetzner.change_zone_primary_nameservers",
                "change_primary_nameservers",
                {"primary_nameservers": [{"address": "198.51.100.1"}]},
            ),
            ("hetzner.change_zone_protection", "change_protection", {"delete": True}),
            ("hetzner.change_zone_ttl", "change_ttl", {"ttl": 600}),
        ],
    )
    def test_zone_actions(self, cap, verb, params):
        session = _ok({"action": {"id": 3}})
        out = _adapter_with(session).execute(
            cap, {"zone_id": 9, **params}, _credentials()
        )
        assert out == {"action": {"id": 3}}
        assert _last_method_url(session) == (
            "POST",
            f"{API_BASE}/zones/9/actions/{verb}",
        )
        assert _last_json(session) == params

    def test_list_zone_actions(self):
        session = _ok({"actions": []})
        _adapter_with(session).execute(
            "hetzner.list_zone_actions", {"zone_id": 9}, _credentials()
        )
        assert _last_method_url(session)[1] == f"{API_BASE}/zones/9/actions"


class TestZoneRRSets:
    _PATH = {"zone_id": 9, "rr_name": "www", "rr_type": "A"}

    def test_list_rrsets(self):
        session = _ok({"rrsets": [{"id": "www/A"}], "meta": {}})
        out = _adapter_with(session).execute(
            "hetzner.list_zone_rrsets",
            {"zone_id": 9, "type": ["A", "AAAA"]},
            _credentials(),
        )
        assert out["rrsets"] == [{"id": "www/A"}]
        assert _last_method_url(session) == ("GET", f"{API_BASE}/zones/9/rrsets")
        assert _last_params(session) == {"type": ["A", "AAAA"]}

    def test_get_rrset_escapes_apex(self):
        session = _ok({"rrset": {"id": "@/MX"}})
        out = _adapter_with(session).execute(
            "hetzner.get_zone_rrset",
            {"zone_id": 9, "rr_name": "@", "rr_type": "MX"},
            _credentials(),
        )
        assert out == {"rrset": {"id": "@/MX"}}
        assert _last_method_url(session)[1] == f"{API_BASE}/zones/9/rrsets/%40/MX"

    def test_rrset_name_cannot_traverse(self):
        session = _ok({"rrset": {}})
        _adapter_with(session).execute(
            "hetzner.get_zone_rrset",
            {"zone_id": 9, "rr_name": "a/../../servers", "rr_type": "A"},
            _credentials(),
        )
        assert (
            _last_method_url(session)[1]
            == f"{API_BASE}/zones/9/rrsets/a%2F..%2F..%2Fservers/A"
        )

    def test_create_rrset(self):
        session = _ok({"rrset": {"id": "www/A"}, "action": {"id": 1}}, status=201)
        records = [{"value": "198.51.100.1", "comment": "web"}]
        out = _adapter_with(session).execute(
            "hetzner.create_zone_rrset",
            {"zone_id": 9, "name": "www", "type": "A", "ttl": 300, "records": records},
            _credentials(),
        )
        assert out == {"rrset": {"id": "www/A"}, "action": {"id": 1}}
        assert _last_method_url(session) == ("POST", f"{API_BASE}/zones/9/rrsets")
        assert _last_json(session) == {
            "name": "www",
            "type": "A",
            "ttl": 300,
            "records": records,
        }

    def test_create_rrset_requires_records(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "hetzner.create_zone_rrset",
                {"zone_id": 9, "name": "www", "type": "A"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_and_delete_rrset(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"rrset": {"id": "www/A"}}),
                FakeResponse(201, json_body={"action": {"id": 5}}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "hetzner.update_zone_rrset",
            {**self._PATH, "labels": {"a": "b"}},
            _credentials(),
        )
        assert _last_method_url(session) == (
            "PUT",
            f"{API_BASE}/zones/9/rrsets/www/A",
        )
        out = adapter.execute("hetzner.delete_zone_rrset", self._PATH, _credentials())
        assert out == {"action": {"id": 5}}
        assert _last_method_url(session)[0] == "DELETE"

    @pytest.mark.parametrize(
        "cap,verb,params",
        [
            (
                "hetzner.change_zone_rrset_protection",
                "change_protection",
                {"change": True},
            ),
            ("hetzner.change_zone_rrset_ttl", "change_ttl", {"ttl": None}),
            (
                "hetzner.set_zone_rrset_records",
                "set_records",
                {"records": [{"value": "1"}]},
            ),
            (
                "hetzner.add_zone_rrset_records",
                "add_records",
                {"records": [{"value": "1"}], "ttl": 60},
            ),
            (
                "hetzner.remove_zone_rrset_records",
                "remove_records",
                {"records": [{"value": "1"}]},
            ),
            (
                "hetzner.update_zone_rrset_records",
                "update_records",
                {"records": [{"value": "1", "comment": "c"}]},
            ),
        ],
    )
    def test_rrset_actions(self, cap, verb, params):
        session = _ok({"action": {"id": 6}})
        out = _adapter_with(session).execute(
            cap, {**self._PATH, **params}, _credentials()
        )
        assert out == {"action": {"id": 6}}
        assert _last_method_url(session) == (
            "POST",
            f"{API_BASE}/zones/9/rrsets/www/A/actions/{verb}",
        )
        assert _last_json(session) == params

    def test_change_ttl_requires_ttl(self):
        session = fake_session([])
        with pytest.raises(ExecutionError):
            _adapter_with(session).execute(
                "hetzner.change_zone_rrset_ttl", self._PATH, _credentials()
            )
        session.request.assert_not_called()


# ---- storage boxes ---------------------------------------------------------


class TestStorageBoxes:
    def test_list_uses_storage_host(self):
        session = _ok({"storage_boxes": [{"id": 1}], "meta": {}})
        out = _adapter_with(session).execute(
            "hetzner.list_storage_boxes", {"name": "backup"}, _credentials()
        )
        assert out == {"storage_boxes": [{"id": 1}], "meta": {}}
        assert _last_method_url(session) == ("GET", f"{STORAGE_API_BASE}/storage_boxes")
        assert _last_params(session) == {"name": "backup"}
        assert _last_headers(session)["Authorization"] == "Bearer hetzner-test-token"

    @pytest.mark.parametrize(
        "cap,params,path,key",
        [
            (
                "hetzner.get_storage_box",
                {"storage_box_id": 1},
                "/storage_boxes/1",
                "storage_box",
            ),
            (
                "hetzner.get_storage_box_action",
                {"action_id": 2},
                "/storage_boxes/actions/2",
                "action",
            ),
            (
                "hetzner.get_storage_box_subaccount",
                {"storage_box_id": 1, "subaccount_id": 3},
                "/storage_boxes/1/subaccounts/3",
                "subaccount",
            ),
            (
                "hetzner.get_storage_box_snapshot",
                {"storage_box_id": 1, "snapshot_id": 4},
                "/storage_boxes/1/snapshots/4",
                "snapshot",
            ),
            (
                "hetzner.get_storage_box_type",
                {"storage_box_type_id": 5},
                "/storage_box_types/5",
                "storage_box_type",
            ),
        ],
    )
    def test_get_one(self, cap, params, path, key):
        session = _ok({key: {"id": 1}})
        out = _adapter_with(session).execute(cap, params, _credentials())
        assert out == {key: {"id": 1}}
        assert _last_method_url(session) == ("GET", f"{STORAGE_API_BASE}{path}")

    @pytest.mark.parametrize(
        "cap,params,path,key,query",
        [
            (
                "hetzner.list_storage_box_subaccounts",
                {"storage_box_id": 1, "username": "u1-sub1"},
                "/storage_boxes/1/subaccounts",
                "subaccounts",
                {"username": "u1-sub1"},
            ),
            (
                "hetzner.list_storage_box_snapshots",
                {"storage_box_id": 1, "is_automatic": True},
                "/storage_boxes/1/snapshots",
                "snapshots",
                {"is_automatic": True},
            ),
            (
                "hetzner.list_storage_box_types",
                {"name": "bx11"},
                "/storage_box_types",
                "storage_box_types",
                {"name": "bx11"},
            ),
            (
                "hetzner.list_storage_box_actions",
                {"storage_box_id": 1, "status": "running"},
                "/storage_boxes/1/actions",
                "actions",
                {"status": "running"},
            ),
        ],
    )
    def test_lists(self, cap, params, path, key, query):
        session = _ok({key: [{"id": 1}]})
        out = _adapter_with(session).execute(cap, params, _credentials())
        assert out[key] == [{"id": 1}]
        assert _last_method_url(session) == ("GET", f"{STORAGE_API_BASE}{path}")
        assert _last_params(session) == query

    def test_list_folders(self):
        session = _ok({"folders": ["backups", "media"]})
        out = _adapter_with(session).execute(
            "hetzner.list_storage_box_folders",
            {"storage_box_id": 1, "path": "data"},
            _credentials(),
        )
        assert out == {"folders": ["backups", "media"]}
        assert _last_method_url(session) == (
            "GET",
            f"{STORAGE_API_BASE}/storage_boxes/1/folders",
        )
        assert _last_params(session) == {"path": "data"}

    def test_create(self):
        session = _ok({"storage_box": {"id": 1}, "action": {"id": 2}}, status=201)
        params = {
            "name": "backup",
            "storage_box_type": "bx11",
            "location": "fsn1",
            "password": "Sup3r$ecretPassw0rd",
            "ssh_keys": ["ssh-ed25519 AAAA"],
        }
        out = _adapter_with(session).execute(
            "hetzner.create_storage_box", params, _credentials()
        )
        assert out == {"storage_box": {"id": 1}, "action": {"id": 2}}
        assert _last_method_url(session) == (
            "POST",
            f"{STORAGE_API_BASE}/storage_boxes",
        )
        assert _last_json(session) == params

    def test_create_requires_password(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "hetzner.create_storage_box",
                {"name": "b", "storage_box_type": "bx11", "location": "fsn1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    @pytest.mark.parametrize(
        "cap,params,method,path,body",
        [
            (
                "hetzner.update_storage_box",
                {"storage_box_id": 1, "name": "b2"},
                "PUT",
                "/storage_boxes/1",
                {"name": "b2"},
            ),
            (
                "hetzner.delete_storage_box",
                {"storage_box_id": 1},
                "DELETE",
                "/storage_boxes/1",
                None,
            ),
            (
                "hetzner.update_storage_box_subaccount",
                {"storage_box_id": 1, "subaccount_id": 3, "description": "ci"},
                "PUT",
                "/storage_boxes/1/subaccounts/3",
                {"description": "ci"},
            ),
            (
                "hetzner.delete_storage_box_subaccount",
                {"storage_box_id": 1, "subaccount_id": 3},
                "DELETE",
                "/storage_boxes/1/subaccounts/3",
                None,
            ),
            (
                "hetzner.create_storage_box_snapshot",
                {"storage_box_id": 1, "description": "pre"},
                "POST",
                "/storage_boxes/1/snapshots",
                {"description": "pre"},
            ),
            (
                "hetzner.update_storage_box_snapshot",
                {"storage_box_id": 1, "snapshot_id": 4, "description": "keep"},
                "PUT",
                "/storage_boxes/1/snapshots/4",
                {"description": "keep"},
            ),
            (
                "hetzner.delete_storage_box_snapshot",
                {"storage_box_id": 1, "snapshot_id": 4},
                "DELETE",
                "/storage_boxes/1/snapshots/4",
                None,
            ),
            (
                "hetzner.create_storage_box_subaccount",
                {"storage_box_id": 1, "home_directory": "ci", "password": "pw"},
                "POST",
                "/storage_boxes/1/subaccounts",
                {"home_directory": "ci", "password": "pw"},
            ),
        ],
    )
    def test_writes(self, cap, params, method, path, body):
        session = _ok({"action": {"id": 9}})
        _adapter_with(session).execute(cap, params, _credentials())
        assert _last_method_url(session) == (method, f"{STORAGE_API_BASE}{path}")
        assert _last_json(session) == body

    @pytest.mark.parametrize(
        "cap,params,path,body",
        [
            (
                "hetzner.change_storage_box_protection",
                {"delete": True},
                "/storage_boxes/1/actions/change_protection",
                {"delete": True},
            ),
            (
                "hetzner.change_storage_box_type",
                {"storage_box_type": "bx21"},
                "/storage_boxes/1/actions/change_type",
                {"storage_box_type": "bx21"},
            ),
            (
                "hetzner.reset_storage_box_password",
                {"password": "pw"},
                "/storage_boxes/1/actions/reset_password",
                {"password": "pw"},
            ),
            (
                "hetzner.update_storage_box_access_settings",
                {"ssh_enabled": True, "zfs_enabled": False},
                "/storage_boxes/1/actions/update_access_settings",
                {"ssh_enabled": True, "zfs_enabled": False},
            ),
            (
                "hetzner.rollback_storage_box_snapshot",
                {"snapshot": "nightly"},
                "/storage_boxes/1/actions/rollback_snapshot",
                {"snapshot": "nightly"},
            ),
            (
                "hetzner.enable_storage_box_snapshot_plan",
                {"max_snapshots": 7, "minute": 0, "hour": 3, "day_of_week": None},
                "/storage_boxes/1/actions/enable_snapshot_plan",
                {"max_snapshots": 7, "minute": 0, "hour": 3},
            ),
            (
                "hetzner.disable_storage_box_snapshot_plan",
                {},
                "/storage_boxes/1/actions/disable_snapshot_plan",
                {},
            ),
            (
                "hetzner.change_storage_box_subaccount_home_directory",
                {"subaccount_id": 3, "home_directory": "new"},
                "/storage_boxes/1/subaccounts/3/actions/change_home_directory",
                {"home_directory": "new"},
            ),
            (
                "hetzner.reset_storage_box_subaccount_password",
                {"subaccount_id": 3, "password": "pw"},
                "/storage_boxes/1/subaccounts/3/actions/reset_subaccount_password",
                {"password": "pw"},
            ),
            (
                "hetzner.update_storage_box_subaccount_access_settings",
                {"subaccount_id": 3, "readonly": True},
                "/storage_boxes/1/subaccounts/3/actions/update_access_settings",
                {"readonly": True},
            ),
        ],
    )
    def test_actions(self, cap, params, path, body):
        session = _ok({"action": {"id": 9}})
        out = _adapter_with(session).execute(
            cap, {"storage_box_id": 1, **params}, _credentials()
        )
        assert out == {"action": {"id": 9}}
        assert _last_method_url(session) == ("POST", f"{STORAGE_API_BASE}{path}")
        assert _last_json(session) == body

    def test_snapshot_plan_accepts_zero_minute_but_requires_it(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "hetzner.enable_storage_box_snapshot_plan",
                {"storage_box_id": 1, "max_snapshots": 7, "hour": 3},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


# ---- verify ----------------------------------------------------------------


class TestVerify:
    def test_verify_probes_servers_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"servers": [], "meta": {}})]
        )
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out == {
            "verified": True,
            "upstream_error": "",
            "verified_capability_id": "hetzner.list_servers",
            "error_code": "",
        }
        method, url = _last_method_url(session)
        assert method == "GET"
        assert url.endswith("/servers")
        assert _last_params(session)["per_page"] == 1
        assert session.request.call_count == 1

    def test_verify_401_maps_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.verify(_credentials())
        assert out["verified"] is False
        assert out["error_code"] == INVALID_TOKEN
        assert out["verified_capability_id"] == "hetzner.list_servers"
        assert session.request.call_count == 1

    def test_probe_is_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "hetzner.list_servers"
        )
        assert not cap.get("destructive")

    def test_verify_missing_token_is_not_verified(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        out = adapter.verify({})
        assert out["verified"] is False
        assert out["error_code"] == UPSTREAM_ERROR
        session.request.assert_not_called()


# ---- capability coverage ---------------------------------------------------


def test_every_declared_capability_has_a_handler():
    """Adapter must dispatch every capability declared in capabilities.py."""
    from capabilities import CAPABILITIES

    declared = {c["capability_id"] for c in CAPABILITIES}

    session = fake_session([])
    adapter = _adapter_with(session)
    # Trigger the dispatch with a guaranteed-bad cap to surface the handler
    # map without invoking any handler.
    try:
        adapter.execute("hetzner.__probe__", {}, _credentials())
    except ExecutionError:
        pass

    # Re-run dispatch path for each declared id; expect a non-BAD_REQUEST
    # error path (missing required param or a network call).
    # The "unknown capability" message is the failure we want to rule out.
    for cap in declared:
        sess = fake_session(
            [FakeResponse(200, json_body={})] * 4  # plenty of slack for any handler
        )
        a = _adapter_with(sess)
        try:
            a.execute(cap, {}, _credentials())
        except ExecutionError as e:
            assert "unknown capability" not in (e.message or ""), (
                f"capability {cap} is declared but not dispatched"
            )
        except Exception:
            # Any other exception is fine — it proves the dispatch reached a
            # handler rather than the unknown-capability branch.
            pass


def test_ui_copy_descriptions_under_200_chars():
    from capabilities import CAPABILITIES

    for cap in CAPABILITIES:
        assert len(cap["description"]) <= 200, (
            f"{cap['capability_id']} description exceeds 200 chars"
        )


def _schema_descriptions(node):
    if isinstance(node, dict):
        if isinstance(node.get("description"), str):
            yield node["description"]
        for value in node.values():
            yield from _schema_descriptions(value)
    elif isinstance(node, list):
        for value in node:
            yield from _schema_descriptions(value)


def test_parameter_descriptions_follow_ui_copy_rules():
    from capabilities import CAPABILITIES

    for cap in CAPABILITIES:
        for text in _schema_descriptions(cap["parameter_schema"]):
            assert len(text) <= 100, f"{cap['capability_id']}: {text}"
            assert "—" not in text and "–" not in text, cap["capability_id"]


def test_capability_ids_are_unique():
    from capabilities import CAPABILITIES

    ids = [c["capability_id"] for c in CAPABILITIES]
    assert len(ids) == len(set(ids))
