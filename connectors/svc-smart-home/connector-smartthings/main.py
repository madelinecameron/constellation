"""Samsung SmartThings connector entry point."""

from clawband_connector import serve
from adapter import SmartThingsAdapter
from capabilities import CAPABILITIES

serve(
    adapter=SmartThingsAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-smartthings",
    tags={"provider": "smartthings", "version": "0.1.0", "protocol": "grpc"},
)
