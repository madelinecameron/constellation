"""PrintNode connector entry point."""

from clawband_connector import serve
from adapter import PrintNodeAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=PrintNodeAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-printnode",
    tags={"provider": "printnode", "version": "0.1.0", "protocol": "grpc"},
)
