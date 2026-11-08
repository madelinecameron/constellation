"""Twilio (SMS / voice) connector entry point."""

from clawband_connector import serve

from adapter import TwilioAdapter
from capabilities import CAPABILITIES

serve(
    adapter=TwilioAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-twilio",
    tags={"provider": "twilio", "version": "0.1.0", "protocol": "grpc"},
)
