"""Jira Cloud connector entry point."""

from constellation_connector import serve
from adapter import JiraAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=JiraAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-jira",
    tags={"provider": "jira", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
