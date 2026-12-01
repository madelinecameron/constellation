"""Amadeus connector entry point."""

from constellation_connector import serve
from adapter import AmadeusAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=AmadeusAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-amadeus",
    tags={"provider": "amadeus", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
