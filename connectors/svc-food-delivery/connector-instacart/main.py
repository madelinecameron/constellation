"""Instacart Developer Platform connector entry point."""

from constellation_connector import serve

from adapter import InstacartAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=InstacartAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-instacart",
    scope_roles=SCOPE_ROLES,
    tags={"provider": "instacart", "version": "0.1.0", "protocol": "grpc"},
)
