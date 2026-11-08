"""Render connector entry point."""

from clawband_connector import serve

from adapter import RenderAdapter
from capabilities import CAPABILITIES

serve(
    adapter=RenderAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-render",
    tags={"provider": "render", "version": "0.1.0", "protocol": "grpc"},
)
