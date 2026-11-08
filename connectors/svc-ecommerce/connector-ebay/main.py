"""eBay connector entry point."""

from clawband_connector import serve

from adapter import EbayAdapter
from capabilities import CAPABILITIES

serve(
    adapter=EbayAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-ebay",
    tags={"provider": "ebay", "version": "0.1.0", "protocol": "grpc"},
)
