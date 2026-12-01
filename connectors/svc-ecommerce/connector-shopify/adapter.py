"""Shopify Admin API connector adapter — pure business logic, no gRPC/proto.

HTTP plumbing (retries, status mapping, Retry-After honoring) is delegated to
``constellation_connector.HTTPClient``. We subclass it only to translate Shopify's
quirks:

- 402 ``shop_inactive`` is surfaced as INVALID_TOKEN (the shop's payment plan
  is frozen, so no credential will succeed).

Pagination cursors live in the ``Link`` response header
(``<https://shop.myshopify.com/admin/api/2026-10/products.json?page_info=XYZ>;
rel="next"``). The ``list_*`` capabilities extract that into
``next_page_info``; callers pass it back via the ``page_info`` parameter to
fetch the next page.

Capabilities that only the GraphQL Admin API offers live in ``GQL_ROUTES``:
fixed documents posted to ``/graphql.json`` with typed variables. Their
connection cursors (``pageInfo.endCursor``) surface the same way, as
``next_page_info``. GraphQL reports throttling and scope errors in a 200 body,
so those are mapped from ``errors[].extensions.code``.
"""

import re
from typing import NamedTuple, Optional
from urllib.parse import parse_qs, urlparse

import requests

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    probe_verify,
)

API_VERSION = "2026-10"

_LINK_NEXT_RE = re.compile(r'<([^>]+)>\s*;\s*rel="next"')
_ID_RE = re.compile(r"^[0-9]{1,20}$")
_PATH_FIELD_RE = re.compile(r"{(\w+)}")


def _require_id(params: dict, name: str) -> str:
    value = params.get(name)
    if value is None or value == "":
        raise ExecutionError(BAD_REQUEST, f"{name} is required")
    value = str(value)
    if not _ID_RE.fullmatch(value):
        raise ExecutionError(BAD_REQUEST, f"{name} must be a numeric Shopify ID")
    return value


def _require(params: dict, name: str):
    value = params.get(name)
    if value is None or value == "" or value == []:
        raise ExecutionError(BAD_REQUEST, f"{name} is required")
    return value


def _pick(params: dict, fields) -> dict:
    return {f: params[f] for f in fields if params.get(f) is not None}


def _join_ids(values) -> str:
    return ",".join(str(v) for v in values)


def _list_query(params: dict, filters=()) -> dict:
    query = {"limit": params.get("limit", 50)}
    if params.get("page_info"):
        query["page_info"] = params["page_info"]
        return query
    for field in filters:
        value = params.get(field)
        if value is None or value == "" or value == []:
            continue
        query[field] = _join_ids(value) if isinstance(value, list) else value
    return query


def _filter_query(params: dict, filters=()) -> dict:
    query = {}
    for field in filters:
        value = params.get(field)
        if value is None or value == "" or value == []:
            continue
        query[field] = _join_ids(value) if isinstance(value, list) else value
    return query


class _Route(NamedTuple):
    """One REST call: path IDs come from params, filters go in the query."""

    kind: str
    path: str
    key: Optional[str] = None
    filters: tuple = ()
    fields: tuple = ()
    wrap: Optional[str] = None
    required: tuple = ()
    method: str = "POST"


def _list(path, key, *filters):
    return _Route("list", path, key, filters)


def _all(path, key, *filters):
    return _Route("all", path, key, filters)


def _get(path, key, *filters):
    return _Route("get", path, key, filters)


def _count(path, *filters):
    return _Route("count", path, None, filters)


def _create(path, key, fields, required=(), wrap=None, filters=()):
    return _Route("send", path, key, filters, fields, wrap or key, required)


def _update(path, key, fields, wrap=None):
    return _Route("send", path, key, (), fields, wrap or key, (), "PUT")


def _post(path, key=None, fields=(), wrap=None, required=(), filters=()):
    return _Route("send", path, key, filters, fields, wrap, required)


def _delete(path):
    return _Route("delete", path)


class _ShopifyHTTPClient(HTTPClient):
    """HTTPClient with Shopify-specific status mapping.

    With ``single_shot`` set, a timeout, connection error or 5xx is raised
    after the first attempt, because Shopify may already have applied the
    write. Only 429 is retried: Shopify does not process throttled requests.
    """

    single_shot = False

    def request(self, method: str, path: str, **kwargs) -> requests.Response:
        if not self.single_shot:
            return super().request(method, path, **kwargs)
        retries, self.max_retries = self.max_retries, 0
        try:
            for attempt in range(retries + 1):
                try:
                    return super().request(method, path, **kwargs)
                except ExecutionError as e:
                    if e.code == RATE_LIMITED and attempt < retries:
                        self._sleep(self._backoff_delay(attempt))
                        continue
                    if e.code == UPSTREAM_ERROR:
                        raise ExecutionError(
                            UPSTREAM_ERROR,
                            f"{e.message}; the write may have been applied, "
                            "check before retrying",
                        ) from e
                    raise
        finally:
            self.max_retries = retries

    def _classify_response(self, resp: requests.Response, extra_ok=None):
        # Shopify uses 402 Payment Required when the shop is frozen/inactive;
        # treat that as an auth-class failure so the backend surfaces it
        # alongside other "token won't work" errors.
        if resp.status_code == 402:
            return ExecutionError(INVALID_TOKEN, "shop inactive or frozen (HTTP 402)")
        return super()._classify_response(resp, extra_ok)


