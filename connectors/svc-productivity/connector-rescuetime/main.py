"""RescueTime connector entry point."""

from clawband_connector import serve
from adapter import RescueTimeAdapter
from capabilities import CAPABILITIES

serve(
    adapter=RescueTimeAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-rescuetime",
    tags={"provider": "rescuetime", "version": "0.1.0", "protocol": "grpc"},
)
