"""Splitwise connector entry point."""

from clawband_connector import serve

from adapter import SplitwiseAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=SplitwiseAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-splitwise",
    tags={"provider": "splitwise", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
