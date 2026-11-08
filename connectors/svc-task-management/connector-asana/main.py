"""Asana connector entry point."""

from clawband_connector import serve
from adapter import AsanaAdapter
from capabilities import CAPABILITIES

serve(
    adapter=AsanaAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-asana",
    tags={"provider": "asana", "version": "0.1.0", "protocol": "grpc"},
)
