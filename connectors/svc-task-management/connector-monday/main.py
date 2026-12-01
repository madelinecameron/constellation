"""Monday.com connector entry point."""

from constellation_connector import serve
from adapter import MondayAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=MondayAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-monday",
    tags={"provider": "monday", "version": "0.1.0", "protocol": "grpc"},
)
