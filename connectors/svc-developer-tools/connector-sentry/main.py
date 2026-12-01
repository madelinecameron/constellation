"""Sentry connector entry point."""

from constellation_connector import serve
from adapter import SentryAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=SentryAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-sentry",
    tags={"provider": "sentry", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
