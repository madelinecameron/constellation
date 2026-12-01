import json
import pytest
import grpc

from constellation_connector.adapter import (
    DESTRUCTIVE_PROBE,
    NO_VERIFY_METHOD,
    probe_verify,
)
from constellation_connector.errors import (
    ExecutionError,
    INVALID_TOKEN,
)
from constellation_connector.servicer import (
    ConnectorServicer,
    _to_proto_capabilities,
    _DESTRUCTIVE_PREFIX,
)
from constellation_connector.generated.constellation.connector.v1 import connector_pb2


SAMPLE_CAPABILITIES = [
    {
        "capability_id": "test.echo",
        "provider": "test",
        "description": "Echo parameters back",
        "parameter_schema": {"type": "object"},
        "required_scopes": ["read"],
        "scope_options": [
            {
                "scope": "read",
                "label": "Read access",
                "capabilities": ["test.echo"],
                "default": True,
            },
        ],
    },
]


class FakeAdapter:
    def execute(self, capability, params, credentials):
        if capability == "test.echo":
            return {"echo": params}
        if capability == "test.fail":
            raise ExecutionError(INVALID_TOKEN, "bad token")
        if capability == "test.crash":
            raise RuntimeError("unexpected")
        return {}


class FakeContext:
    def __init__(self):
        self._code = None
        self._details = None

    def abort(self, code, details):
        self._code = code
        self._details = details
        raise grpc.RpcError()

    def set_code(self, code):
        self._code = code

    def set_details(self, details):
        self._details = details


class TestToProtoCapabilities:
    def test_converts_dicts_to_proto(self):
        protos = _to_proto_capabilities(SAMPLE_CAPABILITIES)
        assert len(protos) == 1
        cap = protos[0]
        assert cap.capability_id == "test.echo"
        assert cap.provider == "test"
        assert cap.description == "Echo parameters back"
        assert "read" in cap.required_scopes
        assert len(cap.scope_options) == 1
        assert cap.scope_options[0].scope == "read"
        assert cap.scope_options[0].default is True

    def test_empty_capabilities(self):
        protos = _to_proto_capabilities([])
        assert protos == []

    def test_minimal_capability(self):
        protos = _to_proto_capabilities(
            [
                {
                    "capability_id": "min.test",
                    "provider": "min",
                }
            ]
        )
        assert len(protos) == 1
        assert protos[0].capability_id == "min.test"


class TestConnectorServicer:
    def setup_method(self):
        self.servicer = ConnectorServicer(FakeAdapter(), SAMPLE_CAPABILITIES)
        self.ctx = FakeContext()

    def test_get_capabilities(self):
        resp = self.servicer.GetCapabilities(
            connector_pb2.GetCapabilitiesRequest(), self.ctx
        )
        assert len(resp.capabilities) == 1
        assert resp.capabilities[0].capability_id == "test.echo"

    def test_execute_success(self):
        req = connector_pb2.ExecuteRequest(
            capability="test.echo",
            parameters_json='{"key": "value"}',
            token=connector_pb2.OAuthToken(access_token="tok", token_type="Bearer"),
        )
        resp = self.servicer.Execute(req, self.ctx)
        result = json.loads(resp.result_json)
        assert result["echo"] == {"key": "value"}
        assert resp.error.code == ""

    def test_execute_missing_token(self):
        req = connector_pb2.ExecuteRequest(
            capability="test.echo",
            parameters_json="{}",
        )
        with pytest.raises(grpc.RpcError):
            self.servicer.Execute(req, self.ctx)

    def test_execute_invalid_json(self):
        req = connector_pb2.ExecuteRequest(
            capability="test.echo",
            parameters_json="not json",
            token=connector_pb2.OAuthToken(access_token="tok", token_type="Bearer"),
        )
        with pytest.raises(grpc.RpcError):
            self.servicer.Execute(req, self.ctx)

    def test_execute_adapter_error(self):
        req = connector_pb2.ExecuteRequest(
            capability="test.fail",
            parameters_json="{}",
            token=connector_pb2.OAuthToken(access_token="tok", token_type="Bearer"),
        )
        resp = self.servicer.Execute(req, self.ctx)
        assert resp.error.code == INVALID_TOKEN
        assert resp.error.message == "bad token"
        assert resp.error.retryable is False

    def test_execute_unexpected_error(self):
        req = connector_pb2.ExecuteRequest(
            capability="test.crash",
            parameters_json="{}",
            token=connector_pb2.OAuthToken(access_token="tok", token_type="Bearer"),
        )
        resp = self.servicer.Execute(req, self.ctx)
        assert resp.error.code == "UPSTREAM_ERROR"
        assert "unexpected" in resp.error.message


