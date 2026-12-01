"""npm Registry connector entry point."""

from constellation_connector import serve

from adapter import NpmAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=NpmAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-npm",
    tags={"provider": "npm", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
