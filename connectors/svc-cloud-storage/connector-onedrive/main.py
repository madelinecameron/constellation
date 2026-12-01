"""OneDrive (Microsoft Graph) connector entry point."""

from constellation_connector import serve

from adapter import OneDriveAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=OneDriveAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-onedrive",
    tags={"provider": "onedrive", "version": "0.1.0", "protocol": "grpc"},
)
