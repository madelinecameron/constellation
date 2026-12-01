from constellation_connector import serve
from adapter import NetlifyAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=NetlifyAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-netlify",
    tags={"provider": "netlify", "version": "0.1.0", "protocol": "grpc"},
)
