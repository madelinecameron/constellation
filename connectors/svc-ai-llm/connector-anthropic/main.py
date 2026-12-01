"""Anthropic connector entry point."""

from constellation_connector import serve
from adapter import AnthropicAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=AnthropicAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-anthropic",
    tags={"provider": "anthropic", "version": "0.1.0", "protocol": "grpc"},
)
