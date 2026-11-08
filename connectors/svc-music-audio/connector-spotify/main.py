"""Spotify connector entry point."""

from clawband_connector import serve
from adapter import SpotifyAdapter
from capabilities import CAPABILITIES

serve(
    adapter=SpotifyAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-spotify",
    tags={"provider": "spotify", "version": "0.1.0", "protocol": "grpc"},
)
