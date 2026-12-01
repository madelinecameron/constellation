"""Outlook Contacts (Microsoft Graph) connector entry point."""

from constellation_connector import serve

from adapter import OutlookContactsAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=OutlookContactsAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-outlook-contacts",
    tags={"provider": "outlook_contacts", "version": "0.1.0", "protocol": "grpc"},
)
