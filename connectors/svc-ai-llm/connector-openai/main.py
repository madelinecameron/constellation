"""OpenAI connector entry point."""

from constellation_connector import serve
from adapter import OpenAIAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=OpenAIAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-openai",
    tags={"provider": "openai", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
