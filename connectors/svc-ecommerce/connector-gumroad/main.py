"""Gumroad connector entry point."""

from clawband_connector import serve

from adapter import GumroadAdapter
from capabilities import CAPABILITIES

serve(
    adapter=GumroadAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-gumroad",
    tags={"provider": "gumroad", "version": "0.1.0", "protocol": "grpc"},
)
