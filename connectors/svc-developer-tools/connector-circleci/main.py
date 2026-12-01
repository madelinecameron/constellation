"""CircleCI connector entry point."""

from constellation_connector import serve
from adapter import CircleCIAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=CircleCIAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-circleci",
    tags={"provider": "circleci", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
