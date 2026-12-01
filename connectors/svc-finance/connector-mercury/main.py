"""Mercury connector entry point."""

from constellation_connector import serve

from adapter import MercuryAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=MercuryAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-mercury",
    tags={"provider": "mercury", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
