"""Entry point for the Google Meet connector service."""

from constellation_connector import serve
from adapter import GoogleMeetAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=GoogleMeetAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-google-meet",
    tags={"provider": "google_meet", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
