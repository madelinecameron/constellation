"""Microsoft Teams (Microsoft Graph) connector entry point."""

from clawband_connector import serve

from adapter import TeamsAdapter
from capabilities import CAPABILITIES

serve(
    adapter=TeamsAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-teams",
    tags={"provider": "teams", "version": "0.1.0", "protocol": "grpc"},
)
