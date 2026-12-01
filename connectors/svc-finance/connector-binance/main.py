"""Binance connector entry point."""

from constellation_connector import serve

from adapter import BinanceAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=BinanceAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-binance",
    tags={"provider": "binance", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
