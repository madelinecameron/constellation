"""Kraken connector entry point."""

from constellation_connector import serve
from adapter import KrakenAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=KrakenAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-kraken",
    tags={"provider": "kraken", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
