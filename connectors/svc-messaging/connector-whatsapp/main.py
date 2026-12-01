"""WhatsApp Cloud API connector entry point."""

from constellation_connector import serve

from adapter import WhatsAppAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=WhatsAppAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-whatsapp",
    tags={"provider": "whatsapp", "version": "0.1.0", "protocol": "grpc"},
)
