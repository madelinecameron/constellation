"""WhatsApp Cloud API connector entry point."""

from clawband_connector import serve

from adapter import WhatsAppAdapter
from capabilities import CAPABILITIES

serve(
    adapter=WhatsAppAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-whatsapp",
    tags={"provider": "whatsapp", "version": "0.1.0", "protocol": "grpc"},
)
