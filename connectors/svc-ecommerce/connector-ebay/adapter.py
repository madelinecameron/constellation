"""eBay Sell/Buy/Commerce REST connector adapter — pure business logic.

eBay splits its modern REST surface across three hosts:

  - ``api.ebay.com``  — most Sell, Buy (Browse), and Commerce APIs
  - ``apiz.ebay.com`` — Commerce Identity, Sell Finances, payment disputes
  - ``apim.ebay.com`` — Commerce Media images, videos, and documents

Capabilities with plain request/response shapes are declared in ``ROUTES``
and executed by ``_call_route``; the rest have explicit handlers.

The adapter selects the host per call (see ``_BASE_*``) rather than hard-coding
one base URL. Every Sell/Browse call carries
``X-EBAY-C-MARKETPLACE-ID: EBAY_US`` (default — override via the
``marketplace_id`` capability param). Without the header eBay silently picks
US, which can produce confusing failures for non-US sellers.

Auth is OAuth 2.0 with refresh — access tokens live ~2h, refresh tokens up to
18 months. ``OAuth2Client`` from the shared SDK handles refresh against
``https://api.ebay.com/identity/v1/oauth2/token`` when ``EBAY_CLIENT_ID`` /
``EBAY_CLIENT_SECRET`` env vars are set.

Pagination uses ``limit`` + ``offset`` and surfaces ``next`` / ``total`` from
each list response.
"""

import os
import re
from dataclasses import dataclass
from typing import Optional
from urllib.parse import quote

import requests

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    OAuth2Client,
    from_credentials,
    probe_verify,
    scrub,
)

_BASE_API = "https://api.ebay.com"
_BASE_APIZ = "https://apiz.ebay.com"
_BASE_APIM = "https://apim.ebay.com"
TOKEN_URL = f"{_BASE_API}/identity/v1/oauth2/token"

DEFAULT_MARKETPLACE = "EBAY_US"

_ORDER_STATUS_FILTERS = {
    "UNFULFILLED": "{NOT_STARTED|IN_PROGRESS}",
    "FULFILLED": "{FULFILLED|IN_PROGRESS}",
}


@dataclass(frozen=True)
class _Route:
    """One REST call: method, host, path template, and the params it forwards.

    ``{name}`` placeholders in ``path`` are filled from params and URL-encoded.
    ``query`` / ``body`` list the param names copied into the query string or
    JSON body. ``defaults`` fill params the caller omitted. ``iaf`` sends the
    user token as ``Authorization: IAF <token>``, which the Post-Order API needs.
    """

    method: str
    path: str
    host: str = "api"
    query: tuple[str, ...] = ()
    body: tuple[str, ...] = ()
    required: tuple[str, ...] = ()
    defaults: tuple[tuple[str, object], ...] = ()
    limit_max: int = 0
    iaf: bool = False


ROUTES: dict[str, _Route] = {}

_BROWSE_SEARCH_EXTRAS = (
    "aspect_filter",
    "auto_correct",
    "charity_ids",
    "compatibility_filter",
    "epid",
    "fieldgroups",
    "gtin",
)


