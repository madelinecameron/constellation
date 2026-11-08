"""Calendly connector entry point."""

from clawband_connector import serve
from adapter import CalendlyAdapter
from capabilities import CAPABILITIES

serve(
    adapter=CalendlyAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-calendly",
    tags={"provider": "calendly", "version": "0.1.0", "protocol": "grpc"},
)