ZERO_PARAM_CAPABILITIES = [
    {
        "capability_id": "test.ping",
        "provider": "test",
        "parameter_schema": {"type": "object"},
    },
]


class _VerifyAdapter:
    """Adapter without its own verify()."""

    def __init__(self):
        self.calls = []

    def execute(self, capability, params, credentials):
        self.calls.append((capability, params, credentials))
        return {"ok": True}


class TestServicerVerify:
    def _servicer(self, adapter, capabilities):
        return ConnectorServicer(adapter, capabilities), FakeContext()

    def test_no_verify_method_without_adapter_verify(self):
        adapter = _VerifyAdapter()
        servicer, ctx = self._servicer(adapter, ZERO_PARAM_CAPABILITIES)
        req = connector_pb2.VerifyRequest(
            credentials={"access_token": "tok"}, provider_id="test"
        )

        resp = servicer.Verify(req, ctx)

        assert resp.verified is False
        assert resp.error_code == NO_VERIFY_METHOD
        assert resp.verified_capability_id == ""
        assert adapter.calls == []

    def test_probe_runs_through_execute(self):
        class ProbeAdapter(_VerifyAdapter):
            def verify(self, credentials):
                return probe_verify(self, "test.ping", credentials)

        adapter = ProbeAdapter()
        servicer, ctx = self._servicer(adapter, ZERO_PARAM_CAPABILITIES)
        req = connector_pb2.VerifyRequest(
            credentials={"access_token": "tok"}, provider_id="test"
        )

        resp = servicer.Verify(req, ctx)

        assert resp.verified is True
        assert resp.verified_capability_id == "test.ping"
        assert adapter.calls == [("test.ping", {}, {"access_token": "tok"})]

    def test_probe_invalid_token(self):
        class BadTokenAdapter:
            def execute(self, c, p, cr):
                raise ExecutionError(INVALID_TOKEN, "401 from upstream")

            def verify(self, credentials):
                return probe_verify(self, "test.ping", credentials)

        servicer, ctx = self._servicer(BadTokenAdapter(), ZERO_PARAM_CAPABILITIES)
        req = connector_pb2.VerifyRequest(
            credentials={"access_token": "bad"}, provider_id="test"
        )

        resp = servicer.Verify(req, ctx)

        assert resp.verified is False
        assert resp.error_code == INVALID_TOKEN
        assert "401" in resp.upstream_error

    def test_destructive_probe_is_refused(self):
        class DestructiveProbe(_VerifyAdapter):
            def verify(self, credentials):
                return probe_verify(self, "test.delete_thing", credentials)

        adapter = DestructiveProbe()
        servicer, ctx = self._servicer(adapter, DESTRUCTIVE_CAPABILITIES)
        req = connector_pb2.VerifyRequest(credentials={}, provider_id="test")

        resp = servicer.Verify(req, ctx)

        assert resp.verified is False
        assert resp.error_code == DESTRUCTIVE_PROBE
        assert adapter.calls == []

    def test_verify_uses_adapter_custom_verify_when_present(self):
        class CustomAdapter:
            def execute(self, c, p, cr):
                raise AssertionError("execute() should not be called")

            def verify(self, credentials):
                return {
                    "verified": True,
                    "upstream_error": "",
                    "verified_capability_id": "custom.auth_test",
                    "error_code": "",
                }

        servicer, ctx = self._servicer(CustomAdapter(), ZERO_PARAM_CAPABILITIES)
        req = connector_pb2.VerifyRequest(
            credentials={"token": "abc"}, provider_id="custom"
        )

        resp = servicer.Verify(req, ctx)

        assert resp.verified is True
        assert resp.verified_capability_id == "custom.auth_test"

    def test_verify_handles_bad_custom_verify(self):
        class BrokenAdapter:
            def execute(self, c, p, cr):
                pass

            def verify(self, credentials):
                raise RuntimeError("oops in verify")

        servicer, ctx = self._servicer(BrokenAdapter(), ZERO_PARAM_CAPABILITIES)
        req = connector_pb2.VerifyRequest(credentials={}, provider_id="broken")

        resp = servicer.Verify(req, ctx)

        assert resp.verified is False
        assert resp.error_code == "UPSTREAM_ERROR"
        assert "oops in verify" in resp.upstream_error


