"""Canvas LMS connector entry point."""

from clawband_connector import serve
from adapter import CanvasAdapter
from capabilities import CAPABILITIES

serve(
    adapter=CanvasAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-canvas",
    tags={"provider": "canvas", "version": "0.1.0", "protocol": "grpc"},
)