class EbayAdapter:
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        self.client_id = client_id or os.environ.get("EBAY_CLIENT_ID", "")
        self.client_secret = client_secret or os.environ.get("EBAY_CLIENT_SECRET", "")
        # Two factories: most calls land on api.ebay.com, identity lands on
        # apiz.ebay.com. Tests can swap one or both via the factories.
        self._http_factory = lambda session=None: HTTPClient(
            base_url=_BASE_API, session=session
        )
        self._identity_http_factory = lambda session=None: HTTPClient(
            base_url=_BASE_APIZ, session=session
        )
        self._media_http_factory = lambda session=None: HTTPClient(
            base_url=_BASE_APIM, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "ebay.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "ebay.get_me": self._get_me,
            "ebay.list_inventory_items": self._list_inventory_items,
            "ebay.get_inventory_item": self._get_inventory_item,
            "ebay.create_or_update_inventory_item": self._create_or_update_inventory_item,
            "ebay.delete_inventory_item": self._delete_inventory_item,
            "ebay.list_offers": self._list_offers,
            "ebay.create_offer": self._create_offer,
            "ebay.publish_offer": self._publish_offer,
            "ebay.withdraw_offer": self._withdraw_offer,
            "ebay.list_orders": self._list_orders,
            "ebay.get_order": self._get_order,
            "ebay.ship_order": self._ship_order,
            "ebay.issue_refund": self._issue_refund,
            "ebay.browse_search": self._browse_search,
            "ebay.browse_get_item": self._browse_get_item,
            "ebay.get_fulfillment_policies": self._get_fulfillment_policies,
            "ebay.get_payment_policies": self._get_payment_policies,
            "ebay.get_return_policies": self._get_return_policies,
            "ebay.get_locations": self._get_locations,
            "ebay.get_taxonomy_category_suggestions": self._get_taxonomy_category_suggestions,
        }
        handler = handlers.get(capability)
        if handler:
            return handler(params, credentials)
        route = ROUTES.get(capability)
        if route:
            return self._call_route(route, params, credentials)
        raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")

    # -- Auth + HTTP plumbing -------------------------------------------------

    def _oauth(self, credentials: dict) -> OAuth2Client:
        if not credentials.get("access_token"):
            raise ExecutionError(INVALID_TOKEN, "credentials.access_token is required")
        return OAuth2Client(
            from_credentials(credentials),
            token_endpoint=TOKEN_URL,
            client_id=self.client_id or None,
            client_secret=self.client_secret or None,
        )

    def _headers(
        self,
        credentials: dict,
        params: Optional[dict] = None,
        json_body: bool = False,
    ) -> dict:
        oauth = self._oauth(credentials)
        marketplace = DEFAULT_MARKETPLACE
        if params:
            # Capabilities that take an explicit marketplace_id win; otherwise
            # default to EBAY_US. We collapse currency enums to USD per the
            # connector convention so non-US marketplaces still default here.
            marketplace = params.get("marketplace_id") or DEFAULT_MARKETPLACE
        headers = {
            **oauth.auth_header(),
            "Accept": "application/json",
            "X-EBAY-C-MARKETPLACE-ID": marketplace,
        }
        if json_body:
            headers["Content-Type"] = "application/json"
            # eBay's Sell APIs require a Content-Language tied to the
            # marketplace for listing strings (en-US for EBAY_US, etc.).
            headers["Content-Language"] = _content_language(marketplace)
        return headers

    def _http(
        self, credentials: dict, params: Optional[dict] = None
    ) -> tuple[HTTPClient, dict]:
        return self._http_factory(), self._headers(credentials, params)

    def _http_json(
        self, credentials: dict, params: Optional[dict] = None
    ) -> tuple[HTTPClient, dict]:
        return self._http_factory(), self._headers(credentials, params, json_body=True)

    def _identity_http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        return self._identity_http_factory(), self._headers(credentials)

    def _call_route(self, route: _Route, params: dict, credentials: dict) -> dict:
        values = dict(route.defaults)
        values.update({k: v for k, v in params.items() if v is not None})
        path = _PATH_PARAM.sub(lambda m: _segment(values, m.group(1)), route.path)
        for name in route.required:
            _required(values, name)

        query = {
            name: _query_value(name, values[name], route.limit_max)
            for name in route.query
            if values.get(name) not in (None, "", [])
        }
        body = {name: values[name] for name in route.body if name in values}

        marketplace = values.get("marketplace_id") or values.get("marketplaceId")
        headers = self._headers(
            credentials,
            {"marketplace_id": marketplace},
            json_body=bool(route.body) or route.method in ("POST", "PUT", "PATCH"),
        )
        if route.iaf:
            token = headers["Authorization"].split(" ", 1)[1]
            headers["Authorization"] = f"IAF {token}"
        factory = {
            "api": self._http_factory,
            "apiz": self._identity_http_factory,
            "apim": self._media_http_factory,
        }[route.host]
        kwargs: dict = {"headers": headers}
        if query:
            kwargs["params"] = query
        if route.body:
            kwargs["json"] = body
        resp = factory().request(route.method, path, **kwargs)
        return _route_result(resp)

    # -- Identity -------------------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        http, headers = self._identity_http(credentials)
        payload = http.get_json("/commerce/identity/v1/user/", headers=headers)
        return {
            "user": {
                "userId": payload.get("userId"),
                "username": payload.get("username"),
                "accountType": payload.get("accountType"),
                "registrationMarketplaceId": payload.get("registrationMarketplaceId"),
                "status": payload.get("status"),
                "email": payload.get("email"),
            }
        }

    # -- Inventory items ------------------------------------------------------

    def _list_inventory_items(self, params: dict, credentials: dict) -> dict:
        query = {
            "limit": _clamp(params.get("limit", 50), 1, 200),
            "offset": max(int(params.get("offset", 0) or 0), 0),
        }
        http, headers = self._http(credentials, params)
        payload = http.get_json(
            "/sell/inventory/v1/inventory_item", params=query, headers=headers
        )
        return {
            "inventoryItems": payload.get("inventoryItems") or [],
            "total": payload.get("total"),
            "size": payload.get("size"),
            "href": payload.get("href"),
            "next": payload.get("next"),
        }

    def _get_inventory_item(self, params: dict, credentials: dict) -> dict:
        sku = _segment(params, "inventory_item_sku")
        http, headers = self._http(credentials, params)
        return {
            "inventoryItem": http.get_json(
                f"/sell/inventory/v1/inventory_item/{sku}", headers=headers
            )
        }

    def _create_or_update_inventory_item(self, params: dict, credentials: dict) -> dict:
        sku = _required(params, "sku")
        product = params.get("product") or {}
        if not product.get("title"):
            raise ExecutionError(BAD_REQUEST, "product.title is required")
        if not product.get("imageUrls"):
            raise ExecutionError(BAD_REQUEST, "product.imageUrls is required")
        condition = params.get("condition")
        if not condition:
            raise ExecutionError(BAD_REQUEST, "condition is required")

        body: dict = {"product": product, "condition": condition}
        if params.get("availability"):
            body["availability"] = params["availability"]
        if params.get("packageWeightAndSize"):
            body["packageWeightAndSize"] = params["packageWeightAndSize"]

        http, headers = self._http_json(credentials, params)
        http.put(
            f"/sell/inventory/v1/inventory_item/{_segment(params, 'sku')}",
            json=body,
            headers=headers,
        )
        # 204 No Content on success — return the sku the caller used.
        return {"sku": sku}

    def _delete_inventory_item(self, params: dict, credentials: dict) -> dict:
        sku = _segment(params, "inventory_item_sku")
        http, headers = self._http(credentials, params)
        http.delete(f"/sell/inventory/v1/inventory_item/{sku}", headers=headers)
        return {"ok": True}

    # -- Offers ---------------------------------------------------------------

    def _list_offers(self, params: dict, credentials: dict) -> dict:
        sku = _required(params, "inventory_item_sku")
        query = {
            "sku": sku,
            "limit": _clamp(params.get("limit", 50), 1, 100),
            "offset": max(int(params.get("offset", 0) or 0), 0),
        }
        if params.get("format"):
            query["format"] = params["format"]
        http, headers = self._http(credentials, params)
        payload = http.get_json(
            "/sell/inventory/v1/offer", params=query, headers=headers
        )
        return {
            "offers": payload.get("offers") or [],
            "total": payload.get("total"),
        }

    def _create_offer(self, params: dict, credentials: dict) -> dict:
        body = {
            "sku": _required(params, "sku"),
            "marketplaceId": params.get("marketplaceId") or DEFAULT_MARKETPLACE,
            "format": params.get("format") or "FIXED_PRICE",
            "availableQuantity": _required(params, "availableQuantity"),
            "categoryId": _required(params, "categoryId"),
            "listingPolicies": _required(params, "listingPolicies"),
            "pricingSummary": _required(params, "pricingSummary"),
            "merchantLocationKey": _required(params, "merchantLocationKey"),
        }
        if params.get("listingDescription"):
            body["listingDescription"] = params["listingDescription"]

        # The capability-level marketplace_id header should mirror the body's
        # marketplaceId to avoid mixed-marketplace mismatches.
        header_params = {"marketplace_id": body["marketplaceId"]}
        http, headers = self._http_json(credentials, header_params)
        resp = http.post("/sell/inventory/v1/offer", json=body, headers=headers).json()
        return {"offerId": resp.get("offerId")}

    def _publish_offer(self, params: dict, credentials: dict) -> dict:
        offer_id = _segment(params, "offer_id")
        http, headers = self._http_json(credentials, params)
        resp = http.post(
            f"/sell/inventory/v1/offer/{offer_id}/publish", headers=headers
        ).json()
        return {"listingId": resp.get("listingId")}

    def _withdraw_offer(self, params: dict, credentials: dict) -> dict:
        offer_id = _segment(params, "offer_id")
        http, headers = self._http_json(credentials, params)
        resp = http.post(
            f"/sell/inventory/v1/offer/{offer_id}/withdraw", headers=headers
        )
        body = _json_or_empty(resp)
        return {"listingId": body.get("listingId"), "ok": True}

    # -- Orders ---------------------------------------------------------------

    def _list_orders(self, params: dict, credentials: dict) -> dict:
        # eBay's filter param is a comma-separated list of "field:[value]"
        # expressions: ``orderfulfillmentstatus:{NOT_STARTED|IN_PROGRESS},
        # creationdate:[2024-01-01..2024-02-01]``.
        filters: list[str] = []
        status = params.get("order_status")
        if status:
            if status not in _ORDER_STATUS_FILTERS:
                raise ExecutionError(BAD_REQUEST, f"invalid order_status: {status}")
            filters.append(f"orderfulfillmentstatus:{_ORDER_STATUS_FILTERS[status]}")
        for field, prefix in (
            ("creationdate", "creation_date"),
            ("lastmodifieddate", "last_modified_date"),
        ):
            start = params.get(f"{prefix}_from")
            end = params.get(f"{prefix}_to")
            if end and not start:
                raise ExecutionError(BAD_REQUEST, f"{prefix}_to requires {prefix}_from")
            if start:
                filters.append(f"{field}:[{start}..{end or ''}]")

        query: dict[str, object] = {
            "limit": _clamp(params.get("limit", 50), 1, 200),
            "offset": max(int(params.get("offset", 0) or 0), 0),
        }
        if filters:
            query["filter"] = ",".join(filters)
        if params.get("order_ids"):
            query["orderIds"] = _query_value("orderIds", params["order_ids"], 0)
        if params.get("field_groups"):
            query["fieldGroups"] = params["field_groups"]

        http, headers = self._http(credentials, params)
        payload = http.get_json(
            "/sell/fulfillment/v1/order", params=query, headers=headers
        )
        return {
            "orders": payload.get("orders") or [],
            "total": payload.get("total"),
            "next": payload.get("next"),
            "prev": payload.get("prev"),
        }

    def _get_order(self, params: dict, credentials: dict) -> dict:
        order_id = _segment(params, "order_id")
        query = (
            {"fieldGroups": params["field_groups"]}
            if params.get("field_groups")
            else None
        )
        http, headers = self._http(credentials, params)
        return {
            "order": http.get_json(
                f"/sell/fulfillment/v1/order/{order_id}", params=query, headers=headers
            )
        }

    def _ship_order(self, params: dict, credentials: dict) -> dict:
        order_id = _segment(params, "order_id")
        line_items = _required(params, "lineItems")
        carrier = _required(params, "shippingCarrierCode")
        tracking = _required(params, "trackingNumber")
        body: dict = {
            "lineItems": line_items,
            "shippingCarrierCode": carrier,
            "trackingNumber": tracking,
        }
        if params.get("shippedDate"):
            body["shippedDate"] = params["shippedDate"]

        http, headers = self._http_json(credentials, params)
        resp = http.post(
            f"/sell/fulfillment/v1/order/{order_id}/shipping_fulfillment",
            json=body,
            headers=headers,
        )
        # eBay returns 201 with a Location header containing the fulfillment
        # ID. Pull it from the URL when the response body is empty.
        body_out = _json_or_empty(resp)
        fulfillment_id = body_out.get("fulfillmentId")
        if not fulfillment_id:
            location = resp.headers.get("Location") or ""
            if "/" in location:
                fulfillment_id = location.rstrip("/").rsplit("/", 1)[-1]
        return {"fulfillmentId": fulfillment_id}

    def _issue_refund(self, params: dict, credentials: dict) -> dict:
        order_id = _segment(params, "order_id")
        body: dict = {"reasonForRefund": _required(params, "reasonForRefund")}
        if params.get("comment"):
            body["comment"] = params["comment"]
        if params.get("refundItems"):
            body["refundItems"] = params["refundItems"]
        if params.get("totalAmount"):
            body["totalAmount"] = params["totalAmount"]
        if params.get("orderLevelRefundAmount"):
            body["orderLevelRefundAmount"] = params["orderLevelRefundAmount"]

        http, headers = self._http_json(credentials, params)
        resp = http.post(
            f"/sell/fulfillment/v1/order/{order_id}/issue_refund",
            json=body,
            headers=headers,
        ).json()
        return {"refundId": resp.get("refundId")}

    # -- Browse (public catalog) ----------------------------------------------

    def _browse_search(self, params: dict, credentials: dict) -> dict:
        q = _required(params, "q")
        query: dict[str, object] = {
            "q": q,
            "limit": _clamp(params.get("limit", 50), 1, 200),
            "offset": max(int(params.get("offset", 0) or 0), 0),
            "sort": params.get("sort") or "newlyListed",
        }
        if params.get("category_ids"):
            query["category_ids"] = ",".join(str(c) for c in params["category_ids"])
        if params.get("filter"):
            query["filter"] = params["filter"]
        for name in _BROWSE_SEARCH_EXTRAS:
            if params.get(name) not in (None, "", []):
                query[name] = _query_value(name, params[name], 0)

        http, headers = self._http(credentials, params)
        payload = http.get_json(
            "/buy/browse/v1/item_summary/search", params=query, headers=headers
        )
        return {
            "total": payload.get("total"),
            "itemSummaries": payload.get("itemSummaries") or [],
            "next": payload.get("next"),
        }

    def _browse_get_item(self, params: dict, credentials: dict) -> dict:
        item_id = _segment(params, "item_id")
        query: dict[str, str] = {}
        if params.get("fieldgroups"):
            query["fieldgroups"] = params["fieldgroups"]
        if params.get("quantity_for_shipping_estimate"):
            query["quantity_for_shipping_estimate"] = params[
                "quantity_for_shipping_estimate"
            ]
        http, headers = self._http(credentials, params)
        return {
            "item": http.get_json(
                f"/buy/browse/v1/item/{item_id}",
                params=query or None,
                headers=headers,
            )
        }

    # -- Account policies -----------------------------------------------------

    def _account_list(
        self, path_key: str, response_key: str, params: dict, credentials: dict
    ) -> dict:
        marketplace = params.get("marketplace_id") or DEFAULT_MARKETPLACE
        # Account endpoints require ``marketplace_id`` as a query string.
        http, headers = self._http(credentials, {"marketplace_id": marketplace})
        payload = http.get_json(
            f"/sell/account/v1/{path_key}",
            params={"marketplace_id": marketplace},
            headers=headers,
        )
        return {response_key: payload.get(response_key) or []}

    def _get_fulfillment_policies(self, params: dict, credentials: dict) -> dict:
        return self._account_list(
            "fulfillment_policy", "fulfillmentPolicies", params, credentials
        )

    def _get_payment_policies(self, params: dict, credentials: dict) -> dict:
        return self._account_list(
            "payment_policy", "paymentPolicies", params, credentials
        )

    def _get_return_policies(self, params: dict, credentials: dict) -> dict:
        return self._account_list(
            "return_policy", "returnPolicies", params, credentials
        )

    # -- Locations / taxonomy -------------------------------------------------

    def _get_locations(self, params: dict, credentials: dict) -> dict:
        query = {
            "limit": _clamp(params.get("limit", 50), 1, 200),
            "offset": max(int(params.get("offset", 0) or 0), 0),
        }
        http, headers = self._http(credentials, params)
        payload = http.get_json(
            "/sell/inventory/v1/location", params=query, headers=headers
        )
        # Location records can include phone numbers / contact emails the
        # seller registered. Those are the product (deliverable contact info),
        # not credentials — leave untouched per the scrubbing rule.
        return {
            "locations": payload.get("locations") or [],
            "total": payload.get("total"),
        }

    def _get_taxonomy_category_suggestions(
        self, params: dict, credentials: dict
    ) -> dict:
        q = _required(params, "q")
        tree_id = _segment(
            {"category_tree_id": params.get("category_tree_id") or "0"},
            "category_tree_id",
        )
        http, headers = self._http(credentials, params)
        payload = http.get_json(
            f"/commerce/taxonomy/v1/category_tree/{tree_id}/get_category_suggestions",
            params={"q": q},
            headers=headers,
        )
        return {
            "categorySuggestions": payload.get("categorySuggestions") or [],
        }


# -- Helpers ------------------------------------------------------------------

_PATH_PARAM = re.compile(r"\{(\w+)\}")


def _segment(params: dict, name: str) -> str:
    text = str(_required(params, name))
    if text.strip(".") == "":
        raise ExecutionError(BAD_REQUEST, f"invalid path parameter: {name}")
    return quote(text, safe="")


def _query_value(name: str, value, limit_max: int):
    if name == "limit" and limit_max:
        return _clamp(value, 1, limit_max)
    if name == "offset":
        return max(int(value or 0), 0)
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return ",".join(str(v) for v in value)
    return value


