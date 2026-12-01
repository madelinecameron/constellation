"""Gumroad REST API connector adapter — pure business logic.

Gumroad's OAuth flow returns a **long-lived access token with no
``refresh_token`` and no ``expires_in``** (the token works until the user
revokes the app at https://app.gumroad.com/settings/advanced). The shared
``OAuth2Client`` is therefore unused here — we hold the bearer token raw and
let HTTP 401 surface as ``INVALID_TOKEN`` so the backend marks the
integration "needs reconnect" instead of attempting a refresh.

Capability map mirrors ``capabilities.py``. Each handler:

  1. Reads/validates the bearer token from ``credentials``.
  2. Calls the corresponding Gumroad v2 endpoint via :class:`HTTPClient`.
  3. Returns the upstream payload trimmed to the documented response shape.

Notes:

- Gumroad reports most failures as HTTP 200 with ``success: false``;
  ``_call`` turns those into ``NOT_FOUND`` or ``BAD_REQUEST``.
- Every ID placed in a URL path goes through ``_seg`` (percent-encoded,
  ``.``/``..`` rejected). Gumroad IDs end in ``==``.
- Several controllers compare booleans to the string ``"true"``, so query
  flags and custom-field ``required`` are sent as ``"true"``/``"false"``.
- Paginated lists echo ``next_page_key`` / ``next_page_url``; pass
  ``page_key`` to fetch the next page.
- Only GET is retried. Gumroad has no idempotency keys, so a write that
  fails ambiguously (5xx, timeout) surfaces as a retryable error instead of
  being resent.
- No response on the capability surface echoes Gumroad API credentials.
  License keys, buyer emails, and masked bank details are commerce data.
"""

from typing import Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    probe_verify,
)

GUMROAD_BASE = "https://api.gumroad.com"


