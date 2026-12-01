"""Square connector entry point."""

from constellation_connector import serve

from adapter import SquareAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=SquareAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-square",
    tags={"provider": "square", "version": "0.1.0", "protocol": "grpc"},
)
