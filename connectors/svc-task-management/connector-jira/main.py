"""Jira Cloud connector entry point."""

from clawband_connector import serve
from adapter import JiraAdapter
from capabilities import CAPABILITIES

serve(
    adapter=JiraAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-jira",
    tags={"provider": "jira", "version": "0.1.0", "protocol": "grpc"},
)
