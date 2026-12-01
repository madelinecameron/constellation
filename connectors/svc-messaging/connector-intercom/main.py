"""Intercom connector entry point."""

from constellation_connector import serve

from adapter import IntercomAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=IntercomAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-intercom",
    tags={"provider": "intercom", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
