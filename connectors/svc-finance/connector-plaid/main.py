"""Plaid connector entry point."""

from constellation_connector import serve
from adapter import PlaidAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=PlaidAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-plaid",
    tags={"provider": "plaid", "version": "0.1.0", "protocol": "grpc"},
)