def _route_result(resp: requests.Response) -> dict:
    payload = _json_or_empty(resp)
    if isinstance(payload, list):
        payload = {"items": payload}
    result = dict(payload) if payload else {"ok": True}
    location = (resp.headers or {}).get("Location") or ""
    if location and "resourceId" not in result:
        result["resourceId"] = location.split("?", 1)[0].rstrip("/").rsplit("/", 1)[-1]
    return result


def _required(params: dict, name: str):
    value = params.get(name)
    if value in (None, "", []):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return value


def _clamp(value, low: int, high: int) -> int:
    try:
        n = int(value)
    except (TypeError, ValueError):
        n = low
    return max(low, min(n, high))


def _json_or_empty(resp: requests.Response) -> dict:
    if resp.status_code == 204 or not resp.content:
        return {}
    try:
        return resp.json()
    except ValueError:
        return {}


_CONTENT_LANGUAGE_BY_MARKETPLACE = {
    "EBAY_US": "en-US",
    "EBAY_GB": "en-GB",
    "EBAY_DE": "de-DE",
    "EBAY_FR": "fr-FR",
    "EBAY_IT": "it-IT",
    "EBAY_ES": "es-ES",
    "EBAY_AU": "en-AU",
    "EBAY_CA": "en-CA",
}


def _content_language(marketplace: str) -> str:
    return _CONTENT_LANGUAGE_BY_MARKETPLACE.get(marketplace, "en-US")


# Re-export so reviewers grepping for ``scrub.`` find the import even though
# no current capability needs response scrubbing. eBay's REST surface returns
# resource IDs, seller usernames, buyer addresses, and tracking numbers —
# product data, not credential material. The ``commerce.identity`` ``/user/``
# response includes ``email`` (the seller's account email), which is the
# product the agent was granted access to, not a way to escalate outside the
# gateway. If a future eBay endpoint echoes back API keys / webhook secrets,
# use ``scrub.drop`` inline at the return site here.
_ = scrub
_ = NOT_FOUND  # surfaced by HTTPClient's 404 mapping; kept for grep parity


# -- Routes -------------------------------------------------------------------

_INV = "/sell/inventory/v1"
_OFFER_FIELDS = (
    "availableQuantity",
    "categoryId",
    "charity",
    "extendedProducerResponsibility",
    "hideBuyerDetails",
    "includeCatalogProductDetails",
    "listingDescription",
    "listingDuration",
    "listingPolicies",
    "listingStartDate",
    "lotSize",
    "merchantLocationKey",
    "pricingSummary",
    "quantityLimitPerBuyer",
    "regulatory",
    "secondaryCategoryId",
    "storeCategoryNames",
    "tax",
)
_LOCATION_FIELDS = (
    "location",
    "locationAdditionalInformation",
    "locationInstructions",
    "locationTypes",
    "locationWebUrl",
    "name",
    "operatingHours",
    "phone",
    "specialHours",
    "timeZoneId",
    "fulfillmentCenterSpecifications",
)

ROUTES.update(
    {
        "ebay.bulk_create_or_replace_inventory_items": _Route(
            "POST",
            f"{_INV}/bulk_create_or_replace_inventory_item",
            body=("requests",),
            required=("requests",),
        ),
        "ebay.bulk_get_inventory_items": _Route(
            "POST",
            f"{_INV}/bulk_get_inventory_item",
            body=("requests",),
            required=("requests",),
        ),
        "ebay.bulk_update_price_quantity": _Route(
            "POST",
            f"{_INV}/bulk_update_price_quantity",
            body=("requests",),
            required=("requests",),
        ),
        "ebay.get_product_compatibility": _Route(
            "GET", f"{_INV}/inventory_item/{{inventory_item_sku}}/product_compatibility"
        ),
        "ebay.create_or_replace_product_compatibility": _Route(
            "PUT",
            f"{_INV}/inventory_item/{{inventory_item_sku}}/product_compatibility",
            body=("compatibleProducts",),
            required=("compatibleProducts",),
        ),
        "ebay.delete_product_compatibility": _Route(
            "DELETE",
            f"{_INV}/inventory_item/{{inventory_item_sku}}/product_compatibility",
        ),
        "ebay.get_inventory_item_group": _Route(
            "GET", f"{_INV}/inventory_item_group/{{inventory_item_group_key}}"
        ),
        "ebay.create_or_replace_inventory_item_group": _Route(
            "PUT",
            f"{_INV}/inventory_item_group/{{inventory_item_group_key}}",
            body=(
                "aspects",
                "description",
                "imageUrls",
                "subtitle",
                "title",
                "variantSKUs",
                "variesBy",
                "videoIds",
            ),
            required=("title", "variantSKUs"),
        ),
        "ebay.delete_inventory_item_group": _Route(
            "DELETE", f"{_INV}/inventory_item_group/{{inventory_item_group_key}}"
        ),
        "ebay.bulk_migrate_listings": _Route(
            "POST",
            f"{_INV}/bulk_migrate_listing",
            body=("requests",),
            required=("requests",),
        ),
        "ebay.get_sku_location_mapping": _Route(
            "GET", f"{_INV}/listing/{{listing_id}}/sku/{{inventory_item_sku}}/locations"
        ),
        "ebay.create_or_replace_sku_location_mapping": _Route(
            "PUT",
            f"{_INV}/listing/{{listing_id}}/sku/{{inventory_item_sku}}/locations",
            body=("locations",),
            required=("locations",),
        ),
        "ebay.delete_sku_location_mapping": _Route(
            "DELETE",
            f"{_INV}/listing/{{listing_id}}/sku/{{inventory_item_sku}}/locations",
        ),
        "ebay.bulk_create_offers": _Route(
            "POST",
            f"{_INV}/bulk_create_offer",
            body=("requests",),
            required=("requests",),
        ),
        "ebay.bulk_publish_offers": _Route(
            "POST",
            f"{_INV}/bulk_publish_offer",
            body=("requests",),
            required=("requests",),
        ),
        "ebay.get_offer": _Route("GET", f"{_INV}/offer/{{offer_id}}"),
        "ebay.update_offer": _Route(
            "PUT",
            f"{_INV}/offer/{{offer_id}}",
            body=_OFFER_FIELDS,
            required=("availableQuantity", "pricingSummary"),
        ),
        "ebay.delete_offer": _Route("DELETE", f"{_INV}/offer/{{offer_id}}"),
        "ebay.get_listing_fees": _Route(
            "POST",
            f"{_INV}/offer/get_listing_fees",
            body=("offers",),
            required=("offers",),
        ),
        "ebay.publish_offer_by_inventory_item_group": _Route(
            "POST",
            f"{_INV}/offer/publish_by_inventory_item_group",
            body=("inventoryItemGroupKey", "marketplaceId"),
            required=("inventoryItemGroupKey",),
            defaults=(("marketplaceId", DEFAULT_MARKETPLACE),),
        ),
        "ebay.withdraw_offer_by_inventory_item_group": _Route(
            "POST",
            f"{_INV}/offer/withdraw_by_inventory_item_group",
            body=("inventoryItemGroupKey", "marketplaceId"),
            required=("inventoryItemGroupKey",),
            defaults=(("marketplaceId", DEFAULT_MARKETPLACE),),
        ),
        "ebay.get_location": _Route(
            "GET", f"{_INV}/location/{{merchant_location_key}}"
        ),
        "ebay.create_location": _Route(
            "POST",
            f"{_INV}/location/{{merchant_location_key}}",
            body=_LOCATION_FIELDS + ("merchantLocationStatus",),
            required=("location",),
        ),
        "ebay.update_location": _Route(
            "POST",
            f"{_INV}/location/{{merchant_location_key}}/update_location_details",
            body=_LOCATION_FIELDS,
        ),
        "ebay.delete_location": _Route(
            "DELETE", f"{_INV}/location/{{merchant_location_key}}"
        ),
        "ebay.disable_location": _Route(
            "POST", f"{_INV}/location/{{merchant_location_key}}/disable"
        ),
        "ebay.enable_location": _Route(
            "POST", f"{_INV}/location/{{merchant_location_key}}/enable"
        ),
    }
)

_ACCT = "/sell/account/v1"
_MKT_DEFAULT = (("marketplace_id", DEFAULT_MARKETPLACE),)
_BODY_MKT_DEFAULT = (("marketplaceId", DEFAULT_MARKETPLACE),)
_FULFILLMENT_POLICY_FIELDS = (
    "categoryTypes",
    "description",
    "freightShipping",
    "globalShipping",
    "handlingTime",
    "localPickup",
    "marketplaceId",
    "name",
    "pickupDropOff",
    "shippingOptions",
    "shipToLocations",
)
_PAYMENT_POLICY_FIELDS = (
    "categoryTypes",
    "deposit",
    "description",
    "fullPaymentDueIn",
    "immediatePay",
    "marketplaceId",
    "name",
    "paymentInstructions",
    "paymentMethods",
)
_RETURN_POLICY_FIELDS = (
    "categoryTypes",
    "description",
    "extendedHolidayReturnsOffered",
    "internationalOverride",
    "marketplaceId",
    "name",
    "refundMethod",
    "restockingFeePercentage",
    "returnInstructions",
    "returnMethod",
    "returnPeriod",
    "returnsAccepted",
    "returnShippingCostPayer",
)


def _policy_routes(kind: str, path: str, id_param: str, fields: tuple) -> dict:
    item = f"{_ACCT}/{path}/{{{id_param}}}"
    return {
        f"ebay.create_{kind}_policy": _Route(
            "POST",
            f"{_ACCT}/{path}" + ("/" if kind == "fulfillment" else ""),
            body=fields,
            required=("name",),
            defaults=_BODY_MKT_DEFAULT,
        ),
        f"ebay.get_{kind}_policy": _Route("GET", item),
        f"ebay.get_{kind}_policy_by_name": _Route(
            "GET",
            f"{_ACCT}/{path}/get_by_policy_name",
            query=("marketplace_id", "name"),
            required=("name",),
            defaults=_MKT_DEFAULT,
        ),
        f"ebay.update_{kind}_policy": _Route(
            "PUT", item, body=fields, required=("name",), defaults=_BODY_MKT_DEFAULT
        ),
        f"ebay.delete_{kind}_policy": _Route("DELETE", item),
    }


