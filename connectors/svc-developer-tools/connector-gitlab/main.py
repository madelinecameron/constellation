from clawband_connector import serve
from adapter import GitLabAdapter
from capabilities import CAPABILITIES

serve(
    adapter=GitLabAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-gitlab",
    tags={"provider": "gitlab", "version": "0.1.0", "protocol": "grpc"},
)
