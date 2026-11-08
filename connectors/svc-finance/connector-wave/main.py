"""Wave (Accounting) connector entry point."""

from clawband_connector import serve

from adapter import WaveAdapter
from capabilities import CAPABILITIES

serve(
    adapter=WaveAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-wave",
    tags={"provider": "wave", "version": "0.1.0", "protocol": "grpc"},
)