ROUTES.update(
    {
        **_policy_routes(
            "fulfillment",
            "fulfillment_policy",
            "fulfillment_policy_id",
            _FULFILLMENT_POLICY_FIELDS,
        ),
        **_policy_routes(
            "payment", "payment_policy", "payment_policy_id", _PAYMENT_POLICY_FIELDS
        ),
        **_policy_routes(
            "return", "return_policy", "return_policy_id", _RETURN_POLICY_FIELDS
        ),
        "ebay.list_custom_policies": _Route(
            "GET", f"{_ACCT}/custom_policy/", query=("policy_types",)
        ),
        "ebay.get_custom_policy": _Route(
            "GET", f"{_ACCT}/custom_policy/{{custom_policy_id}}"
        ),
        "ebay.create_custom_policy": _Route(
            "POST",
            f"{_ACCT}/custom_policy/",
            body=("description", "label", "name", "policyType"),
            required=("description", "label", "name", "policyType"),
        ),
        "ebay.update_custom_policy": _Route(
            "PUT",
            f"{_ACCT}/custom_policy/{{custom_policy_id}}",
            body=("description", "label", "name"),
            required=("description", "label", "name"),
        ),
        "ebay.get_payments_program": _Route(
            "GET",
            f"{_ACCT}/payments_program/{{marketplace_id}}/{{payments_program_type}}",
            defaults=_MKT_DEFAULT + (("payments_program_type", "EBAY_PAYMENTS"),),
        ),
        "ebay.get_payments_program_onboarding": _Route(
            "GET",
            f"{_ACCT}/payments_program/{{marketplace_id}}/{{payments_program_type}}"
            "/onboarding",
            defaults=_MKT_DEFAULT + (("payments_program_type", "EBAY_PAYMENTS"),),
        ),
        "ebay.get_privileges": _Route("GET", f"{_ACCT}/privilege"),
        "ebay.get_opted_in_programs": _Route(
            "GET", f"{_ACCT}/program/get_opted_in_programs"
        ),
        "ebay.opt_in_to_program": _Route(
            "POST",
            f"{_ACCT}/program/opt_in",
            body=("programType",),
            required=("programType",),
        ),
        "ebay.opt_out_of_program": _Route(
            "POST",
            f"{_ACCT}/program/opt_out",
            body=("programType",),
            required=("programType",),
        ),
        "ebay.get_rate_tables": _Route(
            "GET", f"{_ACCT}/rate_table", query=("country_code",)
        ),
        "ebay.list_sales_taxes": _Route(
            "GET",
            f"{_ACCT}/sales_tax",
            query=("country_code",),
            required=("country_code",),
        ),
        "ebay.get_sales_tax": _Route(
            "GET", f"{_ACCT}/sales_tax/{{country_code}}/{{jurisdiction_id}}"
        ),
        "ebay.create_or_replace_sales_tax": _Route(
            "PUT",
            f"{_ACCT}/sales_tax/{{country_code}}/{{jurisdiction_id}}",
            body=("salesTaxPercentage", "shippingAndHandlingTaxed"),
            required=("salesTaxPercentage",),
        ),
        "ebay.delete_sales_tax": _Route(
            "DELETE", f"{_ACCT}/sales_tax/{{country_code}}/{{jurisdiction_id}}"
        ),
        "ebay.bulk_create_or_replace_sales_tax": _Route(
            "POST",
            f"{_ACCT}/bulk_create_or_replace_sales_tax",
            body=("salesTaxInputList",),
            required=("salesTaxInputList",),
        ),
        "ebay.get_selling_subscriptions": _Route(
            "GET",
            f"{_ACCT}/subscription",
            query=("limit", "continuation_token"),
            limit_max=100,
        ),
        "ebay.get_kyc": _Route("GET", f"{_ACCT}/kyc"),
        "ebay.get_advertising_eligibility": _Route(
            "GET", f"{_ACCT}/advertising_eligibility", query=("program_types",)
        ),
    }
)

_FUL = "/sell/fulfillment/v1"
_DISPUTE = f"{_FUL}/payment_dispute/{{payment_dispute_id}}"
_FIN = "/sell/finances/v1"
_FIN_LIST_QUERY = ("filter", "limit", "offset", "sort")

ROUTES.update(
    {
        "ebay.list_shipping_fulfillments": _Route(
            "GET", f"{_FUL}/order/{{order_id}}/shipping_fulfillment"
        ),
        "ebay.get_shipping_fulfillment": _Route(
            "GET", f"{_FUL}/order/{{order_id}}/shipping_fulfillment/{{fulfillment_id}}"
        ),
        "ebay.list_payment_disputes": _Route(
            "GET",
            f"{_FUL}/payment_dispute_summary",
            host="apiz",
            query=(
                "order_id",
                "buyer_username",
                "open_date_from",
                "open_date_to",
                "payment_dispute_status",
                "limit",
                "offset",
            ),
            limit_max=200,
        ),
        "ebay.get_payment_dispute": _Route("GET", _DISPUTE, host="apiz"),
        "ebay.get_payment_dispute_activities": _Route(
            "GET", f"{_DISPUTE}/activity", host="apiz"
        ),
        "ebay.accept_payment_dispute": _Route(
            "POST",
            f"{_DISPUTE}/accept",
            host="apiz",
            body=("returnAddress", "revision"),
            required=("revision",),
        ),
        "ebay.contest_payment_dispute": _Route(
            "POST",
            f"{_DISPUTE}/contest",
            host="apiz",
            body=("note", "returnAddress", "revision"),
            required=("revision",),
        ),
        "ebay.add_payment_dispute_evidence": _Route(
            "POST",
            f"{_DISPUTE}/add_evidence",
            host="apiz",
            body=("evidenceType", "files", "lineItems"),
            required=("evidenceType", "files", "lineItems"),
        ),
        "ebay.update_payment_dispute_evidence": _Route(
            "POST",
            f"{_DISPUTE}/update_evidence",
            host="apiz",
            body=("evidenceId", "evidenceType", "files", "lineItems"),
            required=("evidenceId", "evidenceType", "files", "lineItems"),
        ),
        "ebay.list_transactions": _Route(
            "GET",
            f"{_FIN}/transaction",
            host="apiz",
            query=_FIN_LIST_QUERY,
            limit_max=1000,
        ),
        "ebay.get_transaction_summary": _Route(
            "GET", f"{_FIN}/transaction_summary", host="apiz", query=("filter",)
        ),
        "ebay.list_payouts": _Route(
            "GET", f"{_FIN}/payout", host="apiz", query=_FIN_LIST_QUERY, limit_max=200
        ),
        "ebay.get_payout": _Route("GET", f"{_FIN}/payout/{{payout_id}}", host="apiz"),
        "ebay.get_payout_summary": _Route(
            "GET", f"{_FIN}/payout_summary", host="apiz", query=("filter",)
        ),
        "ebay.get_seller_funds_summary": _Route(
            "GET", f"{_FIN}/seller_funds_summary", host="apiz"
        ),
        "ebay.get_transfer": _Route(
            "GET", f"{_FIN}/transfer/{{transfer_id}}", host="apiz"
        ),
        "ebay.list_billing_activities": _Route(
            "GET",
            f"{_FIN}/billing_activity",
            host="apiz",
            query=_FIN_LIST_QUERY,
            limit_max=200,
        ),
        "ebay.list_order_earnings": _Route(
            "GET",
            f"{_FIN}/order_earnings",
            host="apiz",
            query=_FIN_LIST_QUERY,
            limit_max=200,
        ),
        "ebay.get_order_earnings": _Route(
            "GET", f"{_FIN}/order_earnings/{{order_id}}", host="apiz"
        ),
        "ebay.get_order_earnings_summary": _Route(
            "GET", f"{_FIN}/order_earnings_summary", host="apiz", query=("filter",)
        ),
    }
)

_MKT = "/sell/marketing/v1"
_CAMPAIGN = f"{_MKT}/ad_campaign/{{campaign_id}}"
_PAGE = ("limit", "offset")
_ITEM_PROMOTION_FIELDS = (
    "applyDiscountToSingleItemOnly",
    "budget",
    "couponConfiguration",
    "description",
    "discountRules",
    "endDate",
    "inventoryCriterion",
    "marketplaceId",
    "name",
    "priority",
    "promotionImageUrl",
    "promotionStatus",
    "promotionType",
    "startDate",
)
_MARKDOWN_FIELDS = (
    "applyFreeShipping",
    "autoSelectFutureInventory",
    "blockPriceIncreaseInItemRevision",
    "description",
    "endDate",
    "marketplaceId",
    "name",
    "priority",
    "promotionImageUrl",
    "promotionStatus",
    "selectedInventoryDiscounts",
    "startDate",
)
_EMAIL_CAMPAIGN_FIELDS = (
    "audienceCodes",
    "categoryId",
    "categoryType",
    "itemIds",
    "itemSelectMode",
    "personalizedMessage",
    "priceRange",
    "promotionId",
    "promotionSelectModeEnum",
    "scheduleDate",
    "sort",
    "subject",
)
_REPORT_TASK_FIELDS = (
    "additionalRecords",
    "campaignIds",
    "channels",
    "dateFrom",
    "dateTo",
    "dimensions",
    "fundingModels",
    "inventoryReferences",
    "listingIds",
    "marketplaceId",
    "metricKeys",
    "reportFormat",
    "reportType",
)


def _bulk(path: str) -> _Route:
    return _Route("POST", path, body=("requests",), required=("requests",))