DESTRUCTIVE_CAPABILITIES = [
    {
        "capability_id": "test.delete_thing",
        "provider": "test",
        "description": "Delete a thing",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "required": ["id"],
        },
    },
    {
        "capability_id": "test.read_thing",
        "provider": "test",
        "description": "Read a thing (non-destructive)",
        "parameter_schema": {"type": "object"},
    },
]


class _DestructiveAdapter:
    def __init__(self):
        self.calls = []

    def execute(self, capability, params, credentials):
        self.calls.append((capability, params))
        return {"ok": True}


class TestDestructiveMarker:
    """Destructive capabilities are NOT runtime-gated. The marker is purely
    advisory: the destructive prefix gets prepended to the description so
    the agent (reading via MCP) sees the confirm-with-user hint inline.
    The servicer dispatches all calls regardless of any 'confirm' field —
    confirmation is the agent's responsibility, not the platform's."""

    def setup_method(self):
        self.adapter = _DestructiveAdapter()
        self.servicer = ConnectorServicer(self.adapter, DESTRUCTIVE_CAPABILITIES)
        self.ctx = FakeContext()

    def _req(self, capability, params):
        return connector_pb2.ExecuteRequest(
            capability=capability,
            parameters_json=json.dumps(params),
            token=connector_pb2.OAuthToken(access_token="tok", token_type="Bearer"),
        )

    def test_destructive_dispatches_without_confirm(self):
        resp = self.servicer.Execute(
            self._req("test.delete_thing", {"id": "x"}), self.ctx
        )
        assert resp.error.code == ""
        assert json.loads(resp.result_json) == {"ok": True}
        assert self.adapter.calls == [("test.delete_thing", {"id": "x"})]

    def test_destructive_description_prefixed(self):
        protos = {c.capability_id: c for c in self.servicer.capabilities}
        assert protos["test.delete_thing"].description.startswith(_DESTRUCTIVE_PREFIX)
        assert protos["test.delete_thing"].description.endswith("Delete a thing")

    def test_non_destructive_description_unchanged(self):
        protos = {c.capability_id: c for c in self.servicer.capabilities}
        assert protos["test.read_thing"].description == "Read a thing (non-destructive)"
        assert not protos["test.read_thing"].description.startswith(_DESTRUCTIVE_PREFIX)

    def test_prefix_is_idempotent(self):
        # If a connector author pre-pre-decorated their description (or this
        # spec gets round-tripped), don't double-stamp.
        already = [
            {
                "capability_id": "test.preprefixed",
                "provider": "test",
                "description": _DESTRUCTIVE_PREFIX + "Already prefixed",
                "destructive": True,
                "parameter_schema": {"type": "object"},
            }
        ]
        servicer = ConnectorServicer(_DestructiveAdapter(), already)
        assert servicer.capabilities[0].description == (
            _DESTRUCTIVE_PREFIX + "Already prefixed"
        )


