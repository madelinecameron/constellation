"""DocuSign eSignature connector entry point."""

from clawband_connector import serve
from adapter import DocuSignAdapter
from capabilities import CAPABILITIES

serve(
    adapter=DocuSignAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-docusign",
    tags={"provider": "docusign", "version": "0.1.0", "protocol": "grpc"},
)