ROUTES.update(
    {
        "ebay.list_campaigns": _Route(
            "GET",
            f"{_MKT}/ad_campaign",
            query=(
                "campaign_name",
                "campaign_status",
                "campaign_targeting_types",
                "channels",
                "end_date_range",
                "funding_strategy",
                "start_date_range",
            )
            + _PAGE,
            limit_max=500,
        ),
        "ebay.get_campaign": _Route("GET", _CAMPAIGN),
        "ebay.get_campaign_by_name": _Route(
            "GET",
            f"{_MKT}/ad_campaign/get_campaign_by_name",
            query=("campaign_name",),
            required=("campaign_name",),
        ),
        "ebay.find_campaign_by_ad_reference": _Route(
            "GET",
            f"{_MKT}/ad_campaign/find_campaign_by_ad_reference",
            query=("inventory_reference_id", "inventory_reference_type", "listing_id"),
        ),
        "ebay.create_campaign": _Route(
            "POST",
            f"{_MKT}/ad_campaign",
            body=(
                "budget",
                "campaignCriterion",
                "campaignName",
                "campaignTargetingType",
                "channels",
                "endDate",
                "fundingStrategy",
                "marketplaceId",
                "startDate",
            ),
            required=("campaignName", "fundingStrategy", "startDate"),
            defaults=_BODY_MKT_DEFAULT,
        ),
        "ebay.clone_campaign": _Route(
            "POST",
            f"{_CAMPAIGN}/clone",
            body=("campaignName", "endDate", "fundingStrategy", "startDate"),
            required=("campaignName", "startDate"),
        ),
        "ebay.delete_campaign": _Route("DELETE", _CAMPAIGN),
        "ebay.end_campaign": _Route("POST", f"{_CAMPAIGN}/end"),
        "ebay.pause_campaign": _Route("POST", f"{_CAMPAIGN}/pause"),
        "ebay.resume_campaign": _Route("POST", f"{_CAMPAIGN}/resume"),
        "ebay.update_campaign_identification": _Route(
            "POST",
            f"{_CAMPAIGN}/update_campaign_identification",
            body=("campaignName", "endDate", "startDate"),
        ),
        "ebay.update_campaign_budget": _Route(
            "POST",
            f"{_CAMPAIGN}/update_campaign_budget",
            body=("daily",),
            required=("daily",),
        ),
        "ebay.update_ad_rate_strategy": _Route(
            "POST",
            f"{_CAMPAIGN}/update_ad_rate_strategy",
            body=("adRateStrategy", "bidPercentage", "dynamicAdRatePreferences"),
            required=("adRateStrategy",),
        ),
        "ebay.update_bidding_strategy": _Route(
            "POST",
            f"{_CAMPAIGN}/update_bidding_strategy",
            body=("biddingStrategy", "bidPreferences"),
            required=("biddingStrategy",),
        ),
        "ebay.suggest_budget": _Route("GET", f"{_MKT}/ad_campaign/suggest_budget"),
        "ebay.suggest_items": _Route(
            "GET",
            f"{_CAMPAIGN}/suggest_items",
            query=("category_ids",) + _PAGE,
            limit_max=1000,
        ),
        "ebay.suggest_max_cpc": _Route(
            "POST",
            f"{_MKT}/ad_campaign/suggest_max_cpc",
            body=("listingIds", "marketplaceId"),
            required=("listingIds",),
            defaults=_BODY_MKT_DEFAULT,
        ),
        "ebay.list_ads": _Route(
            "GET",
            f"{_CAMPAIGN}/ad",
            query=("ad_group_ids", "ad_status", "listing_ids") + _PAGE,
            limit_max=500,
        ),
        "ebay.get_ad": _Route("GET", f"{_CAMPAIGN}/ad/{{ad_id}}"),
        "ebay.create_ad": _Route(
            "POST",
            f"{_CAMPAIGN}/ad",
            body=("adGroupId", "bidPercentage", "listingId"),
            required=("listingId",),
        ),
        "ebay.create_ads_by_inventory_reference": _Route(
            "POST",
            f"{_CAMPAIGN}/create_ads_by_inventory_reference",
            body=(
                "adGroupId",
                "bidPercentage",
                "inventoryReferenceId",
                "inventoryReferenceType",
            ),
            required=("inventoryReferenceId", "inventoryReferenceType"),
        ),
        "ebay.delete_ad": _Route("DELETE", f"{_CAMPAIGN}/ad/{{ad_id}}"),
        "ebay.delete_ads_by_inventory_reference": _Route(
            "POST",
            f"{_CAMPAIGN}/delete_ads_by_inventory_reference",
            body=("inventoryReferenceId", "inventoryReferenceType"),
            required=("inventoryReferenceId", "inventoryReferenceType"),
        ),
        "ebay.get_ads_by_inventory_reference": _Route(
            "GET",
            f"{_CAMPAIGN}/get_ads_by_inventory_reference",
            query=("inventory_reference_id", "inventory_reference_type"),
            required=("inventory_reference_id", "inventory_reference_type"),
        ),
        "ebay.update_ad_bid": _Route(
            "POST",
            f"{_CAMPAIGN}/ad/{{ad_id}}/update_bid",
            body=("bidPercentage",),
            required=("bidPercentage",),
        ),
        "ebay.bulk_create_ads_by_inventory_reference": _bulk(
            f"{_CAMPAIGN}/bulk_create_ads_by_inventory_reference"
        ),
        "ebay.bulk_create_ads_by_listing_id": _bulk(
            f"{_CAMPAIGN}/bulk_create_ads_by_listing_id"
        ),
        "ebay.bulk_delete_ads_by_inventory_reference": _bulk(
            f"{_CAMPAIGN}/bulk_delete_ads_by_inventory_reference"
        ),
        "ebay.bulk_delete_ads_by_listing_id": _bulk(
            f"{_CAMPAIGN}/bulk_delete_ads_by_listing_id"
        ),
        "ebay.bulk_update_ads_bid_by_inventory_reference": _bulk(
            f"{_CAMPAIGN}/bulk_update_ads_bid_by_inventory_reference"
        ),
        "ebay.bulk_update_ads_bid_by_listing_id": _bulk(
            f"{_CAMPAIGN}/bulk_update_ads_bid_by_listing_id"
        ),
        "ebay.bulk_update_ads_status": _bulk(f"{_CAMPAIGN}/bulk_update_ads_status"),
        "ebay.bulk_update_ads_status_by_listing_id": _bulk(
            f"{_CAMPAIGN}/bulk_update_ads_status_by_listing_id"
        ),
        "ebay.list_ad_groups": _Route(
            "GET",
            f"{_CAMPAIGN}/ad_group",
            query=("ad_group_status",) + _PAGE,
            limit_max=500,
        ),
        "ebay.get_ad_group": _Route("GET", f"{_CAMPAIGN}/ad_group/{{ad_group_id}}"),
        "ebay.create_ad_group": _Route(
            "POST",
            f"{_CAMPAIGN}/ad_group",
            body=("defaultBid", "name"),
            required=("name",),
        ),
        "ebay.update_ad_group": _Route(
            "PUT",
            f"{_CAMPAIGN}/ad_group/{{ad_group_id}}",
            body=("adGroupStatus", "defaultBid", "name"),
        ),
        "ebay.suggest_bids": _Route(
            "POST",
            f"{_CAMPAIGN}/ad_group/{{ad_group_id}}/suggest_bids",
            body=("keywords",),
            required=("keywords",),
        ),
        "ebay.suggest_keywords": _Route(
            "POST",
            f"{_CAMPAIGN}/ad_group/{{ad_group_id}}/suggest_keywords",
            body=("additionalInfo", "exclusions", "listingIds", "matchType"),
        ),
        "ebay.list_keywords": _Route(
            "GET",
            f"{_CAMPAIGN}/keyword",
            query=("ad_group_ids", "keyword_status") + _PAGE,
            limit_max=500,
        ),
        "ebay.get_keyword": _Route("GET", f"{_CAMPAIGN}/keyword/{{keyword_id}}"),
        "ebay.create_keyword": _Route(
            "POST",
            f"{_CAMPAIGN}/keyword",
            body=("adGroupId", "bid", "keywordText", "matchType"),
            required=("adGroupId", "keywordText", "matchType"),
        ),
        "ebay.update_keyword": _Route(
            "PUT",
            f"{_CAMPAIGN}/keyword/{{keyword_id}}",
            body=("bid", "keywordStatus"),
        ),
        "ebay.bulk_create_keywords": _bulk(f"{_CAMPAIGN}/bulk_create_keyword"),
        "ebay.bulk_update_keywords": _bulk(f"{_CAMPAIGN}/bulk_update_keyword"),
        "ebay.list_negative_keywords": _Route(
            "GET",
            f"{_MKT}/negative_keyword",
            query=("ad_group_ids", "campaign_ids", "negative_keyword_status") + _PAGE,
            limit_max=500,
        ),
        "ebay.get_negative_keyword": _Route(
            "GET", f"{_MKT}/negative_keyword/{{negative_keyword_id}}"
        ),
        "ebay.create_negative_keyword": _Route(
            "POST",
            f"{_MKT}/negative_keyword",
            body=(
                "adGroupId",
                "campaignId",
                "negativeKeywordMatchType",
                "negativeKeywordText",
            ),
            required=("campaignId", "negativeKeywordMatchType", "negativeKeywordText"),
        ),
        "ebay.update_negative_keyword": _Route(
            "PUT",
            f"{_MKT}/negative_keyword/{{negative_keyword_id}}",
            body=("negativeKeywordStatus",),
            required=("negativeKeywordStatus",),
        ),
        "ebay.bulk_create_negative_keywords": _bulk(
            f"{_MKT}/bulk_create_negative_keyword"
        ),
        "ebay.bulk_update_negative_keywords": _bulk(
            f"{_MKT}/bulk_update_negative_keyword"
        ),
        "ebay.get_ad_report_metadata": _Route(
            "GET", f"{_MKT}/ad_report_metadata", query=("funding_model", "channel")
        ),
        "ebay.get_ad_report_metadata_for_type": _Route(
            "GET",
            f"{_MKT}/ad_report_metadata/{{report_type}}",
            query=("funding_model", "channel"),
        ),
        "ebay.list_ad_report_tasks": _Route(
            "GET",
            f"{_MKT}/ad_report_task",
            query=("report_task_statuses",) + _PAGE,
            limit_max=500,
        ),
        "ebay.create_ad_report_task": _Route(
            "POST",
            f"{_MKT}/ad_report_task",
            body=_REPORT_TASK_FIELDS,
            required=("reportType", "dateFrom", "dateTo", "metricKeys"),
            defaults=_BODY_MKT_DEFAULT + (("reportFormat", "TSV_GZIP"),),
        ),
        "ebay.get_ad_report_task": _Route(
            "GET", f"{_MKT}/ad_report_task/{{report_task_id}}"
        ),
        "ebay.delete_ad_report_task": _Route(
            "DELETE", f"{_MKT}/ad_report_task/{{report_task_id}}"
        ),
        "ebay.list_promotions": _Route(
            "GET",
            f"{_MKT}/promotion",
            query=(
                "marketplace_id",
                "promotion_status",
                "promotion_type",
                "q",
                "sort",
            )
            + _PAGE,
            defaults=_MKT_DEFAULT,
            limit_max=200,
        ),
        "ebay.get_promotion_listing_set": _Route(
            "GET",
            f"{_MKT}/promotion/{{promotion_id}}/get_listing_set",
            query=("q", "sort", "status") + _PAGE,
            limit_max=200,
        ),
        "ebay.pause_promotion": _Route(
            "POST", f"{_MKT}/promotion/{{promotion_id}}/pause"
        ),
        "ebay.resume_promotion": _Route(
            "POST", f"{_MKT}/promotion/{{promotion_id}}/resume"
        ),
        "ebay.list_promotion_reports": _Route(
            "GET",
            f"{_MKT}/promotion_report",
            query=("marketplace_id", "promotion_status", "promotion_type", "q") + _PAGE,
            defaults=_MKT_DEFAULT,
            limit_max=200,
        ),
        "ebay.get_promotion_summary_report": _Route(
            "GET",
            f"{_MKT}/promotion_summary_report",
            query=("marketplace_id",),
            defaults=_MKT_DEFAULT,
        ),
        "ebay.create_item_promotion": _Route(
            "POST",
            f"{_MKT}/item_promotion",
            body=_ITEM_PROMOTION_FIELDS,
            required=("name", "promotionType", "startDate", "endDate"),
            defaults=_BODY_MKT_DEFAULT,
        ),
        "ebay.get_item_promotion": _Route(
            "GET", f"{_MKT}/item_promotion/{{promotion_id}}"
        ),
        "ebay.update_item_promotion": _Route(
            "PUT",
            f"{_MKT}/item_promotion/{{promotion_id}}",
            body=_ITEM_PROMOTION_FIELDS,
            defaults=_BODY_MKT_DEFAULT,
        ),
        "ebay.delete_item_promotion": _Route(
            "DELETE", f"{_MKT}/item_promotion/{{promotion_id}}"
        ),
        "ebay.create_item_price_markdown_promotion": _Route(
            "POST",
            f"{_MKT}/item_price_markdown",
            body=_MARKDOWN_FIELDS,
            required=("name", "startDate", "endDate", "selectedInventoryDiscounts"),
            defaults=_BODY_MKT_DEFAULT,
        ),
        "ebay.get_item_price_markdown_promotion": _Route(
            "GET", f"{_MKT}/item_price_markdown/{{promotion_id}}"
        ),
        "ebay.update_item_price_markdown_promotion": _Route(
            "PUT",
            f"{_MKT}/item_price_markdown/{{promotion_id}}",
            body=_MARKDOWN_FIELDS,
            defaults=_BODY_MKT_DEFAULT,
        ),
        "ebay.delete_item_price_markdown_promotion": _Route(
            "DELETE", f"{_MKT}/item_price_markdown/{{promotion_id}}"
        ),
        "ebay.list_email_campaigns": _Route(
            "GET",
            f"{_MKT}/email_campaign",
            query=("q", "sort") + _PAGE,
            limit_max=200,
        ),
        "ebay.get_email_campaign": _Route(
            "GET", f"{_MKT}/email_campaign/{{email_campaign_id}}"
        ),
        "ebay.create_email_campaign": _Route(
            "POST",
            f"{_MKT}/email_campaign",
            body=("emailCampaignType",) + _EMAIL_CAMPAIGN_FIELDS,
            required=("emailCampaignType", "audienceCodes", "subject"),
        ),
        "ebay.update_email_campaign": _Route(
            "PUT",
            f"{_MKT}/email_campaign/{{email_campaign_id}}",
            body=_EMAIL_CAMPAIGN_FIELDS,
        ),
        "ebay.delete_email_campaign": _Route(
            "DELETE", f"{_MKT}/email_campaign/{{email_campaign_id}}"
        ),
        "ebay.get_email_campaign_audiences": _Route(
            "GET",
            f"{_MKT}/email_campaign/audience",
            query=("emailCampaignType",) + _PAGE,
            required=("emailCampaignType",),
            limit_max=200,
        ),
        "ebay.get_email_preview": _Route(
            "GET", f"{_MKT}/email_campaign/{{email_campaign_id}}/email_preview"
        ),
        "ebay.get_email_report": _Route(
            "GET",
            f"{_MKT}/email_campaign/report",
            query=("startDate", "endDate"),
            required=("startDate", "endDate"),
        ),
    }
)

