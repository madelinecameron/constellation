from clawband_connector import serve
from adapter import BitbucketAdapter
from capabilities import CAPABILITIES

serve(
    adapter=BitbucketAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-bitbucket",
    tags={"provider": "bitbucket", "version": "0.1.0", "protocol": "grpc"},
)
