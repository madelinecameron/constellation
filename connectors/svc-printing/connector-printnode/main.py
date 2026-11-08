"""PrintNode connector entry point."""

from clawband_connector import serve
from adapter import PrintNodeAdapter
from capabilities import CAPABILITIES

serve(
    adapter=PrintNodeAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-printnode",
    tags={"provider": "printnode", "version": "0.1.0", "protocol": "grpc"},
)
