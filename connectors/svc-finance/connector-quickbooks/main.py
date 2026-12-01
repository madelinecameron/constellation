"""QuickBooks Online connector entry point."""

from constellation_connector import serve

from adapter import QuickBooksAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=QuickBooksAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-quickbooks",
    tags={"provider": "quickbooks", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
