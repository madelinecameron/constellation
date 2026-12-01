"""Toggl Track connector entry point."""

from constellation_connector import serve
from adapter import TogglAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=TogglAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-toggl",
    tags={"provider": "toggl", "version": "0.1.0", "protocol": "grpc"},
)
