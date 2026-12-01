"""Microsoft Teams (Microsoft Graph) connector entry point."""

from constellation_connector import serve

from adapter import TeamsAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=TeamsAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-teams",
    tags={"provider": "teams", "version": "0.1.0", "protocol": "grpc"},
)
