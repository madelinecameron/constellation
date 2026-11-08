# HubSpot Connector Spec

**Provider ID:** `hubspot`
**Category:** `CategoryMarketing`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

## Summary
Read and manage CRM records (contacts, companies, deals, tickets, commerce, sales, service, and partner objects, custom objects), engagements, associations and their limits, properties and validation rules, pipelines, schemas, lists, imports and exports, deal splits, Conversations Inbox, marketing forms, emails, campaigns with budgets and reports, marketing events, subscriptions, custom behavioral events, workflows and sequences, files, meeting links, currencies, tax rates, audit logs, and account users across a HubSpot portal. Search contacts by free-form text or structured filter groups. Two credential modes serialize identically over the wire as `Authorization: Bearer <token>`: OAuth 2.0 (`access_token`) for end-user portals or a static Private App token (`private_app_token`) for portal owners that prefer not to host an OAuth client.

## Provider config

```go
"hubspot": {
    ID:              "hubspot",
    DisplayName:     "HubSpot",
    Description:     "Manage HubSpot contacts, companies, deals, and engagements",
    Category:        CategoryMarketing,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://app.hubspot.com/oauth/authorize",
    TokenURL:        "https://api.hubapi.com/oauth/v1/token",
    ClientIDEnv:     "HUBSPOT_CLIENT_ID",
    ClientSecretEnv: "HUBSPOT_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Create a HubSpot developer account at https://developers.hubspot.com.
2. In your developer dashboard, create an app and add the OAuth scopes the connector needs (see Scope options below).
3. Set the OAuth redirect URI to `{host}/v1/integrations/hubspot/connect/callback`.
4. Populate `HUBSPOT_CLIENT_ID` and `HUBSPOT_CLIENT_SECRET` from the app credentials page.
5. **Private App alternative.** Portal owners can skip OAuth entirely: Settings → Integrations → Private Apps → create app with matching scopes → copy the access token. The connector accepts it as `credentials.private_app_token` and uses the same Bearer wire shape. No OAuth client required.

## Capabilities

Base URL: `https://api.hubapi.com`. CRM v3 (`/crm/v3/...`). Pagination is cursor-based via `paging.next.after`; adapter surfaces it as `next_after`. List/search calls cap `limit` at 100.

### `hubspot.list_contacts`
- **HTTP:** `GET /crm/v3/objects/contacts`
- **Schema:** `{limit, after, properties[], associations[], archived}`
- **Required scopes:** `crm.objects.contacts.read`
- **Returns:** `{contacts: [...], next_after}`

### `hubspot.get_contact`
- **HTTP:** `GET /crm/v3/objects/contacts/{contact_id}`
- **Schema:** `{contact_id*, properties[], associations[], archived}` — `contact_id` is runtime input (from a prior list / search).
- **Required scopes:** `crm.objects.contacts.read`

### `hubspot.create_contact`
- **HTTP:** `POST /crm/v3/objects/contacts`
- **Schema:** `{properties*: object, associations[]}` — `properties` map (standard or portal-defined custom fields).
- **Required scopes:** `crm.objects.contacts.write`

### `hubspot.update_contact`
- **HTTP:** `PATCH /crm/v3/objects/contacts/{contact_id}`
- **Schema:** `{contact_id*, properties*: object}`
- **Required scopes:** `crm.objects.contacts.write`

### `hubspot.search_contacts`
- **HTTP:** `POST /crm/v3/objects/contacts/search`
- **Schema:** `{query, filterGroups[], sorts[], properties[], limit, after}` — `filterGroups` are recursive `{filters: [{propertyName, operator, value}]}`; groups OR-combined, filters within a group AND-combined.
- **Required scopes:** `crm.objects.contacts.read`

### `hubspot.list_companies`
- **HTTP:** `GET /crm/v3/objects/companies`
- **Required scopes:** `crm.objects.companies.read`

### `hubspot.list_deals`
- **HTTP:** `GET /crm/v3/objects/deals`
- **Required scopes:** `crm.objects.deals.read`

### `hubspot.get_deal`
- **HTTP:** `GET /crm/v3/objects/deals/{deal_id}`
- **Required scopes:** `crm.objects.deals.read`

### `hubspot.list_pipelines`
- **HTTP:** `GET /crm/v3/pipelines/{objectType}`
- **Schema:** `{objectType*: enum[deals, tickets]}` — HubSpot pipelines only exist for deals and tickets. Source for future `pipeline_id` resolver bindings (`x-enum-depends-on: [objectType]`).
- **Required scopes:** `crm.objects.deals.read`

