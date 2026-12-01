"""eBay connector entry point."""

from constellation_connector import serve

from adapter import EbayAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=EbayAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-ebay",
    tags={"provider": "ebay", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
