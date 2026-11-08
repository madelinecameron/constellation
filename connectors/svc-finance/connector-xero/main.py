"""Xero connector entry point."""

from clawband_connector import serve

from adapter import XeroAdapter
from capabilities import CAPABILITIES

serve(
    adapter=XeroAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-xero",
    tags={"provider": "xero", "version": "0.1.0", "protocol": "grpc"},
)
