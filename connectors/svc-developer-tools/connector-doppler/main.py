from clawband_connector import serve
from adapter import DopplerAdapter
from capabilities import CAPABILITIES

serve(
    adapter=DopplerAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-doppler",
    tags={"provider": "doppler", "version": "0.1.0", "protocol": "grpc"},
)
