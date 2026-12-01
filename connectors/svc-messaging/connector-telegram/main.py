"""Telegram Bot API connector entry point."""

from constellation_connector import serve

from adapter import TelegramAdapter
from annotations import SCOPE_ROLES
from capabilities import CAPABILITIES

serve(
    adapter=TelegramAdapter(),
    capabilities=CAPABILITIES,
    service_name="connector-telegram",
    tags={"provider": "telegram", "version": "0.1.0", "protocol": "grpc"},
    scope_roles=SCOPE_ROLES,
)
