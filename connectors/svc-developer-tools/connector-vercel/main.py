from clawband_connector import serve
from adapter import VercelAdapter
from capabilities import CAPABILITIES

serve(
    adapter=VercelAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-vercel",
    tags={"provider": "vercel", "version": "0.1.0", "protocol": "grpc"},
)
