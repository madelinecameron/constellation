"""Coinbase connector entry point."""

from constellation_connector import serve

from adapter import CoinbaseAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=CoinbaseAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-coinbase",
    tags={"provider": "coinbase", "version": "0.1.0", "protocol": "grpc"},
)
