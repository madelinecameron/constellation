"""Outlook Calendar (Microsoft Graph) connector entry point."""

from constellation_connector import serve

from adapter import OutlookCalendarAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=OutlookCalendarAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-outlook-calendar",
    tags={"provider": "outlook_calendar", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
