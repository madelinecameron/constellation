# Instacart Connector

Connector for the **Instacart Developer Platform (IDP)** — the public partner
API used by meal-planner, recipe-site, and fitness-app integrations. Produces
"shoppable" cart-handoff URLs from a recipe or shopping list. The shopper
completes checkout on Instacart; this connector does not place orders.

## Capabilities

| Capability | Endpoint | Purpose |
|---|---|---|
| `instacart.create_recipe_page` | `POST /idp/v1/products/recipe` | Recipe → Instacart Shoppable Recipe URL (optional preferred `retailer_key`) |
| `instacart.create_products_link_page` | `POST /idp/v1/products/products_link` | Flat shopping list → Instacart Shoppable Products URL |
| `instacart.list_retailers` | `GET /idp/v1/retailers` | Retailers serving a postal code |

See [`SCHEMA.md`](./SCHEMA.md) for parameter shapes and design decisions.

## Credentials

```json
{
  "api_key": "keys.xxxxxxxx",
  "environment": "production"
}
```

`environment` is optional; defaults to `production`. Use `development` to hit
`https://connect.dev.instacart.tools` with the same key.

## Build & run

```bash
docker build -t connector-instacart \
  --build-context sdk=../../connector-python .
docker run --rm -p 50051:50051 connector-instacart
```

## Test

```bash
cd connector-instacart && pytest -q
```
