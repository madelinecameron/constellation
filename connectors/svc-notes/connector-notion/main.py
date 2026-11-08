"""Notion connector entry point."""

from clawband_connector import serve
from adapter import NotionAdapter
from capabilities import CAPABILITIES

serve(
    adapter=NotionAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-notion",
    tags={"provider": "notion", "version": "0.1.0", "protocol": "grpc"},
)
