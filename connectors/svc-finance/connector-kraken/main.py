"""Kraken connector entry point."""

from clawband_connector import serve
from adapter import KrakenAdapter
from capabilities import CAPABILITIES

serve(
    adapter=KrakenAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-kraken",
    tags={"provider": "kraken", "version": "0.1.0", "protocol": "grpc"},
)
