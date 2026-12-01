"""FreshBooks connector entry point."""

from constellation_connector import serve

from adapter import FreshBooksAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=FreshBooksAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-freshbooks",
    tags={"provider": "freshbooks", "version": "0.1.0", "protocol": "grpc"},
)