class TestEnumFromValidation:
    def test_init_succeeds_when_x_enum_from_targets_sibling(self):
        capabilities = [
            {
                "capability_id": "vendor.list_boxes",
                "provider": "vendor",
                "parameter_schema": {"type": "object"},
            },
            {
                "capability_id": "vendor.get_box",
                "provider": "vendor",
                "parameter_schema": {
                    "type": "object",
                    "properties": {
                        "box_id": {
                            "type": "string",
                            "x-enum-from": "vendor.list_boxes",
                        },
                    },
                },
            },
        ]
        # Must not raise.
        ConnectorServicer(FakeAdapter(), capabilities)

    def test_init_raises_for_dangling_x_enum_from(self):
        capabilities = [
            {
                "capability_id": "vendor.get_box",
                "provider": "vendor",
                "parameter_schema": {
                    "type": "object",
                    "properties": {
                        "box_id": {
                            "type": "string",
                            "x-enum-from": "vendor.list_boxez",  # typo
                        },
                    },
                },
            },
        ]
        with pytest.raises(ValueError) as exc_info:
            ConnectorServicer(FakeAdapter(), capabilities)
        assert "vendor.list_boxez" in str(exc_info.value)
        assert "vendor.get_box" in str(exc_info.value)

    def test_init_detects_dangling_reference_nested_in_array(self):
        capabilities = [
            {
                "capability_id": "vendor.search",
                "provider": "vendor",
                "parameter_schema": {
                    "type": "object",
                    "properties": {
                        "filters": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "tag": {"x-enum-from": "vendor.missing"},
                                },
                            },
                        },
                    },
                },
            },
        ]
        with pytest.raises(ValueError):
            ConnectorServicer(FakeAdapter(), capabilities)


