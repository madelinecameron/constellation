"""Instacart Developer Platform capability declarations.

IDP issues a single API key per partner. There are no per-call OAuth scopes,
so ``required_scopes`` here is an internal Constellation allowlist used by the
policy layer, not Instacart's auth model.
"""

_LINK_TYPE_ENUM = ["recipe", "shopping_list"]
_HEALTH_FILTERS_DESC = (
    "Diet filters such as ORGANIC, GLUTEN_FREE, VEGAN, KOSHER, SUGAR_FREE."
)

_RETAILER_KEY_PARAM = {
    "type": "string",
    "description": "Default store shown on the page. Use a retailer_id from instacart.list_retailers.",
    "x-enum-from": "instacart.list_retailers",
    "x-enum-from-args": {
        "postal_code": "$param:postal_code",
        "country_code": "$param:country_code",
    },
    "x-enum-value-path": "$.retailers[*].retailer_id",
    "x-enum-label-path": "$.retailers[*].name",
    "x-enum-depends-on": ["postal_code", "country_code"],
}

_MEASUREMENT_OBJECT = {
    "type": "object",
    "properties": {
        "quantity": {
            "type": "number",
            "exclusiveMinimum": 0,
            "description": "Amount of the unit. Instacart defaults to 1.",
        },
        "unit": {
            "type": "string",
            "description": "Unit such as cup, oz, lb or each. Instacart defaults to each.",
        },
    },
}

_PRODUCT_IDS_PARAM = {
    "type": "array",
    "items": {"type": "integer"},
    "description": "Instacart product IDs to match. Cannot be combined with upcs.",
}

_UPCS_PARAM = {
    "type": "array",
    "items": {"type": "string"},
    "description": "12 or 14 digit UPC codes to match. Cannot be combined with product_ids.",
}

_INGREDIENT_OBJECT = {
    "type": "object",
    "properties": {
        "name": {
            "type": "string",
            "description": "Ingredient name shown to the shopper",
        },
        "display_text": {
            "type": "string",
            "description": "Free-text rendering used by Instacart's UI when set (e.g. '2 large carrots, chopped')",
        },
        "upcs": _UPCS_PARAM,
        "product_ids": _PRODUCT_IDS_PARAM,
        "measurements": {"type": "array", "items": _MEASUREMENT_OBJECT},
        "filters": {
            "type": "object",
            "properties": {
                "brand_filters": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Preferred brand names",
                },
                "health_filters": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": _HEALTH_FILTERS_DESC,
                },
            },
        },
    },
    "required": ["name"],
}

_LINE_ITEM_OBJECT = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "display_text": {"type": "string"},
        "quantity": {
            "type": "number",
            "deprecated": True,
            "description": "Deprecated by Instacart. Use line_item_measurements instead.",
        },
        "unit": {
            "type": "string",
            "deprecated": True,
            "description": "Deprecated by Instacart. Use line_item_measurements instead.",
        },
        "upcs": _UPCS_PARAM,
        "product_ids": _PRODUCT_IDS_PARAM,
        "line_item_measurements": {"type": "array", "items": _MEASUREMENT_OBJECT},
        "filters": _INGREDIENT_OBJECT["properties"]["filters"],
    },
    "required": ["name"],
}

_LANDING_PAGE_OBJECT = {
    "type": "object",
    "description": "Optional Instacart-side landing page tweaks",
    "properties": {
        "partner_linkback_url": {
            "type": "string",
            "format": "uri",
            "description": "Link back to the recipe or list on your site or app.",
        },
        "enable_pantry_items": {
            "type": "boolean",
            "description": "Show pantry items on the page. Works only for recipe pages.",
        },
    },
}

_SCOPE_OPTIONS = [
    {
        "scope": "shoppable_links",
        "label": "Create Instacart shoppable cart links",
        "capabilities": [
            "instacart.create_recipe_page",
            "instacart.create_products_link_page",
        ],
        "default": True,
    },
    {
        "scope": "retailer_lookup",
        "label": "Look up retailers by postal code",
        "capabilities": ["instacart.list_retailers"],
        "default": True,
    },
]


CAPABILITIES = [
    {
        "capability_id": "instacart.create_recipe_page",
        "provider": "instacart",
        "description": (
            "Create a hosted Instacart 'Shoppable Recipe' page from a recipe title and "
            "ingredient list. Returns a products_link_url for handoff; the shopper "
            "completes checkout on Instacart."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Recipe title"},
                "image_url": {"type": "string", "format": "uri"},
                "author": {"type": "string"},
                "servings": {"type": "integer", "minimum": 1},
                "cooking_time": {
                    "type": "integer",
                    "description": "Total cooking time in minutes",
                },
                "instructions": {"type": "array", "items": {"type": "string"}},
                "ingredients": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "anyOf": [{"type": "string"}, _INGREDIENT_OBJECT],
                    },
                },
                "expires_in": {
                    "type": "integer",
                    "description": "Days until the link expires. Max 365, default 30.",
                },
                "partner_linkback_url": {
                    "type": "string",
                    "format": "uri",
                    "deprecated": True,
                    "description": "Use landing_page_configuration.partner_linkback_url instead.",
                },
                "external_reference_id": {"type": "string"},
                "content_creator_credit_info": {
                    "type": "string",
                    "description": "Credit text for the recipe's content creator, shown on the page.",
                },
                "retailer_key": _RETAILER_KEY_PARAM,
                "postal_code": {
                    "type": "string",
                    "description": "US ZIP or Canadian postal code used only to look up retailer_key options.",
                },
                "country_code": {
                    "type": "string",
                    "enum": ["US", "CA"],
                    "default": "US",
                    "description": "Country of postal_code. Used only to look up retailer_key options.",
                },
                "landing_page_configuration": _LANDING_PAGE_OBJECT,
            },
            "required": ["title", "ingredients"],
        },
        "required_scopes": ["shoppable_links"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "instacart.create_products_link_page",
        "provider": "instacart",
        "description": (
            "Create a hosted Instacart shopping-list page from a flat list of products. "
            "Use this when there is no recipe context (e.g. weekly groceries)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "image_url": {"type": "string", "format": "uri"},
                "link_type": {
                    "type": "string",
                    "enum": _LINK_TYPE_ENUM,
                    "default": "shopping_list",
                },
                "instructions": {"type": "array", "items": {"type": "string"}},
                "line_items": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "anyOf": [{"type": "string"}, _LINE_ITEM_OBJECT],
                    },
                },
                "expires_in": {
                    "type": "integer",
                    "description": "Days until the link expires. Max 365. Recipe defaults to 30, list has none.",
                },
                "partner_linkback_url": {
                    "type": "string",
                    "format": "uri",
                    "deprecated": True,
                    "description": "Use landing_page_configuration.partner_linkback_url instead.",
                },
                "landing_page_configuration": _LANDING_PAGE_OBJECT,
            },
            "required": ["title", "line_items"],
        },
        "required_scopes": ["shoppable_links"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "instacart.list_retailers",
        "provider": "instacart",
        "description": (
            "List Instacart retailers serving a US/CA postal code. Useful for picking a "
            "store before generating a shoppable link, or for showing the shopper which "
            "stores are nearby."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "postal_code": {
                    "type": "string",
                    "description": "US ZIP or Canadian postal code",
                },
                "country_code": {
                    "type": "string",
                    "enum": ["US", "CA"],
                    "default": "US",
                },
            },
            "required": ["postal_code"],
        },
        "required_scopes": ["retailer_lookup"],
        "scope_options": _SCOPE_OPTIONS,
    },
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
