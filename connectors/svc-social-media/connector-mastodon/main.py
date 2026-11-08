from clawband_connector import serve
from adapter import MastodonAdapter
from capabilities import CAPABILITIES

serve(
    adapter=MastodonAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-mastodon",
    tags={"provider": "mastodon", "version": "0.1.0", "protocol": "grpc"},
)
