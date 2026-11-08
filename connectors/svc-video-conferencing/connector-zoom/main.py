"""Zoom connector entry point."""

from clawband_connector import serve
from adapter import ZoomAdapter
from capabilities import CAPABILITIES

serve(
    adapter=ZoomAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-zoom",
    tags={"provider": "zoom", "version": "0.1.0", "protocol": "grpc"},
)
