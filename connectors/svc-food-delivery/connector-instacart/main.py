"""Instacart Developer Platform connector entry point."""

from clawband_connector import serve

from adapter import InstacartAdapter
from capabilities import CAPABILITIES

serve(
    adapter=InstacartAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-instacart",
    tags={"provider": "instacart", "version": "0.1.0", "protocol": "grpc"},
)
