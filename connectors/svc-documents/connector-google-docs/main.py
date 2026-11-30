"""Google Docs connector entry point."""

from clawband_connector import serve

from adapter import GoogleDocsAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=GoogleDocsAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-google-docs",
    tags={"provider": "google_docs", "version": "0.1.0", "protocol": "grpc"},
)
