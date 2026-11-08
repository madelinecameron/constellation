"""Snyk connector entry point."""

from clawband_connector import serve
from adapter import SnykAdapter
from capabilities import CAPABILITIES

serve(
    adapter=SnykAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-snyk",
    tags={"provider": "snyk", "version": "0.1.0", "protocol": "grpc"},
)
