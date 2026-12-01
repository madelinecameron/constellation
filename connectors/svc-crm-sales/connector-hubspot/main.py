"""HubSpot connector entry point."""

from constellation_connector import serve
from adapter import HubspotAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=HubspotAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-hubspot",
    tags={"provider": "hubspot", "version": "0.1.0", "protocol": "grpc"},
)
