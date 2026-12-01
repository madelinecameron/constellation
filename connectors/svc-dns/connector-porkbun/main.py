"""Porkbun connector entry point."""

from adapter import PorkbunAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector import serve

serve(
    adapter=PorkbunAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-porkbun",
    tags={"provider": "porkbun", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
