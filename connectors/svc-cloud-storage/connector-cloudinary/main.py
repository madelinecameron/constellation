"""Cloudinary connector entry point."""

from constellation_connector import serve

from adapter import CloudinaryAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=CloudinaryAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-cloudinary",
    tags={"provider": "cloudinary", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
