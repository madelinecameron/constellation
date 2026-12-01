"""Home Assistant connector entry point."""

from constellation_connector import serve
from adapter import HomeAssistantAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=HomeAssistantAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-home-assistant",
    tags={"provider": "home_assistant", "version": "0.1.0", "protocol": "grpc"},
)
