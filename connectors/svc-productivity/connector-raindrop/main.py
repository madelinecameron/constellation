"""Raindrop.io connector entry point."""

from constellation_connector import serve
from adapter import RaindropAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=RaindropAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-raindrop",
    tags={"provider": "raindrop", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
