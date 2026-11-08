"""Cloudinary connector entry point."""

from clawband_connector import serve

from adapter import CloudinaryAdapter
from capabilities import CAPABILITIES

serve(
    adapter=CloudinaryAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-cloudinary",
    tags={"provider": "cloudinary", "version": "0.1.0", "protocol": "grpc"},
)
