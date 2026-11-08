"""Octopus Energy connector entry point."""

from clawband_connector import serve
from adapter import OctopusAdapter
from capabilities import CAPABILITIES

serve(
    adapter=OctopusAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-octopus",
    tags={"provider": "octopus", "version": "0.1.0", "protocol": "grpc"},
)
