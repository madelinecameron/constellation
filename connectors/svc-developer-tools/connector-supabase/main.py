"""Supabase connector entry point."""

from constellation_connector import serve

from adapter import SupabaseAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=SupabaseAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-supabase",
    tags={"provider": "supabase", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
