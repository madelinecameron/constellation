"""Mercury connector entry point."""

from clawband_connector import serve

from adapter import MercuryAdapter
from capabilities import CAPABILITIES

serve(
    adapter=MercuryAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-mercury",
    tags={"provider": "mercury", "version": "0.1.0", "protocol": "grpc"},
)
