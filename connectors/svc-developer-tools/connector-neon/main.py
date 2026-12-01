"""Neon connector entry point."""

from constellation_connector import serve

from adapter import NeonAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=NeonAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-neon",
    tags={"provider": "neon", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
