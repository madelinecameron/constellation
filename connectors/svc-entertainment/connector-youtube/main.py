"""YouTube connector entry point."""

from constellation_connector import serve
from adapter import YouTubeAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=YouTubeAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-youtube",
    tags={"provider": "youtube", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
