"""PyPI connector entry point."""

from constellation_connector import serve

from adapter import PyPIAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=PyPIAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-pypi",
    tags={"provider": "pypi", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
