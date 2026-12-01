"""Linear connector entry point."""

from constellation_connector import serve
from adapter import LinearAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=LinearAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-linear",
    tags={"provider": "linear", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
