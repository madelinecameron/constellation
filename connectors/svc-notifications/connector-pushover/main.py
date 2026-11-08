"""Pushover connector entry point."""

from clawband_connector import serve
from adapter import PushoverAdapter
from capabilities import CAPABILITIES

serve(
    adapter=PushoverAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-pushover",
    tags={"provider": "pushover", "version": "0.1.0", "protocol": "grpc"},
)