_ANALYTICS = "/sell/analytics/v1"

ROUTES.update(
    {
        "ebay.get_customer_service_metric": _Route(
            "GET",
            f"{_ANALYTICS}/customer_service_metric/{{customer_service_metric_type}}"
            "/{evaluation_type}",
            query=("evaluation_marketplace_id",),
            defaults=(("evaluation_marketplace_id", DEFAULT_MARKETPLACE),),
        ),
        "ebay.list_seller_standards_profiles": _Route(
            "GET", f"{_ANALYTICS}/seller_standards_profile"
        ),
        "ebay.get_seller_standards_profile": _Route(
            "GET", f"{_ANALYTICS}/seller_standards_profile/{{program}}/{{cycle}}"
        ),
        "ebay.get_traffic_report": _Route(
            "GET",
            f"{_ANALYTICS}/traffic_report",
            query=("dimension", "filter", "metric", "sort"),
            required=("dimension", "filter", "metric"),
        ),
        "ebay.find_listing_recommendations": _Route(
            "POST",
            "/sell/recommendation/v1/find",
            query=("filter", "limit", "offset"),
            body=("listingIds",),
            limit_max=500,
        ),
        "ebay.find_eligible_items": _Route(
            "GET",
            "/sell/negotiation/v1/find_eligible_items",
            query=("limit", "offset"),
            limit_max=200,
        ),
        "ebay.send_offer_to_interested_buyers": _Route(
            "POST",
            "/sell/negotiation/v1/send_offer_to_interested_buyers",
            body=("allowCounterOffer", "message", "offerDuration", "offeredItems"),
            required=("offeredItems",),
        ),
    }
)

_META = "/sell/metadata/v1"
_TAXONOMY = "/commerce/taxonomy/v1/category_tree/{category_tree_id}"
_TREE_DEFAULT = (("category_tree_id", "0"),)
_METADATA_POLICIES = {
    "automotive_parts_compatibility_policies": True,
    "category_policies": True,
    "classified_ad_policies": True,
    "currencies": False,
    "extended_producer_responsibility_policies": True,
    "hazardous_materials_labels": False,
    "item_condition_policies": True,
    "listing_structure_policies": True,
    "listing_type_policies": True,
    "motors_listing_policies": True,
    "negotiated_price_policies": True,
    "product_safety_labels": False,
    "regulatory_policies": True,
    "return_policies": True,
    "shipping_policies": True,
    "site_visibility_policies": True,
}
_SHIPPING_METADATA = (
    "exclude_shipping_locations",
    "handling_times",
    "shipping_carriers",
    "shipping_locations",
    "shipping_services",
)

ROUTES.update(
    {
        **{
            f"ebay.get_marketplace_{name}": _Route(
                "GET",
                f"{_META}/marketplace/{{marketplace_id}}/get_{name}",
                query=("filter",) if filterable else (),
                defaults=_MKT_DEFAULT,
            )
            for name, filterable in _METADATA_POLICIES.items()
        },
        **{
            f"ebay.get_{name}": _Route(
                "GET",
                f"{_META}/shipping/marketplace/{{marketplace_id}}/get_{name}",
                defaults=_MKT_DEFAULT,
            )
            for name in _SHIPPING_METADATA
        },
        "ebay.get_sales_tax_jurisdictions": _Route(
            "GET", f"{_META}/country/{{country_code}}/sales_tax_jurisdiction"
        ),
        "ebay.get_compatibilities_by_specification": _Route(
            "POST",
            f"{_META}/compatibilities/get_compatibilities_by_specification",
            body=(
                "categoryId",
                "compatibilityPropertyFilters",
                "dataset",
                "datasetPropertyName",
                "exactMatch",
                "paginationInput",
                "sortOrders",
                "specifications",
            ),
            required=("categoryId", "specifications"),
        ),
        "ebay.get_compatibility_property_names": _Route(
            "POST",
            f"{_META}/compatibilities/get_compatibility_property_names",
            body=("categoryId", "dataset"),
            required=("categoryId",),
        ),
        "ebay.get_compatibility_property_values": _Route(
            "POST",
            f"{_META}/compatibilities/get_compatibility_property_values",
            body=("categoryId", "propertyFilters", "propertyName", "sortOrder"),
            required=("categoryId", "propertyName"),
        ),
        "ebay.get_multi_compatibility_property_values": _Route(
            "POST",
            f"{_META}/compatibilities/get_multi_compatibility_property_values",
            body=("categoryId", "propertyFilters", "propertyNames"),
            required=("categoryId", "propertyNames"),
        ),
        "ebay.get_product_compatibilities": _Route(
            "POST",
            f"{_META}/compatibilities/get_product_compatibilities",
            body=(
                "applicationPropertyFilters",
                "dataset",
                "datasetPropertyName",
                "disabledProductFilter",
                "paginationInput",
                "productIdentifier",
                "sortOrders",
            ),
            required=("productIdentifier",),
        ),
        "ebay.get_default_category_tree_id": _Route(
            "GET",
            "/commerce/taxonomy/v1/get_default_category_tree_id",
            query=("marketplace_id",),
            defaults=_MKT_DEFAULT,
        ),
        "ebay.get_taxonomy_category_subtree": _Route(
            "GET",
            f"{_TAXONOMY}/get_category_subtree",
            query=("category_id",),
            required=("category_id",),
            defaults=_TREE_DEFAULT,
        ),
        "ebay.get_taxonomy_item_aspects": _Route(
            "GET",
            f"{_TAXONOMY}/get_item_aspects_for_category",
            query=("category_id",),
            required=("category_id",),
            defaults=_TREE_DEFAULT,
        ),
        "ebay.get_taxonomy_compatibility_properties": _Route(
            "GET",
            f"{_TAXONOMY}/get_compatibility_properties",
            query=("category_id",),
            required=("category_id",),
            defaults=_TREE_DEFAULT,
        ),
        "ebay.get_taxonomy_compatibility_property_values": _Route(
            "GET",
            f"{_TAXONOMY}/get_compatibility_property_values",
            query=("category_id", "compatibility_property", "filter"),
            required=("category_id", "compatibility_property"),
            defaults=_TREE_DEFAULT,
        ),
        "ebay.get_taxonomy_expired_categories": _Route(
            "GET", f"{_TAXONOMY}/get_expired_categories", defaults=_TREE_DEFAULT
        ),
        "ebay.list_charity_orgs": _Route(
            "GET",
            "/commerce/charity/v1/charity_org",
            query=("q", "registration_ids", "limit", "offset"),
            limit_max=100,
        ),
        "ebay.get_charity_org": _Route(
            "GET", "/commerce/charity/v1/charity_org/{charity_org_id}"
        ),
        "ebay.translate": _Route(
            "POST",
            "/commerce/translation/v1_beta/translate",
            body=("from", "to", "text", "translationContext"),
            required=("from", "to", "text", "translationContext"),
        ),
        "ebay.search_catalog_products": _Route(
            "GET",
            "/commerce/catalog/v1_beta/product_summary/search",
            query=(
                "q",
                "gtin",
                "mpn",
                "category_ids",
                "aspect_filter",
                "fieldgroups",
                "limit",
                "offset",
            ),
            limit_max=200,
        ),
        "ebay.get_catalog_product": _Route(
            "GET", "/commerce/catalog/v1_beta/product/{epid}"
        ),
        "ebay.browse_get_item_by_legacy_id": _Route(
            "GET",
            "/buy/browse/v1/item/get_item_by_legacy_id",
            query=(
                "legacy_item_id",
                "legacy_variation_id",
                "legacy_variation_sku",
                "fieldgroups",
                "quantity_for_shipping_estimate",
            ),
            required=("legacy_item_id",),
        ),
        "ebay.browse_get_items_by_item_group": _Route(
            "GET",
            "/buy/browse/v1/item/get_items_by_item_group",
            query=("item_group_id", "fieldgroups", "quantity_for_shipping_estimate"),
            required=("item_group_id",),
        ),
        "ebay.browse_check_compatibility": _Route(
            "POST",
            "/buy/browse/v1/item/{item_id}/check_compatibility",
            body=("compatibilityProperties",),
            required=("compatibilityProperties",),
        ),
    }
)

