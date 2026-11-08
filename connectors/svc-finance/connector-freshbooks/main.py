"""FreshBooks connector entry point."""

from clawband_connector import serve

from adapter import FreshBooksAdapter
from capabilities import CAPABILITIES

serve(
    adapter=FreshBooksAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-freshbooks",
    tags={"provider": "freshbooks", "version": "0.1.0", "protocol": "grpc"},
)
