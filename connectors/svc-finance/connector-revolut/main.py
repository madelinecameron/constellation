"""Revolut connector entry point."""

from constellation_connector import serve
from adapter import RevolutAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=RevolutAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-revolut",
    tags={"provider": "revolut", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
