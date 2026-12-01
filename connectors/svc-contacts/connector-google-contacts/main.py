"""Google Contacts (People API) connector entry point."""

from constellation_connector import serve

from adapter import GoogleContactsAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=GoogleContactsAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-google-contacts",
    tags={"provider": "google_contacts", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
