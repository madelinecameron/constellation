"""Gumroad connector entry point."""

from constellation_connector import serve

from adapter import GumroadAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=GumroadAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-gumroad",
    tags={"provider": "gumroad", "version": "0.1.0", "protocol": "grpc"},
)
