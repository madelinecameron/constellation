"""Square connector entry point."""

from clawband_connector import serve

from adapter import SquareAdapter
from capabilities import CAPABILITIES

serve(
    adapter=SquareAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-square",
    tags={"provider": "square", "version": "0.1.0", "protocol": "grpc"},
)
