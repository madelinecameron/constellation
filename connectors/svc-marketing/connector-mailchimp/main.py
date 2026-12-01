"""Mailchimp Marketing API connector entry point."""

from constellation_connector import serve
from adapter import MailchimpAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=MailchimpAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-mailchimp",
    tags={"provider": "mailchimp", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
