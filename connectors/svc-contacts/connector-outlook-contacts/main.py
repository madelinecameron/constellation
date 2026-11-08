"""Outlook Contacts (Microsoft Graph) connector entry point."""

from clawband_connector import serve

from adapter import OutlookContactsAdapter
from capabilities import CAPABILITIES

serve(
    adapter=OutlookContactsAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-outlook-contacts",
    tags={"provider": "outlook_contacts", "version": "0.1.0", "protocol": "grpc"},
)
