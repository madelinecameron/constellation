"""EasyPost connector entry point."""

from constellation_connector import serve
from adapter import EasyPostAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=EasyPostAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-easypost",
    tags={"provider": "easypost", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
