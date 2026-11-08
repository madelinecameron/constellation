"""Porkbun connector entry point."""

from adapter import PorkbunAdapter
from capabilities import CAPABILITIES
from clawband_connector import serve

serve(
    adapter=PorkbunAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-porkbun",
    tags={"provider": "porkbun", "version": "0.1.0", "protocol": "grpc"},
)
