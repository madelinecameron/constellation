"""YNAB (You Need A Budget) connector entry point."""

from clawband_connector import serve

from adapter import YNABAdapter
from capabilities import CAPABILITIES

serve(
    adapter=YNABAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-ynab",
    tags={"provider": "ynab", "version": "0.1.0", "protocol": "grpc"},
)
