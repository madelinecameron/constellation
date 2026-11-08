"""Binance connector entry point."""

from clawband_connector import serve

from adapter import BinanceAdapter
from capabilities import CAPABILITIES

serve(
    adapter=BinanceAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-binance",
    tags={"provider": "binance", "version": "0.1.0", "protocol": "grpc"},
)
