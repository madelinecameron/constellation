from constellation_connector import serve
from adapter import MastodonAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=MastodonAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-mastodon",
    tags={"provider": "mastodon", "version": "0.1.0", "protocol": "grpc"},
)
