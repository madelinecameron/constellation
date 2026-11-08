"""Retell AI connector entry point."""

from clawband_connector import serve
from adapter import RetellAdapter
from capabilities import CAPABILITIES

serve(
    adapter=RetellAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-retell",
    tags={"provider": "retell", "version": "0.1.0", "protocol": "grpc"},
)
