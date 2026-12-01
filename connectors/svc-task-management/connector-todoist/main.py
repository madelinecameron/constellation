"""Todoist connector entry point."""

from constellation_connector import serve
from adapter import TodoistAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=TodoistAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-todoist",
    tags={"provider": "todoist", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
