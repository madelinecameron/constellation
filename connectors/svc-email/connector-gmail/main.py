"""Gmail (Google API) connector entry point."""

from constellation_connector import serve

from adapter import GmailAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=GmailAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-gmail",
    tags={"provider": "gmail", "version": "0.2.0", "protocol": "grpc"},
)
