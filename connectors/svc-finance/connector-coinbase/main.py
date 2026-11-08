"""Coinbase connector entry point."""

from clawband_connector import serve

from adapter import CoinbaseAdapter
from capabilities import CAPABILITIES

serve(
    adapter=CoinbaseAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-coinbase",
    tags={"provider": "coinbase", "version": "0.1.0", "protocol": "grpc"},
)
