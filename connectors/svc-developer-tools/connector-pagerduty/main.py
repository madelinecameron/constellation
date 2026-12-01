from constellation_connector import serve
from adapter import PagerDutyAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=PagerDutyAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-pagerduty",
    tags={"provider": "pagerduty", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
