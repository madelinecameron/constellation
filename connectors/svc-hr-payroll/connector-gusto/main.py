"""Gusto connector entry point."""

from clawband_connector import serve

from adapter import GustoAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=GustoAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-gusto",
    tags={"provider": "gusto", "version": "0.1.0", "protocol": "grpc"},
)
