"""Wise connector entry point."""

from constellation_connector import serve

from adapter import WiseAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=WiseAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-wise",
    tags={"provider": "wise", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
