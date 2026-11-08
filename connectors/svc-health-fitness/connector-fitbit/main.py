"""Fitbit connector entry point."""

from clawband_connector import serve
from adapter import FitbitAdapter
from capabilities import CAPABILITIES

serve(
    adapter=FitbitAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-fitbit",
    tags={"provider": "fitbit", "version": "0.1.0", "protocol": "grpc"},
)
