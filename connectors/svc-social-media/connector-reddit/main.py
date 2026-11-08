"""Reddit connector entry point."""

from clawband_connector import serve

from adapter import RedditAdapter
from capabilities import CAPABILITIES

serve(
    adapter=RedditAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-reddit",
    tags={"provider": "reddit", "version": "0.1.0", "protocol": "grpc"},
)
