"""Tailscale connector entry point."""

from constellation_connector import serve

from adapter import TailscaleAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=TailscaleAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-tailscale",
    scope_roles=SCOPE_ROLES,
    tags={"provider": "tailscale", "version": "0.1.0", "protocol": "grpc"},
)
