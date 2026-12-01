"""Outlook (Microsoft Graph) connector entry point."""

from constellation_connector import serve

from adapter import OutlookAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=OutlookAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-outlook",
    tags={"provider": "outlook", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
