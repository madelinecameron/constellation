"""Wave (Accounting) connector entry point."""

from constellation_connector import serve

from adapter import WaveAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=WaveAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-wave",
    tags={"provider": "wave", "version": "0.1.0", "protocol": "grpc"},
)
