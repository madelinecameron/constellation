from constellation_connector import serve
from adapter import GitHubAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=GitHubAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-github",
    tags={"provider": "github", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
