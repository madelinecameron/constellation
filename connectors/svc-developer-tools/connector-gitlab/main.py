from constellation_connector import serve
from adapter import GitLabAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=GitLabAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-gitlab",
    tags={"provider": "gitlab", "version": "0.1.0", "protocol": "grpc"},
)
