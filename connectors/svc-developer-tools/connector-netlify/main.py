from clawband_connector import serve
from adapter import NetlifyAdapter
from capabilities import CAPABILITIES

serve(
    adapter=NetlifyAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-netlify",
    tags={"provider": "netlify", "version": "0.1.0", "protocol": "grpc"},
)
