import json
import grpc
from .adapter import destructive_capability_ids, no_verify_method_result
from .errors import ExecutionError
from .generated.clawband.connector.v1 import connector_pb2, connector_pb2_grpc


# Prefix added to a destructive capability's description so the agent — which
# reads descriptions through MCP — sees a stop-and-confirm hint without
# needing a separate proto field. Confirmation is the agent's job: stop,
# surface the action to the user, proceed only on explicit approval. No
# runtime gate on the servicer; an agent that ignores the hint can still
# call the capability. Trust-based.
_DESTRUCTIVE_PREFIX = "[Destructive — confirm with user before invoking] "

_EFFECTS = {
    "read": connector_pb2.EFFECT_READ,
    "write": connector_pb2.EFFECT_WRITE,
    "destructive": connector_pb2.EFFECT_DESTRUCTIVE,
}


def _effect(cap):
    """Return the proto Effect for a capability. A legacy ``"destructive":
    True`` means destructive; with neither key set the effect is unspecified.
    """
    effect = cap.get("effect")
    destructive = cap.get("destructive") is True
    if effect is None:
        return (
            connector_pb2.EFFECT_DESTRUCTIVE
            if destructive
            else connector_pb2.EFFECT_UNSPECIFIED
        )
    if effect not in _EFFECTS:
        raise ValueError(
            f"capability {cap.get('capability_id')!r}: effect {effect!r} is not "
            f"one of {sorted(_EFFECTS)}"
        )
    if destructive and effect != "destructive":
        raise ValueError(
            f"capability {cap.get('capability_id')!r}: effect {effect!r} but "
            "marked destructive"
        )
    return _EFFECTS[effect]


def _is_destructive(cap):
    return cap.get("destructive") is True or cap.get("effect") == "destructive"


def _to_proto_scope_roles(scope_roles):
    """Convert SCOPE_ROLES dicts to proto ScopeRole messages. Names must be
    present and unique."""
    protos = []
    seen = set()
    for role in scope_roles or []:
        name = role.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError(f"scope role {role!r} has no name")
        if name in seen:
            raise ValueError(f"scope role {name!r} is declared more than once")
        seen.add(name)
        protos.append(
            connector_pb2.ScopeRole(
                name=name,
                label=role.get("label", ""),
                description=role.get("description", ""),
                case_insensitive=bool(role.get("case_insensitive", False)),
            )
        )
    return protos


def _validate_scope_references(capabilities, role_names):
    """Raise ValueError if any parameter_schema node's x-scope names a role
    the connector does not declare in its scope roles."""

    def _walk(node, owner_id):
        if isinstance(node, dict):
            if "x-scope" in node and node["x-scope"] not in role_names:
                raise ValueError(
                    f"capability {owner_id!r}: x-scope references undeclared "
                    f"scope role {node['x-scope']!r}"
                )
            for value in node.values():
                _walk(value, owner_id)
        elif isinstance(node, list):
            for item in node:
                _walk(item, owner_id)

    for cap in capabilities:
        _walk(cap.get("parameter_schema", {}), cap.get("capability_id", ""))


def _validate_enum_from_references(capabilities):
    """Walk every capability's parameter_schema for x-enum-from annotations and
    verify each target capability_id exists in the same capability list.

    Raises ValueError if a reference is dangling — typo'd resolver bindings
    should be loud at startup, not silent at runtime.
    """
    known_ids = {cap.get("capability_id") for cap in capabilities}

    def _walk(node, owner_id):
        if isinstance(node, dict):
            target = node.get("x-enum-from")
            if isinstance(target, str) and target not in known_ids:
                raise ValueError(
                    f"capability {owner_id!r}: x-enum-from references unknown "
                    f"capability_id {target!r}"
                )
            for value in node.values():
                _walk(value, owner_id)
        elif isinstance(node, list):
            for item in node:
                _walk(item, owner_id)

    for cap in capabilities:
        _walk(cap.get("parameter_schema", {}), cap.get("capability_id", ""))


def _decorated_description(cap):
    """Return the description for a capability, prepending the destructive
    marker when applicable. Idempotent: if the description already starts
    with the marker (e.g. because the connector author wrote it that way),
    we don't double-up.
    """
    desc = cap.get("description", "")
    if _is_destructive(cap) and not desc.startswith(_DESTRUCTIVE_PREFIX):
        return _DESTRUCTIVE_PREFIX + desc
    return desc


