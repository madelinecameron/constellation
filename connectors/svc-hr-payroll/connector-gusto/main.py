"""Gusto connector entry point."""

from clawband_connector import serve

from adapter import GustoAdapter
from capabilities import CAPABILITIES

serve(
    adapter=GustoAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-gusto",
    tags={"provider": "gusto", "version": "0.1.0", "protocol": "grpc"},
)
