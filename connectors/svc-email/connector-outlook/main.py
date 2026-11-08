"""Outlook (Microsoft Graph) connector entry point."""

from clawband_connector import serve

from adapter import OutlookAdapter
from capabilities import CAPABILITIES

serve(
    adapter=OutlookAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-outlook",
    tags={"provider": "outlook", "version": "0.1.0", "protocol": "grpc"},
)
