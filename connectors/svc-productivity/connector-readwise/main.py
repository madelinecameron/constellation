"""Readwise + Reader connector entry point."""

from constellation_connector import serve
from adapter import ReadwiseAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=ReadwiseAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-readwise",
    tags={"provider": "readwise", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
