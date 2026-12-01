"""Tesla connector entry point."""

from constellation_connector import serve

from adapter import TeslaAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=TeslaAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-tesla",
    tags={"provider": "tesla", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
