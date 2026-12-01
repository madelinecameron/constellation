"""Render connector entry point."""

from constellation_connector import serve

from adapter import RenderAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=RenderAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-render",
    scope_roles=SCOPE_ROLES,
    tags={"provider": "render", "version": "0.1.0", "protocol": "grpc"},
)