class ShopifyAdapter:
    def __init__(self):
        self._http_factory = lambda base_url, session=None: _ShopifyHTTPClient(
            base_url=base_url, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "shopify.get_shop", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "shopify.list_products": self._list_products,
            "shopify.get_product": self._get_product,
            "shopify.create_product": self._create_product,
            "shopify.update_product": self._update_product,
            "shopify.delete_product": self._delete_product,
            "shopify.list_variants": self._list_variants,
            "shopify.get_variant": self._get_variant,
            "shopify.update_variant": self._update_variant,
            "shopify.list_orders": self._list_orders,
            "shopify.get_order": self._get_order,
            "shopify.cancel_order": self._cancel_order,
            "shopify.cancel_fulfillment": self._cancel_fulfillment,
            "shopify.refund_order": self._refund_order,
            "shopify.fulfill_order": self._fulfill_order,
            "shopify.list_customers": self._list_customers,
            "shopify.get_customer": self._get_customer,
            "shopify.list_inventory_levels": self._list_inventory_levels,
            "shopify.get_shop": self._get_shop,
            "shopify.list_currencies": self._list_currencies,
            "shopify.list_locations": self._list_locations,
            "shopify.get_location": self._get_location,
            "shopify.count_locations": self._count_locations,
            "shopify.list_location_inventory_levels": (
                self._list_location_inventory_levels
            ),
            "shopify.list_inventory_items": self._list_inventory_items,
            "shopify.get_inventory_item": self._get_inventory_item,
            "shopify.update_inventory_item": self._update_inventory_item,
            "shopify.adjust_inventory_level": self._adjust_inventory_level,
            "shopify.set_inventory_level": self._set_inventory_level,
            "shopify.connect_inventory_level": self._connect_inventory_level,
            "shopify.delete_inventory_level": self._delete_inventory_level,
        }
        handlers.update(
            {
                "shopify.reorder_smart_collection": self._reorder_smart_collection,
                "shopify.bulk_delete_customer_addresses": (
                    self._bulk_delete_customer_addresses
                ),
                "shopify.get_theme_asset": self._get_theme_asset,
                "shopify.put_theme_asset": self._put_theme_asset,
                "shopify.delete_theme_asset": self._delete_theme_asset,
                "shopify.list_access_scopes": self._list_access_scopes,
                "shopify.disable_gift_card": self._disable_gift_card,
            }
        )
        handler = handlers.get(capability)
        if handler:
            return handler(params, credentials)
        single_shot = capability in SINGLE_SHOT
        route = ROUTES.get(capability)
        if route:
            return self._route(route, params, credentials, single_shot)
        gql = GQL_ROUTES.get(capability)
        if gql:
            return self._gql_route(gql, params, credentials, single_shot)
        raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")

    def _gql_route(
        self,
        route: "_Gql",
        params: dict,
        credentials: dict,
        single_shot: bool = False,
    ) -> dict:
        for name in route.required:
            _require(params, name)
        variables = {}
        optional = [g for g in route.optional_gids if params.get(g[0]) is not None]
        for name, resource, variable in [*route.gids, *optional]:
            value = _require(params, name)
            if isinstance(value, list):
                variables[variable] = [
                    _to_gid({name: item}, name, resource) for item in value
                ]
            else:
                variables[variable] = _to_gid(params, name, resource)
        for name in route.args:
            if params.get(name) is not None:
                variables[_camel(name)] = params[name]
        if route.input_var:
            variables[route.input_var] = {
                _camel(name): params[name]
                for name in route.inputs
                if params.get(name) is not None
            }
        if route.kind == "connection":
            maximum, default = route.page
            variables["first"] = min(params.get("limit", default), maximum)
            if params.get("page_info"):
                variables["after"] = params["page_info"]
        data = self._graphql(credentials, route.document, variables, single_shot)
        value = data.get(route.root)
        if route.kind == "connection":
            value = value or {}
            page = value.get("pageInfo") or {}
            cursor = page.get("endCursor") if page.get("hasNextPage") else None
            nodes = value.get("nodes")
            if nodes is None:
                nodes = [edge.get("node") for edge in value.get("edges", [])]
            return {route.key: nodes, "next_page_info": cursor}
        if route.kind == "node" and not value:
            raise ExecutionError(NOT_FOUND, f"{route.key} not found")
        if route.kind != "mutation":
            return {route.key: value}
        payload = dict(value or {})
        user_errors = payload.pop("userErrors", None)
        if user_errors:
            raise ExecutionError(BAD_REQUEST, _format_user_errors(user_errors))
        return payload

    def _route(
        self,
        route: _Route,
        params: dict,
        credentials: dict,
        single_shot: bool = False,
    ) -> dict:
        ids = {
            name: _require_id(params, name)
            for name in _PATH_FIELD_RE.findall(route.path)
        }
        for name in route.required:
            _require(params, name)
        path = route.path.format(**ids)
        if route.kind == "list":
            query = _list_query(params, route.filters)
            return self._list(credentials, path, route.key, query)
        query = _filter_query(params, route.filters) or None
        if route.kind == "all":
            return self._list(credentials, path, route.key, query)
        if route.kind == "get":
            return self._fetch(credentials, path, route.key, query)
        if route.kind == "count":
            return self._count(credentials, path, query)
        if route.kind == "delete":
            self._remove(credentials, path, query)
            return {"deleted": True, **ids}
        body = _pick(params, route.fields)
        if route.wrap:
            body = {route.wrap: body}
        return self._send(
            credentials, route.method, path, body, route.key, query, single_shot
        )

    # -- HTTP plumbing --------------------------------------------------------

    def _http(
        self, credentials: dict, single_shot: bool = False
    ) -> tuple[HTTPClient, dict]:
        shop_domain = credentials.get("shop_domain")
        if not shop_domain:
            raise ExecutionError(
                BAD_REQUEST,
                "credentials.shop_domain is required (e.g. my-store.myshopify.com)",
            )
        access_token = credentials.get("access_token")
        if not access_token:
            raise ExecutionError(INVALID_TOKEN, "credentials.access_token is required")
        base_url = f"https://{shop_domain}/admin/api/{API_VERSION}"
        headers = {
            "X-Shopify-Access-Token": access_token,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        http = self._http_factory(base_url)
        http.single_shot = single_shot
        return http, headers

    @staticmethod
    def _json_or_empty(resp: requests.Response) -> dict:
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    @staticmethod
    def _next_page_info(resp: Optional[requests.Response]) -> Optional[str]:
        link = resp.headers.get("Link") if resp is not None else None
        if not link:
            return None
        for chunk in link.split(","):
            match = _LINK_NEXT_RE.search(chunk)
            if not match:
                continue
            page_info = parse_qs(urlparse(match.group(1)).query).get("page_info")
            if page_info:
                return page_info[0]
        return None

    def _fetch(
        self, credentials: dict, path: str, key: str, query: Optional[dict] = None
    ) -> dict:
        http, headers = self._http(credentials)
        data = http.get_json(path, params=query, headers=headers)
        value = data.get(key) if isinstance(data, dict) else None
        if not value:
            raise ExecutionError(NOT_FOUND, f"{key} not found at {path}")
        return {key: value}

    def _list(
        self, credentials: dict, path: str, key: str, query: Optional[dict] = None
    ) -> dict:
        http, headers = self._http(credentials)
        resp = http.get(path, params=query, headers=headers)
        data = self._json_or_empty(resp)
        return {key: data.get(key, []), "next_page_info": self._next_page_info(resp)}

    def _count(
        self, credentials: dict, path: str, query: Optional[dict] = None
    ) -> dict:
        http, headers = self._http(credentials)
        data = http.get_json(path, params=query or None, headers=headers)
        return {"count": data.get("count", 0)}

    def _send(
        self,
        credentials: dict,
        method: str,
        path: str,
        body: Optional[dict],
        key: Optional[str],
        query: Optional[dict] = None,
        single_shot: bool = False,
    ) -> dict:
        http, headers = self._http(credentials, single_shot)
        resp = http.request(
            method, path, json=body or {}, params=query, headers=headers
        )
        data = self._json_or_empty(resp)
        if key is None:
            return data
        return {key: data.get(key, {})}

    def _graphql(
        self,
        credentials: dict,
        document: str,
        variables: dict,
        single_shot: bool = False,
    ) -> dict:
        http, headers = self._http(credentials, single_shot)
        resp = http.post(
            "/graphql.json",
            json={"query": document, "variables": variables},
            headers=headers,
        )
        body = self._json_or_empty(resp)
        if body.get("errors"):
            raise _graphql_error(body["errors"])
        return body.get("data") or {}

    def _remove(
        self, credentials: dict, path: str, query: Optional[dict] = None
    ) -> None:
        http, headers = self._http(credentials)
        http.delete(path, params=query, headers=headers)

    # -- Products -------------------------------------------------------------

    def _list_products(self, params: dict, credentials: dict) -> dict:
        query = {"limit": params.get("limit", 50)}
        if params.get("page_info"):
            query["page_info"] = params["page_info"]
        if params.get("status"):
            query["status"] = params["status"]
        if params.get("vendor"):
            query["vendor"] = params["vendor"]
        if params.get("product_type"):
            query["product_type"] = params["product_type"]
        http, headers = self._http(credentials)
        resp = http.get("/products.json", params=query, headers=headers)
        data = self._json_or_empty(resp)
        return {
            "products": data.get("products", []),
            "next_page_info": self._next_page_info(resp),
        }

    def _get_product(self, params: dict, credentials: dict) -> dict:
        product_id = _require_id(params, "product_id")
        http, headers = self._http(credentials)
        data = http.get_json(f"/products/{product_id}.json", headers=headers)
        product = data.get("product")
        if not product:
            raise ExecutionError(NOT_FOUND, f"product {product_id} not found")
        return {"product": product}

    def _create_product(self, params: dict, credentials: dict) -> dict:
        title = params.get("title")
        if not title:
            raise ExecutionError(BAD_REQUEST, "title is required")
        product = {"title": title}
        for field in ("body_html", "vendor", "product_type", "status", "tags"):
            if params.get(field) is not None:
                product[field] = params[field]
        if params.get("variants"):
            product["variants"] = params["variants"]
        if params.get("options"):
            product["options"] = params["options"]
        if params.get("images"):
            product["images"] = params["images"]
        http, headers = self._http(credentials)
        resp = http.post("/products.json", json={"product": product}, headers=headers)
        data = self._json_or_empty(resp)
        return {"product": data.get("product", {})}

    def _update_product(self, params: dict, credentials: dict) -> dict:
        product_id = _require_id(params, "product_id")
        product = {"id": product_id}
        for field in (
            "title",
            "body_html",
            "vendor",
            "product_type",
            "status",
            "tags",
        ):
            if params.get(field) is not None:
                product[field] = params[field]
        if params.get("variants") is not None:
            product["variants"] = params["variants"]
        http, headers = self._http(credentials)
        resp = http.put(
            f"/products/{product_id}.json",
            json={"product": product},
            headers=headers,
        )
        data = self._json_or_empty(resp)
        return {"product": data.get("product", {})}

    def _delete_product(self, params: dict, credentials: dict) -> dict:
        product_id = _require_id(params, "product_id")
        http, headers = self._http(credentials)
        http.delete(f"/products/{product_id}.json", headers=headers)
        return {"deleted": True, "product_id": product_id}

    # -- Variants -------------------------------------------------------------

    def _list_variants(self, params: dict, credentials: dict) -> dict:
        product_id = _require_id(params, "product_id")
        query = {"limit": params.get("limit", 50)}
        if params.get("page_info"):
            query["page_info"] = params["page_info"]
        http, headers = self._http(credentials)
        resp = http.get(
            f"/products/{product_id}/variants.json", params=query, headers=headers
        )
        data = self._json_or_empty(resp)
        return {
            "variants": data.get("variants", []),
            "next_page_info": self._next_page_info(resp),
        }

    def _get_variant(self, params: dict, credentials: dict) -> dict:
        variant_id = _require_id(params, "variant_id")
        http, headers = self._http(credentials)
        data = http.get_json(f"/variants/{variant_id}.json", headers=headers)
        variant = data.get("variant")
        if not variant:
            raise ExecutionError(NOT_FOUND, f"variant {variant_id} not found")
        return {"variant": variant}

    def _update_variant(self, params: dict, credentials: dict) -> dict:
        variant_id = _require_id(params, "variant_id")
        variant = {"id": variant_id}
        for field in (
            "price",
            "sku",
            "barcode",
            "inventory_quantity",
            "weight",
            "weight_unit",
            "option1",
            "option2",
            "option3",
            "taxable",
        ):
            if params.get(field) is not None:
                variant[field] = params[field]
        http, headers = self._http(credentials)
        resp = http.put(
            f"/variants/{variant_id}.json",
            json={"variant": variant},
            headers=headers,
        )
        data = self._json_or_empty(resp)
        return {"variant": data.get("variant", {})}

    # -- Orders ---------------------------------------------------------------

    def _list_orders(self, params: dict, credentials: dict) -> dict:
        query = {
            "limit": params.get("limit", 50),
            "status": params.get("status", "any"),
        }
        if params.get("financial_status"):
            query["financial_status"] = params["financial_status"]
        if params.get("fulfillment_status"):
            query["fulfillment_status"] = params["fulfillment_status"]
        if params.get("page_info"):
            query["page_info"] = params["page_info"]
        if params.get("created_at_min"):
            query["created_at_min"] = params["created_at_min"]
        if params.get("created_at_max"):
            query["created_at_max"] = params["created_at_max"]
        http, headers = self._http(credentials)
        resp = http.get("/orders.json", params=query, headers=headers)
        data = self._json_or_empty(resp)
        return {
            "orders": data.get("orders", []),
            "next_page_info": self._next_page_info(resp),
        }

    def _get_order(self, params: dict, credentials: dict) -> dict:
        order_id = _require_id(params, "order_id")
        http, headers = self._http(credentials)
        data = http.get_json(f"/orders/{order_id}.json", headers=headers)
        order = data.get("order")
        if not order:
            raise ExecutionError(NOT_FOUND, f"order {order_id} not found")
        return {"order": order}

    def _cancel_order(self, params: dict, credentials: dict) -> dict:
        order_id = _require_id(params, "order_id")
        body: dict = {}
        for field in ("reason", "email", "refund"):
            if params.get(field) is not None:
                body[field] = params[field]
        http, headers = self._http(credentials)
        resp = http.post(
            f"/orders/{order_id}/cancel.json",
            json=body or {},
            headers=headers,
        )
        data = self._json_or_empty(resp)
        return {"order": data.get("order", {})}

    def _cancel_fulfillment(self, params: dict, credentials: dict) -> dict:
        fulfillment_id = _require_id(params, "fulfillment_id")
        http, headers = self._http(credentials)
        resp = http.post(
            f"/fulfillments/{fulfillment_id}/cancel.json",
            json={},
            headers=headers,
        )
        data = self._json_or_empty(resp)
        return {"fulfillment": data.get("fulfillment", {})}

    def _refund_order(self, params: dict, credentials: dict) -> dict:
        order_id = _require_id(params, "order_id")
        refund_body = params.get("refund") or {}
        http, headers = self._http(credentials, single_shot=True)
        resp = http.post(
            f"/orders/{order_id}/refunds.json",
            json={"refund": refund_body},
            headers=headers,
        )
        data = self._json_or_empty(resp)
        return {"refund": data.get("refund", {})}

    def _fulfill_order(self, params: dict, credentials: dict) -> dict:
        order_id = _require_id(params, "order_id")

        line_items_by_fulfillment_order = params.get("line_items_by_fulfillment_order")
        http, headers = self._http(credentials)
        if not line_items_by_fulfillment_order:
            # Look up fulfillment orders so callers can fulfill the entire
            # order without precomputing the structure.
            fo_data = http.get_json(
                f"/orders/{order_id}/fulfillment_orders.json", headers=headers
            )
            fulfillment_orders = fo_data.get("fulfillment_orders", [])
            if not fulfillment_orders:
                raise ExecutionError(
                    NOT_FOUND, f"no fulfillment orders found for order {order_id}"
                )
            line_items_by_fulfillment_order = [
                {"fulfillment_order_id": fo["id"]} for fo in fulfillment_orders
            ]

        fulfillment = {
            "line_items_by_fulfillment_order": line_items_by_fulfillment_order,
            "notify_customer": params.get("notify_customer", True),
        }
        tracking_info = params.get("tracking_info")
        if tracking_info:
            fulfillment["tracking_info"] = tracking_info

        resp = http.post(
            "/fulfillments.json",
            json={"fulfillment": fulfillment},
            headers=headers,
        )
        data = self._json_or_empty(resp)
        return {"fulfillment": data.get("fulfillment", {})}

    # -- Customers ------------------------------------------------------------

    def _list_customers(self, params: dict, credentials: dict) -> dict:
        query = {"limit": params.get("limit", 50)}
        if params.get("page_info"):
            query["page_info"] = params["page_info"]
        if params.get("ids"):
            query["ids"] = ",".join(str(i) for i in params["ids"])
        http, headers = self._http(credentials)
        resp = http.get("/customers.json", params=query, headers=headers)
        data = self._json_or_empty(resp)
        return {
            "customers": data.get("customers", []),
            "next_page_info": self._next_page_info(resp),
        }

    def _get_customer(self, params: dict, credentials: dict) -> dict:
        customer_id = _require_id(params, "customer_id")
        http, headers = self._http(credentials)
        data = http.get_json(f"/customers/{customer_id}.json", headers=headers)
        customer = data.get("customer")
        if not customer:
            raise ExecutionError(NOT_FOUND, f"customer {customer_id} not found")
        return {"customer": customer}

    # -- Inventory ------------------------------------------------------------

    def _list_inventory_levels(self, params: dict, credentials: dict) -> dict:
        query = {"limit": params.get("limit", 50)}
        location_ids = params.get("location_ids")
        inventory_item_ids = params.get("inventory_item_ids")
        if not location_ids and not inventory_item_ids:
            raise ExecutionError(
                BAD_REQUEST,
                "either location_ids or inventory_item_ids must be provided",
            )
        if location_ids:
            query["location_ids"] = ",".join(str(i) for i in location_ids)
        if inventory_item_ids:
            query["inventory_item_ids"] = ",".join(str(i) for i in inventory_item_ids)
        http, headers = self._http(credentials)
        resp = http.get("/inventory_levels.json", params=query, headers=headers)
        data = self._json_or_empty(resp)
        return {
            "inventory_levels": data.get("inventory_levels", []),
            "next_page_info": self._next_page_info(resp),
        }

    # -- Store ----------------------------------------------------------------

    def _get_shop(self, params: dict, credentials: dict) -> dict:
        return self._fetch(credentials, "/shop.json", "shop")

    def _list_currencies(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/currencies.json", "currencies")

    # -- Locations ------------------------------------------------------------

    def _list_locations(self, params: dict, credentials: dict) -> dict:
        return self._list(credentials, "/locations.json", "locations")

    def _get_location(self, params: dict, credentials: dict) -> dict:
        location_id = _require_id(params, "location_id")
        return self._fetch(credentials, f"/locations/{location_id}.json", "location")

    def _count_locations(self, params: dict, credentials: dict) -> dict:
        return self._count(credentials, "/locations/count.json")

    def _list_location_inventory_levels(self, params: dict, credentials: dict) -> dict:
        location_id = _require_id(params, "location_id")
        return self._list(
            credentials,
            f"/locations/{location_id}/inventory_levels.json",
            "inventory_levels",
            _list_query(params),
        )

    # -- Inventory items and levels -------------------------------------------

    def _list_inventory_items(self, params: dict, credentials: dict) -> dict:
        ids = _require(params, "ids")
        if len(ids) > 100:
            raise ExecutionError(BAD_REQUEST, "ids accepts at most 100 values")
        query = _list_query(params)
        if "page_info" not in query:
            query["ids"] = _join_ids(ids)
        return self._list(
            credentials, "/inventory_items.json", "inventory_items", query
        )

    def _get_inventory_item(self, params: dict, credentials: dict) -> dict:
        item_id = _require_id(params, "inventory_item_id")
        return self._fetch(
            credentials, f"/inventory_items/{item_id}.json", "inventory_item"
        )

    def _update_inventory_item(self, params: dict, credentials: dict) -> dict:
        item_id = _require_id(params, "inventory_item_id")
        item = {"id": item_id}
        item.update(
            _pick(
                params,
                (
                    "sku",
                    "cost",
                    "tracked",
                    "requires_shipping",
                    "country_code_of_origin",
                    "province_code_of_origin",
                    "harmonized_system_code",
                ),
            )
        )
        return self._send(
            credentials,
            "PUT",
            f"/inventory_items/{item_id}.json",
            {"inventory_item": item},
            "inventory_item",
        )

    def _inventory_level_body(self, params: dict) -> dict:
        return {
            "inventory_item_id": int(_require_id(params, "inventory_item_id")),
            "location_id": int(_require_id(params, "location_id")),
        }

    def _adjust_inventory_level(self, params: dict, credentials: dict) -> dict:
        body = self._inventory_level_body(params)
        adjustment = params.get("available_adjustment")
        if not isinstance(adjustment, int) or isinstance(adjustment, bool):
            raise ExecutionError(BAD_REQUEST, "available_adjustment must be an integer")
        body["available_adjustment"] = adjustment
        return self._send(
            credentials,
            "POST",
            "/inventory_levels/adjust.json",
            body,
            "inventory_level",
        )

    def _set_inventory_level(self, params: dict, credentials: dict) -> dict:
        body = self._inventory_level_body(params)
        available = params.get("available")
        if not isinstance(available, int) or isinstance(available, bool):
            raise ExecutionError(BAD_REQUEST, "available must be an integer")
        body["available"] = available
        body.update(_pick(params, ("disconnect_if_necessary",)))
        return self._send(
            credentials, "POST", "/inventory_levels/set.json", body, "inventory_level"
        )

    def _connect_inventory_level(self, params: dict, credentials: dict) -> dict:
        body = self._inventory_level_body(params)
        body.update(_pick(params, ("relocate_if_necessary",)))
        return self._send(
            credentials,
            "POST",
            "/inventory_levels/connect.json",
            body,
            "inventory_level",
        )

    def _delete_inventory_level(self, params: dict, credentials: dict) -> dict:
        query = self._inventory_level_body(params)
        self._remove(credentials, "/inventory_levels.json", query)
        return {"deleted": True, **query}

    # -- Special-shaped calls -------------------------------------------------

    def _reorder_smart_collection(self, params: dict, credentials: dict) -> dict:
        collection_id = _require_id(params, "smart_collection_id")
        product_ids = _require(params, "product_ids")
        query = {
            "products[]": [
                _require_id({"product_ids": pid}, "product_ids") for pid in product_ids
            ]
        }
        query.update(_pick(params, ("sort_order",)))
        self._send(
            credentials,
            "PUT",
            f"/smart_collections/{collection_id}/order.json",
            None,
            None,
            query,
        )
        return {"reordered": True, "smart_collection_id": collection_id}

    def _bulk_delete_customer_addresses(self, params: dict, credentials: dict) -> dict:
        customer_id = _require_id(params, "customer_id")
        address_ids = [
            _require_id({"address_ids": aid}, "address_ids")
            for aid in _require(params, "address_ids")
        ]
        self._send(
            credentials,
            "PUT",
            f"/customers/{customer_id}/addresses/set.json",
            None,
            None,
            {"address_ids[]": address_ids, "operation": "destroy"},
        )
        return {"deleted": True, "customer_id": customer_id, "address_ids": address_ids}

    @staticmethod
    def _asset_query(params: dict) -> dict:
        return {"asset[key]": _require(params, "key")}

    def _get_theme_asset(self, params: dict, credentials: dict) -> dict:
        theme_id = _require_id(params, "theme_id")
        return self._fetch(
            credentials,
            f"/themes/{theme_id}/assets.json",
            "asset",
            self._asset_query(params),
        )

    def _put_theme_asset(self, params: dict, credentials: dict) -> dict:
        theme_id = _require_id(params, "theme_id")
        asset = {"key": _require(params, "key")}
        sources = _pick(params, ("value", "attachment", "src", "source_key"))
        if len(sources) != 1:
            raise ExecutionError(
                BAD_REQUEST,
                "exactly one of value, attachment, src or source_key is required",
            )
        asset.update(sources)
        return self._send(
            credentials,
            "PUT",
            f"/themes/{theme_id}/assets.json",
            {"asset": asset},
            "asset",
        )

    def _delete_theme_asset(self, params: dict, credentials: dict) -> dict:
        theme_id = _require_id(params, "theme_id")
        query = self._asset_query(params)
        self._remove(credentials, f"/themes/{theme_id}/assets.json", query)
        return {"deleted": True, "theme_id": theme_id, "key": query["asset[key]"]}

    def _disable_gift_card(self, params: dict, credentials: dict) -> dict:
        gift_card_id = _require_id(params, "gift_card_id")
        return self._send(
            credentials,
            "POST",
            f"/gift_cards/{gift_card_id}/disable.json",
            {"gift_card": {"id": int(gift_card_id)}},
            "gift_card",
        )

    def _list_access_scopes(self, params: dict, credentials: dict) -> dict:
        http, headers = self._http(credentials)
        shop_domain = credentials["shop_domain"]
        data = http.get_json(
            f"https://{shop_domain}/admin/oauth/access_scopes.json", headers=headers
        )
        return {"access_scopes": data.get("access_scopes", [])}


def _graphql_error(errors) -> ExecutionError:
    if not isinstance(errors, list):
        return ExecutionError(BAD_REQUEST, str(errors)[:500])
    codes = {
        (e.get("extensions") or {}).get("code") for e in errors if isinstance(e, dict)
    }
    message = "; ".join(
        str(e.get("message", e)) if isinstance(e, dict) else str(e) for e in errors
    )[:500]
    if "THROTTLED" in codes:
        return ExecutionError(RATE_LIMITED, message, retryable=True)
    if "ACCESS_DENIED" in codes:
        return ExecutionError(INVALID_TOKEN, message)
    if "INTERNAL_SERVER_ERROR" in codes:
        return ExecutionError(UPSTREAM_ERROR, message, retryable=True)
    return ExecutionError(BAD_REQUEST, message)


def _format_user_errors(user_errors) -> str:
    parts = []
    for error in user_errors:
        field = ".".join(str(f) for f in error.get("field") or [])
        message = error.get("message", "")
        parts.append(f"{field}: {message}" if field else message)
    return "; ".join(parts)[:500]


_DATES = (
    "created_at_min",
    "created_at_max",
    "updated_at_min",
    "updated_at_max",
)
_PUBLISHED = ("published_at_min", "published_at_max", "published_status")
_COLLECTION_FIELDS = (
    "title",
    "body_html",
    "handle",
    "published",
    "sort_order",
    "template_suffix",
    "image",
)
_ADDRESS_FIELDS = (
    "first_name",
    "last_name",
    "company",
    "address1",
    "address2",
    "city",
    "province",
    "province_code",
    "country",
    "country_code",
    "zip",
    "phone",
)
_ORDER_CREATE_FIELDS = (
    "line_items",
    "email",
    "phone",
    "customer",
    "billing_address",
    "shipping_address",
    "financial_status",
    "fulfillment_status",
    "transactions",
    "shipping_lines",
    "tax_lines",
    "discount_codes",
    "note",
    "tags",
    "currency",
    "send_receipt",
    "send_fulfillment_receipt",
    "inventory_behaviour",
    "test",
)
_ORDER_UPDATE_FIELDS = (
    "email",
    "phone",
    "note",
    "tags",
    "note_attributes",
    "shipping_address",
    "buyer_accepts_marketing",
)
_DRAFT_ORDER_FIELDS = (
    "line_items",
    "customer",
    "email",
    "note",
    "tags",
    "shipping_address",
    "billing_address",
    "shipping_line",
    "applied_discount",
    "use_customer_default_address",
    "tax_exempt",
    "note_attributes",
)
_CUSTOMER_FIELDS = (
    "first_name",
    "last_name",
    "email",
    "phone",
    "tags",
    "note",
    "verified_email",
    "tax_exempt",
    "addresses",
    "email_marketing_consent",
    "sms_marketing_consent",
)
_INVITE_FIELDS = ("to", "from", "bcc", "subject", "custom_message")
_PRICE_RULE_FIELDS = (
    "title",
    "target_type",
    "target_selection",
    "allocation_method",
    "value_type",
    "value",
    "customer_selection",
    "starts_at",
    "ends_at",
    "once_per_customer",
    "usage_limit",
    "allocation_limit",
    "entitled_product_ids",
    "entitled_variant_ids",
    "entitled_collection_ids",
    "entitled_country_ids",
    "prerequisite_product_ids",
    "prerequisite_variant_ids",
    "prerequisite_collection_ids",
    "prerequisite_customer_ids",
    "customer_segment_prerequisite_ids",
    "prerequisite_subtotal_range",
    "prerequisite_quantity_range",
    "prerequisite_shipping_price_range",
    "prerequisite_to_entitlement_quantity_ratio",
    "prerequisite_to_entitlement_purchase",
)
_PAGE_FIELDS = (
    "title",
    "body_html",
    "handle",
    "author",
    "published",
    "published_at",
    "template_suffix",
)
_BLOG_FIELDS = ("title", "handle", "commentable", "template_suffix", "tags")
_ARTICLE_FIELDS = (
    "title",
    "author",
    "body_html",
    "summary_html",
    "tags",
    "handle",
    "published",
    "published_at",
    "image",
    "template_suffix",
)
_SCRIPT_TAG_FIELDS = ("src", "event", "display_scope", "cache")
_WEBHOOK_FIELDS = ("topic", "address", "format", "fields", "metafield_namespaces")
_GIFT_CARD_UPDATE_FIELDS = ("note", "expires_on", "customer_id", "template_suffix")
_MARKETING_EVENT_FIELDS = (
    "event_type",
    "marketing_channel",
    "paid",
    "started_at",
    "ended_at",
    "scheduled_to_end_at",
    "utm_campaign",
    "utm_source",
    "utm_medium",
    "budget",
    "budget_type",
    "currency",
    "referring_domain",
    "description",
    "manage_url",
    "preview_url",
    "remote_id",
    "marketed_resources",
)
_FULFILLMENT_SERVICE_FIELDS = (
    "name",
    "callback_url",
    "inventory_management",
    "tracking_support",
    "requires_shipping_method",
    "fulfillment_orders_opt_in",
    "permits_sku_sharing",
    "format",
)
_CARRIER_SERVICE_FIELDS = ("name", "callback_url", "service_discovery", "active")
_EVENT_FIELDS = (
    "status",
    "message",
    "happened_at",
    "estimated_delivery_at",
    "address1",
    "city",
    "province",
    "country",
    "zip",
    "latitude",
    "longitude",
)

ROUTES = {
    # Products
    "shopify.count_products": _count(
        "/products/count.json",
        "vendor",
        "product_type",
        "collection_id",
        *_DATES,
        *_PUBLISHED,
    ),
    # Collections
    "shopify.list_custom_collections": _list(
        "/custom_collections.json",
        "custom_collections",
        "ids",
        "title",
        "handle",
        "product_id",
        "since_id",
        *_PUBLISHED,
        "updated_at_min",
        "updated_at_max",
    ),
    "shopify.get_custom_collection": _get(
        "/custom_collections/{custom_collection_id}.json", "custom_collection"
    ),
    "shopify.count_custom_collections": _count(
        "/custom_collections/count.json",
        "title",
        "product_id",
        *_PUBLISHED,
        "updated_at_min",
        "updated_at_max",
    ),
    "shopify.create_custom_collection": _create(
        "/custom_collections.json",
        "custom_collection",
        (*_COLLECTION_FIELDS, "collects"),
        ("title",),
    ),
    "shopify.update_custom_collection": _update(
        "/custom_collections/{custom_collection_id}.json",
        "custom_collection",
        (*_COLLECTION_FIELDS, "collects"),
    ),
    "shopify.delete_custom_collection": _delete(
        "/custom_collections/{custom_collection_id}.json"
    ),
    "shopify.list_smart_collections": _list(
        "/smart_collections.json",
        "smart_collections",
        "ids",
        "title",
        "handle",
        "product_id",
        "since_id",
        *_PUBLISHED,
        "updated_at_min",
        "updated_at_max",
    ),
    "shopify.get_smart_collection": _get(
        "/smart_collections/{smart_collection_id}.json", "smart_collection"
    ),
    "shopify.count_smart_collections": _count(
        "/smart_collections/count.json",
        "title",
        "product_id",
        *_PUBLISHED,
        "updated_at_min",
        "updated_at_max",
    ),
    "shopify.create_smart_collection": _create(
        "/smart_collections.json",
        "smart_collection",
        (*_COLLECTION_FIELDS, "rules", "disjunctive"),
        ("title", "rules"),
    ),
    "shopify.update_smart_collection": _update(
        "/smart_collections/{smart_collection_id}.json",
        "smart_collection",
        (*_COLLECTION_FIELDS, "rules", "disjunctive"),
    ),
    "shopify.delete_smart_collection": _delete(
        "/smart_collections/{smart_collection_id}.json"
    ),
    "shopify.get_collection": _get("/collections/{collection_id}.json", "collection"),
    "shopify.list_collection_products": _list(
        "/collections/{collection_id}/products.json", "products"
    ),
    "shopify.list_collects": _list("/collects.json", "collects", "since_id"),
    "shopify.get_collect": _get("/collects/{collect_id}.json", "collect"),
    "shopify.count_collects": _count("/collects/count.json"),
    "shopify.create_collect": _create(
        "/collects.json",
        "collect",
        ("product_id", "collection_id", "position", "sort_value"),
        ("product_id", "collection_id"),
    ),
    "shopify.delete_collect": _delete("/collects/{collect_id}.json"),
    # Orders
    "shopify.count_orders": _count(
        "/orders/count.json",
        "status",
        "financial_status",
        "fulfillment_status",
        *_DATES,
    ),
    "shopify.create_order": _create(
        "/orders.json", "order", _ORDER_CREATE_FIELDS, ("line_items",)
    ),
    "shopify.update_order": _update(
        "/orders/{order_id}.json", "order", _ORDER_UPDATE_FIELDS
    ),
    "shopify.delete_order": _delete("/orders/{order_id}.json"),
    "shopify.close_order": _post("/orders/{order_id}/close.json", "order"),
    "shopify.reopen_order": _post("/orders/{order_id}/open.json", "order"),
    "shopify.list_order_transactions": _all(
        "/orders/{order_id}/transactions.json",
        "transactions",
        "since_id",
        "in_shop_currency",
    ),
    "shopify.get_order_transaction": _get(
        "/orders/{order_id}/transactions/{transaction_id}.json",
        "transaction",
        "in_shop_currency",
    ),
    "shopify.count_order_transactions": _count(
        "/orders/{order_id}/transactions/count.json"
    ),
    "shopify.create_order_transaction": _create(
        "/orders/{order_id}/transactions.json",
        "transaction",
        ("kind", "amount", "currency", "parent_id", "gateway", "source", "test"),
        ("kind",),
    ),
    "shopify.list_order_refunds": _list(
        "/orders/{order_id}/refunds.json", "refunds", "in_shop_currency"
    ),
    "shopify.get_order_refund": _get(
        "/orders/{order_id}/refunds/{refund_id}.json", "refund", "in_shop_currency"
    ),
    "shopify.calculate_refund": _post(
        "/orders/{order_id}/refunds/calculate.json",
        "refund",
        ("currency", "shipping", "refund_line_items", "refund_duties"),
        "refund",
    ),
    "shopify.list_abandoned_checkouts": _list(
        "/checkouts.json", "checkouts", "since_id", "status", *_DATES
    ),
    "shopify.count_abandoned_checkouts": _count(
        "/checkouts/count.json", "since_id", "status", *_DATES
    ),
    "shopify.list_tender_transactions": _list(
        "/tender_transactions.json",
        "tender_transactions",
        "since_id",
        "processed_at",
        "processed_at_min",
        "processed_at_max",
        "order",
    ),
    # Draft orders
    "shopify.list_draft_orders": _list(
        "/draft_orders.json",
        "draft_orders",
        "ids",
        "status",
        "since_id",
        "updated_at_min",
        "updated_at_max",
    ),
    "shopify.get_draft_order": _get(
        "/draft_orders/{draft_order_id}.json", "draft_order"
    ),
    "shopify.count_draft_orders": _count(
        "/draft_orders/count.json",
        "status",
        "since_id",
        "updated_at_min",
        "updated_at_max",
    ),
    "shopify.create_draft_order": _create(
        "/draft_orders.json", "draft_order", _DRAFT_ORDER_FIELDS, ("line_items",)
    ),
    "shopify.update_draft_order": _update(
        "/draft_orders/{draft_order_id}.json", "draft_order", _DRAFT_ORDER_FIELDS
    ),
    "shopify.delete_draft_order": _delete("/draft_orders/{draft_order_id}.json"),
    "shopify.complete_draft_order": _Route(
        "send",
        "/draft_orders/{draft_order_id}/complete.json",
        "draft_order",
        ("payment_pending",),
        method="PUT",
    ),
    "shopify.send_draft_order_invoice": _post(
        "/draft_orders/{draft_order_id}/send_invoice.json",
        "draft_order_invoice",
        _INVITE_FIELDS,
        "draft_order_invoice",
    ),
    # Fulfillment orders
    "shopify.list_order_fulfillment_orders": _all(
        "/orders/{order_id}/fulfillment_orders.json", "fulfillment_orders"
    ),
    "shopify.get_fulfillment_order": _get(
        "/fulfillment_orders/{fulfillment_order_id}.json", "fulfillment_order"
    ),
    "shopify.cancel_fulfillment_order": _post(
        "/fulfillment_orders/{fulfillment_order_id}/cancel.json"
    ),
    "shopify.hold_fulfillment_order": _post(
        "/fulfillment_orders/{fulfillment_order_id}/hold.json",
        "fulfillment_order",
        ("reason", "reason_notes", "notify_merchant", "fulfillment_order_line_items"),
        "fulfillment_hold",
        ("reason",),
    ),
    "shopify.release_fulfillment_order_hold": _post(
        "/fulfillment_orders/{fulfillment_order_id}/release_hold.json",
        "fulfillment_order",
    ),
    "shopify.move_fulfillment_order": _post(
        "/fulfillment_orders/{fulfillment_order_id}/move.json",
        None,
        ("new_location_id", "fulfillment_order_line_items"),
        "fulfillment_order",
        ("new_location_id",),
    ),
    "shopify.list_fulfillment_order_move_locations": _all(
        "/fulfillment_orders/{fulfillment_order_id}/locations_for_move.json",
        "locations_for_move",
    ),
    "shopify.open_fulfillment_order": _post(
        "/fulfillment_orders/{fulfillment_order_id}/open.json", "fulfillment_order"
    ),
    "shopify.reschedule_fulfillment_order": _post(
        "/fulfillment_orders/{fulfillment_order_id}/reschedule.json",
        "fulfillment_order",
        ("new_fulfill_at",),
        "fulfillment_order",
        ("new_fulfill_at",),
    ),
    "shopify.set_fulfillment_orders_deadline": _post(
        "/fulfillment_orders/set_fulfillment_orders_deadline.json",
        None,
        ("fulfillment_order_ids", "fulfillment_deadline"),
        None,
        ("fulfillment_order_ids", "fulfillment_deadline"),
    ),
    # Fulfillments
    "shopify.list_order_fulfillments": _list(
        "/orders/{order_id}/fulfillments.json", "fulfillments", "since_id", *_DATES
    ),
    "shopify.get_order_fulfillment": _get(
        "/orders/{order_id}/fulfillments/{fulfillment_id}.json", "fulfillment"
    ),
    "shopify.count_order_fulfillments": _count(
        "/orders/{order_id}/fulfillments/count.json", *_DATES
    ),
    "shopify.list_fulfillment_order_fulfillments": _all(
        "/fulfillment_orders/{fulfillment_order_id}/fulfillments.json", "fulfillments"
    ),
    "shopify.update_fulfillment_tracking": _post(
        "/fulfillments/{fulfillment_id}/update_tracking.json",
        "fulfillment",
        ("tracking_info", "notify_customer"),
        "fulfillment",
        ("tracking_info",),
    ),
    "shopify.list_fulfillment_events": _all(
        "/orders/{order_id}/fulfillments/{fulfillment_id}/events.json",
        "fulfillment_events",
    ),
    "shopify.get_fulfillment_event": _get(
        "/orders/{order_id}/fulfillments/{fulfillment_id}/events/{event_id}.json",
        "fulfillment_event",
    ),
    "shopify.create_fulfillment_event": _create(
        "/orders/{order_id}/fulfillments/{fulfillment_id}/events.json",
        "fulfillment_event",
        _EVENT_FIELDS,
        ("status",),
        "event",
    ),
    "shopify.delete_fulfillment_event": _delete(
        "/orders/{order_id}/fulfillments/{fulfillment_id}/events/{event_id}.json"
    ),
    "shopify.list_fulfillment_services": _all(
        "/fulfillment_services.json", "fulfillment_services", "scope"
    ),
    "shopify.get_fulfillment_service": _get(
        "/fulfillment_services/{fulfillment_service_id}.json", "fulfillment_service"
    ),
    "shopify.create_fulfillment_service": _create(
        "/fulfillment_services.json",
        "fulfillment_service",
        _FULFILLMENT_SERVICE_FIELDS,
        ("name", "callback_url"),
    ),
    "shopify.update_fulfillment_service": _update(
        "/fulfillment_services/{fulfillment_service_id}.json",
        "fulfillment_service",
        _FULFILLMENT_SERVICE_FIELDS,
    ),
    "shopify.delete_fulfillment_service": _delete(
        "/fulfillment_services/{fulfillment_service_id}.json"
    ),
    "shopify.list_carrier_services": _all("/carrier_services.json", "carrier_services"),
    "shopify.get_carrier_service": _get(
        "/carrier_services/{carrier_service_id}.json", "carrier_service"
    ),
    "shopify.create_carrier_service": _create(
        "/carrier_services.json",
        "carrier_service",
        _CARRIER_SERVICE_FIELDS,
        ("name", "callback_url"),
    ),
    "shopify.update_carrier_service": _update(
        "/carrier_services/{carrier_service_id}.json",
        "carrier_service",
        _CARRIER_SERVICE_FIELDS,
    ),
    "shopify.delete_carrier_service": _delete(
        "/carrier_services/{carrier_service_id}.json"
    ),
    # Customers
    "shopify.search_customers": _list(
        "/customers/search.json", "customers", "query", "order"
    ),
    "shopify.count_customers": _count("/customers/count.json", *_DATES),
    "shopify.create_customer": _create(
        "/customers.json",
        "customer",
        (*_CUSTOMER_FIELDS, "send_email_welcome"),
    ),
    "shopify.update_customer": _update(
        "/customers/{customer_id}.json", "customer", _CUSTOMER_FIELDS
    ),
    "shopify.delete_customer": _delete("/customers/{customer_id}.json"),
    "shopify.list_customer_orders": _list(
        "/customers/{customer_id}/orders.json", "orders", "status"
    ),
    "shopify.send_customer_invite": _post(
        "/customers/{customer_id}/send_invite.json",
        "customer_invite",
        _INVITE_FIELDS,
        "customer_invite",
    ),
    "shopify.list_customer_addresses": _list(
        "/customers/{customer_id}/addresses.json", "addresses"
    ),
    "shopify.get_customer_address": _get(
        "/customers/{customer_id}/addresses/{address_id}.json", "customer_address"
    ),
    "shopify.create_customer_address": _create(
        "/customers/{customer_id}/addresses.json",
        "customer_address",
        _ADDRESS_FIELDS,
        wrap="address",
    ),
    "shopify.update_customer_address": _update(
        "/customers/{customer_id}/addresses/{address_id}.json",
        "customer_address",
        _ADDRESS_FIELDS,
        wrap="address",
    ),
    "shopify.delete_customer_address": _delete(
        "/customers/{customer_id}/addresses/{address_id}.json"
    ),
    "shopify.set_default_customer_address": _Route(
        "send",
        "/customers/{customer_id}/addresses/{address_id}/default.json",
        "customer_address",
        method="PUT",
    ),
    # Discounts
    "shopify.list_price_rules": _list(
        "/price_rules.json",
        "price_rules",
        "since_id",
        *_DATES,
        "starts_at_min",
        "starts_at_max",
        "ends_at_min",
        "ends_at_max",
        "times_used",
    ),
    "shopify.get_price_rule": _get("/price_rules/{price_rule_id}.json", "price_rule"),
    "shopify.count_price_rules": _count("/price_rules/count.json"),
    "shopify.create_price_rule": _create(
        "/price_rules.json",
        "price_rule",
        _PRICE_RULE_FIELDS,
        (
            "title",
            "target_type",
            "target_selection",
            "allocation_method",
            "value_type",
            "value",
            "customer_selection",
            "starts_at",
        ),
    ),
    "shopify.update_price_rule": _update(
        "/price_rules/{price_rule_id}.json", "price_rule", _PRICE_RULE_FIELDS
    ),
    "shopify.delete_price_rule": _delete("/price_rules/{price_rule_id}.json"),
    "shopify.list_discount_codes": _list(
        "/price_rules/{price_rule_id}/discount_codes.json", "discount_codes"
    ),
    "shopify.get_discount_code": _get(
        "/price_rules/{price_rule_id}/discount_codes/{discount_code_id}.json",
        "discount_code",
    ),
    "shopify.count_discount_codes": _count(
        "/discount_codes/count.json", "times_used", "times_used_min", "times_used_max"
    ),
    "shopify.create_discount_code": _create(
        "/price_rules/{price_rule_id}/discount_codes.json",
        "discount_code",
        ("code",),
        ("code",),
    ),
    "shopify.update_discount_code": _update(
        "/price_rules/{price_rule_id}/discount_codes/{discount_code_id}.json",
        "discount_code",
        ("code",),
    ),
    "shopify.delete_discount_code": _delete(
        "/price_rules/{price_rule_id}/discount_codes/{discount_code_id}.json"
    ),
    "shopify.create_discount_code_batch": _post(
        "/price_rules/{price_rule_id}/batch.json",
        "discount_code_creation",
        ("discount_codes",),
        required=("discount_codes",),
    ),
    "shopify.get_discount_code_batch": _get(
        "/price_rules/{price_rule_id}/batch/{batch_id}.json", "discount_code_creation"
    ),
    "shopify.list_discount_code_batch_codes": _all(
        "/price_rules/{price_rule_id}/batch/{batch_id}/discount_codes.json",
        "discount_codes",
    ),
}

_COMMENT_FIELDS = ("body", "body_html", "author", "email", "ip", "published_at")

ROUTES.update(
    {
        "shopify.list_pages": _list(
            "/pages.json",
            "pages",
            "title",
            "handle",
            "since_id",
            *_DATES,
            *_PUBLISHED,
        ),
        "shopify.get_page": _get("/pages/{page_id}.json", "page"),
        "shopify.count_pages": _count(
            "/pages/count.json", "title", *_DATES, *_PUBLISHED
        ),
        "shopify.create_page": _create("/pages.json", "page", _PAGE_FIELDS, ("title",)),
        "shopify.update_page": _update("/pages/{page_id}.json", "page", _PAGE_FIELDS),
        "shopify.delete_page": _delete("/pages/{page_id}.json"),
        "shopify.list_blogs": _list("/blogs.json", "blogs", "handle", "since_id"),
        "shopify.get_blog": _get("/blogs/{blog_id}.json", "blog"),
        "shopify.count_blogs": _count("/blogs/count.json"),
        "shopify.create_blog": _create("/blogs.json", "blog", _BLOG_FIELDS, ("title",)),
        "shopify.update_blog": _update("/blogs/{blog_id}.json", "blog", _BLOG_FIELDS),
        "shopify.delete_blog": _delete("/blogs/{blog_id}.json"),
        "shopify.list_articles": _list(
            "/blogs/{blog_id}/articles.json",
            "articles",
            "author",
            "handle",
            "tag",
            "since_id",
            *_DATES,
            *_PUBLISHED,
        ),
        "shopify.get_article": _get(
            "/blogs/{blog_id}/articles/{article_id}.json", "article"
        ),
        "shopify.count_articles": _count(
            "/blogs/{blog_id}/articles/count.json", *_DATES, *_PUBLISHED
        ),
        "shopify.create_article": _create(
            "/blogs/{blog_id}/articles.json", "article", _ARTICLE_FIELDS, ("title",)
        ),
        "shopify.update_article": _update(
            "/blogs/{blog_id}/articles/{article_id}.json", "article", _ARTICLE_FIELDS
        ),
        "shopify.delete_article": _delete(
            "/blogs/{blog_id}/articles/{article_id}.json"
        ),
        "shopify.list_article_authors": _all("/articles/authors.json", "authors"),
        "shopify.list_article_tags": _all(
            "/articles/tags.json", "tags", "limit", "popular"
        ),
        "shopify.list_comments": _list(
            "/comments.json",
            "comments",
            "blog_id",
            "article_id",
            "status",
            "since_id",
            *_DATES,
            *_PUBLISHED,
        ),
        "shopify.get_comment": _get("/comments/{comment_id}.json", "comment"),
        "shopify.count_comments": _count(
            "/comments/count.json",
            "blog_id",
            "article_id",
            "status",
            *_DATES,
            *_PUBLISHED,
        ),
        "shopify.create_comment": _create(
            "/comments.json",
            "comment",
            ("blog_id", "article_id", *_COMMENT_FIELDS),
            ("blog_id", "article_id", "body", "author", "email"),
        ),
        "shopify.update_comment": _update(
            "/comments/{comment_id}.json", "comment", _COMMENT_FIELDS
        ),
        "shopify.spam_comment": _post("/comments/{comment_id}/spam.json", None),
        "shopify.not_spam_comment": _post("/comments/{comment_id}/not_spam.json", None),
        "shopify.approve_comment": _post("/comments/{comment_id}/approve.json", None),
        "shopify.remove_comment": _post("/comments/{comment_id}/remove.json", None),
        "shopify.restore_comment": _post("/comments/{comment_id}/restore.json", None),
        "shopify.list_redirects": _list(
            "/redirects.json", "redirects", "path", "target", "since_id"
        ),
        "shopify.get_redirect": _get("/redirects/{redirect_id}.json", "redirect"),
        "shopify.count_redirects": _count("/redirects/count.json", "path", "target"),
        "shopify.create_redirect": _create(
            "/redirects.json", "redirect", ("path", "target"), ("path", "target")
        ),
        "shopify.update_redirect": _update(
            "/redirects/{redirect_id}.json", "redirect", ("path", "target")
        ),
        "shopify.delete_redirect": _delete("/redirects/{redirect_id}.json"),
        "shopify.list_script_tags": _list(
            "/script_tags.json", "script_tags", "src", "since_id", *_DATES
        ),
        "shopify.get_script_tag": _get(
            "/script_tags/{script_tag_id}.json", "script_tag"
        ),
        "shopify.count_script_tags": _count("/script_tags/count.json", "src"),
        "shopify.create_script_tag": _create(
            "/script_tags.json", "script_tag", _SCRIPT_TAG_FIELDS, ("src", "event")
        ),
        "shopify.update_script_tag": _update(
            "/script_tags/{script_tag_id}.json", "script_tag", _SCRIPT_TAG_FIELDS
        ),
        "shopify.delete_script_tag": _delete("/script_tags/{script_tag_id}.json"),
        "shopify.list_themes": _all("/themes.json", "themes", "role"),
        "shopify.get_theme": _get("/themes/{theme_id}.json", "theme"),
        "shopify.create_theme": _create(
            "/themes.json", "theme", ("name", "src", "role"), ("name",)
        ),
        "shopify.update_theme": _update(
            "/themes/{theme_id}.json", "theme", ("name", "role")
        ),
        "shopify.delete_theme": _delete("/themes/{theme_id}.json"),
        "shopify.list_theme_assets": _all("/themes/{theme_id}/assets.json", "assets"),
    }
)

_PAYMENTS_CURSOR = ("since_id", "last_id")

ROUTES.update(
    {
        "shopify.list_webhooks": _list(
            "/webhooks.json", "webhooks", "address", "topic", "since_id", *_DATES
        ),
        "shopify.get_webhook": _get("/webhooks/{webhook_id}.json", "webhook"),
        "shopify.count_webhooks": _count("/webhooks/count.json", "address", "topic"),
        "shopify.create_webhook": _create(
            "/webhooks.json", "webhook", _WEBHOOK_FIELDS, ("topic", "address")
        ),
        "shopify.update_webhook": _update(
            "/webhooks/{webhook_id}.json",
            "webhook",
            ("address", "format", "fields", "metafield_namespaces"),
        ),
        "shopify.delete_webhook": _delete("/webhooks/{webhook_id}.json"),
        "shopify.list_events": _list(
            "/events.json",
            "events",
            "filter",
            "verb",
            "since_id",
            "created_at_min",
            "created_at_max",
        ),
        "shopify.get_event": _get("/events/{event_id}.json", "event"),
        "shopify.count_events": _count(
            "/events/count.json", "created_at_min", "created_at_max"
        ),
        "shopify.list_order_events": _list(
            "/orders/{order_id}/events.json", "events", "verb", "since_id"
        ),
        "shopify.list_product_events": _list(
            "/products/{product_id}/events.json", "events", "verb", "since_id"
        ),
        "shopify.list_gift_cards": _list(
            "/gift_cards.json", "gift_cards", "status", "since_id"
        ),
        "shopify.get_gift_card": _get("/gift_cards/{gift_card_id}.json", "gift_card"),
        "shopify.count_gift_cards": _count("/gift_cards/count.json", "status"),
        "shopify.search_gift_cards": _list(
            "/gift_cards/search.json", "gift_cards", "query", "order"
        ),
        "shopify.create_gift_card": _create(
            "/gift_cards.json",
            "gift_card",
            ("initial_value", "code", "currency", *_GIFT_CARD_UPDATE_FIELDS),
            ("initial_value",),
        ),
        "shopify.update_gift_card": _update(
            "/gift_cards/{gift_card_id}.json", "gift_card", _GIFT_CARD_UPDATE_FIELDS
        ),
        "shopify.get_payments_balance": _get(
            "/shopify_payments/balance.json", "balance"
        ),
        "shopify.list_payouts": _list(
            "/shopify_payments/payouts.json",
            "payouts",
            *_PAYMENTS_CURSOR,
            "status",
            "date",
            "date_min",
            "date_max",
        ),
        "shopify.get_payout": _get(
            "/shopify_payments/payouts/{payout_id}.json", "payout"
        ),
        "shopify.list_payment_balance_transactions": _list(
            "/shopify_payments/balance/transactions.json",
            "transactions",
            *_PAYMENTS_CURSOR,
            "payout_id",
            "payout_status",
            "test",
        ),
        "shopify.list_disputes": _list(
            "/shopify_payments/disputes.json",
            "disputes",
            *_PAYMENTS_CURSOR,
            "status",
            "initiated_at",
        ),
        "shopify.get_dispute": _get(
            "/shopify_payments/disputes/{dispute_id}.json", "dispute"
        ),
        "shopify.list_marketing_events": _all(
            "/marketing_events.json", "marketing_events", "limit", "offset"
        ),
        "shopify.get_marketing_event": _get(
            "/marketing_events/{marketing_event_id}.json", "marketing_event"
        ),
        "shopify.count_marketing_events": _count("/marketing_events/count.json"),
        "shopify.create_marketing_event": _create(
            "/marketing_events.json",
            "marketing_event",
            _MARKETING_EVENT_FIELDS,
            ("event_type", "marketing_channel", "paid", "started_at"),
        ),
        "shopify.update_marketing_event": _update(
            "/marketing_events/{marketing_event_id}.json",
            "marketing_event",
            _MARKETING_EVENT_FIELDS,
        ),
        "shopify.delete_marketing_event": _delete(
            "/marketing_events/{marketing_event_id}.json"
        ),
        "shopify.create_marketing_engagements": _post(
            "/marketing_events/{marketing_event_id}/engagements.json",
            "engagements",
            ("engagements",),
            required=("engagements",),
        ),
        "shopify.list_users": _list("/users.json", "users"),
        "shopify.get_user": _get("/users/{user_id}.json", "user"),
        "shopify.get_current_user": _get("/users/current.json", "user"),
        "shopify.list_countries": _all("/countries.json", "countries", "since_id"),
        "shopify.get_country": _get("/countries/{country_id}.json", "country"),
        "shopify.count_countries": _count("/countries/count.json"),
        "shopify.list_provinces": _all(
            "/countries/{country_id}/provinces.json", "provinces", "since_id"
        ),
        "shopify.get_province": _get(
            "/countries/{country_id}/provinces/{province_id}.json", "province"
        ),
        "shopify.count_provinces": _count(
            "/countries/{country_id}/provinces/count.json"
        ),
        "shopify.list_policies": _all("/policies.json", "policies"),
        "shopify.list_shipping_zones": _all("/shipping_zones.json", "shipping_zones"),
        "shopify.list_deprecated_api_calls": _all(
            "/deprecated_api_calls.json", "deprecated_api_calls"
        ),
    }
)

ROUTES.update(
    {
        "shopify.request_fulfillment": _post(
            "/fulfillment_orders/{fulfillment_order_id}/fulfillment_request.json",
            None,
            ("message", "notify_customer", "fulfillment_order_line_items"),
            "fulfillment_request",
        ),
        "shopify.request_fulfillment_cancellation": _post(
            "/fulfillment_orders/{fulfillment_order_id}/cancellation_request.json",
            "fulfillment_order",
            ("message",),
            "cancellation_request",
        ),
        "shopify.list_gift_card_adjustments": _all(
            "/gift_cards/{gift_card_id}/adjustments.json", "adjustments"
        ),
        "shopify.get_gift_card_adjustment": _get(
            "/gift_cards/{gift_card_id}/adjustments/{adjustment_id}.json",
            "adjustment",
        ),
        "shopify.create_gift_card_adjustment": _create(
            "/gift_cards/{gift_card_id}/adjustments.json",
            "adjustment",
            (
                "amount",
                "note",
                "remote_transaction_ref",
                "remote_transaction_url",
                "processed_at",
            ),
            ("amount",),
        ),
    }
)

METAFIELD_OWNER_PATHS = {
    "shop": "",
    "product": "/products/{product_id}",
    "variant": "/variants/{variant_id}",
    "product_image": "/product_images/{image_id}",
    "collection": "/collections/{collection_id}",
    "customer": "/customers/{customer_id}",
    "order": "/orders/{order_id}",
    "draft_order": "/draft_orders/{draft_order_id}",
    "location": "/locations/{location_id}",
    "page": "/pages/{page_id}",
    "blog": "/blogs/{blog_id}",
    "article": "/articles/{article_id}",
}
_METAFIELD_FILTERS = ("namespace", "key", "type", "since_id", "fields", *_DATES)


def _metafield_routes(owner: str, prefix: str) -> dict:
    base = f"{prefix}/metafields"
    item = f"{base}/{{metafield_id}}.json"
    return {
        f"shopify.list_{owner}_metafields": _list(
            f"{base}.json", "metafields", *_METAFIELD_FILTERS
        ),
        f"shopify.count_{owner}_metafields": _count(f"{base}/count.json"),
        f"shopify.get_{owner}_metafield": _get(item, "metafield"),
        f"shopify.create_{owner}_metafield": _create(
            f"{base}.json",
            "metafield",
            ("namespace", "key", "value", "type", "description"),
            ("namespace", "key", "value", "type"),
        ),
        f"shopify.update_{owner}_metafield": _update(
            item, "metafield", ("value", "type", "description")
        ),
        f"shopify.delete_{owner}_metafield": _delete(item),
    }


for _owner, _prefix in METAFIELD_OWNER_PATHS.items():
    ROUTES.update(_metafield_routes(_owner, _prefix))


_GID_RE = re.compile(r"^gid://shopify/[A-Za-z0-9]+/[0-9]{1,20}$")
_USER_ERRORS = "userErrors { field message }"
_PAGE_INFO = "pageInfo { hasNextPage endCursor }"


def _camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(part.title() for part in rest)


def _to_gid(params: dict, name: str, resource: Optional[str]) -> str:
    value = str(params[name])
    if resource and _ID_RE.fullmatch(value):
        return f"gid://shopify/{resource}/{value}"
    if not _GID_RE.fullmatch(value):
        hint = "a numeric ID or " if resource else ""
        raise ExecutionError(
            BAD_REQUEST, f"{name} must be {hint}a Shopify GID (gid://shopify/...)"
        )
    return value


class _Gql(NamedTuple):
    """One GraphQL Admin operation with a fixed document.

    ``args`` are passed as top-level camelCase variables. ``gids`` are
    ``(param, type, variable)``: the param becomes a GID (a numeric ID is
    converted when ``type`` is set). ``optional_gids`` work the same but are
    skipped when absent. ``inputs`` fill the ``input_var`` object.
    """

    kind: str
    document: str
    root: str
    key: Optional[str] = None
    args: tuple = ()
    gids: tuple = ()
    input_var: Optional[str] = None
    inputs: tuple = ()
    required: tuple = ()
    optional_gids: tuple = ()
    page: tuple = (250, 50)


def _gql_connection(document, root, key, *args, gids=()):
    return _Gql("connection", document, root, key, args, gids)


def _gql_node(document, root, key, args=(), gids=()):
    return _Gql("node", document, root, key, args, gids, required=args)


def _gql_query(document, root, key, args=()):
    return _Gql("query", document, root, key, args)


def _gql_mutation(
    document,
    root,
    args=(),
    gids=(),
    input_var=None,
    inputs=(),
    required=(),
    optional_gids=(),
):
    return _Gql(
        "mutation",
        document,
        root,
        None,
        args,
        gids,
        input_var,
        inputs,
        required,
        optional_gids,
    )


_METAOBJECT_FIELDS = "id handle type displayName updatedAt fields { key type value }"
_METAOBJECT_DEFINITION_FIELDS = (
    "id name type description displayNameKey metaobjectsCount "
    "fieldDefinitions { key name description required type { name } }"
)
_FILE_FIELDS = (
    "id alt createdAt fileStatus "
    "... on GenericFile { url mimeType originalFileSize } "
    "... on MediaImage { mimeType image { url width height } } "
    "... on Video { originalSource { url } }"
)
_VARIANT_FIELDS_GQL = "id title sku price compareAtPrice position"
_SHOP_LOCALE_FIELDS = "locale name primary published"
_TRANSLATABLE_CONTENT = "translatableContent { key value digest locale }"

GQL_ROUTES = {
    "shopify.list_metaobject_definitions": _gql_connection(
        "query ListMetaobjectDefinitions($first: Int!, $after: String) {"
        " metaobjectDefinitions(first: $first, after: $after) {"
        f" nodes {{ {_METAOBJECT_DEFINITION_FIELDS} }} {_PAGE_INFO} }} }}",
        "metaobjectDefinitions",
        "metaobject_definitions",
    ),
    "shopify.get_metaobject_definition": _gql_node(
        "query GetMetaobjectDefinition($id: ID!) {"
        f" metaobjectDefinition(id: $id) {{ {_METAOBJECT_DEFINITION_FIELDS} }} }}",
        "metaobjectDefinition",
        "metaobject_definition",
        gids=(("metaobject_definition_id", "MetaobjectDefinition", "id"),),
    ),
    "shopify.get_metaobject_definition_by_type": _gql_node(
        "query GetMetaobjectDefinitionByType($type: String!) {"
        f" metaobjectDefinitionByType(type: $type) {{ {_METAOBJECT_DEFINITION_FIELDS} }} }}",
        "metaobjectDefinitionByType",
        "metaobject_definition",
        ("type",),
    ),
    "shopify.create_metaobject_definition": _gql_mutation(
        "mutation CreateMetaobjectDefinition("
        "$definition: MetaobjectDefinitionCreateInput!) {"
        " metaobjectDefinitionCreate(definition: $definition) {"
        f" metaobjectDefinition {{ {_METAOBJECT_DEFINITION_FIELDS} }} {_USER_ERRORS} }} }}",
        "metaobjectDefinitionCreate",
        input_var="definition",
        inputs=(
            "type",
            "name",
            "description",
            "field_definitions",
            "display_name_key",
            "access",
            "capabilities",
        ),
        required=("type", "field_definitions"),
    ),
    "shopify.update_metaobject_definition": _gql_mutation(
        "mutation UpdateMetaobjectDefinition("
        "$id: ID!, $definition: MetaobjectDefinitionUpdateInput!) {"
        " metaobjectDefinitionUpdate(id: $id, definition: $definition) {"
        f" metaobjectDefinition {{ {_METAOBJECT_DEFINITION_FIELDS} }} {_USER_ERRORS} }} }}",
        "metaobjectDefinitionUpdate",
        gids=(("metaobject_definition_id", "MetaobjectDefinition", "id"),),
        input_var="definition",
        inputs=(
            "name",
            "description",
            "field_definitions",
            "display_name_key",
            "access",
            "capabilities",
            "reset_field_order",
        ),
    ),
    "shopify.delete_metaobject_definition": _gql_mutation(
        "mutation DeleteMetaobjectDefinition($id: ID!) {"
        f" metaobjectDefinitionDelete(id: $id) {{ deletedId {_USER_ERRORS} }} }}",
        "metaobjectDefinitionDelete",
        gids=(("metaobject_definition_id", "MetaobjectDefinition", "id"),),
    ),
    "shopify.list_metaobjects": _Gql(
        "connection",
        "query ListMetaobjects($type: String!, $first: Int!, $after: String,"
        " $sortKey: String, $reverse: Boolean) {"
        " metaobjects(type: $type, first: $first, after: $after,"
        " sortKey: $sortKey, reverse: $reverse) {"
        f" nodes {{ {_METAOBJECT_FIELDS} }} {_PAGE_INFO} }} }}",
        "metaobjects",
        "metaobjects",
        ("type", "sort_key", "reverse"),
        required=("type",),
    ),
    "shopify.get_metaobject": _gql_node(
        "query GetMetaobject($id: ID!) {"
        f" metaobject(id: $id) {{ {_METAOBJECT_FIELDS} }} }}",
        "metaobject",
        "metaobject",
        gids=(("metaobject_id", "Metaobject", "id"),),
    ),
    "shopify.get_metaobject_by_handle": _Gql(
        "node",
        "query GetMetaobjectByHandle($handle: MetaobjectHandleInput!) {"
        f" metaobjectByHandle(handle: $handle) {{ {_METAOBJECT_FIELDS} }} }}",
        "metaobjectByHandle",
        "metaobject",
        input_var="handle",
        inputs=("type", "handle"),
        required=("type", "handle"),
    ),
    "shopify.create_metaobject": _gql_mutation(
        "mutation CreateMetaobject($metaobject: MetaobjectCreateInput!) {"
        " metaobjectCreate(metaobject: $metaobject) {"
        f" metaobject {{ {_METAOBJECT_FIELDS} }} {_USER_ERRORS} }} }}",
        "metaobjectCreate",
        input_var="metaobject",
        inputs=("type", "handle", "fields", "capabilities"),
        required=("type", "fields"),
    ),
    "shopify.update_metaobject": _gql_mutation(
        "mutation UpdateMetaobject($id: ID!, $metaobject: MetaobjectUpdateInput!) {"
        " metaobjectUpdate(id: $id, metaobject: $metaobject) {"
        f" metaobject {{ {_METAOBJECT_FIELDS} }} {_USER_ERRORS} }} }}",
        "metaobjectUpdate",
        gids=(("metaobject_id", "Metaobject", "id"),),
        input_var="metaobject",
        inputs=("handle", "fields", "capabilities", "redirect_new_handle"),
    ),
    "shopify.delete_metaobject": _gql_mutation(
        "mutation DeleteMetaobject($id: ID!) {"
        f" metaobjectDelete(id: $id) {{ deletedId {_USER_ERRORS} }} }}",
        "metaobjectDelete",
        gids=(("metaobject_id", "Metaobject", "id"),),
    ),
    "shopify.list_files": _gql_connection(
        "query ListFiles($first: Int!, $after: String, $query: String,"
        " $sortKey: FileSortKeys, $reverse: Boolean) {"
        " files(first: $first, after: $after, query: $query,"
        " sortKey: $sortKey, reverse: $reverse) {"
        f" nodes {{ {_FILE_FIELDS} }} {_PAGE_INFO} }} }}",
        "files",
        "files",
        "query",
        "sort_key",
        "reverse",
    ),
    "shopify.create_files": _gql_mutation(
        "mutation CreateFiles($files: [FileCreateInput!]!) {"
        f" fileCreate(files: $files) {{ files {{ {_FILE_FIELDS} }} {_USER_ERRORS} }} }}",
        "fileCreate",
        args=("files",),
        required=("files",),
    ),
    "shopify.update_files": _gql_mutation(
        "mutation UpdateFiles($files: [FileUpdateInput!]!) {"
        f" fileUpdate(files: $files) {{ files {{ {_FILE_FIELDS} }} {_USER_ERRORS} }} }}",
        "fileUpdate",
        args=("files",),
        required=("files",),
    ),
    "shopify.delete_files": _gql_mutation(
        "mutation DeleteFiles($fileIds: [ID!]!) {"
        f" fileDelete(fileIds: $fileIds) {{ deletedFileIds {_USER_ERRORS} }} }}",
        "fileDelete",
        gids=(("file_ids", None, "fileIds"),),
    ),
    "shopify.bulk_create_variants": _gql_mutation(
        "mutation BulkCreateVariants($productId: ID!,"
        " $variants: [ProductVariantsBulkInput!]!) {"
        " productVariantsBulkCreate(productId: $productId, variants: $variants) {"
        f" productVariants {{ {_VARIANT_FIELDS_GQL} }} {_USER_ERRORS} }} }}",
        "productVariantsBulkCreate",
        args=("variants",),
        gids=(("product_id", "Product", "productId"),),
        required=("variants",),
    ),
    "shopify.bulk_update_variants": _gql_mutation(
        "mutation BulkUpdateVariants($productId: ID!,"
        " $variants: [ProductVariantsBulkInput!]!, $allowPartialUpdates: Boolean) {"
        " productVariantsBulkUpdate(productId: $productId, variants: $variants,"
        " allowPartialUpdates: $allowPartialUpdates) {"
        f" productVariants {{ {_VARIANT_FIELDS_GQL} }} {_USER_ERRORS} }} }}",
        "productVariantsBulkUpdate",
        args=("variants", "allow_partial_updates"),
        gids=(("product_id", "Product", "productId"),),
        required=("variants",),
    ),
    "shopify.bulk_delete_variants": _gql_mutation(
        "mutation BulkDeleteVariants($productId: ID!, $variantsIds: [ID!]!) {"
        " productVariantsBulkDelete(productId: $productId, variantsIds: $variantsIds) {"
        f" product {{ id }} {_USER_ERRORS} }} }}",
        "productVariantsBulkDelete",
        gids=(
            ("product_id", "Product", "productId"),
            ("variant_ids", "ProductVariant", "variantsIds"),
        ),
    ),
    "shopify.reorder_variants": _gql_mutation(
        "mutation ReorderVariants($productId: ID!,"
        " $positions: [ProductVariantPositionInput!]!) {"
        " productVariantsBulkReorder(productId: $productId, positions: $positions) {"
        f" product {{ id }} {_USER_ERRORS} }} }}",
        "productVariantsBulkReorder",
        args=("positions",),
        gids=(("product_id", "Product", "productId"),),
        required=("positions",),
    ),
    "shopify.list_publications": _gql_connection(
        "query ListPublications($first: Int!, $after: String) {"
        " publications(first: $first, after: $after) {"
        f" nodes {{ id name supportsFuturePublishing }} {_PAGE_INFO} }} }}",
        "publications",
        "publications",
    ),
    "shopify.publish_resource": _gql_mutation(
        "mutation PublishResource($id: ID!, $input: [PublicationInput!]!) {"
        " publishablePublish(id: $id, input: $input) {"
        " publishable { ... on Product { id title } ... on Collection { id title } }"
        f" {_USER_ERRORS} }} }}",
        "publishablePublish",
        args=("input",),
        gids=(("resource_id", None, "id"),),
        required=("input",),
    ),
    "shopify.unpublish_resource": _gql_mutation(
        "mutation UnpublishResource($id: ID!, $input: [PublicationInput!]!) {"
        " publishableUnpublish(id: $id, input: $input) {"
        " publishable { ... on Product { id title } ... on Collection { id title } }"
        f" {_USER_ERRORS} }} }}",
        "publishableUnpublish",
        args=("input",),
        gids=(("resource_id", None, "id"),),
        required=("input",),
    ),
    "shopify.list_shop_locales": _gql_query(
        "query ListShopLocales($published: Boolean) {"
        f" shopLocales(published: $published) {{ {_SHOP_LOCALE_FIELDS} }} }}",
        "shopLocales",
        "shop_locales",
        ("published",),
    ),
    "shopify.list_available_locales": _gql_query(
        "query ListAvailableLocales { availableLocales { isoCode name } }",
        "availableLocales",
        "available_locales",
    ),
    "shopify.enable_shop_locale": _gql_mutation(
        "mutation EnableShopLocale($locale: String!) {"
        f" shopLocaleEnable(locale: $locale) {{ shopLocale {{ {_SHOP_LOCALE_FIELDS} }}"
        f" {_USER_ERRORS} }} }}",
        "shopLocaleEnable",
        args=("locale",),
        required=("locale",),
    ),
    "shopify.update_shop_locale": _gql_mutation(
        "mutation UpdateShopLocale($locale: String!, $shopLocale: ShopLocaleInput!) {"
        " shopLocaleUpdate(locale: $locale, shopLocale: $shopLocale) {"
        f" shopLocale {{ {_SHOP_LOCALE_FIELDS} }} {_USER_ERRORS} }} }}",
        "shopLocaleUpdate",
        args=("locale",),
        input_var="shopLocale",
        inputs=("published",),
        required=("locale", "published"),
    ),
    "shopify.disable_shop_locale": _gql_mutation(
        "mutation DisableShopLocale($locale: String!) {"
        f" shopLocaleDisable(locale: $locale) {{ locale {_USER_ERRORS} }} }}",
        "shopLocaleDisable",
        args=("locale",),
        required=("locale",),
    ),
    "shopify.list_translatable_resources": _Gql(
        "connection",
        "query ListTranslatableResources($resourceType: TranslatableResourceType!,"
        " $first: Int!, $after: String) {"
        " translatableResources(resourceType: $resourceType, first: $first,"
        f" after: $after) {{ nodes {{ resourceId {_TRANSLATABLE_CONTENT} }}"
        f" {_PAGE_INFO} }} }}",
        "translatableResources",
        "translatable_resources",
        ("resource_type",),
        required=("resource_type",),
    ),
    "shopify.get_translatable_resource": _gql_node(
        "query GetTranslatableResource($resourceId: ID!, $locale: String!) {"
        f" translatableResource(resourceId: $resourceId) {{ resourceId"
        f" {_TRANSLATABLE_CONTENT}"
        " translations(locale: $locale) { key value locale outdated } } }",
        "translatableResource",
        "translatable_resource",
        ("locale",),
        (("resource_id", None, "resourceId"),),
    ),
    "shopify.register_translations": _gql_mutation(
        "mutation RegisterTranslations($resourceId: ID!,"
        " $translations: [TranslationInput!]!) {"
        " translationsRegister(resourceId: $resourceId, translations: $translations) {"
        f" translations {{ key value locale }} {_USER_ERRORS} }} }}",
        "translationsRegister",
        args=("translations",),
        gids=(("resource_id", None, "resourceId"),),
        required=("translations",),
    ),
    "shopify.remove_translations": _gql_mutation(
        "mutation RemoveTranslations($resourceId: ID!, $translationKeys: [String!]!,"
        " $locales: [String!]!) {"
        " translationsRemove(resourceId: $resourceId,"
        " translationKeys: $translationKeys, locales: $locales) {"
        f" translations {{ key locale }} {_USER_ERRORS} }} }}",
        "translationsRemove",
        args=("translation_keys", "locales"),
        gids=(("resource_id", None, "resourceId"),),
        required=("translation_keys", "locales"),
    ),
}
_MONEY = "shopMoney { amount currencyCode }"
_JOB = "job { id done }"
_DISCOUNT_TYPES = (
    "DiscountCodeBasic",
    "DiscountCodeBxgy",
    "DiscountCodeFreeShipping",
    "DiscountCodeApp",
    "DiscountAutomaticBasic",
    "DiscountAutomaticBxgy",
    "DiscountAutomaticFreeShipping",
    "DiscountAutomaticApp",
)
_DISCOUNT_SUMMARY = "title status startsAt endsAt"


def _discount_union(types, codes=10):
    parts = []
    for name in types:
        fields = _DISCOUNT_SUMMARY
        if not name.endswith("App"):
            fields += " summary"
        if "Code" in name:
            fields += f" codes(first: {codes}) {{ nodes {{ id code }} }}"
        parts.append(f"... on {name} {{ {fields} }}")
    return "__typename " + " ".join(parts)


_DISCOUNT_NODE_FIELDS = f"id discount {{ {_discount_union(_DISCOUNT_TYPES)} }}"
_DISCOUNT_LIST_FIELDS = f"id discount {{ {_discount_union(_DISCOUNT_TYPES, 5)} }}"
_CODE_DISCOUNT_FIELDS = f"id codeDiscount {{ {_discount_union(_DISCOUNT_TYPES[:4])} }}"
_AUTOMATIC_DISCOUNT_FIELDS = (
    f"id automaticDiscount {{ {_discount_union(_DISCOUNT_TYPES[4:])} }}"
)
_BULK_CREATION_FIELDS = "id done codesCount importedCount failedCount createdAt"

_DISCOUNT_COMMON = ("title", "starts_at", "ends_at", "combines_with", "context")
_DISCOUNT_CODE_ONLY = ("code", "usage_limit", "applies_once_per_customer")
_DISCOUNT_KINDS = {
    "basic": (
        "Basic",
        ("minimum_requirement", "customer_gets", "recurring_cycle_limit"),
        ("customer_gets",),
    ),
    "bxgy": (
        "Bxgy",
        ("customer_buys", "customer_gets", "uses_per_order_limit"),
        ("customer_buys", "customer_gets"),
    ),
    "free_shipping": (
        "FreeShipping",
        (
            "minimum_requirement",
            "destination",
            "maximum_shipping_price",
            "recurring_cycle_limit",
            "applies_on_one_time_purchase",
            "applies_on_subscription",
        ),
        (),
    ),
}
_DISCOUNT_ARGUMENTS = {
    ("code", "basic"): "basicCodeDiscount",
    ("code", "bxgy"): "bxgyCodeDiscount",
    ("code", "free_shipping"): "freeShippingCodeDiscount",
    ("automatic", "basic"): "automaticBasicDiscount",
    ("automatic", "bxgy"): "automaticBxgyDiscount",
    ("automatic", "free_shipping"): "freeShippingAutomaticDiscount",
}
_DISCOUNT_OWNERS = {
    "code": ("Code", "DiscountCodeNode", "codeDiscountNode", _CODE_DISCOUNT_FIELDS),
    "automatic": (
        "Automatic",
        "DiscountAutomaticNode",
        "automaticDiscountNode",
        _AUTOMATIC_DISCOUNT_FIELDS,
    ),
}


def _discount_routes() -> dict:
    routes = {}
    for (owner, kind), argument in _DISCOUNT_ARGUMENTS.items():
        gql_owner, node, payload, fields = _DISCOUNT_OWNERS[owner]
        type_name, extra, extra_required = _DISCOUNT_KINDS[kind]
        code_only = _DISCOUNT_CODE_ONLY if owner == "code" else ()
        inputs = (*_DISCOUNT_COMMON, *code_only, *extra)
        input_type = f"Discount{gql_owner}{type_name}Input!"
        root = f"discount{gql_owner}{type_name}"
        label = f"{type_name}{gql_owner}Discount"
        routes[f"shopify.create_{kind}_{owner}_discount"] = _gql_mutation(
            f"mutation Create{label}($discount: {input_type}) {{"
            f" {root}Create({argument}: $discount) {{"
            f" {payload} {{ {fields} }} {_USER_ERRORS} }} }}",
            f"{root}Create",
            input_var="discount",
            inputs=inputs,
            required=("title", *code_only[:1], "starts_at", *extra_required),
        )
        routes[f"shopify.update_{kind}_{owner}_discount"] = _gql_mutation(
            f"mutation Update{label}($id: ID!, $discount: {input_type}) {{"
            f" {root}Update(id: $id, {argument}: $discount) {{"
            f" {payload} {{ {fields} }} {_USER_ERRORS} }} }}",
            f"{root}Update",
            gids=(("discount_id", node, "id"),),
            input_var="discount",
            inputs=inputs,
        )
    return routes


def _discount_state_routes() -> dict:
    routes = {}
    for owner, (gql_owner, node, payload, fields) in _DISCOUNT_OWNERS.items():
        for action in ("activate", "deactivate"):
            routes[f"shopify.{action}_{owner}_discount"] = _gql_mutation(
                f"mutation {action.title()}{gql_owner}Discount($id: ID!) {{"
                f" discount{gql_owner}{action.title()}(id: $id) {{"
                f" {payload} {{ {fields} }} {_USER_ERRORS} }} }}",
                f"discount{gql_owner}{action.title()}",
                gids=(("discount_id", node, "id"),),
            )
        routes[f"shopify.delete_{owner}_discount"] = _gql_mutation(
            f"mutation Delete{gql_owner}Discount($id: ID!) {{"
            f" discount{gql_owner}Delete(id: $id) {{"
            f" deleted{gql_owner}DiscountId {_USER_ERRORS} }} }}",
            f"discount{gql_owner}Delete",
            gids=(("discount_id", node, "id"),),
        )
    for action in ("activate", "deactivate", "delete"):
        routes[f"shopify.bulk_{action}_code_discounts"] = _gql_mutation(
            f"mutation Bulk{action.title()}CodeDiscounts($ids: [ID!]) {{"
            f" discountCodeBulk{action.title()}(ids: $ids) {{"
            f" {_JOB} {_USER_ERRORS} }} }}",
            f"discountCodeBulk{action.title()}",
            gids=(("discount_ids", "DiscountCodeNode", "ids"),),
        )
    routes["shopify.bulk_delete_automatic_discounts"] = _gql_mutation(
        "mutation BulkDeleteAutomaticDiscounts($ids: [ID!]) {"
        f" discountAutomaticBulkDelete(ids: $ids) {{ {_JOB} {_USER_ERRORS} }} }}",
        "discountAutomaticBulkDelete",
        gids=(("discount_ids", "DiscountAutomaticNode", "ids"),),
    )
    return routes


GQL_ROUTES.update(
    {
        "shopify.list_discounts": _gql_connection(
            "query ListDiscounts($first: Int!, $after: String, $query: String,"
            " $sortKey: DiscountSortKeys, $reverse: Boolean) {"
            " discountNodes(first: $first, after: $after, query: $query,"
            " sortKey: $sortKey, reverse: $reverse) {"
            f" nodes {{ {_DISCOUNT_LIST_FIELDS} }} {_PAGE_INFO} }} }}",
            "discountNodes",
            "discounts",
            "query",
            "sort_key",
            "reverse",
        ),
        "shopify.get_discount": _gql_node(
            "query GetDiscount($id: ID!) {"
            f" discountNode(id: $id) {{ {_DISCOUNT_NODE_FIELDS} }} }}",
            "discountNode",
            "discount",
            gids=(("discount_id", None, "id"),),
        ),
        "shopify.count_discounts": _gql_query(
            "query CountDiscounts($query: String) {"
            " discountNodesCount(query: $query) { count precision } }",
            "discountNodesCount",
            "discounts_count",
            ("query",),
        ),
        "shopify.get_code_discount_by_code": _gql_node(
            "query GetCodeDiscountByCode($code: String!) {"
            f" codeDiscountNodeByCode(code: $code) {{ {_CODE_DISCOUNT_FIELDS} }} }}",
            "codeDiscountNodeByCode",
            "code_discount",
            ("code",),
        ),
        **_discount_routes(),
        **_discount_state_routes(),
        "shopify.add_discount_redeem_codes": _gql_mutation(
            "mutation AddDiscountRedeemCodes($discountId: ID!,"
            " $codes: [DiscountRedeemCodeInput!]!) {"
            " discountRedeemCodeBulkAdd(discountId: $discountId, codes: $codes) {"
            f" bulkCreation {{ {_BULK_CREATION_FIELDS} }} {_USER_ERRORS} }} }}",
            "discountRedeemCodeBulkAdd",
            args=("codes",),
            gids=(("discount_id", "DiscountCodeNode", "discountId"),),
            required=("codes",),
        ),
        "shopify.get_discount_redeem_code_bulk_creation": _gql_node(
            "query GetDiscountRedeemCodeBulkCreation($id: ID!) {"
            f" discountRedeemCodeBulkCreation(id: $id) {{ {_BULK_CREATION_FIELDS}"
            " codes(first: 250) { nodes { code errors { field message }"
            " discountRedeemCode { id } } } } }",
            "discountRedeemCodeBulkCreation",
            "bulk_creation",
            gids=(("bulk_creation_id", "DiscountRedeemCodeBulkCreation", "id"),),
        ),
        "shopify.bulk_delete_discount_redeem_codes": _gql_mutation(
            "mutation BulkDeleteDiscountRedeemCodes($discountId: ID!, $ids: [ID!]) {"
            " discountCodeRedeemCodeBulkDelete(discountId: $discountId, ids: $ids) {"
            f" {_JOB} {_USER_ERRORS} }} }}",
            "discountCodeRedeemCodeBulkDelete",
            gids=(
                ("discount_id", "DiscountCodeNode", "discountId"),
                ("redeem_code_ids", "DiscountRedeemCode", "ids"),
            ),
        ),
    }
)


_MARKET_FIELDS = (
    "id name handle status type webPresences(first: 5) { nodes { id subfolderSuffix } }"
)
_WEB_PRESENCE_FIELDS = (
    "id subfolderSuffix domain { id host } defaultLocale { locale }"
    " alternateLocales { locale } rootUrls { locale url }"
)
_MARKET_INPUTS = (
    "name",
    "handle",
    "status",
    "conditions",
    "currency_settings",
    "price_inclusions",
)

GQL_ROUTES.update(
    {
        "shopify.list_markets": _gql_connection(
            "query ListMarkets($first: Int!, $after: String, $type: MarketType,"
            " $query: String, $sortKey: MarketsSortKeys, $reverse: Boolean) {"
            " markets(first: $first, after: $after, type: $type, query: $query,"
            " sortKey: $sortKey, reverse: $reverse) {"
            f" nodes {{ {_MARKET_FIELDS} }} {_PAGE_INFO} }} }}",
            "markets",
            "markets",
            "type",
            "query",
            "sort_key",
            "reverse",
        ),
        "shopify.get_market": _gql_node(
            f"query GetMarket($id: ID!) {{ market(id: $id) {{ {_MARKET_FIELDS} }} }}",
            "market",
            "market",
            gids=(("market_id", "Market", "id"),),
        ),
        "shopify.create_market": _gql_mutation(
            "mutation CreateMarket($input: MarketCreateInput!) {"
            f" marketCreate(input: $input) {{ market {{ {_MARKET_FIELDS} }}"
            f" {_USER_ERRORS} }} }}",
            "marketCreate",
            input_var="input",
            inputs=(*_MARKET_INPUTS, "catalogs", "web_presences"),
            required=("name",),
        ),
        "shopify.update_market": _gql_mutation(
            "mutation UpdateMarket($id: ID!, $input: MarketUpdateInput!) {"
            f" marketUpdate(id: $id, input: $input) {{ market {{ {_MARKET_FIELDS} }}"
            f" {_USER_ERRORS} }} }}",
            "marketUpdate",
            gids=(("market_id", "Market", "id"),),
            input_var="input",
            inputs=(
                *_MARKET_INPUTS,
                "catalogs_to_add",
                "catalogs_to_delete",
                "web_presences_to_add",
                "web_presences_to_delete",
                "remove_currency_settings",
                "remove_price_inclusions",
            ),
        ),
        "shopify.delete_market": _gql_mutation(
            "mutation DeleteMarket($id: ID!) {"
            f" marketDelete(id: $id) {{ deletedId {_USER_ERRORS} }} }}",
            "marketDelete",
            gids=(("market_id", "Market", "id"),),
        ),
        "shopify.list_web_presences": _gql_connection(
            "query ListWebPresences($first: Int!, $after: String) {"
            " webPresences(first: $first, after: $after) {"
            f" nodes {{ {_WEB_PRESENCE_FIELDS} }} {_PAGE_INFO} }} }}",
            "webPresences",
            "web_presences",
        ),
        "shopify.create_web_presence": _gql_mutation(
            "mutation CreateWebPresence($domainId: ID, $defaultLocale: String!,"
            " $alternateLocales: [String!], $subfolderSuffix: String) {"
            " webPresenceCreate(input: {domainId: $domainId,"
            " defaultLocale: $defaultLocale, alternateLocales: $alternateLocales,"
            " subfolderSuffix: $subfolderSuffix}) {"
            f" webPresence {{ {_WEB_PRESENCE_FIELDS} }} {_USER_ERRORS} }} }}",
            "webPresenceCreate",
            args=("default_locale", "alternate_locales", "subfolder_suffix"),
            required=("default_locale",),
            optional_gids=(("domain_id", "Domain", "domainId"),),
        ),
        "shopify.update_web_presence": _gql_mutation(
            "mutation UpdateWebPresence($id: ID!, $input: WebPresenceUpdateInput!) {"
            " webPresenceUpdate(id: $id, input: $input) {"
            f" webPresence {{ {_WEB_PRESENCE_FIELDS} }} {_USER_ERRORS} }} }}",
            "webPresenceUpdate",
            gids=(("web_presence_id", "MarketWebPresence", "id"),),
            input_var="input",
            inputs=("default_locale", "alternate_locales", "subfolder_suffix"),
        ),
        "shopify.delete_web_presence": _gql_mutation(
            "mutation DeleteWebPresence($id: ID!) {"
            f" webPresenceDelete(id: $id) {{ deletedId {_USER_ERRORS} }} }}",
            "webPresenceDelete",
            gids=(("web_presence_id", "MarketWebPresence", "id"),),
        ),
        "shopify.list_market_localizable_resources": _Gql(
            "connection",
            "query ListMarketLocalizableResources("
            "$resourceType: MarketLocalizableResourceType!, $first: Int!,"
            " $after: String) {"
            " marketLocalizableResources(resourceType: $resourceType,"
            " first: $first, after: $after) { nodes { resourceId"
            f" marketLocalizableContent {{ key value digest }} }} {_PAGE_INFO} }} }}",
            "marketLocalizableResources",
            "market_localizable_resources",
            ("resource_type",),
            required=("resource_type",),
        ),
        "shopify.get_market_localizable_resource": _gql_node(
            "query GetMarketLocalizableResource($resourceId: ID!, $marketId: ID!) {"
            " marketLocalizableResource(resourceId: $resourceId) { resourceId"
            " marketLocalizableContent { key value digest }"
            " marketLocalizations(marketId: $marketId) {"
            " key value outdated updatedAt market { id name } } } }",
            "marketLocalizableResource",
            "market_localizable_resource",
            gids=(
                ("resource_id", None, "resourceId"),
                ("market_id", "Market", "marketId"),
            ),
        ),
        "shopify.register_market_localizations": _gql_mutation(
            "mutation RegisterMarketLocalizations($resourceId: ID!,"
            " $marketLocalizations: [MarketLocalizationRegisterInput!]!) {"
            " marketLocalizationsRegister(resourceId: $resourceId,"
            " marketLocalizations: $marketLocalizations) {"
            f" marketLocalizations {{ key value market {{ id }} }} {_USER_ERRORS} }} }}",
            "marketLocalizationsRegister",
            args=("market_localizations",),
            gids=(("resource_id", None, "resourceId"),),
            required=("market_localizations",),
        ),
        "shopify.remove_market_localizations": _gql_mutation(
            "mutation RemoveMarketLocalizations($resourceId: ID!,"
            " $marketLocalizationKeys: [String!]!, $marketIds: [ID!]!) {"
            " marketLocalizationsRemove(resourceId: $resourceId,"
            " marketLocalizationKeys: $marketLocalizationKeys,"
            " marketIds: $marketIds) {"
            f" marketLocalizations {{ key market {{ id }} }} {_USER_ERRORS} }} }}",
            "marketLocalizationsRemove",
            args=("market_localization_keys",),
            gids=(
                ("resource_id", None, "resourceId"),
                ("market_ids", "Market", "marketIds"),
            ),
            required=("market_localization_keys",),
        ),
    }
)


_SEGMENT_FIELDS = "id name query creationDate lastEditDate"
_SEGMENT_MEMBER_FIELDS = (
    "id displayName firstName lastName numberOfOrders"
    " defaultEmailAddress { emailAddress } amountSpent { amount currencyCode }"
)

GQL_ROUTES.update(
    {
        "shopify.list_segments": _gql_connection(
            "query ListSegments($first: Int!, $after: String, $query: String,"
            " $sortKey: SegmentSortKeys, $reverse: Boolean) {"
            " segments(first: $first, after: $after, query: $query,"
            " sortKey: $sortKey, reverse: $reverse) {"
            f" nodes {{ {_SEGMENT_FIELDS} }} {_PAGE_INFO} }} }}",
            "segments",
            "segments",
            "query",
            "sort_key",
            "reverse",
        ),
        "shopify.get_segment": _gql_node(
            f"query GetSegment($id: ID!) {{ segment(id: $id) {{ {_SEGMENT_FIELDS} }} }}",
            "segment",
            "segment",
            gids=(("segment_id", "Segment", "id"),),
        ),
        "shopify.count_segments": _gql_query(
            "query CountSegments { segmentsCount { count precision } }",
            "segmentsCount",
            "segments_count",
        ),
        "shopify.create_segment": _gql_mutation(
            "mutation CreateSegment($name: String!, $query: String!) {"
            f" segmentCreate(name: $name, query: $query) {{"
            f" segment {{ {_SEGMENT_FIELDS} }} {_USER_ERRORS} }} }}",
            "segmentCreate",
            args=("name", "query"),
            required=("name", "query"),
        ),
        "shopify.update_segment": _gql_mutation(
            "mutation UpdateSegment($id: ID!, $name: String, $query: String) {"
            " segmentUpdate(id: $id, name: $name, query: $query) {"
            f" segment {{ {_SEGMENT_FIELDS} }} {_USER_ERRORS} }} }}",
            "segmentUpdate",
            args=("name", "query"),
            gids=(("segment_id", "Segment", "id"),),
        ),
        "shopify.delete_segment": _gql_mutation(
            "mutation DeleteSegment($id: ID!) {"
            f" segmentDelete(id: $id) {{ deletedSegmentId {_USER_ERRORS} }} }}",
            "segmentDelete",
            gids=(("segment_id", "Segment", "id"),),
        ),
        "shopify.list_segment_members": _Gql(
            "connection",
            "query ListSegmentMembers($segmentId: ID!, $first: Int!, $after: String,"
            " $sortKey: String, $reverse: Boolean) {"
            " customerSegmentMembers(segmentId: $segmentId, first: $first,"
            " after: $after, sortKey: $sortKey, reverse: $reverse) { totalCount"
            f" edges {{ node {{ {_SEGMENT_MEMBER_FIELDS} }} }} {_PAGE_INFO} }} }}",
            "customerSegmentMembers",
            "members",
            ("sort_key", "reverse"),
            (("segment_id", "Segment", "segmentId"),),
        ),
        "shopify.list_segment_filters": _gql_connection(
            "query ListSegmentFilters($first: Int!, $after: String) {"
            " segmentFilters(first: $first, after: $after) {"
            f" nodes {{ __typename localizedName queryName multiValue }} {_PAGE_INFO} }} }}",
            "segmentFilters",
            "segment_filters",
        ),
        "shopify.get_customer_segment_membership": _Gql(
            "query",
            "query GetCustomerSegmentMembership($segmentIds: [ID!]!, $customerId: ID!) {"
            " customerSegmentMembership(segmentIds: $segmentIds,"
            " customerId: $customerId) { memberships { segmentId isMember } } }",
            "customerSegmentMembership",
            "segment_membership",
            gids=(
                ("segment_ids", "Segment", "segmentIds"),
                ("customer_id", "Customer", "customerId"),
            ),
        ),
    }
)
_RETURN_SUMMARY = "id name status totalQuantity createdAt closedAt requestApprovedAt"
_RETURN_FIELDS = (
    f"{_RETURN_SUMMARY} order {{ id name }}"
    " returnLineItems(first: 50) { nodes { id quantity returnReasonNote"
    " processedQuantity ... on ReturnLineItem { fulfillmentLineItem { id } } } }"
    " reverseFulfillmentOrders(first: 10) { nodes { id status"
    " lineItems(first: 50) { nodes { id totalQuantity } } } }"
)
_RETURN_LINE_ITEMS = "$returnLineItems: [ReturnLineItemInput!]!"

GQL_ROUTES.update(
    {
        "shopify.list_returnable_fulfillments": _Gql(
            "connection",
            "query ListReturnableFulfillments($orderId: ID!, $first: Int!,"
            " $after: String) {"
            " returnableFulfillments(orderId: $orderId, first: $first, after: $after) {"
            " nodes { id fulfillment { id } returnableFulfillmentLineItems(first: 25) {"
            " nodes { quantity fulfillmentLineItem { id quantity"
            f" lineItem {{ id title sku }} }} }} }} }} {_PAGE_INFO} }} }}",
            "returnableFulfillments",
            "returnable_fulfillments",
            gids=(("order_id", "Order", "orderId"),),
        ),
        "shopify.list_order_returns": _gql_node(
            "query ListOrderReturns($id: ID!) { order(id: $id) { id name"
            f" returns(first: 50) {{ nodes {{ {_RETURN_SUMMARY} }} }} }} }}",
            "order",
            "order",
            gids=(("order_id", "Order", "id"),),
        ),
        "shopify.get_return": _gql_node(
            f"query GetReturn($id: ID!) {{ return(id: $id) {{ {_RETURN_FIELDS} }} }}",
            "return",
            "return",
            gids=(("return_id", "Return", "id"),),
        ),
        "shopify.calculate_return": _Gql(
            "query",
            "query CalculateReturn($orderId: ID!,"
            " $returnLineItems: [CalculateReturnLineItemInput!],"
            " $exchangeLineItems: [CalculateExchangeLineItemInput!],"
            " $returnShippingFee: ReturnShippingFeeInput) {"
            " returnCalculate(input: {orderId: $orderId,"
            " returnLineItems: $returnLineItems,"
            " exchangeLineItems: $exchangeLineItems,"
            " returnShippingFee: $returnShippingFee}) { id"
            " returnLineItems { id quantity fulfillmentLineItem { id }"
            f" subtotalSet {{ {_MONEY} }} totalTaxSet {{ {_MONEY} }} }}"
            " exchangeLineItems { id quantity variant { id } }"
            f" returnShippingFee {{ amountSet {{ {_MONEY} }} }} }} }}",
            "returnCalculate",
            "calculated_return",
            ("return_line_items", "exchange_line_items", "return_shipping_fee"),
            (("order_id", "Order", "orderId"),),
        ),
        "shopify.create_return": _gql_mutation(
            f"mutation CreateReturn($orderId: ID!, {_RETURN_LINE_ITEMS},"
            " $exchangeLineItems: [ExchangeLineItemInput!],"
            " $returnShippingFee: ReturnShippingFeeInput, $requestedAt: DateTime) {"
            " returnCreate(returnInput: {orderId: $orderId,"
            " returnLineItems: $returnLineItems, exchangeLineItems: $exchangeLineItems,"
            " returnShippingFee: $returnShippingFee, requestedAt: $requestedAt}) {"
            f" return {{ {_RETURN_FIELDS} }} {_USER_ERRORS} }} }}",
            "returnCreate",
            args=(
                "return_line_items",
                "exchange_line_items",
                "return_shipping_fee",
                "requested_at",
            ),
            gids=(("order_id", "Order", "orderId"),),
            required=("return_line_items",),
        ),
        "shopify.request_return": _gql_mutation(
            "mutation RequestReturn($orderId: ID!,"
            " $returnLineItems: [ReturnRequestLineItemInput!]!,"
            " $returnShippingFee: ReturnShippingFeeInput) {"
            " returnRequest(input: {orderId: $orderId,"
            " returnLineItems: $returnLineItems,"
            " returnShippingFee: $returnShippingFee}) {"
            f" return {{ {_RETURN_FIELDS} }} {_USER_ERRORS} }} }}",
            "returnRequest",
            args=("return_line_items", "return_shipping_fee"),
            gids=(("order_id", "Order", "orderId"),),
            required=("return_line_items",),
        ),
        "shopify.approve_return_request": _gql_mutation(
            "mutation ApproveReturnRequest($id: ID!, $notifyCustomer: Boolean) {"
            " returnApproveRequest(input: {id: $id, notifyCustomer: $notifyCustomer}) {"
            f" return {{ {_RETURN_FIELDS} }} {_USER_ERRORS} }} }}",
            "returnApproveRequest",
            args=("notify_customer",),
            gids=(("return_id", "Return", "id"),),
        ),
        "shopify.decline_return_request": _gql_mutation(
            "mutation DeclineReturnRequest($id: ID!,"
            " $declineReason: ReturnDeclineReason!, $declineNote: String,"
            " $notifyCustomer: Boolean) {"
            " returnDeclineRequest(input: {id: $id, declineReason: $declineReason,"
            " declineNote: $declineNote, notifyCustomer: $notifyCustomer}) {"
            f" return {{ {_RETURN_FIELDS} }} {_USER_ERRORS} }} }}",
            "returnDeclineRequest",
            args=("decline_reason", "decline_note", "notify_customer"),
            gids=(("return_id", "Return", "id"),),
            required=("decline_reason",),
        ),
        **{
            f"shopify.{action}_return": _gql_mutation(
                f"mutation {action.title()}Return($id: ID!) {{"
                f" return{action.title()}(id: $id) {{"
                f" return {{ {_RETURN_FIELDS} }} {_USER_ERRORS} }} }}",
                f"return{action.title()}",
                gids=(("return_id", "Return", "id"),),
            )
            for action in ("cancel", "close", "reopen")
        },
        "shopify.process_return": _gql_mutation(
            "mutation ProcessReturn($returnId: ID!,"
            " $returnLineItems: [ReturnProcessReturnLineItemInput!],"
            " $exchangeLineItems: [ReturnProcessExchangeLineItemInput!],"
            " $refundDuties: [RefundDutyInput!], $refundShipping: RefundShippingInput,"
            " $financialTransfer: ReturnProcessFinancialTransferInput,"
            " $note: String, $notifyCustomer: Boolean) {"
            " returnProcess(input: {returnId: $returnId,"
            " returnLineItems: $returnLineItems, exchangeLineItems: $exchangeLineItems,"
            " refundDuties: $refundDuties, refundShipping: $refundShipping,"
            " financialTransfer: $financialTransfer, note: $note,"
            " notifyCustomer: $notifyCustomer}) {"
            f" return {{ {_RETURN_FIELDS} }} {_USER_ERRORS} }} }}",
            "returnProcess",
            args=(
                "return_line_items",
                "exchange_line_items",
                "refund_duties",
                "refund_shipping",
                "financial_transfer",
                "note",
                "notify_customer",
            ),
            gids=(("return_id", "Return", "returnId"),),
        ),
        "shopify.create_reverse_delivery": _gql_mutation(
            "mutation CreateReverseDelivery($reverseFulfillmentOrderId: ID!,"
            " $lineItems: [ReverseDeliveryLineItemInput!]!,"
            " $tracking: ReverseDeliveryTrackingInput,"
            " $label: ReverseDeliveryLabelInput, $notifyCustomer: Boolean) {"
            " reverseDeliveryCreateWithShipping("
            "reverseFulfillmentOrderId: $reverseFulfillmentOrderId,"
            " reverseDeliveryLineItems: $lineItems, trackingInput: $tracking,"
            " labelInput: $label, notifyCustomer: $notifyCustomer) {"
            " reverseDelivery { id reverseDeliveryLineItems(first: 50) {"
            f" nodes {{ id quantity }} }} }} {_USER_ERRORS} }} }}",
            "reverseDeliveryCreateWithShipping",
            args=("line_items", "tracking", "label", "notify_customer"),
            gids=(
                (
                    "reverse_fulfillment_order_id",
                    "ReverseFulfillmentOrder",
                    "reverseFulfillmentOrderId",
                ),
            ),
            required=("line_items",),
        ),
        "shopify.dispose_reverse_fulfillment_order_items": _gql_mutation(
            "mutation DisposeReverseFulfillmentOrderItems("
            "$dispositions: [ReverseFulfillmentOrderDisposeInput!]!) {"
            " reverseFulfillmentOrderDispose(dispositionInputs: $dispositions) {"
            " reverseFulfillmentOrderLineItems { id totalQuantity"
            f" dispositions {{ type quantity location {{ id }} }} }} {_USER_ERRORS} }} }}",
            "reverseFulfillmentOrderDispose",
            args=("dispositions",),
            required=("dispositions",),
        ),
    }
)


_CALCULATED_ORDER_FIELDS = (
    f"id subtotalLineItemsQuantity totalPriceSet {{ {_MONEY} }}"
    f" totalOutstandingSet {{ {_MONEY} }}"
    " lineItems(first: 100) { nodes { id title sku quantity editableQuantity"
    " restockable variant { id } } }"
    " addedLineItems(first: 50) { nodes { id title quantity } }"
    f" shippingLines {{ id title stagedStatus price {{ {_MONEY} }} }}"
)
_ORDER_EDIT_PAYLOAD = (
    f"calculatedOrder {{ {_CALCULATED_ORDER_FIELDS} }} orderEditSession {{ id }}"
)
_CALCULATED_ORDER = ("calculated_order_id", "CalculatedOrder", "id")


def _order_edit(name, root, signature, call, args=(), gids=(), **extra):
    return _gql_mutation(
        f"mutation {name}($id: ID!{signature}) {{ {root}(id: $id{call}) {{"
        f" {_ORDER_EDIT_PAYLOAD} {_USER_ERRORS} }} }}",
        root,
        args=args,
        gids=(_CALCULATED_ORDER, *gids),
        **extra,
    )


GQL_ROUTES.update(
    {
        "shopify.begin_order_edit": _gql_mutation(
            "mutation BeginOrderEdit($id: ID!) { orderEditBegin(id: $id) {"
            f" {_ORDER_EDIT_PAYLOAD} {_USER_ERRORS} }} }}",
            "orderEditBegin",
            gids=(("order_id", "Order", "id"),),
        ),
        "shopify.add_order_edit_variant": _order_edit(
            "AddOrderEditVariant",
            "orderEditAddVariant",
            ", $variantId: ID!, $quantity: Int!, $locationId: ID,"
            " $allowDuplicates: Boolean",
            ", variantId: $variantId, quantity: $quantity, locationId: $locationId,"
            " allowDuplicates: $allowDuplicates",
            args=("quantity", "allow_duplicates"),
            gids=(("variant_id", "ProductVariant", "variantId"),),
            optional_gids=(("location_id", "Location", "locationId"),),
            required=("quantity",),
        ),
        "shopify.add_order_edit_custom_item": _order_edit(
            "AddOrderEditCustomItem",
            "orderEditAddCustomItem",
            ", $title: String!, $price: MoneyInput!, $quantity: Int!,"
            " $locationId: ID, $taxable: Boolean, $requiresShipping: Boolean",
            ", title: $title, price: $price, quantity: $quantity,"
            " locationId: $locationId, taxable: $taxable,"
            " requiresShipping: $requiresShipping",
            args=("title", "price", "quantity", "taxable", "requires_shipping"),
            optional_gids=(("location_id", "Location", "locationId"),),
            required=("title", "price", "quantity"),
        ),
        "shopify.set_order_edit_quantity": _order_edit(
            "SetOrderEditQuantity",
            "orderEditSetQuantity",
            ", $lineItemId: ID!, $quantity: Int!, $restock: Boolean",
            ", lineItemId: $lineItemId, quantity: $quantity, restock: $restock",
            args=("quantity", "restock"),
            gids=(("line_item_id", "CalculatedLineItem", "lineItemId"),),
            required=("quantity",),
        ),
        "shopify.add_order_edit_line_item_discount": _order_edit(
            "AddOrderEditLineItemDiscount",
            "orderEditAddLineItemDiscount",
            ", $lineItemId: ID!, $discount: OrderEditAppliedDiscountInput!",
            ", lineItemId: $lineItemId, discount: $discount",
            args=("discount",),
            gids=(("line_item_id", "CalculatedLineItem", "lineItemId"),),
            required=("discount",),
        ),
        "shopify.update_order_edit_discount": _order_edit(
            "UpdateOrderEditDiscount",
            "orderEditUpdateDiscount",
            ", $discountApplicationId: ID!, $discount: OrderEditAppliedDiscountInput!",
            ", discountApplicationId: $discountApplicationId, discount: $discount",
            args=("discount",),
            gids=(("discount_application_id", None, "discountApplicationId"),),
            required=("discount",),
        ),
        "shopify.remove_order_edit_discount": _order_edit(
            "RemoveOrderEditDiscount",
            "orderEditRemoveDiscount",
            ", $discountApplicationId: ID!",
            ", discountApplicationId: $discountApplicationId",
            gids=(("discount_application_id", None, "discountApplicationId"),),
        ),
        "shopify.add_order_edit_shipping_line": _order_edit(
            "AddOrderEditShippingLine",
            "orderEditAddShippingLine",
            ", $shippingLine: OrderEditAddShippingLineInput!",
            ", shippingLine: $shippingLine",
            args=("shipping_line",),
            required=("shipping_line",),
        ),
        "shopify.update_order_edit_shipping_line": _order_edit(
            "UpdateOrderEditShippingLine",
            "orderEditUpdateShippingLine",
            ", $shippingLineId: ID!, $shippingLine: OrderEditUpdateShippingLineInput!",
            ", shippingLineId: $shippingLineId, shippingLine: $shippingLine",
            args=("shipping_line",),
            gids=(("shipping_line_id", "CalculatedShippingLine", "shippingLineId"),),
            required=("shipping_line",),
        ),
        "shopify.remove_order_edit_shipping_line": _order_edit(
            "RemoveOrderEditShippingLine",
            "orderEditRemoveShippingLine",
            ", $shippingLineId: ID!",
            ", shippingLineId: $shippingLineId",
            gids=(("shipping_line_id", "CalculatedShippingLine", "shippingLineId"),),
        ),
        "shopify.commit_order_edit": _gql_mutation(
            "mutation CommitOrderEdit($id: ID!, $notifyCustomer: Boolean,"
            " $staffNote: String) {"
            " orderEditCommit(id: $id, notifyCustomer: $notifyCustomer,"
            " staffNote: $staffNote) {"
            f" order {{ id name }} successMessages {_USER_ERRORS} }} }}",
            "orderEditCommit",
            args=("notify_customer", "staff_note"),
            gids=(_CALCULATED_ORDER,),
        ),
    }
)


_SELLING_PLAN_GROUP_SUMMARY = (
    "id name merchantCode description options position summary createdAt"
    " productsCount { count } productVariantsCount { count }"
)
_SELLING_PLANS = "nodes { id name description options category }"
_SELLING_PLAN_GROUP_FIELDS = (
    f"{_SELLING_PLAN_GROUP_SUMMARY} sellingPlans(first: 20) {{ {_SELLING_PLANS} }}"
)
_SELLING_PLAN_GROUP_LIST_FIELDS = (
    f"{_SELLING_PLAN_GROUP_SUMMARY} sellingPlans(first: 5) {{ {_SELLING_PLANS} }}"
)
_SELLING_PLAN_GROUP_INPUTS = (
    "name",
    "merchant_code",
    "description",
    "options",
    "position",
    "selling_plans_to_create",
)
_SELLING_PLAN_GROUP = ("selling_plan_group_id", "SellingPlanGroup", "id")


def _selling_plan_members(name, root, variable, param, resource, returned):
    return _gql_mutation(
        f"mutation {name}($id: ID!, ${variable}: [ID!]!) {{"
        f" {root}(id: $id, {variable}: ${variable}) {{ {returned} {_USER_ERRORS} }} }}",
        root,
        gids=(_SELLING_PLAN_GROUP, (param, resource, variable)),
    )


_SPG_RETURNED = f"sellingPlanGroup {{ {_SELLING_PLAN_GROUP_FIELDS} }}"

GQL_ROUTES.update(
    {
        "shopify.list_selling_plan_groups": _gql_connection(
            "query ListSellingPlanGroups($first: Int!, $after: String,"
            " $query: String, $sortKey: SellingPlanGroupSortKeys, $reverse: Boolean) {"
            " sellingPlanGroups(first: $first, after: $after, query: $query,"
            " sortKey: $sortKey, reverse: $reverse) {"
            f" nodes {{ {_SELLING_PLAN_GROUP_LIST_FIELDS} }} {_PAGE_INFO} }} }}",
            "sellingPlanGroups",
            "selling_plan_groups",
            "query",
            "sort_key",
            "reverse",
        ),
        "shopify.get_selling_plan_group": _gql_node(
            "query GetSellingPlanGroup($id: ID!) {"
            f" sellingPlanGroup(id: $id) {{ {_SELLING_PLAN_GROUP_FIELDS} }} }}",
            "sellingPlanGroup",
            "selling_plan_group",
            gids=(_SELLING_PLAN_GROUP,),
        ),
        "shopify.create_selling_plan_group": _gql_mutation(
            "mutation CreateSellingPlanGroup($input: SellingPlanGroupInput!,"
            " $resources: SellingPlanGroupResourceInput) {"
            " sellingPlanGroupCreate(input: $input, resources: $resources) {"
            f" {_SPG_RETURNED} {_USER_ERRORS} }} }}",
            "sellingPlanGroupCreate",
            args=("resources",),
            input_var="input",
            inputs=_SELLING_PLAN_GROUP_INPUTS,
            required=("name", "options", "selling_plans_to_create"),
        ),
        "shopify.update_selling_plan_group": _gql_mutation(
            "mutation UpdateSellingPlanGroup($id: ID!, $input: SellingPlanGroupInput!) {"
            " sellingPlanGroupUpdate(id: $id, input: $input) {"
            f" deletedSellingPlanIds {_SPG_RETURNED} {_USER_ERRORS} }} }}",
            "sellingPlanGroupUpdate",
            gids=(_SELLING_PLAN_GROUP,),
            input_var="input",
            inputs=(
                *_SELLING_PLAN_GROUP_INPUTS,
                "selling_plans_to_update",
                "selling_plans_to_delete",
            ),
        ),
        "shopify.delete_selling_plan_group": _gql_mutation(
            "mutation DeleteSellingPlanGroup($id: ID!) {"
            " sellingPlanGroupDelete(id: $id) {"
            f" deletedSellingPlanGroupId {_USER_ERRORS} }} }}",
            "sellingPlanGroupDelete",
            gids=(_SELLING_PLAN_GROUP,),
        ),
        "shopify.add_selling_plan_group_products": _selling_plan_members(
            "AddSellingPlanGroupProducts",
            "sellingPlanGroupAddProducts",
            "productIds",
            "product_ids",
            "Product",
            _SPG_RETURNED,
        ),
        "shopify.remove_selling_plan_group_products": _selling_plan_members(
            "RemoveSellingPlanGroupProducts",
            "sellingPlanGroupRemoveProducts",
            "productIds",
            "product_ids",
            "Product",
            "removedProductIds",
        ),
        "shopify.add_selling_plan_group_variants": _selling_plan_members(
            "AddSellingPlanGroupVariants",
            "sellingPlanGroupAddProductVariants",
            "productVariantIds",
            "variant_ids",
            "ProductVariant",
            _SPG_RETURNED,
        ),
        "shopify.remove_selling_plan_group_variants": _selling_plan_members(
            "RemoveSellingPlanGroupVariants",
            "sellingPlanGroupRemoveProductVariants",
            "productVariantIds",
            "variant_ids",
            "ProductVariant",
            "removedProductVariantIds",
        ),
    }
)
_COMPANY_FIELDS = (
    "id name externalId note createdAt updatedAt customerSince"
    " mainContact { id customer { id displayName } }"
    " locationsCount { count } contactsCount { count }"
)
_COMPANY_ADDRESS = "address1 address2 city zoneCode countryCode zip recipient"
_COMPANY_LOCATION_FIELDS = (
    "id name externalId phone locale note currency company { id name }"
    f" billingAddress {{ {_COMPANY_ADDRESS} }} shippingAddress {{ {_COMPANY_ADDRESS} }}"
)
_COMPANY_CONTACT_FIELDS = (
    "id title locale isMainContact company { id name }"
    " customer { id displayName defaultEmailAddress { emailAddress } }"
)
_COMPANY = ("company_id", "Company", "companyId")
_COMPANY_LOCATION = ("company_location_id", "CompanyLocation", "companyLocationId")
_COMPANY_CONTACT = ("company_contact_id", "CompanyContact", "companyContactId")
_COMPANY_LOCATION_INPUTS = (
    "name",
    "phone",
    "locale",
    "external_id",
    "note",
    "buyer_experience_configuration",
)
_COMPANY_CONTACT_INPUTS = (
    "first_name",
    "last_name",
    "email",
    "title",
    "locale",
    "phone",
)

GQL_ROUTES.update(
    {
        "shopify.list_companies": _gql_connection(
            "query ListCompanies($first: Int!, $after: String, $query: String,"
            " $sortKey: CompanySortKeys, $reverse: Boolean) {"
            " companies(first: $first, after: $after, query: $query,"
            " sortKey: $sortKey, reverse: $reverse) {"
            f" nodes {{ {_COMPANY_FIELDS} }} {_PAGE_INFO} }} }}",
            "companies",
            "companies",
            "query",
            "sort_key",
            "reverse",
        ),
        "shopify.get_company": _gql_node(
            f"query GetCompany($id: ID!) {{ company(id: $id) {{ {_COMPANY_FIELDS}"
            f" locations(first: 50) {{ nodes {{ {_COMPANY_LOCATION_FIELDS} }} }}"
            f" contacts(first: 50) {{ nodes {{ {_COMPANY_CONTACT_FIELDS} }} }}"
            " contactRoles(first: 10) { nodes { id name } } } }",
            "company",
            "company",
            gids=(("company_id", "Company", "id"),),
        ),
        "shopify.count_companies": _gql_query(
            "query CountCompanies { companiesCount { count precision } }",
            "companiesCount",
            "companies_count",
        ),
        "shopify.create_company": _gql_mutation(
            "mutation CreateCompany($input: CompanyCreateInput!) {"
            f" companyCreate(input: $input) {{ company {{ {_COMPANY_FIELDS} }}"
            f" {_USER_ERRORS} }} }}",
            "companyCreate",
            input_var="input",
            inputs=("company", "company_contact", "company_location"),
            required=("company",),
        ),
        "shopify.update_company": _gql_mutation(
            "mutation UpdateCompany($companyId: ID!, $input: CompanyInput!) {"
            " companyUpdate(companyId: $companyId, input: $input) {"
            f" company {{ {_COMPANY_FIELDS} }} {_USER_ERRORS} }} }}",
            "companyUpdate",
            gids=(_COMPANY,),
            input_var="input",
            inputs=("name", "note", "external_id", "customer_since"),
        ),
        "shopify.delete_company": _gql_mutation(
            "mutation DeleteCompany($id: ID!) {"
            f" companyDelete(id: $id) {{ deletedCompanyId {_USER_ERRORS} }} }}",
            "companyDelete",
            gids=(("company_id", "Company", "id"),),
        ),
        "shopify.list_company_locations": _gql_connection(
            "query ListCompanyLocations($first: Int!, $after: String, $query: String,"
            " $sortKey: CompanyLocationSortKeys, $reverse: Boolean) {"
            " companyLocations(first: $first, after: $after, query: $query,"
            " sortKey: $sortKey, reverse: $reverse) {"
            f" nodes {{ {_COMPANY_LOCATION_FIELDS} }} {_PAGE_INFO} }} }}",
            "companyLocations",
            "company_locations",
            "query",
            "sort_key",
            "reverse",
        ),
        "shopify.get_company_location": _gql_node(
            "query GetCompanyLocation($id: ID!) {"
            f" companyLocation(id: $id) {{ {_COMPANY_LOCATION_FIELDS} }} }}",
            "companyLocation",
            "company_location",
            gids=(("company_location_id", "CompanyLocation", "id"),),
        ),
        "shopify.create_company_location": _gql_mutation(
            "mutation CreateCompanyLocation($companyId: ID!,"
            " $input: CompanyLocationInput!) {"
            " companyLocationCreate(companyId: $companyId, input: $input) {"
            f" companyLocation {{ {_COMPANY_LOCATION_FIELDS} }} {_USER_ERRORS} }} }}",
            "companyLocationCreate",
            gids=(_COMPANY,),
            input_var="input",
            inputs=(
                *_COMPANY_LOCATION_INPUTS,
                "billing_address",
                "shipping_address",
                "billing_same_as_shipping",
                "tax_exempt",
                "tax_registration_id",
            ),
        ),
        "shopify.update_company_location": _gql_mutation(
            "mutation UpdateCompanyLocation($companyLocationId: ID!,"
            " $input: CompanyLocationUpdateInput!) {"
            " companyLocationUpdate(companyLocationId: $companyLocationId,"
            f" input: $input) {{ companyLocation {{ {_COMPANY_LOCATION_FIELDS} }}"
            f" {_USER_ERRORS} }} }}",
            "companyLocationUpdate",
            gids=(_COMPANY_LOCATION,),
            input_var="input",
            inputs=_COMPANY_LOCATION_INPUTS,
        ),
        "shopify.delete_company_location": _gql_mutation(
            "mutation DeleteCompanyLocation($companyLocationId: ID!) {"
            " companyLocationDelete(companyLocationId: $companyLocationId) {"
            f" deletedCompanyLocationId {_USER_ERRORS} }} }}",
            "companyLocationDelete",
            gids=(_COMPANY_LOCATION,),
        ),
        "shopify.get_company_contact": _gql_node(
            "query GetCompanyContact($id: ID!) {"
            f" companyContact(id: $id) {{ {_COMPANY_CONTACT_FIELDS}"
            " roleAssignments(first: 50) { nodes { id role { id name }"
            " companyLocation { id name } } } } }",
            "companyContact",
            "company_contact",
            gids=(("company_contact_id", "CompanyContact", "id"),),
        ),
        "shopify.create_company_contact": _gql_mutation(
            "mutation CreateCompanyContact($companyId: ID!,"
            " $input: CompanyContactInput!) {"
            " companyContactCreate(companyId: $companyId, input: $input) {"
            f" companyContact {{ {_COMPANY_CONTACT_FIELDS} }} {_USER_ERRORS} }} }}",
            "companyContactCreate",
            gids=(_COMPANY,),
            input_var="input",
            inputs=_COMPANY_CONTACT_INPUTS,
        ),
        "shopify.update_company_contact": _gql_mutation(
            "mutation UpdateCompanyContact($companyContactId: ID!,"
            " $input: CompanyContactInput!) {"
            " companyContactUpdate(companyContactId: $companyContactId,"
            f" input: $input) {{ companyContact {{ {_COMPANY_CONTACT_FIELDS} }}"
            f" {_USER_ERRORS} }} }}",
            "companyContactUpdate",
            gids=(_COMPANY_CONTACT,),
            input_var="input",
            inputs=_COMPANY_CONTACT_INPUTS,
        ),
        "shopify.delete_company_contact": _gql_mutation(
            "mutation DeleteCompanyContact($companyContactId: ID!) {"
            " companyContactDelete(companyContactId: $companyContactId) {"
            f" deletedCompanyContactId {_USER_ERRORS} }} }}",
            "companyContactDelete",
            gids=(_COMPANY_CONTACT,),
        ),
        "shopify.assign_customer_as_company_contact": _gql_mutation(
            "mutation AssignCustomerAsCompanyContact($companyId: ID!,"
            " $customerId: ID!) {"
            " companyAssignCustomerAsContact(companyId: $companyId,"
            " customerId: $customerId) {"
            f" companyContact {{ {_COMPANY_CONTACT_FIELDS} }} {_USER_ERRORS} }} }}",
            "companyAssignCustomerAsContact",
            gids=(_COMPANY, ("customer_id", "Customer", "customerId")),
        ),
        "shopify.assign_company_main_contact": _gql_mutation(
            "mutation AssignCompanyMainContact($companyId: ID!,"
            " $companyContactId: ID!) {"
            " companyAssignMainContact(companyId: $companyId,"
            " companyContactId: $companyContactId) {"
            f" company {{ {_COMPANY_FIELDS} }} {_USER_ERRORS} }} }}",
            "companyAssignMainContact",
            gids=(_COMPANY, _COMPANY_CONTACT),
        ),
        "shopify.revoke_company_main_contact": _gql_mutation(
            "mutation RevokeCompanyMainContact($companyId: ID!) {"
            " companyRevokeMainContact(companyId: $companyId) {"
            f" company {{ {_COMPANY_FIELDS} }} {_USER_ERRORS} }} }}",
            "companyRevokeMainContact",
            gids=(_COMPANY,),
        ),
        "shopify.assign_company_contact_roles": _gql_mutation(
            "mutation AssignCompanyContactRoles($companyContactId: ID!,"
            " $rolesToAssign: [CompanyContactRoleAssign!]!) {"
            " companyContactAssignRoles(companyContactId: $companyContactId,"
            " rolesToAssign: $rolesToAssign) {"
            " roleAssignments { id role { id name } companyLocation { id name } }"
            f" {_USER_ERRORS} }} }}",
            "companyContactAssignRoles",
            args=("roles_to_assign",),
            gids=(_COMPANY_CONTACT,),
            required=("roles_to_assign",),
        ),
        "shopify.revoke_company_contact_roles": _gql_mutation(
            "mutation RevokeCompanyContactRoles($companyContactId: ID!,"
            " $roleAssignmentIds: [ID!]) {"
            " companyContactRevokeRoles(companyContactId: $companyContactId,"
            " roleAssignmentIds: $roleAssignmentIds) {"
            f" revokedRoleAssignmentIds {_USER_ERRORS} }} }}",
            "companyContactRevokeRoles",
            gids=(
                _COMPANY_CONTACT,
                (
                    "role_assignment_ids",
                    "CompanyContactRoleAssignment",
                    "roleAssignmentIds",
                ),
            ),
        ),
    }
)


_STORE_CREDIT_MONEY = "amount { amount currencyCode }"
_STORE_CREDIT_ACCOUNT_FIELDS = (
    "id balance { amount currencyCode }"
    " owner { ... on Customer { id displayName } ... on CompanyLocation { id name } }"
)
_GIFT_CARD_TRANSACTION = f"id note processedAt {_STORE_CREDIT_MONEY} giftCard {{ id balance {{ amount currencyCode }} }}"

GQL_ROUTES.update(
    {
        "shopify.get_store_credit_account": _gql_node(
            "query GetStoreCreditAccount($id: ID!) {"
            f" storeCreditAccount(id: $id) {{ {_STORE_CREDIT_ACCOUNT_FIELDS}"
            f" transactions(first: 50) {{ nodes {{ {_STORE_CREDIT_MONEY} createdAt"
            " balanceAfterTransaction { amount currencyCode }"
            " ... on StoreCreditAccountCreditTransaction { expiresAt"
            " remainingAmount { amount currencyCode } } } } } }",
            "storeCreditAccount",
            "store_credit_account",
            gids=(("store_credit_account_id", "StoreCreditAccount", "id"),),
        ),
        "shopify.list_customer_store_credit_accounts": _gql_node(
            "query ListCustomerStoreCreditAccounts($id: ID!) {"
            " customer(id: $id) { id storeCreditAccounts(first: 50) {"
            " nodes { id balance { amount currencyCode } } } } }",
            "customer",
            "customer",
            gids=(("customer_id", "Customer", "id"),),
        ),
        "shopify.credit_store_credit_account": _gql_mutation(
            "mutation CreditStoreCreditAccount($id: ID!, $amount: MoneyInput!,"
            " $expiresAt: DateTime, $notify: Boolean) {"
            " storeCreditAccountCredit(id: $id, creditInput: {creditAmount: $amount,"
            " expiresAt: $expiresAt, notify: $notify}) {"
            f" storeCreditAccountTransaction {{ id {_STORE_CREDIT_MONEY} createdAt"
            " expiresAt balanceAfterTransaction { amount currencyCode }"
            f" account {{ id }} }} {_USER_ERRORS} }} }}",
            "storeCreditAccountCredit",
            args=("amount", "expires_at", "notify"),
            gids=(("store_credit_account_id", None, "id"),),
            required=("amount",),
        ),
        "shopify.debit_store_credit_account": _gql_mutation(
            "mutation DebitStoreCreditAccount($id: ID!, $amount: MoneyInput!) {"
            " storeCreditAccountDebit(id: $id, debitInput: {debitAmount: $amount}) {"
            f" storeCreditAccountTransaction {{ id {_STORE_CREDIT_MONEY} createdAt"
            " balanceAfterTransaction { amount currencyCode }"
            f" account {{ id }} }} {_USER_ERRORS} }} }}",
            "storeCreditAccountDebit",
            args=("amount",),
            gids=(("store_credit_account_id", None, "id"),),
            required=("amount",),
        ),
        "shopify.credit_gift_card": _gql_mutation(
            "mutation CreditGiftCard($id: ID!, $amount: MoneyInput!, $note: String,"
            " $processedAt: DateTime) {"
            " giftCardCredit(id: $id, creditInput: {creditAmount: $amount,"
            " note: $note, processedAt: $processedAt}) {"
            f" giftCardCreditTransaction {{ {_GIFT_CARD_TRANSACTION} }}"
            f" {_USER_ERRORS} }} }}",
            "giftCardCredit",
            args=("amount", "note", "processed_at"),
            gids=(("gift_card_id", "GiftCard", "id"),),
            required=("amount",),
        ),
        "shopify.debit_gift_card": _gql_mutation(
            "mutation DebitGiftCard($id: ID!, $amount: MoneyInput!, $note: String,"
            " $processedAt: DateTime) {"
            " giftCardDebit(id: $id, debitInput: {debitAmount: $amount,"
            " note: $note, processedAt: $processedAt}) {"
            f" giftCardDebitTransaction {{ {_GIFT_CARD_TRANSACTION} }}"
            f" {_USER_ERRORS} }} }}",
            "giftCardDebit",
            args=("amount", "note", "processed_at"),
            gids=(("gift_card_id", "GiftCard", "id"),),
            required=("amount",),
        ),
        **{
            f"shopify.send_gift_card_notification_to_{target.lower()}": _gql_mutation(
                f"mutation SendGiftCardNotificationTo{target}($id: ID!) {{"
                f" giftCardSendNotificationTo{target}(id: $id) {{"
                f" giftCard {{ id }} {_USER_ERRORS} }} }}",
                f"giftCardSendNotificationTo{target}",
                gids=(("gift_card_id", "GiftCard", "id"),),
            )
            for target in ("Customer", "Recipient")
        },
    }
)


_ADJUSTMENT_GROUP = (
    "inventoryAdjustmentGroup { id createdAt reason referenceDocumentUri"
    " changes { name delta quantityAfterChange item { id } location { id name } } }"
)
_IDEMPOTENT = "@idempotent(key: $idempotencyKey)"


def _inventory_quantities(name, root, input_type, inputs, required):
    return _gql_mutation(
        f"mutation {name}($input: {input_type}!, $idempotencyKey: String!) {{"
        f" {root}(input: $input) {_IDEMPOTENT} {{"
        f" {_ADJUSTMENT_GROUP} {_USER_ERRORS} }} }}",
        root,
        args=("idempotency_key",),
        input_var="input",
        inputs=inputs,
        required=(*required, "idempotency_key"),
    )


GQL_ROUTES.update(
    {
        "shopify.get_inventory_item_levels": _gql_node(
            "query GetInventoryItemLevels($id: ID!, $names: [String!]!) {"
            " inventoryItem(id: $id) { id sku tracked inventoryLevels(first: 50) {"
            " nodes { id location { id name } quantities(names: $names) {"
            " name quantity updatedAt } } } } }",
            "inventoryItem",
            "inventory_item",
            ("names",),
            (("inventory_item_id", "InventoryItem", "id"),),
        ),
        "shopify.adjust_inventory_quantities": _inventory_quantities(
            "AdjustInventoryQuantities",
            "inventoryAdjustQuantities",
            "InventoryAdjustQuantitiesInput",
            ("reason", "name", "reference_document_uri", "changes"),
            ("reason", "name", "changes"),
        ),
        "shopify.move_inventory_quantities": _inventory_quantities(
            "MoveInventoryQuantities",
            "inventoryMoveQuantities",
            "InventoryMoveQuantitiesInput",
            ("reason", "reference_document_uri", "changes"),
            ("reason", "reference_document_uri", "changes"),
        ),
        "shopify.set_inventory_quantities": _inventory_quantities(
            "SetInventoryQuantities",
            "inventorySetQuantities",
            "InventorySetQuantitiesInput",
            ("reason", "name", "reference_document_uri", "quantities"),
            ("reason", "name", "quantities"),
        ),
    }
)


_LOCATION_SNAPSHOT = "name location { id name }"
_TRANSFER_SUMMARY = (
    "id name status note referenceName tags dateCreated totalQuantity"
    f" receivedQuantity origin {{ {_LOCATION_SNAPSHOT} }}"
    f" destination {{ {_LOCATION_SNAPSHOT} }}"
)
_TRANSFER_FIELDS = (
    f"{_TRANSFER_SUMMARY} lineItems(first: 100) {{ nodes {{ id title totalQuantity"
    " shippableQuantity shippedQuantity inventoryItem { id sku } } }"
    " shipments(first: 20) { nodes { id name status } }"
)
_TRANSFER = ("inventory_transfer_id", "InventoryTransfer", "id")
_TRANSFER_PAYLOAD = f"inventoryTransfer {{ {_TRANSFER_FIELDS} }}"
_TRANSFER_LOCATIONS = (
    ("origin_location_id", "Location", "originLocationId"),
    ("destination_location_id", "Location", "destinationLocationId"),
)


def _transfer_create(name, root):
    return _gql_mutation(
        f"mutation {name}($originLocationId: ID, $destinationLocationId: ID,"
        " $lineItems: [InventoryTransferLineItemInput!]!, $dateCreated: DateTime,"
        " $note: String, $tags: [String!], $referenceName: String,"
        " $idempotencyKey: String!) {"
        f" {root}(input: {{originLocationId: $originLocationId,"
        " destinationLocationId: $destinationLocationId, lineItems: $lineItems,"
        " dateCreated: $dateCreated, note: $note, tags: $tags,"
        f" referenceName: $referenceName}}) {_IDEMPOTENT} {{"
        f" {_TRANSFER_PAYLOAD} {_USER_ERRORS} }} }}",
        root,
        args=(
            "line_items",
            "date_created",
            "note",
            "tags",
            "reference_name",
            "idempotency_key",
        ),
        optional_gids=_TRANSFER_LOCATIONS,
        required=("line_items", "idempotency_key"),
    )


def _transfer_action(name, root, payload=_TRANSFER_PAYLOAD, idempotent=False):
    key = ", $idempotencyKey: String!" if idempotent else ""
    directive = f" {_IDEMPOTENT}" if idempotent else ""
    return _gql_mutation(
        f"mutation {name}($id: ID!{key}) {{ {root}(id: $id){directive} {{"
        f" {payload} {_USER_ERRORS} }} }}",
        root,
        args=("idempotency_key",) if idempotent else (),
        gids=(_TRANSFER,),
        required=("idempotency_key",) if idempotent else (),
    )


GQL_ROUTES.update(
    {
        "shopify.list_inventory_transfers": _gql_connection(
            "query ListInventoryTransfers($first: Int!, $after: String,"
            " $query: String, $sortKey: TransferSortKeys, $reverse: Boolean) {"
            " inventoryTransfers(first: $first, after: $after, query: $query,"
            " sortKey: $sortKey, reverse: $reverse) {"
            f" nodes {{ {_TRANSFER_SUMMARY} }} {_PAGE_INFO} }} }}",
            "inventoryTransfers",
            "inventory_transfers",
            "query",
            "sort_key",
            "reverse",
        ),
        "shopify.get_inventory_transfer": _gql_node(
            "query GetInventoryTransfer($id: ID!) {"
            f" inventoryTransfer(id: $id) {{ {_TRANSFER_FIELDS} }} }}",
            "inventoryTransfer",
            "inventory_transfer",
            gids=(_TRANSFER,),
        ),
        "shopify.create_inventory_transfer": _transfer_create(
            "CreateInventoryTransfer",
            "inventoryTransferCreate",
        ),
        "shopify.create_ready_to_ship_inventory_transfer": _transfer_create(
            "CreateReadyToShipInventoryTransfer",
            "inventoryTransferCreateAsReadyToShip",
        ),
        "shopify.edit_inventory_transfer": _gql_mutation(
            "mutation EditInventoryTransfer($id: ID!, $originId: ID,"
            " $destinationId: ID, $dateCreated: Date, $note: String,"
            " $tags: [String!], $referenceName: String) {"
            " inventoryTransferEdit(id: $id, input: {originId: $originId,"
            " destinationId: $destinationId, dateCreated: $dateCreated, note: $note,"
            " tags: $tags, referenceName: $referenceName}) {"
            f" {_TRANSFER_PAYLOAD} {_USER_ERRORS} }} }}",
            "inventoryTransferEdit",
            args=("date_created", "note", "tags", "reference_name"),
            gids=(_TRANSFER,),
            optional_gids=(
                ("origin_location_id", "Location", "originId"),
                ("destination_location_id", "Location", "destinationId"),
            ),
        ),
        "shopify.set_inventory_transfer_items": _gql_mutation(
            "mutation SetInventoryTransferItems($id: ID!,"
            " $lineItems: [InventoryTransferLineItemInput!]!,"
            " $idempotencyKey: String!) {"
            " inventoryTransferSetItems(input: {id: $id, lineItems: $lineItems})"
            f" {_IDEMPOTENT} {{ {_TRANSFER_PAYLOAD}"
            f" updatedLineItems {{ inventoryItemId newQuantity deltaQuantity }}"
            f" {_USER_ERRORS} }} }}",
            "inventoryTransferSetItems",
            args=("line_items", "idempotency_key"),
            gids=(_TRANSFER,),
            required=("line_items", "idempotency_key"),
        ),
        "shopify.remove_inventory_transfer_items": _gql_mutation(
            "mutation RemoveInventoryTransferItems($id: ID!,"
            " $transferLineItemIds: [ID!]) {"
            " inventoryTransferRemoveItems(input: {id: $id,"
            " transferLineItemIds: $transferLineItemIds}) {"
            f" {_TRANSFER_PAYLOAD} {_USER_ERRORS} }} }}",
            "inventoryTransferRemoveItems",
            gids=(
                _TRANSFER,
                (
                    "transfer_line_item_ids",
                    "InventoryTransferLineItem",
                    "transferLineItemIds",
                ),
            ),
        ),
        "shopify.mark_inventory_transfer_ready_to_ship": _transfer_action(
            "MarkInventoryTransferReadyToShip", "inventoryTransferMarkAsReadyToShip"
        ),
        "shopify.cancel_inventory_transfer": _transfer_action(
            "CancelInventoryTransfer", "inventoryTransferCancel"
        ),
        "shopify.delete_inventory_transfer": _transfer_action(
            "DeleteInventoryTransfer", "inventoryTransferDelete", "deletedId"
        ),
        "shopify.duplicate_inventory_transfer": _transfer_action(
            "DuplicateInventoryTransfer", "inventoryTransferDuplicate", idempotent=True
        ),
    }
)


_SHIPMENT_FIELDS = (
    "id name status dateCreated dateShipped dateReceived lineItemTotalQuantity"
    " totalAcceptedQuantity totalReceivedQuantity totalRejectedQuantity"
    " tracking { trackingNumber company trackingUrl arrivesAt }"
    " lineItems(first: 100) { nodes { id quantity acceptedQuantity"
    " rejectedQuantity unreceivedQuantity inventoryItem { id sku } } }"
)
_SHIPMENT = ("inventory_shipment_id", "InventoryShipment", "id")
_SHIPMENT_PAYLOAD = f"inventoryShipment {{ {_SHIPMENT_FIELDS} }}"


def _shipment_create(name, root):
    return _gql_mutation(
        f"mutation {name}($movementId: ID!,"
        " $lineItems: [InventoryShipmentLineItemInput!]!,"
        " $tracking: InventoryShipmentTrackingInput, $dateCreated: DateTime,"
        " $idempotencyKey: String!) {"
        f" {root}(input: {{movementId: $movementId, lineItems: $lineItems,"
        " trackingInput: $tracking, dateCreated: $dateCreated})"
        f" {_IDEMPOTENT} {{ {_SHIPMENT_PAYLOAD} {_USER_ERRORS} }} }}",
        root,
        args=("line_items", "tracking", "date_created", "idempotency_key"),
        gids=(("inventory_transfer_id", "InventoryTransfer", "movementId"),),
        required=("line_items", "idempotency_key"),
    )


GQL_ROUTES.update(
    {
        "shopify.get_inventory_shipment": _gql_node(
            "query GetInventoryShipment($id: ID!) {"
            f" inventoryShipment(id: $id) {{ {_SHIPMENT_FIELDS} }} }}",
            "inventoryShipment",
            "inventory_shipment",
            gids=(_SHIPMENT,),
        ),
        "shopify.create_inventory_shipment": _shipment_create(
            "CreateInventoryShipment", "inventoryShipmentCreate"
        ),
        "shopify.create_in_transit_inventory_shipment": _shipment_create(
            "CreateInTransitInventoryShipment", "inventoryShipmentCreateInTransit"
        ),
        "shopify.add_inventory_shipment_items": _gql_mutation(
            "mutation AddInventoryShipmentItems($id: ID!,"
            " $lineItems: [InventoryShipmentLineItemInput!]!,"
            " $idempotencyKey: String!) {"
            " inventoryShipmentAddItems(id: $id, lineItems: $lineItems)"
            f" {_IDEMPOTENT} {{ {_SHIPMENT_PAYLOAD} {_USER_ERRORS} }} }}",
            "inventoryShipmentAddItems",
            args=("line_items", "idempotency_key"),
            gids=(_SHIPMENT,),
            required=("line_items", "idempotency_key"),
        ),
        "shopify.remove_inventory_shipment_items": _gql_mutation(
            "mutation RemoveInventoryShipmentItems($id: ID!, $lineItems: [ID!]!) {"
            " inventoryShipmentRemoveItems(id: $id, lineItems: $lineItems) {"
            f" {_SHIPMENT_PAYLOAD} {_USER_ERRORS} }} }}",
            "inventoryShipmentRemoveItems",
            gids=(
                _SHIPMENT,
                ("shipment_line_item_ids", "InventoryShipmentLineItem", "lineItems"),
            ),
        ),
        "shopify.mark_inventory_shipment_in_transit": _gql_mutation(
            "mutation MarkInventoryShipmentInTransit($id: ID!,"
            " $dateShipped: DateTime) {"
            " inventoryShipmentMarkInTransit(id: $id, dateShipped: $dateShipped) {"
            f" {_SHIPMENT_PAYLOAD} {_USER_ERRORS} }} }}",
            "inventoryShipmentMarkInTransit",
            args=("date_shipped",),
            gids=(_SHIPMENT,),
        ),
        "shopify.set_inventory_shipment_tracking": _gql_mutation(
            "mutation SetInventoryShipmentTracking($id: ID!,"
            " $tracking: InventoryShipmentTrackingInput!) {"
            " inventoryShipmentSetTracking(id: $id, tracking: $tracking) {"
            f" {_SHIPMENT_PAYLOAD} {_USER_ERRORS} }} }}",
            "inventoryShipmentSetTracking",
            args=("tracking",),
            gids=(_SHIPMENT,),
            required=("tracking",),
        ),
        "shopify.update_inventory_shipment_item_quantities": _gql_mutation(
            "mutation UpdateInventoryShipmentItemQuantities($id: ID!,"
            " $items: [InventoryShipmentUpdateItemQuantitiesInput!]) {"
            " inventoryShipmentUpdateItemQuantities(id: $id, items: $items) {"
            f" shipment {{ {_SHIPMENT_FIELDS} }} {_USER_ERRORS} }} }}",
            "inventoryShipmentUpdateItemQuantities",
            args=("items",),
            gids=(_SHIPMENT,),
            required=("items",),
        ),
        "shopify.receive_inventory_shipment": _gql_mutation(
            "mutation ReceiveInventoryShipment($id: ID!,"
            " $lineItems: [InventoryShipmentReceiveItemInput!],"
            " $dateReceived: DateTime,"
            " $bulkReceiveAction: InventoryShipmentReceiveLineItemReason,"
            " $idempotencyKey: String!) {"
            " inventoryShipmentReceive(id: $id, lineItems: $lineItems,"
            " dateReceived: $dateReceived, bulkReceiveAction: $bulkReceiveAction)"
            f" {_IDEMPOTENT} {{ {_SHIPMENT_PAYLOAD} {_USER_ERRORS} }} }}",
            "inventoryShipmentReceive",
            args=(
                "line_items",
                "date_received",
                "bulk_receive_action",
                "idempotency_key",
            ),
            gids=(_SHIPMENT,),
            required=("idempotency_key",),
        ),
        "shopify.delete_inventory_shipment": _gql_mutation(
            "mutation DeleteInventoryShipment($id: ID!) {"
            f" inventoryShipmentDelete(id: $id) {{ id {_USER_ERRORS} }} }}",
            "inventoryShipmentDelete",
            gids=(_SHIPMENT,),
        ),
    }
)


_BULK_OPERATION_FIELDS = (
    "id status type errorCode createdAt completedAt objectCount rootObjectCount"
    " fileSize url partialDataUrl query"
)

GQL_ROUTES.update(
    {
        "shopify.list_bulk_operations": _gql_connection(
            "query ListBulkOperations($first: Int!, $after: String, $query: String,"
            " $sortKey: BulkOperationsSortKeys, $reverse: Boolean) {"
            " bulkOperations(first: $first, after: $after, query: $query,"
            " sortKey: $sortKey, reverse: $reverse) {"
            f" nodes {{ {_BULK_OPERATION_FIELDS} }} {_PAGE_INFO} }} }}",
            "bulkOperations",
            "bulk_operations",
            "query",
            "sort_key",
            "reverse",
        ),
        "shopify.get_bulk_operation": _gql_node(
            "query GetBulkOperation($id: ID!) {"
            f" bulkOperation(id: $id) {{ {_BULK_OPERATION_FIELDS} }} }}",
            "bulkOperation",
            "bulk_operation",
            gids=(("bulk_operation_id", "BulkOperation", "id"),),
        ),
        "shopify.cancel_bulk_operation": _gql_mutation(
            "mutation CancelBulkOperation($id: ID!) { bulkOperationCancel(id: $id) {"
            f" bulkOperation {{ {_BULK_OPERATION_FIELDS} }} {_USER_ERRORS} }} }}",
            "bulkOperationCancel",
            gids=(("bulk_operation_id", "BulkOperation", "id"),),
        ),
    }
)

GQL_ROUTES.update(
    {
        "shopify.mark_order_as_paid": _gql_mutation(
            "mutation MarkOrderAsPaid($id: ID!) {"
            " orderMarkAsPaid(input: {id: $id}) { order { id name"
            " displayFinancialStatus totalOutstandingSet { shopMoney"
            f" {{ amount currencyCode }} }} }} {_USER_ERRORS} }} }}",
            "orderMarkAsPaid",
            gids=(("order_id", "Order", "id"),),
        ),
    }
)

# Writes with no idempotency key: never resent after an unknown outcome.
SINGLE_SHOT = frozenset(
    {
        "shopify.create_order",
        "shopify.create_order_transaction",
        "shopify.complete_draft_order",
        "shopify.create_gift_card",
        "shopify.create_gift_card_adjustment",
        "shopify.credit_gift_card",
        "shopify.debit_gift_card",
        "shopify.credit_store_credit_account",
        "shopify.debit_store_credit_account",
        "shopify.process_return",
    }
)

# Shopify rejects a GraphQL query whose requested cost is over 1000 points.
# These lists nest objects or connections in each node, so a full page of 250
# would go over; (maximum, default) keeps the worst case under the limit.
GQL_PAGE_LIMITS = {
    "shopify.list_discounts": (100, 50),
    "shopify.list_markets": (100, 50),
    "shopify.list_web_presences": (100, 50),
    "shopify.list_returnable_fulfillments": (10, 5),
    "shopify.list_selling_plan_groups": (50, 25),
    "shopify.list_companies": (100, 50),
    "shopify.list_company_locations": (100, 50),
    "shopify.list_inventory_transfers": (100, 50),
}
for _capability_id, _page in GQL_PAGE_LIMITS.items():
    GQL_ROUTES[_capability_id] = GQL_ROUTES[_capability_id]._replace(page=_page)
