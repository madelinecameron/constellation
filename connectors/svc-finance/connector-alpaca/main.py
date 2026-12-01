"""Alpaca connector entry point."""

from constellation_connector import serve

from adapter import AlpacaAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=AlpacaAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-alpaca",
    tags={"provider": "alpaca", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
