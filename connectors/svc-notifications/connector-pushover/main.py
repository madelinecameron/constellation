"""Pushover connector entry point."""

from constellation_connector import serve
from adapter import PushoverAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=PushoverAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-pushover",
    tags={"provider": "pushover", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
