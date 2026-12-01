"""Hetzner Cloud connector entry point."""

from constellation_connector import serve

from adapter import HetznerAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=HetznerAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-hetzner",
    tags={"provider": "hetzner", "version": "0.1.0", "protocol": "grpc"},
)
