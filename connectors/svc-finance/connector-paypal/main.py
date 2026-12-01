"""PayPal connector entry point."""

from clawband_connector import serve

from adapter import PayPalAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=PayPalAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-paypal",
    tags={"provider": "paypal", "version": "0.1.0", "protocol": "grpc"},
)
