"""Readwise + Reader connector entry point."""

from clawband_connector import serve
from adapter import ReadwiseAdapter
from capabilities import CAPABILITIES

serve(
    adapter=ReadwiseAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-readwise",
    tags={"provider": "readwise", "version": "0.1.0", "protocol": "grpc"},
)
