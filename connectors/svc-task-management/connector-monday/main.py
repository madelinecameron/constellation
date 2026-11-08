"""Monday.com connector entry point."""

from clawband_connector import serve
from adapter import MondayAdapter
from capabilities import CAPABILITIES

serve(
    adapter=MondayAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-monday",
    tags={"provider": "monday", "version": "0.1.0", "protocol": "grpc"},
)
