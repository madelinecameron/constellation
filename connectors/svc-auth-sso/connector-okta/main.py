"""Okta connector entry point."""

from clawband_connector import serve
from adapter import OktaAdapter
from capabilities import CAPABILITIES

serve(
    adapter=OktaAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-okta",
    tags={"provider": "okta", "version": "0.1.0", "protocol": "grpc"},
)
