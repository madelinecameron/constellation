"""Trello connector entry point."""

from clawband_connector import serve
from adapter import TrelloAdapter
from capabilities import CAPABILITIES

serve(
    adapter=TrelloAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-trello",
    tags={"provider": "trello", "version": "0.1.0", "protocol": "grpc"},
)
