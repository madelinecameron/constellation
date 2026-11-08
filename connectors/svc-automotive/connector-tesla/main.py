"""Tesla connector entry point."""

from clawband_connector import serve

from adapter import TeslaAdapter
from capabilities import CAPABILITIES

serve(
    adapter=TeslaAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-tesla",
    tags={"provider": "tesla", "version": "0.1.0", "protocol": "grpc"},
)
