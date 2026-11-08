"""Heroku connector entry point."""

from clawband_connector import serve

from adapter import HerokuAdapter
from capabilities import CAPABILITIES

serve(
    adapter=HerokuAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-heroku",
    tags={"provider": "heroku", "version": "0.1.0", "protocol": "grpc"},
)
