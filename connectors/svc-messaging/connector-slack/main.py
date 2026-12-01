"""Slack connector entry point."""

from constellation_connector import serve

from adapter import SlackAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=SlackAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-slack",
    tags={"provider": "slack", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
