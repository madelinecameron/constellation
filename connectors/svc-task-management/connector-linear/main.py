"""Linear connector entry point."""

from clawband_connector import serve
from adapter import LinearAdapter
from capabilities import CAPABILITIES

serve(
    adapter=LinearAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-linear",
    tags={"provider": "linear", "version": "0.1.0", "protocol": "grpc"},
)
