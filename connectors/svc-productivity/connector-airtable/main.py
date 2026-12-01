"""Airtable connector entry point."""

from constellation_connector import serve
from adapter import AirtableAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=AirtableAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-airtable",
    tags={"provider": "airtable", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
