from clawband_connector import serve
from adapter import NewRelicAdapter
from capabilities import CAPABILITIES

serve(
    adapter=NewRelicAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-newrelic",
    tags={"provider": "newrelic", "version": "0.1.0", "protocol": "grpc"},
)
