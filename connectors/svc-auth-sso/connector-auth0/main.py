"""Auth0 connector entry point."""

from constellation_connector import serve
from adapter import Auth0Adapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=Auth0Adapter(),
    capabilities=CAPABILITIES,
    service_name="connector-auth0",
    tags={"provider": "auth0", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
