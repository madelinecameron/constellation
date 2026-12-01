"""Effect and scope annotations for the Instacart capabilities."""

SCOPE_ROLES = []

ANNOTATIONS = {
    "instacart.create_products_link_page": {"effect": "write"},
    "instacart.create_recipe_page": {"effect": "write"},
    "instacart.list_retailers": {"effect": "read", "unscoped": True},
}