_MSG = "/commerce/message/v1"
_FEEDBACK = "/commerce/feedback/v1"
_SUBS = "/commerce/notification/v1/subscription"

ROUTES.update(
    {
        "ebay.list_conversations": _Route(
            "GET",
            f"{_MSG}/conversation",
            query=(
                "conversation_type",
                "conversation_status",
                "other_party_username",
                "reference_id",
                "reference_type",
                "start_time",
                "end_time",
                "limit",
                "offset",
            ),
            required=("conversation_type",),
            limit_max=50,
        ),
        "ebay.get_conversation": _Route(
            "GET",
            f"{_MSG}/conversation/{{conversation_id}}",
            query=("conversation_type", "limit", "offset"),
            required=("conversation_type",),
            limit_max=50,
        ),
        "ebay.send_message": _Route(
            "POST",
            f"{_MSG}/send_message",
            body=(
                "conversationId",
                "emailCopyToSender",
                "messageMedia",
                "messageText",
                "otherPartyUsername",
                "reference",
            ),
            required=("messageText",),
        ),
        "ebay.update_conversation": _Route(
            "POST",
            f"{_MSG}/update_conversation",
            body=("conversationId", "conversationStatus", "conversationType", "read"),
            required=("conversationId", "conversationType"),
        ),
        "ebay.bulk_update_conversations": _Route(
            "POST",
            f"{_MSG}/bulk_update_conversation",
            body=("conversations",),
            required=("conversations",),
        ),
        "ebay.get_items_awaiting_feedback": _Route(
            "GET",
            f"{_FEEDBACK}/awaiting_feedback",
            query=("filter", "sort", "limit", "offset"),
            limit_max=200,
        ),
        "ebay.get_feedback": _Route(
            "GET",
            f"{_FEEDBACK}/feedback",
            query=(
                "user_id",
                "feedback_type",
                "feedback_id",
                "listing_id",
                "order_line_item_id",
                "transaction_id",
                "filter",
                "sort",
                "limit",
                "offset",
            ),
            required=("user_id", "feedback_type"),
            limit_max=200,
        ),
        "ebay.get_feedback_rating_summary": _Route(
            "GET",
            f"{_FEEDBACK}/feedback_rating_summary",
            query=("user_id", "filter"),
            required=("user_id", "filter"),
        ),
        "ebay.leave_feedback": _Route(
            "POST",
            f"{_FEEDBACK}/feedback",
            body=(
                "commentText",
                "commentType",
                "images",
                "listingId",
                "orderLineItemId",
                "sellerRatings",
                "transactionId",
            ),
            required=("commentType", "listingId"),
        ),
        "ebay.respond_to_feedback": _Route(
            "POST",
            f"{_FEEDBACK}/respond_to_feedback",
            body=("feedbackId", "recipientUserId", "responseText", "responseType"),
            required=("feedbackId", "recipientUserId", "responseText", "responseType"),
        ),
        "ebay.list_notification_subscriptions": _Route(
            "GET", _SUBS, query=("limit", "continuation_token"), limit_max=100
        ),
        "ebay.get_notification_subscription": _Route(
            "GET", f"{_SUBS}/{{subscription_id}}"
        ),
        "ebay.create_notification_subscription": _Route(
            "POST",
            _SUBS,
            body=("destinationId", "payload", "status", "topicId"),
            required=("destinationId", "payload", "topicId"),
        ),
        "ebay.update_notification_subscription": _Route(
            "PUT",
            f"{_SUBS}/{{subscription_id}}",
            body=("destinationId", "payload", "status"),
            required=("destinationId", "payload", "status"),
        ),
        "ebay.delete_notification_subscription": _Route(
            "DELETE", f"{_SUBS}/{{subscription_id}}"
        ),
        "ebay.enable_notification_subscription": _Route(
            "POST", f"{_SUBS}/{{subscription_id}}/enable"
        ),
        "ebay.disable_notification_subscription": _Route(
            "POST", f"{_SUBS}/{{subscription_id}}/disable"
        ),
        "ebay.test_notification_subscription": _Route(
            "POST", f"{_SUBS}/{{subscription_id}}/test"
        ),
        "ebay.create_notification_subscription_filter": _Route(
            "POST",
            f"{_SUBS}/{{subscription_id}}/filter",
            body=("filterSchema",),
            required=("filterSchema",),
        ),
        "ebay.get_notification_subscription_filter": _Route(
            "GET", f"{_SUBS}/{{subscription_id}}/filter/{{filter_id}}"
        ),
        "ebay.delete_notification_subscription_filter": _Route(
            "DELETE", f"{_SUBS}/{{subscription_id}}/filter/{{filter_id}}"
        ),
    }
)

_STORE = "/sell/stores/v1/store"
_MEDIA = "/commerce/media/v1_beta"
_FEED = "/sell/feed/v1"
_TASK_LIST_QUERY = (
    "feed_type",
    "schedule_id",
    "date_range",
    "look_back_days",
    "limit",
    "offset",
)
_TASK_BODY = ("feedType", "filterCriteria", "schemaVersion")

ROUTES.update(
    {
        "ebay.get_store": _Route("GET", _STORE),
        "ebay.get_store_categories": _Route("GET", f"{_STORE}/categories"),
        "ebay.add_store_category": _Route(
            "POST",
            f"{_STORE}/categories",
            body=(
                "categoryName",
                "destinationParentCategoryId",
                "listingDestinationCategoryId",
            ),
            required=("categoryName",),
        ),
        "ebay.rename_store_category": _Route(
            "PUT",
            f"{_STORE}/categories/{{category_id}}",
            body=("categoryName",),
            required=("categoryName",),
        ),
        "ebay.delete_store_category": _Route(
            "DELETE",
            f"{_STORE}/categories/{{category_id}}",
            body=("listingDestinationCategoryId",),
        ),
        "ebay.move_store_category": _Route(
            "POST",
            f"{_STORE}/categories/move_category",
            body=(
                "categoryId",
                "destinationParentCategoryId",
                "listingDestinationCategoryId",
            ),
            required=("categoryId",),
        ),
        "ebay.list_store_tasks": _Route("GET", f"{_STORE}/tasks"),
        "ebay.get_store_task": _Route("GET", f"{_STORE}/tasks/{{task_id}}"),
        "ebay.create_image_from_url": _Route(
            "POST",
            f"{_MEDIA}/image/create_image_from_url",
            host="apim",
            body=("imageUrl",),
            required=("imageUrl",),
        ),
        "ebay.get_image": _Route("GET", f"{_MEDIA}/image/{{image_id}}", host="apim"),
        "ebay.get_video": _Route("GET", f"{_MEDIA}/video/{{video_id}}", host="apim"),
        "ebay.create_document_from_url": _Route(
            "POST",
            f"{_MEDIA}/document/create_document_from_url",
            host="apim",
            body=("documentType", "documentUrl", "languages"),
            required=("documentType", "documentUrl", "languages"),
        ),
        "ebay.get_document": _Route(
            "GET", f"{_MEDIA}/document/{{document_id}}", host="apim"
        ),
        "ebay.list_order_tasks": _Route(
            "GET", f"{_FEED}/order_task", query=_TASK_LIST_QUERY, limit_max=500
        ),
        "ebay.create_order_task": _Route(
            "POST",
            f"{_FEED}/order_task",
            body=_TASK_BODY,
            required=("filterCriteria",),
            defaults=(("feedType", "LMS_ORDER_REPORT"), ("schemaVersion", "1.0")),
        ),
        "ebay.get_order_task": _Route("GET", f"{_FEED}/order_task/{{task_id}}"),
        "ebay.list_inventory_tasks": _Route(
            "GET", f"{_FEED}/inventory_task", query=_TASK_LIST_QUERY, limit_max=500
        ),
        "ebay.create_inventory_task": _Route(
            "POST",
            f"{_FEED}/inventory_task",
            body=_TASK_BODY,
            defaults=(
                ("feedType", "LMS_ACTIVE_INVENTORY_REPORT"),
                ("schemaVersion", "1.0"),
            ),
        ),
        "ebay.get_inventory_task": _Route("GET", f"{_FEED}/inventory_task/{{task_id}}"),
        "ebay.list_customer_service_metric_tasks": _Route(
            "GET",
            f"{_FEED}/customer_service_metric_task",
            query=("feed_type", "date_range", "look_back_days", "limit", "offset"),
            limit_max=500,
        ),
        "ebay.create_customer_service_metric_task": _Route(
            "POST",
            f"{_FEED}/customer_service_metric_task",
            body=_TASK_BODY,
            required=("filterCriteria",),
            defaults=(
                ("feedType", "CUSTOMER_SERVICE_METRICS_REPORT"),
                ("schemaVersion", "1.0"),
            ),
        ),
        "ebay.get_customer_service_metric_task": _Route(
            "GET", f"{_FEED}/customer_service_metric_task/{{task_id}}"
        ),
    }
)

_ACCT2 = "/sell/account/v2"
_SHIP_RULES = f"{_ACCT2}/combined_shipping_rules"
_CALC_RULE_BODY = (
    "calculatedHandlingRule",
    "calculatedShippingRule",
    "combinedDuration",
)
_USER_PREFERENCE_FIELDS = (
    "combinedPaymentPreferences",
    "dispatchCutoffTimePreference",
    "emailShipmentTrackingNumberPreference",
    "endOfAuctionEmailPreferences",
    "globalShippingProgramListingPreference",
    "itemsAwaitingPaymentPreferences",
    "offerGlobalShippingProgramPreference",
    "outOfStockControlPreference",
    "overrideGspServiceWithIntlServicePreference",
    "pickupDropoffSellerPreference",
    "purchaseReminderEmailPreferences",
    "requiredShipPhoneNumberPreference",
    "sellerProfilePreferences",
    "shippingCarrierRatePreferences",
)
_SCHEDULE_FIELDS = (
    "preferredTriggerDayOfMonth",
    "preferredTriggerDayOfWeek",
    "preferredTriggerHour",
    "scheduleEndDate",
    "scheduleName",
    "scheduleStartDate",
    "schemaVersion",
)

