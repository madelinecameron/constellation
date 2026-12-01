"""Retell AI connector entry point."""

from constellation_connector import serve
from adapter import RetellAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=RetellAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-retell",
    tags={"provider": "retell", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
