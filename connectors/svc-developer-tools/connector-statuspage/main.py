"""Statuspage connector entry point."""

from constellation_connector import serve
from adapter import StatuspageAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=StatuspageAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-statuspage",
    tags={"provider": "statuspage", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
