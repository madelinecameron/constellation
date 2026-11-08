"""HubSpot connector entry point."""

from clawband_connector import serve
from adapter import HubspotAdapter
from capabilities import CAPABILITIES

serve(
    adapter=HubspotAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-hubspot",
    tags={"provider": "hubspot", "version": "0.1.0", "protocol": "grpc"},
)
