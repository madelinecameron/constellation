from clawband_connector import serve
from adapter import ZapierNLAAdapter
from capabilities import CAPABILITIES

serve(
    adapter=ZapierNLAAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-zapier-nla",
    tags={"provider": "zapier_nla", "version": "0.1.0", "protocol": "grpc"},
)
