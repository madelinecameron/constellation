"""Fastmail (JMAP) connector entry point."""

from constellation_connector import serve

from adapter import FastmailAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=FastmailAdapter(),
    capabilities=CAPABILITIES,
    scope_roles=SCOPE_ROLES,
    service_name="connector-fastmail",
    tags={"provider": "fastmail", "version": "0.1.0", "protocol": "grpc"},
)