class TestEffectAndScopes:
    ROLES = [
        {
            "name": "account",
            "label": "GitHub account",
            "description": "Owner login",
            "case_insensitive": True,
        },
    ]

    def _caps(self, **extra):
        cap = {
            "capability_id": "test.op",
            "provider": "test",
            "description": "Op",
            "parameter_schema": {
                "type": "object",
                "properties": {"owner": {"type": "string", "x-scope": "account"}},
            },
        }
        cap.update(extra)
        return [cap]

    @pytest.mark.parametrize(
        "extra,want",
        [
            ({}, connector_pb2.EFFECT_UNSPECIFIED),
            ({"effect": "read"}, connector_pb2.EFFECT_READ),
            ({"effect": "write"}, connector_pb2.EFFECT_WRITE),
            ({"effect": "destructive"}, connector_pb2.EFFECT_DESTRUCTIVE),
            ({"destructive": True}, connector_pb2.EFFECT_DESTRUCTIVE),
            (
                {"destructive": True, "effect": "destructive"},
                connector_pb2.EFFECT_DESTRUCTIVE,
            ),
        ],
    )
    def test_effect(self, extra, want):
        servicer = ConnectorServicer(FakeAdapter(), self._caps(**extra), self.ROLES)
        assert servicer.capabilities[0].effect == want

    def test_effect_destructive_gets_prefix_and_probe_guard(self):
        servicer = ConnectorServicer(
            FakeAdapter(), self._caps(effect="destructive"), self.ROLES
        )
        assert servicer.capabilities[0].description.startswith(_DESTRUCTIVE_PREFIX)
        assert servicer._unsafe_probe_ids == frozenset({"test.op"})

    def test_invalid_effect_raises(self):
        with pytest.raises(ValueError, match="delete"):
            ConnectorServicer(FakeAdapter(), self._caps(effect="delete"), self.ROLES)

    def test_effect_contradicting_destructive_raises(self):
        with pytest.raises(ValueError, match="destructive"):
            ConnectorServicer(
                FakeAdapter(), self._caps(effect="read", destructive=True), self.ROLES
            )

    def test_unscoped(self):
        caps = self._caps(unscoped=True, parameter_schema={"type": "object"})
        servicer = ConnectorServicer(FakeAdapter(), caps, self.ROLES)
        assert servicer.capabilities[0].unscoped is True
        with pytest.raises(ValueError, match="unscoped must be a bool"):
            ConnectorServicer(FakeAdapter(), self._caps(unscoped=1), self.ROLES)

    def test_scope_roles_in_response(self):
        servicer = ConnectorServicer(FakeAdapter(), self._caps(), self.ROLES)
        resp = servicer.GetCapabilities(connector_pb2.GetCapabilitiesRequest(), None)
        assert len(resp.scope_roles) == 1
        role = resp.scope_roles[0]
        assert role.name == "account"
        assert role.label == "GitHub account"
        assert role.description == "Owner login"
        assert role.case_insensitive is True
        schema = json.loads(resp.capabilities[0].parameter_schema_json)
        assert schema["properties"]["owner"]["x-scope"] == "account"

    def test_undeclared_scope_role_raises(self):
        with pytest.raises(ValueError, match="account"):
            ConnectorServicer(FakeAdapter(), self._caps())

    def test_duplicate_or_unnamed_scope_role_raises(self):
        with pytest.raises(ValueError, match="more than once"):
            ConnectorServicer(FakeAdapter(), self._caps(), self.ROLES * 2)
        with pytest.raises(ValueError, match="no name"):
            ConnectorServicer(FakeAdapter(), self._caps(), [{"label": "x"}])

    @pytest.mark.parametrize(
        "extra,refused",
        [
            ({"effect": "read"}, False),
            ({"effect": "write"}, True),
            ({"effect": "destructive"}, True),
            ({}, False),
            ({"destructive": True}, True),
        ],
    )
    def test_probe_guard_refuses_all_but_read(self, extra, refused):
        servicer = ConnectorServicer(FakeAdapter(), self._caps(**extra), self.ROLES)
        assert ("test.op" in servicer._unsafe_probe_ids) is refused

    def test_write_probe_is_refused(self):
        class WriteProbe(_VerifyAdapter):
            def verify(self, credentials):
                return probe_verify(self, "test.op", credentials)

        adapter = WriteProbe()
        servicer = ConnectorServicer(adapter, self._caps(effect="write"), self.ROLES)
        resp = servicer.Verify(
            connector_pb2.VerifyRequest(credentials={}, provider_id="test"),
            FakeContext(),
        )
        assert resp.error_code == DESTRUCTIVE_PROBE
        assert adapter.calls == []

    def _with_props(self, props, **extra):
        return self._caps(
            parameter_schema={"type": "object", "properties": props}, **extra
        )

    def test_unscoped_with_x_scope_raises(self):
        with pytest.raises(ValueError, match="unscoped but has x-scope on owner"):
            ConnectorServicer(FakeAdapter(), self._caps(unscoped=True), self.ROLES)

    def test_nested_x_scope_raises(self):
        props = {
            "filter": {
                "type": "object",
                "properties": {"owner": {"type": "string", "x-scope": "account"}},
            }
        }
        with pytest.raises(ValueError, match="properties.filter.properties.owner"):
            ConnectorServicer(FakeAdapter(), self._with_props(props), self.ROLES)

    def test_x_scope_in_array_items_raises(self):
        props = {
            "owners": {
                "type": "array",
                "items": {"type": "string", "x-scope": "account"},
            }
        }
        with pytest.raises(ValueError, match="not on a top-level property"):
            ConnectorServicer(FakeAdapter(), self._with_props(props), self.ROLES)

    def test_x_scope_on_non_string_raises(self):
        props = {"owner": {"type": "integer", "x-scope": "account"}}
        with pytest.raises(ValueError, match="needs a string property"):
            ConnectorServicer(FakeAdapter(), self._with_props(props), self.ROLES)

    def test_non_string_x_scope_value_raises(self):
        props = {"owner": {"type": "string", "x-scope": ["account"]}}
        with pytest.raises(ValueError, match="must be a role name"):
            ConnectorServicer(FakeAdapter(), self._with_props(props), self.ROLES)

    def test_property_named_x_scope_is_allowed(self):
        props = {"x-scope": {"type": "string"}}
        ConnectorServicer(FakeAdapter(), self._with_props(props), self.ROLES)

    @pytest.mark.parametrize("roles", [{"name": "account"}, "account", ["account"]])
    def test_scope_roles_must_be_list_of_dicts(self, roles):
        with pytest.raises(ValueError, match="list of dicts"):
            ConnectorServicer(FakeAdapter(), self._caps(), roles)

    def test_without_annotations_is_unchanged(self):
        resp = ConnectorServicer(FakeAdapter(), SAMPLE_CAPABILITIES).GetCapabilities(
            connector_pb2.GetCapabilitiesRequest(), None
        )
        assert list(resp.scope_roles) == []
        assert resp.capabilities[0].effect == connector_pb2.EFFECT_UNSPECIFIED
        assert resp.capabilities[0].unscoped is False
