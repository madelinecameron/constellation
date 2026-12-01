"""Vultr connector entry point."""

from constellation_connector import serve

from adapter import VultrAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=VultrAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-vultr",
    tags={"provider": "vultr", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
