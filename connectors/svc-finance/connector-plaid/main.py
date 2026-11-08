"""Plaid connector entry point."""

from clawband_connector import serve
from adapter import PlaidAdapter
from capabilities import CAPABILITIES

serve(
    adapter=PlaidAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-plaid",
    tags={"provider": "plaid", "version": "0.1.0", "protocol": "grpc"},
)
