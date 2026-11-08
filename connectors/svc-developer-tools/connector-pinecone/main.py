"""Pinecone connector entry point."""

from clawband_connector import serve

from adapter import PineconeAdapter
from capabilities import CAPABILITIES

serve(
    adapter=PineconeAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-pinecone",
    tags={"provider": "pinecone", "version": "0.1.0", "protocol": "grpc"},
)
