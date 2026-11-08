"""Airtable connector entry point."""

from clawband_connector import serve
from adapter import AirtableAdapter
from capabilities import CAPABILITIES

serve(
    adapter=AirtableAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-airtable",
    tags={"provider": "airtable", "version": "0.1.0", "protocol": "grpc"},
)
