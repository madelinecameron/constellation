"""Resend connector entry point."""

from clawband_connector import serve

from adapter import ResendAdapter
from capabilities import CAPABILITIES

serve(
    adapter=ResendAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-resend",
    tags={"provider": "resend", "version": "0.1.0", "protocol": "grpc"},
)
