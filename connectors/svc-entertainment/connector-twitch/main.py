"""Twitch connector entry point."""

from constellation_connector import serve

from adapter import TwitchAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=TwitchAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-twitch",
    tags={"provider": "twitch", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
