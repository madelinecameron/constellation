"""Google Calendar connector entry point."""

from constellation_connector import serve

from adapter import GoogleCalendarAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=GoogleCalendarAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-google-calendar",
    tags={"provider": "google_calendar", "version": "0.2.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
