"""Buffer Publish API connector entry point."""

from clawband_connector import serve
from adapter import BufferAdapter
from capabilities import CAPABILITIES

serve(
    adapter=BufferAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-buffer",
    tags={"provider": "buffer", "version": "0.1.0", "protocol": "grpc"},
)
