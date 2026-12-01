"""ngrok connector entry point."""

from adapter import NgrokAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector import serve

serve(
    adapter=NgrokAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-ngrok",
    tags={"provider": "ngrok", "version": "0.2.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
