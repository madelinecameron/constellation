"""Instacart Developer Platform (IDP) adapter — pure business logic.

Capability map:
    instacart.create_recipe_page          -> POST /idp/v1/products/recipe
    instacart.create_products_link_page   -> POST /idp/v1/products/products_link
    instacart.list_retailers              -> GET  /idp/v1/retailers

The IDP "Shoppable" APIs return a hosted ``products_link_url`` that the user
follows to land on Instacart with a pre-populated cart. The caller (typically
a meal-planning agent) does not place the order — checkout happens on
Instacart. That handoff is the intended integration shape for IDP.

Auth: a single API key issued via platform.instacart.com, sent as
``Authorization: Bearer <key>``. The same key works for both the development
and production hosts; the host is selected per call via the ``environment``
field on credentials (defaults to production).

References:
    https://docs.instacart.com/developer_platform_api/api/products_link_create/
    https://docs.instacart.com/developer_platform_api/api/recipe_create/
    https://docs.instacart.com/developer_platform_api/api/retailers/
"""

from typing import Any, Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

PROD_HOST = "https://connect.instacart.com"
DEV_HOST = "https://connect.dev.instacart.tools"
VERIFY_RETAILER_QUERY = {"postal_code": "94103", "country_code": "US"}


class InstacartAdapter:
    def __init__(self, default_environment: str = "production"):
        self.default_environment = default_environment
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self,
            "instacart.list_retailers",
            credentials,
            params=VERIFY_RETAILER_QUERY,
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "instacart.create_recipe_page": self._create_recipe_page,
            "instacart.create_products_link_page": self._create_products_link_page,
            "instacart.list_retailers": self._list_retailers,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- HTTP plumbing --------------------------------------------------------

    def _http(self, credentials: dict) -> tuple[HTTPClient, dict]:
        api_key = _required(credentials, "api_key")
        env = (credentials.get("environment") or self.default_environment).lower()
        if env not in ("production", "development"):
            raise ExecutionError(
                BAD_REQUEST,
                f"environment must be 'production' or 'development', got '{env}'",
            )
        base_url = PROD_HOST if env == "production" else DEV_HOST
        http = self._http_factory(base_url)
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        return http, headers

    # -- Capabilities ---------------------------------------------------------

    def _create_recipe_page(self, params: dict, credentials: dict) -> dict:
        title = _required(params, "title")
        ingredients = _required(params, "ingredients")
        if not isinstance(ingredients, list) or not ingredients:
            raise ExecutionError(BAD_REQUEST, "ingredients must be a non-empty list")

        body: dict[str, Any] = {
            "title": title,
            "ingredients": [_ingredient_payload(i) for i in ingredients],
        }
        _maybe_set(body, params, "image_url", "image_url")
        _maybe_set(body, params, "author", "author")
        _maybe_set(body, params, "servings", "servings")
        _maybe_set(body, params, "cooking_time", "cooking_time")
        _maybe_set(body, params, "external_reference_id", "external_reference_id")
        _maybe_set(
            body, params, "content_creator_credit_info", "content_creator_credit_info"
        )
        _maybe_set(body, params, "expires_in", "expires_in")
        if params.get("instructions") is not None:
            body["instructions"] = list(params["instructions"])
        _set_landing_page(body, params)

        http, headers = self._http(credentials)
        resp = http.post_json("/idp/v1/products/recipe", json=body, headers=headers)
        link = _link_response(resp)
        retailer_key = params.get("retailer_key")
        if retailer_key:
            link["products_link_url"] = _with_retailer_key(
                link["products_link_url"], str(retailer_key)
            )
        return link

    def _create_products_link_page(self, params: dict, credentials: dict) -> dict:
        title = _required(params, "title")
        line_items = _required(params, "line_items")
        if not isinstance(line_items, list) or not line_items:
            raise ExecutionError(BAD_REQUEST, "line_items must be a non-empty list")

        body: dict[str, Any] = {
            "title": title,
            "line_items": [_line_item_payload(li) for li in line_items],
        }
        _maybe_set(body, params, "image_url", "image_url")
        _maybe_set(body, params, "link_type", "link_type")
        _maybe_set(body, params, "expires_in", "expires_in")
        if params.get("instructions") is not None:
            body["instructions"] = list(params["instructions"])
        _set_landing_page(body, params)

        http, headers = self._http(credentials)
        resp = http.post_json(
            "/idp/v1/products/products_link", json=body, headers=headers
        )
        return _link_response(resp)

    def _list_retailers(self, params: dict, credentials: dict) -> dict:
        postal_code = _required(params, "postal_code")
        country_code = (params.get("country_code") or "US").upper()

        http, headers = self._http(credentials)
        query = {"postal_code": str(postal_code), "country_code": country_code}
        resp = http.get_json("/idp/v1/retailers", params=query, headers=headers)
        return {"retailers": [_retailer_payload(r) for r in resp.get("retailers", [])]}


