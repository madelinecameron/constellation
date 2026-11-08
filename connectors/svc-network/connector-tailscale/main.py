"""Tailscale connector entry point."""

from clawband_connector import serve

from adapter import TailscaleAdapter
from capabilities import CAPABILITIES

serve(
    adapter=TailscaleAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-tailscale",
    tags={"provider": "tailscale", "version": "0.1.0", "protocol": "grpc"},
)
