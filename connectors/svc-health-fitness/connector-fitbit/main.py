"""Fitbit connector entry point."""

from constellation_connector import serve
from adapter import FitbitAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=FitbitAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-fitbit",
    tags={"provider": "fitbit", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
