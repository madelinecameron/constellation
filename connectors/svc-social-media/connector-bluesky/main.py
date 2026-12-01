from constellation_connector import serve
from adapter import BlueskyAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=BlueskyAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-bluesky",
    tags={"provider": "bluesky", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
