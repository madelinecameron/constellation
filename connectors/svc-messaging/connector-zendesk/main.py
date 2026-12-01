"""Zendesk connector entry point."""

from constellation_connector import serve

from adapter import ZendeskAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=ZendeskAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-zendesk",
    tags={"provider": "zendesk", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
