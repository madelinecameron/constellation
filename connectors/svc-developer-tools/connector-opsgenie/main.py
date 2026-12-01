from constellation_connector import serve
from adapter import OpsGenieAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=OpsGenieAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-opsgenie",
    tags={"provider": "opsgenie", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