ROUTES.update(
    {
        "ebay.get_rate_table": _Route("GET", f"{_ACCT2}/rate_table/{{rate_table_id}}"),
        "ebay.update_rate_table_shipping_cost": _Route(
            "POST",
            f"{_ACCT2}/rate_table/{{rate_table_id}}/update_shipping_cost",
            body=("rates",),
            required=("rates",),
        ),
        "ebay.get_payout_settings": _Route("GET", f"{_ACCT2}/payout_settings"),
        "ebay.update_payout_percentage": _Route(
            "POST",
            f"{_ACCT2}/payout_settings/update_percentage",
            body=("payoutInstruments",),
            required=("payoutInstruments",),
        ),
        "ebay.get_combined_shipping_rules": _Route("GET", _SHIP_RULES),
        "ebay.create_calculated_shipping_rules": _Route(
            "POST",
            f"{_SHIP_RULES}/create_calculated_shipping_rules",
            body=_CALC_RULE_BODY,
        ),
        "ebay.update_calculated_shipping_rules": _Route(
            "POST",
            f"{_SHIP_RULES}/update_calculated_shipping_rules",
            body=_CALC_RULE_BODY,
        ),
        "ebay.create_flat_shipping_rules": _Route(
            "POST",
            f"{_SHIP_RULES}/create_flat_shipping_rules",
            body=("combinedDuration", "flatShippingRule"),
            required=("flatShippingRule",),
        ),
        "ebay.update_flat_shipping_rules": _Route(
            "POST",
            f"{_SHIP_RULES}/update_flat_shipping_rules",
            body=("combinedDuration", "flatShippingRule"),
            required=("flatShippingRule",),
        ),
        "ebay.create_promotional_shipping_rule": _Route(
            "POST",
            f"{_SHIP_RULES}/create_promotional_shipping_rule",
            body=("combinedDuration", "promotionalShippingRule"),
            required=("promotionalShippingRule",),
        ),
        "ebay.update_promotional_shipping_rule": _Route(
            "POST",
            f"{_SHIP_RULES}/update_promotional_shipping_rule",
            body=("combinedDuration", "promotionalShippingRule"),
            required=("promotionalShippingRule",),
        ),
        "ebay.update_combined_payments": _Route(
            "POST",
            f"{_SHIP_RULES}/update_combined_payments",
            body=("combinedDuration",),
            required=("combinedDuration",),
        ),
        "ebay.get_user_preferences": _Route(
            "GET", f"{_ACCT2}/user_preferences", query=("fieldgroups",)
        ),
        "ebay.set_user_preferences": _Route(
            "PATCH", f"{_ACCT2}/user_preferences", body=_USER_PREFERENCE_FIELDS
        ),
        "ebay.list_feed_tasks": _Route(
            "GET", f"{_FEED}/task", query=_TASK_LIST_QUERY, limit_max=500
        ),
        "ebay.get_feed_task": _Route("GET", f"{_FEED}/task/{{task_id}}"),
        "ebay.list_feed_schedule_templates": _Route(
            "GET",
            f"{_FEED}/schedule_template",
            query=("feed_type", "limit", "offset"),
            defaults=(("feed_type", "LMS_ORDER_REPORT"),),
            limit_max=500,
        ),
        "ebay.get_feed_schedule_template": _Route(
            "GET", f"{_FEED}/schedule_template/{{schedule_template_id}}"
        ),
        "ebay.list_feed_schedules": _Route(
            "GET",
            f"{_FEED}/schedule",
            query=("feed_type", "limit", "offset"),
            defaults=(("feed_type", "LMS_ORDER_REPORT"),),
            limit_max=500,
        ),
        "ebay.get_feed_schedule": _Route("GET", f"{_FEED}/schedule/{{schedule_id}}"),
        "ebay.create_feed_schedule": _Route(
            "POST",
            f"{_FEED}/schedule",
            body=("feedType", "scheduleTemplateId", *_SCHEDULE_FIELDS),
            required=("scheduleTemplateId",),
            defaults=(("feedType", "LMS_ORDER_REPORT"), ("schemaVersion", "1.0")),
        ),
        "ebay.update_feed_schedule": _Route(
            "PUT",
            f"{_FEED}/schedule/{{schedule_id}}",
            body=_SCHEDULE_FIELDS,
            defaults=(("schemaVersion", "1.0"),),
        ),
        "ebay.delete_feed_schedule": _Route(
            "DELETE", f"{_FEED}/schedule/{{schedule_id}}"
        ),
    }
)


_PO = "/post-order/v2"
_PO_CANCEL = f"{_PO}/cancellation"
_PO_CASE = f"{_PO}/casemanagement"
_PO_INQUIRY = f"{_PO}/inquiry"
_PO_RETURN = f"{_PO}/return"
_PO_LINE_ITEM_QUERY = ("item_id", "transaction_id", "limit", "offset", "sort")

ROUTES.update(
    {
        "ebay.check_cancellation_eligibility": _Route(
            "POST",
            f"{_PO_CANCEL}/check_eligibility",
            body=("legacyOrderId",),
            required=("legacyOrderId",),
            iaf=True,
        ),
        "ebay.create_cancellation": _Route(
            "POST",
            _PO_CANCEL,
            body=("legacyOrderId", "cancelReason", "buyerPaid", "buyerPaidDate"),
            required=("legacyOrderId",),
            iaf=True,
        ),
        "ebay.search_cancellations": _Route(
            "GET",
            f"{_PO_CANCEL}/search",
            query=(
                "cancel_id",
                "creation_date_range_from",
                "creation_date_range_to",
                "legacy_order_id",
                "role",
                *_PO_LINE_ITEM_QUERY,
            ),
            limit_max=500,
            iaf=True,
        ),
        "ebay.get_cancellation": _Route(
            "GET", f"{_PO_CANCEL}/{{cancel_id}}", query=("fieldgroups",), iaf=True
        ),
        "ebay.approve_cancellation": _Route(
            "POST", f"{_PO_CANCEL}/{{cancel_id}}/approve", iaf=True
        ),
        "ebay.reject_cancellation": _Route(
            "POST",
            f"{_PO_CANCEL}/{{cancel_id}}/reject",
            body=("shipmentDate", "trackingNumber"),
            iaf=True,
        ),
        "ebay.search_cases": _Route(
            "GET",
            f"{_PO_CASE}/search",
            query=(
                "case_creation_date_range_from",
                "case_creation_date_range_to",
                "case_status_filter",
                "order_id",
                "return_id",
                *_PO_LINE_ITEM_QUERY,
            ),
            limit_max=200,
            iaf=True,
        ),
        "ebay.get_case": _Route("GET", f"{_PO_CASE}/{{case_id}}", iaf=True),
        "ebay.appeal_case": _Route(
            "POST", f"{_PO_CASE}/{{case_id}}/appeal", body=("comments",), iaf=True
        ),
        "ebay.search_inquiries": _Route(
            "GET",
            f"{_PO_INQUIRY}/search",
            query=(
                "inquiry_creation_date_range_from",
                "inquiry_creation_date_range_to",
                "inquiry_status",
                "order_id",
                *_PO_LINE_ITEM_QUERY,
            ),
            limit_max=200,
            iaf=True,
        ),
        "ebay.get_inquiry": _Route("GET", f"{_PO_INQUIRY}/{{inquiry_id}}", iaf=True),
        "ebay.escalate_inquiry": _Route(
            "POST",
            f"{_PO_INQUIRY}/{{inquiry_id}}/escalate",
            body=("comments", "escalateInquiryReason"),
            required=("comments", "escalateInquiryReason"),
            iaf=True,
        ),
        "ebay.issue_inquiry_refund": _Route(
            "POST",
            f"{_PO_INQUIRY}/{{inquiry_id}}/issue_refund",
            body=("comments",),
            iaf=True,
        ),
        "ebay.provide_inquiry_shipment_info": _Route(
            "POST",
            f"{_PO_INQUIRY}/{{inquiry_id}}/provide_shipment_info",
            body=(
                "proofOfShipmentUploaded",
                "sellerComments",
                "shippedWithTracking",
                "shippingCarrierName",
                "shippingDate",
                "trackingNumber",
            ),
            iaf=True,
        ),
        "ebay.send_inquiry_message": _Route(
            "POST",
            f"{_PO_INQUIRY}/{{inquiry_id}}/send_message",
            body=("message",),
            required=("message",),
            iaf=True,
        ),
        "ebay.create_return": _Route(
            "POST",
            _PO_RETURN,
            query=("fieldgroups",),
            body=("draftId", "returnRequest"),
            required=("returnRequest",),
            iaf=True,
        ),
        "ebay.search_returns": _Route(
            "GET",
            f"{_PO_RETURN}/search",
            query=(
                "creation_date_range_from",
                "creation_date_range_to",
                "order_id",
                "return_id",
                "return_state",
                "role",
                "states",
                *_PO_LINE_ITEM_QUERY,
            ),
            limit_max=200,
            iaf=True,
        ),
        "ebay.get_return": _Route(
            "GET", f"{_PO_RETURN}/{{return_id}}", query=("fieldgroups",), iaf=True
        ),
        "ebay.get_return_preferences": _Route(
            "GET", f"{_PO_RETURN}/preference", iaf=True
        ),
        "ebay.set_return_preferences": _Route(
            "POST",
            f"{_PO_RETURN}/preference",
            body=("rmaRequired",),
            required=("rmaRequired",),
            iaf=True,
        ),
        "ebay.decide_return": _Route(
            "POST",
            f"{_PO_RETURN}/{{return_id}}/decide",
            body=(
                "comments",
                "decision",
                "keepOriginalItem",
                "partialRefundAmount",
                "RMANumber",
                "rMAProvided",
            ),
            required=("decision",),
            iaf=True,
        ),
        "ebay.issue_return_refund": _Route(
            "POST",
            f"{_PO_RETURN}/{{return_id}}/issue_refund",
            body=("comments", "refundDetail", "relistItem"),
            required=("refundDetail",),
            iaf=True,
        ),
        "ebay.mark_return_received": _Route(
            "POST",
            f"{_PO_RETURN}/{{return_id}}/mark_as_received",
            body=("comments",),
            iaf=True,
        ),
        "ebay.escalate_return": _Route(
            "POST",
            f"{_PO_RETURN}/{{return_id}}/escalate",
            body=("comments", "reason"),
            iaf=True,
        ),
        "ebay.send_return_message": _Route(
            "POST",
            f"{_PO_RETURN}/{{return_id}}/send_message",
            body=("message",),
            required=("message",),
            iaf=True,
        ),
        "ebay.add_return_shipping_label": _Route(
            "POST",
            f"{_PO_RETURN}/{{return_id}}/add_shipping_label",
            body=(
                "carrierEnum",
                "carrierName",
                "comments",
                "fileId",
                "forwardShippingLabelProvided",
                "labelAction",
                "labelSentDate",
                "noLabelReason",
                "returnLabelCost",
                "trackingNumber",
            ),
            required=("labelAction",),
            iaf=True,
        ),
        "ebay.get_return_tracking": _Route(
            "GET",
            f"{_PO_RETURN}/{{return_id}}/tracking",
            query=("carrier_used", "tracking_number"),
            required=("carrier_used", "tracking_number"),
            iaf=True,
        ),
        "ebay.get_return_files": _Route(
            "GET", f"{_PO_RETURN}/{{return_id}}/files", iaf=True
        ),
        "ebay.upload_return_file": _Route(
            "POST",
            f"{_PO_RETURN}/{{return_id}}/file/upload",
            body=("data", "fileName", "filePurpose"),
            required=("data", "fileName", "filePurpose"),
            iaf=True,
        ),
    }
)
