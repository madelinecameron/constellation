"""Google Drive connector entry point."""

from constellation_connector import serve

from adapter import GoogleDriveAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=GoogleDriveAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-google-drive",
    tags={"provider": "google_drive", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
