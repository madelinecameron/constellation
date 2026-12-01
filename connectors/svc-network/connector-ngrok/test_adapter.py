"""Tests for the ngrok adapter."""

import pytest
from adapter import API_BASE, NGROK_VERSION, NgrokAdapter
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session


def _adapter_with(session) -> NgrokAdapter:
    adapter = NgrokAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"api_key": "ngrok-api-TEST"}


def _request_headers(session):
    return session.request.call_args.kwargs["headers"]


# ----------------------------------------------------------------------------
# Auth + dispatch
# ----------------------------------------------------------------------------


class TestAuth:
    def test_missing_api_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ngrok.list_tunnels", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ngrok.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_bearer_and_version_headers(self):
        session = fake_session([FakeResponse(200, json_body={"tunnels": []})])
        adapter = _adapter_with(session)
        adapter.execute("ngrok.list_tunnels", {}, _credentials())
        headers = _request_headers(session)
        assert headers["Authorization"] == "Bearer ngrok-api-TEST"
        assert headers["Ngrok-Version"] == NGROK_VERSION


# ----------------------------------------------------------------------------
# Error mapping
# ----------------------------------------------------------------------------


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"msg": "bad"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ngrok.list_tunnels", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"msg": "missing"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ngrok.get_tunnel", {"tunnel_id": "tn_x"}, _credentials())
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ngrok.list_tunnels", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


# ----------------------------------------------------------------------------
# Tunnels
# ----------------------------------------------------------------------------


