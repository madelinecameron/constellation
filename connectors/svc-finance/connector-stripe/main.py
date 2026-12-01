"""Stripe connector entry point."""

from constellation_connector import serve

from adapter import StripeAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=StripeAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-stripe",
    tags={"provider": "stripe", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