class GumroadAdapter:
    def __init__(self):
        self._http_factory = lambda session=None, **kwargs: HTTPClient(
            base_url=GUMROAD_BASE, session=session, **kwargs
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "gumroad.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "gumroad.get_me": self._get_me,
            "gumroad.get_profile_custom_html": self._get_profile_custom_html,
            "gumroad.update_profile_custom_html": self._update_profile_custom_html,
            "gumroad.preview_profile_custom_html": self._preview_profile_custom_html,
            "gumroad.list_media": self._list_media,
            "gumroad.upload_media": self._upload_media,
            "gumroad.delete_media": self._delete_media,
            "gumroad.list_products": self._list_products,
            "gumroad.get_product": self._get_product,
            "gumroad.update_product": self._update_product,
            "gumroad.delete_product": self._delete_product,
            "gumroad.list_categories": self._list_categories,
            "gumroad.create_product": self._create_product,
            "gumroad.edit_product": self._edit_product,
            "gumroad.presign_file_upload": self._presign_file_upload,
            "gumroad.complete_file_upload": self._complete_file_upload,
            "gumroad.abort_file_upload": self._abort_file_upload,
            "gumroad.set_product_thumbnail": self._set_product_thumbnail,
            "gumroad.delete_product_thumbnail": self._delete_product_thumbnail,
            "gumroad.add_product_cover": self._add_product_cover,
            "gumroad.delete_product_cover": self._delete_product_cover,
            "gumroad.list_product_reviews": self._list_product_reviews,
            "gumroad.get_refund_policy": self._get_refund_policy,
            "gumroad.update_refund_policy": self._update_refund_policy,
            "gumroad.list_sales": self._list_sales,
            "gumroad.get_sale": self._get_sale,
            "gumroad.mark_sale_as_shipped": self._mark_sale_as_shipped,
            "gumroad.refund_sale": self._refund_sale,
            "gumroad.revoke_sale_access": self._revoke_sale_access,
            "gumroad.restore_sale_access": self._restore_sale_access,
            "gumroad.resend_sale_receipt": self._resend_sale_receipt,
            "gumroad.list_variants": self._list_variants,
            "gumroad.create_variant_category": self._create_variant_category,
            "gumroad.get_variant_category": self._get_variant_category,
            "gumroad.update_variant_category": self._update_variant_category,
            "gumroad.delete_variant_category": self._delete_variant_category,
            "gumroad.list_category_variants": self._list_category_variants,
            "gumroad.create_variant": self._create_variant,
            "gumroad.get_variant": self._get_variant,
            "gumroad.update_variant": self._update_variant,
            "gumroad.delete_variant": self._delete_variant,
            "gumroad.create_offer_code": self._create_offer_code,
            "gumroad.list_offer_codes": self._list_offer_codes,
            "gumroad.delete_offer_code": self._delete_offer_code,
            "gumroad.get_offer_code": self._get_offer_code,
            "gumroad.update_offer_code": self._update_offer_code,
            "gumroad.list_store_offer_codes": self._list_store_offer_codes,
            "gumroad.get_store_offer_code": self._get_store_offer_code,
            "gumroad.list_custom_fields": self._list_custom_fields,
            "gumroad.create_custom_field": self._create_custom_field,
            "gumroad.update_custom_field": self._update_custom_field,
            "gumroad.delete_custom_field": self._delete_custom_field,
            "gumroad.list_subscribers": self._list_subscribers,
            "gumroad.get_subscriber": self._get_subscriber,
            "gumroad.verify_license": self._verify_license,
            "gumroad.enable_license": self._enable_license,
            "gumroad.disable_license": self._disable_license,
            "gumroad.decrement_uses_count": self._decrement_uses_count,
            "gumroad.rotate_license": self._rotate_license,
            "gumroad.list_payouts": self._list_payouts,
            "gumroad.get_payout": self._get_payout,
            "gumroad.list_upcoming_payouts": self._list_upcoming_payouts,
            "gumroad.list_emails": self._list_emails,
            "gumroad.get_email": self._get_email,
            "gumroad.create_email": self._create_email,
            "gumroad.preview_email": self._preview_email,
            "gumroad.send_email": self._send_email,
            "gumroad.schedule_email": self._schedule_email,
            "gumroad.unschedule_email": self._unschedule_email,
            "gumroad.delete_email": self._delete_email,
            "gumroad.list_workflows": self._list_workflows,
            "gumroad.get_workflow": self._get_workflow,
            "gumroad.create_workflow_email": self._create_workflow_email,
            "gumroad.update_workflow_email": self._update_workflow_email,
            "gumroad.list_tax_forms": self._list_tax_forms,
            "gumroad.get_earnings": self._get_earnings,
            "gumroad.list_resource_subscriptions": self._list_resource_subscriptions,
            "gumroad.create_resource_subscription": self._create_resource_subscription,
            "gumroad.delete_resource_subscription": self._delete_resource_subscription,
            "gumroad.test_resource_subscription": self._test_resource_subscription,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- Auth + HTTP plumbing -------------------------------------------------

    def _http(self, credentials: dict, method: str) -> tuple[HTTPClient, dict]:
        access_token = credentials.get("access_token")
        if not access_token:
            raise ExecutionError(INVALID_TOKEN, "credentials.access_token is required")
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
        }
        if method == "GET":
            return self._http_factory(), headers
        return self._http_factory(max_retries=0), headers

    def _call(
        self,
        credentials: dict,
        method: str,
        path: str,
        *,
        query: Optional[dict] = None,
        body: Optional[dict] = None,
    ) -> dict:
        http, headers = self._http(credentials, method)
        kwargs: dict = {"headers": headers}
        if query:
            kwargs["params"] = query
        if body is not None:
            kwargs["json"] = body
            kwargs["headers"] = {**headers, "Content-Type": "application/json"}
        return _ok(_json_or_empty(http.request(method, path, **kwargs)))

    # -- Identity -------------------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "GET", "/v2/user")
        # Gumroad's /v2/user returns the creator's profile (id, name, email,
        # bio, etc.) — no API token / refresh token / webhook secret echoed
        # back. The email field is the product the agent was granted access
        # to, not a credential, so leave it alone per the scrubbing rule.
        return {
            "success": payload.get("success", True),
            "user": payload.get("user") or {},
        }

    # -- Storefront profile ---------------------------------------------------

    def _get_profile_custom_html(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "GET", "/v2/user/custom_html")
        return _pluck(
            payload,
            ("custom_html", "rendered_html", "has_landing_page", "profile_url"),
        )

    def _update_profile_custom_html(self, params: dict, credentials: dict) -> dict:
        if "custom_html" not in params:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: custom_html")
        payload = self._call(
            credentials,
            "PUT",
            "/v2/user/custom_html",
            body={"custom_html": params["custom_html"]},
        )
        return _pluck(
            payload,
            (
                "custom_html",
                "previous_custom_html",
                "sanitization_report",
                "profile_url",
                "warning",
            ),
        )

    def _preview_profile_custom_html(self, params: dict, credentials: dict) -> dict:
        body = {"custom_html": _required(params, "custom_html")}
        payload = self._call(
            credentials, "POST", "/v2/user/preview_custom_html", body=body
        )
        return _pluck(payload, ("custom_html", "sanitization_report", "warning"))

    def _list_media(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "GET", "/v2/media")
        return {
            "success": payload.get("success", True),
            "media": payload.get("media") or [],
        }

    def _upload_media(self, params: dict, credentials: dict) -> dict:
        body = {"url": _required(params, "url")}
        if params.get("name"):
            body["name"] = params["name"]
        payload = self._call(credentials, "POST", "/v2/media", body=body)
        return {
            "success": payload.get("success", True),
            "media": payload.get("media") or {},
        }

    def _delete_media(self, params: dict, credentials: dict) -> dict:
        media_id = _seg(params, "media_id")
        payload = self._call(credentials, "DELETE", f"/v2/media/{media_id}")
        return {"success": payload.get("success", True)}

    # -- Products -------------------------------------------------------------

    def _list_products(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            credentials, "GET", "/v2/products", query=_pick(params, ["page_key"])
        )
        return {
            "success": payload.get("success", True),
            "products": payload.get("products") or [],
            "next_page_key": payload.get("next_page_key"),
            "next_page_url": payload.get("next_page_url"),
        }

    def _get_product(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        payload = self._call(credentials, "GET", f"/v2/products/{product_id}")
        product = payload.get("product")
        if not product:
            raise ExecutionError(NOT_FOUND, f"product {product_id} not found")
        return {"success": payload.get("success", True), "product": product}

    def _update_product(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        action = params.get("action") or "enable"
        if action not in ("enable", "disable"):
            raise ExecutionError(BAD_REQUEST, "action must be 'enable' or 'disable'")
        payload = self._call(credentials, "PUT", f"/v2/products/{product_id}/{action}")
        return {
            "success": payload.get("success", True),
            "product": payload.get("product") or {"id": product_id},
        }

    def _delete_product(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        payload = self._call(credentials, "DELETE", f"/v2/products/{product_id}")
        return {"success": payload.get("success", True)}

    def _list_categories(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "GET", "/v2/categories")
        return {
            "success": payload.get("success", True),
            "categories": payload.get("categories") or [],
        }

    def _create_product(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        if params.get("price") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: price")
        body = _pick(params, _PRODUCT_CREATE_FIELDS)
        payload = self._call(credentials, "POST", "/v2/products", body=body)
        return {
            "success": payload.get("success", True),
            "product": payload.get("product") or {},
            "warning": payload.get("warning"),
        }

    def _edit_product(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        body = _pick(params, _PRODUCT_EDIT_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to change")
        payload = self._call(
            credentials, "PUT", f"/v2/products/{product_id}", body=body
        )
        return {
            "success": payload.get("success", True),
            "product": payload.get("product") or {},
            "warning": payload.get("warning"),
            "file_id_mappings": payload.get("file_id_mappings") or {},
        }

    # -- Product file uploads -------------------------------------------------

    def _presign_file_upload(self, params: dict, credentials: dict) -> dict:
        body = {
            "filename": _required(params, "filename"),
            "file_size": _required(params, "file_size"),
        }
        payload = self._call(credentials, "POST", "/v2/files/presign", body=body)
        # parts[].presigned_url is a 15-minute, single-object S3 write URL the
        # caller must PUT bytes to; it grants no access to the Gumroad account.
        return _pluck(payload, ("upload_id", "key", "file_url", "parts"))

    def _complete_file_upload(self, params: dict, credentials: dict) -> dict:
        body = _upload_session(params)
        parts = _required(params, "parts")
        body["parts"] = [
            {"part_number": part.get("part_number"), "etag": part.get("etag")}
            for part in parts
        ]
        if any(p["part_number"] is None or not p["etag"] for p in body["parts"]):
            raise ExecutionError(BAD_REQUEST, "each part needs part_number and etag")
        payload = self._call(credentials, "POST", "/v2/files/complete", body=body)
        return _pluck(payload, ("file_url",))

    def _abort_file_upload(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            credentials, "POST", "/v2/files/abort", body=_upload_session(params)
        )
        return _pluck(payload, ("status",))

    def _set_product_thumbnail(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        body = {"url": _required(params, "url")}
        payload = self._call(
            credentials, "POST", f"/v2/products/{product_id}/thumbnail", body=body
        )
        return {
            "success": payload.get("success", True),
            "thumbnail": payload.get("thumbnail"),
        }

    def _delete_product_thumbnail(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        payload = self._call(
            credentials, "DELETE", f"/v2/products/{product_id}/thumbnail"
        )
        return {"success": payload.get("success", True)}

    def _add_product_cover(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        body = {"url": _required(params, "url")}
        payload = self._call(
            credentials, "POST", f"/v2/products/{product_id}/covers", body=body
        )
        return _covers(payload)

    def _delete_product_cover(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        cover_id = _seg(params, "cover_id")
        payload = self._call(
            credentials, "DELETE", f"/v2/products/{product_id}/covers/{cover_id}"
        )
        return _covers(payload)

    def _list_product_reviews(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        payload = self._call(
            credentials,
            "GET",
            f"/v2/products/{product_id}/reviews",
            query=_pick(params, ["page_key"]),
        )
        return {
            "success": payload.get("success", True),
            "product_reviews": payload.get("product_reviews") or [],
            "next_page_key": payload.get("next_page_key"),
            "next_page_url": payload.get("next_page_url"),
        }

    def _get_refund_policy(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "GET", "/v2/refund_policy")
        return {
            "success": payload.get("success", True),
            "refund_policy": payload.get("refund_policy") or {},
        }

    def _update_refund_policy(self, params: dict, credentials: dict) -> dict:
        body = {"refund_period": _required(params, "refund_period")}
        if params.get("fine_print") is not None:
            body["fine_print"] = params["fine_print"]
        payload = self._call(credentials, "PUT", "/v2/refund_policy", body=body)
        return {
            "success": payload.get("success", True),
            "refund_policy": payload.get("refund_policy") or {},
        }

    # -- Sales ----------------------------------------------------------------

    def _list_sales(self, params: dict, credentials: dict) -> dict:
        query: dict = {}
        for key in (
            "after",
            "before",
            "product_id",
            "email",
            "order_id",
            "name",
            "license_key",
            "page_key",
        ):
            value = params.get(key)
            if value:
                query[key] = value
        payload = self._call(credentials, "GET", "/v2/sales", query=query)
        return {
            "success": payload.get("success", True),
            "sales": payload.get("sales") or [],
            "next_page_url": payload.get("next_page_url"),
            "next_page_key": payload.get("next_page_key"),
        }

    def _get_sale(self, params: dict, credentials: dict) -> dict:
        sale_id = _seg(params, "sale_id")
        payload = self._call(credentials, "GET", f"/v2/sales/{sale_id}")
        sale = payload.get("sale")
        if not sale:
            raise ExecutionError(NOT_FOUND, f"sale {sale_id} not found")
        return {"success": payload.get("success", True), "sale": sale}

    def _mark_sale_as_shipped(self, params: dict, credentials: dict) -> dict:
        sale_id = _seg(params, "sale_id")
        body = _pick(params, ["tracking_url"]) or None
        payload = self._call(
            credentials, "PUT", f"/v2/sales/{sale_id}/mark_as_shipped", body=body
        )
        return {
            "success": payload.get("success", True),
            "sale": payload.get("sale") or {},
        }

    def _refund_sale(self, params: dict, credentials: dict) -> dict:
        sale_id = _seg(params, "sale_id")
        body = None
        amount = params.get("amount_cents")
        if amount is not None:
            body = {"amount_cents": int(amount)}
        payload = self._call(
            credentials, "PUT", f"/v2/sales/{sale_id}/refund", body=body
        )
        return {
            "success": payload.get("success", True),
            "sale": payload.get("sale") or {},
        }

    def _revoke_sale_access(self, params: dict, credentials: dict) -> dict:
        return self._sale_action(params, credentials, "PUT", "revoke_access")

    def _restore_sale_access(self, params: dict, credentials: dict) -> dict:
        return self._sale_action(params, credentials, "PUT", "undo_revoke_access")

    def _resend_sale_receipt(self, params: dict, credentials: dict) -> dict:
        return self._sale_action(params, credentials, "POST", "resend_receipt")

    def _sale_action(
        self, params: dict, credentials: dict, method: str, action: str
    ) -> dict:
        sale_id = _seg(params, "sale_id")
        payload = self._call(credentials, method, f"/v2/sales/{sale_id}/{action}")
        return {
            "success": payload.get("success", True),
            "sale": payload.get("sale") or {},
        }

    # -- Variants -------------------------------------------------------------

    def _list_variants(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        payload = self._call(
            credentials, "GET", f"/v2/products/{product_id}/variant_categories"
        )
        return {
            "success": payload.get("success", True),
            "variant_categories": payload.get("variant_categories") or [],
        }

    def _create_variant_category(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        body = {"title": _required(params, "title")}
        payload = self._call(
            credentials,
            "POST",
            f"/v2/products/{product_id}/variant_categories",
            body=body,
        )
        return _variant_category(payload)

    def _get_variant_category(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "GET", _variant_category_path(params))
        return _variant_category(payload)

    def _update_variant_category(self, params: dict, credentials: dict) -> dict:
        body = {"title": _required(params, "title")}
        payload = self._call(
            credentials, "PUT", _variant_category_path(params), body=body
        )
        return _variant_category(payload)

    def _delete_variant_category(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "DELETE", _variant_category_path(params))
        return {"success": payload.get("success", True)}

    def _list_category_variants(self, params: dict, credentials: dict) -> dict:
        path = _variant_category_path(params) + "/variants"
        payload = self._call(credentials, "GET", path)
        return {
            "success": payload.get("success", True),
            "variants": payload.get("variants") or [],
        }

    def _create_variant(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        body = _pick(params, _VARIANT_FIELDS)
        path = _variant_category_path(params) + "/variants"
        payload = self._call(credentials, "POST", path, body=body)
        return _variant(payload)

    def _get_variant(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "GET", _variant_path(params))
        return _variant(payload)

    def _update_variant(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, _VARIANT_UPDATE_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to change")
        payload = self._call(credentials, "PUT", _variant_path(params), body=body)
        return _variant(payload)

    def _delete_variant(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "DELETE", _variant_path(params))
        return {"success": payload.get("success", True)}

    # -- Offer codes ----------------------------------------------------------

    def _create_offer_code(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        name = _required(params, "name")
        amount_off = params.get("amount_off")
        if amount_off is None:
            raise ExecutionError(BAD_REQUEST, "amount_off is required")
        offer_type = params.get("offer_type") or "percent"
        if offer_type not in ("cents", "percent"):
            raise ExecutionError(BAD_REQUEST, "offer_type must be 'cents' or 'percent'")

        body: dict = {
            "name": name,
            "amount_off": int(amount_off),
            "offer_type": offer_type,
        }
        if params.get("max_purchase_count") is not None:
            body["max_purchase_count"] = int(params["max_purchase_count"])
        if params.get("universal") is not None:
            body["universal"] = bool(params["universal"])
        body.update(_offer_code_extra(params))
        payload = self._call(
            credentials, "POST", f"/v2/products/{product_id}/offer_codes", body=body
        )
        return _offer_code(payload)

    def _list_offer_codes(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        payload = self._call(
            credentials, "GET", f"/v2/products/{product_id}/offer_codes"
        )
        return {
            "success": payload.get("success", True),
            "offer_codes": payload.get("offer_codes") or [],
        }

    def _delete_offer_code(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        offer_code_id = _seg(params, "offer_code_id")
        payload = self._call(
            credentials,
            "DELETE",
            f"/v2/products/{product_id}/offer_codes/{offer_code_id}",
        )
        return {"success": payload.get("success", True)}

    def _get_offer_code(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        offer_code_id = _seg(params, "offer_code_id")
        payload = self._call(
            credentials,
            "GET",
            f"/v2/products/{product_id}/offer_codes/{offer_code_id}",
        )
        return _offer_code(payload)

    def _update_offer_code(self, params: dict, credentials: dict) -> dict:
        offer_code_id = _seg(params, "offer_code_id")
        body = _pick(params, ("max_purchase_count",)) | _offer_code_extra(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to change")
        if params.get("product_id"):
            product_id = _seg(params, "product_id")
            path = f"/v2/products/{product_id}/offer_codes/{offer_code_id}"
        else:
            path = f"/v2/offer_codes/{offer_code_id}"
        payload = self._call(credentials, "PUT", path, body=body)
        return _offer_code(payload)

    def _list_store_offer_codes(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ["page_key"])
        if params.get("auto_apply") is not None:
            query["auto_apply"] = _flag(params["auto_apply"])
        payload = self._call(credentials, "GET", "/v2/offer_codes", query=query)
        return {
            "success": payload.get("success", True),
            "offer_codes": payload.get("offer_codes") or [],
            "next_page_key": payload.get("next_page_key"),
            "next_page_url": payload.get("next_page_url"),
        }

    def _get_store_offer_code(self, params: dict, credentials: dict) -> dict:
        offer_code_id = _seg(params, "offer_code_id")
        payload = self._call(credentials, "GET", f"/v2/offer_codes/{offer_code_id}")
        return _offer_code(payload)

    # -- Custom fields --------------------------------------------------------

    def _list_custom_fields(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        payload = self._call(
            credentials, "GET", f"/v2/products/{product_id}/custom_fields"
        )
        return {
            "success": payload.get("success", True),
            "custom_fields": payload.get("custom_fields") or [],
        }

    def _create_custom_field(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        body = {
            "name": _required(params, "name"),
            "required": _flag(params.get("required")),
        }
        if params.get("type"):
            body["type"] = params["type"]
        payload = self._call(
            credentials,
            "POST",
            f"/v2/products/{product_id}/custom_fields",
            body=body,
        )
        return _custom_field(payload)

    def _update_custom_field(self, params: dict, credentials: dict) -> dict:
        if params.get("required") is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: required")
        body = {"required": _flag(params["required"])}
        payload = self._call(credentials, "PUT", _custom_field_path(params), body=body)
        return _custom_field(payload)

    def _delete_custom_field(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "DELETE", _custom_field_path(params))
        return {"success": payload.get("success", True)}

    # -- Subscribers ----------------------------------------------------------

    def _list_subscribers(self, params: dict, credentials: dict) -> dict:
        product_id = _seg(params, "product_id")
        query = _pick(params, ["email", "page_key"])
        if params.get("paginated") is not None:
            query["paginated"] = _flag(params["paginated"])
        payload = self._call(
            credentials, "GET", f"/v2/products/{product_id}/subscribers", query=query
        )
        return {
            "success": payload.get("success", True),
            "subscribers": payload.get("subscribers") or [],
            "next_page_key": payload.get("next_page_key"),
            "next_page_url": payload.get("next_page_url"),
        }

    def _get_subscriber(self, params: dict, credentials: dict) -> dict:
        subscriber_id = _seg(params, "subscriber_id")
        payload = self._call(credentials, "GET", f"/v2/subscribers/{subscriber_id}")
        subscriber = payload.get("subscriber")
        if not subscriber:
            raise ExecutionError(NOT_FOUND, f"subscriber {subscriber_id} not found")
        return {"success": payload.get("success", True), "subscriber": subscriber}

    # -- Licenses -------------------------------------------------------------

    def _verify_license(self, params: dict, credentials: dict) -> dict:
        product_id = _required(params, "product_id")
        license_key = _required(params, "license_key")
        increment = params.get("increment_uses_count")
        body: dict = {
            "product_id": product_id,
            "license_key": license_key,
        }
        if increment is not None:
            body["increment_uses_count"] = bool(increment)
        payload = self._call(credentials, "POST", "/v2/licenses/verify", body=body)
        return _license(payload)

    def _enable_license(self, params: dict, credentials: dict) -> dict:
        return self._license_action(params, credentials, "/v2/licenses/enable")

    def _disable_license(self, params: dict, credentials: dict) -> dict:
        return self._license_action(params, credentials, "/v2/licenses/disable")

    def _decrement_uses_count(self, params: dict, credentials: dict) -> dict:
        return self._license_action(
            params, credentials, "/v2/licenses/decrement_uses_count"
        )

    def _rotate_license(self, params: dict, credentials: dict) -> dict:
        return self._license_action(params, credentials, "/v2/licenses/rotate")

    def _license_action(self, params: dict, credentials: dict, path: str) -> dict:
        product_id = _required(params, "product_id")
        license_key = _required(params, "license_key")
        body = {"product_id": product_id, "license_key": license_key}
        payload = self._call(credentials, "PUT", path, body=body)
        return _license(payload)

    # -- Payouts --------------------------------------------------------------

    def _list_payouts(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ["after", "before", "page_key"])
        if params.get("include_upcoming") is not None:
            query["include_upcoming"] = _flag(params["include_upcoming"])
        payload = self._call(credentials, "GET", "/v2/payouts", query=query)
        return {
            "success": payload.get("success", True),
            "payouts": payload.get("payouts") or [],
            "next_page_key": payload.get("next_page_key"),
            "next_page_url": payload.get("next_page_url"),
        }

    def _get_payout(self, params: dict, credentials: dict) -> dict:
        payout_id = _seg(params, "payout_id")
        payload = self._call(
            credentials,
            "GET",
            f"/v2/payouts/{payout_id}",
            query=_payout_detail_query(params),
        )
        return {
            "success": payload.get("success", True),
            "payout": payload.get("payout") or {},
        }

    def _list_upcoming_payouts(self, params: dict, credentials: dict) -> dict:
        payload = self._call(
            credentials,
            "GET",
            "/v2/payouts/upcoming",
            query=_payout_detail_query(params),
        )
        return {
            "success": payload.get("success", True),
            "payouts": payload.get("payouts") or [],
        }

    # -- Audience emails ------------------------------------------------------

    def _list_emails(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ["type", "page_key"])
        payload = self._call(credentials, "GET", "/v2/emails", query=query)
        return {
            "success": payload.get("success", True),
            "emails": payload.get("emails") or [],
            "next_page_key": payload.get("next_page_key"),
            "next_page_url": payload.get("next_page_url"),
        }

    def _get_email(self, params: dict, credentials: dict) -> dict:
        email_id = _seg(params, "email_id")
        payload = self._call(credentials, "GET", f"/v2/emails/{email_id}")
        return _email(payload)

    def _create_email(self, params: dict, credentials: dict) -> dict:
        _required(params, "subject")
        _required(params, "body")
        if params.get("audience") == "product":
            _required(params, "product_id")
        body = _pick(params, ["subject", "body", "audience", "product_id"])
        if params.get("publish") is not None:
            body["publish"] = _flag(params["publish"])
        payload = self._call(credentials, "POST", "/v2/emails", body=body)
        return _email(payload)

    def _preview_email(self, params: dict, credentials: dict) -> dict:
        email_id = _seg(params, "email_id")
        payload = self._call(credentials, "POST", f"/v2/emails/{email_id}/preview")
        return {
            **_email(payload),
            "preview_url": payload.get("preview_url"),
            "message": payload.get("message"),
        }

    def _send_email(self, params: dict, credentials: dict) -> dict:
        return self._email_action(params, credentials, "POST", "send")

    def _schedule_email(self, params: dict, credentials: dict) -> dict:
        body = {"to_be_published_at": _required(params, "to_be_published_at")}
        return self._email_action(params, credentials, "POST", "schedule", body)

    def _unschedule_email(self, params: dict, credentials: dict) -> dict:
        return self._email_action(params, credentials, "POST", "unschedule")

    def _delete_email(self, params: dict, credentials: dict) -> dict:
        email_id = _seg(params, "email_id")
        payload = self._call(credentials, "DELETE", f"/v2/emails/{email_id}")
        return {"success": payload.get("success", True)}

    def _email_action(
        self,
        params: dict,
        credentials: dict,
        method: str,
        action: str,
        body: Optional[dict] = None,
    ) -> dict:
        email_id = _seg(params, "email_id")
        payload = self._call(
            credentials, method, f"/v2/emails/{email_id}/{action}", body=body
        )
        return _email(payload)

    # -- Workflows ------------------------------------------------------------

    def _list_workflows(self, params: dict, credentials: dict) -> dict:
        payload = self._call(credentials, "GET", "/v2/workflows")
        return {
            "success": payload.get("success", True),
            "workflows": payload.get("workflows") or [],
        }

    def _get_workflow(self, params: dict, credentials: dict) -> dict:
        workflow_id = _seg(params, "workflow_id")
        payload = self._call(credentials, "GET", f"/v2/workflows/{workflow_id}")
        return {
            "success": payload.get("success", True),
            "workflow": payload.get("workflow") or {},
        }

    def _create_workflow_email(self, params: dict, credentials: dict) -> dict:
        workflow_id = _seg(params, "workflow_id")
        for name in ("subject", "body", "delay_unit"):
            _required(params, name)
        if params.get("delay_amount") is None:
            raise ExecutionError(
                BAD_REQUEST, "missing required parameter: delay_amount"
            )
        body = _pick(params, _WORKFLOW_EMAIL_FIELDS)
        payload = self._call(
            credentials, "POST", f"/v2/workflows/{workflow_id}/emails", body=body
        )
        return _email(payload)

    def _update_workflow_email(self, params: dict, credentials: dict) -> dict:
        workflow_id = _seg(params, "workflow_id")
        email_id = _seg(params, "email_id")
        body = _pick(params, _WORKFLOW_EMAIL_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to change")
        if ("delay_amount" in body) != ("delay_unit" in body):
            raise ExecutionError(
                BAD_REQUEST, "delay_amount and delay_unit must be provided together"
            )
        payload = self._call(
            credentials,
            "PUT",
            f"/v2/workflows/{workflow_id}/emails/{email_id}",
            body=body,
        )
        return _email(payload)

    # -- Tax center -----------------------------------------------------------

    def _list_tax_forms(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("year") is not None:
            query["year"] = str(int(params["year"]))
        payload = self._call(credentials, "GET", "/v2/tax_forms", query=query)
        return {
            "success": payload.get("success", True),
            "tax_forms": payload.get("tax_forms") or [],
        }

    def _get_earnings(self, params: dict, credentials: dict) -> dict:
        year = str(int(_required(params, "year")))
        payload = self._call(credentials, "GET", "/v2/earnings", query={"year": year})
        return {
            key: payload.get(key)
            for key in (
                "success",
                "year",
                "currency",
                "gross_cents",
                "fees_cents",
                "taxes_cents",
                "affiliate_credit_cents",
                "net_cents",
            )
        }

    # -- Webhooks (resource subscriptions) -------------------------------------

    def _list_resource_subscriptions(self, params: dict, credentials: dict) -> dict:
        resource_name = params.get("resource_name") or "sale"
        query = {"resource_name": resource_name}
        if params.get("current_oauth_application_only") is not None:
            query["current_oauth_application_only"] = _flag(
                params["current_oauth_application_only"]
            )
        payload = self._call(
            credentials, "GET", "/v2/resource_subscriptions", query=query
        )
        return {
            "success": payload.get("success", True),
            "resource_subscriptions": payload.get("resource_subscriptions") or [],
        }

    def _create_resource_subscription(self, params: dict, credentials: dict) -> dict:
        body = {
            "resource_name": _required(params, "resource_name"),
            "post_url": _required(params, "post_url"),
        }
        payload = self._call(
            credentials, "PUT", "/v2/resource_subscriptions", body=body
        )
        return {
            "success": payload.get("success", True),
            "resource_subscription": payload.get("resource_subscription") or {},
        }

    def _delete_resource_subscription(self, params: dict, credentials: dict) -> dict:
        subscription_id = _seg(params, "resource_subscription_id")
        payload = self._call(
            credentials, "DELETE", f"/v2/resource_subscriptions/{subscription_id}"
        )
        return {"success": payload.get("success", True)}

    def _test_resource_subscription(self, params: dict, credentials: dict) -> dict:
        subscription_id = _seg(params, "resource_subscription_id")
        payload = self._call(
            credentials,
            "POST",
            f"/v2/resource_subscriptions/{subscription_id}/test_event",
        )
        return {
            "success": payload.get("success", True),
            "message": payload.get("message"),
            "source": payload.get("source"),
            "payload": payload.get("payload") or {},
        }


# -- Helpers -----------------------------------------------------------------

_PRODUCT_COMMON_FIELDS = (
    "name",
    "description",
    "custom_permalink",
    "price",
    "price_currency_type",
    "customizable_price",
    "suggested_price_cents",
    "max_purchase_count",
    "category",
    "tags",
    "custom_summary",
    "refund_period",
    "refund_fine_print",
)

_PRODUCT_CREATE_FIELDS = _PRODUCT_COMMON_FIELDS + (
    "native_type",
    "subscription_duration",
    "draft",
    "rich_content",
    "files",
)

_PRODUCT_EDIT_FIELDS = _PRODUCT_COMMON_FIELDS + (
    "quantity_enabled",
    "is_adult",
    "display_product_reviews",
    "should_show_sales_count",
    "custom_receipt",
    "cover_ids",
    "custom_html",
    "rich_content",
    "has_same_rich_content_for_all_variants",
    "files",
)


_VARIANT_FIELDS = (
    "name",
    "description",
    "price_difference_cents",
    "max_purchase_count",
)

_VARIANT_UPDATE_FIELDS = _VARIANT_FIELDS + ("rich_content",)


def _upload_session(params: dict) -> dict:
    key = _required(params, "key")
    if not str(key).startswith("attachments/"):
        raise ExecutionError(
            BAD_REQUEST, "key must be the value from presign_file_upload"
        )
    return {"upload_id": _required(params, "upload_id"), "key": key}


def _variant_category_path(params: dict) -> str:
    product_id = _seg(params, "product_id")
    category_id = _seg(params, "variant_category_id")
    return f"/v2/products/{product_id}/variant_categories/{category_id}"


def _variant_path(params: dict) -> str:
    variant_id = _seg(params, "variant_id")
    return f"{_variant_category_path(params)}/variants/{variant_id}"


def _variant_category(payload: dict) -> dict:
    return {
        "success": payload.get("success", True),
        "variant_category": payload.get("variant_category") or {},
    }


def _variant(payload: dict) -> dict:
    return {
        "success": payload.get("success", True),
        "variant": payload.get("variant") or {},
    }


_OFFER_CODE_EXTRA_FIELDS = (
    "minimum_amount_cents",
    "auto_apply",
    "sale_label",
    "valid_at",
    "expires_at",
)


def _offer_code_extra(params: dict) -> dict:
    body = _pick(params, _OFFER_CODE_EXTRA_FIELDS)
    for key in ("valid_at", "expires_at"):
        if key in params and params[key] in (None, ""):
            body[key] = None
    return body


def _offer_code(payload: dict) -> dict:
    return {
        "success": payload.get("success", True),
        "offer_code": payload.get("offer_code") or {},
    }


def _custom_field_path(params: dict) -> str:
    product_id = _seg(params, "product_id")
    name = _seg(params, "name")
    return f"/v2/products/{product_id}/custom_fields/{name}"


def _custom_field(payload: dict) -> dict:
    return {
        "success": payload.get("success", True),
        "custom_field": payload.get("custom_field") or {},
    }


def _payout_detail_query(params: dict) -> dict:
    return {
        key: _flag(params[key])
        for key in ("include_sales", "include_transactions")
        if params.get(key) is not None
    }


_WORKFLOW_EMAIL_FIELDS = ("subject", "body", "delay_amount", "delay_unit")


def _email(payload: dict) -> dict:
    return {
        "success": payload.get("success", True),
        "email": payload.get("email") or {},
    }


def _license(payload: dict) -> dict:
    result = {
        "success": payload.get("success", True),
        "uses": payload.get("uses"),
        "purchase": payload.get("purchase") or {},
    }
    if payload.get("imported_customer"):
        result["imported_customer"] = payload["imported_customer"]
    return result


def _pluck(payload: dict, keys) -> dict:
    result = {"success": payload.get("success", True)}
    result.update({key: payload.get(key) for key in keys})
    return result


def _covers(payload: dict) -> dict:
    return {
        "success": payload.get("success", True),
        "covers": payload.get("covers") or [],
        "main_cover_id": payload.get("main_cover_id"),
    }


def _required(params: dict, name: str):
    value = params.get(name)
    if value in (None, "", []):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return value


def _seg(params: dict, name: str) -> str:
    value = str(_required(params, name))
    if value in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid {name}")
    return quote(value, safe="")


def _ok(payload: dict) -> dict:
    # Gumroad reports most failures as HTTP 200 with success=false.
    if payload.get("success") is False:
        message = payload.get("message") or "Gumroad rejected the request"
        code = NOT_FOUND if "not found" in message.lower() else BAD_REQUEST
        raise ExecutionError(code, message)
    return payload


def _pick(params: dict, keys) -> dict:
    return {key: params[key] for key in keys if params.get(key) is not None}


def _flag(value) -> str:
    return "true" if value else "false"


def _json_or_empty(resp) -> dict:
    if resp is None or getattr(resp, "status_code", 200) == 204:
        return {}
    if not getattr(resp, "content", b""):
        return {}
    try:
        return resp.json()
    except ValueError:
        return {}
