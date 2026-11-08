"""ClickUp connector entry point."""

from clawband_connector import serve
from adapter import ClickUpAdapter
from capabilities import CAPABILITIES

serve(
    adapter=ClickUpAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-clickup",
    tags={"provider": "clickup", "version": "0.1.0", "protocol": "grpc"},
)
