"""Docker Hub connector entry point."""

from constellation_connector import serve

from adapter import DockerHubAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=DockerHubAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-docker-hub",
    tags={"provider": "docker_hub", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
