"""1Password Connect connector entry point."""

from constellation_connector import serve

from adapter import OnePasswordAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=OnePasswordAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-1password",
    tags={"provider": "1password", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
