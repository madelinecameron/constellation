from constellation_connector import serve
from adapter import LastPassAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=LastPassAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-lastpass",
    tags={"provider": "lastpass", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
