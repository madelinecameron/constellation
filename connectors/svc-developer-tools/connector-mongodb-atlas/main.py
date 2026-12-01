"""MongoDB Atlas connector entry point."""

from constellation_connector import serve

from adapter import MongoDBAtlasAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=MongoDBAtlasAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-mongodb-atlas",
    tags={"provider": "mongodb_atlas", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
