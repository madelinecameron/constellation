"""Philips Hue connector entry point."""

from constellation_connector import serve
from adapter import HueAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=HueAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-hue",
    tags={"provider": "hue", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
