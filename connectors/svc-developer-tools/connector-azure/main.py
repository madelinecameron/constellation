from constellation_connector import serve
from adapter import AzureAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=AzureAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-azure",
    tags={"provider": "azure", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
