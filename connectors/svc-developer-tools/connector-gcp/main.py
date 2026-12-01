from constellation_connector import serve
from adapter import GCPAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=GCPAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-gcp",
    tags={"provider": "gcp", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
