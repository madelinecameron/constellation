"""Statuspage connector entry point."""

from clawband_connector import serve
from adapter import StatuspageAdapter
from capabilities import CAPABILITIES

serve(
    adapter=StatuspageAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-statuspage",
    tags={"provider": "statuspage", "version": "0.1.0", "protocol": "grpc"},
)
