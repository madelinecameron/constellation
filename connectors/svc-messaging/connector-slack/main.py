"""Slack connector entry point."""

from clawband_connector import serve

from adapter import SlackAdapter
from capabilities import CAPABILITIES

serve(
    adapter=SlackAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-slack",
    tags={"provider": "slack", "version": "0.1.0", "protocol": "grpc"},
)
