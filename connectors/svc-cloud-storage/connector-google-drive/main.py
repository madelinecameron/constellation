"""Google Drive connector entry point."""

from clawband_connector import serve

from adapter import GoogleDriveAdapter
from capabilities import CAPABILITIES

serve(
    adapter=GoogleDriveAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-google-drive",
    tags={"provider": "google_drive", "version": "0.1.0", "protocol": "grpc"},
)
