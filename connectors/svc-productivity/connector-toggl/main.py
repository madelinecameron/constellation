"""Toggl Track connector entry point."""

from clawband_connector import serve
from adapter import TogglAdapter
from capabilities import CAPABILITIES

serve(
    adapter=TogglAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-toggl",
    tags={"provider": "toggl", "version": "0.1.0", "protocol": "grpc"},
)
