"""UniFi connector entry point."""

from constellation_connector import serve

from adapter import UnifiAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=UnifiAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-unifi",
    scope_roles=SCOPE_ROLES,
    tags={"provider": "unifi", "version": "0.1.0", "protocol": "grpc"},
)
