"""ngrok connector entry point."""

from adapter import NgrokAdapter
from capabilities import CAPABILITIES
from clawband_connector import serve

serve(
    adapter=NgrokAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-ngrok",
    tags={"provider": "ngrok", "version": "0.2.0", "protocol": "grpc"},
)
