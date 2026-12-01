"""ClickUp connector entry point."""

from constellation_connector import serve
from adapter import ClickUpAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=ClickUpAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-clickup",
    tags={"provider": "clickup", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
