from clawband_connector import serve
from adapter import DatadogAdapter
from capabilities import CAPABILITIES

serve(
    adapter=DatadogAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-datadog",
    tags={"provider": "datadog", "version": "0.1.0", "protocol": "grpc"},
)
