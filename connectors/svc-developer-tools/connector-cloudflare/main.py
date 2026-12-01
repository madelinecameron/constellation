from constellation_connector import serve
from adapter import CloudflareAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=CloudflareAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-cloudflare",
    tags={"provider": "cloudflare", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