def _unscoped(cap):
    unscoped = cap.get("unscoped", False)
    if not isinstance(unscoped, bool):
        raise ValueError(
            f"capability {cap.get('capability_id')!r}: unscoped must be a bool"
        )
    return unscoped


def _to_proto_capabilities(capabilities):
    """Convert plain dicts to proto CapabilityDeclaration messages."""
    protos = []
    for cap in capabilities:
        scope_options = []
        for so in cap.get("scope_options", []):
            scope_options.append(
                connector_pb2.ScopeOption(
                    scope=so["scope"],
                    label=so["label"],
                    capabilities=so.get("capabilities", []),
                    default=so.get("default", False),
                )
            )
        protos.append(
            connector_pb2.CapabilityDeclaration(
                capability_id=cap["capability_id"],
                provider=cap["provider"],
                description=_decorated_description(cap),
                parameter_schema_json=json.dumps(cap.get("parameter_schema", {})),
                required_scopes=cap.get("required_scopes", []),
                scope_options=scope_options,
                effect=_effect(cap),
                unscoped=_unscoped(cap),
            )
        )
    return protos


class ConnectorServicer(connector_pb2_grpc.ConnectorServiceServicer):
    """Serves a connector's capabilities over gRPC.

    ``scope_roles`` is the connector's SCOPE_ROLES: dicts with ``name``,
    ``label``, ``description`` and ``case_insensitive``. Every ``x-scope`` in
    a parameter schema must name one of them.
    """

    def __init__(self, adapter, capabilities, scope_roles=None):
        self.adapter = adapter
        self._capability_dicts = list(capabilities)
        self._destructive_ids = frozenset(
            c["capability_id"] for c in self._capability_dicts if _is_destructive(c)
        )
        _validate_enum_from_references(self._capability_dicts)
        self.scope_roles = _to_proto_scope_roles(scope_roles)
        _validate_scope_references(
            self._capability_dicts, {r.name for r in self.scope_roles}
        )
        self.capabilities = _to_proto_capabilities(capabilities)

    def GetCapabilities(self, request, context):
        return connector_pb2.GetCapabilitiesResponse(
            capabilities=self.capabilities, scope_roles=self.scope_roles
        )

    def Verify(self, request, context):
        credentials = dict(request.credentials)
        verify = getattr(self.adapter, "verify", None)
        if not callable(verify):
            result = no_verify_method_result()
        else:
            guard = destructive_capability_ids.set(self._destructive_ids)
            try:
                result = verify(credentials)
            except Exception as e:  # noqa: BLE001 — defensive against adapter bugs
                result = {
                    "verified": False,
                    "upstream_error": str(e),
                    "verified_capability_id": "",
                    "error_code": "UPSTREAM_ERROR",
                }
            finally:
                destructive_capability_ids.reset(guard)

        return connector_pb2.VerifyResponse(
            verified=bool(result.get("verified", False)),
            upstream_error=result.get("upstream_error", "") or "",
            verified_capability_id=result.get("verified_capability_id", "") or "",
            error_code=result.get("error_code", "") or "",
        )

    def Execute(self, request, context):
        # The backend populates request.token for OAuth flows and
        # request.credentials (map) for api-key / connect-server flows.
        # Either is sufficient; both can be present (we merge). Refuse only
        # when both are empty.
        has_token = bool(request.token and request.token.access_token)
        cred_map = dict(request.credentials) if request.credentials else {}
        if not has_token and not cred_map:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "missing credentials: neither OAuthToken.access_token nor "
                "credentials map were provided",
            )

        try:
            params = json.loads(request.parameters_json)
        except json.JSONDecodeError as e:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, f"invalid parameters: {e}")

        # Merge: OAuth fields take precedence when both are set, so adapters
        # written for OAuth keep working unchanged. API-key adapters read
        # whatever provider-specific keys the backend stored.
        credentials = dict(cred_map)
        if has_token:
            credentials["access_token"] = request.token.access_token
            credentials["token_type"] = request.token.token_type

        try:
            result = self.adapter.execute(request.capability, params, credentials)
            return connector_pb2.ExecuteResponse(result_json=json.dumps(result))
        except ExecutionError as e:
            return connector_pb2.ExecuteResponse(
                error=connector_pb2.ExecuteError(
                    code=e.code,
                    message=e.message,
                    retryable=e.retryable,
                )
            )
        except Exception as e:
            return connector_pb2.ExecuteResponse(
                error=connector_pb2.ExecuteError(
                    code="UPSTREAM_ERROR",
                    message=str(e),
                    retryable=False,
                )
            )