### `hubspot.list_engagements`
- **HTTP:** `GET /crm/v3/objects/{engagement_type}`
- **Schema:** `{engagement_type*: enum[calls, emails, notes, meetings, tasks], limit, after, properties[], associations[], archived}`
- **Required scopes:** `crm.objects.contacts.read` (per HubSpot's Activities/Engagements API — each engagement type docs all require `crm.objects.contacts.read`). [verified 2026-05-30 against developers.hubspot.com Activities/Notes docs]

### `hubspot.get_company`
- **HTTP:** `GET /crm/v3/objects/companies/{company_id}`
- **Schema:** `{company_id*, properties[], associations[], archived}`
- **Required scopes:** `crm.objects.companies.read`

### `hubspot.create_company`
- **HTTP:** `POST /crm/v3/objects/companies`
- **Schema:** `{properties*: object, associations[]}`
- **Required scopes:** `crm.objects.companies.write`

### `hubspot.update_company`
- **HTTP:** `PATCH /crm/v3/objects/companies/{company_id}`
- **Schema:** `{company_id*, properties*: object}`
- **Required scopes:** `crm.objects.companies.write`

### `hubspot.search_companies`
- **HTTP:** `POST /crm/v3/objects/companies/search`
- **Schema:** `{query, filterGroups[], sorts[], properties[], limit, after}`
- **Required scopes:** `crm.objects.companies.read`

### `hubspot.create_deal`
- **HTTP:** `POST /crm/v3/objects/deals`
- **Schema:** `{properties*: object (dealname, pipeline, dealstage, amount, closedate, hubspot_owner_id), associations[]}`
- **Required scopes:** `crm.objects.deals.write`

### `hubspot.update_deal`
- **HTTP:** `PATCH /crm/v3/objects/deals/{deal_id}`
- **Schema:** `{deal_id*, properties*: object}`
- **Required scopes:** `crm.objects.deals.write`

### `hubspot.search_deals`
- **HTTP:** `POST /crm/v3/objects/deals/search`
- **Schema:** `{query, filterGroups[], sorts[], properties[], limit, after}`
- **Required scopes:** `crm.objects.deals.read`

### `hubspot.list_tickets`
- **HTTP:** `GET /crm/v3/objects/tickets`
- **Schema:** `{limit, after, properties[], associations[], archived}`
- **Required scopes:** `crm.objects.tickets.read`

### `hubspot.get_ticket`
- **HTTP:** `GET /crm/v3/objects/tickets/{ticket_id}`
- **Schema:** `{ticket_id*, properties[], associations[], archived}`
- **Required scopes:** `crm.objects.tickets.read`

### `hubspot.create_ticket`
- **HTTP:** `POST /crm/v3/objects/tickets`
- **Schema:** `{properties*: object (subject, content, hs_pipeline, hs_pipeline_stage, hs_ticket_priority), associations[]}`
- **Required scopes:** `crm.objects.tickets.write`

### `hubspot.update_ticket`
- **HTTP:** `PATCH /crm/v3/objects/tickets/{ticket_id}`
- **Schema:** `{ticket_id*, properties*: object}`
- **Required scopes:** `crm.objects.tickets.write`

### `hubspot.search_tickets`
- **HTTP:** `POST /crm/v3/objects/tickets/search`
- **Schema:** `{query, filterGroups[], sorts[], properties[], limit, after}`
- **Required scopes:** `crm.objects.tickets.read`

### `hubspot.list_owners`
- **HTTP:** `GET /crm/v3/owners`
- **Schema:** `{email, limit, after, archived}` — resolver feed for `hubspot_owner_id`.
- **Required scopes:** `crm.objects.owners.read`

### `hubspot.list_object_properties`
- **HTTP:** `GET /crm/v3/properties/{object_type}`
- **Schema:** `{object_type*: enum[contacts, companies, deals, tickets, ...], archived}`
- **Required scopes:** `crm.schemas.contacts.read` / `crm.schemas.companies.read` / etc. (per object type)

### `hubspot.create_engagement`
- **HTTP:** `POST /crm/v3/objects/{engagement_type}`
- **Schema:** `{engagement_type*: enum[notes, calls, tasks, meetings, emails], properties*: object, associations[]}`
- **Required scopes:** `crm.objects.contacts.read` + `crm.objects.contacts.write` (per HubSpot Activities API; same scope set covers notes/calls/meetings/tasks/emails). [verified 2026-05-30]

### `hubspot.list_conversations`
- **HTTP:** `GET /conversations/v3/conversations/threads`
- **Schema:** `{limit, after, sort, inbox_id, status: enum[OPEN, CLOSED], assigned_to}`
- **Required scopes:** `conversations.read`

### `hubspot.get_conversation`
- **HTTP:** `GET /conversations/v3/conversations/threads/{thread_id}`
- **Schema:** `{thread_id*}` — returns thread metadata + latest message previews.
- **Required scopes:** `conversations.read`

### `hubspot.list_conversation_messages`
- **HTTP:** `GET /conversations/v3/conversations/threads/{thread_id}/messages`
- **Schema:** `{thread_id*, limit, after, sort}`
- **Required scopes:** `conversations.read`

## Extended capabilities

Same base URL, auth, and `next_after` pagination as above. IDs used in paths are
validated as single segments and URL-encoded. Batch calls take at most 100 inputs
and return `{<objects>, status, errors}`.

| Capability | HTTP | Scope | Destructive |
|---|---|---|---|
| `hubspot.get_account_details` | `GET /account-info/v3/details` | `oauth` | no |
| `hubspot.get_token_info` | `GET /oauth/v1/access-tokens/{token}` | `oauth` | no |
| `hubspot.get_private_app_api_usage` | `GET /account-info/v3/api-usage/daily/private-apps` | `oauth` | no |
| `hubspot.get_owner` | `GET /crm/v3/owners/{owner_id}` | `crm.objects.owners.read` | no |
| `hubspot.get_engagement` | `GET /crm/v3/objects/{engagement_type}/{engagement_id}` | `crm.objects.contacts.read` | no |
| `hubspot.update_engagement` | `PATCH /crm/v3/objects/{engagement_type}/{engagement_id}` | `crm.objects.contacts.write` | yes |
| `hubspot.delete_engagement` | `DELETE /crm/v3/objects/{engagement_type}/{engagement_id}` | `crm.objects.contacts.write` | yes |
| `hubspot.search_engagements` | `POST /crm/v3/objects/{engagement_type}/search` | `crm.objects.contacts.read` | no |
| `hubspot.batch_read_contacts` | `POST /crm/v3/objects/contacts/batch/read` | `crm.objects.contacts.read` | no |
| `hubspot.batch_create_contacts` | `POST /crm/v3/objects/contacts/batch/create` | `crm.objects.contacts.write` | yes |
| `hubspot.batch_update_contacts` | `POST /crm/v3/objects/contacts/batch/update` | `crm.objects.contacts.write` | yes |
| `hubspot.batch_upsert_contacts` | `POST /crm/v3/objects/contacts/batch/upsert` | `crm.objects.contacts.write` | yes |
| `hubspot.batch_archive_contacts` | `POST /crm/v3/objects/contacts/batch/archive` | `crm.objects.contacts.write` | yes |
| `hubspot.batch_read_companies` | `POST /crm/v3/objects/companies/batch/read` | `crm.objects.companies.read` | no |
| `hubspot.batch_create_companies` | `POST /crm/v3/objects/companies/batch/create` | `crm.objects.companies.write` | yes |
| `hubspot.batch_update_companies` | `POST /crm/v3/objects/companies/batch/update` | `crm.objects.companies.write` | yes |
| `hubspot.batch_upsert_companies` | `POST /crm/v3/objects/companies/batch/upsert` | `crm.objects.companies.write` | yes |
| `hubspot.batch_archive_companies` | `POST /crm/v3/objects/companies/batch/archive` | `crm.objects.companies.write` | yes |
| `hubspot.batch_read_deals` | `POST /crm/v3/objects/deals/batch/read` | `crm.objects.deals.read` | no |
| `hubspot.batch_create_deals` | `POST /crm/v3/objects/deals/batch/create` | `crm.objects.deals.write` | yes |
| `hubspot.batch_update_deals` | `POST /crm/v3/objects/deals/batch/update` | `crm.objects.deals.write` | yes |
| `hubspot.batch_upsert_deals` | `POST /crm/v3/objects/deals/batch/upsert` | `crm.objects.deals.write` | yes |
| `hubspot.batch_archive_deals` | `POST /crm/v3/objects/deals/batch/archive` | `crm.objects.deals.write` | yes |
| `hubspot.batch_read_tickets` | `POST /crm/v3/objects/tickets/batch/read` | `crm.objects.tickets.read` | no |
| `hubspot.batch_create_tickets` | `POST /crm/v3/objects/tickets/batch/create` | `crm.objects.tickets.write` | yes |
| `hubspot.batch_update_tickets` | `POST /crm/v3/objects/tickets/batch/update` | `crm.objects.tickets.write` | yes |
| `hubspot.batch_upsert_tickets` | `POST /crm/v3/objects/tickets/batch/upsert` | `crm.objects.tickets.write` | yes |
| `hubspot.batch_archive_tickets` | `POST /crm/v3/objects/tickets/batch/archive` | `crm.objects.tickets.write` | yes |
| `hubspot.merge_contacts` | `POST /crm/v3/objects/contacts/merge` | `crm.objects.contacts.write` | yes |
| `hubspot.merge_companies` | `POST /crm/v3/objects/companies/merge` | `crm.objects.companies.write` | yes |
| `hubspot.merge_deals` | `POST /crm/v3/objects/deals/merge` | `crm.objects.deals.write` | yes |
| `hubspot.merge_tickets` | `POST /crm/v3/objects/tickets/merge` | `crm.objects.tickets.write` | yes |
| `hubspot.gdpr_delete_contact` | `POST /crm/v3/objects/contacts/gdpr-delete` | `crm.objects.contacts.write` | yes |
| `hubspot.list_products` | `GET /crm/v3/objects/products` | `e-commerce` | no |
| `hubspot.get_product` | `GET /crm/v3/objects/products/{product_id}` | `e-commerce` | no |
| `hubspot.search_products` | `POST /crm/v3/objects/products/search` | `e-commerce` | no |
| `hubspot.create_product` | `POST /crm/v3/objects/products` | `e-commerce` | yes |
| `hubspot.update_product` | `PATCH /crm/v3/objects/products/{product_id}` | `e-commerce` | yes |
| `hubspot.delete_product` | `DELETE /crm/v3/objects/products/{product_id}` | `e-commerce` | yes |
| `hubspot.list_line_items` | `GET /crm/v3/objects/line_items` | `e-commerce` | no |
| `hubspot.get_line_item` | `GET /crm/v3/objects/line_items/{line_item_id}` | `e-commerce` | no |
| `hubspot.search_line_items` | `POST /crm/v3/objects/line_items/search` | `e-commerce` | no |
| `hubspot.create_line_item` | `POST /crm/v3/objects/line_items` | `e-commerce` | yes |
| `hubspot.update_line_item` | `PATCH /crm/v3/objects/line_items/{line_item_id}` | `e-commerce` | yes |
| `hubspot.delete_line_item` | `DELETE /crm/v3/objects/line_items/{line_item_id}` | `e-commerce` | yes |
| `hubspot.list_quotes` | `GET /crm/v3/objects/quotes` | `crm.objects.quotes.read` | no |
| `hubspot.get_quote` | `GET /crm/v3/objects/quotes/{quote_id}` | `crm.objects.quotes.read` | no |
| `hubspot.search_quotes` | `POST /crm/v3/objects/quotes/search` | `crm.objects.quotes.read` | no |
| `hubspot.create_quote` | `POST /crm/v3/objects/quotes` | `crm.objects.quotes.write` | yes |
| `hubspot.update_quote` | `PATCH /crm/v3/objects/quotes/{quote_id}` | `crm.objects.quotes.write` | yes |
| `hubspot.delete_quote` | `DELETE /crm/v3/objects/quotes/{quote_id}` | `crm.objects.quotes.write` | yes |
| `hubspot.list_leads` | `GET /crm/v3/objects/leads` | `crm.objects.leads.read` | no |
| `hubspot.get_lead` | `GET /crm/v3/objects/leads/{lead_id}` | `crm.objects.leads.read` | no |
| `hubspot.search_leads` | `POST /crm/v3/objects/leads/search` | `crm.objects.leads.read` | no |
| `hubspot.create_lead` | `POST /crm/v3/objects/leads` | `crm.objects.leads.write` | yes |
| `hubspot.update_lead` | `PATCH /crm/v3/objects/leads/{lead_id}` | `crm.objects.leads.write` | yes |
| `hubspot.delete_lead` | `DELETE /crm/v3/objects/leads/{lead_id}` | `crm.objects.leads.write` | yes |
| `hubspot.list_invoices` | `GET /crm/v3/objects/invoices` | `crm.objects.invoices.read` | no |
| `hubspot.get_invoice` | `GET /crm/v3/objects/invoices/{invoice_id}` | `crm.objects.invoices.read` | no |
| `hubspot.search_invoices` | `POST /crm/v3/objects/invoices/search` | `crm.objects.invoices.read` | no |
| `hubspot.create_invoice` | `POST /crm/v3/objects/invoices` | `crm.objects.invoices.write` | yes |
| `hubspot.update_invoice` | `PATCH /crm/v3/objects/invoices/{invoice_id}` | `crm.objects.invoices.write` | yes |
| `hubspot.delete_invoice` | `DELETE /crm/v3/objects/invoices/{invoice_id}` | `crm.objects.invoices.write` | yes |
| `hubspot.list_orders` | `GET /crm/v3/objects/orders` | `crm.objects.orders.read` | no |
| `hubspot.get_order` | `GET /crm/v3/objects/orders/{order_id}` | `crm.objects.orders.read` | no |
| `hubspot.search_orders` | `POST /crm/v3/objects/orders/search` | `crm.objects.orders.read` | no |
| `hubspot.create_order` | `POST /crm/v3/objects/orders` | `crm.objects.orders.write` | yes |
| `hubspot.update_order` | `PATCH /crm/v3/objects/orders/{order_id}` | `crm.objects.orders.write` | yes |
| `hubspot.delete_order` | `DELETE /crm/v3/objects/orders/{order_id}` | `crm.objects.orders.write` | yes |
| `hubspot.list_carts` | `GET /crm/v3/objects/carts` | `crm.objects.carts.read` | no |
| `hubspot.get_cart` | `GET /crm/v3/objects/carts/{cart_id}` | `crm.objects.carts.read` | no |
| `hubspot.search_carts` | `POST /crm/v3/objects/carts/search` | `crm.objects.carts.read` | no |
| `hubspot.create_cart` | `POST /crm/v3/objects/carts` | `crm.objects.carts.write` | yes |
| `hubspot.update_cart` | `PATCH /crm/v3/objects/carts/{cart_id}` | `crm.objects.carts.write` | yes |
| `hubspot.delete_cart` | `DELETE /crm/v3/objects/carts/{cart_id}` | `crm.objects.carts.write` | yes |
| `hubspot.list_goals` | `GET /crm/v3/objects/goal_targets` | `crm.objects.goals.read` | no |
| `hubspot.get_goal` | `GET /crm/v3/objects/goal_targets/{goal_id}` | `crm.objects.goals.read` | no |
| `hubspot.search_goals` | `POST /crm/v3/objects/goal_targets/search` | `crm.objects.goals.read` | no |
| `hubspot.list_feedback_submissions` | `GET /crm/v3/objects/feedback_submissions` | `crm.objects.feedback_submissions.read` | no |
| `hubspot.get_feedback_submission` | `GET /crm/v3/objects/feedback_submissions/{feedback_submission_id}` | `crm.objects.feedback_submissions.read` | no |
| `hubspot.search_feedback_submissions` | `POST /crm/v3/objects/feedback_submissions/search` | `crm.objects.feedback_submissions.read` | no |
| `hubspot.list_custom_records` | `GET /crm/v3/objects/{object_type}` | `crm.objects.custom.read` | no |
| `hubspot.get_custom_record` | `GET /crm/v3/objects/{object_type}/{record_id}` | `crm.objects.custom.read` | no |
| `hubspot.search_custom_records` | `POST /crm/v3/objects/{object_type}/search` | `crm.objects.custom.read` | no |
| `hubspot.create_custom_record` | `POST /crm/v3/objects/{object_type}` | `crm.objects.custom.write` | yes |
| `hubspot.update_custom_record` | `PATCH /crm/v3/objects/{object_type}/{record_id}` | `crm.objects.custom.write` | yes |
| `hubspot.delete_custom_record` | `DELETE /crm/v3/objects/{object_type}/{record_id}` | `crm.objects.custom.write` | yes |
| `hubspot.list_associations` | `GET /crm/v4/objects/{from_object_type}/{from_object_id}/associations/{to_object_type}` | `crm.objects.contacts.read` | no |
| `hubspot.create_association` | `PUT /crm/v4/objects/{from_object_type}/{from_object_id}/associations/{to_object_type}/{to_object_id}` | `crm.objects.contacts.write` | yes |
| `hubspot.create_default_association` | `PUT /crm/v4/objects/{from_object_type}/{from_object_id}/associations/default/{to_object_type}/{to_object_id}` | `crm.objects.contacts.write` | yes |
| `hubspot.delete_association` | `DELETE /crm/v4/objects/{from_object_type}/{from_object_id}/associations/{to_object_type}/{to_object_id}` | `crm.objects.contacts.write` | yes |
| `hubspot.batch_read_associations` | `POST /crm/v4/associations/{from_object_type}/{to_object_type}/batch/read` | `crm.objects.contacts.read` | no |
| `hubspot.batch_create_associations` | `POST /crm/v4/associations/{from_object_type}/{to_object_type}/batch/create` | `crm.objects.contacts.write` | yes |
| `hubspot.batch_create_default_associations` | `POST /crm/v4/associations/{from_object_type}/{to_object_type}/batch/associate/default` | `crm.objects.contacts.write` | yes |
| `hubspot.batch_archive_associations` | `POST /crm/v4/associations/{from_object_type}/{to_object_type}/batch/archive` | `crm.objects.contacts.write` | yes |
| `hubspot.batch_archive_association_labels` | `POST /crm/v4/associations/{from_object_type}/{to_object_type}/batch/labels/archive` | `crm.objects.contacts.write` | yes |
| `hubspot.list_association_labels` | `GET /crm/v4/associations/{from_object_type}/{to_object_type}/labels` | `crm.objects.contacts.read` | no |
| `hubspot.create_association_label` | `POST /crm/v4/associations/{from_object_type}/{to_object_type}/labels` | `crm.objects.contacts.write` | yes |
| `hubspot.update_association_label` | `PUT /crm/v4/associations/{from_object_type}/{to_object_type}/labels` | `crm.objects.contacts.write` | yes |
| `hubspot.delete_association_label` | `DELETE /crm/v4/associations/{from_object_type}/{to_object_type}/labels/{association_type_id}` | `crm.objects.contacts.write` | yes |
| `hubspot.get_property` | `GET /crm/v3/properties/{object_type}/{property_name}` | `crm.schemas.contacts.read` | no |
| `hubspot.create_property` | `POST /crm/v3/properties/{object_type}` | `crm.schemas.contacts.write` | yes |
| `hubspot.update_property` | `PATCH /crm/v3/properties/{object_type}/{property_name}` | `crm.schemas.contacts.write` | yes |
| `hubspot.delete_property` | `DELETE /crm/v3/properties/{object_type}/{property_name}` | `crm.schemas.contacts.write` | yes |
| `hubspot.list_property_groups` | `GET /crm/v3/properties/{object_type}/groups` | `crm.schemas.contacts.read` | no |
| `hubspot.get_property_group` | `GET /crm/v3/properties/{object_type}/groups/{group_name}` | `crm.schemas.contacts.read` | no |
| `hubspot.create_property_group` | `POST /crm/v3/properties/{object_type}/groups` | `crm.schemas.contacts.write` | yes |
| `hubspot.update_property_group` | `PATCH /crm/v3/properties/{object_type}/groups/{group_name}` | `crm.schemas.contacts.write` | yes |
| `hubspot.delete_property_group` | `DELETE /crm/v3/properties/{object_type}/groups/{group_name}` | `crm.schemas.contacts.write` | yes |
| `hubspot.get_pipeline` | `GET /crm/v3/pipelines/{objectType}/{pipeline_id}` | `crm.objects.deals.read` | no |
| `hubspot.create_pipeline` | `POST /crm/v3/pipelines/{objectType}` | `crm.schemas.deals.write` | yes |
| `hubspot.update_pipeline` | `PATCH /crm/v3/pipelines/{objectType}/{pipeline_id}` | `crm.schemas.deals.write` | yes |
| `hubspot.delete_pipeline` | `DELETE /crm/v3/pipelines/{objectType}/{pipeline_id}` | `crm.schemas.deals.write` | yes |
| `hubspot.get_pipeline_audit` | `GET /crm/v3/pipelines/{objectType}/{pipeline_id}/audit` | `crm.objects.deals.read` | no |
| `hubspot.list_pipeline_stages` | `GET /crm/v3/pipelines/{objectType}/{pipeline_id}/stages` | `crm.objects.deals.read` | no |
| `hubspot.get_pipeline_stage` | `GET /crm/v3/pipelines/{objectType}/{pipeline_id}/stages/{stage_id}` | `crm.objects.deals.read` | no |
| `hubspot.create_pipeline_stage` | `POST /crm/v3/pipelines/{objectType}/{pipeline_id}/stages` | `crm.schemas.deals.write` | yes |
| `hubspot.update_pipeline_stage` | `PATCH /crm/v3/pipelines/{objectType}/{pipeline_id}/stages/{stage_id}` | `crm.schemas.deals.write` | yes |
| `hubspot.delete_pipeline_stage` | `DELETE /crm/v3/pipelines/{objectType}/{pipeline_id}/stages/{stage_id}` | `crm.schemas.deals.write` | yes |
| `hubspot.list_schemas` | `GET /crm/v3/schemas` | `crm.schemas.custom.read` | no |
| `hubspot.get_schema` | `GET /crm/v3/schemas/{object_type}` | `crm.schemas.custom.read` | no |
| `hubspot.create_schema` | `POST /crm/v3/schemas` | `crm.schemas.custom.write` | yes |
| `hubspot.update_schema` | `PATCH /crm/v3/schemas/{object_type}` | `crm.schemas.custom.write` | yes |
| `hubspot.delete_schema` | `DELETE /crm/v3/schemas/{object_type}` | `crm.schemas.custom.write` | yes |
| `hubspot.create_schema_association` | `POST /crm/v3/schemas/{object_type}/associations` | `crm.schemas.custom.write` | yes |
| `hubspot.delete_schema_association` | `DELETE /crm/v3/schemas/{object_type}/associations/{association_id}` | `crm.schemas.custom.write` | yes |
| `hubspot.search_lists` | `POST /crm/v3/lists/search` | `crm.lists.read` | no |
| `hubspot.get_list` | `GET /crm/v3/lists/{list_id}` | `crm.lists.read` | no |
| `hubspot.get_list_by_name` | `GET /crm/v3/lists/object-type-id/{object_type_id}/name/{list_name}` | `crm.lists.read` | no |
| `hubspot.create_list` | `POST /crm/v3/lists` | `crm.lists.write` | yes |
| `hubspot.update_list_name` | `PUT /crm/v3/lists/{list_id}/update-list-name` | `crm.lists.write` | yes |
| `hubspot.update_list_filters` | `PUT /crm/v3/lists/{list_id}/update-list-filters` | `crm.lists.write` | yes |
| `hubspot.delete_list` | `DELETE /crm/v3/lists/{list_id}` | `crm.lists.write` | yes |
| `hubspot.restore_list` | `PUT /crm/v3/lists/{list_id}/restore` | `crm.lists.write` | yes |
| `hubspot.list_list_memberships` | `GET /crm/v3/lists/{list_id}/memberships` | `crm.lists.read` | no |
| `hubspot.add_list_members` | `PUT /crm/v3/lists/{list_id}/memberships/add` | `crm.lists.write` | yes |
| `hubspot.remove_list_members` | `PUT /crm/v3/lists/{list_id}/memberships/remove` | `crm.lists.write` | yes |
| `hubspot.remove_all_list_members` | `DELETE /crm/v3/lists/{list_id}/memberships` | `crm.lists.write` | yes |
| `hubspot.add_list_members_from_list` | `PUT /crm/v3/lists/{list_id}/memberships/add-from/{source_list_id}` | `crm.lists.write` | yes |
| `hubspot.get_record_list_memberships` | `GET /crm/v3/lists/records/{object_type_id}/{record_id}/memberships` | `crm.lists.read` | no |
| `hubspot.list_list_folders` | `GET /crm/v3/lists/folders` | `crm.lists.read` | no |
| `hubspot.create_list_folder` | `POST /crm/v3/lists/folders` | `crm.lists.write` | yes |
| `hubspot.rename_list_folder` | `PUT /crm/v3/lists/folders/{folder_id}/rename` | `crm.lists.write` | yes |
| `hubspot.move_list_folder` | `PUT /crm/v3/lists/folders/{folder_id}/move/{new_parent_folder_id}` | `crm.lists.write` | yes |
| `hubspot.move_list` | `PUT /crm/v3/lists/folders/move-list` | `crm.lists.write` | yes |
| `hubspot.delete_list_folder` | `DELETE /crm/v3/lists/folders/{folder_id}` | `crm.lists.write` | yes |
| `hubspot.list_imports` | `GET /crm/v3/imports` | `crm.import` | no |
| `hubspot.get_import` | `GET /crm/v3/imports/{import_id}` | `crm.import` | no |
| `hubspot.cancel_import` | `POST /crm/v3/imports/{import_id}/cancel` | `crm.import` | yes |
| `hubspot.list_import_errors` | `GET /crm/v3/imports/{import_id}/errors` | `crm.import` | no |
| `hubspot.start_export` | `POST /crm/v3/exports/export/async` | `crm.export` | yes |
| `hubspot.get_export_status` | `GET /crm/v3/exports/export/async/tasks/{task_id}/status` | `crm.export` | no |
| `hubspot.update_conversation` | `PATCH /conversations/v3/conversations/threads/{thread_id}` | `conversations.write` | yes |
| `hubspot.archive_conversation` | `DELETE /conversations/v3/conversations/threads/{thread_id}` | `conversations.write` | yes |
| `hubspot.send_conversation_message` | `POST /conversations/v3/conversations/threads/{thread_id}/messages` | `conversations.write` | yes |
| `hubspot.get_conversation_message` | `GET /conversations/v3/conversations/threads/{thread_id}/messages/{message_id}` | `conversations.read` | no |
| `hubspot.get_message_original_content` | `GET /conversations/v3/conversations/threads/{thread_id}/messages/{message_id}/original-content` | `conversations.read` | no |
| `hubspot.list_inboxes` | `GET /conversations/v3/conversations/inboxes` | `conversations.read` | no |
| `hubspot.get_inbox` | `GET /conversations/v3/conversations/inboxes/{inbox_id}` | `conversations.read` | no |
| `hubspot.list_channels` | `GET /conversations/v3/conversations/channels` | `conversations.read` | no |
| `hubspot.get_channel` | `GET /conversations/v3/conversations/channels/{channel_id}` | `conversations.read` | no |
| `hubspot.list_channel_accounts` | `GET /conversations/v3/conversations/channel-accounts` | `conversations.read` | no |
| `hubspot.get_channel_account` | `GET /conversations/v3/conversations/channel-accounts/{channel_account_id}` | `conversations.read` | no |
| `hubspot.get_actor` | `GET /conversations/v3/conversations/actors/{actor_id}` | `conversations.read` | no |
| `hubspot.batch_get_actors` | `POST /conversations/v3/conversations/actors/batch/read` | `conversations.read` | no |
| `hubspot.list_users` | `GET /settings/v3/users` | `settings.users.read` | no |
| `hubspot.get_user` | `GET /settings/v3/users/{user_id}` | `settings.users.read` | no |
| `hubspot.create_user` | `POST /settings/v3/users` | `settings.users.write` | yes |
| `hubspot.update_user` | `PUT /settings/v3/users/{user_id}` | `settings.users.write` | yes |
| `hubspot.delete_user` | `DELETE /settings/v3/users/{user_id}` | `settings.users.write` | yes |
| `hubspot.list_roles` | `GET /settings/v3/users/roles` | `settings.users.read` | no |
| `hubspot.list_teams` | `GET /settings/v3/users/teams` | `settings.users.teams.read` | no |
| `hubspot.list_business_units` | `GET /business-units/v3/business-units/user/{user_id}` | `business_units_view.read` | no |
| `hubspot.list_forms` | `GET /marketing/v3/forms` | `forms` | no |
| `hubspot.get_form` | `GET /marketing/v3/forms/{form_id}` | `forms` | no |
| `hubspot.create_form` | `POST /marketing/v3/forms` | `forms` | yes |
| `hubspot.update_form` | `PATCH /marketing/v3/forms/{form_id}` | `forms` | yes |
| `hubspot.delete_form` | `DELETE /marketing/v3/forms/{form_id}` | `forms` | yes |
| `hubspot.list_form_submissions` | `GET /form-integrations/v1/submissions/forms/{form_id}` | `forms` | no |
| `hubspot.list_marketing_emails` | `GET /marketing/v3/emails` | `content` | no |
| `hubspot.get_marketing_email` | `GET /marketing/v3/emails/{email_id}` | `content` | no |
| `hubspot.create_marketing_email` | `POST /marketing/v3/emails` | `content` | yes |
| `hubspot.update_marketing_email` | `PATCH /marketing/v3/emails/{email_id}` | `content` | yes |
| `hubspot.clone_marketing_email` | `POST /marketing/v3/emails/clone` | `content` | yes |
| `hubspot.delete_marketing_email` | `DELETE /marketing/v3/emails/{email_id}` | `content` | yes |
| `hubspot.send_transactional_email` | `POST /marketing/v3/transactional/single-email/send` | `transactional-email` | yes |
| `hubspot.list_campaigns` | `GET /marketing/v3/campaigns` | `marketing.campaigns.read` | no |
| `hubspot.get_campaign` | `GET /marketing/v3/campaigns/{campaign_id}` | `marketing.campaigns.read` | no |
| `hubspot.create_campaign` | `POST /marketing/v3/campaigns` | `marketing.campaigns.write` | yes |
| `hubspot.update_campaign` | `PATCH /marketing/v3/campaigns/{campaign_id}` | `marketing.campaigns.write` | yes |
| `hubspot.delete_campaign` | `DELETE /marketing/v3/campaigns/{campaign_id}` | `marketing.campaigns.write` | yes |
| `hubspot.list_subscription_types` | `GET /communication-preferences/v3/definitions` | `communication_preferences.read` | no |
| `hubspot.get_subscription_status` | `GET /communication-preferences/v3/status/email/{email}` | `communication_preferences.read` | no |
| `hubspot.subscribe_contact` | `POST /communication-preferences/v3/subscribe` | `communication_preferences.write` | yes |
| `hubspot.unsubscribe_contact` | `POST /communication-preferences/v3/unsubscribe` | `communication_preferences.write` | yes |
| `hubspot.list_workflows` | `GET /automation/v4/flows` | `automation` | no |
| `hubspot.get_workflow` | `GET /automation/v4/flows/{workflow_id}` | `automation` | no |
| `hubspot.delete_workflow` | `DELETE /automation/v4/flows/{workflow_id}` | `automation` | yes |
| `hubspot.list_sequences` | `GET /automation/v4/sequences` | `automation.sequences.read` | no |
| `hubspot.get_sequence` | `GET /automation/v4/sequences/{sequence_id}` | `automation.sequences.read` | no |
| `hubspot.enroll_in_sequence` | `POST /automation/v4/sequences/enrollments` | `automation.sequences.enrollments.write` | yes |
| `hubspot.get_sequence_enrollment` | `GET /automation/v4/sequences/enrollments/contact/{contact_id}` | `automation.sequences.read` | no |
| `hubspot.search_files` | `GET /files/v3/files/search` | `files.read` | no |
| `hubspot.get_file` | `GET /files/v3/files/{file_id}` | `files.read` | no |
| `hubspot.get_file_signed_url` | `GET /files/v3/files/{file_id}/signed-url` | `files.read` | no |
| `hubspot.import_file_from_url` | `POST /files/v3/files/import-from-url/async` | `files.write` | yes |
| `hubspot.get_file_import_status` | `GET /files/v3/files/import-from-url/async/tasks/{task_id}/status` | `files.read` | no |
| `hubspot.delete_file` | `DELETE /files/v3/files/{file_id}` | `files.delete` | yes |
| `hubspot.search_file_folders` | `GET /files/v3/folders/search` | `files.read` | no |
| `hubspot.create_file_folder` | `POST /files/v3/folders` | `files.write` | yes |
| `hubspot.delete_file_folder` | `DELETE /files/v3/folders/{folder_id}` | `files.delete` | yes |
| `hubspot.list_meeting_links` | `GET /scheduler/v3/meetings/meeting-links` | `scheduler.meetings.meeting-link.read` | no |
| `hubspot.list_appointments` | `GET /crm/v3/objects/0-421` | `crm.objects.appointments.read` | no |
| `hubspot.get_appointment` | `GET /crm/v3/objects/0-421/{appointment_id}` | `crm.objects.appointments.read` | no |
| `hubspot.search_appointments` | `POST /crm/v3/objects/0-421/search` | `crm.objects.appointments.read` | no |
| `hubspot.create_appointment` | `POST /crm/v3/objects/0-421` | `crm.objects.appointments.write` | yes |
| `hubspot.update_appointment` | `PATCH /crm/v3/objects/0-421/{appointment_id}` | `crm.objects.appointments.write` | yes |
| `hubspot.delete_appointment` | `DELETE /crm/v3/objects/0-421/{appointment_id}` | `crm.objects.appointments.write` | yes |
| `hubspot.list_courses` | `GET /crm/v3/objects/0-410` | `crm.objects.courses.read` | no |
| `hubspot.get_course` | `GET /crm/v3/objects/0-410/{course_id}` | `crm.objects.courses.read` | no |
| `hubspot.search_courses` | `POST /crm/v3/objects/0-410/search` | `crm.objects.courses.read` | no |
| `hubspot.create_course` | `POST /crm/v3/objects/0-410` | `crm.objects.courses.write` | yes |
| `hubspot.update_course` | `PATCH /crm/v3/objects/0-410/{course_id}` | `crm.objects.courses.write` | yes |
| `hubspot.delete_course` | `DELETE /crm/v3/objects/0-410/{course_id}` | `crm.objects.courses.write` | yes |
| `hubspot.list_listings` | `GET /crm/v3/objects/0-420` | `crm.objects.listings.read` | no |
| `hubspot.get_listing` | `GET /crm/v3/objects/0-420/{listing_id}` | `crm.objects.listings.read` | no |
| `hubspot.search_listings` | `POST /crm/v3/objects/0-420/search` | `crm.objects.listings.read` | no |
| `hubspot.create_listing` | `POST /crm/v3/objects/0-420` | `crm.objects.listings.write` | yes |
| `hubspot.update_listing` | `PATCH /crm/v3/objects/0-420/{listing_id}` | `crm.objects.listings.write` | yes |
| `hubspot.delete_listing` | `DELETE /crm/v3/objects/0-420/{listing_id}` | `crm.objects.listings.write` | yes |
| `hubspot.list_services` | `GET /crm/v3/objects/0-162` | `crm.objects.services.read` | no |
| `hubspot.get_service` | `GET /crm/v3/objects/0-162/{service_id}` | `crm.objects.services.read` | no |
| `hubspot.search_services` | `POST /crm/v3/objects/0-162/search` | `crm.objects.services.read` | no |
| `hubspot.create_service` | `POST /crm/v3/objects/0-162` | `crm.objects.services.write` | yes |
| `hubspot.update_service` | `PATCH /crm/v3/objects/0-162/{service_id}` | `crm.objects.services.write` | yes |
| `hubspot.delete_service` | `DELETE /crm/v3/objects/0-162/{service_id}` | `crm.objects.services.write` | yes |
| `hubspot.list_projects` | `GET /crm/v3/objects/0-970` | `crm.objects.projects.read` | no |
| `hubspot.get_project` | `GET /crm/v3/objects/0-970/{project_id}` | `crm.objects.projects.read` | no |
| `hubspot.search_projects` | `POST /crm/v3/objects/0-970/search` | `crm.objects.projects.read` | no |
| `hubspot.create_project` | `POST /crm/v3/objects/0-970` | `crm.objects.projects.write` | yes |
| `hubspot.update_project` | `PATCH /crm/v3/objects/0-970/{project_id}` | `crm.objects.projects.write` | yes |
| `hubspot.delete_project` | `DELETE /crm/v3/objects/0-970/{project_id}` | `crm.objects.projects.write` | yes |
| `hubspot.list_discounts` | `GET /crm/v3/objects/discounts` | `crm.objects.line_items.read` | no |
| `hubspot.get_discount` | `GET /crm/v3/objects/discounts/{discount_id}` | `crm.objects.line_items.read` | no |
| `hubspot.search_discounts` | `POST /crm/v3/objects/discounts/search` | `crm.objects.line_items.read` | no |
| `hubspot.create_discount` | `POST /crm/v3/objects/discounts` | `crm.objects.line_items.write` | yes |
| `hubspot.update_discount` | `PATCH /crm/v3/objects/discounts/{discount_id}` | `crm.objects.line_items.write` | yes |
| `hubspot.delete_discount` | `DELETE /crm/v3/objects/discounts/{discount_id}` | `crm.objects.line_items.write` | yes |
| `hubspot.list_fees` | `GET /crm/v3/objects/fees` | `crm.objects.line_items.read` | no |
| `hubspot.get_fee` | `GET /crm/v3/objects/fees/{fee_id}` | `crm.objects.line_items.read` | no |
| `hubspot.search_fees` | `POST /crm/v3/objects/fees/search` | `crm.objects.line_items.read` | no |
| `hubspot.create_fee` | `POST /crm/v3/objects/fees` | `crm.objects.line_items.write` | yes |
| `hubspot.update_fee` | `PATCH /crm/v3/objects/fees/{fee_id}` | `crm.objects.line_items.write` | yes |
| `hubspot.delete_fee` | `DELETE /crm/v3/objects/fees/{fee_id}` | `crm.objects.line_items.write` | yes |
| `hubspot.list_taxes` | `GET /crm/v3/objects/taxes` | `crm.objects.line_items.read` | no |
| `hubspot.get_tax` | `GET /crm/v3/objects/taxes/{tax_id}` | `crm.objects.line_items.read` | no |
| `hubspot.search_taxes` | `POST /crm/v3/objects/taxes/search` | `crm.objects.line_items.read` | no |
| `hubspot.create_tax` | `POST /crm/v3/objects/taxes` | `crm.objects.line_items.write` | yes |
| `hubspot.update_tax` | `PATCH /crm/v3/objects/taxes/{tax_id}` | `crm.objects.line_items.write` | yes |
| `hubspot.delete_tax` | `DELETE /crm/v3/objects/taxes/{tax_id}` | `crm.objects.line_items.write` | yes |
| `hubspot.list_commerce_payments` | `GET /crm/v3/objects/commerce_payments` | `crm.objects.commercepayments.read` | no |
| `hubspot.get_commerce_payment` | `GET /crm/v3/objects/commerce_payments/{commerce_payment_id}` | `crm.objects.commercepayments.read` | no |
| `hubspot.search_commerce_payments` | `POST /crm/v3/objects/commerce_payments/search` | `crm.objects.commercepayments.read` | no |
| `hubspot.create_commerce_payment` | `POST /crm/v3/objects/commerce_payments` | `crm.objects.commercepayments.write` | yes |
| `hubspot.update_commerce_payment` | `PATCH /crm/v3/objects/commerce_payments/{commerce_payment_id}` | `crm.objects.commercepayments.write` | yes |
| `hubspot.delete_commerce_payment` | `DELETE /crm/v3/objects/commerce_payments/{commerce_payment_id}` | `crm.objects.commercepayments.write` | yes |
| `hubspot.list_commerce_subscriptions` | `GET /crm/v3/objects/subscriptions` | `crm.objects.subscriptions.read` | no |
| `hubspot.get_commerce_subscription` | `GET /crm/v3/objects/subscriptions/{commerce_subscription_id}` | `crm.objects.subscriptions.read` | no |
| `hubspot.search_commerce_subscriptions` | `POST /crm/v3/objects/subscriptions/search` | `crm.objects.subscriptions.read` | no |
| `hubspot.create_commerce_subscription` | `POST /crm/v3/objects/subscriptions` | `crm.objects.subscriptions.write` | yes |
| `hubspot.update_commerce_subscription` | `PATCH /crm/v3/objects/subscriptions/{commerce_subscription_id}` | `crm.objects.subscriptions.write` | yes |
| `hubspot.delete_commerce_subscription` | `DELETE /crm/v3/objects/subscriptions/{commerce_subscription_id}` | `crm.objects.subscriptions.write` | yes |
| `hubspot.list_crm_users` | `GET /crm/v3/objects/users` | `crm.objects.users.read` | no |
| `hubspot.get_crm_user` | `GET /crm/v3/objects/users/{crm_user_id}` | `crm.objects.users.read` | no |
| `hubspot.search_crm_users` | `POST /crm/v3/objects/users/search` | `crm.objects.users.read` | no |
| `hubspot.create_crm_user` | `POST /crm/v3/objects/users` | `crm.objects.users.write` | yes |
| `hubspot.update_crm_user` | `PATCH /crm/v3/objects/users/{crm_user_id}` | `crm.objects.users.write` | yes |
| `hubspot.delete_crm_user` | `DELETE /crm/v3/objects/users/{crm_user_id}` | `crm.objects.users.write` | yes |
| `hubspot.list_payments` | `GET /crm/v3/objects/payments` | `crm.objects.commercepayments.read` | no |
| `hubspot.get_payment` | `GET /crm/v3/objects/payments/{payment_id}` | `crm.objects.commercepayments.read` | no |
| `hubspot.search_payments` | `POST /crm/v3/objects/payments/search` | `crm.objects.commercepayments.read` | no |
| `hubspot.list_partner_clients` | `GET /crm/v3/objects/partner_clients` | `crm.objects.partner-clients.read` | no |
| `hubspot.get_partner_client` | `GET /crm/v3/objects/partner_clients/{partner_client_id}` | `crm.objects.partner-clients.read` | no |
| `hubspot.search_partner_clients` | `POST /crm/v3/objects/partner_clients/search` | `crm.objects.partner-clients.read` | no |
| `hubspot.update_partner_client` | `PATCH /crm/v3/objects/partner_clients/{partner_client_id}` | `crm.objects.partner-clients.write` | yes |
| `hubspot.batch_read_partner_clients` | `POST /crm/v3/objects/partner_clients/batch/read` | `crm.objects.partner-clients.read` | no |
| `hubspot.batch_update_partner_clients` | `POST /crm/v3/objects/partner_clients/batch/update` | `crm.objects.partner-clients.write` | yes |
| `hubspot.list_partner_services` | `GET /crm/v3/objects/partner_services` | `crm.objects.partner-services.read` | no |
| `hubspot.get_partner_service` | `GET /crm/v3/objects/partner_services/{partner_service_id}` | `crm.objects.partner-services.read` | no |
| `hubspot.search_partner_services` | `POST /crm/v3/objects/partner_services/search` | `crm.objects.partner-services.read` | no |
| `hubspot.update_partner_service` | `PATCH /crm/v3/objects/partner_services/{partner_service_id}` | `crm.objects.partner-services.write` | yes |
| `hubspot.batch_read_partner_services` | `POST /crm/v3/objects/partner_services/batch/read` | `crm.objects.partner-services.read` | no |
| `hubspot.batch_update_partner_services` | `POST /crm/v3/objects/partner_services/batch/update` | `crm.objects.partner-services.write` | yes |
| `hubspot.batch_read_products` | `POST /crm/v3/objects/products/batch/read` | `e-commerce` | no |
| `hubspot.batch_create_products` | `POST /crm/v3/objects/products/batch/create` | `e-commerce` | yes |
| `hubspot.batch_update_products` | `POST /crm/v3/objects/products/batch/update` | `e-commerce` | yes |
| `hubspot.batch_upsert_products` | `POST /crm/v3/objects/products/batch/upsert` | `e-commerce` | yes |
| `hubspot.batch_archive_products` | `POST /crm/v3/objects/products/batch/archive` | `e-commerce` | yes |
| `hubspot.batch_read_line_items` | `POST /crm/v3/objects/line_items/batch/read` | `e-commerce` | no |
| `hubspot.batch_create_line_items` | `POST /crm/v3/objects/line_items/batch/create` | `e-commerce` | yes |
| `hubspot.batch_update_line_items` | `POST /crm/v3/objects/line_items/batch/update` | `e-commerce` | yes |
| `hubspot.batch_upsert_line_items` | `POST /crm/v3/objects/line_items/batch/upsert` | `e-commerce` | yes |
| `hubspot.batch_archive_line_items` | `POST /crm/v3/objects/line_items/batch/archive` | `e-commerce` | yes |
| `hubspot.batch_read_quotes` | `POST /crm/v3/objects/quotes/batch/read` | `crm.objects.quotes.read` | no |
| `hubspot.batch_create_quotes` | `POST /crm/v3/objects/quotes/batch/create` | `crm.objects.quotes.write` | yes |
| `hubspot.batch_update_quotes` | `POST /crm/v3/objects/quotes/batch/update` | `crm.objects.quotes.write` | yes |
| `hubspot.batch_upsert_quotes` | `POST /crm/v3/objects/quotes/batch/upsert` | `crm.objects.quotes.write` | yes |
| `hubspot.batch_archive_quotes` | `POST /crm/v3/objects/quotes/batch/archive` | `crm.objects.quotes.write` | yes |
| `hubspot.batch_read_leads` | `POST /crm/v3/objects/leads/batch/read` | `crm.objects.leads.read` | no |
| `hubspot.batch_create_leads` | `POST /crm/v3/objects/leads/batch/create` | `crm.objects.leads.write` | yes |
| `hubspot.batch_update_leads` | `POST /crm/v3/objects/leads/batch/update` | `crm.objects.leads.write` | yes |
| `hubspot.batch_upsert_leads` | `POST /crm/v3/objects/leads/batch/upsert` | `crm.objects.leads.write` | yes |
| `hubspot.batch_archive_leads` | `POST /crm/v3/objects/leads/batch/archive` | `crm.objects.leads.write` | yes |
| `hubspot.batch_read_invoices` | `POST /crm/v3/objects/invoices/batch/read` | `crm.objects.invoices.read` | no |
| `hubspot.batch_create_invoices` | `POST /crm/v3/objects/invoices/batch/create` | `crm.objects.invoices.write` | yes |
| `hubspot.batch_update_invoices` | `POST /crm/v3/objects/invoices/batch/update` | `crm.objects.invoices.write` | yes |
| `hubspot.batch_upsert_invoices` | `POST /crm/v3/objects/invoices/batch/upsert` | `crm.objects.invoices.write` | yes |
| `hubspot.batch_archive_invoices` | `POST /crm/v3/objects/invoices/batch/archive` | `crm.objects.invoices.write` | yes |
| `hubspot.batch_read_orders` | `POST /crm/v3/objects/orders/batch/read` | `crm.objects.orders.read` | no |
| `hubspot.batch_create_orders` | `POST /crm/v3/objects/orders/batch/create` | `crm.objects.orders.write` | yes |
| `hubspot.batch_update_orders` | `POST /crm/v3/objects/orders/batch/update` | `crm.objects.orders.write` | yes |
| `hubspot.batch_upsert_orders` | `POST /crm/v3/objects/orders/batch/upsert` | `crm.objects.orders.write` | yes |
| `hubspot.batch_archive_orders` | `POST /crm/v3/objects/orders/batch/archive` | `crm.objects.orders.write` | yes |
| `hubspot.batch_read_carts` | `POST /crm/v3/objects/carts/batch/read` | `crm.objects.carts.read` | no |
| `hubspot.batch_create_carts` | `POST /crm/v3/objects/carts/batch/create` | `crm.objects.carts.write` | yes |
| `hubspot.batch_update_carts` | `POST /crm/v3/objects/carts/batch/update` | `crm.objects.carts.write` | yes |
| `hubspot.batch_upsert_carts` | `POST /crm/v3/objects/carts/batch/upsert` | `crm.objects.carts.write` | yes |
| `hubspot.batch_archive_carts` | `POST /crm/v3/objects/carts/batch/archive` | `crm.objects.carts.write` | yes |
| `hubspot.batch_read_appointments` | `POST /crm/v3/objects/0-421/batch/read` | `crm.objects.appointments.read` | no |
| `hubspot.batch_create_appointments` | `POST /crm/v3/objects/0-421/batch/create` | `crm.objects.appointments.write` | yes |
| `hubspot.batch_update_appointments` | `POST /crm/v3/objects/0-421/batch/update` | `crm.objects.appointments.write` | yes |
| `hubspot.batch_upsert_appointments` | `POST /crm/v3/objects/0-421/batch/upsert` | `crm.objects.appointments.write` | yes |
| `hubspot.batch_archive_appointments` | `POST /crm/v3/objects/0-421/batch/archive` | `crm.objects.appointments.write` | yes |
| `hubspot.batch_read_courses` | `POST /crm/v3/objects/0-410/batch/read` | `crm.objects.courses.read` | no |
| `hubspot.batch_create_courses` | `POST /crm/v3/objects/0-410/batch/create` | `crm.objects.courses.write` | yes |
| `hubspot.batch_update_courses` | `POST /crm/v3/objects/0-410/batch/update` | `crm.objects.courses.write` | yes |
| `hubspot.batch_upsert_courses` | `POST /crm/v3/objects/0-410/batch/upsert` | `crm.objects.courses.write` | yes |
| `hubspot.batch_archive_courses` | `POST /crm/v3/objects/0-410/batch/archive` | `crm.objects.courses.write` | yes |
| `hubspot.batch_read_listings` | `POST /crm/v3/objects/0-420/batch/read` | `crm.objects.listings.read` | no |
| `hubspot.batch_create_listings` | `POST /crm/v3/objects/0-420/batch/create` | `crm.objects.listings.write` | yes |
| `hubspot.batch_update_listings` | `POST /crm/v3/objects/0-420/batch/update` | `crm.objects.listings.write` | yes |
| `hubspot.batch_upsert_listings` | `POST /crm/v3/objects/0-420/batch/upsert` | `crm.objects.listings.write` | yes |
| `hubspot.batch_archive_listings` | `POST /crm/v3/objects/0-420/batch/archive` | `crm.objects.listings.write` | yes |
| `hubspot.batch_read_services` | `POST /crm/v3/objects/0-162/batch/read` | `crm.objects.services.read` | no |
| `hubspot.batch_create_services` | `POST /crm/v3/objects/0-162/batch/create` | `crm.objects.services.write` | yes |
| `hubspot.batch_update_services` | `POST /crm/v3/objects/0-162/batch/update` | `crm.objects.services.write` | yes |
| `hubspot.batch_upsert_services` | `POST /crm/v3/objects/0-162/batch/upsert` | `crm.objects.services.write` | yes |
| `hubspot.batch_archive_services` | `POST /crm/v3/objects/0-162/batch/archive` | `crm.objects.services.write` | yes |
| `hubspot.batch_read_projects` | `POST /crm/v3/objects/0-970/batch/read` | `crm.objects.projects.read` | no |
| `hubspot.batch_create_projects` | `POST /crm/v3/objects/0-970/batch/create` | `crm.objects.projects.write` | yes |
| `hubspot.batch_update_projects` | `POST /crm/v3/objects/0-970/batch/update` | `crm.objects.projects.write` | yes |
| `hubspot.batch_upsert_projects` | `POST /crm/v3/objects/0-970/batch/upsert` | `crm.objects.projects.write` | yes |
| `hubspot.batch_archive_projects` | `POST /crm/v3/objects/0-970/batch/archive` | `crm.objects.projects.write` | yes |
| `hubspot.batch_read_discounts` | `POST /crm/v3/objects/discounts/batch/read` | `crm.objects.line_items.read` | no |
| `hubspot.batch_create_discounts` | `POST /crm/v3/objects/discounts/batch/create` | `crm.objects.line_items.write` | yes |
| `hubspot.batch_update_discounts` | `POST /crm/v3/objects/discounts/batch/update` | `crm.objects.line_items.write` | yes |
| `hubspot.batch_upsert_discounts` | `POST /crm/v3/objects/discounts/batch/upsert` | `crm.objects.line_items.write` | yes |
| `hubspot.batch_archive_discounts` | `POST /crm/v3/objects/discounts/batch/archive` | `crm.objects.line_items.write` | yes |
| `hubspot.batch_read_fees` | `POST /crm/v3/objects/fees/batch/read` | `crm.objects.line_items.read` | no |
| `hubspot.batch_create_fees` | `POST /crm/v3/objects/fees/batch/create` | `crm.objects.line_items.write` | yes |
| `hubspot.batch_update_fees` | `POST /crm/v3/objects/fees/batch/update` | `crm.objects.line_items.write` | yes |
| `hubspot.batch_upsert_fees` | `POST /crm/v3/objects/fees/batch/upsert` | `crm.objects.line_items.write` | yes |
| `hubspot.batch_archive_fees` | `POST /crm/v3/objects/fees/batch/archive` | `crm.objects.line_items.write` | yes |
| `hubspot.batch_read_taxes` | `POST /crm/v3/objects/taxes/batch/read` | `crm.objects.line_items.read` | no |
| `hubspot.batch_create_taxes` | `POST /crm/v3/objects/taxes/batch/create` | `crm.objects.line_items.write` | yes |
| `hubspot.batch_update_taxes` | `POST /crm/v3/objects/taxes/batch/update` | `crm.objects.line_items.write` | yes |
| `hubspot.batch_upsert_taxes` | `POST /crm/v3/objects/taxes/batch/upsert` | `crm.objects.line_items.write` | yes |
| `hubspot.batch_archive_taxes` | `POST /crm/v3/objects/taxes/batch/archive` | `crm.objects.line_items.write` | yes |
| `hubspot.batch_read_commerce_payments` | `POST /crm/v3/objects/commerce_payments/batch/read` | `crm.objects.commercepayments.read` | no |
| `hubspot.batch_create_commerce_payments` | `POST /crm/v3/objects/commerce_payments/batch/create` | `crm.objects.commercepayments.write` | yes |
| `hubspot.batch_update_commerce_payments` | `POST /crm/v3/objects/commerce_payments/batch/update` | `crm.objects.commercepayments.write` | yes |
| `hubspot.batch_upsert_commerce_payments` | `POST /crm/v3/objects/commerce_payments/batch/upsert` | `crm.objects.commercepayments.write` | yes |
| `hubspot.batch_archive_commerce_payments` | `POST /crm/v3/objects/commerce_payments/batch/archive` | `crm.objects.commercepayments.write` | yes |
| `hubspot.batch_read_commerce_subscriptions` | `POST /crm/v3/objects/subscriptions/batch/read` | `crm.objects.subscriptions.read` | no |
| `hubspot.batch_create_commerce_subscriptions` | `POST /crm/v3/objects/subscriptions/batch/create` | `crm.objects.subscriptions.write` | yes |
| `hubspot.batch_update_commerce_subscriptions` | `POST /crm/v3/objects/subscriptions/batch/update` | `crm.objects.subscriptions.write` | yes |
| `hubspot.batch_upsert_commerce_subscriptions` | `POST /crm/v3/objects/subscriptions/batch/upsert` | `crm.objects.subscriptions.write` | yes |
| `hubspot.batch_archive_commerce_subscriptions` | `POST /crm/v3/objects/subscriptions/batch/archive` | `crm.objects.subscriptions.write` | yes |
| `hubspot.batch_read_crm_users` | `POST /crm/v3/objects/users/batch/read` | `crm.objects.users.read` | no |
| `hubspot.batch_create_crm_users` | `POST /crm/v3/objects/users/batch/create` | `crm.objects.users.write` | yes |
| `hubspot.batch_update_crm_users` | `POST /crm/v3/objects/users/batch/update` | `crm.objects.users.write` | yes |
| `hubspot.batch_upsert_crm_users` | `POST /crm/v3/objects/users/batch/upsert` | `crm.objects.users.write` | yes |
| `hubspot.batch_archive_crm_users` | `POST /crm/v3/objects/users/batch/archive` | `crm.objects.users.write` | yes |
| `hubspot.batch_read_goals` | `POST /crm/v3/objects/goal_targets/batch/read` | `crm.objects.goals.read` | no |
| `hubspot.batch_read_feedback_submissions` | `POST /crm/v3/objects/feedback_submissions/batch/read` | `crm.objects.feedback_submissions.read` | no |
| `hubspot.batch_read_payments` | `POST /crm/v3/objects/payments/batch/read` | `crm.objects.commercepayments.read` | no |
| `hubspot.batch_read_engagements` | `POST /crm/v3/objects/{engagement_type}/batch/read` | `crm.objects.contacts.read` | no |
| `hubspot.batch_create_engagements` | `POST /crm/v3/objects/{engagement_type}/batch/create` | `crm.objects.contacts.write` | yes |
| `hubspot.batch_update_engagements` | `POST /crm/v3/objects/{engagement_type}/batch/update` | `crm.objects.contacts.write` | yes |
| `hubspot.batch_upsert_engagements` | `POST /crm/v3/objects/{engagement_type}/batch/upsert` | `crm.objects.contacts.write` | yes |
| `hubspot.batch_archive_engagements` | `POST /crm/v3/objects/{engagement_type}/batch/archive` | `crm.objects.contacts.write` | yes |
| `hubspot.batch_read_custom_records` | `POST /crm/v3/objects/{object_type}/batch/read` | `crm.objects.custom.read` | no |
| `hubspot.batch_create_custom_records` | `POST /crm/v3/objects/{object_type}/batch/create` | `crm.objects.custom.write` | yes |
| `hubspot.batch_update_custom_records` | `POST /crm/v3/objects/{object_type}/batch/update` | `crm.objects.custom.write` | yes |
| `hubspot.batch_upsert_custom_records` | `POST /crm/v3/objects/{object_type}/batch/upsert` | `crm.objects.custom.write` | yes |
| `hubspot.batch_archive_custom_records` | `POST /crm/v3/objects/{object_type}/batch/archive` | `crm.objects.custom.write` | yes |
| `hubspot.batch_read_properties` | `POST /crm/v3/properties/{object_type}/batch/read` | `crm.schemas.contacts.read` | no |
| `hubspot.batch_create_properties` | `POST /crm/v3/properties/{object_type}/batch/create` | `crm.schemas.contacts.write` | yes |
| `hubspot.batch_archive_properties` | `POST /crm/v3/properties/{object_type}/batch/archive` | `crm.schemas.contacts.write` | yes |
| `hubspot.list_property_validations` | `GET /crm/v3/property-validations/{object_type_id}` | `crm.schemas.contacts.read` | no |
| `hubspot.get_property_validation` | `GET /crm/v3/property-validations/{object_type_id}/{property_name}/rule-type/{rule_type}` | `crm.schemas.contacts.read` | no |
| `hubspot.update_property_validation` | `PUT /crm/v3/property-validations/{object_type_id}/{property_name}/rule-type/{rule_type}` | `crm.schemas.contacts.write` | yes |
| `hubspot.list_association_limits` | `GET /crm/v4/associations/definitions/configurations/all` | `crm.objects.contacts.read` | no |
| `hubspot.set_association_limits` | `POST /crm/v4/associations/definitions/configurations/{from_object_type}/{to_object_type}/batch/create` | `crm.objects.contacts.write` | yes |
| `hubspot.update_association_limits` | `POST /crm/v4/associations/definitions/configurations/{from_object_type}/{to_object_type}/batch/update` | `crm.objects.contacts.write` | yes |
| `hubspot.delete_association_limits` | `POST /crm/v4/associations/definitions/configurations/{from_object_type}/{to_object_type}/batch/purge` | `crm.objects.contacts.write` | yes |
| `hubspot.get_crm_limits` | `GET /crm/v3/limits/associations/records/{from_object_type_id}/to` | `crm.objects.contacts.read` | no |
| `hubspot.get_object_library_enablement` | `GET /crm/v3/object-library/enablement/{object_type_id}` | `crm.objects.contacts.read` | no |
| `hubspot.batch_read_deal_splits` | `POST /crm/v3/objects/deals/splits/batch/read` | `crm.dealsplits.read_write` | no |
| `hubspot.batch_upsert_deal_splits` | `POST /crm/v3/objects/deals/splits/batch/upsert` | `crm.dealsplits.read_write` | yes |
| `hubspot.list_tax_rates` | `GET /tax-rates/v1/tax-rates` | `tax_rates.read` | no |
| `hubspot.get_tax_rate` | `GET /tax-rates/v1/tax-rates/{tax_rate_id}` | `tax_rates.read` | no |
| `hubspot.cancel_commerce_subscription` | `POST /payments-subscriptions/v1/subscriptions/crm/{commerce_subscription_id}/cancel` | `crm.objects.subscriptions.write` | yes |
| `hubspot.pause_commerce_subscription` | `POST /payments-subscriptions/v1/subscriptions/crm/{commerce_subscription_id}/pause` | `crm.objects.subscriptions.write` | yes |
| `hubspot.unpause_commerce_subscription` | `POST /payments-subscriptions/v1/subscriptions/crm/{commerce_subscription_id}/unpause` | `crm.objects.subscriptions.write` | yes |
| `hubspot.create_workflow` | `POST /automation/v4/flows` | `automation` | yes |
| `hubspot.update_workflow` | `PUT /automation/v4/flows/{workflow_id}` | `automation` | yes |
| `hubspot.batch_read_workflows` | `POST /automation/v4/flows/batch/read` | `automation` | no |
| `hubspot.batch_read_workflow_id_mappings` | `POST /automation/v4/workflow-id-mappings/batch/read` | `automation` | no |
| `hubspot.list_workflow_email_campaigns` | `GET /automation/v4/flows/email-campaigns` | `automation` | no |
| `hubspot.get_workflow_performance` | `GET /automation/v4/flows/performance/{workflow_id}` | `automation` | no |
| `hubspot.publish_marketing_email` | `POST /marketing/v3/emails/{email_id}/publish` | `marketing-email` | yes |
| `hubspot.unpublish_marketing_email` | `POST /marketing/v3/emails/{email_id}/unpublish` | `marketing-email` | yes |
| `hubspot.get_marketing_email_draft` | `GET /marketing/v3/emails/{email_id}/draft` | `content` | no |
| `hubspot.update_marketing_email_draft` | `PATCH /marketing/v3/emails/{email_id}/draft` | `content` | yes |
| `hubspot.reset_marketing_email_draft` | `POST /marketing/v3/emails/{email_id}/draft/reset` | `content` | yes |
| `hubspot.list_marketing_email_revisions` | `GET /marketing/v3/emails/{email_id}/revisions` | `content` | no |
| `hubspot.get_marketing_email_revision` | `GET /marketing/v3/emails/{email_id}/revisions/{revision_id}` | `content` | no |
| `hubspot.restore_marketing_email_revision` | `POST /marketing/v3/emails/{email_id}/revisions/{revision_id}/restore` | `content` | yes |
| `hubspot.restore_marketing_email_revision_to_draft` | `POST /marketing/v3/emails/{email_id}/revisions/{revision_id}/restore-to-draft` | `content` | yes |
| `hubspot.create_marketing_email_ab_variation` | `POST /marketing/v3/emails/ab-test/create-variation` | `content` | yes |
| `hubspot.get_marketing_email_ab_variation` | `GET /marketing/v3/emails/{email_id}/ab-test/get-variation` | `content` | no |
| `hubspot.get_marketing_email_statistics` | `GET /marketing/v3/emails/statistics/list` | `content` | no |
| `hubspot.get_marketing_email_histogram` | `GET /marketing/v3/emails/statistics/histogram` | `content` | no |
| `hubspot.send_marketing_email` | `POST /marketing/v4/email/single-send` | `marketing-email` | yes |
| `hubspot.batch_read_campaigns` | `POST /marketing/v3/campaigns/batch/read` | `marketing.campaigns.read` | no |
| `hubspot.batch_create_campaigns` | `POST /marketing/v3/campaigns/batch/create` | `marketing.campaigns.write` | yes |
| `hubspot.batch_update_campaigns` | `POST /marketing/v3/campaigns/batch/update` | `marketing.campaigns.write` | yes |
| `hubspot.batch_archive_campaigns` | `POST /marketing/v3/campaigns/batch/archive` | `marketing.campaigns.write` | yes |
| `hubspot.list_campaign_assets` | `GET /marketing/v3/campaigns/{campaign_id}/assets/{asset_type}` | `marketing.campaigns.read` | no |
| `hubspot.add_campaign_asset` | `PUT /marketing/v3/campaigns/{campaign_id}/assets/{asset_type}/{asset_id}` | `marketing.campaigns.write` | yes |
| `hubspot.remove_campaign_asset` | `DELETE /marketing/v3/campaigns/{campaign_id}/assets/{asset_type}/{asset_id}` | `marketing.campaigns.write` | yes |
| `hubspot.get_campaign_budget` | `GET /marketing/v3/campaigns/{campaign_id}/budget/totals` | `marketing.campaigns.read` | no |
| `hubspot.create_campaign_budget_item` | `POST /marketing/v3/campaigns/{campaign_id}/budget` | `marketing.campaigns.write` | yes |
| `hubspot.get_campaign_budget_item` | `GET /marketing/v3/campaigns/{campaign_id}/budget/{budget_item_id}` | `marketing.campaigns.read` | no |
| `hubspot.update_campaign_budget_item` | `PUT /marketing/v3/campaigns/{campaign_id}/budget/{budget_item_id}` | `marketing.campaigns.write` | yes |
| `hubspot.delete_campaign_budget_item` | `DELETE /marketing/v3/campaigns/{campaign_id}/budget/{budget_item_id}` | `marketing.campaigns.write` | yes |
| `hubspot.create_campaign_spend_item` | `POST /marketing/v3/campaigns/{campaign_id}/spend` | `marketing.campaigns.write` | yes |
| `hubspot.get_campaign_spend_item` | `GET /marketing/v3/campaigns/{campaign_id}/spend/{spend_item_id}` | `marketing.campaigns.read` | no |
| `hubspot.update_campaign_spend_item` | `PUT /marketing/v3/campaigns/{campaign_id}/spend/{spend_item_id}` | `marketing.campaigns.write` | yes |
| `hubspot.delete_campaign_spend_item` | `DELETE /marketing/v3/campaigns/{campaign_id}/spend/{spend_item_id}` | `marketing.campaigns.write` | yes |
| `hubspot.get_campaign_metrics` | `GET /marketing/v3/campaigns/{campaign_id}/reports/metrics` | `marketing.campaigns.read` | no |
| `hubspot.get_campaign_revenue` | `GET /marketing/v3/campaigns/{campaign_id}/reports/revenue` | `marketing.campaigns.revenue.read` | no |
| `hubspot.list_campaign_contacts` | `GET /marketing/v3/campaigns/{campaign_id}/reports/contacts/{contact_type}` | `marketing.campaigns.read` | no |
| `hubspot.list_marketing_events` | `GET /marketing/v3/marketing-events` | `crm.objects.marketing_events.read` | no |
| `hubspot.get_marketing_event` | `GET /marketing/v3/marketing-events/{marketing_event_id}` | `crm.objects.marketing_events.read` | no |
| `hubspot.create_marketing_event` | `POST /marketing/v3/marketing-events/events` | `crm.objects.marketing_events.write` | yes |
| `hubspot.update_marketing_event` | `PATCH /marketing/v3/marketing-events/{marketing_event_id}` | `crm.objects.marketing_events.write` | yes |
| `hubspot.delete_marketing_event` | `DELETE /marketing/v3/marketing-events/{marketing_event_id}` | `crm.objects.marketing_events.write` | yes |
| `hubspot.search_marketing_events` | `GET /marketing/v3/marketing-events/events/search` | `crm.objects.marketing_events.read` | no |
| `hubspot.get_marketing_events_by_external_id` | `GET /marketing/v3/marketing-events/{external_event_id}/identifiers` | `crm.objects.marketing_events.read` | no |
| `hubspot.cancel_marketing_event` | `POST /marketing/v3/marketing-events/events/{external_event_id}/cancel` | `crm.objects.marketing_events.write` | yes |
| `hubspot.complete_marketing_event` | `POST /marketing/v3/marketing-events/events/{external_event_id}/complete` | `crm.objects.marketing_events.write` | yes |
| `hubspot.record_marketing_event_attendance` | `POST /marketing/v3/marketing-events/{marketing_event_id}/attendance/{state}/create` | `crm.objects.marketing_events.write` | yes |
| `hubspot.record_marketing_event_attendance_by_email` | `POST /marketing/v3/marketing-events/{marketing_event_id}/attendance/{state}/email-create` | `crm.objects.marketing_events.write` | yes |
| `hubspot.get_marketing_event_participation` | `GET /marketing/v3/marketing-events/participations/{marketing_event_id}` | `crm.objects.marketing_events.read` | no |
| `hubspot.list_marketing_event_participations` | `GET /marketing/v3/marketing-events/participations/{marketing_event_id}/breakdown` | `crm.objects.marketing_events.read` | no |
| `hubspot.list_contact_event_participations` | `GET /marketing/v3/marketing-events/participations/contacts/{contact_identifier}/breakdown` | `crm.objects.marketing_events.read` | no |
| `hubspot.list_marketing_event_lists` | `GET /marketing/v3/marketing-events/associations/{marketing_event_id}/lists` | `crm.objects.marketing_events.write` | no |
| `hubspot.add_marketing_event_list` | `PUT /marketing/v3/marketing-events/associations/{marketing_event_id}/lists/{list_id}` | `crm.objects.marketing_events.write` | yes |
| `hubspot.remove_marketing_event_list` | `DELETE /marketing/v3/marketing-events/associations/{marketing_event_id}/lists/{list_id}` | `crm.objects.marketing_events.write` | yes |
| `hubspot.list_smtp_tokens` | `GET /marketing/v3/transactional/smtp-tokens` | `transactional-email` | no |
| `hubspot.get_smtp_token` | `GET /marketing/v3/transactional/smtp-tokens/{token_id}` | `transactional-email` | no |
| `hubspot.create_smtp_token` | `POST /marketing/v3/transactional/smtp-tokens` | `transactional-email` | yes |
| `hubspot.delete_smtp_token` | `DELETE /marketing/v3/transactional/smtp-tokens/{token_id}` | `transactional-email` | yes |
| `hubspot.reset_smtp_token_password` | `POST /marketing/v3/transactional/smtp-tokens/{token_id}/password-reset` | `transactional-email` | yes |
| `hubspot.list_subscription_definitions` | `GET /communication-preferences/v4/definitions` | `communication_preferences.read_write` | no |
| `hubspot.get_subscription_statuses` | `GET /communication-preferences/v4/statuses/{subscriber}` | `communication_preferences.read_write` | no |
| `hubspot.set_subscription_status` | `POST /communication-preferences/v4/statuses/{subscriber}` | `communication_preferences.read_write` | yes |
| `hubspot.batch_get_subscription_statuses` | `POST /communication-preferences/v4/statuses/batch/read` | `communication_preferences.statuses.batch.read` | no |
| `hubspot.batch_set_subscription_statuses` | `POST /communication-preferences/v4/statuses/batch/write` | `communication_preferences.statuses.batch.write` | yes |
| `hubspot.get_unsubscribe_all_status` | `GET /communication-preferences/v4/statuses/{subscriber}/unsubscribe-all` | `communication_preferences.read_write` | no |
| `hubspot.unsubscribe_from_all` | `POST /communication-preferences/v4/statuses/{subscriber}/unsubscribe-all` | `communication_preferences.read_write` | yes |
| `hubspot.batch_get_unsubscribe_all_statuses` | `POST /communication-preferences/v4/statuses/batch/unsubscribe-all/read` | `communication_preferences.statuses.batch.read` | no |
| `hubspot.batch_unsubscribe_from_all` | `POST /communication-preferences/v4/statuses/batch/unsubscribe-all` | `communication_preferences.statuses.batch.write` | yes |
| `hubspot.get_subscription_links` | `POST /communication-preferences/v4/links/generate` | `communication_preferences.read_write` | no |
| `hubspot.update_file` | `PATCH /files/v3/files/{file_id}` | `files.write` | yes |
| `hubspot.gdpr_delete_file` | `DELETE /files/v3/files/{file_id}/gdpr-delete` | `files.delete` | yes |
| `hubspot.get_file_folder` | `GET /files/v3/folders/{folder_id}` | `files.read` | no |
| `hubspot.update_file_folder` | `PATCH /files/v3/folders/{folder_id}` | `files.write` | yes |
| `hubspot.send_behavioral_event` | `POST /events/v3/send` | `analytics.behavioral_events.send` | yes |
| `hubspot.batch_send_behavioral_events` | `POST /events/v3/send/batch` | `analytics.behavioral_events.send` | yes |
| `hubspot.list_event_occurrences` | `GET /events/v3/events` | `crm.objects.contacts.read` | no |
| `hubspot.list_event_types` | `GET /events/v3/events/event-types` | `crm.objects.contacts.read` | no |
| `hubspot.list_event_definitions` | `GET /events/v3/event-definitions` | `behavioral_events.event_definitions.read_write` | no |
| `hubspot.get_event_definition` | `GET /events/v3/event-definitions/{event_name}` | `behavioral_events.event_definitions.read_write` | no |
| `hubspot.create_event_definition` | `POST /events/v3/event-definitions` | `behavioral_events.event_definitions.read_write` | yes |
| `hubspot.update_event_definition` | `PATCH /events/v3/event-definitions/{event_name}` | `behavioral_events.event_definitions.read_write` | yes |
| `hubspot.delete_event_definition` | `DELETE /events/v3/event-definitions/{event_name}` | `behavioral_events.event_definitions.read_write` | yes |
| `hubspot.create_event_definition_property` | `POST /events/v3/event-definitions/{event_name}/property` | `behavioral_events.event_definitions.read_write` | yes |
| `hubspot.update_event_definition_property` | `PATCH /events/v3/event-definitions/{event_name}/property/{property_name}` | `behavioral_events.event_definitions.read_write` | yes |
| `hubspot.delete_event_definition_property` | `DELETE /events/v3/event-definitions/{event_name}/property/{property_name}` | `behavioral_events.event_definitions.read_write` | yes |
| `hubspot.get_company_currency` | `GET /settings/v3/currencies/company-currency` | `settings.currencies.read` | no |
| `hubspot.set_company_currency` | `PUT /settings/v3/currencies/company-currency` | `settings.currencies.write` | yes |
| `hubspot.list_currency_codes` | `GET /settings/v3/currencies/codes` | `settings.currencies.read` | no |
| `hubspot.list_exchange_rates` | `GET /settings/v3/currencies/exchange-rates` | `settings.currencies.read` | no |
| `hubspot.list_current_exchange_rates` | `GET /settings/v3/currencies/exchange-rates/current` | `settings.currencies.read` | no |
| `hubspot.get_exchange_rate` | `GET /settings/v3/currencies/exchange-rates/{exchange_rate_id}` | `settings.currencies.read` | no |
| `hubspot.create_exchange_rate` | `POST /settings/v3/currencies/exchange-rates` | `settings.currencies.write` | yes |
| `hubspot.update_exchange_rate` | `PATCH /settings/v3/currencies/exchange-rates/{exchange_rate_id}` | `settings.currencies.write` | yes |
| `hubspot.batch_read_exchange_rates` | `POST /settings/v3/currencies/exchange-rates/batch/read` | `settings.currencies.read` | no |
| `hubspot.batch_create_exchange_rates` | `POST /settings/v3/currencies/exchange-rates/batch/create` | `settings.currencies.write` | yes |
| `hubspot.batch_update_exchange_rates` | `POST /settings/v3/currencies/exchange-rates/batch/update` | `settings.currencies.write` | yes |
| `hubspot.set_currency_pair_visibility` | `POST /settings/v3/currencies/exchange-rates/update-visibility` | `settings.currencies.write` | yes |
| `hubspot.add_central_fx_currency` | `POST /settings/v3/currencies/central-fx-rates/add-currency` | `settings.currencies.write` | yes |
| `hubspot.get_central_fx_info` | `GET /settings/v3/currencies/central-fx-rates/information` | `settings.currencies.read` | no |
| `hubspot.list_central_fx_unsupported_currencies` | `GET /settings/v3/currencies/central-fx-rates/unsupported-currencies` | `settings.currencies.read` | no |
| `hubspot.list_audit_logs` | `GET /account-info/v3/activity/audit-logs` | `account-info.security.read` | no |
| `hubspot.list_login_activity` | `GET /account-info/v3/activity/login` | `account-info.security.read` | no |
| `hubspot.list_security_activity` | `GET /account-info/v3/activity/security` | `account-info.security.read` | no |
| `hubspot.list_blog_posts` | `GET /cms/v3/blogs/posts` | `content` | no |
| `hubspot.get_blog_post` | `GET /cms/v3/blogs/posts/{blog_post_id}` | `content` | no |
| `hubspot.create_blog_post` | `POST /cms/v3/blogs/posts` | `content` | yes |
| `hubspot.update_blog_post` | `PATCH /cms/v3/blogs/posts/{blog_post_id}` | `content` | yes |
| `hubspot.delete_blog_post` | `DELETE /cms/v3/blogs/posts/{blog_post_id}` | `content` | yes |
| `hubspot.batch_read_blog_posts` | `POST /cms/v3/blogs/posts/batch/read` | `content` | no |
| `hubspot.batch_create_blog_posts` | `POST /cms/v3/blogs/posts/batch/create` | `content` | yes |
| `hubspot.batch_update_blog_posts` | `POST /cms/v3/blogs/posts/batch/update` | `content` | yes |
| `hubspot.batch_archive_blog_posts` | `POST /cms/v3/blogs/posts/batch/archive` | `content` | yes |
| `hubspot.attach_blog_post_to_language_group` | `POST /cms/v3/blogs/posts/multi-language/attach-to-lang-group` | `content` | yes |
| `hubspot.detach_blog_post_from_language_group` | `POST /cms/v3/blogs/posts/multi-language/detach-from-lang-group` | `content` | yes |
| `hubspot.create_blog_post_language_variation` | `POST /cms/v3/blogs/posts/multi-language/create-language-variation` | `content` | yes |
| `hubspot.set_blog_post_primary_language` | `PUT /cms/v3/blogs/posts/multi-language/set-new-lang-primary` | `content` | yes |
| `hubspot.update_blog_post_languages` | `POST /cms/v3/blogs/posts/multi-language/update-languages` | `content` | yes |
| `hubspot.get_blog_post_draft` | `GET /cms/v3/blogs/posts/{blog_post_id}/draft` | `content` | no |
| `hubspot.update_blog_post_draft` | `PATCH /cms/v3/blogs/posts/{blog_post_id}/draft` | `content` | yes |
| `hubspot.publish_blog_post_draft` | `POST /cms/v3/blogs/posts/{blog_post_id}/draft/push-live` | `content` | yes |
| `hubspot.reset_blog_post_draft` | `POST /cms/v3/blogs/posts/{blog_post_id}/draft/reset` | `content` | yes |
| `hubspot.list_blog_post_revisions` | `GET /cms/v3/blogs/posts/{blog_post_id}/revisions` | `content` | no |
| `hubspot.get_blog_post_revision` | `GET /cms/v3/blogs/posts/{blog_post_id}/revisions/{revision_id}` | `content` | no |
| `hubspot.restore_blog_post_revision` | `POST /cms/v3/blogs/posts/{blog_post_id}/revisions/{revision_id}/restore` | `content` | yes |
| `hubspot.restore_blog_post_revision_to_draft` | `POST /cms/v3/blogs/posts/{blog_post_id}/revisions/{revision_id}/restore-to-draft` | `content` | yes |
| `hubspot.clone_blog_post` | `POST /cms/v3/blogs/posts/clone` | `content` | yes |
| `hubspot.schedule_blog_post` | `POST /cms/v3/blogs/posts/schedule` | `content` | yes |
| `hubspot.list_blog_authors` | `GET /cms/v3/blogs/authors` | `content` | no |
| `hubspot.get_blog_author` | `GET /cms/v3/blogs/authors/{blog_author_id}` | `content` | no |
| `hubspot.create_blog_author` | `POST /cms/v3/blogs/authors` | `content` | yes |
| `hubspot.update_blog_author` | `PATCH /cms/v3/blogs/authors/{blog_author_id}` | `content` | yes |
| `hubspot.delete_blog_author` | `DELETE /cms/v3/blogs/authors/{blog_author_id}` | `content` | yes |
| `hubspot.batch_read_blog_authors` | `POST /cms/v3/blogs/authors/batch/read` | `content` | no |
| `hubspot.batch_create_blog_authors` | `POST /cms/v3/blogs/authors/batch/create` | `content` | yes |
| `hubspot.batch_update_blog_authors` | `POST /cms/v3/blogs/authors/batch/update` | `content` | yes |
| `hubspot.batch_archive_blog_authors` | `POST /cms/v3/blogs/authors/batch/archive` | `content` | yes |
| `hubspot.attach_blog_author_to_language_group` | `POST /cms/v3/blogs/authors/multi-language/attach-to-lang-group` | `content` | yes |
| `hubspot.detach_blog_author_from_language_group` | `POST /cms/v3/blogs/authors/multi-language/detach-from-lang-group` | `content` | yes |
| `hubspot.create_blog_author_language_variation` | `POST /cms/v3/blogs/authors/multi-language/create-language-variation` | `content` | yes |
| `hubspot.set_blog_author_primary_language` | `PUT /cms/v3/blogs/authors/multi-language/set-new-lang-primary` | `content` | yes |
| `hubspot.update_blog_author_languages` | `POST /cms/v3/blogs/authors/multi-language/update-languages` | `content` | yes |
| `hubspot.list_blog_tags` | `GET /cms/v3/blogs/tags` | `content` | no |
| `hubspot.get_blog_tag` | `GET /cms/v3/blogs/tags/{blog_tag_id}` | `content` | no |
| `hubspot.create_blog_tag` | `POST /cms/v3/blogs/tags` | `content` | yes |
| `hubspot.update_blog_tag` | `PATCH /cms/v3/blogs/tags/{blog_tag_id}` | `content` | yes |
| `hubspot.delete_blog_tag` | `DELETE /cms/v3/blogs/tags/{blog_tag_id}` | `content` | yes |
| `hubspot.batch_read_blog_tags` | `POST /cms/v3/blogs/tags/batch/read` | `content` | no |
| `hubspot.batch_create_blog_tags` | `POST /cms/v3/blogs/tags/batch/create` | `content` | yes |
| `hubspot.batch_update_blog_tags` | `POST /cms/v3/blogs/tags/batch/update` | `content` | yes |
| `hubspot.batch_archive_blog_tags` | `POST /cms/v3/blogs/tags/batch/archive` | `content` | yes |
| `hubspot.attach_blog_tag_to_language_group` | `POST /cms/v3/blogs/tags/multi-language/attach-to-lang-group` | `content` | yes |
| `hubspot.detach_blog_tag_from_language_group` | `POST /cms/v3/blogs/tags/multi-language/detach-from-lang-group` | `content` | yes |
| `hubspot.create_blog_tag_language_variation` | `POST /cms/v3/blogs/tags/multi-language/create-language-variation` | `content` | yes |
| `hubspot.set_blog_tag_primary_language` | `PUT /cms/v3/blogs/tags/multi-language/set-new-lang-primary` | `content` | yes |
| `hubspot.update_blog_tag_languages` | `POST /cms/v3/blogs/tags/multi-language/update-languages` | `content` | yes |
| `hubspot.list_site_pages` | `GET /cms/v3/pages/site-pages` | `content` | no |
| `hubspot.get_site_page` | `GET /cms/v3/pages/site-pages/{site_page_id}` | `content` | no |
| `hubspot.create_site_page` | `POST /cms/v3/pages/site-pages` | `content` | yes |
| `hubspot.update_site_page` | `PATCH /cms/v3/pages/site-pages/{site_page_id}` | `content` | yes |
| `hubspot.delete_site_page` | `DELETE /cms/v3/pages/site-pages/{site_page_id}` | `content` | yes |
| `hubspot.batch_read_site_pages` | `POST /cms/v3/pages/site-pages/batch/read` | `content` | no |
| `hubspot.batch_create_site_pages` | `POST /cms/v3/pages/site-pages/batch/create` | `content` | yes |
| `hubspot.batch_update_site_pages` | `POST /cms/v3/pages/site-pages/batch/update` | `content` | yes |
| `hubspot.batch_archive_site_pages` | `POST /cms/v3/pages/site-pages/batch/archive` | `content` | yes |
| `hubspot.attach_site_page_to_language_group` | `POST /cms/v3/pages/site-pages/multi-language/attach-to-lang-group` | `content` | yes |
| `hubspot.detach_site_page_from_language_group` | `POST /cms/v3/pages/site-pages/multi-language/detach-from-lang-group` | `content` | yes |
| `hubspot.create_site_page_language_variation` | `POST /cms/v3/pages/site-pages/multi-language/create-language-variation` | `content` | yes |
| `hubspot.set_site_page_primary_language` | `PUT /cms/v3/pages/site-pages/multi-language/set-new-lang-primary` | `content` | yes |
| `hubspot.update_site_page_languages` | `POST /cms/v3/pages/site-pages/multi-language/update-languages` | `content` | yes |
| `hubspot.get_site_page_draft` | `GET /cms/v3/pages/site-pages/{site_page_id}/draft` | `content` | no |
| `hubspot.update_site_page_draft` | `PATCH /cms/v3/pages/site-pages/{site_page_id}/draft` | `content` | yes |
| `hubspot.publish_site_page_draft` | `POST /cms/v3/pages/site-pages/{site_page_id}/draft/push-live` | `content` | yes |
| `hubspot.reset_site_page_draft` | `POST /cms/v3/pages/site-pages/{site_page_id}/draft/reset` | `content` | yes |
| `hubspot.list_site_page_revisions` | `GET /cms/v3/pages/site-pages/{site_page_id}/revisions` | `content` | no |
| `hubspot.get_site_page_revision` | `GET /cms/v3/pages/site-pages/{site_page_id}/revisions/{revision_id}` | `content` | no |
| `hubspot.restore_site_page_revision` | `POST /cms/v3/pages/site-pages/{site_page_id}/revisions/{revision_id}/restore` | `content` | yes |
| `hubspot.restore_site_page_revision_to_draft` | `POST /cms/v3/pages/site-pages/{site_page_id}/revisions/{revision_id}/restore-to-draft` | `content` | yes |
| `hubspot.clone_site_page` | `POST /cms/v3/pages/site-pages/clone` | `content` | yes |
| `hubspot.schedule_site_page` | `POST /cms/v3/pages/site-pages/schedule` | `content` | yes |
| `hubspot.create_site_page_ab_variation` | `POST /cms/v3/pages/site-pages/ab-test/create-variation` | `content` | yes |
| `hubspot.end_site_page_ab_test` | `POST /cms/v3/pages/site-pages/ab-test/end` | `content` | yes |
| `hubspot.rerun_site_page_ab_test` | `POST /cms/v3/pages/site-pages/ab-test/rerun` | `content` | yes |
| `hubspot.list_landing_pages` | `GET /cms/v3/pages/landing-pages` | `content` | no |
| `hubspot.get_landing_page` | `GET /cms/v3/pages/landing-pages/{landing_page_id}` | `content` | no |
| `hubspot.create_landing_page` | `POST /cms/v3/pages/landing-pages` | `content` | yes |
| `hubspot.update_landing_page` | `PATCH /cms/v3/pages/landing-pages/{landing_page_id}` | `content` | yes |
| `hubspot.delete_landing_page` | `DELETE /cms/v3/pages/landing-pages/{landing_page_id}` | `content` | yes |
| `hubspot.batch_read_landing_pages` | `POST /cms/v3/pages/landing-pages/batch/read` | `content` | no |
| `hubspot.batch_create_landing_pages` | `POST /cms/v3/pages/landing-pages/batch/create` | `content` | yes |
| `hubspot.batch_update_landing_pages` | `POST /cms/v3/pages/landing-pages/batch/update` | `content` | yes |
| `hubspot.batch_archive_landing_pages` | `POST /cms/v3/pages/landing-pages/batch/archive` | `content` | yes |
| `hubspot.attach_landing_page_to_language_group` | `POST /cms/v3/pages/landing-pages/multi-language/attach-to-lang-group` | `content` | yes |
| `hubspot.detach_landing_page_from_language_group` | `POST /cms/v3/pages/landing-pages/multi-language/detach-from-lang-group` | `content` | yes |
| `hubspot.create_landing_page_language_variation` | `POST /cms/v3/pages/landing-pages/multi-language/create-language-variation` | `content` | yes |
| `hubspot.set_landing_page_primary_language` | `PUT /cms/v3/pages/landing-pages/multi-language/set-new-lang-primary` | `content` | yes |
| `hubspot.update_landing_page_languages` | `POST /cms/v3/pages/landing-pages/multi-language/update-languages` | `content` | yes |
| `hubspot.get_landing_page_draft` | `GET /cms/v3/pages/landing-pages/{landing_page_id}/draft` | `content` | no |
| `hubspot.update_landing_page_draft` | `PATCH /cms/v3/pages/landing-pages/{landing_page_id}/draft` | `content` | yes |
| `hubspot.publish_landing_page_draft` | `POST /cms/v3/pages/landing-pages/{landing_page_id}/draft/push-live` | `content` | yes |
| `hubspot.reset_landing_page_draft` | `POST /cms/v3/pages/landing-pages/{landing_page_id}/draft/reset` | `content` | yes |
| `hubspot.list_landing_page_revisions` | `GET /cms/v3/pages/landing-pages/{landing_page_id}/revisions` | `content` | no |
| `hubspot.get_landing_page_revision` | `GET /cms/v3/pages/landing-pages/{landing_page_id}/revisions/{revision_id}` | `content` | no |
| `hubspot.restore_landing_page_revision` | `POST /cms/v3/pages/landing-pages/{landing_page_id}/revisions/{revision_id}/restore` | `content` | yes |
| `hubspot.restore_landing_page_revision_to_draft` | `POST /cms/v3/pages/landing-pages/{landing_page_id}/revisions/{revision_id}/restore-to-draft` | `content` | yes |
| `hubspot.clone_landing_page` | `POST /cms/v3/pages/landing-pages/clone` | `content` | yes |
| `hubspot.schedule_landing_page` | `POST /cms/v3/pages/landing-pages/schedule` | `content` | yes |
| `hubspot.create_landing_page_ab_variation` | `POST /cms/v3/pages/landing-pages/ab-test/create-variation` | `content` | yes |
| `hubspot.end_landing_page_ab_test` | `POST /cms/v3/pages/landing-pages/ab-test/end` | `content` | yes |
| `hubspot.rerun_landing_page_ab_test` | `POST /cms/v3/pages/landing-pages/ab-test/rerun` | `content` | yes |
| `hubspot.list_landing_page_folders` | `GET /cms/v3/pages/landing-pages/folders` | `content` | no |
| `hubspot.get_landing_page_folder` | `GET /cms/v3/pages/landing-pages/folders/{landing_page_folder_id}` | `content` | no |
| `hubspot.create_landing_page_folder` | `POST /cms/v3/pages/landing-pages/folders` | `content` | yes |
| `hubspot.update_landing_page_folder` | `PATCH /cms/v3/pages/landing-pages/folders/{landing_page_folder_id}` | `content` | yes |
| `hubspot.delete_landing_page_folder` | `DELETE /cms/v3/pages/landing-pages/folders/{landing_page_folder_id}` | `content` | yes |
| `hubspot.batch_read_landing_page_folders` | `POST /cms/v3/pages/landing-pages/folders/batch/read` | `content` | no |
| `hubspot.batch_create_landing_page_folders` | `POST /cms/v3/pages/landing-pages/folders/batch/create` | `content` | yes |
| `hubspot.batch_update_landing_page_folders` | `POST /cms/v3/pages/landing-pages/folders/batch/update` | `content` | yes |
| `hubspot.batch_archive_landing_page_folders` | `POST /cms/v3/pages/landing-pages/folders/batch/archive` | `content` | yes |
| `hubspot.list_landing_page_folder_revisions` | `GET /cms/v3/pages/landing-pages/folders/{landing_page_folder_id}/revisions` | `content` | no |
| `hubspot.get_landing_page_folder_revision` | `GET /cms/v3/pages/landing-pages/folders/{landing_page_folder_id}/revisions/{revision_id}` | `content` | no |
| `hubspot.restore_landing_page_folder_revision` | `POST /cms/v3/pages/landing-pages/folders/{landing_page_folder_id}/revisions/{revision_id}/restore` | `content` | yes |
| `hubspot.list_blogs` | `GET /cms/v3/blog-settings/settings` | `content` | no |
| `hubspot.get_blog` | `GET /cms/v3/blog-settings/settings/{blog_id}` | `content` | no |
| `hubspot.attach_blog_to_language_group` | `POST /cms/v3/blog-settings/settings/multi-language/attach-to-lang-group` | `content` | yes |
| `hubspot.detach_blog_from_language_group` | `POST /cms/v3/blog-settings/settings/multi-language/detach-from-lang-group` | `content` | yes |
| `hubspot.create_blog_language_variation` | `POST /cms/v3/blog-settings/settings/multi-language/create-language-variation` | `content` | yes |
| `hubspot.set_blog_primary_language` | `PUT /cms/v3/blog-settings/settings/multi-language/set-new-lang-primary` | `content` | yes |
| `hubspot.update_blog_languages` | `POST /cms/v3/blog-settings/settings/multi-language/update-languages` | `content` | yes |
| `hubspot.list_blog_revisions` | `GET /cms/v3/blog-settings/settings/{blog_id}/revisions` | `content` | no |
| `hubspot.get_blog_revision` | `GET /cms/v3/blog-settings/settings/{blog_id}/revisions/{revision_id}` | `content` | no |
| `hubspot.list_hubdb_tables` | `GET /cms/v3/hubdb/tables` | `hubdb.tables.read` | no |
| `hubspot.get_hubdb_table` | `GET /cms/v3/hubdb/tables/{table}[/draft]` | `hubdb.tables.read` | no |
| `hubspot.create_hubdb_table` | `POST /cms/v3/hubdb/tables` | `hubdb.tables.write` | yes |
| `hubspot.update_hubdb_table` | `PATCH /cms/v3/hubdb/tables/{table}/draft` | `hubdb.tables.write` | yes |
| `hubspot.delete_hubdb_table` | `DELETE /cms/v3/hubdb/tables/{table}` | `hubdb.tables.write` | yes |
| `hubspot.clone_hubdb_table` | `POST /cms/v3/hubdb/tables/{table}/draft/clone` | `hubdb.tables.write` | yes |
| `hubspot.publish_hubdb_table` | `POST /cms/v3/hubdb/tables/{table}/draft/publish` | `hubdb.tables.publish` | yes |
| `hubspot.reset_hubdb_table_draft` | `POST /cms/v3/hubdb/tables/{table}/draft/reset` | `hubdb.tables.write` | yes |
| `hubspot.unpublish_hubdb_table` | `POST /cms/v3/hubdb/tables/{table}/unpublish` | `hubdb.tables.publish` | yes |
| `hubspot.delete_hubdb_table_version` | `DELETE /cms/v3/hubdb/tables/{table}/versions/{version_id}` | `hubdb.tables.write` | yes |
| `hubspot.list_hubdb_rows` | `GET /cms/v3/hubdb/tables/{table}/rows[/draft]` | `hubdb.rows.read` | no |
| `hubspot.get_hubdb_row` | `GET /cms/v3/hubdb/tables/{table}/rows/{row_id}` | `hubdb.rows.read` | no |
| `hubspot.create_hubdb_row` | `POST /cms/v3/hubdb/tables/{table}/rows` | `hubdb.rows.write` | yes |
| `hubspot.update_hubdb_row` | `PATCH /cms/v3/hubdb/tables/{table}/rows/{row_id}/draft` | `hubdb.rows.write` | yes |
| `hubspot.replace_hubdb_row` | `PUT /cms/v3/hubdb/tables/{table}/rows/{row_id}/draft` | `hubdb.rows.write` | yes |
| `hubspot.delete_hubdb_row` | `DELETE /cms/v3/hubdb/tables/{table}/rows/{row_id}/draft` | `hubdb.rows.write` | yes |
| `hubspot.clone_hubdb_row` | `POST /cms/v3/hubdb/tables/{table}/rows/{row_id}/draft/clone` | `hubdb.rows.write` | yes |
| `hubspot.batch_read_hubdb_rows` | `POST /cms/v3/hubdb/tables/{table}/rows/batch/read` | `hubdb.rows.read` | no |
| `hubspot.batch_create_hubdb_rows` | `POST /cms/v3/hubdb/tables/{table}/rows/draft/batch/create` | `hubdb.rows.write` | yes |
| `hubspot.batch_update_hubdb_rows` | `POST /cms/v3/hubdb/tables/{table}/rows/draft/batch/update` | `hubdb.rows.write` | yes |
| `hubspot.batch_replace_hubdb_rows` | `POST /cms/v3/hubdb/tables/{table}/rows/draft/batch/replace` | `hubdb.rows.write` | yes |
| `hubspot.batch_clone_hubdb_rows` | `POST /cms/v3/hubdb/tables/{table}/rows/draft/batch/clone` | `hubdb.rows.write` | yes |
| `hubspot.batch_purge_hubdb_rows` | `POST /cms/v3/hubdb/tables/{table}/rows/draft/batch/purge` | `hubdb.rows.write` | yes |
| `hubspot.list_url_redirects` | `GET /cms/url-redirects/v3` | `content` | no |
| `hubspot.get_url_redirect` | `GET /cms/v3/url-redirects/{url_redirect_id}` | `content` | no |
| `hubspot.create_url_redirect` | `POST /cms/url-redirects/v3` | `content` | yes |
| `hubspot.update_url_redirect` | `PATCH /cms/v3/url-redirects/{url_redirect_id}` | `content` | yes |
| `hubspot.delete_url_redirect` | `DELETE /cms/v3/url-redirects/{url_redirect_id}` | `content` | yes |
| `hubspot.list_domains` | `GET /cms/v3/domains` | `cms.domains.read` | no |
| `hubspot.get_domain` | `GET /cms/v3/domains/{domain_id}` | `cms.domains.read` | no |
| `hubspot.list_content_audit_logs` | `GET /cms/audit-logs/v3` | `content` | no |
| `hubspot.search_site_content` | `GET /cms/site-search/v3/search` | `content` | no |
| `hubspot.get_indexed_content` | `GET /cms/v3/site-search/indexed-data/{content_id}` | `content` | no |
| `hubspot.get_external_marketing_event` | `GET /marketing/v3/marketing-events/events/{external_event_id}` | `crm.objects.marketing_events.read` | no |
| `hubspot.upsert_external_marketing_event` | `PUT /marketing/v3/marketing-events/events/{external_event_id}` | `crm.objects.marketing_events.write` | yes |
| `hubspot.update_external_marketing_event` | `PATCH /marketing/v3/marketing-events/events/{external_event_id}` | `crm.objects.marketing_events.write` | yes |
| `hubspot.delete_external_marketing_event` | `DELETE /marketing/v3/marketing-events/events/{external_event_id}` | `crm.objects.marketing_events.write` | yes |
| `hubspot.batch_upsert_marketing_events` | `POST /marketing/v3/marketing-events/events/upsert` | `crm.objects.marketing_events.write` | yes |
| `hubspot.batch_update_marketing_events` | `POST /marketing/v3/marketing-events/batch/update` | `crm.objects.marketing_events.write` | yes |
| `hubspot.batch_archive_marketing_events` | `POST /marketing/v3/marketing-events/batch/archive` | `crm.objects.marketing_events.write` | yes |
| `hubspot.batch_delete_external_marketing_events` | `POST /marketing/v3/marketing-events/events/delete` | `crm.objects.marketing_events.write` | yes |
| `hubspot.record_external_marketing_event_attendance` | `POST /marketing/v3/marketing-events/attendance/{external_event_id}/{state}/create` | `crm.objects.marketing_events.write` | yes |
| `hubspot.record_external_marketing_event_attendance_by_email` | `POST /marketing/v3/marketing-events/attendance/{external_event_id}/{state}/email-create` | `crm.objects.marketing_events.write` | yes |
| `hubspot.list_external_marketing_event_lists` | `GET /marketing/v3/marketing-events/associations/{external_account_id}/{external_event_id}/lists` | `crm.objects.marketing_events.write` | no |
| `hubspot.add_external_marketing_event_list` | `PUT /marketing/v3/marketing-events/associations/{external_account_id}/{external_event_id}/lists/{list_id}` | `crm.objects.marketing_events.write` | yes |
| `hubspot.remove_external_marketing_event_list` | `DELETE /marketing/v3/marketing-events/associations/{external_account_id}/{external_event_id}/lists/{list_id}` | `crm.objects.marketing_events.write` | yes |
| `hubspot.get_external_marketing_event_participation` | `GET /marketing/v3/marketing-events/participations/{external_account_id}/{external_event_id}` | `crm.objects.marketing_events.read` | no |
| `hubspot.list_external_marketing_event_participations` | `GET /marketing/v3/marketing-events/participations/{external_account_id}/{external_event_id}/breakdown` | `crm.objects.marketing_events.read` | no |
| `hubspot.get_file_by_path` | `GET /files/v3/files/stat/{path}` | `files.read` | no |
| `hubspot.get_file_folder_by_path` | `GET /files/v3/folders/{folder_path}` | `files.read` | no |
| `hubspot.delete_file_folder_by_path` | `DELETE /files/v3/folders/{folder_path}` | `files.delete` | yes |
| `hubspot.update_file_folder_async` | `POST /files/v3/folders/update/async` | `files.write` | yes |
| `hubspot.get_file_folder_update_status` | `GET /files/v3/folders/update/async/tasks/{task_id}/status` | `files.read` | no |
| `hubspot.get_lists_by_ids` | `GET /crm/v3/lists` | `crm.lists.read` | no |
| `hubspot.get_list_id_for_legacy_id` | `GET /crm/v3/lists/idmapping` | `crm.lists.read` | no |
| `hubspot.batch_get_list_ids_for_legacy_ids` | `POST /crm/v3/lists/idmapping` | `crm.lists.read` | no |
| `hubspot.batch_read_record_list_memberships` | `POST /crm/v3/lists/records/memberships/batch/read` | `crm.lists.read` | no |
| `hubspot.update_list_members` | `PUT /crm/v3/lists/{list_id}/memberships/add-and-remove` | `crm.lists.write` | yes |
| `hubspot.list_list_memberships_by_join_order` | `GET /crm/v3/lists/{list_id}/memberships/join-order` | `crm.lists.read` | no |
| `hubspot.get_list_conversion` | `GET /crm/v3/lists/{list_id}/schedule-conversion` | `crm.lists.read` | no |
| `hubspot.schedule_list_conversion` | `PUT /crm/v3/lists/{list_id}/schedule-conversion` | `crm.lists.write` | yes |
| `hubspot.cancel_list_conversion` | `DELETE /crm/v3/lists/{list_id}/schedule-conversion` | `crm.lists.write` | yes |
| `hubspot.get_list_size_history` | `GET /crm/v3/lists/{list_id}/size-and-edits-history/between` | `crm.lists.read` | no |
| `hubspot.assign_conversation` | `PUT /conversations/conversations/v3/threads/{thread_id}/assignee` | `conversations.write` | yes |
| `hubspot.unassign_conversation` | `DELETE /conversations/conversations/v3/threads/{thread_id}/assignee` | `conversations.write` | yes |
| `hubspot.get_export` | `GET /crm/v3/exports/export/{export_id}` | `crm.export` | no |
| `hubspot.replace_form` | `PUT /marketing/v3/forms/{form_id}` | `forms` | yes |
| `hubspot.replace_pipeline` | `PUT /crm/v3/pipelines/{objectType}/{pipeline_id}` | `crm.schemas.deals.write` | yes |
| `hubspot.replace_pipeline_stage` | `PUT /crm/v3/pipelines/{objectType}/{pipeline_id}/stages/{stage_id}` | `crm.schemas.deals.write` | yes |
| `hubspot.get_pipeline_stage_audit` | `GET /crm/v3/pipelines/{objectType}/{pipeline_id}/stages/{stage_id}/audit` | `crm.objects.deals.read` | no |
| `hubspot.batch_read_schemas` | `POST /crm-object-schemas/v3/schemas/batch/read` | `crm.schemas.custom.read` | no |

## Scope options

| Scope | Label | Capabilities |
|---|---|---|
| `crm.objects.contacts.read` | Read contacts, engagements, associations, and CRM limits | `list_contacts`, `get_contact`, `search_contacts`, `list_engagements`, `get_engagement`, `search_engagements`, `batch_read_contacts`, `list_associations`, `batch_read_associations`, `list_association_labels`, `batch_read_engagements`, `list_association_limits`, `get_crm_limits`, `get_object_library_enablement`, `list_event_occurrences`, `list_event_types` |
| `crm.objects.contacts.write` | Create and modify contacts, engagements, and associations | `create_contact`, `update_contact`, `delete_contact`, `create_engagement`, `update_engagement`, `delete_engagement`, `batch_create_contacts`, `batch_update_contacts`, `batch_upsert_contacts`, `batch_archive_contacts`, `merge_contacts`, `gdpr_delete_contact`, `create_association`, `create_default_association`, `delete_association`, `batch_create_associations`, `batch_create_default_associations`, `batch_archive_associations`, `batch_archive_association_labels`, `create_association_label`, `update_association_label`, `delete_association_label`, `batch_create_engagements`, `batch_update_engagements`, `batch_upsert_engagements`, `batch_archive_engagements`, `set_association_limits`, `update_association_limits`, `delete_association_limits` |
| `crm.objects.companies.read` | Read companies | `list_companies`, `get_company`, `search_companies`, `batch_read_companies` |
| `crm.objects.companies.write` | Create and modify companies | `create_company`, `update_company`, `delete_company`, `batch_create_companies`, `batch_update_companies`, `batch_upsert_companies`, `batch_archive_companies`, `merge_companies` |
| `crm.objects.deals.read` | Read deals and deal and ticket pipelines | `list_deals`, `get_deal`, `search_deals`, `list_pipelines`, `batch_read_deals`, `get_pipeline`, `get_pipeline_audit`, `list_pipeline_stages`, `get_pipeline_stage`, `get_pipeline_stage_audit` |
| `crm.objects.deals.write` | Create and modify deals | `create_deal`, `update_deal`, `delete_deal`, `batch_create_deals`, `batch_update_deals`, `batch_upsert_deals`, `batch_archive_deals`, `merge_deals` |
| `crm.objects.tickets.read` | Read tickets | `list_tickets`, `get_ticket`, `search_tickets`, `batch_read_tickets` |
| `crm.objects.tickets.write` | Create, update, and archive tickets | `create_ticket`, `update_ticket`, `delete_ticket`, `batch_create_tickets`, `batch_update_tickets`, `batch_upsert_tickets`, `batch_archive_tickets`, `merge_tickets` |
| `crm.objects.owners.read` | Read owners | `list_owners`, `get_owner` |
| `crm.schemas.contacts.read` | Read CRM property definitions for any object type | `list_object_properties`, `get_property`, `list_property_groups`, `get_property_group`, `batch_read_properties`, `list_property_validations`, `get_property_validation` |
| `conversations.read` | Read Conversations Inbox | `list_conversations`, `get_conversation`, `list_conversation_messages`, `get_conversation_message`, `get_message_original_content`, `list_inboxes`, `get_inbox`, `list_channels`, `get_channel`, `list_channel_accounts`, `get_channel_account`, `get_actor`, `batch_get_actors` |
| `oauth` | Read account and token details | `get_account_details`, `get_token_info`, `get_private_app_api_usage` |
| `e-commerce` | Read and write products and line items | `list_products`, `get_product`, `search_products`, `create_product`, `update_product`, `delete_product`, `list_line_items`, `get_line_item`, `search_line_items`, `create_line_item`, `update_line_item`, `delete_line_item`, `batch_read_products`, `batch_create_products`, `batch_update_products`, `batch_upsert_products`, `batch_archive_products`, `batch_read_line_items`, `batch_create_line_items`, `batch_update_line_items`, `batch_upsert_line_items`, `batch_archive_line_items` |
| `crm.objects.quotes.read` | Read quotes | `list_quotes`, `get_quote`, `search_quotes`, `batch_read_quotes` |
| `crm.objects.quotes.write` | Create and modify quotes | `create_quote`, `update_quote`, `delete_quote`, `batch_create_quotes`, `batch_update_quotes`, `batch_upsert_quotes`, `batch_archive_quotes` |
| `crm.objects.leads.read` | Read leads | `list_leads`, `get_lead`, `search_leads`, `batch_read_leads` |
| `crm.objects.leads.write` | Create and modify leads | `create_lead`, `update_lead`, `delete_lead`, `batch_create_leads`, `batch_update_leads`, `batch_upsert_leads`, `batch_archive_leads` |
| `crm.objects.invoices.read` | Read invoices | `list_invoices`, `get_invoice`, `search_invoices`, `batch_read_invoices` |
| `crm.objects.invoices.write` | Create and modify invoices | `create_invoice`, `update_invoice`, `delete_invoice`, `batch_create_invoices`, `batch_update_invoices`, `batch_upsert_invoices`, `batch_archive_invoices` |
| `crm.objects.orders.read` | Read orders | `list_orders`, `get_order`, `search_orders`, `batch_read_orders` |
| `crm.objects.orders.write` | Create and modify orders | `create_order`, `update_order`, `delete_order`, `batch_create_orders`, `batch_update_orders`, `batch_upsert_orders`, `batch_archive_orders` |
| `crm.objects.carts.read` | Read carts | `list_carts`, `get_cart`, `search_carts`, `batch_read_carts` |
| `crm.objects.carts.write` | Create and modify carts | `create_cart`, `update_cart`, `delete_cart`, `batch_create_carts`, `batch_update_carts`, `batch_upsert_carts`, `batch_archive_carts` |
| `crm.objects.goals.read` | Read goals | `list_goals`, `get_goal`, `search_goals`, `batch_read_goals` |
| `crm.objects.feedback_submissions.read` | Read feedback submissions | `list_feedback_submissions`, `get_feedback_submission`, `search_feedback_submissions`, `batch_read_feedback_submissions` |
| `crm.objects.custom.read` | Read custom object records | `list_custom_records`, `get_custom_record`, `search_custom_records`, `batch_read_custom_records` |
| `crm.objects.custom.write` | Create and modify custom object records | `create_custom_record`, `update_custom_record`, `delete_custom_record`, `batch_create_custom_records`, `batch_update_custom_records`, `batch_upsert_custom_records`, `batch_archive_custom_records` |
| `crm.schemas.contacts.write` | Create and modify CRM properties for any object type | `create_property`, `update_property`, `delete_property`, `create_property_group`, `update_property_group`, `delete_property_group`, `batch_create_properties`, `batch_archive_properties`, `update_property_validation` |
| `crm.schemas.deals.write` | Create and modify deal pipelines and stages | `create_pipeline`, `update_pipeline`, `delete_pipeline`, `create_pipeline_stage`, `update_pipeline_stage`, `delete_pipeline_stage`, `replace_pipeline`, `replace_pipeline_stage` |
| `crm.schemas.custom.read` | Read custom object schemas | `list_schemas`, `get_schema`, `batch_read_schemas` |
| `crm.schemas.custom.write` | Create and modify custom object schemas | `create_schema`, `update_schema`, `delete_schema`, `create_schema_association`, `delete_schema_association` |
| `crm.lists.read` | Read lists | `search_lists`, `get_list`, `get_list_by_name`, `list_list_memberships`, `get_record_list_memberships`, `list_list_folders`, `get_lists_by_ids`, `get_list_id_for_legacy_id`, `batch_get_list_ids_for_legacy_ids`, `batch_read_record_list_memberships`, `list_list_memberships_by_join_order`, `get_list_conversion`, `get_list_size_history` |
| `crm.lists.write` | Create and modify lists | `create_list`, `update_list_name`, `update_list_filters`, `delete_list`, `restore_list`, `add_list_members`, `remove_list_members`, `remove_all_list_members`, `add_list_members_from_list`, `create_list_folder`, `rename_list_folder`, `move_list_folder`, `move_list`, `delete_list_folder`, `update_list_members`, `schedule_list_conversion`, `cancel_list_conversion` |
| `crm.import` | Manage CRM imports | `list_imports`, `get_import`, `cancel_import`, `list_import_errors` |
| `crm.export` | Export CRM records | `start_export`, `get_export_status`, `get_export` |
| `conversations.write` | Reply to and manage Conversations Inbox threads | `update_conversation`, `archive_conversation`, `send_conversation_message`, `assign_conversation`, `unassign_conversation` |
| `settings.users.read` | Read users and roles | `list_users`, `get_user`, `list_roles` |
| `settings.users.write` | Add, change, and remove users | `create_user`, `update_user`, `delete_user` |
| `settings.users.teams.read` | Read teams | `list_teams` |
| `business_units_view.read` | Read business units | `list_business_units` |
| `forms` | Read and manage forms and submissions | `list_forms`, `get_form`, `create_form`, `update_form`, `delete_form`, `list_form_submissions`, `replace_form` |
| `content` | Read and manage marketing emails, blogs, and website pages | `list_marketing_emails`, `get_marketing_email`, `create_marketing_email`, `update_marketing_email`, `clone_marketing_email`, `delete_marketing_email`, `get_marketing_email_draft`, `update_marketing_email_draft`, `reset_marketing_email_draft`, `list_marketing_email_revisions`, `get_marketing_email_revision`, `restore_marketing_email_revision`, `restore_marketing_email_revision_to_draft`, `create_marketing_email_ab_variation`, `get_marketing_email_ab_variation`, `get_marketing_email_statistics`, `get_marketing_email_histogram`, `list_blog_posts`, `get_blog_post`, `create_blog_post`, `update_blog_post`, `delete_blog_post`, `batch_read_blog_posts`, `batch_create_blog_posts`, `batch_update_blog_posts`, `batch_archive_blog_posts`, `attach_blog_post_to_language_group`, `detach_blog_post_from_language_group`, `create_blog_post_language_variation`, `set_blog_post_primary_language`, `update_blog_post_languages`, `get_blog_post_draft`, `update_blog_post_draft`, `publish_blog_post_draft`, `reset_blog_post_draft`, `list_blog_post_revisions`, `get_blog_post_revision`, `restore_blog_post_revision`, `restore_blog_post_revision_to_draft`, `clone_blog_post`, `schedule_blog_post`, `list_blog_authors`, `get_blog_author`, `create_blog_author`, `update_blog_author`, `delete_blog_author`, `batch_read_blog_authors`, `batch_create_blog_authors`, `batch_update_blog_authors`, `batch_archive_blog_authors`, `attach_blog_author_to_language_group`, `detach_blog_author_from_language_group`, `create_blog_author_language_variation`, `set_blog_author_primary_language`, `update_blog_author_languages`, `list_blog_tags`, `get_blog_tag`, `create_blog_tag`, `update_blog_tag`, `delete_blog_tag`, `batch_read_blog_tags`, `batch_create_blog_tags`, `batch_update_blog_tags`, `batch_archive_blog_tags`, `attach_blog_tag_to_language_group`, `detach_blog_tag_from_language_group`, `create_blog_tag_language_variation`, `set_blog_tag_primary_language`, `update_blog_tag_languages`, `list_site_pages`, `get_site_page`, `create_site_page`, `update_site_page`, `delete_site_page`, `batch_read_site_pages`, `batch_create_site_pages`, `batch_update_site_pages`, `batch_archive_site_pages`, `attach_site_page_to_language_group`, `detach_site_page_from_language_group`, `create_site_page_language_variation`, `set_site_page_primary_language`, `update_site_page_languages`, `get_site_page_draft`, `update_site_page_draft`, `publish_site_page_draft`, `reset_site_page_draft`, `list_site_page_revisions`, `get_site_page_revision`, `restore_site_page_revision`, `restore_site_page_revision_to_draft`, `clone_site_page`, `schedule_site_page`, `create_site_page_ab_variation`, `end_site_page_ab_test`, `rerun_site_page_ab_test`, `list_landing_pages`, `get_landing_page`, `create_landing_page`, `update_landing_page`, `delete_landing_page`, `batch_read_landing_pages`, `batch_create_landing_pages`, `batch_update_landing_pages`, `batch_archive_landing_pages`, `attach_landing_page_to_language_group`, `detach_landing_page_from_language_group`, `create_landing_page_language_variation`, `set_landing_page_primary_language`, `update_landing_page_languages`, `get_landing_page_draft`, `update_landing_page_draft`, `publish_landing_page_draft`, `reset_landing_page_draft`, `list_landing_page_revisions`, `get_landing_page_revision`, `restore_landing_page_revision`, `restore_landing_page_revision_to_draft`, `clone_landing_page`, `schedule_landing_page`, `create_landing_page_ab_variation`, `end_landing_page_ab_test`, `rerun_landing_page_ab_test`, `list_landing_page_folders`, `get_landing_page_folder`, `create_landing_page_folder`, `update_landing_page_folder`, `delete_landing_page_folder`, `batch_read_landing_page_folders`, `batch_create_landing_page_folders`, `batch_update_landing_page_folders`, `batch_archive_landing_page_folders`, `list_landing_page_folder_revisions`, `get_landing_page_folder_revision`, `restore_landing_page_folder_revision`, `list_blogs`, `get_blog`, `attach_blog_to_language_group`, `detach_blog_from_language_group`, `create_blog_language_variation`, `set_blog_primary_language`, `update_blog_languages`, `list_blog_revisions`, `get_blog_revision`, `list_url_redirects`, `get_url_redirect`, `create_url_redirect`, `update_url_redirect`, `delete_url_redirect`, `list_content_audit_logs`, `search_site_content`, `get_indexed_content` |
| `transactional-email` | Send transactional emails | `send_transactional_email`, `list_smtp_tokens`, `get_smtp_token`, `create_smtp_token`, `delete_smtp_token`, `reset_smtp_token_password` |
| `marketing.campaigns.read` | Read marketing campaigns | `list_campaigns`, `get_campaign`, `batch_read_campaigns`, `list_campaign_assets`, `get_campaign_budget`, `get_campaign_budget_item`, `get_campaign_spend_item`, `get_campaign_metrics`, `list_campaign_contacts` |
| `marketing.campaigns.write` | Create and modify marketing campaigns | `create_campaign`, `update_campaign`, `delete_campaign`, `batch_create_campaigns`, `batch_update_campaigns`, `batch_archive_campaigns`, `add_campaign_asset`, `remove_campaign_asset`, `create_campaign_budget_item`, `update_campaign_budget_item`, `delete_campaign_budget_item`, `create_campaign_spend_item`, `update_campaign_spend_item`, `delete_campaign_spend_item` |
| `communication_preferences.read` | Read email subscription preferences | `list_subscription_types`, `get_subscription_status` |
| `communication_preferences.write` | Change email subscription preferences | `subscribe_contact`, `unsubscribe_contact` |
| `automation` | Read and manage workflows | `list_workflows`, `get_workflow`, `delete_workflow`, `create_workflow`, `update_workflow`, `batch_read_workflows`, `batch_read_workflow_id_mappings`, `list_workflow_email_campaigns`, `get_workflow_performance` |
| `automation.sequences.read` | Read sequences and enrollments | `list_sequences`, `get_sequence`, `get_sequence_enrollment` |
| `automation.sequences.enrollments.write` | Enroll contacts in sequences | `enroll_in_sequence` |
| `files.read` | Read file manager files | `search_files`, `get_file`, `get_file_signed_url`, `get_file_import_status`, `search_file_folders`, `get_file_folder`, `get_file_by_path`, `get_file_folder_by_path`, `get_file_folder_update_status` |
| `files.write` | Upload and manage file manager files | `import_file_from_url`, `create_file_folder`, `update_file`, `update_file_folder`, `update_file_folder_async` |
| `files.delete` | Delete file manager files | `delete_file`, `delete_file_folder`, `gdpr_delete_file`, `delete_file_folder_by_path` |
| `scheduler.meetings.meeting-link.read` | Read meeting scheduler links | `list_meeting_links` |
| `crm.objects.appointments.read` | Read appointments | `list_appointments`, `get_appointment`, `search_appointments`, `batch_read_appointments` |
| `crm.objects.appointments.write` | Create and modify appointments | `create_appointment`, `update_appointment`, `delete_appointment`, `batch_create_appointments`, `batch_update_appointments`, `batch_upsert_appointments`, `batch_archive_appointments` |
| `crm.objects.courses.read` | Read courses | `list_courses`, `get_course`, `search_courses`, `batch_read_courses` |
| `crm.objects.courses.write` | Create and modify courses | `create_course`, `update_course`, `delete_course`, `batch_create_courses`, `batch_update_courses`, `batch_upsert_courses`, `batch_archive_courses` |
| `crm.objects.listings.read` | Read listings | `list_listings`, `get_listing`, `search_listings`, `batch_read_listings` |
| `crm.objects.listings.write` | Create and modify listings | `create_listing`, `update_listing`, `delete_listing`, `batch_create_listings`, `batch_update_listings`, `batch_upsert_listings`, `batch_archive_listings` |
| `crm.objects.services.read` | Read services | `list_services`, `get_service`, `search_services`, `batch_read_services` |
| `crm.objects.services.write` | Create and modify services | `create_service`, `update_service`, `delete_service`, `batch_create_services`, `batch_update_services`, `batch_upsert_services`, `batch_archive_services` |
| `crm.objects.projects.read` | Read projects | `list_projects`, `get_project`, `search_projects`, `batch_read_projects` |
| `crm.objects.projects.write` | Create and modify projects | `create_project`, `update_project`, `delete_project`, `batch_create_projects`, `batch_update_projects`, `batch_upsert_projects`, `batch_archive_projects` |
| `crm.objects.line_items.read` | Read quote discounts, fees, and taxes | `list_discounts`, `get_discount`, `search_discounts`, `list_fees`, `get_fee`, `search_fees`, `list_taxes`, `get_tax`, `search_taxes`, `batch_read_discounts`, `batch_read_fees`, `batch_read_taxes` |
| `crm.objects.line_items.write` | Create and modify quote discounts, fees, and taxes | `create_discount`, `update_discount`, `delete_discount`, `create_fee`, `update_fee`, `delete_fee`, `create_tax`, `update_tax`, `delete_tax`, `batch_create_discounts`, `batch_update_discounts`, `batch_upsert_discounts`, `batch_archive_discounts`, `batch_create_fees`, `batch_update_fees`, `batch_upsert_fees`, `batch_archive_fees`, `batch_create_taxes`, `batch_update_taxes`, `batch_upsert_taxes`, `batch_archive_taxes` |
| `crm.objects.commercepayments.read` | Read payments | `list_commerce_payments`, `get_commerce_payment`, `search_commerce_payments`, `list_payments`, `get_payment`, `search_payments`, `batch_read_commerce_payments`, `batch_read_payments` |
| `crm.objects.commercepayments.write` | Create and modify commerce payments | `create_commerce_payment`, `update_commerce_payment`, `delete_commerce_payment`, `batch_create_commerce_payments`, `batch_update_commerce_payments`, `batch_upsert_commerce_payments`, `batch_archive_commerce_payments` |
| `crm.objects.subscriptions.read` | Read commerce subscriptions | `list_commerce_subscriptions`, `get_commerce_subscription`, `search_commerce_subscriptions`, `batch_read_commerce_subscriptions` |
| `crm.objects.subscriptions.write` | Change, pause, and cancel commerce subscriptions | `create_commerce_subscription`, `update_commerce_subscription`, `delete_commerce_subscription`, `batch_create_commerce_subscriptions`, `batch_update_commerce_subscriptions`, `batch_upsert_commerce_subscriptions`, `batch_archive_commerce_subscriptions`, `cancel_commerce_subscription`, `pause_commerce_subscription`, `unpause_commerce_subscription` |
| `crm.objects.users.read` | Read CRM user records | `list_crm_users`, `get_crm_user`, `search_crm_users`, `batch_read_crm_users` |
| `crm.objects.users.write` | Modify CRM user records | `create_crm_user`, `update_crm_user`, `delete_crm_user`, `batch_create_crm_users`, `batch_update_crm_users`, `batch_upsert_crm_users`, `batch_archive_crm_users` |
| `crm.objects.partner-clients.read` | Read partner clients | `list_partner_clients`, `get_partner_client`, `search_partner_clients`, `batch_read_partner_clients` |
| `crm.objects.partner-clients.write` | Modify partner clients | `update_partner_client`, `batch_update_partner_clients` |
| `crm.objects.partner-services.read` | Read partner services | `list_partner_services`, `get_partner_service`, `search_partner_services`, `batch_read_partner_services` |
| `crm.objects.partner-services.write` | Modify partner services | `update_partner_service`, `batch_update_partner_services` |
| `crm.dealsplits.read_write` | Read and change deal splits | `batch_read_deal_splits`, `batch_upsert_deal_splits` |
| `tax_rates.read` | Read tax rates | `list_tax_rates`, `get_tax_rate` |
| `marketing-email` | Publish and send marketing emails | `publish_marketing_email`, `unpublish_marketing_email`, `send_marketing_email` |
| `marketing.campaigns.revenue.read` | Read campaign revenue attribution | `get_campaign_revenue` |
| `crm.objects.marketing_events.read` | Read marketing events | `list_marketing_events`, `get_marketing_event`, `search_marketing_events`, `get_marketing_events_by_external_id`, `get_marketing_event_participation`, `list_marketing_event_participations`, `list_contact_event_participations`, `get_external_marketing_event`, `get_external_marketing_event_participation`, `list_external_marketing_event_participations` |
| `crm.objects.marketing_events.write` | Create and manage marketing events | `create_marketing_event`, `update_marketing_event`, `delete_marketing_event`, `cancel_marketing_event`, `complete_marketing_event`, `record_marketing_event_attendance`, `record_marketing_event_attendance_by_email`, `list_marketing_event_lists`, `add_marketing_event_list`, `remove_marketing_event_list`, `upsert_external_marketing_event`, `update_external_marketing_event`, `delete_external_marketing_event`, `batch_upsert_marketing_events`, `batch_update_marketing_events`, `batch_archive_marketing_events`, `batch_delete_external_marketing_events`, `record_external_marketing_event_attendance`, `record_external_marketing_event_attendance_by_email`, `list_external_marketing_event_lists`, `add_external_marketing_event_list`, `remove_external_marketing_event_list` |
| `communication_preferences.read_write` | Read and change subscription preferences | `list_subscription_definitions`, `get_subscription_statuses`, `set_subscription_status`, `get_unsubscribe_all_status`, `unsubscribe_from_all`, `get_subscription_links` |
| `communication_preferences.statuses.batch.read` | Read subscription statuses in bulk | `batch_get_subscription_statuses`, `batch_get_unsubscribe_all_statuses` |
| `communication_preferences.statuses.batch.write` | Change subscription statuses in bulk | `batch_set_subscription_statuses`, `batch_unsubscribe_from_all` |
| `analytics.behavioral_events.send` | Send custom behavioral events | `send_behavioral_event`, `batch_send_behavioral_events` |
| `behavioral_events.event_definitions.read_write` | Manage custom event definitions | `list_event_definitions`, `get_event_definition`, `create_event_definition`, `update_event_definition`, `delete_event_definition`, `create_event_definition_property`, `update_event_definition_property`, `delete_event_definition_property` |
| `settings.currencies.read` | Read currencies and exchange rates | `get_company_currency`, `list_currency_codes`, `list_exchange_rates`, `list_current_exchange_rates`, `get_exchange_rate`, `batch_read_exchange_rates`, `get_central_fx_info`, `list_central_fx_unsupported_currencies` |
| `settings.currencies.write` | Change currencies and exchange rates | `set_company_currency`, `create_exchange_rate`, `update_exchange_rate`, `batch_create_exchange_rates`, `batch_update_exchange_rates`, `set_currency_pair_visibility`, `add_central_fx_currency` |
| `account-info.security.read` | Read audit logs and security activity | `list_audit_logs`, `list_login_activity`, `list_security_activity` |
| `hubdb.tables.read` | Read HubDB tables | `list_hubdb_tables`, `get_hubdb_table` |
| `hubdb.tables.write` | Create and manage HubDB tables | `create_hubdb_table`, `update_hubdb_table`, `delete_hubdb_table`, `clone_hubdb_table`, `reset_hubdb_table_draft`, `delete_hubdb_table_version` |
| `hubdb.tables.publish` | Publish and unpublish HubDB tables | `publish_hubdb_table`, `unpublish_hubdb_table` |
| `hubdb.rows.read` | Read HubDB rows | `list_hubdb_rows`, `get_hubdb_row`, `batch_read_hubdb_rows` |
| `hubdb.rows.write` | Create and manage HubDB rows | `create_hubdb_row`, `update_hubdb_row`, `replace_hubdb_row`, `delete_hubdb_row`, `clone_hubdb_row`, `batch_create_hubdb_rows`, `batch_update_hubdb_rows`, `batch_replace_hubdb_rows`, `batch_clone_hubdb_rows`, `batch_purge_hubdb_rows` |
| `cms.domains.read` | Read connected website domains | `list_domains`, `get_domain` |

## Verify method

**Probe:** `verify()` runs `hubspot.get_account_details` once (`GET https://api.hubapi.com/account-info/v3/details`). It works for both OAuth access tokens and Private App tokens. No other capability is tried.

**Credentials exercised:** the OAuth2 access token or Private App token in `Authorization: Bearer`. Standard `FlowGenericOAuth2` refresh runs before verify (HubSpot access tokens are 6h-lived).

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (app uninstalled by user from the portal).
- 429 → `RATE_LIMITED` (transient; HubSpot returns `X-HubSpot-RateLimit-Secondly-Remaining`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Two credential modes, one wire shape.** OAuth `access_token` and Private App `private_app_token` both go out as `Authorization: Bearer <token>`. Adapter accepts either; backend stores whichever the user supplies.
- **`properties` is free-form by design.** Portal-defined custom properties span string / number / enum / date / datetime / multi-select. The schema cannot encode the union. Operators should bound the read surface with a portal-side property allowlist.
- **`filterGroups` is a broad read surface.** Recursive `{filters: [...]}` can target any property with any operator. Granting `search_contacts` is equivalent to granting full read on every searchable property.
- **`limit` clamped 1-100** in adapter (HubSpot CRM v3 max).
- **`pipeline_id` resolver lives in `capabilities.py` as a builder** but no current capability consumes it. Wired for future `create_deal` / `move_deal_to_stage`.
- **`hubspot_owner_id` not yet resolver-bound.** Would require a `list_owners` capability — see follow-ups.
- **Engagements live under `/crm/v3/objects/{type}` like first-class objects.** Distinct from the legacy `/engagements/v1` API which v3 deprecates.
- **HubSpot rate limits per portal:** 100 req/10s for OAuth apps, with a 250k/day cap. 429s include `X-HubSpot-RateLimit-Daily-Remaining` headers; the shared `HTTPClient` honors `Retry-After`.

- **`send_transactional_email` requires `send_id`.** HubSpot sends at most one email per `sendId` per portal, so retries with the same key do not double-send.
- **`import_file_from_url` only accepts `https://` URLs.** HubSpot fetches the file itself; the connector never carries file bytes.
- **`get_token_info` drops `token` from the response.** Introspection echoes the bearer token back; only metadata (hub, user, scopes, expiry) is returned.
- **SMTP token passwords are never returned.** `create_smtp_token`, `get_smtp_token`, `list_smtp_tokens`, and `reset_smtp_token_password` drop `password` from HubSpot's response. Read the password in HubSpot when an app needs it.
- **`send_marketing_email` requires `send_id`**, like `send_transactional_email`, so a retry with the same key does not send twice. `send_behavioral_event` takes an optional `uuid` for the same reason.
- **`batch_upsert_deal_splits` checks that each deal's split percentages sum to 1.0** before calling HubSpot.
- **Object type IDs.** Appointments (`0-421`), courses (`0-410`), listings (`0-420`), services (`0-162`), and projects (`0-970`) are addressed by object type ID. Commerce subscriptions use `subscriptions`; CRM user records use `users` and are separate from the account users API (`list_users`).
- **CMS content uses the `content` scope.** Blog posts, authors, tags, website pages, landing pages, and landing page folders share one shape: `create_<x>` takes the HubSpot object as-is and `update_<x>` takes `changes`. `publish_<x>_draft` and `schedule_<x>` make content live.
- **HubDB uses the `hubdb` scope and edits drafts.** Row and table writes change the draft; call `publish_hubdb_table` to make them live. `draft: true` on `list_hubdb_tables`, `get_hubdb_table`, `list_hubdb_rows`, `get_hubdb_row`, and `batch_read_hubdb_rows` reads the draft instead of the live table. `list_hubdb_rows` `filters` keys must look like `column` or `column__op` (e.g. `price__gt`). Table CSV/XLSX import and export are not covered (file transfer).
- **Website settings.** URL redirects use `content` and take effect as soon as they are saved; `redirect_style` is 301 or 302. Domains are read-only and need `cms.domains.read`. `search_site_content` searches only published content.
- **File paths.** `get_file_by_path`, `get_file_folder_by_path`, and `delete_file_folder_by_path` split the path on `/`, reject `.` and `..` segments, and URL-encode each segment. A one-segment numeric path is read by HubSpot as a folder ID.
- **Not covered:** timeline events and meeting-link booking (deprecated APIs), Visitor Identification (its only output is a chat-widget token), webhooks, timeline templates, CRM cards, calling and video extensions, custom channels, feature flags and marketing event app settings (developer API key), forecast types and contracts (no documented OAuth scope), file or import uploads and downloads, CMS source code, and HubDB table import and export (multipart or binary), calling transcripts and connection statuses (calling-provider apps only), custom workflow action callbacks (app-defined actions), OAuth v3 token introspection (needs the app's client secret), and network IP ranges (public metadata, no account data). Duplicate routes are skipped: the `/cms/pages/v3/*/cursor` listings, `/url-mappings/v3` and `/cms/url-redirects/v3/url-mappings` (same objects as URL redirects), `/marketing/marketing-events/v3` (same as `list_marketing_events`), and the `events/{externalEventId}/{state}/upsert` attendance calls (older form of the external attendance calls), and the `/crm/objects/v3`, `/crm/associations/v4`, `/settings/users/v3`, and `/crm-object-schemas/v3` aliases of routes already covered. Also not covered: the v3 associations API (superseded by v4), goal target writes (no documented OAuth scope), and the association high-usage report (no specific OAuth scope; it emails a report), and ticket pipeline writes (HubSpot's spec gates them only on sensitive-data ticket scopes; pipeline writes are limited to deals and need `crm.schemas.deals.write`), and the bare `/account-info/v3/api-usage/daily` route (HubSpot's current account-info spec keeps only the private-apps route, covered by `get_private_app_api_usage`).
- **`schedule_list_conversion`** takes `date` (YYYY-MM-DD) for `CONVERSION_DATE` or `offset` plus `time_unit` for `INACTIVITY`. `replace_pipeline` and `replace_form` overwrite the whole object; anything left out is removed.
