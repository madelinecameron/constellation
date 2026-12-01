"""Spotify connector entry point."""

from constellation_connector import serve
from adapter import SpotifyAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=SpotifyAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-spotify",
    tags={"provider": "spotify", "version": "0.1.0", "protocol": "grpc"},
)
