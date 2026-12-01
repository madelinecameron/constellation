"""Discord connector entry point."""

from constellation_connector import serve

from adapter import DiscordAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=DiscordAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-discord",
    tags={"provider": "discord", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
