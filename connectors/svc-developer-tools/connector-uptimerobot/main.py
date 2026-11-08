from clawband_connector import serve
from adapter import UptimeRobotAdapter
from capabilities import CAPABILITIES

serve(
    adapter=UptimeRobotAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-uptimerobot",
    tags={"provider": "uptimerobot", "version": "0.1.0", "protocol": "grpc"},
)
