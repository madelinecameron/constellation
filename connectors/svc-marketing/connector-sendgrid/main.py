"""SendGrid connector entry point."""

from clawband_connector import serve
from adapter import SendGridAdapter
from capabilities import CAPABILITIES

serve(
    adapter=SendGridAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-sendgrid",
    tags={"provider": "sendgrid", "version": "0.1.0", "protocol": "grpc"},
)
