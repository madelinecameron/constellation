"""Zoom connector entry point."""

from constellation_connector import serve
from adapter import ZoomAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=ZoomAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-zoom",
    tags={"provider": "zoom", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
