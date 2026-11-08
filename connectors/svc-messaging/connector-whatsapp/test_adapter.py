"""Tests for the WhatsApp Cloud API adapter."""

import base64
import json

import pytest
from clawband_connector import (
    BAD_REQUEST,
    RATE_LIMITED,
    ExecutionError,
    HTTPClient,
    UPSTREAM_ERROR,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import API_HOST, DEFAULT_API_VERSION, WhatsAppAdapter
from capabilities import CAPABILITIES


_WA_NON_DESTRUCTIVE_WRITES = {
    "whatsapp.mark_read",
    "whatsapp.upload_media",
    "whatsapp.send_typing_indicator",
}
_READ_PREFIXES = ("whatsapp.get_", "whatsapp.list_", "whatsapp.compare_")
_READ_EXTRA = {"whatsapp.preview_authentication_templates"}


def _is_read(capability_id: str) -> bool:
    return capability_id.startswith(_READ_PREFIXES) or capability_id in _READ_EXTRA


class TestSpecAudit:
    def test_destructive_flag_matches_spec(self):
        for cap in CAPABILITIES:
            cid = cap["capability_id"]
            expected = not _is_read(cid) and cid not in _WA_NON_DESTRUCTIVE_WRITES
            assert bool(cap.get("destructive")) is expected, (
                f"{cid}: destructive mismatch"
            )

    def test_every_capability_has_a_handler(self):
        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as e:
                assert "unknown capability" not in e.message, cap["capability_id"]

    def test_every_capability_in_one_scope_option(self):
        from capabilities import _SCOPE_OPTIONS

        counts: dict = {}
        for opt in _SCOPE_OPTIONS:
            for cid in opt["capabilities"]:
                counts[cid] = counts.get(cid, 0) + 1
        for cap in CAPABILITIES:
            assert counts.get(cap["capability_id"]) == 1, cap["capability_id"]

    def test_required_scopes_are_meta_permissions(self):
        allowed = {
            "whatsapp_business_messaging",
            "whatsapp_business_management",
            "whatsapp_business_manage_events",
            "catalog_management",
        }
        for cap in CAPABILITIES:
            assert cap["required_scopes"], cap["capability_id"]
            assert set(cap["required_scopes"]) <= allowed, cap["capability_id"]

    def test_param_descriptions_are_ui_copy(self):
        def walk(node, owner):
            if isinstance(node, dict):
                desc = node.get("description")
                if isinstance(desc, str):
                    assert len(desc) <= 100, (owner, desc)
                    assert "\u2014" not in desc and "\u2013" not in desc, (owner, desc)
                for v in node.values():
                    walk(v, owner)

        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"]["properties"].items():
                assert prop.get("description"), f"{cap['capability_id']}.{name}"
            walk(cap["parameter_schema"], cap["capability_id"])

    def test_zero_param_writes_reject_empty_params_before_http(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        for cap in CAPABILITIES:
            cid = cap["capability_id"]
            if _is_read(cid) or cap["parameter_schema"].get("required"):
                continue
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cid, {}, _credentials(waba_id="WABA1"))
            assert exc.value.code == BAD_REQUEST, cid
        assert session.request.call_count == 0

    def test_x_enum_from_targets_known(self):
        known = {c["capability_id"] for c in CAPABILITIES}

        def walk(node):
            if isinstance(node, dict):
                target = node.get("x-enum-from")
                if isinstance(target, str):
                    assert target in known, f"unknown x-enum-from target: {target}"
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for item in node:
                    walk(item)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"])


def _adapter_with(session) -> WhatsAppAdapter:
    adapter = WhatsAppAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_HOST, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {"access_token": "TOK", "phone_number_id": "PHID"}
    base.update(overrides)
    return base


# ---- send_text --------------------------------------------------------------


class TestSendText:
    def test_basic(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "messaging_product": "whatsapp",
                        "messages": [{"id": "wamid.XXX"}],
                        "contacts": [{"input": "+15551234", "wa_id": "15551234"}],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "whatsapp.send_text",
            {"to": "15551234", "text": "hi"},
            _credentials(),
        )
        assert result["messages"][0]["id"] == "wamid.XXX"
        url = session.request.call_args.args[1]
        assert f"/{DEFAULT_API_VERSION}/PHID/messages" in url
        body = session.request.call_args.kwargs["json"]
        assert body["text"]["body"] == "hi"
        assert body["type"] == "text"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"

    def test_preview_url(self):
        session = fake_session([FakeResponse(200, json_body={"messages": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "whatsapp.send_text",
            {"to": "1", "text": "https://x.com", "preview_url": True},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["text"]["preview_url"] is True

    def test_missing_phone_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.send_text",
                {"to": "1", "text": "x"},
                {"access_token": "T"},
            )
        assert exc.value.code == BAD_REQUEST

    def test_error_response(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"error": {"message": "rate limit"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.send_text",
                {"to": "1", "text": "x"},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR


# ---- send_template / send_image / mark_read --------------------------------


class TestOtherSends:
    def test_template(self):
        session = fake_session([FakeResponse(200, json_body={"messages": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "whatsapp.send_template",
            {"to": "1", "template_name": "hello_world", "language": "en"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["template"]["name"] == "hello_world"
        assert body["template"]["language"] == {"code": "en"}

    def test_image_with_link(self):
        session = fake_session([FakeResponse(200, json_body={"messages": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "whatsapp.send_image",
            {"to": "1", "link": "https://x.com/a.jpg", "caption": "look"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["image"] == {"link": "https://x.com/a.jpg", "caption": "look"}

    def test_image_with_id(self):
        session = fake_session([FakeResponse(200, json_body={"messages": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "whatsapp.send_image",
            {"to": "1", "id": "MID"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["image"] == {"id": "MID"}

    def test_image_requires_source(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.send_image",
                {"to": "1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_mark_read(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "messages": []})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "whatsapp.mark_read",
            {"message_id": "wamid.X"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["status"] == "read"
        assert body["message_id"] == "wamid.X"


# ---- media -----------------------------------------------------------------


class TestMedia:
    def test_upload(self):
        session = fake_session([FakeResponse(200, json_body={"id": "MID"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "whatsapp.upload_media",
            {
                "content_b64": base64.b64encode(b"PNG").decode(),
                "mime_type": "image/png",
                "filename": "photo.png",
            },
            _credentials(),
        )
        assert result["media_id"] == "MID"
        kwargs = session.request.call_args.kwargs
        assert kwargs["headers"]["Content-Type"].startswith("multipart/form-data")
        assert b"photo.png" in kwargs["data"]
        assert b"PNG" in kwargs["data"]

    def test_upload_invalid_b64(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.upload_media",
                {"content_b64": "!!!", "mime_type": "image/png"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_media_url(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "url": "https://lookaside.fbsbx.com/x",
                        "mime_type": "image/png",
                        "sha256": "abc",
                        "file_size": 1234,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "whatsapp.get_media_url",
            {"media_id": "MID"},
            _credentials(),
        )
        assert result["url"].startswith("https://lookaside")
        assert result["mime_type"] == "image/png"


# ---- profile ---------------------------------------------------------------


class TestProfile:
    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [{"about": "We are open!", "vertical": "RETAIL"}]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("whatsapp.get_business_profile", {}, _credentials())
        assert result["profile"]["vertical"] == "RETAIL"


# ---- templates -------------------------------------------------------------


class TestListTemplates:
    def test_basic(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "tmpl-1",
                                "name": "hello_world",
                                "language": "en_US",
                                "status": "APPROVED",
                                "category": "UTILITY",
                                "components": [{"type": "BODY", "text": "hi"}],
                            }
                        ],
                        "paging": {
                            "cursors": {"before": "B", "after": "A"},
                            "next": "https://graph.facebook.com/next",
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "whatsapp.list_templates",
            {"status": "APPROVED", "limit": 10},
            _credentials(waba_id="WABA1"),
        )
        assert result["templates"][0]["name"] == "hello_world"
        assert result["paging"]["after"] == "A"
        url = session.request.call_args.args[1]
        assert f"/{DEFAULT_API_VERSION}/WABA1/message_templates" in url
        params = session.request.call_args.kwargs["params"]
        assert params["status"] == "APPROVED"
        assert params["limit"] == "10"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"

    def test_waba_id_from_params(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "whatsapp.list_templates",
            {"waba_id": "WABA2"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/WABA2/message_templates" in url

    def test_missing_waba_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("whatsapp.list_templates", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_error_response(self):
        session = fake_session(
            [FakeResponse(200, json_body={"error": {"message": "perm denied"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.list_templates", {}, _credentials(waba_id="WABA1")
            )
        assert exc.value.code == UPSTREAM_ERROR


# ---- request/response table for the expanded surface ------------------------

_V = f"/{DEFAULT_API_VERSION}"

# (capability, params, response body, method, path, query subset, json subset,
#  result subset)
_CASES = [
    (
        "whatsapp.send_audio",
        {"to": "1", "id": "MID"},
        {"messages": [{"id": "wamid.A"}]},
        "POST",
        "/PHID/messages",
        None,
        {"type": "audio", "audio": {"id": "MID"}},
        {"messages": [{"id": "wamid.A"}]},
    ),
    (
        "whatsapp.send_video",
        {"to": "1", "link": "https://x/v.mp4", "caption": "c"},
        {"messages": []},
        "POST",
        "/PHID/messages",
        None,
        {"type": "video", "video": {"link": "https://x/v.mp4", "caption": "c"}},
        {"messages": []},
    ),
    (
        "whatsapp.send_document",
        {"to": "1", "id": "MID", "filename": "a.pdf", "caption": "c"},
        {"messages": []},
        "POST",
        "/PHID/messages",
        None,
        {"document": {"id": "MID", "filename": "a.pdf", "caption": "c"}},
        {},
    ),
    (
        "whatsapp.send_sticker",
        {"to": "1", "link": "https://x/s.webp", "caption": "ignored"},
        {"messages": []},
        "POST",
        "/PHID/messages",
        None,
        {"type": "sticker", "sticker": {"link": "https://x/s.webp"}},
        {},
    ),
    (
        "whatsapp.send_location",
        {"to": "1", "latitude": 1.5, "longitude": 2.5, "name": "HQ"},
        {"messages": []},
        "POST",
        "/PHID/messages",
        None,
        {
            "type": "location",
            "location": {"latitude": 1.5, "longitude": 2.5, "name": "HQ"},
        },
        {},
    ),
    (
        "whatsapp.send_contacts",
        {"to": "1", "contacts": [{"name": {"formatted_name": "Ann"}}]},
        {"messages": []},
        "POST",
        "/PHID/messages",
        None,
        {"type": "contacts", "contacts": [{"name": {"formatted_name": "Ann"}}]},
        {},
    ),
    (
        "whatsapp.send_reaction",
        {"to": "1", "message_id": "wamid.X", "emoji": "\U0001f44d"},
        {"messages": []},
        "POST",
        "/PHID/messages",
        None,
        {
            "type": "reaction",
            "reaction": {"message_id": "wamid.X", "emoji": "\U0001f44d"},
        },
        {},
    ),
    (
        "whatsapp.send_list",
        {
            "to": "1",
            "body_text": "Pick",
            "button_text": "Options",
            "sections": [{"title": "S", "rows": [{"id": "r1", "title": "R"}]}],
        },
        {"messages": []},
        "POST",
        "/PHID/messages",
        None,
        {
            "type": "interactive",
            "interactive": {
                "type": "list",
                "body": {"text": "Pick"},
                "action": {
                    "button": "Options",
                    "sections": [{"title": "S", "rows": [{"id": "r1", "title": "R"}]}],
                },
            },
        },
        {},
    ),
    (
        "whatsapp.send_cta_url",
        {"to": "1", "body_text": "Go", "display_text": "Open", "url": "https://x"},
        {"messages": []},
        "POST",
        "/PHID/messages",
        None,
        {
            "interactive": {
                "type": "cta_url",
                "body": {"text": "Go"},
                "action": {
                    "name": "cta_url",
                    "parameters": {"display_text": "Open", "url": "https://x"},
                },
            }
        },
        {},
    ),
    (
        "whatsapp.send_location_request",
        {"to": "1", "body_text": "Where are you?"},
        {"messages": []},
        "POST",
        "/PHID/messages",
        None,
        {
            "interactive": {
                "type": "location_request_message",
                "body": {"text": "Where are you?"},
                "action": {"name": "send_location"},
            }
        },
        {},
    ),
    (
        "whatsapp.send_interactive",
        {
            "to": "1",
            "interactive": {
                "type": "product",
                "action": {"catalog_id": "C", "product_retailer_id": "P"},
            },
        },
        {"messages": []},
        "POST",
        "/PHID/messages",
        None,
        {
            "type": "interactive",
            "interactive": {
                "type": "product",
                "action": {"catalog_id": "C", "product_retailer_id": "P"},
            },
        },
        {},
    ),
    (
        "whatsapp.send_typing_indicator",
        {"message_id": "wamid.X"},
        {"success": True},
        "POST",
        "/PHID/messages",
        None,
        {
            "status": "read",
            "message_id": "wamid.X",
            "typing_indicator": {"type": "text"},
        },
        {"success": True},
    ),
    (
        "whatsapp.send_marketing_template",
        {
            "to": "1",
            "template_name": "promo",
            "language": "en",
            "product_policy": "STRICT",
            "message_activity_sharing": False,
        },
        {"messages": [{"id": "wamid.M", "message_status": "accepted"}]},
        "POST",
        "/PHID/marketing_messages",
        None,
        {
            "type": "template",
            "recipient_type": "individual",
            "template": {"name": "promo", "language": {"code": "en"}},
            "product_policy": "STRICT",
            "message_activity_sharing": False,
        },
        {"messages": [{"id": "wamid.M", "message_status": "accepted"}]},
    ),
    (
        "whatsapp.delete_media",
        {"media_id": "MID", "phone_number_id": "PHID"},
        {"success": True},
        "DELETE",
        "/MID",
        {"phone_number_id": "PHID"},
        None,
        {"success": True},
    ),
    (
        "whatsapp.list_phone_numbers",
        {"limit": 5, "sort": "creation_time.desc", "account_mode": "LIVE"},
        {
            "data": [{"id": "PH1", "display_phone_number": "+1 555"}],
            "paging": {"cursors": {"after": "A"}},
        },
        "GET",
        "/WABA1/phone_numbers",
        {
            "limit": "5",
            "sort": "creation_time.desc",
            "filtering": '[{"field": "account_mode", "operator": "EQUAL", '
            '"value": "LIVE"}]',
        },
        None,
        {
            "phone_numbers": [{"id": "PH1", "display_phone_number": "+1 555"}],
            "paging": {"before": None, "after": "A", "next": None, "previous": None},
        },
    ),
    (
        "whatsapp.add_phone_number",
        {"cc": "1", "phone_number": "5551234", "verified_name": "Shop"},
        {"id": "PH2"},
        "POST",
        "/WABA1/phone_numbers",
        None,
        {"cc": "1", "phone_number": "5551234", "verified_name": "Shop"},
        {"phone_number_id": "PH2"},
    ),
    (
        "whatsapp.get_phone_number",
        {"fields": "throughput,status"},
        {"id": "PHID", "status": "CONNECTED"},
        "GET",
        "/PHID",
        {"fields": "throughput,status"},
        None,
        {"phone_number": {"id": "PHID", "status": "CONNECTED"}},
    ),
    (
        "whatsapp.set_two_step_pin",
        {"pin": "123456"},
        {"success": True},
        "POST",
        "/PHID",
        None,
        {"pin": "123456"},
        {"success": True},
    ),
    (
        "whatsapp.request_display_name_change",
        {"new_display_name": "Lucky Shrub"},
        {"success": True},
        "POST",
        "/PHID",
        {"new_display_name": "Lucky Shrub"},
        None,
        {"success": True},
    ),
    (
        "whatsapp.set_phone_webhook_override",
        {"override_callback_uri": "https://hook", "verify_token": "vt"},
        {"success": True},
        "POST",
        "/PHID",
        None,
        {
            "webhook_configuration": {
                "override_callback_uri": "https://hook",
                "verify_token": "vt",
            }
        },
        {"success": True},
    ),
    (
        "whatsapp.request_verification_code",
        {"code_method": "SMS", "language": "en"},
        {"success": True},
        "POST",
        "/PHID/request_code",
        {"code_method": "SMS", "language": "en"},
        None,
        {"success": True},
    ),
    (
        "whatsapp.verify_code",
        {"code": "000000"},
        {"success": True},
        "POST",
        "/PHID/verify_code",
        None,
        {"code": "000000"},
        {"success": True},
    ),
    (
        "whatsapp.register_phone_number",
        {"pin": "123456", "data_localization_region": "DE"},
        {"success": True},
        "POST",
        "/PHID/register",
        None,
        {
            "messaging_product": "whatsapp",
            "pin": "123456",
            "data_localization_region": "DE",
        },
        {"success": True},
    ),
    (
        "whatsapp.deregister_phone_number",
        {"phone_number_id": "PHID"},
        {"success": True},
        "POST",
        "/PHID/deregister",
        None,
        {},
        {"success": True},
    ),
    (
        "whatsapp.update_phone_settings",
        {"user_identity_change": {"enable_identity_key_check": True}},
        {"success": True},
        "POST",
        "/PHID/settings",
        None,
        {"user_identity_change": {"enable_identity_key_check": True}},
        {"success": True},
    ),
    (
        "whatsapp.get_conversational_automation",
        {},
        {"conversational_automation": {"prompts": ["Hi"]}, "id": "PHID"},
        "GET",
        "/PHID",
        {"fields": "conversational_automation"},
        None,
        {"conversational_automation": {"prompts": ["Hi"]}},
    ),
    (
        "whatsapp.update_conversational_automation",
        {
            "enable_welcome_message": True,
            "prompts": ["Book a table"],
            "commands": [{"command_name": "menu", "command_description": "Menu"}],
        },
        {"success": True},
        "POST",
        "/PHID/conversational_automation",
        None,
        {
            "enable_welcome_message": True,
            "prompts": ["Book a table"],
            "commands": [{"command_name": "menu", "command_description": "Menu"}],
        },
        {"success": True},
    ),
    (
        "whatsapp.update_business_profile",
        {"about": "Open late", "websites": ["https://x"]},
        {"success": True},
        "POST",
        "/PHID/whatsapp_business_profile",
        None,
        {
            "messaging_product": "whatsapp",
            "about": "Open late",
            "websites": ["https://x"],
        },
        {"success": True},
    ),
    (
        "whatsapp.get_official_business_account",
        {},
        {"id": "PHID", "oba_status": "NOT_STARTED"},
        "GET",
        "/PHID/official_business_account",
        None,
        None,
        {"official_business_account": {"id": "PHID", "oba_status": "NOT_STARTED"}},
    ),
    (
        "whatsapp.request_official_business_account",
        {
            "business_website_url": "https://x",
            "primary_country_of_operation": "US",
            "supporting_links": ["https://a"] * 5,
        },
        {"success": True, "tracking_id": "T1"},
        "POST",
        "/PHID/official_business_account",
        None,
        {
            "business_website_url": "https://x",
            "primary_country_of_operation": "US",
            "supporting_links": ["https://a"] * 5,
        },
        {"success": True, "tracking_id": "T1"},
    ),
    (
        "whatsapp.get_commerce_settings",
        {},
        {"data": [{"is_cart_enabled": True, "id": "C1"}]},
        "GET",
        "/PHID/whatsapp_commerce_settings",
        None,
        None,
        {"commerce_settings": {"is_cart_enabled": True, "id": "C1"}},
    ),
    (
        "whatsapp.update_commerce_settings",
        {"is_cart_enabled": False},
        {"success": True},
        "POST",
        "/PHID/whatsapp_commerce_settings",
        {"is_cart_enabled": "false"},
        None,
        {"success": True},
    ),
    (
        "whatsapp.get_business_compliance_info",
        {},
        {"data": [{"entity_name": "Shop Pvt Ltd"}]},
        "GET",
        "/PHID/business_compliance_info",
        None,
        None,
        {"compliance_info": {"entity_name": "Shop Pvt Ltd"}},
    ),
    (
        "whatsapp.update_business_compliance_info",
        {
            "entity_name": "Shop",
            "entity_type": "OTHER",
            "entity_type_custom": "Trust",
            "grievance_officer_details": {"name": "A", "email": "a@x"},
            "customer_care_details": {"email": "c@x"},
        },
        {"success": True},
        "POST",
        "/PHID/business_compliance_info",
        None,
        {
            "messaging_product": "whatsapp",
            "entity_type": "OTHER",
            "entity_type_custom": "Trust",
            "customer_care_details": {"email": "c@x"},
        },
        {"success": True},
    ),
    (
        "whatsapp.get_business_encryption",
        {},
        {
            "data": [
                {
                    "business_public_key": "PEM",
                    "business_public_key_signature_status": "VALID",
                }
            ]
        },
        "GET",
        "/PHID/whatsapp_business_encryption",
        None,
        None,
        {
            "encryption": {
                "business_public_key": "PEM",
                "business_public_key_signature_status": "VALID",
            }
        },
    ),
    (
        "whatsapp.set_business_public_key",
        {"business_public_key": "-----BEGIN PUBLIC KEY-----"},
        {"success": True},
        "POST",
        "/PHID/whatsapp_business_encryption",
        None,
        {"business_public_key": "-----BEGIN PUBLIC KEY-----"},
        {"success": True},
    ),
    (
        "whatsapp.get_health_status",
        {"node_id": "WABA9"},
        {"health_status": {"can_send_message": "AVAILABLE"}, "id": "WABA9"},
        "GET",
        "/WABA9",
        {"fields": "health_status"},
        None,
        {"health_status": {"can_send_message": "AVAILABLE"}},
    ),
    (
        "whatsapp.get_call_permissions",
        {"user_wa_id": "15551234"},
        {"permission": {"status": "granted"}, "actions": []},
        "GET",
        "/PHID/call_permissions",
        {"user_wa_id": "15551234"},
        None,
        {"permission": {"status": "granted"}, "actions": []},
    ),
    (
        "whatsapp.list_blocked_users",
        {"limit": 10},
        {"data": [{"wa_id": "1"}], "paging": {"cursors": {"after": "A"}}},
        "GET",
        "/PHID/block_users",
        {"limit": "10"},
        None,
        {"blocked_users": [{"wa_id": "1"}]},
    ),
    (
        "whatsapp.block_users",
        {"users": ["15551234"]},
        {"block_users": {"added_users": [{"input": "15551234", "wa_id": "15551234"}]}},
        "POST",
        "/PHID/block_users",
        None,
        {"messaging_product": "whatsapp", "block_users": [{"user": "15551234"}]},
        {"added_users": [{"input": "15551234", "wa_id": "15551234"}]},
    ),
    (
        "whatsapp.unblock_users",
        {"users": ["15551234"]},
        {"block_users": {"removed_users": [{"input": "15551234"}]}},
        "DELETE",
        "/PHID/block_users",
        None,
        {"block_users": [{"user": "15551234"}]},
        {"removed_users": [{"input": "15551234"}]},
    ),
    (
        "whatsapp.list_qr_codes",
        {},
        {"data": [{"code": "Q1", "prefilled_message": "hi"}]},
        "GET",
        "/PHID/message_qrdls",
        None,
        None,
        {"qr_codes": [{"code": "Q1", "prefilled_message": "hi"}]},
    ),
    (
        "whatsapp.get_qr_code",
        {"code": "Q1"},
        {"data": [{"code": "Q1", "deep_link_url": "https://wa.me/message/Q1"}]},
        "GET",
        "/PHID/message_qrdls/Q1",
        None,
        None,
        {"qr_code": {"code": "Q1", "deep_link_url": "https://wa.me/message/Q1"}},
    ),
    (
        "whatsapp.create_qr_code",
        {"prefilled_message": "Hello", "generate_qr_image": "SVG"},
        {"code": "Q2", "qr_image_url": "https://img"},
        "POST",
        "/PHID/message_qrdls",
        None,
        {"prefilled_message": "Hello", "generate_qr_image": "SVG"},
        {"qr_code": {"code": "Q2", "qr_image_url": "https://img"}},
    ),
    (
        "whatsapp.update_qr_code",
        {"code": "Q2", "prefilled_message": "Bye"},
        {"code": "Q2", "prefilled_message": "Bye"},
        "POST",
        "/PHID/message_qrdls",
        None,
        {"code": "Q2", "prefilled_message": "Bye"},
        {"qr_code": {"code": "Q2", "prefilled_message": "Bye"}},
    ),
    (
        "whatsapp.delete_qr_code",
        {"code": "Q2"},
        {"success": True},
        "DELETE",
        "/PHID/message_qrdls/Q2",
        None,
        None,
        {"success": True},
    ),
    (
        "whatsapp.get_template",
        {"template_id": "T1", "fields": "name,status"},
        {"id": "T1", "name": "hello", "status": "APPROVED"},
        "GET",
        "/T1",
        {"fields": "name,status"},
        None,
        {"template": {"id": "T1", "name": "hello", "status": "APPROVED"}},
    ),
    (
        "whatsapp.create_template",
        {
            "name": "order_update",
            "language": "en_US",
            "category": "UTILITY",
            "components": [{"type": "BODY", "text": "Order {{1}}"}],
        },
        {"id": "T2", "status": "PENDING", "category": "UTILITY"},
        "POST",
        "/WABA1/message_templates",
        None,
        {
            "name": "order_update",
            "language": "en_US",
            "category": "UTILITY",
            "components": [{"type": "BODY", "text": "Order {{1}}"}],
        },
        {"id": "T2", "status": "PENDING", "category": "UTILITY"},
    ),
    (
        "whatsapp.update_template",
        {"template_id": "T2", "category": "MARKETING"},
        {"success": True},
        "POST",
        "/T2",
        None,
        {"category": "MARKETING"},
        {"success": True},
    ),
    (
        "whatsapp.delete_template",
        {"name": "order_update", "template_id": "T2"},
        {"success": True},
        "DELETE",
        "/WABA1/message_templates",
        {"name": "order_update", "hsm_id": "T2"},
        None,
        {"success": True},
    ),
    (
        "whatsapp.compare_templates",
        {"template_id": "T1", "compare_template_id": "T2", "start": 1, "end": 2},
        {"data": [{"metric": "BLOCK_RATE"}]},
        "GET",
        "/T1/compare",
        {"template_ids": '["T2"]', "start": "1", "end": "2"},
        None,
        {"comparison": [{"metric": "BLOCK_RATE"}]},
    ),
    (
        "whatsapp.list_template_library",
        {"search": "payments", "language": "en_US"},
        {"data": [{"name": "low_balance_warning_1"}]},
        "GET",
        "/message_template_library",
        {"search": "payments", "language": "en_US", "limit": "25"},
        None,
        {"library_templates": [{"name": "low_balance_warning_1"}]},
    ),
    (
        "whatsapp.upsert_authentication_templates",
        {
            "name": "auth_code",
            "languages": ["en_US", "fr"],
            "components": [{"type": "BODY", "add_security_recommendation": True}],
        },
        {"data": [{"id": "T3", "language": "en_US", "status": "APPROVED"}]},
        "POST",
        "/WABA1/upsert_message_templates",
        None,
        {
            "name": "auth_code",
            "languages": ["en_US", "fr"],
            "category": "AUTHENTICATION",
        },
        {"templates": [{"id": "T3", "language": "en_US", "status": "APPROVED"}]},
    ),
    (
        "whatsapp.migrate_templates",
        {"source_waba_id": "WABA0", "page_number": 0, "count": 200},
        {"migrated_templates": ["T4"], "failed_templates": {"T5": "bad"}},
        "POST",
        "/WABA1/migrate_message_templates",
        {"source_waba_id": "WABA0", "page_number": "0", "count": "200"},
        None,
        {"migrated_templates": ["T4"], "failed_templates": {"T5": "bad"}},
    ),
    (
        "whatsapp.preview_authentication_templates",
        {
            "button_types": ["OTP"],
            "languages": ["en_US", "es_ES"],
            "add_security_recommendation": True,
            "code_expiration_minutes": 10,
        },
        {"data": [{"language": "en_US", "body": "123456 is your code."}]},
        "GET",
        "/WABA1/message_template_previews",
        {
            "category": "AUTHENTICATION",
            "button_types": "OTP",
            "languages": "en_US,es_ES",
            "add_security_recommendation": "true",
            "code_expiration_minutes": "10",
        },
        None,
        {"previews": [{"language": "en_US", "body": "123456 is your code."}]},
    ),
    (
        "whatsapp.unpause_template",
        {"template_id": "T1"},
        {"success": True},
        "POST",
        "/T1/unpause",
        None,
        None,
        {"success": True},
    ),
    (
        "whatsapp.archive_templates",
        {"template_ids": ["T1", "T2"]},
        {"archived_templates": ["T1"], "failed_templates": {"T2": "in use"}},
        "POST",
        "/WABA1/message_templates/archive",
        None,
        {"hsm_ids": ["T1", "T2"]},
        {"archived_templates": ["T1"], "failed_templates": {"T2": "in use"}},
    ),
    (
        "whatsapp.unarchive_templates",
        {"template_ids": ["T1"]},
        {"unarchived_templates": ["T1"]},
        "POST",
        "/WABA1/message_templates/unarchive",
        None,
        {"hsm_ids": ["T1"]},
        {"unarchived_templates": ["T1"], "failed_templates": {}},
    ),
    (
        "whatsapp.create_template_group",
        {"name": "Black Friday", "template_ids": ["T1", "T2"]},
        {"id": "TG1"},
        "POST",
        "/WABA1/template_groups",
        None,
        {"name": "Black Friday", "whatsapp_business_templates": ["T1", "T2"]},
        {"template_group_id": "TG1"},
    ),
    (
        "whatsapp.get_template_group",
        {"template_group_id": "TG1"},
        {"id": "TG1", "name": "Black Friday"},
        "GET",
        "/TG1",
        None,
        None,
        {"template_group": {"id": "TG1", "name": "Black Friday"}},
    ),
    (
        "whatsapp.update_template_group",
        {
            "template_group_id": "TG1",
            "add_templates": ["T3"],
            "remove_templates": ["T1"],
        },
        {"success": True},
        "POST",
        "/TG1",
        None,
        {"add_templates": ["T3"], "remove_templates": ["T1"]},
        {"success": True},
    ),
    (
        "whatsapp.delete_template_group",
        {"template_group_id": "TG1"},
        {"success": True},
        "DELETE",
        "/TG1",
        None,
        None,
        {"success": True},
    ),
    (
        "whatsapp.get_business_account",
        {"fields": "name,currency"},
        {"id": "WABA1", "name": "Shop", "currency": "USD"},
        "GET",
        "/WABA1",
        {"fields": "name,currency"},
        None,
        {"business_account": {"id": "WABA1", "name": "Shop", "currency": "USD"}},
    ),
    (
        "whatsapp.update_business_account",
        {"name": "Shop 2", "enable_template_insights": True},
        {"success": True},
        "POST",
        "/WABA1",
        {"name": "Shop 2", "is_enabled_for_insights": "true"},
        None,
        {"success": True},
    ),
    (
        "whatsapp.list_subscribed_apps",
        {},
        {"data": [{"whatsapp_business_api_data": {"id": "APP", "name": "Bot"}}]},
        "GET",
        "/WABA1/subscribed_apps",
        None,
        None,
        {
            "subscribed_apps": [
                {"whatsapp_business_api_data": {"id": "APP", "name": "Bot"}}
            ]
        },
    ),
    (
        "whatsapp.subscribe_app",
        {
            "waba_id": "WABA2",
            "override_callback_uri": "https://hook",
            "verify_token": "vt",
        },
        {"success": True},
        "POST",
        "/WABA2/subscribed_apps",
        None,
        {"override_callback_uri": "https://hook", "verify_token": "vt"},
        {"success": True},
    ),
    (
        "whatsapp.unsubscribe_app",
        {"waba_id": "WABA2"},
        {"success": True},
        "DELETE",
        "/WABA2/subscribed_apps",
        None,
        None,
        {"success": True},
    ),
    (
        "whatsapp.list_product_catalogs",
        {"fields": "id,name"},
        {
            "data": [{"id": "CAT1", "name": "Shop"}],
            "paging": {"cursors": {"after": "A1"}},
        },
        "GET",
        "/WABA1/product_catalogs",
        {"fields": "id,name", "limit": "25"},
        None,
        {"catalogs": [{"id": "CAT1", "name": "Shop"}], "paging": {"after": "A1"}},
    ),
    (
        "whatsapp.list_template_groups",
        {"limit": 10, "after": "C1"},
        {
            "data": [{"id": "TG1", "name": "Promos"}],
            "paging": {"cursors": {"after": "C2"}},
        },
        "GET",
        "/WABA1/template_groups",
        {"limit": "10", "after": "C1"},
        None,
        {
            "template_groups": [{"id": "TG1", "name": "Promos"}],
            "paging": {"after": "C2"},
        },
    ),
    (
        "whatsapp.list_activities",
        {"limit": 50},
        {"data": [{"event_type": "PHONE_NUMBER_ADDED"}]},
        "GET",
        "/WABA1/activities",
        {"limit": "50"},
        None,
        {"activities": [{"event_type": "PHONE_NUMBER_ADDED"}]},
    ),
    (
        "whatsapp.get_messaging_analytics",
        {
            "start": 100,
            "end": 200,
            "granularity": "DAY",
            "phone_numbers": ["16505551234"],
            "product_types": [0, 2],
        },
        {"analytics": {"data_points": [{"sent": 3}]}, "id": "WABA1"},
        "GET",
        "/WABA1",
        {
            "fields": "analytics.start(100).end(200).granularity(DAY)"
            '.phone_numbers(["16505551234"]).product_types([0, 2])'
        },
        None,
        {"analytics": {"data_points": [{"sent": 3}]}},
    ),
    (
        "whatsapp.get_pricing_analytics",
        {
            "start": 100,
            "end": 200,
            "granularity": "DAILY",
            "dimensions": ["PRICING_CATEGORY"],
        },
        {"pricing_analytics": {"data": [{"data_points": [{"cost": 1.2}]}]}},
        "GET",
        "/WABA1",
        {
            "fields": "pricing_analytics.start(100).end(200).granularity(DAILY)"
            '.dimensions(["PRICING_CATEGORY"])'
        },
        None,
        {"pricing_analytics": [{"data_points": [{"cost": 1.2}]}]},
    ),
    (
        "whatsapp.get_call_analytics",
        {"start": 100, "end": 200, "granularity": "MONTHLY"},
        {"call_analytics": {"data_points": [{"count": 4}]}},
        "GET",
        "/WABA1",
        {"fields": "call_analytics.start(100).end(200).granularity(MONTHLY)"},
        None,
        {"call_analytics": {"data_points": [{"count": 4}]}},
    ),
    (
        "whatsapp.get_template_analytics",
        {
            "start": "2026-10-01",
            "end": "2026-10-07",
            "template_ids": ["T1"],
            "metric_types": ["SENT", "READ"],
            "use_waba_timezone": True,
        },
        {"data": [{"data_points": [{"template_id": "T1", "sent": 9}]}]},
        "GET",
        "/WABA1/template_analytics",
        {
            "start": "2026-10-01",
            "end": "2026-10-07",
            "granularity": "DAILY",
            "template_ids": '["T1"]',
            "metric_types": '["SENT", "READ"]',
            "use_waba_timezone": "true",
        },
        None,
        {"template_analytics": [{"data_points": [{"template_id": "T1", "sent": 9}]}]},
    ),
    (
        "whatsapp.get_template_group_analytics",
        {"start": "1", "end": "2", "template_group_ids": ["TG1"]},
        {"data": []},
        "GET",
        "/WABA1/template_group_analytics",
        {"template_group_ids": '["TG1"]', "granularity": "DAILY"},
        None,
        {"template_group_analytics": []},
    ),
    (
        "whatsapp.get_group_analytics",
        {"start": 1, "end": 2, "group_ids": ["G1"], "metric_types": ["SENT"]},
        {"data": [{"data_points": [{"group_id": "G1", "sent": 1}]}]},
        "GET",
        "/WABA1/group_analytics",
        {"group_ids": '["G1"]', "metric_types": '["SENT"]'},
        None,
        {"group_analytics": [{"data_points": [{"group_id": "G1", "sent": 1}]}]},
    ),
    (
        "whatsapp.list_flows",
        {},
        {"data": [{"id": "F1", "name": "signup", "status": "DRAFT"}]},
        "GET",
        "/WABA1/flows",
        {"limit": "25"},
        None,
        {"flows": [{"id": "F1", "name": "signup", "status": "DRAFT"}]},
    ),
    (
        "whatsapp.create_flow",
        {
            "name": "signup",
            "categories": ["SIGN_UP"],
            "flow_json": "{}",
            "publish": True,
        },
        {"id": "F2", "success": True, "validation_errors": []},
        "POST",
        "/WABA1/flows",
        None,
        {
            "name": "signup",
            "categories": ["SIGN_UP"],
            "flow_json": "{}",
            "publish": True,
        },
        {"flow_id": "F2", "success": True, "validation_errors": []},
    ),
    (
        "whatsapp.get_flow",
        {"flow_id": "F1", "fields": "id,status"},
        {"id": "F1", "status": "PUBLISHED"},
        "GET",
        "/F1",
        {"fields": "id,status"},
        None,
        {"flow": {"id": "F1", "status": "PUBLISHED"}},
    ),
    (
        "whatsapp.get_flow_metrics",
        {
            "flow_id": "F1",
            "metric_name": "ENDPOINT_REQUEST_COUNT",
            "granularity": "DAY",
            "since": "2026-10-01",
        },
        {"metric": {"name": "ENDPOINT_REQUEST_COUNT", "data_points": []}},
        "GET",
        "/F1",
        {
            "fields": "metric.name(ENDPOINT_REQUEST_COUNT).granularity(DAY)"
            ".since(2026-10-01)"
        },
        None,
        {"metric": {"name": "ENDPOINT_REQUEST_COUNT", "data_points": []}},
    ),
    (
        "whatsapp.update_flow_metadata",
        {"flow_id": "F1", "name": "signup_v2", "endpoint_uri": "https://ep"},
        {"success": True},
        "POST",
        "/F1",
        None,
        {"name": "signup_v2", "endpoint_uri": "https://ep"},
        {"success": True},
    ),
    (
        "whatsapp.delete_flow",
        {"flow_id": "F1"},
        {"success": True},
        "DELETE",
        "/F1",
        None,
        None,
        {"success": True},
    ),
    (
        "whatsapp.publish_flow",
        {"flow_id": "F1"},
        {"success": True},
        "POST",
        "/F1/publish",
        None,
        None,
        {"success": True},
    ),
    (
        "whatsapp.deprecate_flow",
        {"flow_id": "F1"},
        {"success": True},
        "POST",
        "/F1/deprecate",
        None,
        None,
        {"success": True},
    ),
    (
        "whatsapp.list_flow_assets",
        {"flow_id": "F1"},
        {
            "data": [
                {"name": "flow.json", "asset_type": "FLOW_JSON", "download_url": "u"}
            ]
        },
        "GET",
        "/F1/assets",
        None,
        None,
        {
            "assets": [
                {"name": "flow.json", "asset_type": "FLOW_JSON", "download_url": "u"}
            ]
        },
    ),
    (
        "whatsapp.migrate_flows",
        {"source_waba_id": "WABA0", "source_flow_names": ["signup"]},
        {"migrated_flows": [{"source_name": "signup", "migrated_id": "F9"}]},
        "POST",
        "/WABA1/migrate_flows",
        None,
        {"source_waba_id": "WABA0", "source_flow_names": ["signup"]},
        {
            "migrated_flows": [{"source_name": "signup", "migrated_id": "F9"}],
            "failed_flows": [],
        },
    ),
    (
        "whatsapp.create_group",
        {"subject": "Club", "join_approval_mode": "approval_required"},
        {"id": "G1"},
        "POST",
        "/PHID/groups",
        None,
        {
            "messaging_product": "whatsapp",
            "subject": "Club",
            "join_approval_mode": "approval_required",
        },
        {"group_id": "G1"},
    ),
    (
        "whatsapp.list_groups",
        {"limit": 500},
        {
            "data": {"groups": [{"id": "G1", "subject": "Club"}]},
            "paging": {"cursors": {"after": "A"}},
        },
        "GET",
        "/PHID/groups",
        {"limit": "500"},
        None,
        {"groups": [{"id": "G1", "subject": "Club"}]},
    ),
    (
        "whatsapp.get_group",
        {"group_id": "G1"},
        {"id": "G1", "subject": "Club", "total_participant_count": 3},
        "GET",
        "/G1",
        None,
        None,
        {"group": {"id": "G1", "subject": "Club", "total_participant_count": 3}},
    ),
    (
        "whatsapp.update_group",
        {"group_id": "G1", "subject": "Club 2"},
        {"success": True},
        "POST",
        "/G1",
        None,
        {"messaging_product": "whatsapp", "subject": "Club 2"},
        {"success": True},
    ),
    (
        "whatsapp.delete_group",
        {"group_id": "G1"},
        {"success": True},
        "DELETE",
        "/G1",
        None,
        None,
        {"success": True},
    ),
    (
        "whatsapp.get_group_invite_link",
        {"group_id": "G1"},
        {"messaging_product": "whatsapp", "invite_link": "https://chat.whatsapp.com/X"},
        "GET",
        "/G1/invite_link",
        None,
        None,
        {"invite_link": "https://chat.whatsapp.com/X"},
    ),
    (
        "whatsapp.reset_group_invite_link",
        {"group_id": "G1"},
        {"messaging_product": "whatsapp", "invite_link": "https://chat.whatsapp.com/Y"},
        "POST",
        "/G1/invite_link",
        None,
        {"messaging_product": "whatsapp"},
        {"invite_link": "https://chat.whatsapp.com/Y"},
    ),
    (
        "whatsapp.list_schedules",
        {"limit": 10, "fields": "id,name,status"},
        {
            "data": [{"id": "S1", "name": "Promo", "status": "SCHEDULED"}],
            "paging": {"cursors": {"after": "A1"}},
        },
        "GET",
        "/WABA1/schedules",
        {"limit": "10", "fields": "id,name,status"},
        None,
        {
            "schedules": [{"id": "S1", "name": "Promo", "status": "SCHEDULED"}],
            "paging": {"after": "A1"},
        },
    ),
    (
        "whatsapp.create_schedule",
        {
            "template_id": "T1",
            "audience_id": "AUD1",
            "name": "Promo",
            "description": "Friday sale",
            "delivery_time": "1767225600",
        },
        {"id": "S1"},
        "POST",
        "/WABA1/schedules",
        None,
        {
            "hsm_id": "T1",
            "audience_id": "AUD1",
            "waba_cs_id": "PHID",
            "name": "Promo",
            "description": "Friday sale",
            "delivery_time": 1767225600,
        },
        {"schedule_id": "S1"},
    ),
    (
        "whatsapp.list_welcome_message_sequences",
        {"sequence_id": "SEQ1", "limit": 5},
        [
            {
                "sequence_id": "SEQ1",
                "name": "Driver sign-up",
                "welcome_message_sequence": '{"text": "Hi"}',
                "is_used_in_ad": True,
            }
        ],
        "GET",
        "/WABA1/welcome_message_sequences",
        {"sequence_id": "SEQ1", "limit": "5"},
        None,
        {
            "sequences": [
                {
                    "sequence_id": "SEQ1",
                    "name": "Driver sign-up",
                    "welcome_message_sequence": {"text": "Hi"},
                    "is_used_in_ad": True,
                }
            ]
        },
    ),
    (
        "whatsapp.create_welcome_message_sequence",
        {
            "name": "Driver sign-up",
            "text": "Welcome",
            "prefilled_message": "Tell me more",
            "ice_breakers": ["Pay", "Hours"],
        },
        {"sequence_id": "SEQ1"},
        "POST",
        "/WABA1/welcome_message_sequences",
        None,
        {
            "name": "Driver sign-up",
            "welcome_message_sequence": json.dumps(
                {
                    "text": "Welcome",
                    "autofill_message": {"content": "Tell me more"},
                    "ice_breakers": [{"title": "Pay"}, {"title": "Hours"}],
                }
            ),
        },
        {"sequence_id": "SEQ1"},
    ),
    (
        "whatsapp.update_welcome_message_sequence",
        {"sequence_id": "SEQ1", "name": "Renamed"},
        {"success": True},
        "POST",
        "/WABA1/welcome_message_sequences",
        None,
        {"sequence_id": "SEQ1", "name": "Renamed"},
        {"success": True},
    ),
    (
        "whatsapp.delete_welcome_message_sequence",
        {"sequence_id": "SEQ1"},
        {"success": True},
        "DELETE",
        "/WABA1/welcome_message_sequences",
        {"sequence_id": "SEQ1"},
        None,
        {"success": True},
    ),
    (
        "whatsapp.list_message_history_events",
        {"message_history_id": "MH1", "delivery_status": "READ", "limit": 50},
        {
            "data": [{"cursor": "C1", "node": {"id": "E1", "delivery_status": "READ"}}],
            "paging": {"cursors": {"after": "C1"}},
        },
        "GET",
        "/MH1/events",
        {"delivery_status": "READ", "limit": "50"},
        None,
        {
            "events": [
                {"cursor": "C1", "node": {"id": "E1", "delivery_status": "READ"}}
            ],
            "paging": {"after": "C1"},
        },
    ),
    (
        "whatsapp.get_bot",
        {"bot_id": "BOT1", "fields": "commands"},
        {"id": "BOT1", "commands": [{"command_name": "help"}]},
        "GET",
        "/BOT1",
        {"fields": "commands"},
        None,
        {"bot": {"id": "BOT1", "commands": [{"command_name": "help"}]}},
    ),
    (
        "whatsapp.list_payment_configurations",
        {},
        {
            "data": [
                {
                    "payment_configurations": [
                        {"configuration_name": "cfg-1", "status": "Active"}
                    ]
                }
            ]
        },
        "GET",
        "/WABA1/payment_configurations",
        None,
        None,
        {
            "payment_configurations": [
                {"configuration_name": "cfg-1", "status": "Active"}
            ]
        },
    ),
    (
        "whatsapp.get_payment_configuration",
        {"configuration_name": "cfg-1"},
        {"data": [{"configuration_name": "cfg-1", "provider_name": "RazorPay"}]},
        "GET",
        "/WABA1/payment_configuration/cfg-1",
        None,
        None,
        {"payment_configuration": {"provider_name": "RazorPay"}},
    ),
    (
        "whatsapp.create_payment_configuration",
        {
            "configuration_name": "cfg-1",
            "provider_name": "razorpay",
            "merchant_category_code": "0000",
            "purpose_code": "00",
            "redirect_url": "https://x.test/done",
        },
        {
            "oauth_url": "https://www.facebook.com/payment/onboarding/init/",
            "expiration": 1,
            "success": True,
        },
        "POST",
        "/WABA1/payment_configuration",
        None,
        {
            "configuration_name": "cfg-1",
            "provider_name": "razorpay",
            "merchant_category_code": "0000",
            "purpose_code": "00",
            "redirect_url": "https://x.test/done",
        },
        {
            "success": True,
            "oauth_url": "https://www.facebook.com/payment/onboarding/init/",
            "expiration": 1,
        },
    ),
    (
        "whatsapp.update_payment_configuration",
        {"configuration_name": "cfg-1", "data_endpoint_url": "https://x.test/data"},
        {"success": True},
        "POST",
        "/WABA1/payment_configuration/cfg-1",
        None,
        {"data_endpoint_url": "https://x.test/data"},
        {"success": True},
    ),
    (
        "whatsapp.generate_payment_oauth_link",
        {"configuration_name": "cfg-1", "redirect_url": "https://x.test/done"},
        {
            "oauth_url": "https://www.facebook.com/payment/onboarding/init/",
            "expiration": 2,
        },
        "POST",
        "/WABA1/generate_payment_configuration_oauth_link",
        None,
        {"configuration_name": "cfg-1", "redirect_url": "https://x.test/done"},
        {
            "oauth_url": "https://www.facebook.com/payment/onboarding/init/",
            "expiration": 2,
        },
    ),
    (
        "whatsapp.delete_payment_configuration",
        {"configuration_name": "cfg-1"},
        {"success": True},
        "DELETE",
        "/WABA1/payment_configuration",
        None,
        {"configuration_name": "cfg-1"},
        {"success": True},
    ),
    (
        "whatsapp.get_payment_status",
        {"configuration_name": "cfg-1", "reference_id": "ORD-42"},
        {"payments": [{"reference_id": "ORD-42", "status": "captured"}]},
        "GET",
        "/PHID/payments/cfg-1/ORD-42",
        None,
        None,
        {"payments": [{"reference_id": "ORD-42", "status": "captured"}]},
    ),
    (
        "whatsapp.refund_payment",
        {
            "configuration_name": "cfg-1",
            "reference_id": "ORD-42",
            "amount_value": 1234,
            "speed": "instant",
        },
        {"id": "RF1", "status": "pending", "speed_processed": "normal"},
        "POST",
        "/PHID/payments_refund",
        None,
        {
            "reference_id": "ORD-42",
            "payment_config_id": "cfg-1",
            "speed": "instant",
            "amount": {"currency": "INR", "value": "1234", "offset": "100"},
        },
        {"refund_id": "RF1", "status": "pending", "speed_processed": "normal"},
    ),
    (
        "whatsapp.delete_group_invite_link",
        {"group_id": "G1"},
        {"success": True},
        "DELETE",
        "/G1/invite_link",
        None,
        {"messaging_product": "whatsapp"},
        {"success": True},
    ),
    (
        "whatsapp.remove_group_participants",
        {"group_id": "G1", "participants": ["15551234"]},
        {"success": True},
        "DELETE",
        "/G1/participants",
        None,
        {"messaging_product": "whatsapp", "participants": [{"user": "15551234"}]},
        {"success": True},
    ),
    (
        "whatsapp.list_group_join_requests",
        {"group_id": "G1"},
        {"data": [{"join_request_id": "J1", "wa_id": "1"}]},
        "GET",
        "/G1/join_requests",
        None,
        None,
        {"join_requests": [{"join_request_id": "J1", "wa_id": "1"}]},
    ),
    (
        "whatsapp.approve_group_join_requests",
        {"group_id": "G1", "join_request_ids": ["J1"]},
        {"messaging_product": "whatsapp", "approved_join_requests": ["J1"]},
        "POST",
        "/G1/join_requests",
        None,
        {"messaging_product": "whatsapp", "join_requests": ["J1"]},
        {"approved_join_requests": ["J1"], "failed_join_requests": []},
    ),
    (
        "whatsapp.reject_group_join_requests",
        {"group_id": "G1", "join_request_ids": ["J1"]},
        {"messaging_product": "whatsapp", "rejected_join_requests": ["J1"]},
        "DELETE",
        "/G1/join_requests",
        None,
        {"join_requests": ["J1"]},
        {"rejected_join_requests": ["J1"], "failed_join_requests": []},
    ),
]


def _subset(expected, actual):
    if isinstance(expected, dict):
        assert isinstance(actual, dict), actual
        for k, v in expected.items():
            assert k in actual, (k, actual)
            _subset(v, actual[k])
    else:
        assert expected == actual, (expected, actual)


@pytest.mark.parametrize(
    "capability,params,body,method,path,query,json_body,result",
    _CASES,
    ids=[c[0] for c in _CASES],
)
def test_request_and_shape(
    capability, params, body, method, path, query, json_body, result
):
    session = fake_session([FakeResponse(200, json_body=body)])
    adapter = _adapter_with(session)
    out = adapter.execute(capability, params, _credentials(waba_id="WABA1"))
    call = session.request.call_args
    assert call.args[0] == method
    assert call.args[1] == f"{API_HOST}{_V}{path}"
    assert call.kwargs["headers"]["Authorization"] == "Bearer TOK"
    if query is not None:
        _subset(query, call.kwargs.get("params") or {})
    if json_body is not None:
        _subset(json_body, call.kwargs.get("json"))
    _subset(result, out)


def test_every_new_capability_has_a_request_case():
    covered = {c[0] for c in _CASES}
    special = {
        "whatsapp.send_reply_buttons",
        "whatsapp.send_flow",
        "whatsapp.get_phone_settings",
        "whatsapp.update_flow_json",
        "whatsapp.set_group_picture",
        "whatsapp.upload_file_handle",
    }
    original = {
        "whatsapp.send_text",
        "whatsapp.send_template",
        "whatsapp.send_image",
        "whatsapp.mark_read",
        "whatsapp.upload_media",
        "whatsapp.get_media_url",
        "whatsapp.get_business_profile",
        "whatsapp.list_templates",
    }
    for cap in CAPABILITIES:
        cid = cap["capability_id"]
        assert cid in covered | special | original, cid


# ---- shaping and validation details -----------------------------------------


class TestSendOptions:
    def test_reply_context_and_group_recipient(self):
        session = fake_session([FakeResponse(200, json_body={"messages": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "whatsapp.send_text",
            {
                "to": "GROUP1",
                "text": "hi",
                "recipient_type": "group",
                "context_message_id": "wamid.Q",
                "biz_opaque_callback_data": "trk",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["recipient_type"] == "group"
        assert body["context"] == {"message_id": "wamid.Q"}
        assert body["biz_opaque_callback_data"] == "trk"

    def test_reply_buttons(self):
        session = fake_session([FakeResponse(200, json_body={"messages": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "whatsapp.send_reply_buttons",
            {
                "to": "1",
                "body_text": "Confirm?",
                "header_text": "Order",
                "footer_text": "Reply below",
                "buttons": [{"id": "yes", "title": "Yes"}, {"id": "no", "title": "No"}],
            },
            _credentials(),
        )
        interactive = session.request.call_args.kwargs["json"]["interactive"]
        assert interactive["type"] == "button"
        assert interactive["header"] == {"type": "text", "text": "Order"}
        assert interactive["footer"] == {"text": "Reply below"}
        assert interactive["action"]["buttons"][1] == {
            "type": "reply",
            "reply": {"id": "no", "title": "No"},
        }

    def test_reply_buttons_limit(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.send_reply_buttons",
                {
                    "to": "1",
                    "body_text": "x",
                    "buttons": [{"id": str(i)} for i in range(4)],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_flow(self):
        session = fake_session([FakeResponse(200, json_body={"messages": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "whatsapp.send_flow",
            {
                "to": "1",
                "body_text": "Sign up",
                "flow_cta": "Start",
                "flow_id": "F1",
                "flow_token": "tok-1",
                "flow_action": "navigate",
                "screen": "WELCOME",
                "data": {"plan": "pro"},
                "mode": "draft",
            },
            _credentials(),
        )
        action = session.request.call_args.kwargs["json"]["interactive"]["action"]
        assert action["name"] == "flow"
        assert action["parameters"] == {
            "flow_message_version": "3",
            "flow_cta": "Start",
            "flow_id": "F1",
            "flow_token": "tok-1",
            "mode": "draft",
            "flow_action": "navigate",
            "flow_action_payload": {"screen": "WELCOME", "data": {"plan": "pro"}},
        }

    def test_flow_requires_id_or_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.send_flow",
                {"to": "1", "body_text": "x", "flow_cta": "Go"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_media_requires_source(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("whatsapp.send_audio", {"to": "1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_marketing_error_body(self):
        session = fake_session(
            [FakeResponse(200, json_body={"error": {"message": "not onboarded"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.send_marketing_template",
                {"to": "1", "template_name": "promo"},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert "not onboarded" in exc.value.message


class TestPhoneSettings:
    def test_sip_password_scrubbed(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "calling": {
                            "status": "enabled",
                            "sip": {
                                "status": "enabled",
                                "servers": [
                                    {
                                        "hostname": "sip.x",
                                        "port": 5061,
                                        "password": "s3cret",
                                    }
                                ],
                            },
                        },
                        "storage_configuration": {"status": "DEFAULT"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("whatsapp.get_phone_settings", {}, _credentials())
        url = session.request.call_args.args[1]
        assert url.endswith(f"{_V}/PHID/settings")
        server = result["settings"]["calling"]["sip"]["servers"][0]
        assert server == {"hostname": "sip.x", "port": 5061}
        assert result["settings"]["storage_configuration"]["status"] == "DEFAULT"

    def test_update_requires_exactly_one_group(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.update_phone_settings",
                {"calling": {"status": "enabled"}, "user_identity_change": {}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_pin_must_be_six_digits(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("whatsapp.set_two_step_pin", {"pin": "12"}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestFlowJsonUpload:
    def test_multipart(self):
        session = fake_session(
            [FakeResponse(200, json_body={"success": True, "validation_errors": []})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "whatsapp.update_flow_json",
            {"flow_id": "F1", "flow_json": '{"version": "6.0"}'},
            _credentials(),
        )
        assert result == {"success": True, "validation_errors": []}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_HOST}{_V}/F1/assets"
        assert call.kwargs["headers"]["Content-Type"].startswith("multipart/form-data")
        data = call.kwargs["data"]
        assert b'name="asset_type"\r\n\r\nFLOW_JSON' in data
        assert b'filename="flow.json"' in data
        assert b'{"version": "6.0"}' in data


class TestPayments:
    def test_upi_vpa_requires_handle(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.create_payment_configuration",
                {"configuration_name": "cfg-1", "provider_name": "upi_vpa"},
                _credentials(waba_id="WABA1"),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    @pytest.mark.parametrize("amount", [0, -5, "12.34", 12.5, "abc", True])
    def test_refund_amount_must_be_a_positive_integer(self, amount):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.refund_payment",
                {
                    "configuration_name": "cfg-1",
                    "reference_id": "ORD-42",
                    "amount_value": amount,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    @pytest.mark.parametrize("status", [500, 503])
    def test_refund_is_sent_once_on_server_error(self, status):
        session = fake_session([FakeResponse(status, text="down")] * 4)
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.refund_payment",
                {
                    "configuration_name": "c",
                    "reference_id": "r",
                    "amount_value": 100,
                },
                _credentials(),
            )
        assert session.request.call_count == 1
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is False
        assert "get_payment_status" in exc.value.message

    def test_refund_rate_limit_stays_retryable(self):
        session = fake_session([FakeResponse(429, text="slow down")] * 4)
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.refund_payment",
                {
                    "configuration_name": "c",
                    "reference_id": "r",
                    "amount_value": 100,
                },
                _credentials(),
            )
        assert session.request.call_count == 1
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True

    def test_refund_error_body(self):
        session = fake_session(
            [FakeResponse(200, json_body={"error": {"message": "already refunded"}})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.refund_payment",
                {
                    "configuration_name": "cfg-1",
                    "reference_id": "ORD-42",
                    "amount_value": 100,
                },
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert "already refunded" in exc.value.message


class TestWelcomeSequences:
    def test_create_requires_text(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.create_welcome_message_sequence",
                {"name": "N"},
                _credentials(waba_id="WABA1"),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_ice_breaker_limit(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.update_welcome_message_sequence",
                {"sequence_id": "SEQ1", "ice_breakers": ["a", "b", "c", "d"]},
                _credentials(waba_id="WABA1"),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_requires_a_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.update_welcome_message_sequence",
                {"sequence_id": "SEQ1"},
                _credentials(waba_id="WABA1"),
            )
        assert exc.value.code == BAD_REQUEST


class TestUploadFileHandle:
    def test_two_step_upload(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "upload:MTphdHRh"}),
                FakeResponse(200, json_body={"h": "4::aW1hZ2U="}),
            ]
        )
        adapter = _adapter_with(session)
        png = b"\x89PNG\r\n"
        result = adapter.execute(
            "whatsapp.upload_file_handle",
            {
                "app_id": "APP1",
                "content_b64": base64.b64encode(png).decode(),
                "mime_type": "image/png",
                "filename": "logo.png",
            },
            _credentials(),
        )
        assert result == {
            "handle": "4::aW1hZ2U=",
            "upload_session_id": "upload:MTphdHRh",
        }
        start, send = session.request.call_args_list
        assert start.args[0] == "POST"
        assert start.args[1] == f"{API_HOST}{_V}/APP1/uploads"
        assert start.kwargs["params"] == {
            "file_name": "logo.png",
            "file_length": str(len(png)),
            "file_type": "image/png",
        }
        assert start.kwargs["headers"]["Authorization"] == "Bearer TOK"
        assert send.args[0] == "POST"
        assert send.args[1] == f"{API_HOST}{_V}/upload:MTphdHRh"
        assert send.kwargs["headers"]["Authorization"] == "OAuth TOK"
        assert send.kwargs["headers"]["file_offset"] == "0"
        assert send.kwargs["data"] == png

    def test_rejects_unsupported_type(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.upload_file_handle",
                {"app_id": "APP1", "content_b64": "AA==", "mime_type": "text/plain"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_signed_session_id_is_sent_unchanged(self):
        upload_id = "upload:MTphdHRhY2htZW50OjU5+NjQ4=?sig=ARZqkGCA_uQMxC8nHKI"
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": upload_id}),
                FakeResponse(200, json_body={"h": "4::aW1hZ2U="}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "whatsapp.upload_file_handle",
            {"app_id": "APP1", "content_b64": "AA==", "mime_type": "image/png"},
            _credentials(),
        )
        assert result["upload_session_id"] == upload_id
        send = session.request.call_args_list[1]
        assert send.args[1] == f"{API_HOST}{_V}/{upload_id}"

    @pytest.mark.parametrize(
        "upload_id",
        ["../me", "upload:abc/../me", "upload:a b", "upload:abc#x", "me?sig=1"],
    )
    def test_unexpected_session_id(self, upload_id):
        session = fake_session([FakeResponse(200, json_body={"id": upload_id})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.upload_file_handle",
                {"app_id": "APP1", "content_b64": "AA==", "mime_type": "image/png"},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1


class TestGroupPicture:
    def test_multipart(self):
        session = fake_session([FakeResponse(200, json_body={"success": True})])
        adapter = _adapter_with(session)
        jpeg = b"\xff\xd8\xff\xe0JFIF"
        result = adapter.execute(
            "whatsapp.set_group_picture",
            {"group_id": "G1", "content_b64": base64.b64encode(jpeg).decode()},
            _credentials(),
        )
        assert result == {"success": True}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_HOST}{_V}/G1"
        assert call.kwargs["headers"]["Content-Type"].startswith("multipart/form-data")
        data = call.kwargs["data"]
        assert b'name="messaging_product"\r\n\r\nwhatsapp' in data
        assert b'name="file"; filename="picture.jpg"' in data
        assert b"Content-Type: image/jpeg" in data
        assert jpeg in data

    def test_rejects_oversized_image(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        big = base64.b64encode(b"\0" * (5 * 1024 * 1024 + 1)).decode()
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.set_group_picture",
                {"group_id": "G1", "content_b64": big},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


class TestPathSafety:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("whatsapp.get_template", {"template_id": "../me"}),
            ("whatsapp.get_flow", {"flow_id": "F1/assets"}),
            ("whatsapp.get_group", {"group_id": "G1?fields=x"}),
            ("whatsapp.delete_qr_code", {"code": "Q1#x"}),
            ("whatsapp.get_media_url", {"media_id": "a/b"}),
            ("whatsapp.get_phone_number", {"phone_number_id": "../123"}),
            ("whatsapp.list_message_history_events", {"message_history_id": "a/b"}),
            ("whatsapp.get_bot", {"bot_id": "B1?x=1"}),
            (
                "whatsapp.get_payment_status",
                {"configuration_name": "cfg", "reference_id": "a/../b"},
            ),
            ("whatsapp.get_payment_configuration", {"configuration_name": "x y"}),
        ],
    )
    def test_rejects_unsafe_segments(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_rejects_bad_api_version(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "whatsapp.get_phone_number", {"api_version": "v1/../x"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_bad_waba_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("whatsapp.list_flows", {"waba_id": "1/2"}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verified(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "PHID", "verified_name": "Shop"})]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "whatsapp.get_phone_number"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_HOST}{_V}/PHID"
        assert call.kwargs["params"] == {"fields": "verified_name,display_phone_number"}

    def test_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"message": "bad token"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == "INVALID_TOKEN"
        assert session.request.call_count == 1

    def test_unknown_phone(self):
        session = fake_session(
            [FakeResponse(404, json_body={"error": {"message": "no such node"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "whatsapp.get_phone_number"
        )
        assert not cap.get("destructive")


class TestIntegerParams:
    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "whatsapp.get_messaging_analytics",
                {"start": "1.5", "end": 200, "granularity": "DAY"},
            ),
            ("whatsapp.list_activities", {"limit": "ten"}),
            (
                "whatsapp.migrate_templates",
                {"source_waba_id": "W2", "page_number": 1.2},
            ),
            (
                "whatsapp.create_schedule",
                {
                    "template_id": "T1",
                    "audience_id": "A1",
                    "name": "N",
                    "description": "D",
                    "delivery_time": "soon",
                },
            ),
        ],
    )
    def test_non_integer_is_bad_request(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials(waba_id="WABA1"))
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_integral_float_and_string_accepted(self):
        session = fake_session([FakeResponse(200, json_body={"analytics": {}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "whatsapp.get_messaging_analytics",
            {"start": 100.0, "end": "200", "granularity": "DAY"},
            _credentials(waba_id="WABA1"),
        )
        fields = session.request.call_args.kwargs["params"]["fields"]
        assert "start(100)" in fields and "end(200)" in fields


class TestSuccessShaping:
    @pytest.mark.parametrize(
        "capability",
        [
            "whatsapp.delete_group",
            "whatsapp.delete_group_invite_link",
        ],
    )
    def test_documented_success_field_is_required(self, capability):
        session = fake_session([FakeResponse(200, json_body={"id": "G1"})])
        adapter = _adapter_with(session)
        out = adapter.execute(capability, {"group_id": "G1"}, _credentials())
        assert out == {"success": False}

    def test_payment_config_update_needs_success(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "whatsapp.update_payment_configuration",
            {"configuration_name": "cfg-1", "data_endpoint_url": "https://x.test"},
            _credentials(waba_id="WABA1"),
        )
        assert out == {"success": False}

    def test_group_update_empty_body_is_accepted(self):
        session = fake_session([FakeResponse(200)])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "whatsapp.update_group",
            {"group_id": "G1", "subject": "S"},
            _credentials(),
        )
        assert out == {"success": True}

    def test_group_update_unexpected_body_is_not_success(self):
        session = fake_session([FakeResponse(200, json_body={"success": False})])
        adapter = _adapter_with(session)
        out = adapter.execute(
            "whatsapp.update_group",
            {"group_id": "G1", "subject": "S"},
            _credentials(),
        )
        assert out == {"success": False}


class TestScopeOptions:
    def test_default_read_scope_excludes_sensitive_reads(self):
        from capabilities import _SCOPE_OPTIONS

        defaults = {
            cid
            for opt in _SCOPE_OPTIONS
            if opt["default"]
            for cid in opt["capabilities"]
        }
        for cid in (
            "whatsapp.get_group_invite_link",
            "whatsapp.get_payment_status",
            "whatsapp.list_blocked_users",
            "whatsapp.get_call_permissions",
            "whatsapp.list_subscribed_apps",
            "whatsapp.get_pricing_analytics",
        ):
            assert cid not in defaults, cid

    def test_campaign_schedule_is_a_send(self):
        from capabilities import _SCOPE_BY_NAME

        assert "whatsapp.create_schedule" in _SCOPE_BY_NAME["wa_send"]["capabilities"]
