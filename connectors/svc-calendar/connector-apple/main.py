"""Apple Calendar (iCloud CalDAV) connector entry point."""

from constellation_connector import serve

from adapter import AppleCalendarAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=AppleCalendarAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-apple-calendar",
    tags={"provider": "apple_calendar", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
