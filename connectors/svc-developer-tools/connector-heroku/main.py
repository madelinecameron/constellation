"""Heroku connector entry point."""

from constellation_connector import serve

from adapter import HerokuAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=HerokuAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-heroku",
    tags={"provider": "heroku", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
