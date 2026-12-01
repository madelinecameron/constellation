"""Dropbox connector entry point."""

from constellation_connector import serve

from adapter import DropboxAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=DropboxAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-dropbox",
    tags={"provider": "dropbox", "version": "0.1.0", "protocol": "grpc"},
)
