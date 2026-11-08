"""Patreon connector entry point."""

from clawband_connector import serve

from adapter import PatreonAdapter
from capabilities import CAPABILITIES

serve(
    adapter=PatreonAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-patreon",
    tags={"provider": "patreon", "version": "0.1.0", "protocol": "grpc"},
)
