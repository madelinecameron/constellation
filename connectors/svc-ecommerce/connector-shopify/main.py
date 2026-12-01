"""Shopify connector entry point."""

from constellation_connector import serve
from adapter import ShopifyAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=ShopifyAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-shopify",
    tags={"provider": "shopify", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
