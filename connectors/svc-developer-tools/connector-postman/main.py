from constellation_connector import serve
from adapter import PostmanAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=PostmanAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-postman",
    tags={"provider": "postman", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
