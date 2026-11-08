from clawband_connector import serve
from adapter import BlueskyAdapter
from capabilities import CAPABILITIES

serve(
    adapter=BlueskyAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-bluesky",
    tags={"provider": "bluesky", "version": "0.1.0", "protocol": "grpc"},
)
