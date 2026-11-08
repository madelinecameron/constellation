"""Home Assistant connector entry point."""

from clawband_connector import serve
from adapter import HomeAssistantAdapter
from capabilities import CAPABILITIES

serve(
    adapter=HomeAssistantAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-home-assistant",
    tags={"provider": "home_assistant", "version": "0.1.0", "protocol": "grpc"},
)
