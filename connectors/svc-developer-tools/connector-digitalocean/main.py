from constellation_connector import serve
from adapter import DigitalOceanAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=DigitalOceanAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-digitalocean",
    tags={"provider": "digitalocean", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
