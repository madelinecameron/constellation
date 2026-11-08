"""Shopify Admin API connector capability declarations."""

from adapter import GQL_PAGE_LIMITS


def _product_id_prop():
    return {
        "type": "string",
        "description": "Shopify product ID",
        "x-enum-from": "shopify.list_products",
        "x-enum-value-path": "$.products[*].id",
        "x-enum-label-path": "$.products[*].title",
    }


def _order_id_prop():
    return {
        "type": "string",
        "description": "Shopify order ID",
        "x-enum-from": "shopify.list_orders",
        "x-enum-value-path": "$.orders[*].id",
        "x-enum-label-path": "$.orders[*].name",
    }


def _customer_id_prop():
    return {
        "type": "string",
        "description": "Shopify customer ID",
        "x-enum-from": "shopify.list_customers",
        "x-enum-value-path": "$.customers[*].id",
        "x-enum-label-path": "$.customers[*].email",
    }


def _variant_id_prop():
    return {
        "type": "string",
        "description": "Shopify variant ID",
    }


def _id_prop(description, enum_from=None, collection=None, label="name"):
    prop = {"type": "string", "description": description}
    if enum_from:
        prop["x-enum-from"] = enum_from
        prop["x-enum-value-path"] = f"$.{collection}[*].id"
        prop["x-enum-label-path"] = f"$.{collection}[*].{label}"
    return prop


def _str(description, **extra):
    return {"type": "string", "description": description, **extra}


def _bool(description, **extra):
    return {"type": "boolean", "description": description, **extra}


def _int(description, **extra):
    return {"type": "integer", "description": description, **extra}


def _enum(description, values, **extra):
    return {"type": "string", "enum": values, "description": description, **extra}


def _obj(description):
    return {"type": "object", "description": description}


def _arr(description, items=None):
    return {
        "type": "array",
        "items": items or {"type": "object"},
        "description": description,
    }


def _ids(description):
    return {"type": "array", "items": {"type": "string"}, "description": description}


def _datetime(description):
    return {"type": "string", "format": "date-time", "description": description}


def _limit_prop(noun):
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 250,
        "default": 50,
        "description": f"Maximum number of {noun} to return per page",
    }


def _page_info_prop():
    return {
        "type": "string",
        "description": "Cursor from next_page_info of the previous call; other filters are ignored",
    }


def _since_id_prop():
    return {
        "type": "string",
        "description": "Only return records with an ID greater than this one",
    }


def _date_range_props(field, noun):
    return {
        f"{field}_min": _datetime(
            f"Only {noun} with {field} at or after this ISO 8601 time"
        ),
        f"{field}_max": _datetime(
            f"Only {noun} with {field} at or before this ISO 8601 time"
        ),
    }


def _location_id_prop(description="Shopify location ID from list_locations"):
    return _id_prop(description, "shopify.list_locations", "locations")


# Shopify needs no access scope for these calls; ClawBand-side scopes let the
# grant UI offer or withhold them.
_SHOP_READ = ["shop_settings"]
_SHOP_WRITE = ["shop_admin"]


def _cap(
    capability_id,
    description,
    scopes,
    properties=None,
    required=None,
    destructive=False,
):
    schema = {"type": "object", "properties": properties or {}}
    if required:
        schema["required"] = required
    cap = {
        "capability_id": capability_id,
        "provider": "shopify",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": scopes,
    }
    if destructive:
        cap["destructive"] = True
    return cap


CAPABILITIES = [
    {
        "capability_id": "shopify.list_products",
        "provider": "shopify",
        "description": "List products in the store. Paginated via page_info cursors.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                    "description": "Maximum number of products to return per page",
                },
                "page_info": {
                    "type": "string",
                    "description": "Cursor for next page (from Link response header)",
                },
                "status": {
                    "type": "string",
                    "enum": ["active", "archived", "draft", "any"],
                    "description": "Filter by product status",
                },
                "vendor": {"type": "string", "description": "Filter by vendor name"},
                "product_type": {
                    "type": "string",
                    "description": "Filter by product type",
                },
            },
        },
        "required_scopes": ["read_products"],
        "scope_options": [
            {
                "scope": "read_products",
                "label": "Read products and inventory",
                "capabilities": [
                    "shopify.list_products",
                    "shopify.get_product",
                    "shopify.list_inventory_levels",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "shopify.get_product",
        "provider": "shopify",
        "description": "Get a single product by ID, including variants and images.",
        "parameter_schema": {
            "type": "object",
            "properties": {"product_id": _product_id_prop()},
            "required": ["product_id"],
        },
        "required_scopes": ["read_products"],
    },
    {
        "capability_id": "shopify.create_product",
        "provider": "shopify",
        "destructive": True,
        "description": "Create a new product. Granting this is equivalent to full catalog write access.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Product title"},
                "body_html": {
                    "type": "string",
                    "description": "HTML description of the product",
                },
                "vendor": {"type": "string", "description": "Vendor / brand name"},
                "product_type": {
                    "type": "string",
                    "description": "Product type / category",
                },
                "status": {
                    "type": "string",
                    "enum": ["active", "archived", "draft"],
                    "default": "draft",
                    "description": "Initial product status",
                },
                "tags": {
                    "type": "string",
                    "description": "Comma-separated list of tags",
                },
                "variants": {
                    "type": "array",
                    "description": (
                        "Product variants as a list of {price, sku, option1, "
                        "inventory_quantity, ...}. Shape varies by store "
                        "configuration; schema does not encode the union."
                    ),
                    "items": {"type": "object"},
                },
                "options": {
                    "type": "array",
                    "description": "Product options (e.g. Size, Color).",
                    "items": {"type": "object"},
                },
                "images": {
                    "type": "array",
                    "description": "Product images as {src, alt, ...}.",
                    "items": {"type": "object"},
                },
            },
            "required": ["title"],
        },
        "required_scopes": ["write_products"],
        "scope_options": [
            {
                "scope": "write_products",
                "label": "Create and modify products",
                "capabilities": [
                    "shopify.create_product",
                    "shopify.update_product",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "shopify.update_product",
        "provider": "shopify",
        "destructive": True,
        "description": "Update an existing product's fields. Replaces variants array if provided.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "title": {"type": "string", "description": "Updated product title"},
                "body_html": {"type": "string", "description": "Updated HTML body"},
                "vendor": {"type": "string", "description": "Updated vendor"},
                "product_type": {
                    "type": "string",
                    "description": "Updated product type",
                },
                "status": {
                    "type": "string",
                    "enum": ["active", "archived", "draft"],
                    "description": "Updated status",
                },
                "tags": {"type": "string", "description": "Comma-separated tags"},
                "variants": {
                    "type": "array",
                    "description": (
                        "Replacement variants array. Sending this replaces the "
                        "existing variant set on the product."
                    ),
                    "items": {"type": "object"},
                },
            },
            "required": ["product_id"],
        },
        "required_scopes": ["write_products"],
    },
    {
        "capability_id": "shopify.delete_product",
        "provider": "shopify",
        "description": (
            "Delete a product permanently. Also removes attached variants, "
            "images, and metafields."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
            },
            "required": ["product_id"],
        },
        "required_scopes": ["write_products"],
    },
    {
        "capability_id": "shopify.list_variants",
        "provider": "shopify",
        "description": "List variants for a product.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "product_id": _product_id_prop(),
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                },
                "page_info": {
                    "type": "string",
                    "description": "Cursor for next page",
                },
            },
            "required": ["product_id"],
        },
        "required_scopes": ["read_products"],
    },
    {
        "capability_id": "shopify.get_variant",
        "provider": "shopify",
        "description": "Get a single variant by ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {"variant_id": _variant_id_prop()},
            "required": ["variant_id"],
        },
        "required_scopes": ["read_products"],
    },
    {
        "capability_id": "shopify.update_variant",
        "provider": "shopify",
        "destructive": True,
        "description": (
            "Update a single variant. Partial update — only sent fields change."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "variant_id": _variant_id_prop(),
                "price": {"type": "string"},
                "sku": {"type": "string"},
                "barcode": {"type": "string"},
                "inventory_quantity": {"type": "integer"},
                "weight": {"type": "number"},
                "weight_unit": {"type": "string"},
                "option1": {"type": "string"},
                "option2": {"type": "string"},
                "option3": {"type": "string"},
                "taxable": {"type": "boolean"},
            },
            "required": ["variant_id"],
        },
        "required_scopes": ["write_products"],
    },
    {
        "capability_id": "shopify.list_orders",
        "provider": "shopify",
        "description": "List orders with optional status / financial / fulfillment filters.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                    "description": "Maximum number of orders per page",
                },
                "status": {
                    "type": "string",
                    "enum": ["open", "closed", "cancelled", "any"],
                    "default": "any",
                    "description": "Order status filter",
                },
                "financial_status": {
                    "type": "string",
                    "enum": [
                        "authorized",
                        "pending",
                        "paid",
                        "partially_paid",
                        "refunded",
                        "partially_refunded",
                        "voided",
                        "any",
                    ],
                    "description": "Financial status filter",
                },
                "fulfillment_status": {
                    "type": "string",
                    "enum": [
                        "shipped",
                        "partial",
                        "unshipped",
                        "any",
                        "unfulfilled",
                    ],
                    "description": "Fulfillment status filter",
                },
                "created_at_min": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 timestamp lower bound",
                },
                "created_at_max": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 timestamp upper bound",
                },
                "page_info": {
                    "type": "string",
                    "description": "Cursor for next page (from Link response header)",
                },
            },
        },
        "required_scopes": ["read_orders"],
        "scope_options": [
            {
                "scope": "read_orders",
                "label": "Read orders and customers",
                "capabilities": [
                    "shopify.list_orders",
                    "shopify.get_order",
                    "shopify.list_customers",
                    "shopify.get_customer",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "shopify.get_order",
        "provider": "shopify",
        "description": "Get a single order by ID, including line items and shipping address.",
        "parameter_schema": {
            "type": "object",
            "properties": {"order_id": _order_id_prop()},
            "required": ["order_id"],
        },
        "required_scopes": ["read_orders"],
    },
    {
        "capability_id": "shopify.cancel_order",
        "provider": "shopify",
        "description": "Cancel an order with a reason, optionally refunding it and emailing the customer.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": _order_id_prop(),
                "reason": {
                    "type": "string",
                    "enum": ["customer", "fraud", "inventory", "declined", "other"],
                },
                "email": {"type": "boolean"},
                "refund": {"type": "boolean"},
            },
            "required": ["order_id"],
        },
        "required_scopes": ["write_orders"],
    },
    {
        "capability_id": "shopify.cancel_fulfillment",
        "provider": "shopify",
        "description": "Cancel a fulfillment so its items go back to unfulfilled.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "fulfillment_id": {
                    "type": "string",
                    "description": "Shopify fulfillment ID",
                },
            },
            "required": ["fulfillment_id"],
        },
        "required_scopes": ["write_fulfillments"],
    },
    {
        "capability_id": "shopify.refund_order",
        "provider": "shopify",
        "description": "Refund an order (money-mover).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": _order_id_prop(),
                "refund": {
                    "type": "object",
                    "description": (
                        "Refund payload: {currency, notify, note, shipping, "
                        "refund_line_items[], transactions[]}."
                    ),
                },
            },
            "required": ["order_id"],
        },
        "required_scopes": ["write_orders"],
    },
    {
        "capability_id": "shopify.fulfill_order",
        "provider": "shopify",
        "destructive": True,
        "description": (
            "Fulfill an order; with no line items given, every open fulfillment "
            "order ships in full."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "order_id": _order_id_prop(),
                "line_items_by_fulfillment_order": {
                    "type": "array",
                    "description": (
                        "Explicit fulfillment-order line item structure. Each "
                        "entry is {fulfillment_order_id, fulfillment_order_line_items?}. "
                        "Omit to fulfill all open fulfillment orders in full."
                    ),
                    "items": {"type": "object"},
                },
                "tracking_info": {
                    "type": "object",
                    "description": (
                        "Optional tracking info: {number, url, company}. "
                        "Surfaces in customer notifications and admin UI."
                    ),
                },
                "notify_customer": {
                    "type": "boolean",
                    "default": True,
                    "description": "Whether to send the customer a shipment notification email",
                },
            },
            "required": ["order_id"],
        },
        "required_scopes": ["write_fulfillments"],
        "scope_options": [
            {
                "scope": "write_fulfillments",
                "label": "Create fulfillments and shipments",
                "capabilities": ["shopify.fulfill_order"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "shopify.list_customers",
        "provider": "shopify",
        "description": "List customers with contact details and addresses, optionally only given IDs.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                    "description": "Maximum number of customers per page",
                },
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional list of specific customer IDs to fetch",
                },
                "page_info": {
                    "type": "string",
                    "description": "Cursor for next page",
                },
            },
        },
        "required_scopes": ["read_customers"],
        "scope_options": [
            {
                "scope": "read_customers",
                "label": "Read customer records",
                "capabilities": [
                    "shopify.list_customers",
                    "shopify.get_customer",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "shopify.get_customer",
        "provider": "shopify",
        "description": "Get a single customer by ID, including default address and order count.",
        "parameter_schema": {
            "type": "object",
            "properties": {"customer_id": _customer_id_prop()},
            "required": ["customer_id"],
        },
        "required_scopes": ["read_customers"],
    },
    {
        "capability_id": "shopify.list_inventory_levels",
        "provider": "shopify",
        "description": (
            "List stock levels for given locations or inventory items; pass at "
            "least one of the two."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "location_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Filter by Shopify location IDs",
                },
                "inventory_item_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Filter by inventory item IDs (from variant.inventory_item_id)",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                    "description": "Maximum number of inventory levels per page",
                },
            },
        },
        "required_scopes": ["read_inventory"],
        "scope_options": [
            {
                "scope": "read_inventory",
                "label": "Read inventory levels",
                "capabilities": ["shopify.list_inventory_levels"],
                "default": True,
            },
        ],
    },
    _cap(
        "shopify.get_shop",
        "Get the store's settings: name, domain, plan, currency, timezone, and contact details.",
        _SHOP_READ,
    ),
    _cap(
        "shopify.list_currencies",
        "List the currencies enabled on the store with their conversion rate update times.",
        _SHOP_READ,
    ),
    _cap(
        "shopify.list_locations",
        "List the store's locations (warehouses, retail stores, fulfillment apps).",
        ["read_locations"],
    ),
    _cap(
        "shopify.get_location",
        "Get a single location by ID.",
        ["read_locations"],
        {"location_id": _location_id_prop()},
        ["location_id"],
    ),
    _cap(
        "shopify.count_locations",
        "Count the store's locations; returns a single count.",
        ["read_locations"],
    ),
    _cap(
        "shopify.list_location_inventory_levels",
        "List inventory levels stocked at one location.",
        ["read_inventory"],
        {
            "location_id": _location_id_prop(),
            "limit": _limit_prop("inventory levels"),
            "page_info": _page_info_prop(),
        },
        ["location_id"],
    ),
    _cap(
        "shopify.list_inventory_items",
        "List inventory items by ID. IDs come from variant.inventory_item_id.",
        ["read_inventory"],
        {
            "ids": _ids(
                "Inventory item IDs from variant.inventory_item_id, at most 100"
            ),
            "limit": _limit_prop("inventory items"),
            "page_info": _page_info_prop(),
        },
        ["ids"],
    ),
    _cap(
        "shopify.get_inventory_item",
        "Get a single inventory item (SKU, cost, origin, tracking).",
        ["read_inventory"],
        {
            "inventory_item_id": _id_prop(
                "Inventory item ID from variant.inventory_item_id"
            )
        },
        ["inventory_item_id"],
    ),
    _cap(
        "shopify.update_inventory_item",
        "Update an inventory item's SKU, cost, tracking, or customs fields. Only sent fields change.",
        ["write_inventory"],
        {
            "inventory_item_id": _id_prop(
                "Inventory item ID from variant.inventory_item_id"
            ),
            "sku": _str("Stock keeping unit"),
            "cost": _str("Unit cost as a decimal string, for example 4.50"),
            "tracked": _bool(
                "Whether Shopify tracks inventory quantities for this item"
            ),
            "requires_shipping": _bool("Whether the item needs shipping"),
            "country_code_of_origin": _str(
                "ISO 3166-1 alpha-2 country the item was made in"
            ),
            "province_code_of_origin": _str(
                "ISO 3166-2 province code the item was made in"
            ),
            "harmonized_system_code": _str(
                "Harmonized System (HS) tariff code, 6 to 13 digits"
            ),
        },
        ["inventory_item_id"],
        destructive=True,
    ),
    _cap(
        "shopify.adjust_inventory_level",
        "Add to or subtract from the available quantity of an item at a location.",
        ["write_inventory"],
        {
            "inventory_item_id": _id_prop(
                "Inventory item ID from variant.inventory_item_id"
            ),
            "location_id": _location_id_prop(),
            "available_adjustment": _int(
                "Change in available quantity; negative to subtract"
            ),
        },
        ["inventory_item_id", "location_id", "available_adjustment"],
        destructive=True,
    ),
    _cap(
        "shopify.set_inventory_level",
        "Set the absolute available quantity of an item at a location.",
        ["write_inventory"],
        {
            "inventory_item_id": _id_prop(
                "Inventory item ID from variant.inventory_item_id"
            ),
            "location_id": _location_id_prop(),
            "available": _int("New available quantity"),
            "disconnect_if_necessary": _bool(
                "Disconnect the item from a fulfillment service location if needed"
            ),
        },
        ["inventory_item_id", "location_id", "available"],
        destructive=True,
    ),
    _cap(
        "shopify.connect_inventory_level",
        "Stock an inventory item at a location so its quantity can be tracked there.",
        ["write_inventory"],
        {
            "inventory_item_id": _id_prop(
                "Inventory item ID from variant.inventory_item_id"
            ),
            "location_id": _location_id_prop(),
            "relocate_if_necessary": _bool(
                "Move the item off a fulfillment service location if it conflicts"
            ),
        },
        ["inventory_item_id", "location_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_inventory_level",
        "Remove an inventory item from a location. Its stock record at that location is deleted.",
        ["write_inventory"],
        {
            "inventory_item_id": _id_prop(
                "Inventory item ID from variant.inventory_item_id"
            ),
            "location_id": _location_id_prop(),
        },
        ["inventory_item_id", "location_id"],
        destructive=True,
    ),
]


def _product_ref():
    return {**_product_id_prop(), "description": "Product ID from list_products"}


def _order_ref():
    return {**_order_id_prop(), "description": "Order ID from list_orders"}


def _customer_ref():
    return {**_customer_id_prop(), "description": "Customer ID from list_customers"}


def _variant_ref():
    return _id_prop("Variant ID from list_variants")


def _image_ref():
    return _id_prop("Product image ID from the images list in get_product")


def _custom_collection_ref():
    return _id_prop(
        "Custom collection ID from list_custom_collections",
        "shopify.list_custom_collections",
        "custom_collections",
        "title",
    )


def _smart_collection_ref():
    return _id_prop(
        "Smart collection ID from list_smart_collections",
        "shopify.list_smart_collections",
        "smart_collections",
        "title",
    )


def _draft_order_ref():
    return _id_prop(
        "Draft order ID from list_draft_orders",
        "shopify.list_draft_orders",
        "draft_orders",
    )


def _fulfillment_order_ref():
    return _id_prop("Fulfillment order ID from list_order_fulfillment_orders")


def _fulfillment_ref():
    return _id_prop("Fulfillment ID from list_order_fulfillments")


def _price_rule_ref():
    return _id_prop(
        "Price rule ID from list_price_rules",
        "shopify.list_price_rules",
        "price_rules",
        "title",
    )


def _published_props(noun):
    return {
        "published_status": _enum(
            f"Filter {noun} by published state", ["published", "unpublished", "any"]
        ),
        **_date_range_props("published_at", noun),
    }


def _updated_props(noun):
    return _date_range_props("updated_at", noun)


def _created_props(noun):
    return _date_range_props("created_at", noun)


def _paged(noun, **props):
    return {**props, "limit": _limit_prop(noun), "page_info": _page_info_prop()}


def _in_shop_currency():
    return _bool(
        "Show amounts in the shop currency instead of the presentment currency"
    )


def _invite_props(noun):
    return {
        "to": _str(f"Recipient email; defaults to the {noun} email"),
        "from": _str("Sender email; must be a staff account email"),
        "bcc": _ids("Extra recipient emails to blind copy"),
        "subject": _str("Email subject line"),
        "custom_message": _str("Custom message added to the email body"),
    }


