"""Anthropic connector entry point."""

from clawband_connector import serve
from adapter import AnthropicAdapter
from capabilities import CAPABILITIES

serve(
    adapter=AnthropicAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-anthropic",
    tags={"provider": "anthropic", "version": "0.1.0", "protocol": "grpc"},
)
