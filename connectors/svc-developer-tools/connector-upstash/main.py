"""Upstash connector entry point."""

from clawband_connector import serve

from adapter import UpstashAdapter
from capabilities import CAPABILITIES

serve(
    adapter=UpstashAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-upstash",
    tags={"provider": "upstash", "version": "0.1.0", "protocol": "grpc"},
)
