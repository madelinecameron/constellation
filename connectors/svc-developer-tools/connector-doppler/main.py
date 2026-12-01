from constellation_connector import serve
from adapter import DopplerAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=DopplerAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-doppler",
    tags={"provider": "doppler", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