# ---- Payload helpers -------------------------------------------------------


def _ingredient_payload(item: Any) -> dict:
    if isinstance(item, str):
        return {"name": item}
    if not isinstance(item, dict):
        raise ExecutionError(
            BAD_REQUEST, f"ingredient must be string or object: {item!r}"
        )
    name = item.get("name")
    if not name:
        raise ExecutionError(BAD_REQUEST, "ingredient.name is required")
    out: dict[str, Any] = {"name": name}
    if item.get("display_text"):
        out["display_text"] = item["display_text"]
    _set_product_match(out, item, "ingredient")
    measurements = item.get("measurements")
    if measurements:
        out["measurements"] = [_measurement_payload(m) for m in measurements]
    filters = _filters_payload(item.get("filters"))
    if filters:
        out["filters"] = filters
    return out


def _line_item_payload(item: Any) -> dict:
    if isinstance(item, str):
        return {"name": item}
    if not isinstance(item, dict):
        raise ExecutionError(
            BAD_REQUEST, f"line_item must be string or object: {item!r}"
        )
    name = item.get("name")
    if not name:
        raise ExecutionError(BAD_REQUEST, "line_item.name is required")
    out: dict[str, Any] = {"name": name}
    if item.get("display_text"):
        out["display_text"] = item["display_text"]
    if "quantity" in item and item["quantity"] is not None:
        out["quantity"] = item["quantity"]
    if item.get("unit"):
        out["unit"] = item["unit"]
    _set_product_match(out, item, "line_item")
    measurements = item.get("line_item_measurements") or item.get("measurements")
    if measurements:
        out["line_item_measurements"] = [_measurement_payload(m) for m in measurements]
    filters = _filters_payload(item.get("filters"))
    if filters:
        out["filters"] = filters
    return out


def _measurement_payload(m: Any) -> dict:
    if not isinstance(m, dict):
        raise ExecutionError(BAD_REQUEST, f"measurement must be object: {m!r}")
    return {k: m[k] for k in ("quantity", "unit") if m.get(k) is not None}


def _set_product_match(out: dict, item: dict, label: str) -> None:
    upcs = item.get("upcs")
    product_ids = item.get("product_ids")
    if upcs and product_ids:
        raise ExecutionError(
            BAD_REQUEST, f"{label} accepts upcs or product_ids, not both"
        )
    if upcs:
        out["upcs"] = list(upcs)
    if product_ids:
        out["product_ids"] = [_product_id(p) for p in product_ids]


def _product_id(value: Any) -> int:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value)
    raise ExecutionError(BAD_REQUEST, f"product_ids must be integers: {value!r}")


def _filters_payload(filters: Any) -> Optional[dict]:
    if not filters:
        return None
    if not isinstance(filters, dict):
        raise ExecutionError(BAD_REQUEST, "filters must be an object")
    out: dict[str, Any] = {}
    if filters.get("brand_filters"):
        out["brand_filters"] = list(filters["brand_filters"])
    if filters.get("health_filters"):
        out["health_filters"] = list(filters["health_filters"])
    return out or None


def _set_landing_page(body: dict, params: dict) -> None:
    lpc = params.get("landing_page_configuration")
    if lpc is None:
        lpc = {}
    if not isinstance(lpc, dict):
        raise ExecutionError(
            BAD_REQUEST, "landing_page_configuration must be an object"
        )
    allowed = {"partner_linkback_url", "enable_pantry_items"}
    out = {k: v for k, v in lpc.items() if k in allowed and v is not None}
    if params.get("partner_linkback_url") is not None:
        out.setdefault("partner_linkback_url", params["partner_linkback_url"])
    if out:
        body["landing_page_configuration"] = out


def _retailer_payload(r: dict) -> dict:
    return {
        "retailer_id": r.get("retailer_key") or r.get("retailer_id"),
        "name": r.get("name"),
        "logo_url": r.get("retailer_logo_url") or r.get("logo_url"),
        "distance": r.get("distance"),
        "address": r.get("address"),
    }


def _link_response(resp: Optional[dict]) -> dict:
    resp = resp or {}
    url = resp.get("products_link_url")
    if not url:
        raise ExecutionError(
            BAD_REQUEST,
            f"upstream response missing products_link_url: keys={list(resp.keys())}",
        )
    return {"products_link_url": url}


def _with_retailer_key(url: str, retailer_key: str) -> str:
    parts = urlsplit(url)
    query = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if k != "retailer_key"
    ]
    query.append(("retailer_key", retailer_key))
    return urlunsplit(parts._replace(query=urlencode(query)))


def _maybe_set(target: dict, source: dict, src_key: str, dst_key: str) -> None:
    if source.get(src_key) is not None:
        target[dst_key] = source[src_key]


def _required(d: dict, name: str) -> Any:
    if name not in d or d[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return d[name]
