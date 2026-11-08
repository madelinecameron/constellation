"""Sentry connector entry point."""

from clawband_connector import serve
from adapter import SentryAdapter
from capabilities import CAPABILITIES

serve(
    adapter=SentryAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-sentry",
    tags={"provider": "sentry", "version": "0.1.0", "protocol": "grpc"},
)
