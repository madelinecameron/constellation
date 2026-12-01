"""YNAB (You Need A Budget) connector entry point."""

from constellation_connector import serve

from adapter import YNABAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=YNABAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-ynab",
    tags={"provider": "ynab", "version": "0.1.0", "protocol": "grpc"},
)
