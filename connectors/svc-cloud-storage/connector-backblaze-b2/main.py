"""Backblaze B2 connector entry point."""

from constellation_connector import serve

from adapter import BackblazeB2Adapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=BackblazeB2Adapter(),
    capabilities=CAPABILITIES,
    service_name="connector-backblaze-b2",
    tags={"provider": "backblaze_b2", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