def _collection_props(noun):
    return {
        "title": _str(f"Name of the {noun}"),
        "body_html": _str(f"HTML description of the {noun}"),
        "handle": _str("URL handle; generated from the title when omitted"),
        "published": _bool("Whether the collection is visible on the online store"),
        "sort_order": _enum(
            "How products are ordered",
            [
                "alpha-asc",
                "alpha-desc",
                "best-selling",
                "created",
                "created-desc",
                "manual",
                "price-asc",
                "price-desc",
            ],
        ),
        "template_suffix": _str("Theme template suffix, for example alternate"),
        "image": _obj("Collection image as {src, alt} or {attachment, alt}"),
    }


def _smart_rules_props():
    return {
        "rules": _arr(
            "Rules as {column, relation, condition}, for example tag equals sale"
        ),
        "disjunctive": _bool("Match products that meet any rule instead of all rules"),
    }


def _collection_list_props(noun):
    return _paged(
        noun,
        ids=_ids(f"Only these {noun} IDs"),
        title=_str(f"Only {noun} with this exact title"),
        handle=_str(f"Only {noun} with this handle"),
        product_id=_id_prop(
            "Only collections holding this product ID from list_products"
        ),
        since_id=_since_id_prop(),
        **_published_props(noun),
        **_updated_props(noun),
    )


def _collection_count_props(noun):
    return {
        "title": _str(f"Only {noun} with this exact title"),
        "product_id": _id_prop(
            "Only collections holding this product ID from list_products"
        ),
        **_published_props(noun),
        **_updated_props(noun),
    }


