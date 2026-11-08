"""Gmail (Google API) connector entry point."""

from clawband_connector import serve

from adapter import GmailAdapter
from capabilities import CAPABILITIES

serve(
    adapter=GmailAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-gmail",
    tags={"provider": "gmail", "version": "0.2.0", "protocol": "grpc"},
)
