"""Trakt.tv connector entry point."""

from constellation_connector import serve

from adapter import TraktAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=TraktAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-trakt",
    tags={"provider": "trakt", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
