from constellation_connector import serve
from adapter import AWSAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=AWSAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-aws",
    tags={"provider": "aws", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
