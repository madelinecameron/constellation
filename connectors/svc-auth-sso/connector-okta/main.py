"""Okta connector entry point."""

from constellation_connector import serve
from adapter import OktaAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=OktaAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-okta",
    tags={"provider": "okta", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