CAPABILITIES += [
    _cap(
        "shopify.count_products",
        "Count products, optionally filtered by vendor, type, collection, or dates.",
        ["read_products"],
        {
            "vendor": _str("Only products from this vendor"),
            "product_type": _str("Only products of this type"),
            "collection_id": _id_prop("Only products in this collection ID"),
            **_created_props("products"),
            **_updated_props("products"),
            **_published_props("products"),
        },
    ),
    _cap(
        "shopify.list_custom_collections",
        "List custom (manually curated) collections.",
        ["read_products"],
        _collection_list_props("custom collections"),
    ),
    _cap(
        "shopify.get_custom_collection",
        "Get a manually curated collection with its title, handle, image, and publish state.",
        ["read_products"],
        {"custom_collection_id": _custom_collection_ref()},
        ["custom_collection_id"],
    ),
    _cap(
        "shopify.count_custom_collections",
        "Count manually curated collections, filtered by title, product, or publish dates.",
        ["read_products"],
        _collection_count_props("custom collections"),
    ),
    _cap(
        "shopify.create_custom_collection",
        "Create a custom collection, optionally seeded with products.",
        ["write_products"],
        {
            **_collection_props("collection"),
            "collects": _arr(
                "Products to add as [{product_id}] with IDs from list_products"
            ),
        },
        ["title"],
        destructive=True,
    ),
    _cap(
        "shopify.update_custom_collection",
        "Update a custom collection. Sending collects replaces its product list.",
        ["write_products"],
        {
            "custom_collection_id": _custom_collection_ref(),
            **_collection_props("collection"),
            "collects": _arr("Replacement product list as [{product_id}]"),
        },
        ["custom_collection_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_custom_collection",
        "Delete a custom collection. Its products are not deleted.",
        ["write_products"],
        {"custom_collection_id": _custom_collection_ref()},
        ["custom_collection_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_smart_collections",
        "List smart (rule based) collections.",
        ["read_products"],
        _collection_list_props("smart collections"),
    ),
    _cap(
        "shopify.get_smart_collection",
        "Get a smart collection by ID, including its rules.",
        ["read_products"],
        {"smart_collection_id": _smart_collection_ref()},
        ["smart_collection_id"],
    ),
    _cap(
        "shopify.count_smart_collections",
        "Count rule-based collections, filtered by title, product, or publish dates.",
        ["read_products"],
        _collection_count_props("smart collections"),
    ),
    _cap(
        "shopify.create_smart_collection",
        "Create a smart collection whose products are picked by rules.",
        ["write_products"],
        {**_collection_props("collection"), **_smart_rules_props()},
        ["title", "rules"],
        destructive=True,
    ),
    _cap(
        "shopify.update_smart_collection",
        "Update a smart collection's details or rules.",
        ["write_products"],
        {
            "smart_collection_id": _smart_collection_ref(),
            **_collection_props("collection"),
            **_smart_rules_props(),
        },
        ["smart_collection_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_smart_collection",
        "Delete a smart collection. Its products are not deleted.",
        ["write_products"],
        {"smart_collection_id": _smart_collection_ref()},
        ["smart_collection_id"],
        destructive=True,
    ),
    _cap(
        "shopify.reorder_smart_collection",
        "Set the manual product order of a smart collection.",
        ["write_products"],
        {
            "smart_collection_id": _smart_collection_ref(),
            "product_ids": _ids(
                "Product IDs from list_collection_products in the new order"
            ),
            "sort_order": _str("Sort order to switch to, usually manual"),
        },
        ["smart_collection_id", "product_ids"],
        destructive=True,
    ),
    _cap(
        "shopify.get_collection",
        "Get any collection (custom or smart) by ID.",
        ["read_products"],
        {
            "collection_id": _id_prop(
                "Collection ID from a custom or smart collection list"
            )
        },
        ["collection_id"],
    ),
    _cap(
        "shopify.list_collection_products",
        "List the products in a collection, in the collection's sort order.",
        ["read_products"],
        _paged(
            "products",
            collection_id=_id_prop(
                "Collection ID from a custom or smart collection list"
            ),
        ),
        ["collection_id"],
    ),
    _cap(
        "shopify.list_collects",
        "List collects, the links between products and custom collections.",
        ["read_products"],
        _paged("collects", since_id=_since_id_prop()),
    ),
    _cap(
        "shopify.get_collect",
        "Get one product to custom collection link, with its position in the collection.",
        ["read_products"],
        {
            "collect_id": _id_prop(
                "Collect ID from list_collects",
                "shopify.list_collects",
                "collects",
                "id",
            )
        },
        ["collect_id"],
    ),
    _cap(
        "shopify.count_collects",
        "Count all product to custom collection links in the store.",
        ["read_products"],
    ),
    _cap(
        "shopify.create_collect",
        "Add a product to a custom collection.",
        ["write_products"],
        {
            "product_id": _product_ref(),
            "collection_id": _custom_collection_ref(),
            "position": _int("Position in a manually sorted collection, from 1"),
            "sort_value": _str("Sort key used for manual ordering"),
        },
        ["product_id", "collection_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_collect",
        "Remove a product from a custom collection.",
        ["write_products"],
        {
            "collect_id": _id_prop(
                "Collect ID from list_collects",
                "shopify.list_collects",
                "collects",
                "id",
            )
        },
        ["collect_id"],
        destructive=True,
    ),
]


_ORDER_STATUS = ["open", "closed", "cancelled", "any"]
_FINANCIAL_STATUS = [
    "authorized",
    "pending",
    "paid",
    "partially_paid",
    "refunded",
    "partially_refunded",
    "voided",
    "unpaid",
    "any",
]
_FULFILLMENT_STATUS = ["shipped", "partial", "unshipped", "unfulfilled", "any"]


def _address_props():
    return {
        "first_name": _str("First name"),
        "last_name": _str("Last name"),
        "company": _str("Company name"),
        "address1": _str("Street address"),
        "address2": _str("Apartment, suite, or unit"),
        "city": _str("City"),
        "province": _str("Province or state name"),
        "province_code": _str("Province or state code, for example ON"),
        "country": _str("Country name"),
        "country_code": _str("ISO 3166-1 alpha-2 country code, for example CA"),
        "zip": _str("Postal or ZIP code"),
        "phone": _str("Phone number"),
    }


def _draft_order_props():
    return {
        "line_items": _arr(
            "Items as {variant_id, quantity} or custom {title, price, quantity}"
        ),
        "customer": _obj("Customer as {id} with an ID from list_customers"),
        "email": _str("Customer email for the draft order"),
        "note": _str("Internal note on the draft order"),
        "tags": _str("Comma-separated tags"),
        "shipping_address": _obj("Shipping address object"),
        "billing_address": _obj("Billing address object"),
        "shipping_line": _obj("Shipping as {title, price} or {handle} of a rate"),
        "applied_discount": _obj(
            "Order discount as {value_type, value, title, description}"
        ),
        "use_customer_default_address": _bool(
            "Fill addresses from the customer's default"
        ),
        "tax_exempt": _bool("Whether taxes are skipped for this draft order"),
        "note_attributes": _arr("Extra details as [{name, value}]"),
    }


CAPABILITIES += [
    _cap(
        "shopify.count_orders",
        "Count orders matching status and date filters.",
        ["read_orders"],
        {
            "status": _enum("Order status filter", _ORDER_STATUS),
            "financial_status": _enum("Payment status filter", _FINANCIAL_STATUS),
            "fulfillment_status": _enum(
                "Fulfillment status filter", _FULFILLMENT_STATUS
            ),
            **_created_props("orders"),
            **_updated_props("orders"),
        },
    ),
    _cap(
        "shopify.create_order",
        "Create an order, for example to import one from another system.",
        ["write_orders"],
        {
            "line_items": _arr(
                "Items as {variant_id, quantity} or custom {title, price, quantity}"
            ),
            "email": _str("Customer email"),
            "phone": _str("Customer phone number"),
            "customer": _obj("Customer as {id} or {first_name, last_name, email}"),
            "billing_address": _obj("Billing address object"),
            "shipping_address": _obj("Shipping address object"),
            "financial_status": _enum(
                "Payment status to record; pending when omitted",
                [
                    "pending",
                    "authorized",
                    "partially_paid",
                    "paid",
                    "partially_refunded",
                    "refunded",
                    "voided",
                ],
            ),
            "fulfillment_status": _enum(
                "Fulfillment status to record", ["fulfilled", "partial", "restocked"]
            ),
            "transactions": _arr(
                "Payments to record as {kind, status, amount, gateway}"
            ),
            "shipping_lines": _arr("Shipping charges as {title, price, code}"),
            "tax_lines": _arr("Taxes as {title, price, rate}"),
            "discount_codes": _arr("Discounts as {code, amount, type}"),
            "note": _str("Order note"),
            "tags": _str("Comma-separated tags"),
            "currency": _str("Three-letter ISO 4217 currency code"),
            "send_receipt": _bool("Email the customer an order confirmation"),
            "send_fulfillment_receipt": _bool(
                "Email the customer a shipping confirmation"
            ),
            "inventory_behaviour": _enum(
                "How stock is adjusted",
                ["bypass", "decrement_ignoring_policy", "decrement_obeying_policy"],
            ),
            "test": _bool("Mark the order as a test order"),
        },
        ["line_items"],
        destructive=True,
    ),
    _cap(
        "shopify.update_order",
        "Update an order's note, tags, email, phone, attributes, or shipping address.",
        ["write_orders"],
        {
            "order_id": _order_ref(),
            "email": _str("New customer email"),
            "phone": _str("New customer phone number"),
            "note": _str("New order note"),
            "tags": _str("Comma-separated tags; replaces existing tags"),
            "note_attributes": _arr(
                "Extra details as [{name, value}]; replaces existing ones"
            ),
            "shipping_address": _obj("New shipping address object"),
            "buyer_accepts_marketing": _bool(
                "Whether the customer accepts marketing email"
            ),
        },
        ["order_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_order",
        "Delete an order. Only cancelled or archived orders can be deleted.",
        ["write_orders"],
        {"order_id": _order_ref()},
        ["order_id"],
        destructive=True,
    ),
    _cap(
        "shopify.close_order",
        "Close (archive) an order.",
        ["write_orders"],
        {"order_id": _order_ref()},
        ["order_id"],
        destructive=True,
    ),
    _cap(
        "shopify.reopen_order",
        "Reopen a closed order.",
        ["write_orders"],
        {"order_id": _order_ref()},
        ["order_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_order_transactions",
        "List the payment transactions of an order.",
        ["read_orders"],
        {
            "order_id": _order_ref(),
            "since_id": _since_id_prop(),
            "in_shop_currency": _in_shop_currency(),
        },
        ["order_id"],
    ),
    _cap(
        "shopify.get_order_transaction",
        "Get one payment transaction of an order.",
        ["read_orders"],
        {
            "order_id": _order_ref(),
            "transaction_id": _id_prop("Transaction ID from list_order_transactions"),
            "in_shop_currency": _in_shop_currency(),
        },
        ["order_id", "transaction_id"],
    ),
    _cap(
        "shopify.count_order_transactions",
        "Count the payment transactions of an order.",
        ["read_orders"],
        {"order_id": _order_ref()},
        ["order_id"],
    ),
    _cap(
        "shopify.create_order_transaction",
        "Capture, void, or refund payment on an order (money-mover). No idempotency key.",
        ["write_orders"],
        {
            "order_id": _order_ref(),
            "kind": _enum(
                "Transaction type",
                ["authorization", "capture", "sale", "void", "refund"],
            ),
            "amount": _str(
                "Amount as a decimal string; omit to capture the full amount"
            ),
            "currency": _str("Three-letter ISO 4217 currency code"),
            "parent_id": _id_prop(
                "Transaction ID from list_order_transactions to act on"
            ),
            "gateway": _str("Payment gateway name, for example manual"),
            "source": _str("Set to external for payments taken outside Shopify"),
            "test": _bool("Whether this is a test transaction"),
        },
        ["order_id", "kind"],
        destructive=True,
    ),
    _cap(
        "shopify.list_order_refunds",
        "List an order's refunds with refunded line items, transactions, and adjustments.",
        ["read_orders"],
        _paged("refunds", order_id=_order_ref(), in_shop_currency=_in_shop_currency()),
        ["order_id"],
    ),
    _cap(
        "shopify.get_order_refund",
        "Get one refund of an order with its line items, transactions, and duties.",
        ["read_orders"],
        {
            "order_id": _order_ref(),
            "refund_id": _id_prop("Refund ID from list_order_refunds"),
            "in_shop_currency": _in_shop_currency(),
        },
        ["order_id", "refund_id"],
    ),
    _cap(
        "shopify.calculate_refund",
        "Preview the transactions a refund would need. Nothing is refunded.",
        ["write_orders"],
        {
            "order_id": _order_ref(),
            "currency": _str("Three-letter ISO 4217 currency code"),
            "shipping": _obj("Shipping to refund as {full_refund} or {amount}"),
            "refund_line_items": _arr(
                "Items as {line_item_id, quantity, restock_type, location_id}"
            ),
            "refund_duties": _arr("Duties to refund as {duty_id, refund_type}"),
        },
        ["order_id"],
    ),
    _cap(
        "shopify.list_abandoned_checkouts",
        "List checkouts customers left without paying, with cart contents and recovery URL.",
        ["read_orders"],
        _paged(
            "checkouts",
            since_id=_since_id_prop(),
            status=_enum("Checkout status filter", ["open", "closed"]),
            **_created_props("checkouts"),
            **_updated_props("checkouts"),
        ),
    ),
    _cap(
        "shopify.count_abandoned_checkouts",
        "Count abandoned checkouts, filtered by status or created and updated dates.",
        ["read_orders"],
        {
            "since_id": _since_id_prop(),
            "status": _enum("Checkout status filter", ["open", "closed"]),
            **_created_props("checkouts"),
            **_updated_props("checkouts"),
        },
    ),
    _cap(
        "shopify.list_tender_transactions",
        "List tender transactions: money taken or returned across all orders.",
        ["read_orders"],
        _paged(
            "tender transactions",
            since_id=_since_id_prop(),
            processed_at=_datetime("Only transactions processed at this exact time"),
            **_date_range_props("processed_at", "transactions"),
            order=_enum(
                "Sort by processing time", ["processed_at ASC", "processed_at DESC"]
            ),
        ),
    ),
    _cap(
        "shopify.list_draft_orders",
        "List draft orders with line items and totals, filtered by status, IDs, or dates.",
        ["read_draft_orders"],
        _paged(
            "draft orders",
            ids=_ids("Only these draft order IDs"),
            status=_enum("Draft order status", ["open", "invoice_sent", "completed"]),
            since_id=_since_id_prop(),
            **_updated_props("draft orders"),
        ),
    ),
    _cap(
        "shopify.get_draft_order",
        "Get a draft order with line items, customer, totals, and invoice URL.",
        ["read_draft_orders"],
        {"draft_order_id": _draft_order_ref()},
        ["draft_order_id"],
    ),
    _cap(
        "shopify.count_draft_orders",
        "Count draft orders, filtered by status or update dates.",
        ["read_draft_orders"],
        {
            "status": _enum(
                "Draft order status", ["open", "invoice_sent", "completed"]
            ),
            "since_id": _since_id_prop(),
            **_updated_props("draft orders"),
        },
    ),
    _cap(
        "shopify.create_draft_order",
        "Create a draft order that can be invoiced or completed later.",
        ["write_draft_orders"],
        _draft_order_props(),
        ["line_items"],
        destructive=True,
    ),
    _cap(
        "shopify.update_draft_order",
        "Update an open draft order. Sending line_items replaces them.",
        ["write_draft_orders"],
        {"draft_order_id": _draft_order_ref(), **_draft_order_props()},
        ["draft_order_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_draft_order",
        "Delete a draft order permanently.",
        ["write_draft_orders"],
        {"draft_order_id": _draft_order_ref()},
        ["draft_order_id"],
        destructive=True,
    ),
    _cap(
        "shopify.complete_draft_order",
        "Turn a draft order into a real order, marked paid or payment pending.",
        ["write_draft_orders"],
        {
            "draft_order_id": _draft_order_ref(),
            "payment_pending": _bool("Mark payment as pending instead of paid"),
        },
        ["draft_order_id"],
        destructive=True,
    ),
    _cap(
        "shopify.send_draft_order_invoice",
        "Email the customer an invoice with a checkout link for a draft order.",
        ["write_draft_orders"],
        {"draft_order_id": _draft_order_ref(), **_invite_props("draft order")},
        ["draft_order_id"],
        destructive=True,
    ),
]


def _fo_line_items():
    return _arr("Line items as [{id, quantity}] with IDs from the fulfillment order")


def _service_props():
    return {
        "name": _str("Display name of the fulfillment service"),
        "callback_url": _str("HTTPS URL Shopify calls for stock and tracking"),
        "inventory_management": _bool("Whether the service tracks stock levels"),
        "tracking_support": _bool("Whether the service provides tracking numbers"),
        "requires_shipping_method": _bool("Whether orders need a shipping method"),
        "fulfillment_orders_opt_in": _bool(
            "Whether the service uses fulfillment orders"
        ),
        "permits_sku_sharing": _bool("Whether other services may stock the same SKUs"),
        "format": _enum("Payload format for callbacks", ["json"]),
    }


def _carrier_props():
    return {
        "name": _str("Carrier name shown at checkout"),
        "callback_url": _str("HTTPS URL Shopify calls for shipping rates"),
        "service_discovery": _bool("Whether the carrier offers rates for any address"),
        "active": _bool("Whether the carrier service is in use"),
    }


def _fulfillment_service_ref():
    return _id_prop(
        "Fulfillment service ID from list_fulfillment_services",
        "shopify.list_fulfillment_services",
        "fulfillment_services",
    )


def _carrier_service_ref():
    return _id_prop(
        "Carrier service ID from list_carrier_services",
        "shopify.list_carrier_services",
        "carrier_services",
    )


def _event_ref():
    return _id_prop("Fulfillment event ID from list_fulfillment_events")


CAPABILITIES += [
    _cap(
        "shopify.list_order_fulfillment_orders",
        "List the fulfillment orders of an order: what ships from where.",
        ["read_merchant_managed_fulfillment_orders"],
        {"order_id": _order_ref()},
        ["order_id"],
    ),
    _cap(
        "shopify.get_fulfillment_order",
        "Get a fulfillment order with its location, status, holds, and line items.",
        ["read_merchant_managed_fulfillment_orders"],
        {"fulfillment_order_id": _fulfillment_order_ref()},
        ["fulfillment_order_id"],
    ),
    _cap(
        "shopify.cancel_fulfillment_order",
        "Cancel a fulfillment order. Shopify creates a replacement for unfulfilled items.",
        ["write_merchant_managed_fulfillment_orders"],
        {"fulfillment_order_id": _fulfillment_order_ref()},
        ["fulfillment_order_id"],
        destructive=True,
    ),
    _cap(
        "shopify.hold_fulfillment_order",
        "Put a fulfillment order on hold so it cannot be fulfilled.",
        ["write_merchant_managed_fulfillment_orders"],
        {
            "fulfillment_order_id": _fulfillment_order_ref(),
            "reason": _enum(
                "Why the order is held",
                [
                    "awaiting_payment",
                    "high_risk_of_fraud",
                    "incorrect_address",
                    "inventory_out_of_stock",
                    "other",
                ],
            ),
            "reason_notes": _str("Extra detail about the hold"),
            "notify_merchant": _bool("Notify the merchant about the hold"),
            "fulfillment_order_line_items": _fo_line_items(),
        },
        ["fulfillment_order_id", "reason"],
        destructive=True,
    ),
    _cap(
        "shopify.release_fulfillment_order_hold",
        "Release the holds on a fulfillment order so it can be fulfilled.",
        ["write_merchant_managed_fulfillment_orders"],
        {"fulfillment_order_id": _fulfillment_order_ref()},
        ["fulfillment_order_id"],
        destructive=True,
    ),
    _cap(
        "shopify.move_fulfillment_order",
        "Move a fulfillment order to ship from a different location.",
        ["write_merchant_managed_fulfillment_orders"],
        {
            "fulfillment_order_id": _fulfillment_order_ref(),
            "new_location_id": _location_id_prop(
                "Location ID from list_fulfillment_order_move_locations"
            ),
            "fulfillment_order_line_items": _fo_line_items(),
        },
        ["fulfillment_order_id", "new_location_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_fulfillment_order_move_locations",
        "List the locations a fulfillment order can be moved to.",
        ["read_merchant_managed_fulfillment_orders"],
        {"fulfillment_order_id": _fulfillment_order_ref()},
        ["fulfillment_order_id"],
    ),
    _cap(
        "shopify.open_fulfillment_order",
        "Mark a scheduled fulfillment order as ready to fulfill.",
        ["write_merchant_managed_fulfillment_orders"],
        {"fulfillment_order_id": _fulfillment_order_ref()},
        ["fulfillment_order_id"],
        destructive=True,
    ),
    _cap(
        "shopify.reschedule_fulfillment_order",
        "Change when a scheduled fulfillment order becomes ready to fulfill.",
        ["write_merchant_managed_fulfillment_orders"],
        {
            "fulfillment_order_id": _fulfillment_order_ref(),
            "new_fulfill_at": _datetime("ISO 8601 time the order becomes ready"),
        },
        ["fulfillment_order_id", "new_fulfill_at"],
        destructive=True,
    ),
    _cap(
        "shopify.set_fulfillment_orders_deadline",
        "Set the ship-by deadline for one or more fulfillment orders.",
        ["write_merchant_managed_fulfillment_orders"],
        {
            "fulfillment_order_ids": _ids(
                "Fulfillment order IDs from list_order_fulfillment_orders"
            ),
            "fulfillment_deadline": _datetime("ISO 8601 ship-by time"),
        },
        ["fulfillment_order_ids", "fulfillment_deadline"],
        destructive=True,
    ),
    _cap(
        "shopify.list_order_fulfillments",
        "List the fulfillments (shipments) of an order.",
        ["read_orders"],
        _paged(
            "fulfillments",
            order_id=_order_ref(),
            since_id=_since_id_prop(),
            **_created_props("fulfillments"),
            **_updated_props("fulfillments"),
        ),
        ["order_id"],
    ),
    _cap(
        "shopify.get_order_fulfillment",
        "Get one fulfillment of an order with tracking details and shipped line items.",
        ["read_orders"],
        {"order_id": _order_ref(), "fulfillment_id": _fulfillment_ref()},
        ["order_id", "fulfillment_id"],
    ),
    _cap(
        "shopify.count_order_fulfillments",
        "Count an order's fulfillments, filtered by created and updated dates.",
        ["read_orders"],
        {
            "order_id": _order_ref(),
            **_created_props("fulfillments"),
            **_updated_props("fulfillments"),
        },
        ["order_id"],
    ),
    _cap(
        "shopify.list_fulfillment_order_fulfillments",
        "List the fulfillments created for a fulfillment order.",
        ["read_orders"],
        {"fulfillment_order_id": _fulfillment_order_ref()},
        ["fulfillment_order_id"],
    ),
    _cap(
        "shopify.update_fulfillment_tracking",
        "Change the tracking number, URL, or carrier of a fulfillment.",
        ["write_merchant_managed_fulfillment_orders"],
        {
            "fulfillment_id": _fulfillment_ref(),
            "tracking_info": _obj("Tracking as {number, url, company}"),
            "notify_customer": _bool("Email the customer the new tracking details"),
        },
        ["fulfillment_id", "tracking_info"],
        destructive=True,
    ),
    _cap(
        "shopify.list_fulfillment_events",
        "List the tracking events of a fulfillment.",
        ["read_orders"],
        {"order_id": _order_ref(), "fulfillment_id": _fulfillment_ref()},
        ["order_id", "fulfillment_id"],
    ),
    _cap(
        "shopify.get_fulfillment_event",
        "Get one tracking event of a fulfillment.",
        ["read_orders"],
        {
            "order_id": _order_ref(),
            "fulfillment_id": _fulfillment_ref(),
            "event_id": _event_ref(),
        },
        ["order_id", "fulfillment_id", "event_id"],
    ),
    _cap(
        "shopify.create_fulfillment_event",
        "Record a tracking event, such as in transit or delivered, on a fulfillment.",
        ["write_fulfillments"],
        {
            "order_id": _order_ref(),
            "fulfillment_id": _fulfillment_ref(),
            "status": _enum(
                "Shipment status",
                [
                    "label_printed",
                    "label_purchased",
                    "attempted_delivery",
                    "ready_for_pickup",
                    "confirmed",
                    "in_transit",
                    "out_for_delivery",
                    "delayed",
                    "delivered",
                    "failure",
                    "carrier_picked_up",
                ],
            ),
            "message": _str("Free-text message about the event"),
            "happened_at": _datetime("ISO 8601 time the event happened"),
            "estimated_delivery_at": _datetime("ISO 8601 estimated delivery time"),
            "address1": _str("Street address where the event happened"),
            "city": _str("City where the event happened"),
            "province": _str("Province or state where the event happened"),
            "country": _str("Country where the event happened"),
            "zip": _str("Postal code where the event happened"),
            "latitude": {"type": "number", "description": "Latitude of the event"},
            "longitude": {"type": "number", "description": "Longitude of the event"},
        },
        ["order_id", "fulfillment_id", "status"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_fulfillment_event",
        "Delete a tracking event from a fulfillment.",
        ["write_fulfillments"],
        {
            "order_id": _order_ref(),
            "fulfillment_id": _fulfillment_ref(),
            "event_id": _event_ref(),
        },
        ["order_id", "fulfillment_id", "event_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_fulfillment_services",
        "List fulfillment services registered on the store.",
        ["read_fulfillments"],
        {
            "scope": _enum(
                "current_client for this app's services, all for every service",
                ["current_client", "all"],
            )
        },
    ),
    _cap(
        "shopify.get_fulfillment_service",
        "Get a fulfillment service with its callback URL and inventory settings.",
        ["read_fulfillments"],
        {"fulfillment_service_id": _fulfillment_service_ref()},
        ["fulfillment_service_id"],
    ),
    _cap(
        "shopify.create_fulfillment_service",
        "Register a fulfillment service. Shopify creates a location for it.",
        ["write_fulfillments"],
        _service_props(),
        ["name", "callback_url"],
        destructive=True,
    ),
    _cap(
        "shopify.update_fulfillment_service",
        "Change a fulfillment service's name, callback URL, or tracking and stock settings.",
        ["write_fulfillments"],
        {"fulfillment_service_id": _fulfillment_service_ref(), **_service_props()},
        ["fulfillment_service_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_fulfillment_service",
        "Remove a fulfillment service and its location.",
        ["write_fulfillments"],
        {"fulfillment_service_id": _fulfillment_service_ref()},
        ["fulfillment_service_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_carrier_services",
        "List carrier services that supply live shipping rates.",
        ["read_shipping"],
    ),
    _cap(
        "shopify.get_carrier_service",
        "Get a carrier service with its rate callback URL and active state.",
        ["read_shipping"],
        {"carrier_service_id": _carrier_service_ref()},
        ["carrier_service_id"],
    ),
    _cap(
        "shopify.create_carrier_service",
        "Register a carrier service that returns shipping rates at checkout.",
        ["write_shipping"],
        _carrier_props(),
        ["name", "callback_url"],
        destructive=True,
    ),
    _cap(
        "shopify.update_carrier_service",
        "Change a carrier service's name or rate callback URL, or turn it on or off.",
        ["write_shipping"],
        {"carrier_service_id": _carrier_service_ref(), **_carrier_props()},
        ["carrier_service_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_carrier_service",
        "Remove a carrier service.",
        ["write_shipping"],
        {"carrier_service_id": _carrier_service_ref()},
        ["carrier_service_id"],
        destructive=True,
    ),
]


def _customer_props():
    return {
        "first_name": _str("First name"),
        "last_name": _str("Last name"),
        "email": _str("Email address; must be unique in the store"),
        "phone": _str("Phone number in E.164 format; must be unique in the store"),
        "tags": _str("Comma-separated tags; replaces existing tags"),
        "note": _str("Internal note about the customer"),
        "verified_email": _bool("Whether the email is already verified"),
        "tax_exempt": _bool("Whether the customer is exempt from taxes"),
        "addresses": _arr("Addresses as address objects; first is the default"),
        "email_marketing_consent": _obj(
            "Consent as {state, opt_in_level, consent_updated_at}"
        ),
        "sms_marketing_consent": _obj(
            "Consent as {state, opt_in_level, consent_updated_at}"
        ),
    }


def _address_ref():
    return _id_prop("Address ID from list_customer_addresses")


CAPABILITIES += [
    _cap(
        "shopify.search_customers",
        "Search customers with Shopify query syntax, for example email:bob@example.com.",
        ["read_customers"],
        _paged(
            "customers",
            query=_str("Search text, for example country:Canada or a name"),
            order=_str(
                "Field and direction to sort by, for example last_order_date DESC"
            ),
        ),
    ),
    _cap(
        "shopify.count_customers",
        "Count customers, filtered by created and updated dates.",
        ["read_customers"],
        {**_created_props("customers"), **_updated_props("customers")},
    ),
    _cap(
        "shopify.create_customer",
        "Create a customer with contact details, addresses, and marketing consent.",
        ["write_customers"],
        {
            **_customer_props(),
            "send_email_welcome": _bool("Send the customer a welcome email"),
        },
        destructive=True,
    ),
    _cap(
        "shopify.update_customer",
        "Update a customer. Only sent fields change.",
        ["write_customers"],
        {"customer_id": _customer_ref(), **_customer_props()},
        ["customer_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_customer",
        "Delete a customer. Customers with orders cannot be deleted.",
        ["write_customers"],
        {"customer_id": _customer_ref()},
        ["customer_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_customer_orders",
        "List one customer's orders, optionally filtered by order status.",
        ["read_customers", "read_orders"],
        _paged(
            "orders",
            customer_id=_customer_ref(),
            status=_enum("Order status filter; open by default", _ORDER_STATUS),
        ),
        ["customer_id"],
    ),
    _cap(
        "shopify.send_customer_invite",
        "Email a customer an invite to create their store account.",
        ["write_customers"],
        {"customer_id": _customer_ref(), **_invite_props("customer")},
        ["customer_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_customer_addresses",
        "List a customer's saved addresses, including which one is the default.",
        ["read_customers"],
        _paged("addresses", customer_id=_customer_ref()),
        ["customer_id"],
    ),
    _cap(
        "shopify.get_customer_address",
        "Get one saved address of a customer.",
        ["read_customers"],
        {"customer_id": _customer_ref(), "address_id": _address_ref()},
        ["customer_id", "address_id"],
    ),
    _cap(
        "shopify.create_customer_address",
        "Add an address to a customer.",
        ["write_customers"],
        {"customer_id": _customer_ref(), **_address_props()},
        ["customer_id"],
        destructive=True,
    ),
    _cap(
        "shopify.update_customer_address",
        "Change the fields of one saved customer address.",
        ["write_customers"],
        {
            "customer_id": _customer_ref(),
            "address_id": _address_ref(),
            **_address_props(),
        },
        ["customer_id", "address_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_customer_address",
        "Delete an address from a customer. The default address cannot be deleted.",
        ["write_customers"],
        {"customer_id": _customer_ref(), "address_id": _address_ref()},
        ["customer_id", "address_id"],
        destructive=True,
    ),
    _cap(
        "shopify.bulk_delete_customer_addresses",
        "Delete several addresses from a customer at once.",
        ["write_customers"],
        {
            "customer_id": _customer_ref(),
            "address_ids": _ids("Address IDs from list_customer_addresses"),
        },
        ["customer_id", "address_ids"],
        destructive=True,
    ),
    _cap(
        "shopify.set_default_customer_address",
        "Make an address the customer's default address.",
        ["write_customers"],
        {"customer_id": _customer_ref(), "address_id": _address_ref()},
        ["customer_id", "address_id"],
        destructive=True,
    ),
]


def _range(description):
    return _obj(description)


def _price_rule_props():
    return {
        "title": _str(
            "Internal name of the price rule; also the code when using one code"
        ),
        "target_type": _enum(
            "What the discount applies to", ["line_item", "shipping_line"]
        ),
        "target_selection": _enum(
            "all items, or only the entitled ones", ["all", "entitled"]
        ),
        "allocation_method": _enum(
            "Spread across items or apply to each item", ["across", "each"]
        ),
        "value_type": _enum(
            "Fixed amount or percentage", ["fixed_amount", "percentage"]
        ),
        "value": _str("Negative decimal string, for example -10.0"),
        "customer_selection": _enum(
            "Who can use it: everyone or prerequisite customers",
            ["all", "prerequisite"],
        ),
        "starts_at": _datetime("ISO 8601 time the rule starts"),
        "ends_at": _datetime("ISO 8601 time the rule ends; never when omitted"),
        "once_per_customer": _bool("Limit each customer to one use"),
        "usage_limit": _int("Total number of uses allowed"),
        "allocation_limit": _int(
            "Times the discount applies per order for buy X get Y"
        ),
        "entitled_product_ids": _ids(
            "Product IDs from list_products the discount applies to"
        ),
        "entitled_variant_ids": _ids("Variant IDs the discount applies to"),
        "entitled_collection_ids": _ids("Collection IDs the discount applies to"),
        "entitled_country_ids": _ids(
            "Country IDs from list_countries for shipping discounts"
        ),
        "prerequisite_product_ids": _ids("Product IDs that must be in the cart"),
        "prerequisite_variant_ids": _ids("Variant IDs that must be in the cart"),
        "prerequisite_collection_ids": _ids("Collection IDs that must be in the cart"),
        "prerequisite_customer_ids": _ids(
            "Customer IDs from list_customers allowed to use it"
        ),
        "customer_segment_prerequisite_ids": _ids(
            "Customer segment IDs allowed to use it"
        ),
        "prerequisite_subtotal_range": _range(
            "Minimum subtotal as {greater_than_or_equal_to}"
        ),
        "prerequisite_quantity_range": _range(
            "Minimum item count as {greater_than_or_equal_to}"
        ),
        "prerequisite_shipping_price_range": _range(
            "Maximum shipping as {less_than_or_equal_to}"
        ),
        "prerequisite_to_entitlement_quantity_ratio": _range(
            "Buy X get Y ratio as {prerequisite_quantity, entitled_quantity}"
        ),
        "prerequisite_to_entitlement_purchase": _range(
            "Buy X get Y minimum spend as {prerequisite_amount}"
        ),
    }


def _discount_code_ref():
    return _id_prop("Discount code ID from list_discount_codes")


def _batch_ref():
    return _id_prop("Batch ID from create_discount_code_batch")


CAPABILITIES += [
    _cap(
        "shopify.list_price_rules",
        "List price rules, the settings behind discount codes.",
        ["read_price_rules"],
        _paged(
            "price rules",
            since_id=_since_id_prop(),
            **_created_props("price rules"),
            **_updated_props("price rules"),
            **_date_range_props("starts_at", "price rules"),
            **_date_range_props("ends_at", "price rules"),
            times_used=_int("Only price rules used exactly this many times"),
        ),
    ),
    _cap(
        "shopify.get_price_rule",
        "Get a price rule with its value, target, eligibility, and usage limits.",
        ["read_price_rules"],
        {"price_rule_id": _price_rule_ref()},
        ["price_rule_id"],
    ),
    _cap(
        "shopify.count_price_rules",
        "Count all price rules in the store.",
        ["read_price_rules"],
    ),
    _cap(
        "shopify.create_price_rule",
        "Create a price rule. Add codes to it with create_discount_code.",
        ["write_price_rules"],
        _price_rule_props(),
        [
            "title",
            "target_type",
            "target_selection",
            "allocation_method",
            "value_type",
            "value",
            "customer_selection",
            "starts_at",
        ],
        destructive=True,
    ),
    _cap(
        "shopify.update_price_rule",
        "Update a price rule. Only sent fields change.",
        ["write_price_rules"],
        {"price_rule_id": _price_rule_ref(), **_price_rule_props()},
        ["price_rule_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_price_rule",
        "Delete a price rule and all of its discount codes.",
        ["write_price_rules"],
        {"price_rule_id": _price_rule_ref()},
        ["price_rule_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_discount_codes",
        "List the discount codes of a price rule.",
        ["read_price_rules"],
        _paged("discount codes", price_rule_id=_price_rule_ref()),
        ["price_rule_id"],
    ),
    _cap(
        "shopify.get_discount_code",
        "Get one discount code of a price rule.",
        ["read_price_rules"],
        {"price_rule_id": _price_rule_ref(), "discount_code_id": _discount_code_ref()},
        ["price_rule_id", "discount_code_id"],
    ),
    _cap(
        "shopify.count_discount_codes",
        "Count discount codes across the store.",
        ["read_price_rules"],
        {
            "times_used": _int("Only codes used exactly this many times"),
            "times_used_min": _int("Only codes used at least this many times"),
            "times_used_max": _int("Only codes used at most this many times"),
        },
    ),
    _cap(
        "shopify.create_discount_code",
        "Add a discount code to a price rule.",
        ["write_price_rules"],
        {
            "price_rule_id": _price_rule_ref(),
            "code": _str("Code text customers enter at checkout"),
        },
        ["price_rule_id", "code"],
        destructive=True,
    ),
    _cap(
        "shopify.update_discount_code",
        "Change the text of a discount code.",
        ["write_price_rules"],
        {
            "price_rule_id": _price_rule_ref(),
            "discount_code_id": _discount_code_ref(),
            "code": _str("New code text"),
        },
        ["price_rule_id", "discount_code_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_discount_code",
        "Delete one code from a price rule; the price rule stays.",
        ["write_price_rules"],
        {"price_rule_id": _price_rule_ref(), "discount_code_id": _discount_code_ref()},
        ["price_rule_id", "discount_code_id"],
        destructive=True,
    ),
    _cap(
        "shopify.create_discount_code_batch",
        "Start a background job that adds up to 100 discount codes to a price rule.",
        ["write_price_rules"],
        {
            "price_rule_id": _price_rule_ref(),
            "discount_codes": _arr("Codes to add as [{code}]", {"type": "object"}),
        },
        ["price_rule_id", "discount_codes"],
        destructive=True,
    ),
    _cap(
        "shopify.get_discount_code_batch",
        "Get the status of a discount code batch job.",
        ["read_price_rules"],
        {"price_rule_id": _price_rule_ref(), "batch_id": _batch_ref()},
        ["price_rule_id", "batch_id"],
    ),
    _cap(
        "shopify.list_discount_code_batch_codes",
        "List the codes a batch job created, with any per-code errors.",
        ["read_price_rules"],
        {"price_rule_id": _price_rule_ref(), "batch_id": _batch_ref()},
        ["price_rule_id", "batch_id"],
    ),
]


def _page_ref():
    return _id_prop("Page ID from list_pages", "shopify.list_pages", "pages", "title")


def _blog_ref():
    return _id_prop("Blog ID from list_blogs", "shopify.list_blogs", "blogs", "title")


def _article_ref():
    return _id_prop("Article ID from list_articles")


def _comment_ref():
    return _id_prop(
        "Comment ID from list_comments", "shopify.list_comments", "comments", "author"
    )


def _redirect_ref():
    return _id_prop(
        "Redirect ID from list_redirects", "shopify.list_redirects", "redirects", "path"
    )


def _script_tag_ref():
    return _id_prop(
        "Script tag ID from list_script_tags",
        "shopify.list_script_tags",
        "script_tags",
        "src",
    )


def _theme_ref():
    return _id_prop("Theme ID from list_themes", "shopify.list_themes", "themes")


def _content_filters(noun):
    return {
        **_created_props(noun),
        **_updated_props(noun),
        **_published_props(noun),
    }


def _page_props():
    return {
        "title": _str("Page title"),
        "body_html": _str("HTML content of the page"),
        "handle": _str("URL handle; generated from the title when omitted"),
        "author": _str("Author name shown on the page"),
        "published": _bool("Whether the page is visible on the online store"),
        "published_at": _datetime("ISO 8601 time the page was or will be published"),
        "template_suffix": _str("Theme template suffix, for example contact"),
    }


def _blog_props():
    return {
        "title": _str("Blog title"),
        "handle": _str("URL handle; generated from the title when omitted"),
        "commentable": _enum("Comment policy", ["no", "moderate", "yes"]),
        "template_suffix": _str("Theme template suffix"),
        "tags": _str("Comma-separated tags"),
    }


def _article_props():
    return {
        "title": _str("Article title"),
        "author": _str("Author name"),
        "body_html": _str("HTML content of the article"),
        "summary_html": _str("HTML summary shown on the blog page"),
        "tags": _str("Comma-separated tags"),
        "handle": _str("URL handle; generated from the title when omitted"),
        "published": _bool("Whether the article is visible on the online store"),
        "published_at": _datetime("ISO 8601 time the article was or will be published"),
        "image": _obj("Article image as {src, alt} or {attachment, alt}"),
        "template_suffix": _str("Theme template suffix"),
    }


def _comment_props():
    return {
        "body": _str("Comment text in Markdown"),
        "body_html": _str("Comment text in HTML"),
        "author": _str("Name of the commenter"),
        "email": _str("Email of the commenter"),
        "ip": _str("IP address the comment came from"),
        "published_at": _datetime("ISO 8601 time the comment was published"),
    }


def _comment_moderation(action, description):
    return _cap(
        f"shopify.{action}_comment",
        description,
        ["write_content"],
        {"comment_id": _comment_ref()},
        ["comment_id"],
        destructive=True,
    )


def _script_tag_props():
    return {
        "src": _str("HTTPS URL of the script to load"),
        "event": _enum("When the script loads", ["onload"]),
        "display_scope": _enum(
            "Pages where the script loads", ["online_store", "order_status", "all"]
        ),
        "cache": _bool("Whether the storefront may cache the script"),
    }


def _comment_filters():
    return {
        "blog_id": _id_prop("Only comments on this blog ID from list_blogs"),
        "article_id": _id_prop("Only comments on this article ID from list_articles"),
        "status": _enum("Comment status", ["pending", "published", "unapproved"]),
        **_content_filters("comments"),
    }


CAPABILITIES += [
    _cap(
        "shopify.list_pages",
        "List online store pages.",
        ["read_content"],
        _paged(
            "pages",
            title=_str("Only pages with this exact title"),
            handle=_str("Only pages with this handle"),
            since_id=_since_id_prop(),
            **_content_filters("pages"),
        ),
    ),
    _cap(
        "shopify.get_page",
        "Get an online store page by ID.",
        ["read_content"],
        {"page_id": _page_ref()},
        ["page_id"],
    ),
    _cap(
        "shopify.count_pages",
        "Count online store pages.",
        ["read_content"],
        {
            "title": _str("Only pages with this exact title"),
            **_content_filters("pages"),
        },
    ),
    _cap(
        "shopify.create_page",
        "Create an online store page.",
        ["write_content"],
        _page_props(),
        ["title"],
        destructive=True,
    ),
    _cap(
        "shopify.update_page",
        "Update an online store page. Only sent fields change.",
        ["write_content"],
        {"page_id": _page_ref(), **_page_props()},
        ["page_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_page",
        "Delete an online store page.",
        ["write_content"],
        {"page_id": _page_ref()},
        ["page_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_blogs",
        "List the store's blogs with handle and comment settings, optionally by handle.",
        ["read_content"],
        _paged(
            "blogs",
            handle=_str("Only the blog with this handle"),
            since_id=_since_id_prop(),
        ),
    ),
    _cap(
        "shopify.get_blog",
        "Get a blog with its handle, tags, and comment settings.",
        ["read_content"],
        {"blog_id": _blog_ref()},
        ["blog_id"],
    ),
    _cap("shopify.count_blogs", "Count the store's blogs.", ["read_content"]),
    _cap(
        "shopify.create_blog",
        "Create a blog with a title, handle, tags, and comment setting.",
        ["write_content"],
        _blog_props(),
        ["title"],
        destructive=True,
    ),
    _cap(
        "shopify.update_blog",
        "Update a blog. Only sent fields change.",
        ["write_content"],
        {"blog_id": _blog_ref(), **_blog_props()},
        ["blog_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_blog",
        "Delete a blog and all of its articles.",
        ["write_content"],
        {"blog_id": _blog_ref()},
        ["blog_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_articles",
        "List the articles of a blog.",
        ["read_content"],
        _paged(
            "articles",
            blog_id=_blog_ref(),
            author=_str("Only articles by this author"),
            handle=_str("Only the article with this handle"),
            tag=_str("Only articles with this tag"),
            since_id=_since_id_prop(),
            **_content_filters("articles"),
        ),
        ["blog_id"],
    ),
    _cap(
        "shopify.get_article",
        "Get one article of a blog.",
        ["read_content"],
        {"blog_id": _blog_ref(), "article_id": _article_ref()},
        ["blog_id", "article_id"],
    ),
    _cap(
        "shopify.count_articles",
        "Count the articles of a blog.",
        ["read_content"],
        {"blog_id": _blog_ref(), **_content_filters("articles")},
        ["blog_id"],
    ),
    _cap(
        "shopify.create_article",
        "Create an article in a blog.",
        ["write_content"],
        {"blog_id": _blog_ref(), **_article_props()},
        ["blog_id", "title"],
        destructive=True,
    ),
    _cap(
        "shopify.update_article",
        "Update an article. Only sent fields change.",
        ["write_content"],
        {"blog_id": _blog_ref(), "article_id": _article_ref(), **_article_props()},
        ["blog_id", "article_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_article",
        "Delete an article from a blog permanently.",
        ["write_content"],
        {"blog_id": _blog_ref(), "article_id": _article_ref()},
        ["blog_id", "article_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_article_authors",
        "List the names of all article authors.",
        ["read_content"],
    ),
    _cap(
        "shopify.list_article_tags",
        "List the tags used on articles across all blogs.",
        ["read_content"],
        {
            "limit": _int("Maximum number of tags to return"),
            "popular": _bool("Sort tags by how often they are used"),
        },
    ),
    _cap(
        "shopify.list_comments",
        "List blog comments.",
        ["read_content"],
        _paged("comments", since_id=_since_id_prop(), **_comment_filters()),
    ),
    _cap(
        "shopify.get_comment",
        "Get a blog comment by ID.",
        ["read_content"],
        {"comment_id": _comment_ref()},
        ["comment_id"],
    ),
    _cap(
        "shopify.count_comments",
        "Count blog comments.",
        ["read_content"],
        _comment_filters(),
    ),
    _cap(
        "shopify.create_comment",
        "Post a comment on an article.",
        ["write_content"],
        {
            "blog_id": _blog_ref(),
            "article_id": _article_ref(),
            **_comment_props(),
        },
        ["blog_id", "article_id", "body", "author", "email"],
        destructive=True,
    ),
    _cap(
        "shopify.update_comment",
        "Edit a blog comment.",
        ["write_content"],
        {"comment_id": _comment_ref(), **_comment_props()},
        ["comment_id"],
        destructive=True,
    ),
    _comment_moderation("spam", "Mark a blog comment as spam."),
    _comment_moderation("not_spam", "Mark a blog comment as not spam."),
    _comment_moderation("approve", "Approve a blog comment so it is published."),
    _comment_moderation("remove", "Hide a blog comment from the storefront."),
    _comment_moderation("restore", "Restore a removed blog comment."),
    _cap(
        "shopify.list_redirects",
        "List URL redirects on the online store.",
        ["read_content"],
        _paged(
            "redirects",
            path=_str("Only redirects from this path"),
            target=_str("Only redirects to this target"),
            since_id=_since_id_prop(),
        ),
    ),
    _cap(
        "shopify.get_redirect",
        "Get a URL redirect by ID.",
        ["read_content"],
        {"redirect_id": _redirect_ref()},
        ["redirect_id"],
    ),
    _cap(
        "shopify.count_redirects",
        "Count URL redirects.",
        ["read_content"],
        {
            "path": _str("Only redirects from this path"),
            "target": _str("Only redirects to this target"),
        },
    ),
    _cap(
        "shopify.create_redirect",
        "Create a URL redirect, for example /old-page to /pages/new.",
        ["write_content"],
        {
            "path": _str("Old path to redirect from, for example /old-page"),
            "target": _str("Path or full URL to redirect to"),
        },
        ["path", "target"],
        destructive=True,
    ),
    _cap(
        "shopify.update_redirect",
        "Change the path or target of a URL redirect.",
        ["write_content"],
        {
            "redirect_id": _redirect_ref(),
            "path": _str("New path to redirect from"),
            "target": _str("New path or full URL to redirect to"),
        },
        ["redirect_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_redirect",
        "Delete a URL redirect.",
        ["write_content"],
        {"redirect_id": _redirect_ref()},
        ["redirect_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_script_tags",
        "List script tags loaded on the storefront.",
        ["read_script_tags"],
        _paged(
            "script tags",
            src=_str("Only script tags with this source URL"),
            since_id=_since_id_prop(),
            **_created_props("script tags"),
            **_updated_props("script tags"),
        ),
    ),
    _cap(
        "shopify.get_script_tag",
        "Get a storefront script tag with its source URL and display scope.",
        ["read_script_tags"],
        {"script_tag_id": _script_tag_ref()},
        ["script_tag_id"],
    ),
    _cap(
        "shopify.count_script_tags",
        "Count storefront script tags, optionally only those with a given source URL.",
        ["read_script_tags"],
        {"src": _str("Only script tags with this source URL")},
    ),
    _cap(
        "shopify.create_script_tag",
        "Load a remote script on storefront pages.",
        ["write_script_tags"],
        _script_tag_props(),
        ["src", "event"],
        destructive=True,
    ),
    _cap(
        "shopify.update_script_tag",
        "Update a script tag's source, scope, or caching.",
        ["write_script_tags"],
        {"script_tag_id": _script_tag_ref(), **_script_tag_props()},
        ["script_tag_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_script_tag",
        "Remove a script tag from the storefront.",
        ["write_script_tags"],
        {"script_tag_id": _script_tag_ref()},
        ["script_tag_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_themes",
        "List the store's themes with their role, such as main or unpublished.",
        ["read_themes"],
        {"role": _enum("Only themes with this role", ["main", "unpublished", "demo"])},
    ),
    _cap(
        "shopify.get_theme",
        "Get a theme with its name, role, and processing state.",
        ["read_themes"],
        {"theme_id": _theme_ref()},
        ["theme_id"],
    ),
    _cap(
        "shopify.create_theme",
        "Create a theme, optionally from a zip file URL.",
        ["write_themes"],
        {
            "name": _str("Theme name"),
            "src": _str("Public URL of a theme zip file to install"),
            "role": _enum(
                "Role; main publishes it immediately", ["main", "unpublished"]
            ),
        },
        ["name"],
        destructive=True,
    ),
    _cap(
        "shopify.update_theme",
        "Rename a theme or publish it by setting role to main.",
        ["write_themes"],
        {
            "theme_id": _theme_ref(),
            "name": _str("New theme name"),
            "role": _enum(
                "New role; main publishes the theme", ["main", "unpublished"]
            ),
        },
        ["theme_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_theme",
        "Delete an unpublished theme.",
        ["write_themes"],
        {"theme_id": _theme_ref()},
        ["theme_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_theme_assets",
        "List the files (templates, sections, assets) in a theme, without contents.",
        ["read_themes"],
        {"theme_id": _theme_ref()},
        ["theme_id"],
    ),
    _cap(
        "shopify.get_theme_asset",
        "Get one theme file with its contents.",
        ["read_themes"],
        {
            "theme_id": _theme_ref(),
            "key": _str(
                "File key from list_theme_assets, for example templates/index.json"
            ),
        },
        ["theme_id", "key"],
    ),
    _cap(
        "shopify.put_theme_asset",
        "Create or replace a theme file. Send exactly one of value, attachment, src, source_key.",
        ["write_themes"],
        {
            "theme_id": _theme_ref(),
            "key": _str("File key, for example sections/header.liquid"),
            "value": _str("Text contents of the file"),
            "attachment": _str("Base64 contents for binary files such as images"),
            "src": _str("Public URL Shopify downloads the file from"),
            "source_key": _str("Key of an existing file in the theme to copy"),
        },
        ["theme_id", "key"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_theme_asset",
        "Delete a file from a theme.",
        ["write_themes"],
        {
            "theme_id": _theme_ref(),
            "key": _str("File key from list_theme_assets"),
        },
        ["theme_id", "key"],
        destructive=True,
    ),
]


def _webhook_ref():
    return _id_prop(
        "Webhook ID from list_webhooks", "shopify.list_webhooks", "webhooks", "topic"
    )


def _gift_card_ref():
    return _id_prop(
        "Gift card ID from list_gift_cards",
        "shopify.list_gift_cards",
        "gift_cards",
        "last_characters",
    )


def _marketing_event_ref():
    return _id_prop(
        "Marketing event ID from list_marketing_events",
        "shopify.list_marketing_events",
        "marketing_events",
        "utm_campaign",
    )


def _country_ref():
    return _id_prop(
        "Country ID from list_countries", "shopify.list_countries", "countries"
    )


def _payments_cursor(noun):
    return {
        "since_id": _str(f"Only {noun} after this ID"),
        "last_id": _str(f"Only {noun} before this ID"),
    }


def _webhook_props():
    return {
        "address": _str(
            "HTTPS URL, EventBridge ARN, or Pub/Sub URI to deliver events to"
        ),
        "format": _enum("Payload format", ["json", "xml"]),
        "fields": _ids("Only include these top-level fields in the payload"),
        "metafield_namespaces": _ids("Metafield namespaces to include in the payload"),
    }


def _gift_card_props():
    return {
        "note": _str("Internal note about the gift card"),
        "expires_on": _str("Expiry date as YYYY-MM-DD; never expires when omitted"),
        "customer_id": _customer_ref(),
        "template_suffix": _str("Theme template suffix for the gift card page"),
    }


def _marketing_props():
    return {
        "event_type": _enum(
            "Kind of marketing activity",
            [
                "ad",
                "post",
                "message",
                "retargeting",
                "transactional",
                "affiliate",
                "loyalty",
                "newsletter",
                "abandoned_cart",
            ],
        ),
        "marketing_channel": _enum(
            "Channel used", ["search", "display", "social", "email", "referral"]
        ),
        "paid": _bool("Whether the activity is paid"),
        "started_at": _datetime("ISO 8601 time the activity started"),
        "ended_at": _datetime("ISO 8601 time the activity ended"),
        "scheduled_to_end_at": _datetime(
            "ISO 8601 time the activity is scheduled to end"
        ),
        "utm_campaign": _str("UTM campaign name"),
        "utm_source": _str("UTM source, for example facebook"),
        "utm_medium": _str("UTM medium, for example cpc"),
        "budget": _str("Budget as a decimal string"),
        "budget_type": _enum("Budget period", ["daily", "lifetime"]),
        "currency": _str("Three-letter ISO 4217 currency code of the budget"),
        "referring_domain": _str("Domain the traffic comes from"),
        "description": _str("Description of the activity"),
        "manage_url": _str("URL where the merchant manages the activity"),
        "preview_url": _str("URL where the merchant previews the activity"),
        "remote_id": _str("ID of the activity in the external platform"),
        "marketed_resources": _arr("Promoted items as [{type, id}]"),
    }


CAPABILITIES += [
    _cap(
        "shopify.list_webhooks",
        "List webhook subscriptions created by this app.",
        _SHOP_READ,
        _paged(
            "webhooks",
            address=_str("Only subscriptions delivering to this address"),
            topic=_str("Only subscriptions to this topic, for example orders/create"),
            since_id=_since_id_prop(),
            **_created_props("webhooks"),
            **_updated_props("webhooks"),
        ),
    ),
    _cap(
        "shopify.get_webhook",
        "Get a webhook subscription by ID.",
        _SHOP_READ,
        {"webhook_id": _webhook_ref()},
        ["webhook_id"],
    ),
    _cap(
        "shopify.count_webhooks",
        "Count webhook subscriptions.",
        _SHOP_READ,
        {
            "address": _str("Only subscriptions delivering to this address"),
            "topic": _str("Only subscriptions to this topic"),
        },
    ),
    _cap(
        "shopify.create_webhook",
        "Subscribe an address to a webhook topic. The app needs read scope for the topic.",
        _SHOP_WRITE,
        {
            "topic": _str("Event topic, for example orders/create or products/update"),
            **_webhook_props(),
        },
        ["topic", "address"],
        destructive=True,
    ),
    _cap(
        "shopify.update_webhook",
        "Change where or how a webhook subscription delivers events.",
        _SHOP_WRITE,
        {"webhook_id": _webhook_ref(), **_webhook_props()},
        ["webhook_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_webhook",
        "Delete a webhook subscription.",
        _SHOP_WRITE,
        {"webhook_id": _webhook_ref()},
        ["webhook_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_events",
        "List store activity events. Only events for resources the app can read appear.",
        _SHOP_READ,
        _paged(
            "events",
            filter=_str("Comma-separated subject types, for example Order,Product"),
            verb=_str("Only events of this kind, for example create or destroy"),
            since_id=_since_id_prop(),
            **_created_props("events"),
        ),
    ),
    _cap(
        "shopify.get_event",
        "Get a store activity event by ID.",
        _SHOP_READ,
        {
            "event_id": _id_prop(
                "Event ID from list_events", "shopify.list_events", "events", "message"
            )
        },
        ["event_id"],
    ),
    _cap(
        "shopify.count_events",
        "Count store activity events.",
        _SHOP_READ,
        _created_props("events"),
    ),
    _cap(
        "shopify.list_order_events",
        "List the activity events of one order.",
        ["read_orders"],
        _paged(
            "events",
            order_id=_order_ref(),
            verb=_str("Only events of this kind, for example confirmed"),
            since_id=_since_id_prop(),
        ),
        ["order_id"],
    ),
    _cap(
        "shopify.list_product_events",
        "List the activity events of one product.",
        ["read_products"],
        _paged(
            "events",
            product_id=_product_ref(),
            verb=_str("Only events of this kind, for example update"),
            since_id=_since_id_prop(),
        ),
        ["product_id"],
    ),
    _cap(
        "shopify.list_gift_cards",
        "List gift cards. Gift cards are only on Shopify Plus stores.",
        ["read_gift_cards"],
        _paged(
            "gift cards",
            status=_enum("Gift card status", ["enabled", "disabled"]),
            since_id=_since_id_prop(),
        ),
    ),
    _cap(
        "shopify.get_gift_card",
        "Get a gift card with its balance, currency, expiry, and last code characters.",
        ["read_gift_cards"],
        {"gift_card_id": _gift_card_ref()},
        ["gift_card_id"],
    ),
    _cap(
        "shopify.count_gift_cards",
        "Count gift cards, optionally only enabled or disabled ones.",
        ["read_gift_cards"],
        {"status": _enum("Gift card status", ["enabled", "disabled"])},
    ),
    _cap(
        "shopify.search_gift_cards",
        "Search gift cards by fields such as last_characters or email.",
        ["read_gift_cards"],
        _paged(
            "gift cards",
            query=_str("Search text, for example last_characters:abcd"),
            order=_str("Field and direction to sort by, for example balance DESC"),
        ),
    ),
    _cap(
        "shopify.create_gift_card",
        "Issue a gift card (money-like store credit). No idempotency key.",
        ["write_gift_cards"],
        {
            "initial_value": _str("Starting balance as a decimal string"),
            "code": _str("Code of 8 to 20 characters; generated when omitted"),
            "currency": _str("Three-letter ISO 4217 currency code"),
            **_gift_card_props(),
        },
        ["initial_value"],
        destructive=True,
    ),
    _cap(
        "shopify.update_gift_card",
        "Update a gift card's note, expiry, customer, or template.",
        ["write_gift_cards"],
        {"gift_card_id": _gift_card_ref(), **_gift_card_props()},
        ["gift_card_id"],
        destructive=True,
    ),
    _cap(
        "shopify.disable_gift_card",
        "Disable a gift card permanently. Its balance can no longer be used.",
        ["write_gift_cards"],
        {"gift_card_id": _gift_card_ref()},
        ["gift_card_id"],
        destructive=True,
    ),
    _cap(
        "shopify.get_payments_balance",
        "Get the Shopify Payments account balance per currency.",
        ["read_shopify_payments_payouts"],
    ),
    _cap(
        "shopify.list_payouts",
        "List Shopify Payments payouts to the merchant's bank account.",
        ["read_shopify_payments_payouts"],
        _paged(
            "payouts",
            **_payments_cursor("payouts"),
            status=_enum(
                "Payout status",
                ["scheduled", "in_transit", "paid", "failed", "canceled"],
            ),
            date=_str("Only payouts on this date, as YYYY-MM-DD"),
            date_min=_str("Only payouts on or after this date, as YYYY-MM-DD"),
            date_max=_str("Only payouts on or before this date, as YYYY-MM-DD"),
        ),
    ),
    _cap(
        "shopify.get_payout",
        "Get a Shopify Payments payout by ID.",
        ["read_shopify_payments_payouts"],
        {
            "payout_id": _id_prop(
                "Payout ID from list_payouts", "shopify.list_payouts", "payouts", "date"
            )
        },
        ["payout_id"],
    ),
    _cap(
        "shopify.list_payment_balance_transactions",
        "List the Shopify Payments transactions that make up the balance and payouts.",
        ["read_shopify_payments_payouts"],
        _paged(
            "transactions",
            **_payments_cursor("transactions"),
            payout_id=_id_prop("Only transactions in this payout ID from list_payouts"),
            payout_status=_enum(
                "Only transactions with this payout status",
                ["scheduled", "in_transit", "paid", "failed", "canceled", "pending"],
            ),
            test=_bool("Only test transactions when true, only live ones when false"),
        ),
    ),
    _cap(
        "shopify.list_disputes",
        "List Shopify Payments disputes (chargebacks and inquiries).",
        ["read_shopify_payments_disputes"],
        _paged(
            "disputes",
            **_payments_cursor("disputes"),
            status=_enum(
                "Dispute status",
                [
                    "needs_response",
                    "under_review",
                    "charge_refunded",
                    "accepted",
                    "won",
                    "lost",
                ],
            ),
            initiated_at=_str("Only disputes opened on this date, as YYYY-MM-DD"),
        ),
    ),
    _cap(
        "shopify.get_dispute",
        "Get a Shopify Payments dispute by ID.",
        ["read_shopify_payments_disputes"],
        {
            "dispute_id": _id_prop(
                "Dispute ID from list_disputes",
                "shopify.list_disputes",
                "disputes",
                "reason",
            )
        },
        ["dispute_id"],
    ),
    _cap(
        "shopify.list_marketing_events",
        "List marketing events recorded by apps.",
        ["read_marketing_events"],
        {
            "limit": _limit_prop("marketing events"),
            "offset": _int("Number of events to skip, for paging"),
        },
    ),
    _cap(
        "shopify.get_marketing_event",
        "Get a marketing event with its channel, type, budget, and dates.",
        ["read_marketing_events"],
        {"marketing_event_id": _marketing_event_ref()},
        ["marketing_event_id"],
    ),
    _cap(
        "shopify.count_marketing_events",
        "Count all marketing events recorded on the store.",
        ["read_marketing_events"],
    ),
    _cap(
        "shopify.create_marketing_event",
        "Record a marketing activity so Shopify can attribute sales to it.",
        ["write_marketing_events"],
        _marketing_props(),
        ["event_type", "marketing_channel", "paid", "started_at"],
        destructive=True,
    ),
    _cap(
        "shopify.update_marketing_event",
        "Update a marketing event. Only sent fields change.",
        ["write_marketing_events"],
        {"marketing_event_id": _marketing_event_ref(), **_marketing_props()},
        ["marketing_event_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_marketing_event",
        "Delete a marketing event permanently.",
        ["write_marketing_events"],
        {"marketing_event_id": _marketing_event_ref()},
        ["marketing_event_id"],
        destructive=True,
    ),
    _cap(
        "shopify.create_marketing_engagements",
        "Report engagement numbers (views, clicks, spend) for a marketing event.",
        ["write_marketing_events"],
        {
            "marketing_event_id": _marketing_event_ref(),
            "engagements": _arr(
                "Daily totals as {occurred_on, views_count, clicks_count, ad_spend}"
            ),
        },
        ["marketing_event_id", "engagements"],
        destructive=True,
    ),
    _cap(
        "shopify.list_users",
        "List staff accounts. Needs read_users, which is Shopify Plus only.",
        ["read_users"],
        _paged("users"),
    ),
    _cap(
        "shopify.get_user",
        "Get a staff account by ID.",
        ["read_users"],
        {
            "user_id": _id_prop(
                "Staff user ID from list_users", "shopify.list_users", "users", "email"
            )
        },
        ["user_id"],
    ),
    _cap(
        "shopify.get_current_user",
        "Get the staff account the token acts for. Only works for online tokens.",
        ["read_users"],
    ),
    _cap(
        "shopify.list_access_scopes",
        "List the access scopes granted to this token.",
        _SHOP_READ,
    ),
    _cap(
        "shopify.list_countries",
        "List the countries the store ships to, with tax settings.",
        ["read_shipping"],
        {"since_id": _since_id_prop()},
    ),
    _cap(
        "shopify.get_country",
        "Get a shipping country by ID.",
        ["read_shipping"],
        {"country_id": _country_ref()},
        ["country_id"],
    ),
    _cap("shopify.count_countries", "Count shipping countries.", ["read_shipping"]),
    _cap(
        "shopify.list_provinces",
        "List the provinces or states of a shipping country.",
        ["read_shipping"],
        {"country_id": _country_ref(), "since_id": _since_id_prop()},
        ["country_id"],
    ),
    _cap(
        "shopify.get_province",
        "Get one province or state of a shipping country.",
        ["read_shipping"],
        {
            "country_id": _country_ref(),
            "province_id": _id_prop("Province ID from list_provinces"),
        },
        ["country_id", "province_id"],
    ),
    _cap(
        "shopify.count_provinces",
        "Count the provinces or states of a shipping country.",
        ["read_shipping"],
        {"country_id": _country_ref()},
        ["country_id"],
    ),
    _cap(
        "shopify.list_policies",
        "List the store's legal policies, such as refund and privacy policies.",
        _SHOP_READ,
    ),
    _cap(
        "shopify.list_shipping_zones",
        "List shipping zones with their countries and rates.",
        ["read_shipping"],
    ),
    _cap(
        "shopify.list_deprecated_api_calls",
        "List deprecated API calls this app made recently.",
        _SHOP_READ,
    ),
]


def _adjustment_ref():
    return _id_prop("Adjustment ID from list_gift_card_adjustments")


CAPABILITIES += [
    _cap(
        "shopify.request_fulfillment",
        "Send a fulfillment order to its third-party fulfillment service.",
        ["write_third_party_fulfillment_orders"],
        {
            "fulfillment_order_id": _fulfillment_order_ref(),
            "message": _str("Note for the fulfillment service"),
            "notify_customer": _bool("Whether to email the customer once it ships"),
            "fulfillment_order_line_items": _fo_line_items(),
        },
        ["fulfillment_order_id"],
        destructive=True,
    ),
    _cap(
        "shopify.request_fulfillment_cancellation",
        "Ask the fulfillment service to cancel a fulfillment order it accepted.",
        ["write_third_party_fulfillment_orders"],
        {
            "fulfillment_order_id": _fulfillment_order_ref(),
            "message": _str("Reason for the cancellation, shown to the service"),
        },
        ["fulfillment_order_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_gift_card_adjustments",
        "List the balance adjustments of a gift card.",
        ["read_gift_cards"],
        {"gift_card_id": _gift_card_ref()},
        ["gift_card_id"],
    ),
    _cap(
        "shopify.get_gift_card_adjustment",
        "Get one balance adjustment of a gift card.",
        ["read_gift_cards"],
        {"gift_card_id": _gift_card_ref(), "adjustment_id": _adjustment_ref()},
        ["gift_card_id", "adjustment_id"],
    ),
    _cap(
        "shopify.create_gift_card_adjustment",
        "Add or remove gift card balance; a negative amount debits. Sent once, never retried.",
        ["write_gift_cards"],
        {
            "gift_card_id": _gift_card_ref(),
            "amount": _str("Signed decimal amount; negative values debit the card"),
            "note": _str("Internal note, not shown to the customer"),
            "remote_transaction_ref": _str("Your own reference for this adjustment"),
            "remote_transaction_url": _str("URL of the related record in your system"),
            "processed_at": _datetime("When the adjustment happened; defaults to now"),
        },
        ["gift_card_id", "amount"],
        destructive=True,
    ),
]


_METAFIELD_OWNERS = [
    ("shop", "the shop", None, None, _SHOP_READ, _SHOP_WRITE),
    (
        "product",
        "a product",
        "product_id",
        _product_ref,
        ["read_products"],
        ["write_products"],
    ),
    (
        "variant",
        "a product variant",
        "variant_id",
        _variant_ref,
        ["read_products"],
        ["write_products"],
    ),
    (
        "product_image",
        "a product image",
        "image_id",
        _image_ref,
        ["read_products"],
        ["write_products"],
    ),
    (
        "collection",
        "a collection",
        "collection_id",
        lambda: _id_prop("Collection ID from a custom or smart collection list"),
        ["read_products"],
        ["write_products"],
    ),
    (
        "customer",
        "a customer",
        "customer_id",
        _customer_ref,
        ["read_customers"],
        ["write_customers"],
    ),
    ("order", "an order", "order_id", _order_ref, ["read_orders"], ["write_orders"]),
    (
        "draft_order",
        "a draft order",
        "draft_order_id",
        _draft_order_ref,
        ["read_draft_orders"],
        ["write_draft_orders"],
    ),
    (
        "location",
        "a location",
        "location_id",
        _location_id_prop,
        ["read_locations"],
        ["write_locations"],
    ),
    ("page", "a page", "page_id", _page_ref, ["read_content"], ["write_content"]),
    ("blog", "a blog", "blog_id", _blog_ref, ["read_content"], ["write_content"]),
    (
        "article",
        "a blog article",
        "article_id",
        _article_ref,
        ["read_content"],
        ["write_content"],
    ),
]

_METAFIELD_TYPE_DESC = "Metafield type, for example single_line_text_field or json"


def _metafield_ref(owner):
    if owner == "shop":
        return _id_prop(
            "Metafield ID from list_shop_metafields",
            "shopify.list_shop_metafields",
            "metafields",
            "key",
        )
    return _id_prop(f"Metafield ID from list_{owner}_metafields")


def _metafield_caps(owner, noun, id_name, id_ref, read, write):
    owner_props = {id_name: id_ref()} if id_name else {}
    owner_required = [id_name] if id_name else []
    item_props = {**owner_props, "metafield_id": _metafield_ref(owner)}
    item_required = [*owner_required, "metafield_id"]
    return [
        _cap(
            f"shopify.list_{owner}_metafields",
            f"List the metafields (custom data fields) of {noun}.",
            read,
            _paged(
                "metafields",
                **owner_props,
                namespace=_str("Only metafields in this namespace"),
                key=_str("Only metafields with this key"),
                type=_str("Only metafields of this type"),
                since_id=_since_id_prop(),
                fields=_str("Comma-separated metafield fields to return"),
                **_created_props("metafields"),
                **_updated_props("metafields"),
            ),
            owner_required,
        ),
        _cap(
            f"shopify.count_{owner}_metafields",
            f"Count how many custom data fields (metafields) {noun} has.",
            read,
            owner_props,
            owner_required,
        ),
        _cap(
            f"shopify.get_{owner}_metafield",
            f"Get one metafield of {noun} with its namespace, key, type, and value.",
            read,
            item_props,
            item_required,
        ),
        _cap(
            f"shopify.create_{owner}_metafield",
            f"Add a metafield to {noun}.",
            write,
            {
                **owner_props,
                "namespace": _str(
                    "Namespace grouping the metafield, for example custom"
                ),
                "key": _str("Key of the metafield, unique within its namespace"),
                "value": _str(
                    "Value as a string; JSON types take a JSON-encoded string"
                ),
                "type": _str(_METAFIELD_TYPE_DESC),
                "description": _str("Note describing what the metafield holds"),
            },
            [*owner_required, "namespace", "key", "value", "type"],
            destructive=True,
        ),
        _cap(
            f"shopify.update_{owner}_metafield",
            f"Change the value of a metafield of {noun}.",
            write,
            {
                **item_props,
                "value": _str("New value as a string; JSON types take a JSON string"),
                "type": _str(_METAFIELD_TYPE_DESC),
                "description": _str("Note describing what the metafield holds"),
            },
            item_required,
            destructive=True,
        ),
        _cap(
            f"shopify.delete_{owner}_metafield",
            f"Delete a metafield of {noun} and the value it stores.",
            write,
            item_props,
            item_required,
            destructive=True,
        ),
    ]


for _owner_spec in _METAFIELD_OWNERS:
    CAPABILITIES += _metafield_caps(*_owner_spec)


def _cursor_props(noun):
    return {
        "limit": _limit_prop(noun),
        "page_info": _str("Cursor from next_page_info of the previous call"),
    }


def _metaobject_definition_ref():
    return _id_prop(
        "Metaobject definition GID or numeric ID from list_metaobject_definitions",
        "shopify.list_metaobject_definitions",
        "metaobject_definitions",
    )


def _metaobject_ref():
    return _id_prop("Metaobject GID or numeric ID from list_metaobjects")


def _metaobject_type():
    return _str(
        "Metaobject type from list_metaobject_definitions, for example lookbook"
    )


def _metaobject_definition_props():
    return {
        "name": _str("Human-readable name of the definition"),
        "description": _str("What entries of this definition represent"),
        "display_name_key": _str("Field key used as each entry's display name"),
        "access": _obj("Access settings as {admin, storefront} from the GraphQL docs"),
        "capabilities": _obj("Capabilities such as {publishable: {enabled: true}}"),
    }


def _metaobject_fields():
    return _arr("Field values as [{key, value}]; value is a string or JSON string")


def _metaobject_capabilities():
    return _obj("Capability values such as {publishable: {status: ACTIVE}}")


def _product_gid_ref():
    return {
        **_product_id_prop(),
        "description": "Product ID from list_products or its GID",
    }


def _publishable_ref():
    return _str("GID of the product or collection, for example gid://shopify/Product/1")


def _publication_input():
    return _arr(
        "Targets as [{publicationId, publishDate}] with IDs from list_publications"
    )


def _translatable_ref():
    return _str("Resource GID from list_translatable_resources")


def _locale_prop(description="Locale code from list_shop_locales, for example fr"):
    return _str(description)


CAPABILITIES += [
    _cap(
        "shopify.list_metaobject_definitions",
        "List metaobject definitions: the custom content types of the store.",
        ["read_metaobject_definitions"],
        _cursor_props("definitions"),
    ),
    _cap(
        "shopify.get_metaobject_definition",
        "Get a metaobject definition with its field definitions.",
        ["read_metaobject_definitions"],
        {"metaobject_definition_id": _metaobject_definition_ref()},
        ["metaobject_definition_id"],
    ),
    _cap(
        "shopify.get_metaobject_definition_by_type",
        "Get a metaobject definition by its type handle.",
        ["read_metaobject_definitions"],
        {"type": _metaobject_type()},
        ["type"],
    ),
    _cap(
        "shopify.create_metaobject_definition",
        "Create a metaobject definition (a new custom content type).",
        ["write_metaobject_definitions"],
        {
            "type": _str("Type handle for the new definition, for example lookbook"),
            "field_definitions": _arr(
                "Fields as [{key, name, type, required}] using GraphQL field names"
            ),
            **_metaobject_definition_props(),
        },
        ["type", "field_definitions"],
        destructive=True,
    ),
    _cap(
        "shopify.update_metaobject_definition",
        "Rename a metaobject definition or create, update, and delete its fields.",
        ["write_metaobject_definitions"],
        {
            "metaobject_definition_id": _metaobject_definition_ref(),
            "field_definitions": _arr(
                "Field operations as [{create: {...}}, {update: {...}}, {delete: {key}}]"
            ),
            "reset_field_order": _bool("Reorder fields to match field_definitions"),
            **_metaobject_definition_props(),
        },
        ["metaobject_definition_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_metaobject_definition",
        "Delete a metaobject definition and every entry of that type.",
        ["write_metaobject_definitions"],
        {"metaobject_definition_id": _metaobject_definition_ref()},
        ["metaobject_definition_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_metaobjects",
        "List the metaobject entries of one type.",
        ["read_metaobjects"],
        {
            "type": _metaobject_type(),
            "sort_key": _enum(
                "Field to sort by", ["id", "type", "updated_at", "display_name"]
            ),
            "reverse": _bool("Reverse the sort order"),
            **_cursor_props("metaobjects"),
        },
        ["type"],
    ),
    _cap(
        "shopify.get_metaobject",
        "Get a metaobject entry by ID.",
        ["read_metaobjects"],
        {"metaobject_id": _metaobject_ref()},
        ["metaobject_id"],
    ),
    _cap(
        "shopify.get_metaobject_by_handle",
        "Get a metaobject entry by its type and handle.",
        ["read_metaobjects"],
        {
            "type": _metaobject_type(),
            "handle": _str("Handle of the entry, for example summer-2024"),
        },
        ["type", "handle"],
    ),
    _cap(
        "shopify.create_metaobject",
        "Create a metaobject entry.",
        ["write_metaobjects"],
        {
            "type": _metaobject_type(),
            "handle": _str("URL handle for the entry; generated when omitted"),
            "fields": _metaobject_fields(),
            "capabilities": _metaobject_capabilities(),
        },
        ["type", "fields"],
        destructive=True,
    ),
    _cap(
        "shopify.update_metaobject",
        "Update the handle, field values, or capabilities of a metaobject entry.",
        ["write_metaobjects"],
        {
            "metaobject_id": _metaobject_ref(),
            "handle": _str("New URL handle for the entry"),
            "fields": _metaobject_fields(),
            "capabilities": _metaobject_capabilities(),
            "redirect_new_handle": _bool("Redirect the old handle to the new one"),
        },
        ["metaobject_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_metaobject",
        "Delete a metaobject entry.",
        ["write_metaobjects"],
        {"metaobject_id": _metaobject_ref()},
        ["metaobject_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_files",
        "List files in the store's Files section: images, videos, and documents.",
        ["read_files"],
        {
            "query": _str(
                "Search filter, for example media_type:IMAGE or filename:logo"
            ),
            "sort_key": _enum(
                "Field to sort by",
                ["CREATED_AT", "FILENAME", "ID", "ORIGINAL_UPLOAD_SIZE", "RELEVANCE"],
            ),
            "reverse": _bool("Reverse the sort order"),
            **_cursor_props("files"),
        },
    ),
    _cap(
        "shopify.create_files",
        "Add files to the store from public URLs or staged upload URLs.",
        ["write_files"],
        {
            "files": _arr(
                "Files as [{originalSource, alt, contentType}]; contentType is IMAGE or FILE"
            )
        },
        ["files"],
        destructive=True,
    ),
    _cap(
        "shopify.update_files",
        "Update the alt text or source of files.",
        ["write_files"],
        {"files": _arr("Changes as [{id, alt}] with file GIDs from list_files")},
        ["files"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_files",
        "Delete files from the store. Products that use them lose the media.",
        ["write_files"],
        {"file_ids": _ids("File GIDs from list_files")},
        ["file_ids"],
        destructive=True,
    ),
    _cap(
        "shopify.bulk_create_variants",
        "Create several variants of a product in one call.",
        ["write_products"],
        {
            "product_id": _product_gid_ref(),
            "variants": _arr(
                "Variants as [{price, optionValues, inventoryItem}] with GraphQL names"
            ),
        },
        ["product_id", "variants"],
        destructive=True,
    ),
    _cap(
        "shopify.bulk_update_variants",
        "Update several variants of a product in one call without replacing the rest.",
        ["write_products"],
        {
            "product_id": _product_gid_ref(),
            "variants": _arr(
                "Changes as [{id, price, compareAtPrice}] with variant GIDs"
            ),
            "allow_partial_updates": _bool("Apply valid variants even if others fail"),
        },
        ["product_id", "variants"],
        destructive=True,
    ),
    _cap(
        "shopify.bulk_delete_variants",
        "Delete several variants of a product in one call.",
        ["write_products"],
        {
            "product_id": _product_gid_ref(),
            "variant_ids": _ids("Variant IDs or GIDs from list_variants"),
        },
        ["product_id", "variant_ids"],
        destructive=True,
    ),
    _cap(
        "shopify.reorder_variants",
        "Change the display order of a product's variants.",
        ["write_products"],
        {
            "product_id": _product_gid_ref(),
            "positions": _arr("New positions as [{id, position}] with variant GIDs"),
        },
        ["product_id", "positions"],
        destructive=True,
    ),
    _cap(
        "shopify.list_publications",
        "List publications: the sales channels products can be published to.",
        ["read_publications"],
        _cursor_props("publications"),
    ),
    _cap(
        "shopify.publish_resource",
        "Publish a product or collection to sales channels.",
        ["write_publications"],
        {"resource_id": _publishable_ref(), "input": _publication_input()},
        ["resource_id", "input"],
        destructive=True,
    ),
    _cap(
        "shopify.unpublish_resource",
        "Remove a product or collection from sales channels.",
        ["write_publications"],
        {"resource_id": _publishable_ref(), "input": _publication_input()},
        ["resource_id", "input"],
        destructive=True,
    ),
    _cap(
        "shopify.list_shop_locales",
        "List the languages enabled on the store.",
        ["read_locales"],
        {
            "published": _bool(
                "Only published locales when true, unpublished when false"
            )
        },
    ),
    _cap(
        "shopify.list_available_locales",
        "List every language the store could enable.",
        ["read_locales"],
    ),
    _cap(
        "shopify.enable_shop_locale",
        "Add a language to the store, unpublished.",
        ["write_locales"],
        {
            "locale": _locale_prop(
                "Locale code from list_available_locales, for example fr"
            )
        },
        ["locale"],
        destructive=True,
    ),
    _cap(
        "shopify.update_shop_locale",
        "Publish or unpublish a store language.",
        ["write_locales"],
        {
            "locale": _locale_prop(),
            "published": _bool("Whether customers can see the store in this language"),
        },
        ["locale", "published"],
        destructive=True,
    ),
    _cap(
        "shopify.disable_shop_locale",
        "Remove a language from the store, deleting its translations.",
        ["write_locales"],
        {"locale": _locale_prop()},
        ["locale"],
        destructive=True,
    ),
    _cap(
        "shopify.list_translatable_resources",
        "List resources of one type with the content that can be translated.",
        ["read_translations"],
        {
            "resource_type": _enum(
                "Kind of resource, for example PRODUCT or COLLECTION",
                [
                    "ARTICLE",
                    "ARTICLE_IMAGE",
                    "BLOG",
                    "COLLECTION",
                    "COLLECTION_IMAGE",
                    "DELIVERY_METHOD_DEFINITION",
                    "EMAIL_TEMPLATE",
                    "FILTER",
                    "LINK",
                    "MEDIA_IMAGE",
                    "MENU",
                    "METAFIELD",
                    "METAOBJECT",
                    "ONLINE_STORE_THEME",
                    "ONLINE_STORE_THEME_APP_EMBED",
                    "ONLINE_STORE_THEME_JSON_TEMPLATE",
                    "ONLINE_STORE_THEME_LOCALE_CONTENT",
                    "ONLINE_STORE_THEME_SECTION_GROUP",
                    "ONLINE_STORE_THEME_SETTINGS_CATEGORY",
                    "ONLINE_STORE_THEME_SETTINGS_DATA_SECTIONS",
                    "PACKING_SLIP_TEMPLATE",
                    "PAGE",
                    "PAYMENT_GATEWAY",
                    "PRODUCT",
                    "PRODUCT_OPTION",
                    "PRODUCT_OPTION_VALUE",
                    "SELLING_PLAN",
                    "SELLING_PLAN_GROUP",
                    "SHOP",
                    "SHOP_POLICY",
                ],
            ),
            **_cursor_props("resources"),
        },
        ["resource_type"],
    ),
    _cap(
        "shopify.get_translatable_resource",
        "Get a resource's translatable content and its translations in one locale.",
        ["read_translations"],
        {"resource_id": _translatable_ref(), "locale": _locale_prop()},
        ["resource_id", "locale"],
    ),
    _cap(
        "shopify.register_translations",
        "Create or replace translations of a resource's content.",
        ["write_translations"],
        {
            "resource_id": _translatable_ref(),
            "translations": _arr(
                "Translations as [{locale, key, value, translatableContentDigest}]"
            ),
        },
        ["resource_id", "translations"],
        destructive=True,
    ),
    _cap(
        "shopify.remove_translations",
        "Delete translations of a resource for the given keys and locales.",
        ["write_translations"],
        {
            "resource_id": _translatable_ref(),
            "translation_keys": _ids("Content keys from get_translatable_resource"),
            "locales": _ids("Locale codes from list_shop_locales"),
        },
        ["resource_id", "translation_keys", "locales"],
        destructive=True,
    ),
]


def _sorted_cursor_props(noun, sort_keys, query_hint):
    return {
        "query": _str(f"Search filter, for example {query_hint}"),
        "sort_key": _enum("Field to sort by", sort_keys),
        "reverse": _bool("Reverse the sort order"),
        **_cursor_props(noun),
    }


def _money_input(description):
    return {
        "type": "object",
        "description": description,
        "properties": {
            "amount": _str("Decimal amount, for example 10.00"),
            "currencyCode": _str("ISO 4217 currency code, for example USD"),
        },
        "required": ["amount", "currencyCode"],
    }


def _idempotency_key():
    return _str(
        "Unique key such as a UUID; reuse it only when retrying the same request"
    )


def _discount_ref():
    return _id_prop(
        "Discount GID from list_discounts",
        "shopify.list_discounts",
        "discounts",
        "discount.title",
    )


def _code_discount_ref():
    return {
        **_discount_ref(),
        "description": "Code discount GID or numeric ID from list_discounts",
    }


def _automatic_discount_ref():
    return {
        **_discount_ref(),
        "description": "Automatic discount GID or numeric ID from list_discounts",
    }


def _article(owner):
    return "an" if owner == "automatic" else "a"


def _discount_props(owner, kind):
    props = {
        "title": _str("Discount name shown in the admin and at checkout"),
        "starts_at": _datetime("When the discount starts, as ISO 8601"),
        "ends_at": _datetime("When the discount ends, as ISO 8601; omit for no end"),
        "combines_with": _obj(
            "Combinations as {orderDiscounts, productDiscounts, shippingDiscounts}"
        ),
        "context": _obj("Who can use it, for example {all: ALL} or {customers: {add}}"),
    }
    if owner == "code":
        props.update(
            {
                "code": _str("Code customers enter at checkout, for example SUMMER10"),
                "usage_limit": _int("Total number of times the code can be used"),
                "applies_once_per_customer": _bool("Limit each customer to one use"),
            }
        )
    if kind in ("basic", "free_shipping"):
        props["minimum_requirement"] = _obj(
            "Minimum as {quantity: {greaterThanOrEqualToQuantity}} or {subtotal: ...}"
        )
        props["recurring_cycle_limit"] = _int(
            "Number of subscription billing cycles the discount applies to"
        )
    if kind in ("basic", "bxgy"):
        props["customer_gets"] = _obj(
            "What the customer gets as {value, items} using GraphQL field names"
        )
    if kind == "bxgy":
        props["customer_buys"] = _obj(
            "What the customer must buy as {value, items} using GraphQL field names"
        )
        props["uses_per_order_limit"] = _int("Maximum times it applies per order")
        if owner == "automatic":
            props["uses_per_order_limit"] = {
                "type": "string",
                "pattern": "^[0-9]{1,20}$",
                "description": "Maximum times it applies per order, as a digit string",
            }
    if kind == "free_shipping":
        props.update(
            {
                "destination": _obj("Countries as {all: true} or {countries: {add}}"),
                "maximum_shipping_price": _str(
                    "Shipping rates above this amount are not discounted"
                ),
                "applies_on_one_time_purchase": _bool("Apply to one time purchases"),
                "applies_on_subscription": _bool("Apply to subscription purchases"),
            }
        )
    return props


def _with_article(noun):
    return ("an " if noun[0] in "aeiou" else "a ") + noun


_DISCOUNT_CREATE = {
    "code": "Create {label} discount that customers unlock by entering a code.",
    "automatic": "Create {label} discount that applies at checkout without a code.",
}
_DISCOUNT_ACTIVATE = {
    "code": "Activate a code discount so customers can redeem it.",
    "automatic": "Activate an automatic discount so it applies at checkout.",
}


def _discount_caps():
    caps = []
    names = {
        "basic": "amount off",
        "bxgy": "buy X get Y",
        "free_shipping": "free shipping",
    }
    required_extra = {
        "basic": ["customer_gets"],
        "bxgy": ["customer_buys", "customer_gets"],
        "free_shipping": [],
    }
    for owner in ("code", "automatic"):
        ref = _code_discount_ref if owner == "code" else _automatic_discount_ref
        for kind, label in names.items():
            props = _discount_props(owner, kind)
            code = ["code"] if owner == "code" else []
            caps.append(
                _cap(
                    f"shopify.create_{kind}_{owner}_discount",
                    _DISCOUNT_CREATE[owner].format(label=_with_article(label)),
                    ["write_discounts"],
                    props,
                    ["title", *code, "starts_at", *required_extra[kind]],
                    destructive=True,
                )
            )
            caps.append(
                _cap(
                    f"shopify.update_{kind}_{owner}_discount",
                    f"Update {_article(owner)} {owner} {label} discount; omitted fields are kept.",
                    ["write_discounts"],
                    {"discount_id": ref(), **props},
                    ["discount_id"],
                    destructive=True,
                )
            )
    for owner in ("code", "automatic"):
        ref = _code_discount_ref if owner == "code" else _automatic_discount_ref
        for action, text in (
            ("activate", _DISCOUNT_ACTIVATE[owner]),
            (
                "deactivate",
                f"Deactivate {_article(owner)} {owner} discount so it stops applying.",
            ),
            ("delete", f"Delete {_article(owner)} {owner} discount permanently."),
        ):
            caps.append(
                _cap(
                    f"shopify.{action}_{owner}_discount",
                    text,
                    ["write_discounts"],
                    {"discount_id": ref()},
                    ["discount_id"],
                    destructive=True,
                )
            )
    for action, text in (
        ("activate", "Activate several code discounts in a background job."),
        ("deactivate", "Deactivate several code discounts in a background job."),
        ("delete", "Delete several code discounts in a background job."),
    ):
        caps.append(
            _cap(
                f"shopify.bulk_{action}_code_discounts",
                text,
                ["write_discounts"],
                {
                    "discount_ids": _ids(
                        "Code discount GIDs or numeric IDs from list_discounts"
                    )
                },
                ["discount_ids"],
                destructive=True,
            )
        )
    caps.append(
        _cap(
            "shopify.bulk_delete_automatic_discounts",
            "Delete several automatic discounts in a background job.",
            ["write_discounts"],
            {
                "discount_ids": _ids(
                    "Automatic discount GIDs or numeric IDs from list_discounts"
                )
            },
            ["discount_ids"],
            destructive=True,
        )
    )
    return caps


CAPABILITIES += [
    _cap(
        "shopify.list_discounts",
        "List code and automatic discounts with their type, status, and dates.",
        ["read_discounts"],
        _sorted_cursor_props(
            "discounts",
            [
                "CREATED_AT",
                "ENDS_AT",
                "ID",
                "RELEVANCE",
                "STARTS_AT",
                "TITLE",
                "UPDATED_AT",
            ],
            "status:active or type:bxgy",
        ),
    ),
    _cap(
        "shopify.get_discount",
        "Get a code or automatic discount by GID.",
        ["read_discounts"],
        {"discount_id": _discount_ref()},
        ["discount_id"],
    ),
    _cap(
        "shopify.count_discounts",
        "Count discounts, optionally matching a search filter.",
        ["read_discounts"],
        {"query": _str("Search filter, for example status:active")},
    ),
    _cap(
        "shopify.get_code_discount_by_code",
        "Find a code discount by the code customers enter.",
        ["read_discounts"],
        {"code": _str("Discount code, for example SUMMER10")},
        ["code"],
    ),
    *_discount_caps(),
    _cap(
        "shopify.add_discount_redeem_codes",
        "Add up to 250 codes to a code discount in a background job.",
        ["write_discounts"],
        {
            "discount_id": _code_discount_ref(),
            "codes": _arr("Codes as [{code}], for example [{code: SAVE-1}]"),
        },
        ["discount_id", "codes"],
        destructive=True,
    ),
    _cap(
        "shopify.get_discount_redeem_code_bulk_creation",
        "Check the progress and errors of an add_discount_redeem_codes job.",
        ["read_discounts"],
        {
            "bulk_creation_id": _str(
                "Bulk creation GID or numeric ID from add_discount_redeem_codes"
            )
        },
        ["bulk_creation_id"],
    ),
    _cap(
        "shopify.bulk_delete_discount_redeem_codes",
        "Delete codes from a code discount in a background job.",
        ["write_discounts"],
        {
            "discount_id": _code_discount_ref(),
            "redeem_code_ids": _ids(
                "Redeem code GIDs or numeric IDs from get_discount"
            ),
        },
        ["discount_id", "redeem_code_ids"],
        destructive=True,
    ),
]


def _market_ref():
    return _id_prop(
        "Market GID or numeric ID from list_markets", "shopify.list_markets", "markets"
    )


def _web_presence_ref():
    return _id_prop(
        "Web presence GID or numeric ID from list_web_presences",
        "shopify.list_web_presences",
        "web_presences",
        "subfolderSuffix",
    )


def _market_props():
    return {
        "name": _str("Market name shown in the admin"),
        "handle": _str("Unique handle, for example europe"),
        "status": _enum("Whether the market is live", ["ACTIVE", "DRAFT"]),
        "conditions": _obj(
            "Who belongs to it, for example {regionsCondition: {regions: [...]}}"
        ),
        "currency_settings": _obj(
            "Currency as {baseCurrency, localCurrencies} using GraphQL field names"
        ),
        "price_inclusions": _obj(
            "Tax and duty display as {inclusiveTaxPricingStrategy}"
        ),
    }


def _web_presence_props():
    return {
        "default_locale": _locale_prop("Default language code, for example en"),
        "alternate_locales": _ids("Other language codes from list_shop_locales"),
        "subfolder_suffix": _str("URL subfolder suffix, for example ca for /en-ca"),
    }


CAPABILITIES += [
    _cap(
        "shopify.list_markets",
        "List markets: the regions, locations, or companies the store sells to.",
        ["read_markets"],
        {
            "type": _enum(
                "Only markets of this type",
                ["NONE", "REGION", "LOCATION", "COMPANY_LOCATION"],
            ),
            **_sorted_cursor_props(
                "markets",
                [
                    "CREATED_AT",
                    "ID",
                    "MARKET_CONDITION_TYPES",
                    "MARKET_TYPE",
                    "NAME",
                    "STATUS",
                    "UPDATED_AT",
                ],
                "status:ACTIVE",
            ),
        },
    ),
    _cap(
        "shopify.get_market",
        "Get a market with its web presences.",
        ["read_markets"],
        {"market_id": _market_ref()},
        ["market_id"],
    ),
    _cap(
        "shopify.create_market",
        "Create a market from region, location, or company conditions, with currency settings.",
        ["read_markets", "write_markets"],
        {
            **_market_props(),
            "catalogs": _ids("Catalog GIDs to attach"),
            "web_presences": _ids("Web presence GIDs from list_web_presences"),
        },
        ["name"],
        destructive=True,
    ),
    _cap(
        "shopify.update_market",
        "Update a market's name, status, conditions, currency, or attachments.",
        ["read_markets", "write_markets"],
        {
            "market_id": _market_ref(),
            **_market_props(),
            "catalogs_to_add": _ids("Catalog GIDs to attach"),
            "catalogs_to_delete": _ids("Catalog GIDs to detach"),
            "web_presences_to_add": _ids("Web presence GIDs from list_web_presences"),
            "web_presences_to_delete": _ids("Web presence GIDs to detach"),
            "remove_currency_settings": _bool("Remove the market's currency settings"),
            "remove_price_inclusions": _bool("Remove the market's price inclusions"),
        },
        ["market_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_market",
        "Delete a market permanently.",
        ["read_markets", "write_markets"],
        {"market_id": _market_ref()},
        ["market_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_web_presences",
        "List web presences: the domains and subfolders that serve each market.",
        ["read_markets"],
        _cursor_props("web presences"),
    ),
    _cap(
        "shopify.create_web_presence",
        "Create a web presence on a domain or as a subfolder of the primary domain.",
        ["read_markets", "write_markets"],
        {
            "domain_id": _str("Domain GID or numeric ID; omit to use a subfolder"),
            **_web_presence_props(),
        },
        ["default_locale"],
        destructive=True,
    ),
    _cap(
        "shopify.update_web_presence",
        "Change a web presence's languages or subfolder.",
        ["read_markets", "write_markets"],
        {"web_presence_id": _web_presence_ref(), **_web_presence_props()},
        ["web_presence_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_web_presence",
        "Delete a web presence, removing its domain or subfolder from the storefront.",
        ["read_markets", "write_markets"],
        {"web_presence_id": _web_presence_ref()},
        ["web_presence_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_market_localizable_resources",
        "List metafields or metaobjects whose values can differ per market.",
        ["read_translations"],
        {
            "resource_type": _enum("Kind of resource", ["METAFIELD", "METAOBJECT"]),
            **_cursor_props("resources"),
        },
        ["resource_type"],
    ),
    _cap(
        "shopify.get_market_localizable_resource",
        "Get a resource's localizable content and its values in one market.",
        ["read_translations"],
        {
            "resource_id": _str("Resource GID from list_market_localizable_resources"),
            "market_id": _market_ref(),
        },
        ["resource_id", "market_id"],
    ),
    _cap(
        "shopify.register_market_localizations",
        "Set market specific values for a resource's content.",
        ["write_translations"],
        {
            "resource_id": _str("Resource GID from list_market_localizable_resources"),
            "market_localizations": _arr(
                "Values as [{marketId, key, value, marketLocalizableContentDigest}]"
            ),
        },
        ["resource_id", "market_localizations"],
        destructive=True,
    ),
    _cap(
        "shopify.remove_market_localizations",
        "Remove market specific values for the given keys and markets.",
        ["write_translations"],
        {
            "resource_id": _str("Resource GID from list_market_localizable_resources"),
            "market_localization_keys": _ids(
                "Content keys from get_market_localizable_resource"
            ),
            "market_ids": _ids("Market GIDs or numeric IDs from list_markets"),
        },
        ["resource_id", "market_localization_keys", "market_ids"],
        destructive=True,
    ),
]


def _segment_ref():
    return _id_prop(
        "Segment GID or numeric ID from list_segments",
        "shopify.list_segments",
        "segments",
    )


CAPABILITIES += [
    _cap(
        "shopify.list_segments",
        "List customer segments with their segment queries.",
        ["read_customers"],
        _sorted_cursor_props(
            "segments",
            ["CREATION_DATE", "ID", "LAST_EDIT_DATE", "RELEVANCE"],
            "name:VIP",
        ),
    ),
    _cap(
        "shopify.get_segment",
        "Get a customer segment.",
        ["read_customers"],
        {"segment_id": _segment_ref()},
        ["segment_id"],
    ),
    _cap(
        "shopify.count_segments",
        "Count the store's customer segments.",
        ["read_customers"],
    ),
    _cap(
        "shopify.create_segment",
        "Create a customer segment from a segment query.",
        ["write_customers"],
        {
            "name": _str("Segment name shown in the admin"),
            "query": _str("Segment query, for example number_of_orders > 3"),
        },
        ["name", "query"],
        destructive=True,
    ),
    _cap(
        "shopify.update_segment",
        "Rename a customer segment or change its query.",
        ["write_customers"],
        {
            "segment_id": _segment_ref(),
            "name": _str("New segment name"),
            "query": _str("New segment query, for example amount_spent > 100"),
        },
        ["segment_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_segment",
        "Delete a customer segment.",
        ["write_customers"],
        {"segment_id": _segment_ref()},
        ["segment_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_segment_members",
        "List the customers in a segment.",
        ["read_customers"],
        {
            "segment_id": _segment_ref(),
            "sort_key": _str("Member field to sort by, for example amount_spent"),
            "reverse": _bool("Reverse the sort order"),
            **_cursor_props("members"),
        },
        ["segment_id"],
    ),
    _cap(
        "shopify.list_segment_filters",
        "List the filters available for writing segment queries.",
        ["read_customers"],
        _cursor_props("filters"),
    ),
    _cap(
        "shopify.get_customer_segment_membership",
        "Check which of the given segments a customer belongs to.",
        ["read_customers"],
        {
            "segment_ids": _ids("Segment GIDs or numeric IDs from list_segments"),
            "customer_id": _customer_ref(),
        },
        ["segment_ids", "customer_id"],
    ),
]


def _return_ref():
    return _str("Return GID or numeric ID from list_order_returns")


def _return_order_ref():
    return {**_order_ref(), "description": "Order ID from list_orders or its GID"}


def _return_shipping_fee():
    return _obj("Fee charged to the customer as {amount: {amount, currencyCode}}")


def _notify_customer():
    return _bool("Email the customer about the change")


CAPABILITIES += [
    _cap(
        "shopify.list_returnable_fulfillments",
        "List an order's fulfillments with the line items that can still be returned.",
        ["read_returns"],
        {"order_id": _return_order_ref(), **_cursor_props("fulfillments")},
        ["order_id"],
    ),
    _cap(
        "shopify.list_order_returns",
        "List up to 50 returns of an order with status and quantity; get_return has line items.",
        ["read_returns"],
        {"order_id": _return_order_ref()},
        ["order_id"],
    ),
    _cap(
        "shopify.get_return",
        "Get a return with its line items and reverse fulfillment orders.",
        ["read_returns"],
        {"return_id": _return_ref()},
        ["return_id"],
    ),
    _cap(
        "shopify.calculate_return",
        "Preview the amounts of a return before creating it.",
        ["read_returns"],
        {
            "order_id": _return_order_ref(),
            "return_line_items": _arr(
                "Items as [{fulfillmentLineItemId, quantity}] from returnable fulfillments"
            ),
            "exchange_line_items": _arr("Exchange items as [{variantId, quantity}]"),
            "return_shipping_fee": _return_shipping_fee(),
        },
        ["order_id"],
    ),
    _cap(
        "shopify.create_return",
        "Create an open return for fulfilled items of an order.",
        ["write_returns"],
        {
            "order_id": _return_order_ref(),
            "return_line_items": _arr(
                "Items as [{fulfillmentLineItemId, quantity, returnReasonNote}]"
            ),
            "exchange_line_items": _arr("Exchange items as [{variantId, quantity}]"),
            "return_shipping_fee": _return_shipping_fee(),
            "requested_at": _datetime("When the customer asked for the return"),
        },
        ["order_id", "return_line_items"],
        destructive=True,
    ),
    _cap(
        "shopify.request_return",
        "Create a return request that waits for merchant approval.",
        ["write_returns"],
        {
            "order_id": _return_order_ref(),
            "return_line_items": _arr(
                "Items as [{fulfillmentLineItemId, quantity, customerNote}]"
            ),
            "return_shipping_fee": _return_shipping_fee(),
        },
        ["order_id", "return_line_items"],
        destructive=True,
    ),
    _cap(
        "shopify.approve_return_request",
        "Approve a requested return so it opens.",
        ["write_returns"],
        {"return_id": _return_ref(), "notify_customer": _notify_customer()},
        ["return_id"],
        destructive=True,
    ),
    _cap(
        "shopify.decline_return_request",
        "Decline a requested return.",
        ["write_returns"],
        {
            "return_id": _return_ref(),
            "decline_reason": _enum(
                "Why it was declined", ["RETURN_PERIOD_ENDED", "FINAL_SALE", "OTHER"]
            ),
            "decline_note": _str("Message shown to the customer"),
            "notify_customer": _notify_customer(),
        },
        ["return_id", "decline_reason"],
        destructive=True,
    ),
    _cap(
        "shopify.cancel_return",
        "Cancel a return before any of it is processed; its items count as fulfilled again.",
        ["write_returns"],
        {"return_id": _return_ref()},
        ["return_id"],
        destructive=True,
    ),
    _cap(
        "shopify.close_return",
        "Close a return that needs no further action.",
        ["write_returns"],
        {"return_id": _return_ref()},
        ["return_id"],
        destructive=True,
    ),
    _cap(
        "shopify.reopen_return",
        "Reopen a closed return.",
        ["write_returns"],
        {"return_id": _return_ref()},
        ["return_id"],
        destructive=True,
    ),
    _cap(
        "shopify.process_return",
        "Process returned and exchange items and optionally refund the customer.",
        ["write_returns"],
        {
            "return_id": _return_ref(),
            "return_line_items": _arr(
                "Items as [{id, quantity, dispositions}] from get_return"
            ),
            "exchange_line_items": _arr(
                "Exchange items as [{id, quantity}] from get_return"
            ),
            "refund_duties": _arr("Duties to refund as [{dutyId, refundType}]"),
            "refund_shipping": _obj(
                "Shipping refund as {shippingRefundAmount} or {fullRefund}"
            ),
            "financial_transfer": _obj(
                "Refund as {issueRefund: {allowOverRefunding, orderTransactions}}"
            ),
            "note": _str("Note saved on the refund"),
            "notify_customer": _notify_customer(),
        },
        ["return_id"],
        destructive=True,
    ),
    _cap(
        "shopify.create_reverse_delivery",
        "Add a return shipment with tracking or a label to a reverse fulfillment order.",
        ["write_returns"],
        {
            "reverse_fulfillment_order_id": _str(
                "Reverse fulfillment order GID or numeric ID from get_return"
            ),
            "line_items": _arr(
                "Items as [{reverseFulfillmentOrderLineItemId, quantity}] from get_return"
            ),
            "tracking": _obj("Tracking as {number, url}"),
            "label": _obj("Return label as {fileUrl}"),
            "notify_customer": _notify_customer(),
        },
        ["reverse_fulfillment_order_id", "line_items"],
        destructive=True,
    ),
    _cap(
        "shopify.dispose_reverse_fulfillment_order_items",
        "Record what happened to returned items: restocked, not restocked, or missing.",
        ["write_returns"],
        {
            "dispositions": _arr(
                "As [{reverseFulfillmentOrderLineItemId, quantity, dispositionType, locationId}]"
            )
        },
        ["dispositions"],
        destructive=True,
    ),
]


def _calculated_order_ref():
    return _str("Calculated order GID or numeric ID from begin_order_edit")


def _calculated_line_item_ref():
    return _str("Calculated line item GID or numeric ID from begin_order_edit")


def _discount_application_ref():
    return _str("Discount application GID from the calculated order")


def _shipping_line_ref():
    return _str("Calculated shipping line GID or numeric ID from begin_order_edit")


def _order_edit_discount():
    return _obj(
        "Discount as {description, percentValue} or {fixedValue: {amount, ...}}"
    )


def _order_edit_cap(capability_id, description, properties, required=()):
    return _cap(
        capability_id,
        description,
        ["write_order_edits"],
        {"calculated_order_id": _calculated_order_ref(), **properties},
        ["calculated_order_id", *required],
        destructive=True,
    )


CAPABILITIES += [
    _cap(
        "shopify.begin_order_edit",
        "Start editing an order; returns a calculated order to stage changes on.",
        ["write_order_edits"],
        {"order_id": _return_order_ref()},
        ["order_id"],
        destructive=True,
    ),
    _order_edit_cap(
        "shopify.add_order_edit_variant",
        "Stage adding a product variant to the order being edited.",
        {
            "variant_id": {
                **_variant_ref(),
                "description": "Variant ID from list_variants or its GID",
            },
            "quantity": _int("Quantity to add", minimum=1),
            "location_id": _location_id_prop(
                "Location to fulfill from, from list_locations"
            ),
            "allow_duplicates": _bool(
                "Add a new line even if the variant is already on it"
            ),
        },
        ["variant_id", "quantity"],
    ),
    _order_edit_cap(
        "shopify.add_order_edit_custom_item",
        "Stage adding a custom line item that is not a product.",
        {
            "title": _str("Line item title"),
            "price": _money_input("Unit price"),
            "quantity": _int("Quantity to add", minimum=1),
            "location_id": _location_id_prop(
                "Location to fulfill from, from list_locations"
            ),
            "taxable": _bool("Whether the item is taxed"),
            "requires_shipping": _bool("Whether the item needs shipping"),
        },
        ["title", "price", "quantity"],
    ),
    _order_edit_cap(
        "shopify.set_order_edit_quantity",
        "Stage a new quantity for a line item; 0 removes it.",
        {
            "line_item_id": _calculated_line_item_ref(),
            "quantity": _int("New quantity", minimum=0),
            "restock": _bool("Restock removed units"),
        },
        ["line_item_id", "quantity"],
    ),
    _order_edit_cap(
        "shopify.add_order_edit_line_item_discount",
        "Stage a discount on a line item added during the edit.",
        {
            "line_item_id": _calculated_line_item_ref(),
            "discount": _order_edit_discount(),
        },
        ["line_item_id", "discount"],
    ),
    _order_edit_cap(
        "shopify.update_order_edit_discount",
        "Change a discount staged during the edit.",
        {
            "discount_application_id": _discount_application_ref(),
            "discount": _order_edit_discount(),
        },
        ["discount_application_id", "discount"],
    ),
    _order_edit_cap(
        "shopify.remove_order_edit_discount",
        "Remove a discount staged during the edit.",
        {"discount_application_id": _discount_application_ref()},
        ["discount_application_id"],
    ),
    _order_edit_cap(
        "shopify.add_order_edit_shipping_line",
        "Stage a new shipping line.",
        {
            "shipping_line": _obj(
                "Shipping line as {title, price: {amount, currencyCode}}"
            )
        },
        ["shipping_line"],
    ),
    _order_edit_cap(
        "shopify.update_order_edit_shipping_line",
        "Change the title or price of a shipping line added during the edit.",
        {
            "shipping_line_id": _shipping_line_ref(),
            "shipping_line": _obj(
                "New values as {title, price: {amount, currencyCode}}"
            ),
        },
        ["shipping_line_id", "shipping_line"],
    ),
    _order_edit_cap(
        "shopify.remove_order_edit_shipping_line",
        "Remove a shipping line from the order being edited.",
        {"shipping_line_id": _shipping_line_ref()},
        ["shipping_line_id"],
    ),
    _order_edit_cap(
        "shopify.commit_order_edit",
        "Apply the staged changes to the order.",
        {
            "notify_customer": _notify_customer(),
            "staff_note": _str("Internal note about the edit"),
        },
    ),
]


def _selling_plan_group_ref():
    return _id_prop(
        "Selling plan group GID or numeric ID from list_selling_plan_groups",
        "shopify.list_selling_plan_groups",
        "selling_plan_groups",
    )


def _selling_plan_group_props():
    return {
        "name": _str("Group name shown to customers, for example Subscribe and save"),
        "merchant_code": _str("Internal code shown in the admin"),
        "description": _str("Description shown to customers"),
        "options": _ids("Option names, for example [Delivery every]"),
        "position": _int("Display order among the product's selling plan groups"),
        "selling_plans_to_create": _arr(
            "Plans as [{name, options, category, billingPolicy, deliveryPolicy}]"
        ),
    }


def _selling_plan_member_cap(capability_id, description, param, ids_description):
    return _cap(
        capability_id,
        description,
        ["write_products", "write_purchase_options"],
        {
            "selling_plan_group_id": _selling_plan_group_ref(),
            param: _ids(ids_description),
        },
        ["selling_plan_group_id", param],
        destructive=True,
    )


CAPABILITIES += [
    _cap(
        "shopify.list_selling_plan_groups",
        "List selling plan groups: subscription and purchase option offers.",
        ["read_purchase_options"],
        _sorted_cursor_props(
            "groups", ["CREATED_AT", "ID", "NAME", "UPDATED_AT"], "name:Subscribe"
        ),
    ),
    _cap(
        "shopify.get_selling_plan_group",
        "Get a selling plan group with its plans.",
        ["read_purchase_options"],
        {"selling_plan_group_id": _selling_plan_group_ref()},
        ["selling_plan_group_id"],
    ),
    _cap(
        "shopify.create_selling_plan_group",
        "Create a selling plan group and optionally attach products or variants.",
        ["write_products", "write_purchase_options"],
        {
            **_selling_plan_group_props(),
            "resources": _obj("Attach as {productIds, productVariantIds} using GIDs"),
        },
        ["name", "options", "selling_plans_to_create"],
        destructive=True,
    ),
    _cap(
        "shopify.update_selling_plan_group",
        "Update a selling plan group and create, update, or delete its plans.",
        ["write_products", "write_purchase_options"],
        {
            "selling_plan_group_id": _selling_plan_group_ref(),
            **_selling_plan_group_props(),
            "selling_plans_to_update": _arr("Plans to change as [{id, ...}]"),
            "selling_plans_to_delete": _ids(
                "Selling plan GIDs from get_selling_plan_group"
            ),
        },
        ["selling_plan_group_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_selling_plan_group",
        "Delete a selling plan group and its plans, removing them from products.",
        ["write_products", "write_purchase_options"],
        {"selling_plan_group_id": _selling_plan_group_ref()},
        ["selling_plan_group_id"],
        destructive=True,
    ),
    _selling_plan_member_cap(
        "shopify.add_selling_plan_group_products",
        "Offer a selling plan group on products.",
        "product_ids",
        "Product IDs from list_products or their GIDs",
    ),
    _selling_plan_member_cap(
        "shopify.remove_selling_plan_group_products",
        "Stop offering a selling plan group on products.",
        "product_ids",
        "Product IDs from list_products or their GIDs",
    ),
    _selling_plan_member_cap(
        "shopify.add_selling_plan_group_variants",
        "Offer a selling plan group on specific variants.",
        "variant_ids",
        "Variant IDs from list_variants or their GIDs",
    ),
    _selling_plan_member_cap(
        "shopify.remove_selling_plan_group_variants",
        "Stop offering a selling plan group on specific variants.",
        "variant_ids",
        "Variant IDs from list_variants or their GIDs",
    ),
]


def _company_ref():
    return _id_prop(
        "Company GID or numeric ID from list_companies",
        "shopify.list_companies",
        "companies",
    )


def _company_location_ref():
    return _id_prop(
        "Company location GID or numeric ID from list_company_locations",
        "shopify.list_company_locations",
        "company_locations",
    )


def _company_contact_ref():
    return _str("Company contact GID or numeric ID from get_company")


def _company_location_props():
    return {
        "name": _str("Location name, for example Head office"),
        "phone": _str("Phone number"),
        "locale": _locale_prop("Language code for emails, for example en"),
        "external_id": _str("ID from an external system"),
        "note": _str("Internal note"),
        "buyer_experience_configuration": _obj(
            "Checkout settings as {checkoutToDraft, paymentTermsTemplateId, editableShippingAddress}"
        ),
    }


def _company_address():
    return _obj("Address as {address1, city, zoneCode, countryCode, zip, recipient}")


def _company_contact_props():
    return {
        "first_name": _str("Contact first name"),
        "last_name": _str("Contact last name"),
        "email": _str("Contact email address"),
        "title": _str("Job title"),
        "locale": _locale_prop("Language code for emails, for example en"),
        "phone": _str("Phone number"),
    }


CAPABILITIES += [
    _cap(
        "shopify.list_companies",
        "List B2B companies.",
        ["read_companies"],
        _sorted_cursor_props(
            "companies",
            [
                "CREATED_AT",
                "ID",
                "NAME",
                "ORDER_COUNT",
                "SINCE_DATE",
                "TOTAL_SPENT",
                "UPDATED_AT",
            ],
            "name:Acme",
        ),
    ),
    _cap(
        "shopify.get_company",
        "Get a B2B company with its locations, contacts, and roles.",
        ["read_companies"],
        {"company_id": _company_ref()},
        ["company_id"],
    ),
    _cap("shopify.count_companies", "Count B2B companies.", ["read_companies"]),
    _cap(
        "shopify.create_company",
        "Create a B2B company, optionally with a first contact and location.",
        ["write_companies"],
        {
            "company": _obj("Company as {name, note, externalId, customerSince}"),
            "company_contact": _obj("Contact as {firstName, lastName, email, title}"),
            "company_location": _obj(
                "Location as {name, billingAddress, shippingAddress, billingSameAsShipping}"
            ),
        },
        ["company"],
        destructive=True,
    ),
    _cap(
        "shopify.update_company",
        "Update a B2B company's name, note, external ID, or customer since date.",
        ["write_companies"],
        {
            "company_id": _company_ref(),
            "name": _str("Company name"),
            "note": _str("Internal note"),
            "external_id": _str("ID from an external system"),
            "customer_since": _datetime("When the company became a customer"),
        },
        ["company_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_company",
        "Delete a B2B company with its locations and contacts.",
        ["write_companies"],
        {"company_id": _company_ref()},
        ["company_id"],
        destructive=True,
    ),
    _cap(
        "shopify.list_company_locations",
        "List B2B company locations across all companies.",
        ["read_companies"],
        _sorted_cursor_props(
            "locations",
            [
                "COMPANY_AND_LOCATION_NAME",
                "COMPANY_ID",
                "CREATED_AT",
                "ID",
                "NAME",
                "RELEVANCE",
                "UPDATED_AT",
            ],
            "company_id:1",
        ),
    ),
    _cap(
        "shopify.get_company_location",
        "Get a B2B company location with its addresses.",
        ["read_companies"],
        {"company_location_id": _company_location_ref()},
        ["company_location_id"],
    ),
    _cap(
        "shopify.create_company_location",
        "Add a location to a B2B company.",
        ["write_companies"],
        {
            "company_id": _company_ref(),
            **_company_location_props(),
            "billing_address": _company_address(),
            "shipping_address": _company_address(),
            "billing_same_as_shipping": _bool("Use the shipping address for billing"),
            "tax_exempt": _bool("Whether the location is exempt from tax"),
            "tax_registration_id": _str("Tax registration number"),
        },
        ["company_id"],
        destructive=True,
    ),
    _cap(
        "shopify.update_company_location",
        "Update a B2B company location's details or checkout settings.",
        ["write_companies"],
        {"company_location_id": _company_location_ref(), **_company_location_props()},
        ["company_location_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_company_location",
        "Delete a B2B company location.",
        ["write_companies"],
        {"company_location_id": _company_location_ref()},
        ["company_location_id"],
        destructive=True,
    ),
    _cap(
        "shopify.get_company_contact",
        "Get a B2B company contact with its role assignments.",
        ["read_companies"],
        {"company_contact_id": _company_contact_ref()},
        ["company_contact_id"],
    ),
    _cap(
        "shopify.create_company_contact",
        "Create a contact for a B2B company and a matching customer.",
        ["write_companies"],
        {"company_id": _company_ref(), **_company_contact_props()},
        ["company_id"],
        destructive=True,
    ),
    _cap(
        "shopify.update_company_contact",
        "Update a B2B company contact.",
        ["write_companies"],
        {"company_contact_id": _company_contact_ref(), **_company_contact_props()},
        ["company_contact_id"],
        destructive=True,
    ),
    _cap(
        "shopify.delete_company_contact",
        "Delete a B2B company contact.",
        ["write_companies"],
        {"company_contact_id": _company_contact_ref()},
        ["company_contact_id"],
        destructive=True,
    ),
    _cap(
        "shopify.assign_customer_as_company_contact",
        "Make an existing customer a contact of a B2B company.",
        ["write_companies"],
        {"company_id": _company_ref(), "customer_id": _customer_ref()},
        ["company_id", "customer_id"],
        destructive=True,
    ),
    _cap(
        "shopify.assign_company_main_contact",
        "Make a contact the main contact of a B2B company.",
        ["write_companies"],
        {"company_id": _company_ref(), "company_contact_id": _company_contact_ref()},
        ["company_id", "company_contact_id"],
        destructive=True,
    ),
    _cap(
        "shopify.revoke_company_main_contact",
        "Remove the main contact of a B2B company.",
        ["write_companies"],
        {"company_id": _company_ref()},
        ["company_id"],
        destructive=True,
    ),
    _cap(
        "shopify.assign_company_contact_roles",
        "Give a contact roles at company locations.",
        ["write_companies"],
        {
            "company_contact_id": _company_contact_ref(),
            "roles_to_assign": _arr(
                "Roles as [{companyContactRoleId, companyLocationId}] from get_company"
            ),
        },
        ["company_contact_id", "roles_to_assign"],
        destructive=True,
    ),
    _cap(
        "shopify.revoke_company_contact_roles",
        "Remove role assignments from a contact.",
        ["write_companies"],
        {
            "company_contact_id": _company_contact_ref(),
            "role_assignment_ids": _ids(
                "Role assignment GIDs from get_company_contact"
            ),
        },
        ["company_contact_id", "role_assignment_ids"],
        destructive=True,
    ),
]


def _store_credit_account_ref():
    return _str(
        "Store credit account GID or numeric ID from list_customer_store_credit_accounts"
    )


def _gift_card_gid_ref():
    return {
        **_gift_card_ref(),
        "description": "Gift card ID from list_gift_cards or its GID",
    }


CAPABILITIES += [
    _cap(
        "shopify.get_store_credit_account",
        "Get a store credit account with its balance and recent transactions.",
        ["read_store_credit_accounts"],
        {"store_credit_account_id": _store_credit_account_ref()},
        ["store_credit_account_id"],
    ),
    _cap(
        "shopify.list_customer_store_credit_accounts",
        "List a customer's store credit accounts and balances.",
        ["read_store_credit_accounts"],
        {"customer_id": _customer_ref()},
        ["customer_id"],
    ),
    _cap(
        "shopify.credit_store_credit_account",
        "Add store credit to an account, or to a customer's account in that currency.",
        ["write_store_credit_account_transactions"],
        {
            "store_credit_account_id": _str(
                "Store credit account GID, or a customer or company location GID"
            ),
            "amount": _money_input("Amount to add"),
            "expires_at": _datetime("When this credit expires"),
            "notify": _bool("Email the account owner about the credit"),
        },
        ["store_credit_account_id", "amount"],
        destructive=True,
    ),
    _cap(
        "shopify.debit_store_credit_account",
        "Remove store credit from an account.",
        ["write_store_credit_account_transactions"],
        {
            "store_credit_account_id": _str(
                "Store credit account GID, or a customer or company location GID"
            ),
            "amount": _money_input("Amount to remove"),
        },
        ["store_credit_account_id", "amount"],
        destructive=True,
    ),
    _cap(
        "shopify.credit_gift_card",
        "Add funds to a gift card.",
        ["write_gift_card_transactions"],
        {
            "gift_card_id": _gift_card_gid_ref(),
            "amount": _money_input("Amount to add in the gift card's currency"),
            "note": _str("Note saved on the transaction"),
            "processed_at": _datetime("When the transaction happened; defaults to now"),
        },
        ["gift_card_id", "amount"],
        destructive=True,
    ),
    _cap(
        "shopify.debit_gift_card",
        "Take funds off a gift card.",
        ["write_gift_card_transactions"],
        {
            "gift_card_id": _gift_card_gid_ref(),
            "amount": _money_input("Amount to remove in the gift card's currency"),
            "note": _str("Note saved on the transaction"),
            "processed_at": _datetime("When the transaction happened; defaults to now"),
        },
        ["gift_card_id", "amount"],
        destructive=True,
    ),
    _cap(
        "shopify.send_gift_card_notification_to_customer",
        "Email the gift card to the customer who owns it.",
        ["write_gift_cards"],
        {"gift_card_id": _gift_card_gid_ref()},
        ["gift_card_id"],
        destructive=True,
    ),
    _cap(
        "shopify.send_gift_card_notification_to_recipient",
        "Email the gift card to its recipient.",
        ["write_gift_cards"],
        {"gift_card_id": _gift_card_gid_ref()},
        ["gift_card_id"],
        destructive=True,
    ),
]


def _inventory_reason():
    return _str(
        "Reason such as correction, received, damaged, or cycle_count_available"
    )


def _inventory_names():
    return _str("Quantity state such as available, on_hand, damaged, or reserved")


def _reference_document_uri():
    return _str("URI of the document behind the change, for example gid://my-app/PO/1")


CAPABILITIES += [
    _cap(
        "shopify.get_inventory_item_levels",
        "Get an inventory item's quantities by state at each location.",
        ["read_inventory"],
        {
            "inventory_item_id": _id_prop(
                "Inventory item ID from list_inventory_items or its GID"
            ),
            "names": _ids(
                "States to return, for example [available, on_hand, committed]"
            ),
        },
        ["inventory_item_id", "names"],
    ),
    _cap(
        "shopify.adjust_inventory_quantities",
        "Change inventory quantities of one state by a delta at given locations.",
        ["write_inventory"],
        {
            "reason": _inventory_reason(),
            "name": _inventory_names(),
            "reference_document_uri": _reference_document_uri(),
            "changes": _arr(
                "Changes as [{inventoryItemId, locationId, delta}] using GIDs"
            ),
            "idempotency_key": _idempotency_key(),
        },
        ["reason", "name", "changes", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "shopify.move_inventory_quantities",
        "Move inventory between quantity states, for example available to damaged.",
        ["write_inventory"],
        {
            "reason": _inventory_reason(),
            "reference_document_uri": _reference_document_uri(),
            "changes": _arr(
                "Moves as [{inventoryItemId, quantity, from: {locationId, name}, to}]"
            ),
            "idempotency_key": _idempotency_key(),
        },
        ["reason", "reference_document_uri", "changes", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "shopify.set_inventory_quantities",
        "Set absolute inventory quantities of one state at given locations.",
        ["write_inventory"],
        {
            "reason": _inventory_reason(),
            "name": _str("Quantity state to set: available or on_hand"),
            "reference_document_uri": _reference_document_uri(),
            "quantities": _arr(
                "As [{inventoryItemId, locationId, quantity, changeFromQuantity}] using GIDs"
            ),
            "idempotency_key": _idempotency_key(),
        },
        ["reason", "name", "quantities", "idempotency_key"],
        destructive=True,
    ),
]


def _transfer_ref():
    return _id_prop(
        "Inventory transfer GID or numeric ID from list_inventory_transfers",
        "shopify.list_inventory_transfers",
        "inventory_transfers",
    )


def _transfer_props():
    return {
        "origin_location_id": _location_id_prop(
            "Location sending stock, from list_locations"
        ),
        "destination_location_id": _location_id_prop(
            "Location receiving stock, from list_locations"
        ),
        "note": _str("Internal note"),
        "tags": _ids("Tags for the transfer"),
        "reference_name": _str("Reference such as a purchase order number"),
    }


def _transfer_line_items():
    return _arr("Items as [{inventoryItemId, quantity}] using inventory item GIDs")


def _transfer_cap(capability_id, description, extra=None, required=()):
    return _cap(
        capability_id,
        description,
        ["write_inventory_transfers"],
        {"inventory_transfer_id": _transfer_ref(), **(extra or {})},
        ["inventory_transfer_id", *required],
        destructive=True,
    )


CAPABILITIES += [
    _cap(
        "shopify.list_inventory_transfers",
        "List inventory transfers between locations.",
        ["read_inventory_transfers"],
        _sorted_cursor_props(
            "transfers",
            [
                "CREATED_AT",
                "DESTINATION_NAME",
                "EXPECTED_SHIPMENT_ARRIVAL",
                "ID",
                "NAME",
                "ORIGIN_NAME",
                "SOURCE_NAME",
                "STATUS",
            ],
            "status:draft",
        ),
    ),
    _cap(
        "shopify.get_inventory_transfer",
        "Get an inventory transfer with its line items and shipments.",
        ["read_inventory_transfers"],
        {"inventory_transfer_id": _transfer_ref()},
        ["inventory_transfer_id"],
    ),
    _cap(
        "shopify.create_inventory_transfer",
        "Create a draft inventory transfer between locations.",
        ["write_inventory_transfers"],
        {
            **_transfer_props(),
            "line_items": _transfer_line_items(),
            "date_created": _datetime("Creation date to record; defaults to now"),
            "idempotency_key": _idempotency_key(),
        },
        ["line_items", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "shopify.create_ready_to_ship_inventory_transfer",
        "Create an inventory transfer that is ready to ship and reserves stock.",
        ["write_inventory_transfers"],
        {
            **_transfer_props(),
            "line_items": _transfer_line_items(),
            "date_created": _datetime("Creation date to record; defaults to now"),
            "idempotency_key": _idempotency_key(),
        },
        ["line_items", "idempotency_key"],
        destructive=True,
    ),
    _transfer_cap(
        "shopify.edit_inventory_transfer",
        "Change an inventory transfer's locations, date, note, tags, or reference.",
        {**_transfer_props(), "date_created": _str("Creation date as YYYY-MM-DD")},
    ),
    _transfer_cap(
        "shopify.set_inventory_transfer_items",
        "Set the quantities of items on an inventory transfer.",
        {"line_items": _transfer_line_items(), "idempotency_key": _idempotency_key()},
        ["line_items", "idempotency_key"],
    ),
    _transfer_cap(
        "shopify.remove_inventory_transfer_items",
        "Remove line items from an inventory transfer.",
        {
            "transfer_line_item_ids": _ids(
                "Transfer line item GIDs or numeric IDs from get_inventory_transfer"
            )
        },
        ["transfer_line_item_ids"],
    ),
    _transfer_cap(
        "shopify.mark_inventory_transfer_ready_to_ship",
        "Mark a draft inventory transfer ready to ship.",
    ),
    _transfer_cap(
        "shopify.cancel_inventory_transfer",
        "Cancel an inventory transfer, setting its status to canceled.",
    ),
    _transfer_cap(
        "shopify.delete_inventory_transfer", "Delete a draft inventory transfer."
    ),
    _transfer_cap(
        "shopify.duplicate_inventory_transfer",
        "Copy an inventory transfer into a new draft.",
        {"idempotency_key": _idempotency_key()},
        ["idempotency_key"],
    ),
]


def _shipment_ref():
    return _str("Inventory shipment GID or numeric ID from get_inventory_transfer")


def _shipment_line_items():
    return _arr("Items as [{inventoryItemId, quantity}] using inventory item GIDs")


def _shipment_tracking():
    return _obj("Tracking as {trackingNumber, company, trackingUrl, arrivesAt}")


def _shipment_cap(capability_id, description, extra=None, required=(), scope=None):
    return _cap(
        capability_id,
        description,
        [scope or "write_inventory_shipments"],
        {"inventory_shipment_id": _shipment_ref(), **(extra or {})},
        ["inventory_shipment_id", *required],
        destructive=True,
    )


def _shipment_create_props():
    return {
        "inventory_transfer_id": _transfer_ref(),
        "line_items": _shipment_line_items(),
        "tracking": _shipment_tracking(),
        "date_created": _datetime("Creation date to record; defaults to now"),
        "idempotency_key": _idempotency_key(),
    }


CAPABILITIES += [
    _cap(
        "shopify.get_inventory_shipment",
        "Get an inventory shipment with its tracking and line items.",
        ["read_inventory_shipments"],
        {"inventory_shipment_id": _shipment_ref()},
        ["inventory_shipment_id"],
    ),
    _cap(
        "shopify.create_inventory_shipment",
        "Create a draft shipment for an inventory transfer.",
        ["write_inventory_shipments"],
        _shipment_create_props(),
        ["inventory_transfer_id", "line_items", "idempotency_key"],
        destructive=True,
    ),
    _cap(
        "shopify.create_in_transit_inventory_shipment",
        "Create a shipment for an inventory transfer that is already in transit.",
        ["write_inventory_shipments"],
        _shipment_create_props(),
        ["inventory_transfer_id", "line_items", "idempotency_key"],
        destructive=True,
    ),
    _shipment_cap(
        "shopify.add_inventory_shipment_items",
        "Add line items with quantities to an inventory shipment.",
        {"line_items": _shipment_line_items(), "idempotency_key": _idempotency_key()},
        ["line_items", "idempotency_key"],
    ),
    _shipment_cap(
        "shopify.remove_inventory_shipment_items",
        "Remove line items from an inventory shipment by line item ID.",
        {
            "shipment_line_item_ids": _ids(
                "Shipment line item GIDs or numeric IDs from get_inventory_shipment"
            )
        },
        ["shipment_line_item_ids"],
    ),
    _shipment_cap(
        "shopify.mark_inventory_shipment_in_transit",
        "Mark a draft inventory shipment as in transit.",
        {"date_shipped": _datetime("When it shipped; defaults to now")},
    ),
    _shipment_cap(
        "shopify.set_inventory_shipment_tracking",
        "Set the tracking details of an inventory shipment.",
        {"tracking": _shipment_tracking()},
        ["tracking"],
    ),
    _shipment_cap(
        "shopify.update_inventory_shipment_item_quantities",
        "Change the quantities of items on an inventory shipment.",
        {
            "items": _arr(
                "Items as [{shipmentLineItemId, quantity}] from get_inventory_shipment"
            )
        },
        ["items"],
    ),
    _shipment_cap(
        "shopify.receive_inventory_shipment",
        "Receive items of an inventory shipment as accepted or rejected.",
        {
            "line_items": _arr(
                "Items as [{shipmentLineItemId, quantity, reason}]; reason is ACCEPTED or REJECTED"
            ),
            "date_received": _datetime("When it arrived; defaults to now"),
            "bulk_receive_action": _enum(
                "Receive every remaining item with this outcome",
                ["ACCEPTED", "REJECTED"],
            ),
            "idempotency_key": _idempotency_key(),
        },
        ["idempotency_key"],
        scope="write_inventory_shipments_received_items",
    ),
    _shipment_cap(
        "shopify.delete_inventory_shipment",
        "Delete an inventory shipment from its transfer.",
    ),
]


def _bulk_operation_ref():
    return _id_prop(
        "Bulk operation GID or numeric ID from list_bulk_operations",
        "shopify.list_bulk_operations",
        "bulk_operations",
        "status",
    )


CAPABILITIES += [
    _cap(
        "shopify.list_bulk_operations",
        "List this app's bulk operations with status and result file links.",
        _SHOP_READ,
        _sorted_cursor_props(
            "operations", ["COMPLETED_AT", "CREATED_AT"], "status:RUNNING"
        ),
    ),
    _cap(
        "shopify.get_bulk_operation",
        "Get a bulk operation's status and result file link.",
        _SHOP_READ,
        {"bulk_operation_id": _bulk_operation_ref()},
        ["bulk_operation_id"],
    ),
    _cap(
        "shopify.cancel_bulk_operation",
        "Cancel a running bulk operation.",
        _SHOP_WRITE,
        {"bulk_operation_id": _bulk_operation_ref()},
        ["bulk_operation_id"],
        destructive=True,
    ),
]


CAPABILITIES += [
    _cap(
        "shopify.mark_order_as_paid",
        "Record a payment for an order's full outstanding balance, or capture its authorization.",
        ["write_orders"],
        {"order_id": _return_order_ref()},
        ["order_id"],
        destructive=True,
    ),
]

for _declared in CAPABILITIES:
    _page_limit = GQL_PAGE_LIMITS.get(_declared["capability_id"])
    if _page_limit:
        _limit = _declared["parameter_schema"]["properties"]["limit"]
        _limit["maximum"], _limit["default"] = _page_limit

_SCOPE_OPTIONS = [
    ("shop_settings", "Read store settings, webhooks, events, and bulk jobs", True),
    ("shop_admin", "Manage webhooks, store metafields, and bulk jobs", False),
    ("read_products", "Read products and inventory", True),
    ("write_products", "Create and modify products", False),
    ("read_orders", "Read orders and customers", True),
    ("write_orders", "Modify, cancel, and refund orders", False),
    ("write_fulfillments", "Create fulfillments and shipments", False),
    ("read_customers", "Read customer records", True),
    ("read_inventory", "Read inventory levels", True),
    ("write_inventory", "Adjust inventory levels and items", False),
    ("read_locations", "Read store locations", True),
    ("write_locations", "Edit location metafields", False),
    ("write_customers", "Create and modify customers", False),
    ("read_draft_orders", "Read draft orders", True),
    ("write_draft_orders", "Create, invoice, and complete draft orders", False),
    (
        "read_merchant_managed_fulfillment_orders",
        "Read fulfillment orders at merchant locations",
        True,
    ),
    (
        "write_merchant_managed_fulfillment_orders",
        "Hold, move, and reschedule fulfillment orders and edit tracking",
        False,
    ),
    (
        "write_third_party_fulfillment_orders",
        "Send fulfillment orders to fulfillment services",
        False,
    ),
    ("read_fulfillments", "Read fulfillment services", True),
    ("read_shipping", "Read shipping, carriers, and countries", True),
    ("write_shipping", "Manage carrier services and shipping", False),
    ("read_price_rules", "Read price rules and discount codes", True),
    ("write_price_rules", "Create and modify discounts", False),
    ("read_content", "Read pages, blogs, comments, and redirects", True),
    ("write_content", "Edit pages, blogs, comments, and redirects", False),
    ("read_script_tags", "Read storefront script tags", True),
    ("write_script_tags", "Add and remove storefront script tags", False),
    ("read_themes", "Read themes and theme files", True),
    ("write_themes", "Edit, publish, and delete themes", False),
    ("read_gift_cards", "Read gift cards and adjustments", True),
    ("write_gift_cards", "Issue, adjust, and disable gift cards", False),
    (
        "read_shopify_payments_payouts",
        "Read Shopify Payments balance and payouts",
        True,
    ),
    ("read_shopify_payments_disputes", "Read Shopify Payments disputes", True),
    ("read_marketing_events", "Read marketing events", True),
    ("write_marketing_events", "Record marketing events and engagements", False),
    ("read_users", "Read staff accounts", True),
    ("read_metaobject_definitions", "Read custom content types", True),
    ("write_metaobject_definitions", "Create and change custom content types", False),
    ("read_metaobjects", "Read custom content entries", True),
    ("write_metaobjects", "Create, edit, and delete custom content entries", False),
    ("read_files", "Read files in the Files section", True),
    ("write_files", "Upload, edit, and delete files", False),
    ("read_publications", "Read sales channel publications", True),
    ("write_publications", "Publish and unpublish products and collections", False),
    ("read_locales", "Read store languages", True),
    ("write_locales", "Enable, publish, and remove store languages", False),
    ("read_translations", "Read translatable content and translations", True),
    ("write_translations", "Add and remove translations", False),
    ("read_discounts", "Read code and automatic discounts", True),
    ("write_discounts", "Create, change, and delete discounts", False),
    ("read_markets", "Read markets and web presences", True),
    ("write_markets", "Create and change markets and web presences", False),
    ("write_order_edits", "Edit placed orders", False),
    ("read_returns", "Read returns and returnable items", True),
    ("write_returns", "Create, approve, and process returns", False),
    ("read_purchase_options", "Read selling plan groups", True),
    ("write_purchase_options", "Create and change selling plan groups", False),
    ("read_companies", "Read B2B companies, locations, and contacts", True),
    ("write_companies", "Create and change B2B companies", False),
    ("read_store_credit_accounts", "Read store credit balances", True),
    (
        "write_store_credit_account_transactions",
        "Add and remove store credit",
        False,
    ),
    ("write_gift_card_transactions", "Credit and debit gift cards", False),
    ("read_inventory_transfers", "Read inventory transfers", True),
    ("write_inventory_transfers", "Create and change inventory transfers", False),
    ("read_inventory_shipments", "Read inventory shipments", True),
    ("write_inventory_shipments", "Create and change inventory shipments", False),
    (
        "write_inventory_shipments_received_items",
        "Receive inventory shipments",
        False,
    ),
]


def _attach_scope_options(capabilities, options):
    by_id = {c["capability_id"]: c for c in capabilities}
    for scope, label, default in options:
        members = [
            c["capability_id"]
            for c in capabilities
            if scope in c.get("required_scopes", [])
        ]
        if not members:
            continue
        existing = None
        for cap in capabilities:
            for option in cap.get("scope_options", []):
                if option["scope"] == scope:
                    existing = option
        if existing is None:
            existing = {
                "scope": scope,
                "label": label,
                "capabilities": [],
                "default": default,
            }
            by_id[members[0]].setdefault("scope_options", []).append(existing)
        for member in members:
            if member not in existing["capabilities"]:
                existing["capabilities"].append(member)


_attach_scope_options(CAPABILITIES, _SCOPE_OPTIONS)
