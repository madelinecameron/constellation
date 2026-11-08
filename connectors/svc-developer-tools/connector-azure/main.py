from clawband_connector import serve
from adapter import AzureAdapter
from capabilities import CAPABILITIES

serve(
    adapter=AzureAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-azure",
    tags={"provider": "azure", "version": "0.1.0", "protocol": "grpc"},
)
