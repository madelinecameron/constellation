"""Privacy connector entry point."""

from constellation_connector import serve

from adapter import PrivacyAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=PrivacyAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-privacy",
    tags={"provider": "privacy", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
