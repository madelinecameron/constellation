from clawband_connector import serve
from adapter import N8nAdapter
from capabilities import CAPABILITIES

serve(
    adapter=N8nAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-n8n",
    tags={"provider": "n8n", "version": "0.1.0", "protocol": "grpc"},
)
