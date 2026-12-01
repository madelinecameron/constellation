"""Apple Contacts (iCloud CardDAV) connector entry point."""

from constellation_connector import serve

from adapter import AppleContactsAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=AppleContactsAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-apple-contacts",
    tags={"provider": "apple_contacts", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
