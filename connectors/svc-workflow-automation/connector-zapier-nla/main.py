from constellation_connector import serve
from adapter import ZapierNLAAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=ZapierNLAAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-zapier-nla",
    scope_roles=SCOPE_ROLES,
    tags={"provider": "zapier_nla", "version": "0.1.0", "protocol": "grpc"},
)
