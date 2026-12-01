"""Strava connector entry point."""

from constellation_connector import serve
from adapter import StravaAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=StravaAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-strava",
    tags={"provider": "strava", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
