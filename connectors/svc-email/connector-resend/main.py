"""Resend connector entry point."""

from constellation_connector import serve

from adapter import ResendAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=ResendAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-resend",
    tags={"provider": "resend", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
