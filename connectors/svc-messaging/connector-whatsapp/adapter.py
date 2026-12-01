"""WhatsApp Cloud API (Meta Graph) provider adapter — pure business logic.

Capability map (all paths are under ``/{api_version}``):

Messages (``POST /{phone_number_id}/messages``)
    send_text, send_template, send_image, send_audio, send_video,
    send_document, send_sticker, send_location, send_contacts,
    send_reaction, send_reply_buttons, send_list, send_cta_url,
    send_location_request, send_flow, send_interactive, mark_read,
    send_typing_indicator
    send_marketing_template     -> POST /{phone_number_id}/marketing_messages

Media
    upload_media                -> POST   /{phone_number_id}/media
    upload_file_handle          -> POST   /{app_id}/uploads, POST /upload:{session}
    get_media_url               -> GET    /{media_id}
    delete_media                -> DELETE /{media_id}

Phone numbers
    list_phone_numbers          -> GET  /{waba_id}/phone_numbers
    add_phone_number            -> POST /{waba_id}/phone_numbers
    get_phone_number            -> GET  /{phone_number_id}
    set_two_step_pin, request_display_name_change,
    set_phone_webhook_override  -> POST /{phone_number_id}
    request_verification_code   -> POST /{phone_number_id}/request_code
    verify_code                 -> POST /{phone_number_id}/verify_code
    register_phone_number       -> POST /{phone_number_id}/register
    deregister_phone_number     -> POST /{phone_number_id}/deregister
    get/update_phone_settings   -> GET/POST /{phone_number_id}/settings
    get/update_conversational_automation
    get/update_business_profile -> /{phone_number_id}/whatsapp_business_profile
    get/request_official_business_account
    get/update_commerce_settings
    get/update_business_compliance_info
    get_business_encryption, set_business_public_key
    get_health_status           -> GET /{node_id}?fields=health_status
    get_call_permissions        -> GET /{phone_number_id}/call_permissions

Block users, QR codes, templates, template groups, WABA, product catalogs,
schedules, welcome message sequences, payments, analytics, flows and groups
follow the same Graph node/edge layout; see each handler.

Notes:
    - Uses Meta Graph API ``v20.0`` by default (configurable via
      ``credentials.api_version`` or ``params.api_version``).
    - Auth: Bearer access_token (long-lived system-user token recommended).
    - ``credentials.phone_number_id`` is the WhatsApp Business phone-number
      object ID (not the phone number itself); supplied by Meta after setup.
    - ``credentials.waba_id`` is the WhatsApp Business Account ID used by
      WABA-level capabilities when ``params.waba_id`` is not given.
"""

import base64
import json
import re
from typing import Any

import requests
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NETWORK_ERROR,
    RATE_LIMITED,
    ExecutionError,
    HTTPClient,
    UPSTREAM_ERROR,
    scrub,
)

API_HOST = "https://graph.facebook.com"
DEFAULT_API_VERSION = "v20.0"

_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_.:=-]+$")
_VERSION_RE = re.compile(r"^v\d+(\.\d+)?$")
_UPLOAD_SESSION_RE = re.compile(r"^upload:[^\s/?#\\]+(\?[^\s#\\]*)?$")
_INT_RE = re.compile(r"^[+-]?\d+$")

_GROUP_PICTURE_MAX_BYTES = 5 * 1024 * 1024
_UPLOAD_HANDLE_TYPES = (
    "application/pdf",
    "image/jpeg",
    "image/jpg",
    "image/png",
    "video/mp4",
)


class WhatsAppAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_HOST, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "whatsapp.send_text": self._send_text,
            "whatsapp.send_template": self._send_template,
            "whatsapp.send_image": self._send_image,
            "whatsapp.mark_read": self._mark_read,
            "whatsapp.upload_media": self._upload_media,
            "whatsapp.get_media_url": self._get_media_url,
            "whatsapp.get_business_profile": self._get_business_profile,
            "whatsapp.list_templates": self._list_templates,
            # Messages
            "whatsapp.send_audio": self._send_audio,
            "whatsapp.send_video": self._send_video,
            "whatsapp.send_document": self._send_document,
            "whatsapp.send_sticker": self._send_sticker,
            "whatsapp.send_location": self._send_location,
            "whatsapp.send_contacts": self._send_contacts,
            "whatsapp.send_reaction": self._send_reaction,
            "whatsapp.send_reply_buttons": self._send_reply_buttons,
            "whatsapp.send_list": self._send_list,
            "whatsapp.send_cta_url": self._send_cta_url,
            "whatsapp.send_location_request": self._send_location_request,
            "whatsapp.send_flow": self._send_flow,
            "whatsapp.send_interactive": self._send_interactive,
            "whatsapp.send_typing_indicator": self._send_typing_indicator,
            "whatsapp.send_marketing_template": self._send_marketing_template,
            # Media
            "whatsapp.delete_media": self._delete_media,
            "whatsapp.upload_file_handle": self._upload_file_handle,
            # Phone numbers
            "whatsapp.list_phone_numbers": self._list_phone_numbers,
            "whatsapp.add_phone_number": self._add_phone_number,
            "whatsapp.get_phone_number": self._get_phone_number,
            "whatsapp.set_two_step_pin": self._set_two_step_pin,
            "whatsapp.request_display_name_change": self._request_display_name,
            "whatsapp.set_phone_webhook_override": self._set_phone_webhook,
            "whatsapp.request_verification_code": self._request_code,
            "whatsapp.verify_code": self._verify_code,
            "whatsapp.register_phone_number": self._register_phone,
            "whatsapp.deregister_phone_number": self._deregister_phone,
            "whatsapp.get_phone_settings": self._get_phone_settings,
            "whatsapp.update_phone_settings": self._update_phone_settings,
            "whatsapp.get_conversational_automation": self._get_automation,
            "whatsapp.update_conversational_automation": self._update_automation,
            "whatsapp.update_business_profile": self._update_business_profile,
            "whatsapp.get_official_business_account": self._get_oba,
            "whatsapp.request_official_business_account": self._request_oba,
            "whatsapp.get_commerce_settings": self._get_commerce_settings,
            "whatsapp.update_commerce_settings": self._update_commerce_settings,
            "whatsapp.get_business_compliance_info": self._get_compliance,
            "whatsapp.update_business_compliance_info": self._update_compliance,
            "whatsapp.get_business_encryption": self._get_encryption,
            "whatsapp.set_business_public_key": self._set_public_key,
            "whatsapp.get_health_status": self._get_health_status,
            "whatsapp.get_call_permissions": self._get_call_permissions,
            # Block users
            "whatsapp.list_blocked_users": self._list_blocked_users,
            "whatsapp.block_users": self._block_users,
            "whatsapp.unblock_users": self._unblock_users,
            # QR codes
            "whatsapp.list_qr_codes": self._list_qr_codes,
            "whatsapp.get_qr_code": self._get_qr_code,
            "whatsapp.create_qr_code": self._create_qr_code,
            "whatsapp.update_qr_code": self._update_qr_code,
            "whatsapp.delete_qr_code": self._delete_qr_code,
            # Templates
            "whatsapp.get_template": self._get_template,
            "whatsapp.create_template": self._create_template,
            "whatsapp.update_template": self._update_template,
            "whatsapp.delete_template": self._delete_template,
            "whatsapp.compare_templates": self._compare_templates,
            "whatsapp.list_template_library": self._list_template_library,
            "whatsapp.upsert_authentication_templates": self._upsert_auth_templates,
            "whatsapp.migrate_templates": self._migrate_templates,
            "whatsapp.preview_authentication_templates": self._preview_auth,
            "whatsapp.unpause_template": self._unpause_template,
            "whatsapp.archive_templates": self._archive_templates,
            "whatsapp.unarchive_templates": self._unarchive_templates,
            "whatsapp.list_template_groups": self._list_template_groups,
            "whatsapp.create_template_group": self._create_template_group,
            "whatsapp.get_template_group": self._get_template_group,
            "whatsapp.update_template_group": self._update_template_group,
            "whatsapp.delete_template_group": self._delete_template_group,
            # WhatsApp Business Account
            "whatsapp.get_business_account": self._get_business_account,
            "whatsapp.update_business_account": self._update_business_account,
            "whatsapp.list_subscribed_apps": self._list_subscribed_apps,
            "whatsapp.subscribe_app": self._subscribe_app,
            "whatsapp.unsubscribe_app": self._unsubscribe_app,
            "whatsapp.list_activities": self._list_activities,
            "whatsapp.list_product_catalogs": self._list_product_catalogs,
            "whatsapp.list_schedules": self._list_schedules,
            "whatsapp.create_schedule": self._create_schedule,
            "whatsapp.list_welcome_message_sequences": self._list_welcome_sequences,
            "whatsapp.create_welcome_message_sequence": self._create_welcome_sequence,
            "whatsapp.update_welcome_message_sequence": self._update_welcome_sequence,
            "whatsapp.delete_welcome_message_sequence": self._delete_welcome_sequence,
            "whatsapp.list_message_history_events": self._list_history_events,
            "whatsapp.get_bot": self._get_bot,
            # Analytics
            "whatsapp.get_messaging_analytics": self._messaging_analytics,
            "whatsapp.get_pricing_analytics": self._pricing_analytics,
            "whatsapp.get_call_analytics": self._call_analytics,
            "whatsapp.get_template_analytics": self._template_analytics,
            "whatsapp.get_template_group_analytics": self._template_group_analytics,
            "whatsapp.get_group_analytics": self._group_analytics,
            # Payments
            "whatsapp.list_payment_configurations": self._list_payment_configs,
            "whatsapp.get_payment_configuration": self._get_payment_config,
            "whatsapp.create_payment_configuration": self._create_payment_config,
            "whatsapp.update_payment_configuration": self._update_payment_config,
            "whatsapp.generate_payment_oauth_link": self._generate_payment_oauth,
            "whatsapp.delete_payment_configuration": self._delete_payment_config,
            "whatsapp.get_payment_status": self._get_payment_status,
            "whatsapp.refund_payment": self._refund_payment,
            # Flows
            "whatsapp.list_flows": self._list_flows,
            "whatsapp.create_flow": self._create_flow,
            "whatsapp.get_flow": self._get_flow,
            "whatsapp.get_flow_metrics": self._get_flow_metrics,
            "whatsapp.update_flow_metadata": self._update_flow_metadata,
            "whatsapp.delete_flow": self._delete_flow,
            "whatsapp.publish_flow": self._publish_flow,
            "whatsapp.deprecate_flow": self._deprecate_flow,
            "whatsapp.list_flow_assets": self._list_flow_assets,
            "whatsapp.update_flow_json": self._update_flow_json,
            "whatsapp.migrate_flows": self._migrate_flows,
            # Groups
            "whatsapp.create_group": self._create_group,
            "whatsapp.list_groups": self._list_groups,
            "whatsapp.get_group": self._get_group,
            "whatsapp.update_group": self._update_group,
            "whatsapp.delete_group": self._delete_group,
            "whatsapp.get_group_invite_link": self._get_group_invite_link,
            "whatsapp.reset_group_invite_link": self._reset_group_invite_link,
            "whatsapp.delete_group_invite_link": self._delete_group_invite_link,
            "whatsapp.set_group_picture": self._set_group_picture,
            "whatsapp.remove_group_participants": self._remove_group_participants,
            "whatsapp.list_group_join_requests": self._list_join_requests,
            "whatsapp.approve_group_join_requests": self._approve_join_requests,
            "whatsapp.reject_group_join_requests": self._reject_join_requests,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        capability_id = "whatsapp.get_phone_number"
        try:
            self._get_phone_number(
                {"fields": "verified_name,display_phone_number"}, credentials
            )
        except ExecutionError as e:
            if isinstance(e.__cause__, (requests.ConnectionError, requests.Timeout)):
                code = NETWORK_ERROR
            elif e.code in (INVALID_TOKEN, RATE_LIMITED):
                code = e.code
            else:
                code = UPSTREAM_ERROR
            return {
                "verified": False,
                "upstream_error": e.message,
                "verified_capability_id": capability_id,
                "error_code": code,
            }
        return {
            "verified": True,
            "upstream_error": "",
            "verified_capability_id": capability_id,
            "error_code": "",
        }

    def _http(
        self, params: dict, credentials: dict, *, require_phone: bool = True
    ) -> tuple[HTTPClient, dict, str, str]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        api_version = (
            params.get("api_version")
            or credentials.get("api_version")
            or DEFAULT_API_VERSION
        )
        if not _VERSION_RE.match(str(api_version)):
            raise ExecutionError(BAD_REQUEST, f"invalid api_version: {api_version}")
        phone_id = ""
        if require_phone:
            phone_id = (
                params.get("phone_number_id")
                or credentials.get("phone_number_id")
                or ""
            )
            if not phone_id:
                raise ExecutionError(
                    BAD_REQUEST, "phone_number_id required (in credentials or params)"
                )
            phone_id = _segment(phone_id, "phone_number_id")
        http = self._http_factory()
        return http, {"Authorization": f"Bearer {token}"}, phone_id, api_version

    def _call(
        self,
        method: str,
        path: str,
        params: dict,
        credentials: dict,
        *,
        query: dict | None = None,
        body: dict | None = None,
        retry: bool = True,
    ) -> dict:
        """Issue a Graph call on ``path`` (relative to the API version).

        ``{phone}`` and ``{waba}`` in ``path`` are filled from params or
        credentials; other segments must already be validated.
        """
        require_phone = "{phone}" in path
        http, h, phone_id, api_version = self._http(
            params, credentials, require_phone=require_phone
        )
        if not retry:
            http.max_retries = 0
        if "{waba}" in path:
            path = path.replace("{waba}", _waba_id(params, credentials))
        path = path.replace("{phone}", phone_id)
        kwargs: dict[str, Any] = {"headers": h}
        if query:
            kwargs["params"] = query
        if body is not None:
            kwargs["json"] = body
            kwargs["headers"] = {**h, "Content-Type": "application/json"}
        resp = http.request(method, f"/{api_version}{path}", **kwargs)
        data = resp.json() if resp.content else {}
        if isinstance(data, dict) and "error" in data:
            raise ExecutionError(
                UPSTREAM_ERROR, f"whatsapp error: {data['error'].get('message')}"
            )
        return data if isinstance(data, dict) else {"data": data}

    # -- Sends ----------------------------------------------------------------

    def _send_text(self, params: dict, credentials: dict) -> dict:
        to = _required(params, "to")
        text = _required(params, "text")
        body = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {
                "body": text,
                "preview_url": bool(params.get("preview_url", False)),
            },
        }
        return self._post_message(body, params, credentials)

    def _send_template(self, params: dict, credentials: dict) -> dict:
        to = _required(params, "to")
        template_name = _required(params, "template_name")
        language = params.get("language", "en_US")
        body = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": language},
            },
        }
        if params.get("components"):
            body["template"]["components"] = params["components"]
        return self._post_message(body, params, credentials)

    def _send_image(self, params: dict, credentials: dict) -> dict:
        to = _required(params, "to")
        image_obj: dict = {}
        if params.get("link"):
            image_obj["link"] = params["link"]
        elif params.get("id"):
            image_obj["id"] = params["id"]
        else:
            raise ExecutionError(BAD_REQUEST, "send_image requires link or id")
        if params.get("caption"):
            image_obj["caption"] = params["caption"]
        body = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "image",
            "image": image_obj,
        }
        return self._post_message(body, params, credentials)

    def _send_media(self, kind: str, params: dict, credentials: dict) -> dict:
        to = _required(params, "to")
        media: dict = {}
        if params.get("link"):
            media["link"] = params["link"]
        elif params.get("id"):
            media["id"] = params["id"]
        else:
            raise ExecutionError(BAD_REQUEST, f"send_{kind} requires link or id")
        if kind in ("video", "document") and params.get("caption"):
            media["caption"] = params["caption"]
        if kind == "document" and params.get("filename"):
            media["filename"] = params["filename"]
        body = {"messaging_product": "whatsapp", "to": to, "type": kind, kind: media}
        return self._post_message(body, params, credentials)

    def _send_audio(self, params: dict, credentials: dict) -> dict:
        return self._send_media("audio", params, credentials)

    def _send_video(self, params: dict, credentials: dict) -> dict:
        return self._send_media("video", params, credentials)

    def _send_document(self, params: dict, credentials: dict) -> dict:
        return self._send_media("document", params, credentials)

    def _send_sticker(self, params: dict, credentials: dict) -> dict:
        return self._send_media("sticker", params, credentials)

    def _send_location(self, params: dict, credentials: dict) -> dict:
        location = {
            "latitude": _required(params, "latitude"),
            "longitude": _required(params, "longitude"),
        }
        _copy(params, location, "name", "address")
        body = {
            "messaging_product": "whatsapp",
            "to": _required(params, "to"),
            "type": "location",
            "location": location,
        }
        return self._post_message(body, params, credentials)

    def _send_contacts(self, params: dict, credentials: dict) -> dict:
        contacts = _required(params, "contacts")
        if not isinstance(contacts, list):
            raise ExecutionError(BAD_REQUEST, "contacts must be an array")
        body = {
            "messaging_product": "whatsapp",
            "to": _required(params, "to"),
            "type": "contacts",
            "contacts": contacts,
        }
        return self._post_message(body, params, credentials)

    def _send_reaction(self, params: dict, credentials: dict) -> dict:
        body = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": _required(params, "to"),
            "type": "reaction",
            "reaction": {
                "message_id": _required(params, "message_id"),
                "emoji": params.get("emoji") or "",
            },
        }
        return self._post_message(body, params, credentials)

    def _send_reply_buttons(self, params: dict, credentials: dict) -> dict:
        buttons = _required(params, "buttons")
        if not isinstance(buttons, list) or not 1 <= len(buttons) <= 3:
            raise ExecutionError(BAD_REQUEST, "buttons must hold 1 to 3 items")
        action = {
            "buttons": [
                {
                    "type": "reply",
                    "reply": {"id": b.get("id"), "title": b.get("title")},
                }
                for b in buttons
            ]
        }
        return self._post_interactive("button", action, params, credentials)

    def _send_list(self, params: dict, credentials: dict) -> dict:
        action = {
            "button": _required(params, "button_text"),
            "sections": _required(params, "sections"),
        }
        return self._post_interactive("list", action, params, credentials)

    def _send_cta_url(self, params: dict, credentials: dict) -> dict:
        action = {
            "name": "cta_url",
            "parameters": {
                "display_text": _required(params, "display_text"),
                "url": _required(params, "url"),
            },
        }
        return self._post_interactive("cta_url", action, params, credentials)

    def _send_location_request(self, params: dict, credentials: dict) -> dict:
        return self._post_interactive(
            "location_request_message",
            {"name": "send_location"},
            params,
            credentials,
        )

    def _send_flow(self, params: dict, credentials: dict) -> dict:
        flow_params: dict = {
            "flow_message_version": "3",
            "flow_cta": _required(params, "flow_cta"),
        }
        if params.get("flow_id"):
            flow_params["flow_id"] = params["flow_id"]
        elif params.get("flow_name"):
            flow_params["flow_name"] = params["flow_name"]
        else:
            raise ExecutionError(BAD_REQUEST, "send_flow requires flow_id or flow_name")
        _copy(params, flow_params, "flow_token", "mode")
        flow_action = params.get("flow_action")
        if flow_action:
            flow_params["flow_action"] = flow_action
        if params.get("screen") or params.get("data"):
            payload: dict = {}
            _copy(params, payload, "screen", "data")
            flow_params["flow_action_payload"] = payload
        action = {"name": "flow", "parameters": flow_params}
        return self._post_interactive("flow", action, params, credentials)

    def _send_interactive(self, params: dict, credentials: dict) -> dict:
        interactive = _required(params, "interactive")
        if not isinstance(interactive, dict) or not interactive.get("type"):
            raise ExecutionError(BAD_REQUEST, "interactive must be an object with type")
        body = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": _required(params, "to"),
            "type": "interactive",
            "interactive": interactive,
        }
        return self._post_message(body, params, credentials)

    def _post_interactive(
        self, kind: str, action: dict, params: dict, credentials: dict
    ) -> dict:
        interactive: dict = {
            "type": kind,
            "body": {"text": _required(params, "body_text")},
            "action": action,
        }
        if params.get("header_text"):
            interactive["header"] = {"type": "text", "text": params["header_text"]}
        if params.get("footer_text"):
            interactive["footer"] = {"text": params["footer_text"]}
        body = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": _required(params, "to"),
            "type": "interactive",
            "interactive": interactive,
        }
        return self._post_message(body, params, credentials)

    def _mark_read(self, params: dict, credentials: dict) -> dict:
        message_id = _required(params, "message_id")
        body = {
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": message_id,
        }
        return self._post_message(body, params, credentials, message_endpoint=True)

    def _send_typing_indicator(self, params: dict, credentials: dict) -> dict:
        body = {
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": _required(params, "message_id"),
            "typing_indicator": {"type": "text"},
        }
        resp = self._call("POST", "/{phone}/messages", params, credentials, body=body)
        return {"success": bool(resp.get("success"))}

    def _send_marketing_template(self, params: dict, credentials: dict) -> dict:
        template: dict = {
            "name": _required(params, "template_name"),
            "language": {"code": params.get("language", "en_US")},
        }
        if params.get("components"):
            template["components"] = params["components"]
        body: dict = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": _required(params, "to"),
            "type": "template",
            "template": template,
        }
        _copy(params, body, "product_policy")
        if "message_activity_sharing" in params:
            body["message_activity_sharing"] = bool(params["message_activity_sharing"])
        resp = self._call(
            "POST", "/{phone}/marketing_messages", params, credentials, body=body
        )
        return {
            "messages": resp.get("messages", []),
            "contacts": resp.get("contacts", []),
        }

    def _post_message(
        self,
        body: dict,
        params: dict,
        credentials: dict,
        *,
        message_endpoint: bool = True,
    ) -> dict:
        if "to" in body:
            if params.get("recipient_type"):
                body["recipient_type"] = params["recipient_type"]
            if params.get("context_message_id"):
                body["context"] = {"message_id": params["context_message_id"]}
            if params.get("biz_opaque_callback_data"):
                body["biz_opaque_callback_data"] = params["biz_opaque_callback_data"]
        http, h, phone_id, api_version = self._http(params, credentials)
        path = f"/{api_version}/{phone_id}/messages"
        resp = http.post(
            path,
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        if "error" in resp:
            raise ExecutionError(
                UPSTREAM_ERROR, f"whatsapp error: {resp['error'].get('message')}"
            )
        return {
            "messages": resp.get("messages", []),
            "contacts": resp.get("contacts", []),
        }

    # -- Media ----------------------------------------------------------------

    def _upload_media(self, params: dict, credentials: dict) -> dict:
        """Uploads via the messaging product. Caller supplies raw bytes (base64).

        Returns the media ID for later use in send_image / send_document / etc.
        """
        file_b64 = _required(params, "content_b64")
        mime_type = _required(params, "mime_type")
        data = _b64decode(file_b64)

        http, h, phone_id, api_version = self._http(params, credentials)
        body, content_type = _multipart(
            [("messaging_product", "whatsapp"), ("type", mime_type)],
            ("file", params.get("filename", "file"), mime_type, data),
        )
        resp = http.post(
            f"/{api_version}/{phone_id}/media",
            data=body,
            headers={**h, "Content-Type": content_type},
        ).json()
        if "error" in resp:
            raise ExecutionError(
                UPSTREAM_ERROR, f"whatsapp upload error: {resp['error'].get('message')}"
            )
        return {"media_id": resp.get("id")}

    def _get_media_url(self, params: dict, credentials: dict) -> dict:
        media_id = _segment(_required(params, "media_id"), "media_id")
        http, h, _, api_version = self._http(params, credentials, require_phone=False)
        resp = http.get_json(f"/{api_version}/{media_id}", headers=h)
        return {
            "url": resp.get("url"),
            "mime_type": resp.get("mime_type"),
            "sha256": resp.get("sha256"),
            "file_size": resp.get("file_size"),
        }

    def _delete_media(self, params: dict, credentials: dict) -> dict:
        media_id = _segment(_required(params, "media_id"), "media_id")
        query = {}
        if params.get("phone_number_id"):
            query["phone_number_id"] = params["phone_number_id"]
        resp = self._call(
            "DELETE", f"/{media_id}", params, credentials, query=query or None
        )
        return {"success": bool(resp.get("success"))}

    def _upload_file_handle(self, params: dict, credentials: dict) -> dict:
        """Resumable Upload API: open a session, then send the bytes at offset 0.

        The returned handle feeds profile_picture_handle and template header
        examples.
        """
        app_id = _segment(_required(params, "app_id"), "app_id")
        mime_type = _required(params, "mime_type")
        if mime_type not in _UPLOAD_HANDLE_TYPES:
            raise ExecutionError(BAD_REQUEST, f"unsupported mime_type: {mime_type}")
        data = _b64decode(_required(params, "content_b64"))
        session = self._call(
            "POST",
            f"/{app_id}/uploads",
            params,
            credentials,
            query={
                "file_name": params.get("filename") or "file",
                "file_length": str(len(data)),
                "file_type": mime_type,
            },
        )
        upload_id = str(session.get("id") or "")
        if not _UPLOAD_SESSION_RE.match(upload_id):
            raise ExecutionError(UPSTREAM_ERROR, "unexpected upload session id")
        http, _, _, api_version = self._http(params, credentials, require_phone=False)
        resp = http.post(
            f"/{api_version}/{upload_id}",
            data=data,
            headers={
                "Authorization": f"OAuth {credentials['access_token']}",
                "file_offset": "0",
            },
        ).json()
        if "error" in resp:
            raise ExecutionError(
                UPSTREAM_ERROR, f"whatsapp upload error: {resp['error'].get('message')}"
            )
        return {"handle": resp.get("h"), "upload_session_id": upload_id}

    # -- Profile --------------------------------------------------------------

    def _get_business_profile(self, params: dict, credentials: dict) -> dict:
        http, h, phone_id, api_version = self._http(params, credentials)
        resp = http.get_json(
            f"/{api_version}/{phone_id}/whatsapp_business_profile",
            params={
                "fields": params.get("fields")
                or "about,address,description,email,profile_picture_url,websites,vertical"
            },
            headers=h,
        )
        # Returns { data: [{...}] }.
        rows = resp.get("data") or []
        return {"profile": rows[0] if rows else {}}

    def _update_business_profile(self, params: dict, credentials: dict) -> dict:
        body: dict = {"messaging_product": "whatsapp"}
        _copy(
            params,
            body,
            "about",
            "address",
            "description",
            "email",
            "websites",
            "vertical",
            "profile_picture_handle",
        )
        if len(body) == 1:
            raise ExecutionError(BAD_REQUEST, "no profile fields to update")
        resp = self._call(
            "POST", "/{phone}/whatsapp_business_profile", params, credentials, body=body
        )
        return {"success": bool(resp.get("success"))}

    # -- Phone numbers --------------------------------------------------------

    def _list_phone_numbers(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, default_limit=25, max_limit=100)
        _copy(params, query, "fields", "sort")
        if params.get("account_mode"):
            query["filtering"] = json.dumps(
                [
                    {
                        "field": "account_mode",
                        "operator": "EQUAL",
                        "value": params["account_mode"],
                    }
                ]
            )
        resp = self._call(
            "GET", "/{waba}/phone_numbers", params, credentials, query=query
        )
        return {"phone_numbers": resp.get("data", []), "paging": _paging(resp)}

    def _add_phone_number(self, params: dict, credentials: dict) -> dict:
        body = {
            "cc": _required(params, "cc"),
            "phone_number": _required(params, "phone_number"),
            "verified_name": _required(params, "verified_name"),
        }
        resp = self._call(
            "POST", "/{waba}/phone_numbers", params, credentials, body=body
        )
        return {"phone_number_id": resp.get("id")}

    def _get_phone_number(self, params: dict, credentials: dict) -> dict:
        query = {}
        _copy(params, query, "fields")
        resp = self._call("GET", "/{phone}", params, credentials, query=query or None)
        return {"phone_number": resp}

    def _set_two_step_pin(self, params: dict, credentials: dict) -> dict:
        body = {"pin": _pin(params)}
        resp = self._call("POST", "/{phone}", params, credentials, body=body)
        return {"success": bool(resp.get("success"))}

    def _request_display_name(self, params: dict, credentials: dict) -> dict:
        query = {"new_display_name": _required(params, "new_display_name")}
        resp = self._call("POST", "/{phone}", params, credentials, query=query)
        return {"success": bool(resp.get("success"))}

    def _set_phone_webhook(self, params: dict, credentials: dict) -> dict:
        config = {"override_callback_uri": params.get("override_callback_uri") or ""}
        _copy(params, config, "verify_token")
        resp = self._call(
            "POST",
            "/{phone}",
            params,
            credentials,
            body={"webhook_configuration": config},
        )
        return {"success": bool(resp.get("success"))}

    def _request_code(self, params: dict, credentials: dict) -> dict:
        query = {
            "code_method": _required(params, "code_method"),
            "language": params.get("language") or "en_US",
        }
        resp = self._call(
            "POST", "/{phone}/request_code", params, credentials, query=query
        )
        return {"success": bool(resp.get("success"))}

    def _verify_code(self, params: dict, credentials: dict) -> dict:
        body = {"code": str(_required(params, "code"))}
        resp = self._call(
            "POST", "/{phone}/verify_code", params, credentials, body=body
        )
        return {"success": bool(resp.get("success"))}

    def _register_phone(self, params: dict, credentials: dict) -> dict:
        body = {"messaging_product": "whatsapp", "pin": _pin(params)}
        _copy(params, body, "data_localization_region")
        resp = self._call("POST", "/{phone}/register", params, credentials, body=body)
        return {"success": bool(resp.get("success"))}

    def _deregister_phone(self, params: dict, credentials: dict) -> dict:
        resp = self._call("POST", "/{phone}/deregister", params, credentials, body={})
        return {"success": bool(resp.get("success"))}

    def _get_phone_settings(self, params: dict, credentials: dict) -> dict:
        resp = self._call("GET", "/{phone}/settings", params, credentials)
        calling = resp.get("calling")
        if isinstance(calling, dict) and isinstance(calling.get("sip"), dict):
            sip = calling["sip"]
            servers = sip.get("servers") or []
            # SIP server password is a live credential.
            sip = {**sip, "servers": [scrub.drop(s, ["password"]) for s in servers]}
            resp = {**resp, "calling": {**calling, "sip": sip}}
        return {"settings": resp}

    def _update_phone_settings(self, params: dict, credentials: dict) -> dict:
        keys = (
            "calling",
            "user_identity_change",
            "payload_encryption",
            "storage_configuration",
        )
        chosen = [k for k in keys if params.get(k) is not None]
        if len(chosen) != 1:
            raise ExecutionError(
                BAD_REQUEST, "provide exactly one of: " + ", ".join(keys)
            )
        body = {chosen[0]: params[chosen[0]]}
        resp = self._call("POST", "/{phone}/settings", params, credentials, body=body)
        return {"success": bool(resp.get("success"))}

    def _get_automation(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "GET",
            "/{phone}",
            params,
            credentials,
            query={"fields": "conversational_automation"},
        )
        return {"conversational_automation": resp.get("conversational_automation", {})}

    def _update_automation(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        _copy(params, body, "prompts", "commands")
        if "enable_welcome_message" in params:
            body["enable_welcome_message"] = bool(params["enable_welcome_message"])
        if not body:
            raise ExecutionError(BAD_REQUEST, "no automation fields to update")
        resp = self._call(
            "POST", "/{phone}/conversational_automation", params, credentials, body=body
        )
        return {"success": bool(resp.get("success"))}

    def _get_oba(self, params: dict, credentials: dict) -> dict:
        query = {}
        _copy(params, query, "fields")
        resp = self._call(
            "GET",
            "/{phone}/official_business_account",
            params,
            credentials,
            query=query or None,
        )
        return {"official_business_account": resp}

    def _request_oba(self, params: dict, credentials: dict) -> dict:
        body = {
            "business_website_url": _required(params, "business_website_url"),
            "primary_country_of_operation": _required(
                params, "primary_country_of_operation"
            ),
        }
        _copy(
            params,
            body,
            "primary_language",
            "parent_business_or_brand",
            "supporting_links",
            "additional_supporting_information",
        )
        resp = self._call(
            "POST", "/{phone}/official_business_account", params, credentials, body=body
        )
        return {
            "success": bool(resp.get("success")),
            "tracking_id": resp.get("tracking_id"),
        }

    def _get_commerce_settings(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "GET", "/{phone}/whatsapp_commerce_settings", params, credentials
        )
        rows = resp.get("data") or []
        return {"commerce_settings": rows[0] if rows else {}}

    def _update_commerce_settings(self, params: dict, credentials: dict) -> dict:
        query = {}
        for key in ("is_cart_enabled", "is_catalog_visible"):
            if key in params:
                query[key] = "true" if params[key] else "false"
        if not query:
            raise ExecutionError(
                BAD_REQUEST, "provide is_cart_enabled or is_catalog_visible"
            )
        resp = self._call(
            "POST",
            "/{phone}/whatsapp_commerce_settings",
            params,
            credentials,
            query=query,
        )
        return {"success": bool(resp.get("success"))}

    def _get_compliance(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "GET", "/{phone}/business_compliance_info", params, credentials
        )
        rows = resp.get("data")
        if isinstance(rows, list):
            return {"compliance_info": rows[0] if rows else {}}
        return {"compliance_info": resp}

    def _update_compliance(self, params: dict, credentials: dict) -> dict:
        body = {
            "messaging_product": "whatsapp",
            "entity_name": _required(params, "entity_name"),
            "entity_type": _required(params, "entity_type"),
            "grievance_officer_details": _required(params, "grievance_officer_details"),
            "customer_care_details": _required(params, "customer_care_details"),
        }
        _copy(params, body, "entity_type_custom")
        if "is_registered" in params:
            body["is_registered"] = bool(params["is_registered"])
        resp = self._call(
            "POST", "/{phone}/business_compliance_info", params, credentials, body=body
        )
        return {"success": bool(resp.get("success"))}

    def _get_encryption(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "GET", "/{phone}/whatsapp_business_encryption", params, credentials
        )
        rows = resp.get("data")
        if isinstance(rows, list):
            return {"encryption": rows[0] if rows else {}}
        return {"encryption": resp}

    def _set_public_key(self, params: dict, credentials: dict) -> dict:
        body = {"business_public_key": _required(params, "business_public_key")}
        resp = self._call(
            "POST",
            "/{phone}/whatsapp_business_encryption",
            params,
            credentials,
            body=body,
        )
        return {"success": bool(resp.get("success"))}

    def _get_health_status(self, params: dict, credentials: dict) -> dict:
        node = params.get("node_id")
        path = f"/{_segment(node, 'node_id')}" if node else "/{phone}"
        resp = self._call(
            "GET", path, params, credentials, query={"fields": "health_status"}
        )
        return {"health_status": resp.get("health_status", {})}

    def _get_call_permissions(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "GET",
            "/{phone}/call_permissions",
            params,
            credentials,
            query={"user_wa_id": _required(params, "user_wa_id")},
        )
        return {
            "permission": resp.get("permission", {}),
            "actions": resp.get("actions", []),
        }

    # -- Block users ----------------------------------------------------------

    def _list_blocked_users(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, default_limit=25, max_limit=100)
        resp = self._call(
            "GET", "/{phone}/block_users", params, credentials, query=query
        )
        return {"blocked_users": resp.get("data", []), "paging": _paging(resp)}

    def _block_body(self, params: dict) -> dict:
        users = _required(params, "users")
        if not isinstance(users, list) or not users:
            raise ExecutionError(BAD_REQUEST, "users must be a non-empty array")
        return {
            "messaging_product": "whatsapp",
            "block_users": [{"user": str(u)} for u in users],
        }

    def _block_users(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "POST",
            "/{phone}/block_users",
            params,
            credentials,
            body=self._block_body(params),
        )
        result = resp.get("block_users") or {}
        return {
            "added_users": result.get("added_users", []),
            "failed_users": result.get("failed_users", []),
        }

    def _unblock_users(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "DELETE",
            "/{phone}/block_users",
            params,
            credentials,
            body=self._block_body(params),
        )
        result = resp.get("block_users") or {}
        return {
            "removed_users": result.get("removed_users", []),
            "failed_users": result.get("failed_users", []),
        }

    # -- QR codes -------------------------------------------------------------

    def _list_qr_codes(self, params: dict, credentials: dict) -> dict:
        resp = self._call("GET", "/{phone}/message_qrdls", params, credentials)
        return {"qr_codes": resp.get("data", []), "paging": _paging(resp)}

    def _get_qr_code(self, params: dict, credentials: dict) -> dict:
        code = _segment(_required(params, "code"), "code")
        resp = self._call(
            "GET", f"/{{phone}}/message_qrdls/{code}", params, credentials
        )
        rows = resp.get("data") or []
        return {"qr_code": rows[0] if rows else {}}

    def _create_qr_code(self, params: dict, credentials: dict) -> dict:
        body = {
            "prefilled_message": _required(params, "prefilled_message"),
            "generate_qr_image": params.get("generate_qr_image") or "PNG",
        }
        resp = self._call(
            "POST", "/{phone}/message_qrdls", params, credentials, body=body
        )
        return {"qr_code": resp}

    def _update_qr_code(self, params: dict, credentials: dict) -> dict:
        body = {
            "code": _required(params, "code"),
            "prefilled_message": _required(params, "prefilled_message"),
        }
        resp = self._call(
            "POST", "/{phone}/message_qrdls", params, credentials, body=body
        )
        return {"qr_code": resp}

    def _delete_qr_code(self, params: dict, credentials: dict) -> dict:
        code = _segment(_required(params, "code"), "code")
        resp = self._call(
            "DELETE", f"/{{phone}}/message_qrdls/{code}", params, credentials
        )
        return {"success": bool(resp.get("success"))}

    # -- Templates ------------------------------------------------------------

    def _list_templates(self, params: dict, credentials: dict) -> dict:
        waba_id = _waba_id(params, credentials)
        http, h, _, api_version = self._http(params, credentials, require_phone=False)
        query: dict[str, str] = {
            "limit": str(_clamp(params.get("limit", 25), 1, 100)),
        }
        for src, dst in (
            ("name", "name"),
            ("language", "language"),
            ("status", "status"),
            ("category", "category"),
            ("after", "after"),
            ("before", "before"),
            ("fields", "fields"),
        ):
            if params.get(src):
                query[dst] = params[src]
        resp = http.get_json(
            f"/{api_version}/{waba_id}/message_templates",
            params=query,
            headers=h,
        )
        if "error" in resp:
            raise ExecutionError(
                UPSTREAM_ERROR,
                f"whatsapp error: {resp['error'].get('message')}",
            )
        return {
            "templates": [
                {
                    "id": t.get("id"),
                    "name": t.get("name"),
                    "language": t.get("language"),
                    "status": t.get("status"),
                    "category": t.get("category"),
                    "components": t.get("components"),
                }
                for t in resp.get("data", [])
            ],
            "paging": _paging(resp),
        }

    def _get_template(self, params: dict, credentials: dict) -> dict:
        template_id = _segment(_required(params, "template_id"), "template_id")
        query = {}
        _copy(params, query, "fields")
        resp = self._call(
            "GET", f"/{template_id}", params, credentials, query=query or None
        )
        return {"template": resp}

    def _create_template(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "language": _required(params, "language"),
            "category": _required(params, "category"),
        }
        _copy(
            params,
            body,
            "components",
            "parameter_format",
            "allow_category_change",
            "message_send_ttl_seconds",
            "cta_url_link_tracking_opted_out",
            "sub_category",
            "library_template_name",
            "library_template_button_inputs",
            "library_template_body_inputs",
        )
        resp = self._call(
            "POST", "/{waba}/message_templates", params, credentials, body=body
        )
        return {
            "id": resp.get("id"),
            "status": resp.get("status"),
            "category": resp.get("category"),
        }

    def _update_template(self, params: dict, credentials: dict) -> dict:
        template_id = _segment(_required(params, "template_id"), "template_id")
        body: dict = {}
        _copy(
            params,
            body,
            "components",
            "category",
            "parameter_format",
            "message_send_ttl_seconds",
            "cta_url_link_tracking_opted_out",
        )
        if not body:
            raise ExecutionError(BAD_REQUEST, "no template fields to update")
        resp = self._call("POST", f"/{template_id}", params, credentials, body=body)
        return {"success": bool(resp.get("success"))}

    def _delete_template(self, params: dict, credentials: dict) -> dict:
        query = {"name": _required(params, "name")}
        if params.get("template_id"):
            query["hsm_id"] = params["template_id"]
        resp = self._call(
            "DELETE", "/{waba}/message_templates", params, credentials, query=query
        )
        return {"success": bool(resp.get("success"))}

    def _compare_templates(self, params: dict, credentials: dict) -> dict:
        template_id = _segment(_required(params, "template_id"), "template_id")
        query = {
            "template_ids": json.dumps([str(_required(params, "compare_template_id"))]),
            "start": str(_required(params, "start")),
            "end": str(_required(params, "end")),
        }
        resp = self._call(
            "GET", f"/{template_id}/compare", params, credentials, query=query
        )
        return {"comparison": resp.get("data", [])}

    def _list_template_library(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, default_limit=25, max_limit=100)
        _copy(
            params, query, "search", "topic", "usecase", "industry", "language", "name"
        )
        resp = self._call(
            "GET", "/message_template_library", params, credentials, query=query
        )
        return {"library_templates": resp.get("data", []), "paging": _paging(resp)}

    def _upsert_auth_templates(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "languages": _required(params, "languages"),
            "category": "AUTHENTICATION",
            "components": _required(params, "components"),
        }
        resp = self._call(
            "POST", "/{waba}/upsert_message_templates", params, credentials, body=body
        )
        return {"templates": resp.get("data", [])}

    def _migrate_templates(self, params: dict, credentials: dict) -> dict:
        query = {
            "source_waba_id": _segment(
                _required(params, "source_waba_id"), "source_waba_id"
            )
        }
        body: dict = {}
        if "page_number" in params:
            query["page_number"] = str(_int(params["page_number"], "page_number"))
        if params.get("count"):
            query["count"] = str(_clamp(params["count"], 1, 500, "count"))
        _copy(params, body, "template_ids")
        resp = self._call(
            "POST",
            "/{waba}/migrate_message_templates",
            params,
            credentials,
            query=query,
            body=body or None,
        )
        return {
            "migrated_templates": resp.get("migrated_templates", []),
            "failed_templates": resp.get("failed_templates", {}),
        }

    def _preview_auth(self, params: dict, credentials: dict) -> dict:
        query = {
            "category": "AUTHENTICATION",
            "button_types": _csv(_required(params, "button_types")),
        }
        if params.get("languages"):
            query["languages"] = _csv(params["languages"])
        if "add_security_recommendation" in params:
            query["add_security_recommendation"] = (
                "true" if params["add_security_recommendation"] else "false"
            )
        if params.get("code_expiration_minutes"):
            query["code_expiration_minutes"] = str(
                _int(params["code_expiration_minutes"], "code_expiration_minutes")
            )
        resp = self._call(
            "GET", "/{waba}/message_template_previews", params, credentials, query=query
        )
        return {"previews": resp.get("data", [])}

    def _unpause_template(self, params: dict, credentials: dict) -> dict:
        template_id = _segment(_required(params, "template_id"), "template_id")
        resp = self._call("POST", f"/{template_id}/unpause", params, credentials)
        return {"success": bool(resp.get("success"))}

    def _archive_call(self, action: str, params: dict, credentials: dict) -> dict:
        ids = _required(params, "template_ids")
        if not isinstance(ids, list) or not 1 <= len(ids) <= 100:
            raise ExecutionError(BAD_REQUEST, "template_ids must hold 1 to 100 IDs")
        return self._call(
            "POST",
            f"/{{waba}}/message_templates/{action}",
            params,
            credentials,
            body={"hsm_ids": [str(i) for i in ids]},
        )

    def _archive_templates(self, params: dict, credentials: dict) -> dict:
        resp = self._archive_call("archive", params, credentials)
        return {
            "archived_templates": resp.get("archived_templates", []),
            "failed_templates": resp.get("failed_templates", {}),
        }

    def _unarchive_templates(self, params: dict, credentials: dict) -> dict:
        resp = self._archive_call("unarchive", params, credentials)
        return {
            "unarchived_templates": resp.get("unarchived_templates", []),
            "failed_templates": resp.get("failed_templates", {}),
        }

    def _list_template_groups(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, default_limit=25, max_limit=100)
        _copy(params, query, "fields")
        resp = self._call(
            "GET", "/{waba}/template_groups", params, credentials, query=query
        )
        return {"template_groups": resp.get("data", []), "paging": _paging(resp)}

    def _create_template_group(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "whatsapp_business_templates": _required(params, "template_ids"),
        }
        _copy(params, body, "description")
        resp = self._call(
            "POST", "/{waba}/template_groups", params, credentials, body=body
        )
        return {"template_group_id": resp.get("id")}

    def _get_template_group(self, params: dict, credentials: dict) -> dict:
        group_id = _segment(_required(params, "template_group_id"), "template_group_id")
        resp = self._call("GET", f"/{group_id}", params, credentials)
        return {"template_group": resp}

    def _update_template_group(self, params: dict, credentials: dict) -> dict:
        group_id = _segment(_required(params, "template_group_id"), "template_group_id")
        body: dict = {}
        _copy(params, body, "name", "description", "add_templates", "remove_templates")
        if not body:
            raise ExecutionError(BAD_REQUEST, "no template group fields to update")
        resp = self._call("POST", f"/{group_id}", params, credentials, body=body)
        return {"success": bool(resp.get("success"))}

    def _delete_template_group(self, params: dict, credentials: dict) -> dict:
        group_id = _segment(_required(params, "template_group_id"), "template_group_id")
        resp = self._call("DELETE", f"/{group_id}", params, credentials)
        return {"success": bool(resp.get("success"))}

    # -- WhatsApp Business Account --------------------------------------------

    def _get_business_account(self, params: dict, credentials: dict) -> dict:
        query = {}
        _copy(params, query, "fields")
        resp = self._call("GET", "/{waba}", params, credentials, query=query or None)
        return {"business_account": resp}

    def _update_business_account(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        _copy(params, query, "name", "timezone_id")
        if params.get("enable_template_insights"):
            query["is_enabled_for_insights"] = "true"
        if not query:
            raise ExecutionError(BAD_REQUEST, "no account fields to update")
        resp = self._call("POST", "/{waba}", params, credentials, query=query)
        return {"success": bool(resp.get("success"))}

    def _list_subscribed_apps(self, params: dict, credentials: dict) -> dict:
        resp = self._call("GET", "/{waba}/subscribed_apps", params, credentials)
        return {"subscribed_apps": resp.get("data", [])}

    def _subscribe_app(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        _copy(params, body, "override_callback_uri", "verify_token")
        resp = self._call(
            "POST", "/{waba}/subscribed_apps", params, credentials, body=body
        )
        return {"success": bool(resp.get("success"))}

    def _unsubscribe_app(self, params: dict, credentials: dict) -> dict:
        resp = self._call("DELETE", "/{waba}/subscribed_apps", params, credentials)
        return {"success": bool(resp.get("success"))}

    def _list_activities(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, default_limit=25, max_limit=100)
        _copy(params, query, "fields")
        resp = self._call("GET", "/{waba}/activities", params, credentials, query=query)
        return {"activities": resp.get("data", []), "paging": _paging(resp)}

    def _list_product_catalogs(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, default_limit=25, max_limit=100)
        _copy(params, query, "fields")
        resp = self._call(
            "GET", "/{waba}/product_catalogs", params, credentials, query=query
        )
        return {"catalogs": resp.get("data", []), "paging": _paging(resp)}

    def _list_schedules(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, default_limit=25, max_limit=100)
        _copy(params, query, "fields")
        resp = self._call("GET", "/{waba}/schedules", params, credentials, query=query)
        return {"schedules": resp.get("data", []), "paging": _paging(resp)}

    def _create_schedule(self, params: dict, credentials: dict) -> dict:
        phone_id = params.get("phone_number_id") or credentials.get("phone_number_id")
        if not phone_id:
            raise ExecutionError(
                BAD_REQUEST, "phone_number_id required (in credentials or params)"
            )
        body = {
            "hsm_id": str(_required(params, "template_id")),
            "audience_id": str(_required(params, "audience_id")),
            "waba_cs_id": str(phone_id),
            "name": _required(params, "name"),
            "description": _required(params, "description"),
            "delivery_time": _int(_required(params, "delivery_time"), "delivery_time"),
        }
        resp = self._call("POST", "/{waba}/schedules", params, credentials, body=body)
        return {"schedule_id": resp.get("id")}

    def _list_welcome_sequences(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        _copy(params, query, "sequence_id")
        if params.get("limit"):
            query["limit"] = str(_clamp(params["limit"], 1, 100))
        resp = self._call(
            "GET",
            "/{waba}/welcome_message_sequences",
            params,
            credentials,
            query=query or None,
        )
        rows = resp.get("data", [])
        return {"sequences": [_decode_sequence(r) for r in rows if isinstance(r, dict)]}

    def _create_welcome_sequence(self, params: dict, credentials: dict) -> dict:
        sequence = _welcome_sequence(params)
        if "text" not in sequence:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: text")
        body = {
            "name": _required(params, "name"),
            "welcome_message_sequence": json.dumps(sequence),
        }
        resp = self._call(
            "POST", "/{waba}/welcome_message_sequences", params, credentials, body=body
        )
        return {"sequence_id": resp.get("sequence_id")}

    def _update_welcome_sequence(self, params: dict, credentials: dict) -> dict:
        body: dict = {"sequence_id": str(_required(params, "sequence_id"))}
        _copy(params, body, "name")
        sequence = _welcome_sequence(params)
        if sequence:
            body["welcome_message_sequence"] = json.dumps(sequence)
        if len(body) == 1:
            raise ExecutionError(BAD_REQUEST, "no sequence fields to update")
        resp = self._call(
            "POST", "/{waba}/welcome_message_sequences", params, credentials, body=body
        )
        return {"success": bool(resp.get("success"))}

    def _delete_welcome_sequence(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "DELETE",
            "/{waba}/welcome_message_sequences",
            params,
            credentials,
            query={"sequence_id": str(_required(params, "sequence_id"))},
        )
        return {"success": bool(resp.get("success"))}

    def _list_history_events(self, params: dict, credentials: dict) -> dict:
        history_id = _segment(
            _required(params, "message_history_id"), "message_history_id"
        )
        query = _page_query(params, default_limit=25, max_limit=100)
        _copy(params, query, "delivery_status", "fields")
        resp = self._call(
            "GET", f"/{history_id}/events", params, credentials, query=query
        )
        return {"events": resp.get("data", []), "paging": _paging(resp)}

    def _get_bot(self, params: dict, credentials: dict) -> dict:
        bot_id = _segment(_required(params, "bot_id"), "bot_id")
        query: dict = {}
        _copy(params, query, "fields")
        resp = self._call("GET", f"/{bot_id}", params, credentials, query=query or None)
        return {"bot": resp}

    # -- Payments (India) -----------------------------------------------------

    def _config_name(self, params: dict) -> str:
        return _segment(_required(params, "configuration_name"), "configuration_name")

    def _list_payment_configs(self, params: dict, credentials: dict) -> dict:
        resp = self._call("GET", "/{waba}/payment_configurations", params, credentials)
        configs: list = []
        for row in resp.get("data", []):
            if isinstance(row, dict):
                configs.extend(row.get("payment_configurations") or [])
        return {"payment_configurations": configs}

    def _get_payment_config(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "GET",
            f"/{{waba}}/payment_configuration/{self._config_name(params)}",
            params,
            credentials,
        )
        rows = resp.get("data") or []
        return {"payment_configuration": rows[0] if rows else {}}

    def _create_payment_config(self, params: dict, credentials: dict) -> dict:
        provider = _required(params, "provider_name")
        body = {
            "configuration_name": _required(params, "configuration_name"),
            "provider_name": provider,
        }
        _copy(
            params,
            body,
            "merchant_category_code",
            "purpose_code",
            "merchant_vpa",
            "redirect_url",
        )
        if provider == "upi_vpa" and "merchant_vpa" not in body:
            raise ExecutionError(BAD_REQUEST, "merchant_vpa required for upi_vpa")
        resp = self._call(
            "POST", "/{waba}/payment_configuration", params, credentials, body=body
        )
        return {
            "success": bool(resp.get("success")),
            "oauth_url": resp.get("oauth_url"),
            "expiration": resp.get("expiration"),
        }

    def _update_payment_config(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "POST",
            f"/{{waba}}/payment_configuration/{self._config_name(params)}",
            params,
            credentials,
            body={"data_endpoint_url": _required(params, "data_endpoint_url")},
        )
        return {"success": bool(resp.get("success"))}

    def _generate_payment_oauth(self, params: dict, credentials: dict) -> dict:
        body = {"configuration_name": _required(params, "configuration_name")}
        _copy(params, body, "redirect_url")
        resp = self._call(
            "POST",
            "/{waba}/generate_payment_configuration_oauth_link",
            params,
            credentials,
            body=body,
        )
        return {
            "oauth_url": resp.get("oauth_url"),
            "expiration": resp.get("expiration"),
        }

    def _delete_payment_config(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "DELETE",
            "/{waba}/payment_configuration",
            params,
            credentials,
            body={"configuration_name": _required(params, "configuration_name")},
        )
        return {"success": bool(resp.get("success"))}

    def _get_payment_status(self, params: dict, credentials: dict) -> dict:
        reference_id = _segment(_required(params, "reference_id"), "reference_id")
        resp = self._call(
            "GET",
            f"/{{phone}}/payments/{self._config_name(params)}/{reference_id}",
            params,
            credentials,
        )
        return {"payments": resp.get("payments", [])}

    def _refund_payment(self, params: dict, credentials: dict) -> dict:
        amount = _int(_required(params, "amount_value"), "amount_value")
        if amount <= 0:
            raise ExecutionError(BAD_REQUEST, "amount_value must be positive")
        body: dict = {
            "reference_id": _required(params, "reference_id"),
            "payment_config_id": _required(params, "configuration_name"),
            "amount": {"currency": "INR", "value": str(amount), "offset": "100"},
        }
        _copy(params, body, "speed")
        # Meta has no idempotency key for refunds, so a retried POST can refund twice.
        try:
            resp = self._call(
                "POST",
                "/{phone}/payments_refund",
                params,
                credentials,
                body=body,
                retry=False,
            )
        except ExecutionError as e:
            if e.retryable and e.code != RATE_LIMITED:
                raise ExecutionError(
                    UPSTREAM_ERROR,
                    f"refund outcome unknown ({e.message}); "
                    "check get_payment_status before retrying",
                ) from e
            raise
        return {
            "refund_id": resp.get("id"),
            "status": resp.get("status"),
            "speed_processed": resp.get("speed_processed"),
        }

    # -- Analytics ------------------------------------------------------------

    def _field_analytics(
        self, field: str, params: dict, credentials: dict, filters: tuple
    ) -> dict:
        parts = [
            field,
            f"start({_int(_required(params, 'start'), 'start')})",
            f"end({_int(_required(params, 'end'), 'end')})",
            f"granularity({_required(params, 'granularity')})",
        ]
        for name in filters:
            if params.get(name):
                parts.append(f"{name}({json.dumps(params[name])})")
        resp = self._call(
            "GET", "/{waba}", params, credentials, query={"fields": ".".join(parts)}
        )
        return resp.get(field) or {}

    def _messaging_analytics(self, params: dict, credentials: dict) -> dict:
        data = self._field_analytics(
            "analytics",
            params,
            credentials,
            ("phone_numbers", "product_types", "country_codes"),
        )
        return {"analytics": data}

    def _pricing_analytics(self, params: dict, credentials: dict) -> dict:
        data = self._field_analytics(
            "pricing_analytics",
            params,
            credentials,
            (
                "phone_numbers",
                "country_codes",
                "metric_types",
                "pricing_types",
                "pricing_categories",
                "dimensions",
            ),
        )
        return {"pricing_analytics": data.get("data", [])}

    def _call_analytics(self, params: dict, credentials: dict) -> dict:
        data = self._field_analytics(
            "call_analytics",
            params,
            credentials,
            (
                "phone_numbers",
                "country_codes",
                "directions",
                "dimensions",
                "metric_types",
            ),
        )
        return {"call_analytics": data}

    def _edge_analytics(
        self, edge: str, id_param: str, params: dict, credentials: dict, extra=()
    ) -> dict:
        ids = _required(params, id_param)
        if not isinstance(ids, list) or not ids:
            raise ExecutionError(BAD_REQUEST, f"{id_param} must be a non-empty array")
        query = {
            "start": str(_required(params, "start")),
            "end": str(_required(params, "end")),
            "granularity": params.get("granularity") or "DAILY",
            id_param: json.dumps([str(i) for i in ids]),
        }
        if params.get("metric_types"):
            query["metric_types"] = json.dumps(params["metric_types"])
        for name in extra:
            if name in params and params[name] not in (None, ""):
                value = params[name]
                query[name] = (
                    ("true" if value else "false")
                    if isinstance(value, bool)
                    else str(value)
                )
        resp = self._call("GET", f"/{{waba}}/{edge}", params, credentials, query=query)
        return {edge: resp.get("data", []), "paging": _paging(resp)}

    def _template_analytics(self, params: dict, credentials: dict) -> dict:
        return self._edge_analytics(
            "template_analytics",
            "template_ids",
            params,
            credentials,
            extra=("product_type", "use_waba_timezone"),
        )

    def _template_group_analytics(self, params: dict, credentials: dict) -> dict:
        return self._edge_analytics(
            "template_group_analytics",
            "template_group_ids",
            params,
            credentials,
            extra=("use_waba_timezone",),
        )

    def _group_analytics(self, params: dict, credentials: dict) -> dict:
        if not params.get("metric_types"):
            raise ExecutionError(
                BAD_REQUEST, "missing required parameter: metric_types"
            )
        return self._edge_analytics("group_analytics", "group_ids", params, credentials)

    # -- Flows ----------------------------------------------------------------

    def _list_flows(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, default_limit=25, max_limit=100)
        _copy(params, query, "fields")
        resp = self._call("GET", "/{waba}/flows", params, credentials, query=query)
        return {"flows": resp.get("data", []), "paging": _paging(resp)}

    def _create_flow(self, params: dict, credentials: dict) -> dict:
        body: dict = {
            "name": _required(params, "name"),
            "categories": _required(params, "categories"),
        }
        _copy(params, body, "clone_flow_id", "endpoint_uri", "flow_json")
        if params.get("publish"):
            body["publish"] = True
        resp = self._call("POST", "/{waba}/flows", params, credentials, body=body)
        return {
            "flow_id": resp.get("id"),
            "success": bool(resp.get("id")),
            "validation_errors": resp.get("validation_errors", []),
        }

    def _flow_id(self, params: dict) -> str:
        return _segment(_required(params, "flow_id"), "flow_id")

    def _get_flow(self, params: dict, credentials: dict) -> dict:
        query = {
            "fields": params.get("fields")
            or "id,name,categories,preview,status,validation_errors,json_version,"
            "data_api_version,endpoint_uri,health_status"
        }
        resp = self._call(
            "GET", f"/{self._flow_id(params)}", params, credentials, query=query
        )
        return {"flow": resp}

    def _get_flow_metrics(self, params: dict, credentials: dict) -> dict:
        parts = [
            "metric",
            f"name({_required(params, 'metric_name')})",
            f"granularity({_required(params, 'granularity')})",
        ]
        for name in ("since", "until"):
            if params.get(name):
                parts.append(f"{name}({params[name]})")
        resp = self._call(
            "GET",
            f"/{self._flow_id(params)}",
            params,
            credentials,
            query={"fields": ".".join(parts)},
        )
        return {"metric": resp.get("metric", {})}

    def _update_flow_metadata(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        _copy(params, body, "name", "categories", "endpoint_uri")
        if not body:
            raise ExecutionError(BAD_REQUEST, "no flow fields to update")
        resp = self._call(
            "POST", f"/{self._flow_id(params)}", params, credentials, body=body
        )
        return {"success": bool(resp.get("success"))}

    def _delete_flow(self, params: dict, credentials: dict) -> dict:
        resp = self._call("DELETE", f"/{self._flow_id(params)}", params, credentials)
        return {"success": bool(resp.get("success"))}

    def _publish_flow(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "POST", f"/{self._flow_id(params)}/publish", params, credentials
        )
        return {"success": bool(resp.get("success"))}

    def _deprecate_flow(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "POST", f"/{self._flow_id(params)}/deprecate", params, credentials
        )
        return {"success": bool(resp.get("success"))}

    def _list_flow_assets(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "GET", f"/{self._flow_id(params)}/assets", params, credentials
        )
        return {"assets": resp.get("data", []), "paging": _paging(resp)}

    def _update_flow_json(self, params: dict, credentials: dict) -> dict:
        flow_id = self._flow_id(params)
        flow_json = _required(params, "flow_json")
        if not isinstance(flow_json, str):
            flow_json = json.dumps(flow_json)
        http, h, _, api_version = self._http(params, credentials, require_phone=False)
        body, content_type = _multipart(
            [("name", "flow.json"), ("asset_type", "FLOW_JSON")],
            ("file", "flow.json", "application/json", flow_json.encode()),
        )
        resp = http.post(
            f"/{api_version}/{flow_id}/assets",
            data=body,
            headers={**h, "Content-Type": content_type},
        ).json()
        if "error" in resp:
            raise ExecutionError(
                UPSTREAM_ERROR, f"whatsapp error: {resp['error'].get('message')}"
            )
        return {
            "success": bool(resp.get("success")),
            "validation_errors": resp.get("validation_errors", []),
        }

    def _migrate_flows(self, params: dict, credentials: dict) -> dict:
        body: dict = {"source_waba_id": _required(params, "source_waba_id")}
        _copy(params, body, "source_flow_names")
        resp = self._call(
            "POST", "/{waba}/migrate_flows", params, credentials, body=body
        )
        return {
            "migrated_flows": resp.get("migrated_flows", []),
            "failed_flows": resp.get("failed_flows", []),
        }

    # -- Groups ---------------------------------------------------------------

    def _group_id(self, params: dict) -> str:
        return _segment(_required(params, "group_id"), "group_id")

    def _create_group(self, params: dict, credentials: dict) -> dict:
        body = {
            "messaging_product": "whatsapp",
            "subject": _required(params, "subject"),
        }
        _copy(params, body, "description", "join_approval_mode")
        resp = self._call("POST", "/{phone}/groups", params, credentials, body=body)
        return {"group_id": resp.get("id")}

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, default_limit=25, max_limit=1024)
        resp = self._call("GET", "/{phone}/groups", params, credentials, query=query)
        data = resp.get("data")
        groups = data.get("groups", []) if isinstance(data, dict) else data or []
        return {"groups": groups, "paging": _paging(resp)}

    def _get_group(self, params: dict, credentials: dict) -> dict:
        query = {
            "fields": params.get("fields")
            or "subject,description,suspended,creation_timestamp,participants,"
            "total_participant_count,join_approval_mode"
        }
        resp = self._call(
            "GET", f"/{self._group_id(params)}", params, credentials, query=query
        )
        return {"group": resp}

    def _update_group(self, params: dict, credentials: dict) -> dict:
        body: dict = {"messaging_product": "whatsapp"}
        _copy(params, body, "subject", "description")
        if len(body) == 1:
            raise ExecutionError(BAD_REQUEST, "provide subject or description")
        resp = self._call(
            "POST", f"/{self._group_id(params)}", params, credentials, body=body
        )
        return {"success": _accepted(resp)}

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        resp = self._call("DELETE", f"/{self._group_id(params)}", params, credentials)
        return {"success": bool(resp.get("success"))}

    def _get_group_invite_link(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "GET", f"/{self._group_id(params)}/invite_link", params, credentials
        )
        return {"invite_link": resp.get("invite_link")}

    def _reset_group_invite_link(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "POST",
            f"/{self._group_id(params)}/invite_link",
            params,
            credentials,
            body={"messaging_product": "whatsapp"},
        )
        return {"invite_link": resp.get("invite_link")}

    def _delete_group_invite_link(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "DELETE",
            f"/{self._group_id(params)}/invite_link",
            params,
            credentials,
            body={"messaging_product": "whatsapp"},
        )
        return {"success": bool(resp.get("success"))}

    def _set_group_picture(self, params: dict, credentials: dict) -> dict:
        group_id = self._group_id(params)
        data = _b64decode(_required(params, "content_b64"))
        if len(data) > _GROUP_PICTURE_MAX_BYTES:
            raise ExecutionError(BAD_REQUEST, "group picture must be 5 MB or smaller")
        http, h, _, api_version = self._http(params, credentials, require_phone=False)
        body, content_type = _multipart(
            [("messaging_product", "whatsapp")],
            ("file", "picture.jpg", "image/jpeg", data),
        )
        raw = http.post(
            f"/{api_version}/{group_id}",
            data=body,
            headers={**h, "Content-Type": content_type},
        )
        resp = raw.json() if raw.content else {}
        if "error" in resp:
            raise ExecutionError(
                UPSTREAM_ERROR, f"whatsapp error: {resp['error'].get('message')}"
            )
        return {"success": _accepted(resp)}

    def _remove_group_participants(self, params: dict, credentials: dict) -> dict:
        users = _required(params, "participants")
        if not isinstance(users, list) or not 1 <= len(users) <= 8:
            raise ExecutionError(BAD_REQUEST, "participants must hold 1 to 8 users")
        resp = self._call(
            "DELETE",
            f"/{self._group_id(params)}/participants",
            params,
            credentials,
            body={
                "messaging_product": "whatsapp",
                "participants": [{"user": str(u)} for u in users],
            },
        )
        return {"success": _accepted(resp)}

    def _list_join_requests(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, default_limit=25, max_limit=100)
        resp = self._call(
            "GET",
            f"/{self._group_id(params)}/join_requests",
            params,
            credentials,
            query=query,
        )
        return {"join_requests": resp.get("data", []), "paging": _paging(resp)}

    def _join_request_body(self, params: dict) -> dict:
        ids = _required(params, "join_request_ids")
        if not isinstance(ids, list) or not ids:
            raise ExecutionError(
                BAD_REQUEST, "join_request_ids must be a non-empty array"
            )
        return {"messaging_product": "whatsapp", "join_requests": [str(i) for i in ids]}

    def _approve_join_requests(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "POST",
            f"/{self._group_id(params)}/join_requests",
            params,
            credentials,
            body=self._join_request_body(params),
        )
        return {
            "approved_join_requests": resp.get("approved_join_requests", []),
            "failed_join_requests": resp.get("failed_join_requests", []),
        }

    def _reject_join_requests(self, params: dict, credentials: dict) -> dict:
        resp = self._call(
            "DELETE",
            f"/{self._group_id(params)}/join_requests",
            params,
            credentials,
            body=self._join_request_body(params),
        )
        return {
            "rejected_join_requests": resp.get("rejected_join_requests", []),
            "failed_join_requests": resp.get("failed_join_requests", []),
        }


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _int(value: Any, name: str) -> int:
    if isinstance(value, bool):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer")
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str) and _INT_RE.match(value.strip()):
        return int(value)
    raise ExecutionError(BAD_REQUEST, f"{name} must be an integer")


def _clamp(value, low: int, high: int, name: str = "limit") -> int:
    n = _int(value, name) if value is not None else low
    return max(low, min(n, high))


def _segment(value: Any, name: str) -> str:
    text = str(value)
    if not _SEGMENT_RE.match(text) or text in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}: {text!r}")
    return text


def _waba_id(params: dict, credentials: dict) -> str:
    waba_id = (
        params.get("waba_id")
        or credentials.get("waba_id")
        or credentials.get("business_account_id")
    )
    if not waba_id:
        raise ExecutionError(BAD_REQUEST, "waba_id required (in credentials or params)")
    return _segment(waba_id, "waba_id")


def _copy(src: dict, dst: dict, *keys: str) -> None:
    for key in keys:
        if key in src and src[key] not in (None, ""):
            dst[key] = src[key]


def _pin(params: dict) -> str:
    pin = str(_required(params, "pin"))
    if not re.fullmatch(r"\d{6}", pin):
        raise ExecutionError(BAD_REQUEST, "pin must be 6 digits")
    return pin


def _welcome_sequence(params: dict) -> dict:
    sequence: dict = {}
    _copy(params, sequence, "text")
    if params.get("prefilled_message"):
        sequence["autofill_message"] = {"content": params["prefilled_message"]}
    ice_breakers = params.get("ice_breakers")
    if ice_breakers:
        if not isinstance(ice_breakers, list) or len(ice_breakers) > 3:
            raise ExecutionError(BAD_REQUEST, "ice_breakers must hold up to 3 items")
        sequence["ice_breakers"] = [{"title": str(t)} for t in ice_breakers]
    return sequence


def _decode_sequence(row: dict) -> dict:
    raw = row.get("welcome_message_sequence")
    if isinstance(raw, str):
        try:
            return {**row, "welcome_message_sequence": json.loads(raw)}
        except ValueError:
            return row
    return row


def _accepted(resp: dict) -> bool:
    """Group writes with no documented response body: an empty 200 means accepted."""
    return not resp or bool(resp.get("success"))


def _csv(value: Any) -> str:
    return ",".join(value) if isinstance(value, list) else str(value)


def _page_query(params: dict, *, default_limit: int, max_limit: int) -> dict:
    query = {"limit": str(_clamp(params.get("limit", default_limit), 1, max_limit))}
    _copy(params, query, "after", "before")
    return query


def _paging(resp: dict) -> dict:
    paging = resp.get("paging") or {}
    cursors = paging.get("cursors") or {}
    return {
        "before": cursors.get("before"),
        "after": cursors.get("after"),
        "next": paging.get("next"),
        "previous": paging.get("previous"),
    }


def _b64decode(value: str) -> bytes:
    try:
        return base64.b64decode(value, validate=True)
    except Exception as e:
        raise ExecutionError(BAD_REQUEST, f"invalid base64 content: {e}") from e


def _multipart(
    fields: list[tuple[str, str]], file: tuple[str, str, str, bytes]
) -> tuple[bytes, str]:
    boundary = "----constellationboundary"
    body = b""
    for name, value in fields:
        body += (
            f"--{boundary}\r\n".encode()
            + f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode()
            + value.encode()
            + b"\r\n"
        )
    field, filename, mime_type, data = file
    body += (
        f"--{boundary}\r\n".encode()
        + f'Content-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'.encode()
        + f"Content-Type: {mime_type}\r\n\r\n".encode()
        + data
        + f"\r\n--{boundary}--".encode()
    )
    return body, f"multipart/form-data; boundary={boundary}"