class TestVerify:
    def test_verify_runs_list_tunnels_once(self):
        session = fake_session([FakeResponse(200, json_body={"tunnels": []})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "ngrok.list_tunnels"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/tunnels"
        assert call.kwargs["params"] == {"limit": 1}

    def test_verify_401_does_not_fall_back(self):
        session = fake_session([FakeResponse(401, json_body={"msg": "bad key"})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_a_safe_capability(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "ngrok.list_tunnels"
        )
        assert not cap.get("destructive")


class TestTunnels:
    def test_list_tunnels_with_pagination(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "tunnels": [{"id": "tn_1", "public_url": "https://x.ngrok"}],
                        "next_page_uri": "/tunnels?before_id=tn_1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.list_tunnels", {"limit": 25, "before_id": "tn_99"}, _credentials()
        )
        assert result["tunnels"][0]["id"] == "tn_1"
        assert result["next_page_uri"] == "/tunnels?before_id=tn_1"
        sent = session.request.call_args.kwargs["params"]
        assert sent == {"limit": 25, "before_id": "tn_99"}

    def test_list_tunnels_clamps_limit(self):
        session = fake_session([FakeResponse(200, json_body={"tunnels": []})])
        adapter = _adapter_with(session)
        adapter.execute("ngrok.list_tunnels", {"limit": 500}, _credentials())
        assert session.request.call_args.kwargs["params"]["limit"] == 100

    def test_get_tunnel(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "tn_1", "proto": "https"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.get_tunnel", {"tunnel_id": "tn_1"}, _credentials()
        )
        assert result["id"] == "tn_1"
        assert "/tunnels/tn_1" in session.request.call_args.args[1]

    def test_get_tunnel_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ngrok.get_tunnel", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_stop_tunnel_rejected_without_upstream_call(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ngrok.stop_tunnel", {"tunnel_id": "tn_1"}, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert "ngrok.stop_agent" in exc.value.message
        session.request.assert_not_called()


# ----------------------------------------------------------------------------
# Endpoints
# ----------------------------------------------------------------------------


class TestEndpoints:
    def test_list_endpoints(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "endpoints": [{"id": "ep_1", "url": "https://x"}],
                        "next_page_uri": None,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ngrok.list_endpoints", {}, _credentials())
        assert result["endpoints"][0]["id"] == "ep_1"

    def test_get_endpoint(self):
        session = fake_session([FakeResponse(200, json_body={"id": "ep_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.get_endpoint", {"endpoint_id": "ep_1"}, _credentials()
        )
        assert result["id"] == "ep_1"
        assert "/endpoints/ep_1" in session.request.call_args.args[1]


# ----------------------------------------------------------------------------
# Reserved domains
# ----------------------------------------------------------------------------


class TestReservedDomains:
    def test_create_reserved_domain(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "rd_1", "domain": "api.example.com"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.create_reserved_domain",
            {"domain": "api.example.com", "region": "us", "description": "prod"},
            _credentials(),
        )
        assert result["id"] == "rd_1"
        body = session.request.call_args.kwargs["json"]
        assert body == {
            "domain": "api.example.com",
            "region": "us",
            "description": "prod",
        }

    def test_create_reserved_domain_invalid_region(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ngrok.create_reserved_domain",
                {"domain": "x.example.com", "region": "atlantis"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_reserved_domain(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.delete_reserved_domain",
            {"domain_id": "rd_1"},
            _credentials(),
        )
        assert result == {"ok": True}
        assert session.request.call_args.args[0] == "DELETE"

    @pytest.mark.parametrize("domain_id", [".", ".."])
    def test_delete_reserved_domain_rejects_dot_segments(self, domain_id):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ngrok.delete_reserved_domain", {"domain_id": domain_id}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_delete_reserved_domain_escapes_slashes(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "ngrok.delete_reserved_domain",
            {"domain_id": "rd_1/../../api_keys/ak_1"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.endswith("/reserved_domains/rd_1%2F..%2F..%2Fapi_keys%2Fak_1")


# ----------------------------------------------------------------------------
# Reserved addresses
# ----------------------------------------------------------------------------


class TestReservedAddrs:
    def test_create_reserved_addr_minimal(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "ra_1", "addr": "1.tcp.ngrok.io:1"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ngrok.create_reserved_addr", {}, _credentials())
        assert result["id"] == "ra_1"
        assert session.request.call_args.kwargs["json"] == {}


# ----------------------------------------------------------------------------
# API keys
# ----------------------------------------------------------------------------


class TestAPIKeys:
    def test_list_api_keys_defensively_drops_token(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "keys": [
                            {"id": "ak_1", "description": "ci", "token": "LEAKED"},
                        ],
                        "next_page_uri": None,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ngrok.list_api_keys", {}, _credentials())
        assert result["keys"][0]["id"] == "ak_1"
        assert "token" not in result["keys"][0]

    def test_create_api_key_surfaces_secret(self):
        # Spec is explicit: one-time secret is returned to caller; backend
        # audit log redacts downstream. Do NOT scrub in adapter.
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "ak_1",
                        "token": "ngrok-api-ONETIME",
                        "description": "ci",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.create_api_key", {"description": "ci"}, _credentials()
        )
        assert result["token"] == "ngrok-api-ONETIME"
        body = session.request.call_args.kwargs["json"]
        assert body == {"description": "ci"}

    def test_create_api_key_requires_description(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ngrok.create_api_key", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ----------------------------------------------------------------------------
# Authtokens
# ----------------------------------------------------------------------------


class TestAuthtokens:
    def test_list_authtokens_defensively_drops_token(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "credentials": [
                            {"id": "cr_1", "description": "agent", "token": "LEAKED"},
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ngrok.list_authtokens", {}, _credentials())
        assert result["credentials"][0]["id"] == "cr_1"
        assert "token" not in result["credentials"][0]

    def test_create_authtoken_surfaces_secret(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "cr_1",
                        "token": "tunnel-secret-ONETIME",
                        "description": "agent",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.create_authtoken",
            {"description": "agent", "acl": ["bind:*.example.com"]},
            _credentials(),
        )
        assert result["token"] == "tunnel-secret-ONETIME"
        body = session.request.call_args.kwargs["json"]
        assert body == {
            "description": "agent",
            "acl": ["bind:*.example.com"],
        }

    def test_create_authtoken_acl_must_be_array(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ngrok.create_authtoken",
                {"description": "x", "acl": "not-a-list"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_authtoken(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.delete_authtoken",
            {"cred_id": "cr_1"},
            _credentials(),
        )
        assert result == {"ok": True}


# ----------------------------------------------------------------------------
# Agents
# ----------------------------------------------------------------------------


class TestAgents:
    def test_list_agents(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "tunnel_sessions": [{"id": "ts_1", "agent_version": "3.5"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ngrok.list_agents", {}, _credentials())
        assert result["tunnel_sessions"][0]["id"] == "ts_1"

    def test_restart_agent(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.restart_agent",
            {"session_id": "ts_1"},
            _credentials(),
        )
        assert result == {"ok": True}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert "/tunnel_sessions/ts_1/restart" in call.args[1]

    def test_stop_agent(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.stop_agent",
            {"session_id": "ts_1"},
            _credentials(),
        )
        assert result == {"ok": True}
        assert "/tunnel_sessions/ts_1/stop" in session.request.call_args.args[1]


# ----------------------------------------------------------------------------
# Edges
# ----------------------------------------------------------------------------


class TestEdges:
    def test_list_edges_default_https(self):
        session = fake_session(
            [FakeResponse(200, json_body={"https_edges": [{"id": "e_1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ngrok.list_edges", {}, _credentials())
        assert result["edges"][0]["id"] == "e_1"
        assert "/edges/https" in session.request.call_args.args[1]

    def test_list_edges_tcp(self):
        session = fake_session([FakeResponse(200, json_body={"tcp_edges": []})])
        adapter = _adapter_with(session)
        adapter.execute("ngrok.list_edges", {"edge_type": "tcp"}, _credentials())
        assert "/edges/tcp" in session.request.call_args.args[1]

    def test_list_edges_invalid_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ngrok.list_edges", {"edge_type": "udp"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_edge(self):
        session = fake_session([FakeResponse(200, json_body={"id": "e_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.get_edge",
            {"edge_type": "https", "edge_id": "e_1"},
            _credentials(),
        )
        assert result["id"] == "e_1"
        assert "/edges/https/e_1" in session.request.call_args.args[1]


# ----------------------------------------------------------------------------
# IP policies
# ----------------------------------------------------------------------------


class TestIPPolicies:
    def test_list_ip_policies(self):
        session = fake_session(
            [FakeResponse(200, json_body={"ip_policies": [{"id": "ipp_1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ngrok.list_ip_policies", {}, _credentials())
        assert result["ip_policies"][0]["id"] == "ipp_1"

    def test_list_ip_policy_rules_filters_client_side(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "ip_policy_rules": [
                            {"id": "ipr_1", "ip_policy": {"id": "ipp_1"}},
                            {"id": "ipr_2", "ip_policy": {"id": "ipp_2"}},
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.list_ip_policy_rules",
            {"ip_policy_id": "ipp_1"},
            _credentials(),
        )
        ids = [r["id"] for r in result["ip_policy_rules"]]
        assert ids == ["ipr_1"]

    def test_add_ip_policy_rule(self):
        session = fake_session([FakeResponse(201, json_body={"id": "ipr_1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.add_ip_policy_rule",
            {
                "ip_policy_id": "ipp_1",
                "cidr": "10.0.0.0/24",
                "action": "allow",
                "description": "office",
            },
            _credentials(),
        )
        assert result["id"] == "ipr_1"
        body = session.request.call_args.kwargs["json"]
        assert body == {
            "ip_policy_id": "ipp_1",
            "cidr": "10.0.0.0/24",
            "action": "allow",
            "description": "office",
        }

    def test_add_ip_policy_rule_invalid_action(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ngrok.add_ip_policy_rule",
                {
                    "ip_policy_id": "ipp_1",
                    "cidr": "10.0.0.0/24",
                    "action": "block",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_ip_policy_rule(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.delete_ip_policy_rule",
            {"rule_id": "ipr_1"},
            _credentials(),
        )
        assert result == {"ok": True}
        assert session.request.call_args.args[0] == "DELETE"


# ----------------------------------------------------------------------------
# Routed capabilities: method, path and body per capability
# ----------------------------------------------------------------------------

_DM = {"description": "d", "metadata": "m"}

# (capability, params, method, path, json body or None)
_ROUTE_CASES = [
    ("ngrok.get_api_key", {"key_id": "ak_1"}, "GET", "/api_keys/ak_1", None),
    ("ngrok.update_api_key", {"key_id": "ak_1", **_DM}, "PATCH", "/api_keys/ak_1", _DM),
    ("ngrok.get_authtoken", {"cred_id": "cr_1"}, "GET", "/credentials/cr_1", None),
    (
        "ngrok.update_authtoken",
        {"cred_id": "cr_1", "acl": ["bind:a.example.com"]},
        "PATCH",
        "/credentials/cr_1",
        {"acl": ["bind:a.example.com"]},
    ),
    ("ngrok.get_agent", {"session_id": "ts_1"}, "GET", "/tunnel_sessions/ts_1", None),
    (
        "ngrok.update_agent",
        {"session_id": "ts_1"},
        "POST",
        "/tunnel_sessions/ts_1/update",
        {},
    ),
    (
        "ngrok.create_endpoint",
        {
            "url": "https://api.example.com",
            "traffic_policy": "on_http_request: []",
            "bindings": ["public"],
            "pooling_enabled": True,
        },
        "POST",
        "/endpoints",
        {
            "type": "cloud",
            "url": "https://api.example.com",
            "traffic_policy": "on_http_request: []",
            "bindings": ["public"],
            "pooling_enabled": True,
        },
    ),
    (
        "ngrok.update_endpoint",
        {"endpoint_id": "ep_1", "traffic_policy": "{}"},
        "PATCH",
        "/endpoints/ep_1",
        {"traffic_policy": "{}"},
    ),
    (
        "ngrok.delete_endpoint",
        {"endpoint_id": "ep_1"},
        "DELETE",
        "/endpoints/ep_1",
        None,
    ),
    (
        "ngrok.get_reserved_domain",
        {"domain_id": "rd_1"},
        "GET",
        "/reserved_domains/rd_1",
        None,
    ),
    (
        "ngrok.update_reserved_domain",
        {
            "domain_id": "rd_1",
            "certificate_id": "cert_1",
            "resolves_to": [{"value": "eu"}],
        },
        "PATCH",
        "/reserved_domains/rd_1",
        {"certificate_id": "cert_1", "resolves_to": [{"value": "eu"}]},
    ),
    (
        "ngrok.delete_reserved_domain_certificate",
        {"domain_id": "rd_1"},
        "DELETE",
        "/reserved_domains/rd_1/certificate",
        None,
    ),
    (
        "ngrok.delete_reserved_domain_certificate_management_policy",
        {"domain_id": "rd_1"},
        "DELETE",
        "/reserved_domains/rd_1/certificate_management_policy",
        None,
    ),
    (
        "ngrok.get_reserved_addr",
        {"addr_id": "ra_1"},
        "GET",
        "/reserved_addrs/ra_1",
        None,
    ),
    (
        "ngrok.update_reserved_addr",
        {"addr_id": "ra_1", "description": "d"},
        "PATCH",
        "/reserved_addrs/ra_1",
        {"description": "d"},
    ),
    ("ngrok.create_ip_policy", dict(_DM), "POST", "/ip_policies", _DM),
    (
        "ngrok.get_ip_policy",
        {"ip_policy_id": "ipp_1"},
        "GET",
        "/ip_policies/ipp_1",
        None,
    ),
    (
        "ngrok.update_ip_policy",
        {"ip_policy_id": "ipp_1", "description": "d"},
        "PATCH",
        "/ip_policies/ipp_1",
        {"description": "d"},
    ),
    (
        "ngrok.delete_ip_policy",
        {"ip_policy_id": "ipp_1"},
        "DELETE",
        "/ip_policies/ipp_1",
        None,
    ),
    (
        "ngrok.get_ip_policy_rule",
        {"rule_id": "ipr_1"},
        "GET",
        "/ip_policy_rules/ipr_1",
        None,
    ),
    (
        "ngrok.update_ip_policy_rule",
        {"rule_id": "ipr_1", "cidr": "10.0.0.0/8"},
        "PATCH",
        "/ip_policy_rules/ipr_1",
        {"cidr": "10.0.0.0/8"},
    ),
    (
        "ngrok.create_ip_restriction",
        {"type": "api", "ip_policy_ids": ["ipp_1"], "enforced": True},
        "POST",
        "/ip_restrictions",
        {"type": "api", "ip_policy_ids": ["ipp_1"], "enforced": True},
    ),
    (
        "ngrok.get_ip_restriction",
        {"ip_restriction_id": "ipx_1"},
        "GET",
        "/ip_restrictions/ipx_1",
        None,
    ),
    (
        "ngrok.update_ip_restriction",
        {"ip_restriction_id": "ipx_1", "enforced": False},
        "PATCH",
        "/ip_restrictions/ipx_1",
        {"enforced": False},
    ),
    (
        "ngrok.delete_ip_restriction",
        {"ip_restriction_id": "ipx_1"},
        "DELETE",
        "/ip_restrictions/ipx_1",
        None,
    ),
    (
        "ngrok.create_agent_ingress",
        {
            "domain": "connect.example.com",
            "certificate_management_policy": {"authority": "letsencrypt"},
        },
        "POST",
        "/agent_ingresses",
        {
            "domain": "connect.example.com",
            "certificate_management_policy": {"authority": "letsencrypt"},
        },
    ),
    (
        "ngrok.get_agent_ingress",
        {"ingress_id": "agin_1"},
        "GET",
        "/agent_ingresses/agin_1",
        None,
    ),
    (
        "ngrok.update_agent_ingress",
        {"ingress_id": "agin_1", "metadata": "m"},
        "PATCH",
        "/agent_ingresses/agin_1",
        {"metadata": "m"},
    ),
    (
        "ngrok.delete_agent_ingress",
        {"ingress_id": "agin_1"},
        "DELETE",
        "/agent_ingresses/agin_1",
        None,
    ),
    (
        "ngrok.create_tls_certificate",
        {"certificate_pem": "CERT", "private_key_pem": "KEY"},
        "POST",
        "/tls_certificates",
        {"certificate_pem": "CERT", "private_key_pem": "KEY"},
    ),
    (
        "ngrok.get_tls_certificate",
        {"tls_certificate_id": "cert_1"},
        "GET",
        "/tls_certificates/cert_1",
        None,
    ),
    (
        "ngrok.update_tls_certificate",
        {"tls_certificate_id": "cert_1", "description": "d"},
        "PATCH",
        "/tls_certificates/cert_1",
        {"description": "d"},
    ),
    (
        "ngrok.delete_tls_certificate",
        {"tls_certificate_id": "cert_1"},
        "DELETE",
        "/tls_certificates/cert_1",
        None,
    ),
    (
        "ngrok.create_certificate_authority",
        {"ca_pem": "CA"},
        "POST",
        "/certificate_authorities",
        {"ca_pem": "CA"},
    ),
    (
        "ngrok.get_certificate_authority",
        {"ca_id": "ca_1"},
        "GET",
        "/certificate_authorities/ca_1",
        None,
    ),
    (
        "ngrok.update_certificate_authority",
        {"ca_id": "ca_1", "metadata": "m"},
        "PATCH",
        "/certificate_authorities/ca_1",
        {"metadata": "m"},
    ),
    (
        "ngrok.delete_certificate_authority",
        {"ca_id": "ca_1"},
        "DELETE",
        "/certificate_authorities/ca_1",
        None,
    ),
    (
        "ngrok.create_ssh_certificate_authority",
        {"private_key_type": "rsa", "key_size": 4096},
        "POST",
        "/ssh_certificate_authorities",
        {"private_key_type": "rsa", "key_size": 4096},
    ),
    (
        "ngrok.get_ssh_certificate_authority",
        {"ssh_ca_id": "sshca_1"},
        "GET",
        "/ssh_certificate_authorities/sshca_1",
        None,
    ),
    (
        "ngrok.update_ssh_certificate_authority",
        {"ssh_ca_id": "sshca_1", "description": "d"},
        "PATCH",
        "/ssh_certificate_authorities/sshca_1",
        {"description": "d"},
    ),
    (
        "ngrok.delete_ssh_certificate_authority",
        {"ssh_ca_id": "sshca_1"},
        "DELETE",
        "/ssh_certificate_authorities/sshca_1",
        None,
    ),
    (
        "ngrok.create_ssh_credential",
        {"public_key": "ssh-ed25519 AAAA", "acl": ["bind:x.example.com"]},
        "POST",
        "/ssh_credentials",
        {"public_key": "ssh-ed25519 AAAA", "acl": ["bind:x.example.com"]},
    ),
    (
        "ngrok.get_ssh_credential",
        {"ssh_credential_id": "sshcr_1"},
        "GET",
        "/ssh_credentials/sshcr_1",
        None,
    ),
    (
        "ngrok.update_ssh_credential",
        {"ssh_credential_id": "sshcr_1", "acl": []},
        "PATCH",
        "/ssh_credentials/sshcr_1",
        {"acl": []},
    ),
    (
        "ngrok.delete_ssh_credential",
        {"ssh_credential_id": "sshcr_1"},
        "DELETE",
        "/ssh_credentials/sshcr_1",
        None,
    ),
    (
        "ngrok.create_ssh_host_certificate",
        {
            "ssh_certificate_authority_id": "sshca_1",
            "public_key": "ssh-rsa AAAA",
            "principals": ["host.example.com"],
            "valid_until": "2027-01-01T00:00:00Z",
        },
        "POST",
        "/ssh_host_certificates",
        {
            "ssh_certificate_authority_id": "sshca_1",
            "public_key": "ssh-rsa AAAA",
            "principals": ["host.example.com"],
            "valid_until": "2027-01-01T00:00:00Z",
        },
    ),
    (
        "ngrok.get_ssh_host_certificate",
        {"ssh_host_certificate_id": "sshhc_1"},
        "GET",
        "/ssh_host_certificates/sshhc_1",
        None,
    ),
    (
        "ngrok.update_ssh_host_certificate",
        {"ssh_host_certificate_id": "sshhc_1", "description": "d"},
        "PATCH",
        "/ssh_host_certificates/sshhc_1",
        {"description": "d"},
    ),
    (
        "ngrok.delete_ssh_host_certificate",
        {"ssh_host_certificate_id": "sshhc_1"},
        "DELETE",
        "/ssh_host_certificates/sshhc_1",
        None,
    ),
    (
        "ngrok.create_ssh_user_certificate",
        {
            "ssh_certificate_authority_id": "sshca_1",
            "public_key": "ssh-rsa AAAA",
            "principals": ["alice"],
            "extensions": {"permit-pty": ""},
            "critical_options": {"force-command": "ls"},
        },
        "POST",
        "/ssh_user_certificates",
        {
            "ssh_certificate_authority_id": "sshca_1",
            "public_key": "ssh-rsa AAAA",
            "principals": ["alice"],
            "critical_options": {"force-command": "ls"},
            "extensions": {"permit-pty": ""},
        },
    ),
    (
        "ngrok.get_ssh_user_certificate",
        {"ssh_user_certificate_id": "sshuc_1"},
        "GET",
        "/ssh_user_certificates/sshuc_1",
        None,
    ),
    (
        "ngrok.update_ssh_user_certificate",
        {"ssh_user_certificate_id": "sshuc_1", "metadata": "m"},
        "PATCH",
        "/ssh_user_certificates/sshuc_1",
        {"metadata": "m"},
    ),
    (
        "ngrok.delete_ssh_user_certificate",
        {"ssh_user_certificate_id": "sshuc_1"},
        "DELETE",
        "/ssh_user_certificates/sshuc_1",
        None,
    ),
    (
        "ngrok.create_event_destination",
        {"format": "json", "target": {"datadog": {"api_key": "dd", "ddsite": "us"}}},
        "POST",
        "/event_destinations",
        {"format": "json", "target": {"datadog": {"api_key": "dd", "ddsite": "us"}}},
    ),
    (
        "ngrok.get_event_destination",
        {"event_destination_id": "ed_1"},
        "GET",
        "/event_destinations/ed_1",
        None,
    ),
    (
        "ngrok.update_event_destination",
        {"event_destination_id": "ed_1", "description": "d"},
        "PATCH",
        "/event_destinations/ed_1",
        {"description": "d"},
    ),
    (
        "ngrok.delete_event_destination",
        {"event_destination_id": "ed_1"},
        "DELETE",
        "/event_destinations/ed_1",
        None,
    ),
    (
        "ngrok.create_event_subscription",
        {
            "sources": [{"type": "http_request_complete.v0"}],
            "destination_ids": ["ed_1"],
        },
        "POST",
        "/event_subscriptions",
        {
            "sources": [{"type": "http_request_complete.v0"}],
            "destination_ids": ["ed_1"],
        },
    ),
    (
        "ngrok.get_event_subscription",
        {"subscription_id": "esb_1"},
        "GET",
        "/event_subscriptions/esb_1",
        None,
    ),
    (
        "ngrok.update_event_subscription",
        {"subscription_id": "esb_1", "destination_ids": []},
        "PATCH",
        "/event_subscriptions/esb_1",
        {"destination_ids": []},
    ),
    (
        "ngrok.delete_event_subscription",
        {"subscription_id": "esb_1"},
        "DELETE",
        "/event_subscriptions/esb_1",
        None,
    ),
    (
        "ngrok.create_event_source",
        {"subscription_id": "esb_1", "type": "ip_policy_created.v0"},
        "POST",
        "/event_subscriptions/esb_1/sources",
        {"type": "ip_policy_created.v0"},
    ),
    (
        "ngrok.get_event_source",
        {"subscription_id": "esb_1", "source_type": "ip_policy_created.v0"},
        "GET",
        "/event_subscriptions/esb_1/sources/ip_policy_created.v0",
        None,
    ),
    (
        "ngrok.delete_event_source",
        {"subscription_id": "esb_1", "source_type": "ip_policy_created.v0"},
        "DELETE",
        "/event_subscriptions/esb_1/sources/ip_policy_created.v0",
        None,
    ),
    ("ngrok.create_vault", {"name": "prod"}, "POST", "/vaults", {"name": "prod"}),
    ("ngrok.get_vault", {"vault_id": "vault_1"}, "GET", "/vaults/vault_1", None),
    (
        "ngrok.update_vault",
        {"vault_id": "vault_1", "name": "staging"},
        "PATCH",
        "/vaults/vault_1",
        {"name": "staging"},
    ),
    ("ngrok.delete_vault", {"vault_id": "vault_1"}, "DELETE", "/vaults/vault_1", None),
    (
        "ngrok.create_secret",
        {"name": "db", "value": "s3cret", "vault_id": "vault_1"},
        "POST",
        "/vault_secrets",
        {"name": "db", "value": "s3cret", "vault_id": "vault_1"},
    ),
    ("ngrok.get_secret", {"secret_id": "sec_1"}, "GET", "/vault_secrets/sec_1", None),
    (
        "ngrok.update_secret",
        {"secret_id": "sec_1", "value": "rotated"},
        "PATCH",
        "/vault_secrets/sec_1",
        {"value": "rotated"},
    ),
    (
        "ngrok.delete_secret",
        {"secret_id": "sec_1"},
        "DELETE",
        "/vault_secrets/sec_1",
        None,
    ),
    (
        "ngrok.create_service_user",
        {"name": "ci", "active": True},
        "POST",
        "/service_users",
        {"name": "ci", "active": True},
    ),
    (
        "ngrok.get_service_user",
        {"service_user_id": "svcu_1"},
        "GET",
        "/service_users/svcu_1",
        None,
    ),
    (
        "ngrok.update_service_user",
        {"service_user_id": "svcu_1", "active": False},
        "PATCH",
        "/service_users/svcu_1",
        {"active": False},
    ),
    (
        "ngrok.delete_service_user",
        {"service_user_id": "svcu_1"},
        "DELETE",
        "/service_users/svcu_1",
        None,
    ),
    ("ngrok.create_bot_user", {"name": "bot"}, "POST", "/bot_users", {"name": "bot"}),
    ("ngrok.get_bot_user", {"bot_user_id": "bot_1"}, "GET", "/bot_users/bot_1", None),
    (
        "ngrok.update_bot_user",
        {"bot_user_id": "bot_1", "name": "renamed"},
        "PATCH",
        "/bot_users/bot_1",
        {"name": "renamed"},
    ),
    (
        "ngrok.delete_bot_user",
        {"bot_user_id": "bot_1"},
        "DELETE",
        "/bot_users/bot_1",
        None,
    ),
    (
        "ngrok.get_app_session",
        {"app_session_id": "aps_1"},
        "GET",
        "/app/sessions/aps_1",
        None,
    ),
    (
        "ngrok.delete_app_session",
        {"app_session_id": "aps_1"},
        "DELETE",
        "/app/sessions/aps_1",
        None,
    ),
    ("ngrok.get_app_user", {"app_user_id": "apu_1"}, "GET", "/app/users/apu_1", None),
    (
        "ngrok.delete_app_user",
        {"app_user_id": "apu_1"},
        "DELETE",
        "/app/users/apu_1",
        None,
    ),
    (
        "ngrok.create_ai_gateway_api_key",
        {
            "endpoint_id": "ep_1",
            "provider_keys": [{"provider_id": "openai", "name": "k", "value": "sk"}],
        },
        "POST",
        "/ai_gateway_api_keys",
        {
            "endpoint_id": "ep_1",
            "provider_keys": [{"provider_id": "openai", "name": "k", "value": "sk"}],
        },
    ),
    (
        "ngrok.get_ai_gateway_api_key",
        {"ai_gateway_api_key_id": "aigk_1"},
        "GET",
        "/ai_gateway_api_keys/aigk_1",
        None,
    ),
    (
        "ngrok.update_ai_gateway_api_key",
        {"ai_gateway_api_key_id": "aigk_1", "endpoint_id": "ep_2"},
        "PATCH",
        "/ai_gateway_api_keys/aigk_1",
        {"endpoint_id": "ep_2"},
    ),
    (
        "ngrok.delete_ai_gateway_api_key",
        {"ai_gateway_api_key_id": "aigk_1"},
        "DELETE",
        "/ai_gateway_api_keys/aigk_1",
        None,
    ),
    (
        "ngrok.create_ai_gateway_provider_key",
        {"ai_gateway_api_key_id": "aigk_1", "provider_id": "anthropic", "value": "sk"},
        "POST",
        "/ai_gateway_provider_keys",
        {"ai_gateway_api_key_id": "aigk_1", "provider_id": "anthropic", "value": "sk"},
    ),
    (
        "ngrok.get_ai_gateway_provider_key",
        {"provider_key_id": "aipk_1"},
        "GET",
        "/ai_gateway_provider_keys/aipk_1",
        None,
    ),
    (
        "ngrok.update_ai_gateway_provider_key",
        {"provider_key_id": "aipk_1", "description": "d"},
        "PATCH",
        "/ai_gateway_provider_keys/aipk_1",
        {"description": "d"},
    ),
    (
        "ngrok.delete_ai_gateway_provider_key",
        {"provider_key_id": "aipk_1"},
        "DELETE",
        "/ai_gateway_provider_keys/aipk_1",
        None,
    ),
]

# (capability, params, path, list key)
_LIST_CASES = [
    ("ngrok.list_ip_restrictions", {}, "/ip_restrictions", "ip_restrictions"),
    ("ngrok.list_agent_ingresses", {}, "/agent_ingresses", "ingresses"),
    ("ngrok.list_tls_certificates", {}, "/tls_certificates", "tls_certificates"),
    (
        "ngrok.list_certificate_authorities",
        {},
        "/certificate_authorities",
        "certificate_authorities",
    ),
    (
        "ngrok.list_ssh_certificate_authorities",
        {},
        "/ssh_certificate_authorities",
        "ssh_certificate_authorities",
    ),
    ("ngrok.list_ssh_credentials", {}, "/ssh_credentials", "ssh_credentials"),
    (
        "ngrok.list_ssh_host_certificates",
        {},
        "/ssh_host_certificates",
        "ssh_host_certificates",
    ),
    (
        "ngrok.list_ssh_user_certificates",
        {},
        "/ssh_user_certificates",
        "ssh_user_certificates",
    ),
    ("ngrok.list_event_destinations", {}, "/event_destinations", "event_destinations"),
    (
        "ngrok.list_event_subscriptions",
        {},
        "/event_subscriptions",
        "event_subscriptions",
    ),
    ("ngrok.list_vaults", {}, "/vaults", "vaults"),
    (
        "ngrok.list_vault_secrets",
        {"vault_id": "vault_1"},
        "/vaults/vault_1/secrets",
        "secrets",
    ),
    ("ngrok.list_secrets", {}, "/vault_secrets", "secrets"),
    ("ngrok.list_service_users", {}, "/service_users", "service_users"),
    ("ngrok.list_bot_users", {}, "/bot_users", "bot_users"),
    ("ngrok.list_app_sessions", {}, "/app/sessions", "application_sessions"),
    ("ngrok.list_app_users", {}, "/app/users", "application_users"),
    (
        "ngrok.list_ai_gateway_api_keys",
        {},
        "/ai_gateway_api_keys",
        "ai_gateway_api_keys",
    ),
    (
        "ngrok.list_ai_gateway_provider_keys",
        {},
        "/ai_gateway_provider_keys",
        "ai_gateway_provider_keys",
    ),
]


class TestRoutedCapabilities:
    @pytest.mark.parametrize(
        "capability,params,method,path,body",
        _ROUTE_CASES,
        ids=[c[0] for c in _ROUTE_CASES],
    )
    def test_request_shape(self, capability, params, method, path, body):
        status = 204 if method == "DELETE" else 200
        response = None if method == "DELETE" else {"id": "x_1"}
        session = fake_session([FakeResponse(status, json_body=response)])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        call = session.request.call_args
        assert call.args[0] == method
        assert call.args[1] == f"{API_BASE}{path}"
        assert call.kwargs.get("json") == body
        if method == "DELETE":
            assert result == {"ok": True}
        else:
            assert result["id"] == "x_1"

    @pytest.mark.parametrize(
        "capability,params,path,key",
        _LIST_CASES,
        ids=[c[0] for c in _LIST_CASES],
    )
    def test_list_shape(self, capability, params, path, key):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={key: [{"id": "x_1"}], "next_page_uri": "/next"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            capability, {**params, "limit": 10, "before_id": "x_9"}, _credentials()
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}{path}"
        assert call.kwargs["params"] == {"limit": 10, "before_id": "x_9"}
        assert result == {key: [{"id": "x_1"}], "next_page_uri": "/next"}

    def test_list_passes_filter(self):
        session = fake_session([FakeResponse(200, json_body={"vaults": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "ngrok.list_vaults", {"filter": 'obj.name == "prod"'}, _credentials()
        )
        params = session.request.call_args.kwargs["params"]
        assert params["filter"] == 'obj.name == "prod"'

    def test_existing_list_passes_filter(self):
        session = fake_session([FakeResponse(200, json_body={"endpoints": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "ngrok.list_endpoints", {"filter": "obj.type == 'cloud'"}, _credentials()
        )
        assert session.request.call_args.kwargs["params"] == {
            "limit": 50,
            "filter": "obj.type == 'cloud'",
        }

    def test_list_provider_keys_by_api_key(self):
        session = fake_session(
            [FakeResponse(200, json_body={"ai_gateway_provider_keys": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "ngrok.list_ai_gateway_provider_keys",
            {"ai_gateway_api_key_id": "aigk_1"},
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params["ai_gateway_api_key_id"] == "aigk_1"

    def test_list_event_sources_is_not_paged(self):
        session = fake_session(
            [FakeResponse(200, json_body={"sources": [{"type": "a.v0"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.list_event_sources", {"subscription_id": "esb_1"}, _credentials()
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/event_subscriptions/esb_1/sources"
        assert call.kwargs["params"] == {}
        assert result == {"sources": [{"type": "a.v0"}]}

    def test_restart_after_update_returns_ok_on_empty_body(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.update_agent", {"session_id": "ts_1"}, _credentials()
        )
        assert result == {"ok": True}


class TestRoutedValidation:
    def test_path_param_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ngrok.get_vault", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_path_param_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        adapter.execute("ngrok.get_vault", {"vault_id": "a/../b?c"}, _credentials())
        assert session.request.call_args.args[1] == f"{API_BASE}/vaults/a%2F..%2Fb%3Fc"

    @pytest.mark.parametrize("value", [".", ".."])
    def test_dot_path_segments_rejected(self, value):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ngrok.get_vault", {"vault_id": value}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_requires_body_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ngrok.create_endpoint",
                {"url": "https://x.example.com"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_body_type_checked(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ngrok.create_ip_restriction",
                {"type": "api", "ip_policy_ids": "ipp_1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_bool_is_not_an_integer(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "ngrok.create_ssh_certificate_authority",
                {"key_size": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("ngrok.create_ip_restriction", {"type": "ssh", "ip_policy_ids": []}),
            ("ngrok.create_endpoint", {"url": "u", "traffic_policy": "", "type": "x"}),
            ("ngrok.create_ssh_certificate_authority", {"key_size": 1024}),
            ("ngrok.create_ssh_certificate_authority", {"private_key_type": "dsa"}),
        ],
    )
    def test_enum_values_checked(self, capability, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_upstream_404_maps_to_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"msg": "missing"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("ngrok.get_secret", {"secret_id": "s_1"}, _credentials())
        assert exc.value.code == NOT_FOUND


class TestAdditiveParams:
    def test_create_api_key_owner(self):
        session = fake_session([FakeResponse(201, json_body={"id": "ak_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "ngrok.create_api_key",
            {"description": "ci", "owner_id": "bot_1"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {
            "description": "ci",
            "owner_id": "bot_1",
        }

    def test_create_authtoken_owner(self):
        session = fake_session([FakeResponse(201, json_body={"id": "cr_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "ngrok.create_authtoken",
            {"description": "a", "owner_id": "svcu_1"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"]["owner_id"] == "svcu_1"

    def test_create_reserved_domain_cert_fields(self):
        session = fake_session([FakeResponse(201, json_body={"id": "rd_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "ngrok.create_reserved_domain",
            {
                "domain": "a.example.com",
                "certificate_management_policy": {"authority": "letsencrypt"},
                "resolves_to": [{"value": "global"}],
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {
            "domain": "a.example.com",
            "certificate_management_policy": {"authority": "letsencrypt"},
            "resolves_to": [{"value": "global"}],
        }

    def test_add_ip_policy_rule_metadata(self):
        session = fake_session([FakeResponse(201, json_body={"id": "ipr_1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "ngrok.add_ip_policy_rule",
            {
                "ip_policy_id": "ipp_1",
                "cidr": "1.2.3.4/32",
                "action": "allow",
                "metadata": "m",
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"]["metadata"] == "m"


class TestSecretScrubbing:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("ngrok.get_api_key", {"key_id": "ak_1"}),
            ("ngrok.update_api_key", {"key_id": "ak_1", "description": "d"}),
            ("ngrok.get_authtoken", {"cred_id": "cr_1"}),
            ("ngrok.update_authtoken", {"cred_id": "cr_1", "description": "d"}),
            ("ngrok.get_ai_gateway_api_key", {"ai_gateway_api_key_id": "k_1"}),
            (
                "ngrok.update_ai_gateway_api_key",
                {"ai_gateway_api_key_id": "k_1", "description": "d"},
            ),
        ],
    )
    def test_token_dropped_outside_create(self, capability, params):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "x_1", "token": "LEAKED"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        assert result == {"id": "x_1"}

    def test_list_ai_gateway_api_keys_drops_token(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"ai_gateway_api_keys": [{"id": "k", "token": "LEAKED"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ngrok.list_ai_gateway_api_keys", {}, _credentials())
        assert result["ai_gateway_api_keys"] == [{"id": "k"}]

    def test_create_ai_gateway_api_key_surfaces_token(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "k", "token": "ONETIME"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.create_ai_gateway_api_key", {"endpoint_id": "ep_1"}, _credentials()
        )
        assert result["token"] == "ONETIME"

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("ngrok.create_secret", {"name": "n", "value": "v"}),
            ("ngrok.get_secret", {"secret_id": "s"}),
            ("ngrok.update_secret", {"secret_id": "s", "value": "v"}),
            (
                "ngrok.create_ai_gateway_provider_key",
                {"ai_gateway_api_key_id": "k", "provider_id": "openai", "value": "v"},
            ),
            ("ngrok.get_ai_gateway_provider_key", {"provider_key_id": "p"}),
            (
                "ngrok.update_ai_gateway_provider_key",
                {"provider_key_id": "p", "description": "d"},
            ),
        ],
    )
    def test_value_never_returned(self, capability, params):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "x_1", "value": "LEAKED"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        assert result == {"id": "x_1"}

    @pytest.mark.parametrize(
        "capability,params,key",
        [
            ("ngrok.list_secrets", {}, "secrets"),
            ("ngrok.list_vault_secrets", {"vault_id": "v_1"}, "secrets"),
            ("ngrok.list_ai_gateway_provider_keys", {}, "ai_gateway_provider_keys"),
        ],
    )
    def test_list_drops_value(self, capability, params, key):
        session = fake_session(
            [FakeResponse(200, json_body={key: [{"id": "s", "value": "LEAKED"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        assert result[key] == [{"id": "s"}]

    def test_event_destination_target_credentials_dropped(self):
        destination = {
            "id": "ed_1",
            "target": {
                "kinesis": {
                    "stream_arn": "arn:stream",
                    "auth": {
                        "creds": {
                            "aws_access_key_id": "AKIA",
                            "aws_secret_access_key": "LEAKED",
                        }
                    },
                },
                "datadog": {"api_key": "LEAKED", "ddsite": "us"},
                "azure_logs_ingestion": {"client_id": "c", "client_secret": "LEAKED"},
            },
        }
        session = fake_session(
            [FakeResponse(200, json_body={"event_destinations": [destination]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("ngrok.list_event_destinations", {}, _credentials())
        target = result["event_destinations"][0]["target"]
        assert target["kinesis"]["auth"]["creds"] == {"aws_access_key_id": "AKIA"}
        assert target["kinesis"]["stream_arn"] == "arn:stream"
        assert target["datadog"] == {"ddsite": "us"}
        assert target["azure_logs_ingestion"] == {"client_id": "c"}

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("ngrok.get_event_destination", {"event_destination_id": "ed_1"}),
            (
                "ngrok.update_event_destination",
                {"event_destination_id": "ed_1", "description": "d"},
            ),
        ],
    )
    def test_single_event_destination_credentials_dropped(self, capability, params):
        destination = {
            "id": "ed_1",
            "target": {
                "cloudwatch_logs": {
                    "log_group_arn": "arn:logs",
                    "auth": {
                        "creds": {
                            "aws_access_key_id": "AKIA",
                            "aws_secret_access_key": "LEAKED",
                        }
                    },
                },
                "datadog": {"api_key": "LEAKED", "ddsite": "us"},
            },
        }
        session = fake_session([FakeResponse(200, json_body=destination)])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        assert "LEAKED" not in repr(result)
        target = result["target"]
        assert target["cloudwatch_logs"]["auth"]["creds"] == {
            "aws_access_key_id": "AKIA"
        }
        assert target["cloudwatch_logs"]["log_group_arn"] == "arn:logs"
        assert target["datadog"] == {"ddsite": "us"}

    def test_event_destination_role_auth_untouched(self):
        destination = {
            "id": "ed_1",
            "target": {"firehose": {"auth": {"role": {"role_arn": "arn:role"}}}},
        }
        session = fake_session([FakeResponse(201, json_body=destination)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "ngrok.create_event_destination",
            {"target": destination["target"]},
            _credentials(),
        )
        assert result["target"] == destination["target"]


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message

    def test_routed_writes_are_not_read(self):
        from adapter import _ROUTES
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        for cap_id, route in _ROUTES.items():
            assert (by_id[cap_id]["effect"] != "read") == (route.method != "GET")

    @pytest.mark.parametrize(
        "capability",
        ["ngrok.create_event_destination", "ngrok.update_event_destination"],
    )
    def test_event_target_kinds_declare_fields(self, capability):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == capability)
        target = cap["parameter_schema"]["properties"]["target"]
        assert target["maxProperties"] == 1
        kinds = target["properties"]
        assert set(kinds["kinesis"]["properties"]) == {"auth", "stream_arn"}
        assert set(kinds["datadog"]["properties"]) == {
            "api_key",
            "ddsite",
            "ddtags",
            "service",
        }
        assert len(kinds["azure_logs_ingestion"]["required"]) == 6
        auth = kinds["firehose"]["properties"]["auth"]["properties"]
        assert auth["role"]["required"] == ["role_arn"]
        assert set(auth["creds"]["required"]) == {
            "aws_access_key_id",
            "aws_secret_access_key",
        }

    def test_only_lists_and_gets_are_read(self):
        from capabilities import CAPABILITIES

        for cap in CAPABILITIES:
            verb = cap["capability_id"].split(".", 1)[1].split("_", 1)[0]
            is_read = verb in ("list", "get")
            assert (cap["effect"] == "read") == is_read, cap["capability_id"]
