"""Pinecone connector entry point."""

from constellation_connector import serve

from adapter import PineconeAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=PineconeAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-pinecone",
    tags={"provider": "pinecone", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
