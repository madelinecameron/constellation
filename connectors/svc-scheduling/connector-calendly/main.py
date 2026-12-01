"""Calendly connector entry point."""

from constellation_connector import serve
from adapter import CalendlyAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=CalendlyAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-calendly",
    tags={"provider": "calendly", "version": "0.1.0", "protocol": "grpc"},
)
