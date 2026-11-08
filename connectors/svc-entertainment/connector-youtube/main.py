"""YouTube connector entry point."""

from clawband_connector import serve
from adapter import YouTubeAdapter
from capabilities import CAPABILITIES

serve(
    adapter=YouTubeAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-youtube",
    tags={"provider": "youtube", "version": "0.1.0", "protocol": "grpc"},
)
