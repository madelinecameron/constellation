# Zendesk Connector Spec

**Provider ID:** `zendesk`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowGenericOAuth2` (per-subdomain authorize/token URLs; `subdomain` collected pre-redirect)
**Mission-fit (V/E/M):** V=5 E=5 M=5 (Σ=15) — enterprise-leaning support inbox; distinct audience from Intercom
**Status:** Spec draft — 2026-05-29

## Summary
Read and act on a Zendesk Support workspace: list/search tickets, read comment threads, post public replies or internal notes, change status/priority/assignee, manage users (requesters/agents), look up groups and views, and search the Help Center. Zendesk is the dominant enterprise support platform; the agent triages, drafts, and closes tickets the human agents would otherwise spend hours on.

## Provider config

```go
"zendesk": {
    ID:              "zendesk",
    DisplayName:     "Zendesk Support",
    Description:     "Read and reply to Zendesk tickets; manage users, groups, and Help Center articles",
    Category:        CategoryCommunication,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://{subdomain}.zendesk.com/oauth/authorizations/new",
    TokenURL:        "https://{subdomain}.zendesk.com/oauth/tokens",
    ClientIDEnv:     "ZENDESK_CLIENT_ID",
    ClientSecretEnv: "ZENDESK_CLIENT_SECRET",
    OAuthFields: []FieldSpec{
        {
            Name:        "subdomain",
            Label:       "Subdomain",
            HelpText:    "Your Zendesk subdomain, e.g. acme for acme.zendesk.com (no https:// prefix, no .zendesk.com suffix).",
            FormatRegex: `^[a-z0-9][a-z0-9-]{0,62}$`,
        },
    },
},
```

## Auth setup (operator notes)

Zendesk's OAuth endpoints are per-subdomain (`https://{subdomain}.zendesk.com/oauth/...`). Constellation's `OAuthFields` mechanism collects the user's subdomain in the Connect modal before redirect, then substitutes it into `AuthorizeURL` and `TokenURL`. The same value is stored alongside the encrypted credentials so token refresh can rebuild the substituted URL without re-prompting.

Operator setup (one-time, per Zendesk install):
1. In your Zendesk admin: **Admin Center → Apps and integrations → APIs → Zendesk API → OAuth Clients**.
2. Create a global OAuth client. Set the redirect URI to `https://<constellation-backend>/v1/integrations/zendesk/connect/callback`.
3. Copy the client unique identifier and secret into `ZENDESK_CLIENT_ID` / `ZENDESK_CLIENT_SECRET` on the backend.

User flow:
1. User picks Zendesk in the catalog.
2. The connect modal prompts for `subdomain` (just `acme`, not the full URL).
3. Frontend POSTs `oauth_fields: {subdomain: "acme"}` to `/v1/integrations/zendesk/connect/start`; backend substitutes and redirects to `https://acme.zendesk.com/oauth/authorizations/new?...`.
4. Token exchange at the callback re-substitutes against the saved value.

Caveat: if a user needs to switch to a different Zendesk subdomain they must disconnect and reconnect — the substituted URLs are baked into the persisted credential row at connect time.

## Capabilities

### `zendesk.list_groups`
- **Description:** Resolver feed for agent group IDs.
- **HTTP:** `GET /api/v2/groups.json`
- **Parameter schema:** `{"type": "object", "properties": {"page[size]": {"type": "integer", "maximum": 100, "default": 100}}}`
- **Returns:** `{ groups: [{id, name, description, default}], meta: {has_more, after_cursor} }`

### `zendesk.list_views`
- **Description:** Resolver feed for saved ticket views (queues).
- **HTTP:** `GET /api/v2/views.json`
- **Parameter schema:** `{"type": "object", "properties": {"active": {"type": "boolean", "default": true}}}`
- **Returns:** `{ views: [{id, title, active, position}] }`

### `zendesk.list_agents`
- **Description:** Resolver feed for agent user IDs.
- **HTTP:** `GET /api/v2/users.json?role[]=agent&role[]=admin`
- **Parameter schema:** `{"type": "object", "properties": {"page[size]": {"type": "integer", "maximum": 100, "default": 100}}}`
- **Returns:** `{ users: [{id, name, email, role, active}], meta: {has_more, after_cursor} }`

### `zendesk.list_tickets`
- **Description:** List tickets. Newest first; supports view scoping.
- **HTTP:** `GET /api/v2/tickets.json` (or `/api/v2/views/{view_id}/tickets.json`)
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "view_id": {
        "type": "string",
        "description": "Restrict to a saved view's tickets",
        "x-enum-from": "zendesk.list_views",
        "x-enum-value-path": "$.views[*].id",
        "x-enum-label-path": "$.views[*].title"
      },
      "sort_by": {"type": "string", "enum": ["created_at", "updated_at", "priority", "status"], "default": "updated_at"},
      "sort_order": {"type": "string", "enum": ["asc", "desc"], "default": "desc"},
      "page[size]": {"type": "integer", "maximum": 100, "default": 50},
      "page[after]": {"type": "string"}
    }
  }
  ```
- **Returns:** `{ tickets: [{id, subject, status, priority, requester_id, assignee_id, group_id, tags, created_at, updated_at}], meta: {has_more, after_cursor} }`

### `zendesk.search_tickets`
- **Description:** Server-side search using Zendesk Search syntax (e.g. `status<solved type:ticket tags:urgent`).
- **HTTP:** `GET /api/v2/search.json?query=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "query": {"type": "string", "description": "Zendesk search syntax; type:ticket is auto-appended if missing"},
      "sort_by": {"type": "string", "enum": ["created_at", "updated_at", "priority", "status", "ticket_type", "relevance"], "default": "relevance"},
      "sort_order": {"type": "string", "enum": ["asc", "desc"], "default": "desc"},
      "per_page": {"type": "integer", "maximum": 100, "default": 50}
    },
    "required": ["query"]
  }
  ```
- **Returns:** `{ results: [...], count, next_page }`

### `zendesk.get_ticket`
- **Description:** Fetch one ticket and its sideloaded users/groups.
- **HTTP:** `GET /api/v2/tickets/{id}.json?include=users,groups`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "ticket_id": {
        "type": "string",
        "x-enum-from": "zendesk.list_tickets",
        "x-enum-value-path": "$.tickets[*].id",
        "x-enum-label-path": "$.tickets[*].subject",
        "x-enum-has-more-path": "$.meta.has_more"
      }
    },
    "required": ["ticket_id"]
  }
  ```
- **Returns:** `{ ticket: {...}, users, groups }`

### `zendesk.list_ticket_comments`
- **Description:** Read the comment thread of a ticket (public + internal notes).
- **HTTP:** `GET /api/v2/tickets/{id}/comments.json`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "ticket_id": {
        "type": "string",
        "x-enum-from": "zendesk.list_tickets",
        "x-enum-value-path": "$.tickets[*].id",
        "x-enum-label-path": "$.tickets[*].subject"
      },
      "include_inline_images": {"type": "boolean", "default": false},
      "sort_order": {"type": "string", "enum": ["asc", "desc"], "default": "asc"}
    },
    "required": ["ticket_id"]
  }
  ```
- **Returns:** `{ comments: [{id, type, body, html_body, public, author_id, attachments, created_at}] }`

### `zendesk.reply_ticket`
- **Description:** Add a public reply or internal note to a ticket. This is the primary write capability.
- **HTTP:** `PUT /api/v2/tickets/{id}.json` with `{ticket: {comment: {body, public}}}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "ticket_id": {
        "type": "string",
        "x-enum-from": "zendesk.list_tickets",
        "x-enum-value-path": "$.tickets[*].id",
        "x-enum-label-path": "$.tickets[*].subject"
      },
      "body": {"type": "string", "description": "Plaintext body. Use html_body for HTML."},
      "html_body": {"type": "string"},
      "public": {"type": "boolean", "default": true, "description": "false = internal note visible only to agents"},
      "author_id": {
        "type": "string",
        "x-enum-from": "zendesk.list_agents",
        "x-enum-value-path": "$.users[*].id",
        "x-enum-label-path": "$.users[*].name"
      },
      "uploads": {"type": "array", "items": {"type": "string"}, "maxItems": 50, "description": "Tokens from upload_attachment"}
    },
    "required": ["ticket_id"]
  }
  ```
- **Returns:** `{ ticket: {...}, audit: {events: [...]} }`

### `zendesk.update_ticket`
- **Description:** Change ticket fields: status, priority, type, tags, assignee, group, custom fields.
- **HTTP:** `PUT /api/v2/tickets/{id}.json`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "ticket_id": {
        "type": "string",
        "x-enum-from": "zendesk.list_tickets",
        "x-enum-value-path": "$.tickets[*].id",
        "x-enum-label-path": "$.tickets[*].subject"
      },
      "status": {"type": "string", "enum": ["new", "open", "pending", "hold", "solved", "closed"]},
      "priority": {"type": "string", "enum": ["urgent", "high", "normal", "low"]},
      "type": {"type": "string", "enum": ["problem", "incident", "question", "task"]},
      "subject": {"type": "string"},
      "assignee_id": {
        "type": "string",
        "x-enum-from": "zendesk.list_agents",
        "x-enum-value-path": "$.users[*].id",
        "x-enum-label-path": "$.users[*].name"
      },
      "group_id": {
        "type": "string",
        "x-enum-from": "zendesk.list_groups",
        "x-enum-value-path": "$.groups[*].id",
        "x-enum-label-path": "$.groups[*].name"
      },
      "tags": {"type": "array", "items": {"type": "string"}, "description": "Replaces tag set; use add_tags/remove_tags for delta"},
      "additional_tags": {"type": "array", "items": {"type": "string"}},
      "remove_tags": {"type": "array", "items": {"type": "string"}},
      "custom_fields": {"type": "array", "items": {"type": "object", "properties": {"id": {"type": "integer"}, "value": {}}}}
    },
    "required": ["ticket_id"]
  }
  ```
- **Returns:** `{ ticket: {...} }`

### `zendesk.create_ticket`
- **Description:** Open a new ticket on behalf of a requester (proactive support).
- **HTTP:** `POST /api/v2/tickets.json`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "subject": {"type": "string"},
      "comment": {"type": "object", "properties": {"body": {"type": "string"}, "html_body": {"type": "string"}, "public": {"type": "boolean", "default": true}, "uploads": {"type": "array", "items": {"type": "string"}}}, "required": ["body"]},
      "requester_id": {
        "type": "string",
        "x-enum-from": "zendesk.search_users",
        "x-enum-value-path": "$.users[*].id",
        "x-enum-label-path": "$.users[*].email"
      },
      "requester": {"type": "object", "properties": {"name": {"type": "string"}, "email": {"type": "string", "format": "email"}}, "description": "Alternative to requester_id when contact doesn't exist yet"},
      "assignee_id": {
        "type": "string",
        "x-enum-from": "zendesk.list_agents",
        "x-enum-value-path": "$.users[*].id",
        "x-enum-label-path": "$.users[*].name"
      },
      "group_id": {
        "type": "string",
        "x-enum-from": "zendesk.list_groups",
        "x-enum-value-path": "$.groups[*].id",
        "x-enum-label-path": "$.groups[*].name"
      },
      "priority": {"type": "string", "enum": ["urgent", "high", "normal", "low"], "default": "normal"},
      "type": {"type": "string", "enum": ["problem", "incident", "question", "task"]},
      "tags": {"type": "array", "items": {"type": "string"}}
    },
    "required": ["subject", "comment"]
  }
  ```
- **Returns:** `{ ticket: {id, ...} }`

### `zendesk.search_users`
- **Description:** Search users by email, name, external ID, or attribute.
- **HTTP:** `GET /api/v2/users/search.json?query=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "query": {"type": "string", "description": "Zendesk user search syntax, e.g. 'email:foo@bar.com' or just a name"},
      "external_id": {"type": "string", "description": "Alternative: exact external_id lookup"},
      "per_page": {"type": "integer", "maximum": 100, "default": 50}
    }
  }
  ```
- **Returns:** `{ users: [{id, name, email, role, external_id, organization_id, tags, created_at}], count }`

### `zendesk.get_user`
- **Description:** Fetch one user.
- **HTTP:** `GET /api/v2/users/{id}.json`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "user_id": {
        "type": "string",
        "x-enum-from": "zendesk.search_users",
        "x-enum-value-path": "$.users[*].id",
        "x-enum-label-path": "$.users[*].email"
      }
    },
    "required": ["user_id"]
  }
  ```
- **Returns:** `{ user: {id, name, email, role, organization_id, user_fields, tags} }`

### `zendesk.update_user`
- **Description:** Update a user's name, email, role, organization, custom fields, or tags.
- **HTTP:** `PUT /api/v2/users/{id}.json`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "user_id": {
        "type": "string",
        "x-enum-from": "zendesk.search_users",
        "x-enum-value-path": "$.users[*].id",
        "x-enum-label-path": "$.users[*].email"
      },
      "name": {"type": "string"},
      "email": {"type": "string", "format": "email"},
      "phone": {"type": "string"},
      "external_id": {"type": "string"},
      "organization_id": {"type": "string"},
      "tags": {"type": "array", "items": {"type": "string"}},
      "user_fields": {"type": "object", "additionalProperties": true}
    },
    "required": ["user_id"]
  }
  ```
- **Returns:** `{ user: {...} }`

### `zendesk.create_user`
- **Description:** Create a new end user (requester).
- **HTTP:** `POST /api/v2/users.json`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "name": {"type": "string"},
      "email": {"type": "string", "format": "email"},
      "phone": {"type": "string"},
      "external_id": {"type": "string"},
      "role": {"type": "string", "enum": ["end-user", "agent", "admin"], "default": "end-user"},
      "tags": {"type": "array", "items": {"type": "string"}},
      "verified": {"type": "boolean", "default": false}
    },
    "required": ["name", "email"]
  }
  ```
- **Returns:** `{ user: {id, ...} }`

### `zendesk.search_help_center`
- **Description:** Search Help Center articles by keyword (operator's KB).
- **HTTP:** `GET /api/v2/help_center/articles/search.json?query=...`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "query": {"type": "string"},
      "locale": {"type": "string", "description": "e.g. en-us; defaults to KB default"},
      "per_page": {"type": "integer", "maximum": 100, "default": 25}
    },
    "required": ["query"]
  }
  ```
- **Returns:** `{ results: [{id, title, html_url, snippet, section_id, locale, label_names}], count }`

### `zendesk.list_view_tickets`
- **Description:** Execute a saved view (predefined queue) and read its current ticket list.
- **HTTP:** `GET /api/v2/views/{view_id}/tickets.json`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "view_id": {
        "type": "string",
        "x-enum-from": "zendesk.list_views",
        "x-enum-value-path": "$.views[*].id",
        "x-enum-label-path": "$.views[*].title"
      },
      "page[size]": {"type": "integer", "maximum": 100, "default": 50},
      "page[after]": {"type": "string"}
    },
    "required": ["view_id"]
  }
  ```
- **Returns:** `{ tickets: [...], meta: {has_more, after_cursor} }`

### `zendesk.list_ticket_fields`
- **Description:** Resolver feed for custom ticket-field IDs (so agents can populate `custom_fields` by name → id).
- **HTTP:** `GET /api/v2/ticket_fields.json`
- **Parameter schema:** `{"type": "object", "properties": {"locale": {"type": "string"}}}`
- **Returns:** `{ ticket_fields: [{id, type, title, description, required, custom_field_options}] }`

### `zendesk.list_organizations`
- **Description:** List organizations (Zendesk's company-equivalent grouping of end users).
- **HTTP:** `GET /api/v2/organizations.json`
- **Parameter schema:** `{"type": "object", "properties": {"page[size]": {"type": "integer", "maximum": 100, "default": 100}, "page[after]": {"type": "string"}}}`
- **Returns:** `{ organizations: [{id, name, domain_names, tags, organization_fields}], meta: {has_more, after_cursor} }`

### `zendesk.get_organization`
- **HTTP:** `GET /api/v2/organizations/{id}.json`
- **Parameter schema:** `{organization_id*}`
- **Returns:** `{ organization: {...} }`

### `zendesk.list_organization_tickets`
- **HTTP:** `GET /api/v2/organizations/{id}/tickets.json`
- **Parameter schema:** `{organization_id*, page[size], page[after]}`
- **Returns:** `{ tickets: [...], meta }`

### `zendesk.add_ticket_tags`
- **Description:** Append tags to a ticket without replacing the existing set.
- **HTTP:** `PUT /api/v2/tickets/{id}/tags.json`
- **Parameter schema:** `{ticket_id*, tags*: array<string>}`
- **Returns:** `{ tags: [...] }`

### `zendesk.remove_ticket_tags`
- **Description:** Remove specific tags from a ticket.
- **HTTP:** `DELETE /api/v2/tickets/{id}/tags.json`
- **Parameter schema:** `{ticket_id*, tags*: array<string>}`
- **Returns:** `{ tags: [...] }`

### `zendesk.list_macros`
- **Description:** List saved canned-response macros available to the connected agent.
- **HTTP:** `GET /api/v2/macros.json`
- **Parameter schema:** `{"type": "object", "properties": {"access": {"type": "string", "enum": ["personal", "shared"]}, "active": {"type": "boolean"}, "category": {"type": "string"}, "group_id": {"type": "string"}, "page[size]": {"type": "integer", "maximum": 100, "default": 100}, "page[after]": {"type": "string"}}}`
- **Returns:** `{ macros: [{id, title, description, actions, active, restriction}], meta }`

### `zendesk.apply_macro`
- **Description:** Apply a macro to a ticket — Zendesk previews the resulting ticket without saving; pair with `update_ticket` to persist.
- **HTTP:** `GET /api/v2/tickets/{id}/macros/{macro_id}/apply.json`
- **Parameter schema:** `{ticket_id*, macro_id*}` — `macro_id` resolver-binds to `zendesk.list_macros`.
- **Returns:** `{ result: {ticket: {...preview...}} }`

### `zendesk.list_satisfaction_ratings`
- **HTTP:** `GET /api/v2/satisfaction_ratings.json`
- **Parameter schema:** `{score: enum[offered, unoffered, received, received_with_comment, received_without_comment, good, good_with_comment, good_without_comment, bad, bad_with_comment, bad_without_comment], start_time, end_time, page[size], page[after]}`
- **Returns:** `{ satisfaction_ratings: [{id, ticket_id, score, comment, requester_id, assignee_id, created_at}], meta }`

### `zendesk.get_me`
- **Description:** Identity of the connected agent.
- **HTTP:** `GET /api/v2/users/me.json`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Returns:** `{ user: {id, name, email, role, subdomain} }`

## Extended capabilities

All paths are under `https://{subdomain}.zendesk.com`. Capabilities marked
destructive change or remove data; those with `confirm` refuse to run unless
`confirm` is exactly `true`. Bulk calls return a `job_status`; poll it with
`zendesk.get_job_status`.

### Tickets

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `zendesk.delete_ticket` | `DELETE /api/v2/tickets/{id}.json` | yes, `confirm` | `{deleted, ticket_id}` |
| `zendesk.delete_many_tickets` | `DELETE /api/v2/tickets/destroy_many.json?ids=` | yes, `confirm` | `{job_status}` |
| `zendesk.show_many_tickets` | `GET /api/v2/tickets/show_many.json?ids=` | no | `{tickets}` |
| `zendesk.count_tickets` | `GET /api/v2/tickets/count.json` | no | `{count: {value, refreshed_at}}` |
| `zendesk.update_many_tickets` | `PUT /api/v2/tickets/update_many.json?ids=` | yes | `{job_status}` |
| `zendesk.merge_tickets` | `POST /api/v2/tickets/{id}/merge.json` | yes, `confirm` | `{job_status}` |
| `zendesk.mark_ticket_spam` | `PUT /api/v2/tickets/{id}/mark_as_spam.json` | yes | `{marked_as_spam, ticket_id}` |
| `zendesk.list_ticket_collaborators` | `GET /api/v2/tickets/{id}/collaborators.json` | no | `{users}` |
| `zendesk.list_ticket_followers` | `GET /api/v2/tickets/{id}/followers.json` | no | `{users}` |
| `zendesk.list_ticket_email_ccs` | `GET /api/v2/tickets/{id}/email_ccs.json` | no | `{users}` |
| `zendesk.list_ticket_incidents` | `GET /api/v2/tickets/{id}/incidents.json` | no | `{tickets, meta}` |
| `zendesk.list_problem_tickets` | `GET /api/v2/problems.json` | no | `{tickets, meta}` |
| `zendesk.get_ticket_related` | `GET /api/v2/tickets/{id}/related.json` | no | `{ticket_related}` |
| `zendesk.list_user_tickets` | `GET /api/v2/users/{id}/tickets/{requested,ccd,followed,assigned}.json` | no | `{tickets, meta}` |
| `zendesk.list_ticket_audits` | `GET /api/v2/tickets/{id}/audits.json` | no | `{audits, meta}` |
| `zendesk.get_ticket_audit` | `GET /api/v2/tickets/{id}/audits/{audit_id}.json` | no | `{audit}` |
| `zendesk.get_ticket_metrics` | `GET /api/v2/tickets/{id}/metrics.json` | no | `{ticket_metric}` |
| `zendesk.list_ticket_metrics` | `GET /api/v2/ticket_metrics.json` | no | `{ticket_metrics, meta}` |
| `zendesk.redact_comment_string` | `PUT /api/v2/tickets/{id}/comments/{comment_id}/redact.json` | yes, `confirm` | `{comment}` |
| `zendesk.make_comment_private` | `PUT /api/v2/tickets/{id}/comments/{comment_id}/make_private.json` | yes | `{made_private, comment_id}` |
| `zendesk.list_deleted_tickets` | `GET /api/v2/deleted_tickets.json` | no | `{deleted_tickets, meta}` |
| `zendesk.restore_deleted_ticket` | `PUT /api/v2/deleted_tickets/{id}/restore.json` | yes | `{restored, ticket_id}` |
| `zendesk.permanently_delete_ticket` | `DELETE /api/v2/deleted_tickets/{id}.json` | yes, `confirm` | `{job_status}` |
| `zendesk.list_suspended_tickets` | `GET /api/v2/suspended_tickets.json` | no | `{suspended_tickets, meta}` |
| `zendesk.get_suspended_ticket` | `GET /api/v2/suspended_tickets/{id}.json` | no | `{suspended_ticket}` |
| `zendesk.recover_suspended_ticket` | `PUT /api/v2/suspended_tickets/{id}/recover.json` | yes | `{ticket}` |
| `zendesk.delete_suspended_ticket` | `DELETE /api/v2/suspended_tickets/{id}.json` | yes, `confirm` | `{deleted, suspended_ticket_id}` |
| `zendesk.list_job_statuses` | `GET /api/v2/job_statuses.json` | no | `{job_statuses, meta}` |
| `zendesk.get_job_status` | `GET /api/v2/job_statuses/{id}.json` | no | `{job_status}` |

### Ticket fields, forms and custom statuses

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `zendesk.get_ticket_field` | `GET /api/v2/ticket_fields/{id}.json` | no | `{ticket_field}` |
| `zendesk.create_ticket_field` | `POST /api/v2/ticket_fields.json` | yes | `{ticket_field}` |
| `zendesk.update_ticket_field` | `PUT /api/v2/ticket_fields/{id}.json` | yes | `{ticket_field}` |
| `zendesk.delete_ticket_field` | `DELETE /api/v2/ticket_fields/{id}.json` | yes, `confirm` | `{deleted, ticket_field_id}` |
| `zendesk.reorder_ticket_fields` | `PUT /api/v2/ticket_fields/reorder.json` | yes | `{reordered, ticket_field_ids}` |
| `zendesk.list_ticket_forms` | `GET /api/v2/ticket_forms.json` | no | `{ticket_forms}` |
| `zendesk.get_ticket_form` | `GET /api/v2/ticket_forms/{id}.json` | no | `{ticket_form}` |
| `zendesk.create_ticket_form` | `POST /api/v2/ticket_forms.json` | yes | `{ticket_form}` |
| `zendesk.update_ticket_form` | `PUT /api/v2/ticket_forms/{id}.json` | yes | `{ticket_form}` |
| `zendesk.delete_ticket_form` | `DELETE /api/v2/ticket_forms/{id}.json` | yes, `confirm` | `{deleted, ticket_form_id}` |
| `zendesk.list_custom_statuses` | `GET /api/v2/custom_statuses.json` | no | `{custom_statuses}` |
| `zendesk.get_custom_status` | `GET /api/v2/custom_statuses/{id}.json` | no | `{custom_status}` |
| `zendesk.create_custom_status` | `POST /api/v2/custom_statuses.json` | yes | `{custom_status}` |
| `zendesk.update_custom_status` | `PUT /api/v2/custom_statuses/{id}.json` | yes | `{custom_status}` |

### Users

`zendesk.update_user` also accepts `details` and `notes`. Role and suspension
changes go through the destructive `zendesk.update_many_users`.

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `zendesk.list_users` | `GET /api/v2/users.json` | no | `{users, meta}` |
| `zendesk.count_users` | `GET /api/v2/users/count.json` | no | `{count}` |
| `zendesk.show_many_users` | `GET /api/v2/users/show_many.json?ids=` | no | `{users}` |
| `zendesk.autocomplete_users` | `GET /api/v2/users/autocomplete.json?name=` | no | `{users}` |
| `zendesk.get_user_related` | `GET /api/v2/users/{id}/related.json` | no | `{user_related}` |
| `zendesk.merge_users` | `PUT /api/v2/users/{id}/merge.json` | yes, `confirm` | `{user}` |
| `zendesk.delete_user` | `DELETE /api/v2/users/{id}.json` | yes, `confirm` | `{deleted, user_id}` |
| `zendesk.list_deleted_users` | `GET /api/v2/deleted_users.json` | no | `{deleted_users, meta}` |
| `zendesk.permanently_delete_user` | `DELETE /api/v2/deleted_users/{id}.json` | yes, `confirm` | `{deleted, user_id}` |
| `zendesk.list_user_identities` | `GET /api/v2/users/{id}/identities.json` | no | `{identities, meta}` |
| `zendesk.get_user_identity` | `GET /api/v2/users/{id}/identities/{identity_id}.json` | no | `{identity}` |
| `zendesk.create_user_identity` | `POST /api/v2/users/{id}/identities.json` | yes | `{identity}` |
| `zendesk.update_user_identity` | `PUT /api/v2/users/{id}/identities/{identity_id}.json` | yes | `{identity}` |
| `zendesk.make_user_identity_primary` | `PUT /api/v2/users/{id}/identities/{identity_id}/make_primary.json` | yes | `{identities}` |
| `zendesk.verify_user_identity` | `PUT /api/v2/users/{id}/identities/{identity_id}/verify.json` | yes | `{identity}` |
| `zendesk.request_user_verification` | `PUT /api/v2/users/{id}/identities/{identity_id}/request_verification.json` | yes | `{verification_requested, identity_id}` |
| `zendesk.delete_user_identity` | `DELETE /api/v2/users/{id}/identities/{identity_id}.json` | yes, `confirm` | `{deleted, identity_id}` |
| `zendesk.list_user_fields` | `GET /api/v2/user_fields.json` | no | `{user_fields, meta}` |
| `zendesk.get_user_field` | `GET /api/v2/user_fields/{id}.json` | no | `{user_field}` |
| `zendesk.create_user_field` | `POST /api/v2/user_fields.json` | yes | `{user_field}` |
| `zendesk.update_user_field` | `PUT /api/v2/user_fields/{id}.json` | yes | `{user_field}` |
| `zendesk.delete_user_field` | `DELETE /api/v2/user_fields/{id}.json` | yes, `confirm` | `{deleted, user_field_id}` |
| `zendesk.reorder_user_fields` | `PUT /api/v2/user_fields/reorder.json` | yes | `{reordered, user_field_ids}` |

### Organizations

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `zendesk.create_organization` | `POST /api/v2/organizations.json` | yes | `{organization}` |
| `zendesk.update_organization` | `PUT /api/v2/organizations/{id}.json` | yes | `{organization}` |
| `zendesk.delete_organization` | `DELETE /api/v2/organizations/{id}.json` | yes, `confirm` | `{deleted, organization_id}` |
| `zendesk.search_organizations` | `GET /api/v2/organizations/search.json` | no | `{organizations}` |
| `zendesk.autocomplete_organizations` | `GET /api/v2/organizations/autocomplete.json?name=` | no | `{organizations}` |
| `zendesk.list_organization_users` | `GET /api/v2/organizations/{id}/users.json` | no | `{users, meta}` |
| `zendesk.get_organization_related` | `GET /api/v2/organizations/{id}/related.json` | no | `{organization_related}` |
| `zendesk.list_organization_memberships` | `GET /api/v2/[users/{id}/ or organizations/{id}/]organization_memberships.json` | no | `{organization_memberships, meta}` |
| `zendesk.get_organization_membership` | `GET /api/v2/organization_memberships/{id}.json` | no | `{organization_membership}` |
| `zendesk.create_organization_membership` | `POST /api/v2/organization_memberships.json` | yes | `{organization_membership}` |
| `zendesk.delete_organization_membership` | `DELETE /api/v2/organization_memberships/{id}.json` | yes, `confirm` | `{deleted, organization_membership_id}` |
| `zendesk.set_default_organization` | `PUT /api/v2/users/{id}/organization_memberships/{membership_id}/make_default.json` | yes | `{organization_memberships}` |
| `zendesk.list_organization_fields` | `GET /api/v2/organization_fields.json` | no | `{organization_fields, meta}` |
| `zendesk.get_organization_field` | `GET /api/v2/organization_fields/{id}.json` | no | `{organization_field}` |
| `zendesk.create_organization_field` | `POST /api/v2/organization_fields.json` | yes | `{organization_field}` |
| `zendesk.update_organization_field` | `PUT /api/v2/organization_fields/{id}.json` | yes | `{organization_field}` |
| `zendesk.delete_organization_field` | `DELETE /api/v2/organization_fields/{id}.json` | yes, `confirm` | `{deleted, organization_field_id}` |
| `zendesk.reorder_organization_fields` | `PUT /api/v2/organization_fields/reorder.json` | yes | `{reordered, organization_field_ids}` |
| `zendesk.merge_organization` | `POST /api/v2/organizations/{id}/merge.json` | yes, `confirm` | `{organization_merge}` |
| `zendesk.list_organization_merges` | `GET /api/v2/organizations/{id}/merges.json` | no | `{organization_merges, meta}` |
| `zendesk.get_organization_merge` | `GET /api/v2/organization_merges/{id}.json` | no | `{organization_merge}` |

Organization field options have no endpoints of their own. Change them with
`zendesk.update_organization_field`: its `custom_field_options` list replaces
every option, so any option left out is removed.

### Groups

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `zendesk.get_group` | `GET /api/v2/groups/{id}.json` | no | `{group}` |
| `zendesk.list_assignable_groups` | `GET /api/v2/groups/assignable.json` | no | `{groups, meta}` |
| `zendesk.create_group` | `POST /api/v2/groups.json` | yes | `{group}` |
| `zendesk.update_group` | `PUT /api/v2/groups/{id}.json` | yes | `{group}` |
| `zendesk.delete_group` | `DELETE /api/v2/groups/{id}.json` | yes, `confirm` | `{deleted, group_id}` |
| `zendesk.list_group_memberships` | `GET /api/v2/[users/{id}/]group_memberships.json` or `/api/v2/groups/{id}/memberships.json` | no | `{group_memberships, meta}` |
| `zendesk.get_group_membership` | `GET /api/v2/group_memberships/{id}.json` | no | `{group_membership}` |
| `zendesk.create_group_membership` | `POST /api/v2/group_memberships.json` | yes | `{group_membership}` |
| `zendesk.delete_group_membership` | `DELETE /api/v2/group_memberships/{id}.json` | yes, `confirm` | `{deleted, group_membership_id}` |
| `zendesk.set_default_group` | `PUT /api/v2/users/{id}/group_memberships/{membership_id}/make_default.json` | yes | `{group_memberships}` |

### Business rules

Conditions use Zendesk's `{all: [...], any: [...]}` shape with `{field, operator, value}`
entries; actions are `{field, value}` entries. Updates send only the fields you pass, but
an array you pass (conditions, actions) replaces the stored one.

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `zendesk.list_triggers` | `GET /api/v2/triggers.json` | no | `{triggers, meta}` |
| `zendesk.search_triggers` | `GET /api/v2/triggers/search.json?query=` | no | `{triggers, count, next_page}` |
| `zendesk.get_trigger` | `GET /api/v2/triggers/{id}.json` | no | `{trigger}` |
| `zendesk.create_trigger` | `POST /api/v2/triggers.json` | yes | `{trigger}` |
| `zendesk.update_trigger` | `PUT /api/v2/triggers/{id}.json` | yes | `{trigger}` |
| `zendesk.delete_trigger` | `DELETE /api/v2/triggers/{id}.json` | yes, `confirm` | `{deleted, trigger_id}` |
| `zendesk.list_trigger_categories` | `GET /api/v2/trigger_categories.json` | no | `{trigger_categories, meta}` |
| `zendesk.get_trigger_category` | `GET /api/v2/trigger_categories/{id}.json` | no | `{trigger_category}` |
| `zendesk.create_trigger_category` | `POST /api/v2/trigger_categories.json` | yes | `{trigger_category}` |
| `zendesk.update_trigger_category` | `PATCH /api/v2/trigger_categories/{id}.json` | yes | `{trigger_category}` |
| `zendesk.delete_trigger_category` | `DELETE /api/v2/trigger_categories/{id}.json` | yes, `confirm` | `{deleted, trigger_category_id}` |
| `zendesk.list_automations` | `GET /api/v2/automations.json` | no | `{automations, meta}` |
| `zendesk.search_automations` | `GET /api/v2/automations/search.json?query=` | no | `{automations, count, next_page}` |
| `zendesk.get_automation` | `GET /api/v2/automations/{id}.json` | no | `{automation}` |
| `zendesk.create_automation` | `POST /api/v2/automations.json` | yes | `{automation}` |
| `zendesk.update_automation` | `PUT /api/v2/automations/{id}.json` | yes | `{automation}` |
| `zendesk.delete_automation` | `DELETE /api/v2/automations/{id}.json` | yes, `confirm` | `{deleted, automation_id}` |
| `zendesk.search_macros` | `GET /api/v2/macros/search.json?query=` | no | `{macros, count, next_page}` |
| `zendesk.get_macro` | `GET /api/v2/macros/{id}.json` | no | `{macro}` |
| `zendesk.create_macro` | `POST /api/v2/macros.json` | yes | `{macro}` |
| `zendesk.update_macro` | `PUT /api/v2/macros/{id}.json` | yes | `{macro}` |
| `zendesk.delete_macro` | `DELETE /api/v2/macros/{id}.json` | yes, `confirm` | `{deleted, macro_id}` |
| `zendesk.search_views` | `GET /api/v2/views/search.json?query=` | no | `{views, count, next_page}` |
| `zendesk.get_view` | `GET /api/v2/views/{id}.json` | no | `{view}` |
| `zendesk.create_view` | `POST /api/v2/views.json` | yes | `{view}` |
| `zendesk.update_view` | `PUT /api/v2/views/{id}.json` | yes | `{view}` |
| `zendesk.delete_view` | `DELETE /api/v2/views/{id}.json` | yes, `confirm` | `{deleted, view_id}` |
| `zendesk.count_view_tickets` | `GET /api/v2/views/{id}/count.json` | no | `{view_count}` |
| `zendesk.list_sla_policies` | `GET /api/v2/slas/policies.json` | no | `{sla_policies}` |
| `zendesk.get_sla_policy` | `GET /api/v2/slas/policies/{id}.json` | no | `{sla_policy}` |
| `zendesk.create_sla_policy` | `POST /api/v2/slas/policies.json` | yes | `{sla_policy}` |
| `zendesk.update_sla_policy` | `PUT /api/v2/slas/policies/{id}.json` | yes | `{sla_policy}` |
| `zendesk.delete_sla_policy` | `DELETE /api/v2/slas/policies/{id}.json` | yes, `confirm` | `{deleted, sla_policy_id}` |

### Tags, search, satisfaction and incremental exports

Incremental exports need an admin token. Cursor exports (`incremental_tickets`,
`incremental_users`) take `start_time` on the first call and `cursor` (the
returned `after_cursor`) afterwards until `end_of_stream` is true. Time-based
exports continue with the returned `end_time` as the next `start_time`.

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `zendesk.list_tags` | `GET /api/v2/tags.json` | no | `{tags: [{name, count}], meta}` |
| `zendesk.autocomplete_tags` | `GET /api/v2/autocomplete/tags.json?name=` | no | `{tags}` |
| `zendesk.list_ticket_tags` | `GET /api/v2/tickets/{id}/tags.json` | no | `{tags}` |
| `zendesk.set_ticket_tags` | `POST /api/v2/tickets/{id}/tags.json` | yes | `{tags}` |
| `zendesk.search_all` | `GET /api/v2/search.json` | no | `{results, count, next_page}` |
| `zendesk.count_search_results` | `GET /api/v2/search/count.json` | no | `{count}` |
| `zendesk.export_search_results` | `GET /api/v2/search/export.json?filter[type]=` | no | `{results, meta}` |
| `zendesk.get_satisfaction_rating` | `GET /api/v2/satisfaction_ratings/{id}.json` | no | `{satisfaction_rating}` |
| `zendesk.list_satisfaction_reasons` | `GET /api/v2/satisfaction_reasons.json` | no | `{reasons}` |
| `zendesk.incremental_tickets` | `GET /api/v2/incremental/tickets/cursor.json` | no | `{tickets, after_cursor, end_of_stream}` |
| `zendesk.incremental_users` | `GET /api/v2/incremental/users/cursor.json` | no | `{users, after_cursor, end_of_stream}` |
| `zendesk.incremental_organizations` | `GET /api/v2/incremental/organizations.json` | no | `{organizations, end_time, end_of_stream}` |
| `zendesk.incremental_ticket_events` | `GET /api/v2/incremental/ticket_events.json` | no | `{ticket_events, end_time, end_of_stream}` |
| `zendesk.incremental_ticket_metric_events` | `GET /api/v2/incremental/ticket_metric_events.json` | no | `{ticket_metric_events, end_time, end_of_stream}` |

### Help Center

Read paths take an optional `locale` (validated against `^[a-z]{2,3}(-[a-z0-9]{2,8}){0,2}$`)
and become `/api/v2/help_center/{locale}/...` when it is set. Article title and body live
on translations, so edit them with `update_article_translation`.

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `zendesk.list_articles` | `GET /api/v2/help_center[/{locale}][/sections/{id} or /categories/{id}]/articles.json`, `GET /api/v2/help_center/users/{id}/articles.json` | no | `{articles, meta}` |
| `zendesk.get_article` | `GET /api/v2/help_center[/{locale}]/articles/{id}.json` | no | `{article}` |
| `zendesk.create_article` | `POST /api/v2/help_center[/{locale}]/sections/{id}/articles.json` | yes | `{article}` |
| `zendesk.update_article` | `PUT /api/v2/help_center/articles/{id}.json` | yes | `{article}` |
| `zendesk.update_article_translation` | `PUT /api/v2/help_center/articles/{id}/translations/{locale}.json` | yes | `{translation}` |
| `zendesk.list_article_translations` | `GET /api/v2/help_center/articles/{id}/translations.json` | no | `{translations}` |
| `zendesk.archive_article` | `DELETE /api/v2/help_center/articles/{id}.json` | yes | `{archived, article_id}` |
| `zendesk.list_sections` | `GET /api/v2/help_center[/{locale}][/categories/{id}]/sections.json` | no | `{sections, meta}` |
| `zendesk.get_section` | `GET /api/v2/help_center[/{locale}]/sections/{id}.json` | no | `{section}` |
| `zendesk.create_section` | `POST /api/v2/help_center[/{locale}]/categories/{id}/sections.json` | yes | `{section}` |
| `zendesk.update_section` | `PUT /api/v2/help_center[/{locale}]/sections/{id}.json` | yes | `{section}` |
| `zendesk.delete_section` | `DELETE /api/v2/help_center/sections/{id}.json` | yes, `confirm` | `{deleted, section_id}` |
| `zendesk.list_categories` | `GET /api/v2/help_center[/{locale}]/categories.json` | no | `{categories, meta}` |
| `zendesk.get_category` | `GET /api/v2/help_center[/{locale}]/categories/{id}.json` | no | `{category}` |
| `zendesk.create_category` | `POST /api/v2/help_center[/{locale}]/categories.json` | yes | `{category}` |
| `zendesk.update_category` | `PUT /api/v2/help_center[/{locale}]/categories/{id}.json` | yes | `{category}` |
| `zendesk.delete_category` | `DELETE /api/v2/help_center/categories/{id}.json` | yes, `confirm` | `{deleted, category_id}` |
| `zendesk.list_permission_groups` | `GET /api/v2/guide/permission_groups.json` | no | `{permission_groups}` |
| `zendesk.list_user_segments` | `GET /api/v2/help_center/user_segments.json` | no | `{user_segments}` |

### Tickets: bulk, import, attachments and housekeeping

Field options work the same way for ticket and user fields. `upsert_*_field_option` creates an option, or updates the one named by `option_id`.

To attach files, call `zendesk.upload_attachment` once per file (pass the first
`token` back to group files into one upload), then pass the tokens as `uploads`
on `zendesk.reply_ticket` or as `comment.uploads` on `zendesk.create_ticket`.
Files are sent as base64 and capped at 2 MB. Tokens expire after 60 minutes.

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `zendesk.create_many_tickets` | `POST /api/v2/tickets/create_many.json` | yes | `{job_status}` |
| `zendesk.mark_many_tickets_spam` | `PUT /api/v2/tickets/mark_many_as_spam.json?ids=` | yes | `{job_status}` |
| `zendesk.autocomplete_problems` | `POST /api/v2/problems/autocomplete.json?text=` | no | `{tickets}` |
| `zendesk.import_ticket` | `POST /api/v2/imports/tickets.json` | yes | `{ticket}` |
| `zendesk.import_many_tickets` | `POST /api/v2/imports/tickets/create_many.json` | yes | `{job_status}` |
| `zendesk.restore_many_deleted_tickets` | `PUT /api/v2/deleted_tickets/restore_many.json?ids=` | yes | `{restored, ticket_ids}` |
| `zendesk.permanently_delete_many_tickets` | `DELETE /api/v2/deleted_tickets/destroy_many.json?ids=` | yes, `confirm` | `{job_status}` |
| `zendesk.count_ticket_comments` | `GET /api/v2/tickets/{id}/comments/count.json` | no | `{count}` |
| `zendesk.redact_comment_content` | `PUT /api/v2/comment_redactions/{id}.json` | yes, `confirm` | `{comment}` |
| `zendesk.list_all_ticket_audits` | `GET /api/v2/ticket_audits.json` | no | `{audits, meta}` |
| `zendesk.make_ticket_audit_private` | `PUT /api/v2/tickets/{id}/audits/{id}/make_private.json` | yes | `{made_private, audit_id}` |
| `zendesk.list_ticket_activities` | `GET /api/v2/activities.json` | no | `{activities, meta}` |
| `zendesk.get_ticket_activity` | `GET /api/v2/activities/{id}.json` | no | `{activity}` |
| `zendesk.list_ticket_skips` | `GET /api/v2/skips.json`, `/api/v2/tickets/{id}/skips.json` or `/api/v2/users/{id}/skips.json` | no | `{skips, meta}` |
| `zendesk.create_ticket_skip` | `POST /api/v2/skips.json` | yes | `{skip}` |
| `zendesk.recover_many_suspended_tickets` | `PUT /api/v2/suspended_tickets/recover_many.json?ids=` | yes | `{tickets}` |
| `zendesk.delete_many_suspended_tickets` | `DELETE /api/v2/suspended_tickets/destroy_many.json?ids=` | yes, `confirm` | `{deleted, suspended_ticket_ids}` |
| `zendesk.export_suspended_tickets` | `POST /api/v2/suspended_tickets/export.json` | no | `{export}` |
| `zendesk.upload_attachment` | `POST /api/v2/uploads.json?filename=` (raw bytes) | yes | `{upload: {token, expires_at, attachment, attachments}}` |
| `zendesk.delete_upload` | `DELETE /api/v2/uploads/{token}.json` | yes, `confirm` | `{deleted, token}` |
| `zendesk.get_attachment` | `GET /api/v2/attachments/{id}.json` | no | `{attachment}` |
| `zendesk.update_attachment_malware_override` | `PUT /api/v2/attachments/{id}.json` | yes | `{attachment}` |
| `zendesk.redact_attachment` | `PUT /api/v2/tickets/{id}/comments/{id}/attachments/{id}/redact.json` | yes, `confirm` | `{attachment}` |
| `zendesk.list_email_notifications` | `GET /api/v2/email_notifications.json` | no | `{email_notifications, meta}` |
| `zendesk.get_email_notification` | `GET /api/v2/email_notifications/{id}.json` | no | `{email_notification}` |
| `zendesk.get_ticket_conversation_log` | `GET /api/v2/tickets/{id}/conversation_log.json` | no | `{events, meta}` |
| `zendesk.list_ticket_field_options` | `GET /api/v2/ticket_fields/{id}/options.json` | no | `{custom_field_options, meta}` |
| `zendesk.get_ticket_field_option` | `GET /api/v2/ticket_fields/{id}/options/{id}.json` | no | `{custom_field_option}` |
| `zendesk.upsert_ticket_field_option` | `POST /api/v2/ticket_fields/{id}/options.json` | yes | `{custom_field_option}` |
| `zendesk.delete_ticket_field_option` | `DELETE /api/v2/ticket_fields/{id}/options/{id}.json` | yes, `confirm` | `{deleted, option_id}` |
| `zendesk.list_user_field_options` | `GET /api/v2/user_fields/{id}/options.json` | no | `{custom_field_options, meta}` |
| `zendesk.get_user_field_option` | `GET /api/v2/user_fields/{id}/options/{id}.json` | no | `{custom_field_option}` |
| `zendesk.upsert_user_field_option` | `POST /api/v2/user_fields/{id}/options.json` | yes | `{custom_field_option}` |
| `zendesk.delete_user_field_option` | `DELETE /api/v2/user_fields/{id}/options/{id}.json` | yes, `confirm` | `{deleted, option_id}` |
| `zendesk.clone_ticket_form` | `POST /api/v2/ticket_forms/{id}/clone.json` | yes | `{ticket_form}` |
| `zendesk.reorder_ticket_forms` | `PUT /api/v2/ticket_forms/reorder.json` | yes | `{ticket_forms}` |
| `zendesk.show_many_ticket_forms` | `GET /api/v2/ticket_forms/show_many.json?ids=` | no | `{ticket_forms}` |
| `zendesk.list_sharing_agreements` | `GET /api/v2/sharing_agreements.json` | no | `{sharing_agreements}` |
| `zendesk.get_sharing_agreement` | `GET /api/v2/sharing_agreements/{id}.json` | no | `{sharing_agreement}` |
| `zendesk.create_sharing_agreement` | `POST /api/v2/sharing_agreements.json` | yes | `{sharing_agreement}` |
| `zendesk.update_sharing_agreement` | `PUT /api/v2/sharing_agreements/{id}.json` | yes | `{sharing_agreement}` |
| `zendesk.delete_sharing_agreement` | `DELETE /api/v2/sharing_agreements/{id}.json` | yes, `confirm` | `{deleted, sharing_agreement_id}` |

### Account configuration

Audit logs need the Enterprise plan. Exports are emailed to the token owner as CSV.

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `zendesk.list_brands` | `GET /api/v2/brands.json` | no | `{brands, meta}` |
| `zendesk.get_brand` | `GET /api/v2/brands/{id}.json` | no | `{brand}` |
| `zendesk.create_brand` | `POST /api/v2/brands.json` | yes | `{brand}` |
| `zendesk.update_brand` | `PUT /api/v2/brands/{id}.json` | yes | `{brand}` |
| `zendesk.delete_brand` | `DELETE /api/v2/brands/{id}.json` | yes, `confirm` | `{deleted, brand_id}` |
| `zendesk.check_brand_host_mapping` | `GET /api/v2/brands/check_host_mapping.json?host_mapping=&subdomain=` | no | `{is_valid, cname, reason, expected_cnames}` |
| `zendesk.list_brand_agents` | `GET /api/v2/brand_agents.json`, `/api/v2/brands/{id}/agents.json` or `/api/v2/users/{id}/brand_agents.json` | no | `{brand_agents, meta}` |
| `zendesk.get_brand_agent` | `GET /api/v2/brand_agents/{id}.json` | no | `{brand_agent}` |
| `zendesk.create_brand_agent` | `POST /api/v2/brand_agents.json` | yes | `{brand_agent}` |
| `zendesk.delete_brand_agent` | `DELETE /api/v2/brand_agents/{id}.json` | yes, `confirm` | `{deleted, brand_agent_id}` |
| `zendesk.list_locales` | `GET /api/v2/locales.json`, `/api/v2/locales/public.json` or `/api/v2/locales/agent.json` | no | `{locales}` |
| `zendesk.get_locale` | `GET /api/v2/locales/{id or code}.json` | no | `{locale}` |
| `zendesk.get_current_locale` | `GET /api/v2/locales/current.json` | no | `{locale}` |
| `zendesk.get_account_settings` | `GET /api/v2/account/settings.json` | no | `{settings}` |
| `zendesk.update_account_settings` | `PUT /api/v2/account/settings.json` | yes | `{settings}` |
| `zendesk.list_support_addresses` | `GET /api/v2/recipient_addresses.json` | no | `{recipient_addresses, meta}` |
| `zendesk.get_support_address` | `GET /api/v2/recipient_addresses/{id}.json` | no | `{recipient_address}` |
| `zendesk.create_support_address` | `POST /api/v2/recipient_addresses.json` | yes | `{recipient_address}` |
| `zendesk.update_support_address` | `PUT /api/v2/recipient_addresses/{id}.json` | yes | `{recipient_address}` |
| `zendesk.delete_support_address` | `DELETE /api/v2/recipient_addresses/{id}.json` | yes, `confirm` | `{deleted, support_address_id}` |
| `zendesk.verify_support_address_forwarding` | `PUT /api/v2/recipient_addresses/{id}/verify.json` | yes | `{verification_requested, support_address_id}` |
| `zendesk.list_custom_roles` | `GET /api/v2/custom_roles.json` | no | `{custom_roles}` |
| `zendesk.get_custom_role` | `GET /api/v2/custom_roles/{id}.json` | no | `{custom_role}` |
| `zendesk.create_custom_role` | `POST /api/v2/custom_roles.json` | yes | `{custom_role}` |
| `zendesk.update_custom_role` | `PUT /api/v2/custom_roles/{id}.json` | yes | `{custom_role}` |
| `zendesk.delete_custom_role` | `DELETE /api/v2/custom_roles/{id}.json` | yes, `confirm` | `{deleted, custom_role_id}` |
| `zendesk.list_schedules` | `GET /api/v2/business_hours/schedules.json` | no | `{schedules}` |
| `zendesk.get_schedule` | `GET /api/v2/business_hours/schedules/{id}.json` | no | `{schedule}` |
| `zendesk.create_schedule` | `POST /api/v2/business_hours/schedules.json` | yes | `{schedule}` |
| `zendesk.update_schedule` | `PUT /api/v2/business_hours/schedules/{id}.json` | yes | `{schedule}` |
| `zendesk.delete_schedule` | `DELETE /api/v2/business_hours/schedules/{id}.json` | yes, `confirm` | `{deleted, schedule_id}` |
| `zendesk.update_schedule_intervals` | `PUT /api/v2/business_hours/schedules/{id}/workweek.json` | yes | `{workweek}` |
| `zendesk.list_schedule_holidays` | `GET /api/v2/business_hours/schedules/{id}/holidays.json` | no | `{holidays}` |
| `zendesk.get_schedule_holiday` | `GET /api/v2/business_hours/schedules/{id}/holidays/{id}.json` | no | `{holiday}` |
| `zendesk.create_schedule_holiday` | `POST /api/v2/business_hours/schedules/{id}/holidays.json` | yes | `{holiday}` |
| `zendesk.update_schedule_holiday` | `PUT /api/v2/business_hours/schedules/{id}/holidays/{id}.json` | yes | `{holiday}` |
| `zendesk.delete_schedule_holiday` | `DELETE /api/v2/business_hours/schedules/{id}/holidays/{id}.json` | yes, `confirm` | `{deleted, holiday_id}` |
| `zendesk.list_audit_logs` | `GET /api/v2/audit_logs.json` | no | `{audit_logs, meta}` |
| `zendesk.get_audit_log` | `GET /api/v2/audit_logs/{id}.json` | no | `{audit_log}` |
| `zendesk.export_audit_logs` | `POST /api/v2/audit_logs/export.json` | no | `{export_requested}` |
| `zendesk.list_access_logs` | `GET /api/v2/access_logs.json` | no | `{access_logs, meta}` |

### Webhooks, side conversations and dynamic content

Webhook reads never return `authentication.data`, custom header values or the signing secret; see SCHEMA.md. The signing-secret show and reset endpoints are not exposed.

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `zendesk.list_webhooks` | `GET /api/v2/webhooks` | no | `{webhooks, meta}` |
| `zendesk.get_webhook` | `GET /api/v2/webhooks/{id}` | no | `{webhook}` |
| `zendesk.create_webhook` | `POST /api/v2/webhooks` | yes | `{webhook}` |
| `zendesk.update_webhook` | `PATCH /api/v2/webhooks/{id}` | yes | `{updated, webhook_id}` |
| `zendesk.delete_webhook` | `DELETE /api/v2/webhooks/{id}` | yes, `confirm` | `{deleted, webhook_id}` |
| `zendesk.test_webhook` | `POST /api/v2/webhooks/test[?webhook_id=]` | yes | `{response}` |
| `zendesk.list_webhook_invocations` | `GET /api/v2/webhooks/{id}/invocations` | no | `{invocations, meta}` |
| `zendesk.list_webhook_invocation_attempts` | `GET /api/v2/webhooks/{id}/invocations/{id}/attempts` | no | `{attempts}` |
| `zendesk.list_side_conversations` | `GET /api/v2/tickets/{id}/side_conversations` | no | `{side_conversations, next_page}` |
| `zendesk.get_side_conversation` | `GET /api/v2/tickets/{id}/side_conversations/{id}` | no | `{side_conversation}` |
| `zendesk.create_side_conversation` | `POST /api/v2/tickets/{id}/side_conversations` | yes | `{side_conversation, event}` |
| `zendesk.update_side_conversation` | `PUT /api/v2/tickets/{id}/side_conversations/{id}` | yes | `{side_conversation}` |
| `zendesk.reply_side_conversation` | `POST /api/v2/tickets/{id}/side_conversations/{id}/reply` | yes | `{side_conversation, event}` |
| `zendesk.list_side_conversation_events` | `GET /api/v2/tickets/{id}/side_conversations/{id}/events` | no | `{events, next_page}` |
| `zendesk.list_dynamic_content_items` | `GET /api/v2/dynamic_content/items.json` | no | `{items, meta}` |
| `zendesk.get_dynamic_content_item` | `GET /api/v2/dynamic_content/items/{id}.json` | no | `{item}` |
| `zendesk.create_dynamic_content_item` | `POST /api/v2/dynamic_content/items.json` | yes | `{item}` |
| `zendesk.update_dynamic_content_item` | `PUT /api/v2/dynamic_content/items/{id}.json` | yes | `{item}` |
| `zendesk.delete_dynamic_content_item` | `DELETE /api/v2/dynamic_content/items/{id}.json` | yes, `confirm` | `{deleted, item_id}` |
| `zendesk.list_dynamic_content_variants` | `GET /api/v2/dynamic_content/items/{id}/variants.json` | no | `{variants}` |
| `zendesk.get_dynamic_content_variant` | `GET /api/v2/dynamic_content/items/{id}/variants/{id}.json` | no | `{variant}` |
| `zendesk.create_dynamic_content_variant` | `POST /api/v2/dynamic_content/items/{id}/variants.json` | yes | `{variant}` |
| `zendesk.update_dynamic_content_variant` | `PUT /api/v2/dynamic_content/items/{id}/variants/{id}.json` | yes | `{variant}` |
| `zendesk.delete_dynamic_content_variant` | `DELETE /api/v2/dynamic_content/items/{id}/variants/{id}.json` | yes, `confirm` | `{deleted, variant_id}` |

### Users, organizations and groups: bulk

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `zendesk.create_many_users` | `POST /api/v2/users/create_many.json` | yes | `{job_status}` |
| `zendesk.create_or_update_user` | `POST /api/v2/users/create_or_update.json` | yes | `{user}` |
| `zendesk.create_or_update_many_users` | `POST /api/v2/users/create_or_update_many.json` | yes | `{job_status}` |
| `zendesk.update_many_users` | `PUT /api/v2/users/update_many.json?ids=` | yes | `{job_status}` |
| `zendesk.delete_many_users` | `DELETE /api/v2/users/destroy_many.json?ids=` | yes, `confirm` | `{job_status}` |
| `zendesk.show_many_organizations` | `GET /api/v2/organizations/show_many.json?ids=` | no | `{organizations}` |
| `zendesk.count_organizations` | `GET /api/v2/organizations/count.json` | no | `{count}` |
| `zendesk.create_many_organizations` | `POST /api/v2/organizations/create_many.json` | yes | `{job_status}` |
| `zendesk.create_or_update_organization` | `POST /api/v2/organizations/create_or_update.json` | yes | `{organization}` |
| `zendesk.update_many_organizations` | `PUT /api/v2/organizations/update_many.json?ids=` | yes | `{job_status}` |
| `zendesk.delete_many_organizations` | `DELETE /api/v2/organizations/destroy_many.json?ids=` | yes, `confirm` | `{job_status}` |
| `zendesk.list_organization_subscriptions` | `GET /api/v2/organization_subscriptions.json`, `/api/v2/organizations/{id}/subscriptions.json` or `/api/v2/users/{id}/organization_subscriptions.json` | no | `{organization_subscriptions, meta}` |
| `zendesk.get_organization_subscription` | `GET /api/v2/organization_subscriptions/{id}.json` | no | `{organization_subscription}` |
| `zendesk.create_organization_subscription` | `POST /api/v2/organization_subscriptions.json` | yes | `{organization_subscription}` |
| `zendesk.delete_organization_subscription` | `DELETE /api/v2/organization_subscriptions/{id}.json` | yes, `confirm` | `{deleted, organization_subscription_id}` |
| `zendesk.count_groups` | `GET /api/v2/groups/count.json` | no | `{count}` |
| `zendesk.list_assignable_group_memberships` | `GET /api/v2/group_memberships/assignable.json` | no | `{group_memberships, meta}` |

### Business rules, routing and workspaces: extras

| Capability | HTTP | Destructive | Returns |
|---|---|---|---|
| `zendesk.execute_view` | `GET /api/v2/views/{id}/execute.json` | no | `{rows, columns, count, meta}` |
| `zendesk.preview_view` | `POST /api/v2/views/preview.json` | no | `{rows, columns, count, meta}` |
| `zendesk.show_many_views` | `GET /api/v2/views/show_many.json?ids=` | no | `{views}` |
| `zendesk.count_many_views` | `GET /api/v2/views/count_many.json?ids=` | no | `{view_counts}` |
| `zendesk.list_macro_categories` | `GET /api/v2/macros/categories.json` | no | `{categories}` |
| `zendesk.list_macro_actions` | `GET /api/v2/macros/actions.json` | no | `{actions}` |
| `zendesk.list_macro_definitions` | `GET /api/v2/macros/definitions.json` | no | `{definitions}` |
| `zendesk.preview_macro` | `GET /api/v2/macros/{id}/apply.json` | no | `{result}` |
| `zendesk.list_trigger_definitions` | `GET /api/v2/triggers/definitions.json` | no | `{definitions}` |
| `zendesk.reorder_triggers` | `PUT /api/v2/triggers/reorder.json` | yes | `{triggers}` |
| `zendesk.list_group_sla_policies` | `GET /api/v2/group_slas/policies.json` | no | `{group_sla_policies}` |
| `zendesk.get_group_sla_policy` | `GET /api/v2/group_slas/policies/{id}.json` | no | `{group_sla_policy}` |
| `zendesk.create_group_sla_policy` | `POST /api/v2/group_slas/policies.json` | yes | `{group_sla_policy}` |
| `zendesk.update_group_sla_policy` | `PUT /api/v2/group_slas/policies/{id}.json` | yes | `{group_sla_policy}` |
| `zendesk.delete_group_sla_policy` | `DELETE /api/v2/group_slas/policies/{id}.json` | yes, `confirm` | `{deleted, group_sla_policy_id}` |
| `zendesk.list_deletion_schedules` | `GET /api/v2/deletion_schedules.json` | no | `{deletion_schedules}` |
| `zendesk.get_deletion_schedule` | `GET /api/v2/deletion_schedules/{id}.json` | no | `{deletion_schedule}` |
| `zendesk.create_deletion_schedule` | `POST /api/v2/deletion_schedules.json` | yes | `{deletion_schedule}` |
| `zendesk.update_deletion_schedule` | `PUT /api/v2/deletion_schedules/{id}.json` | yes | `{deletion_schedule}` |
| `zendesk.delete_deletion_schedule` | `DELETE /api/v2/deletion_schedules/{id}.json` | yes, `confirm` | `{deleted, deletion_schedule_id}` |
| `zendesk.list_routing_attributes` | `GET /api/v2/routing/attributes.json` | no | `{attributes}` |
| `zendesk.get_routing_attribute` | `GET /api/v2/routing/attributes/{id}.json` | no | `{attribute}` |
| `zendesk.create_routing_attribute` | `POST /api/v2/routing/attributes.json` | yes | `{attribute}` |
| `zendesk.update_routing_attribute` | `PUT /api/v2/routing/attributes/{id}.json` | yes | `{attribute}` |
| `zendesk.delete_routing_attribute` | `DELETE /api/v2/routing/attributes/{id}.json` | yes, `confirm` | `{deleted, attribute_id}` |
| `zendesk.list_routing_attribute_definitions` | `GET /api/v2/routing/attributes/definitions.json` | no | `{definitions}` |
| `zendesk.list_routing_attribute_values` | `GET /api/v2/routing/attributes/{id}/values.json` | no | `{attribute_values}` |
| `zendesk.get_routing_attribute_value` | `GET /api/v2/routing/attributes/{id}/values/{id}.json` | no | `{attribute_value}` |
| `zendesk.create_routing_attribute_value` | `POST /api/v2/routing/attributes/{id}/values.json` | yes | `{attribute_value}` |
| `zendesk.update_routing_attribute_value` | `PATCH /api/v2/routing/attributes/{id}/values/{id}.json` | yes | `{attribute_value}` |
| `zendesk.delete_routing_attribute_value` | `DELETE /api/v2/routing/attributes/{id}/values/{id}.json` | yes, `confirm` | `{deleted, attribute_value_id}` |
| `zendesk.list_routing_instance_values` | `GET /api/v2/routing/agents/{id}/instance_values.json` or `/api/v2/routing/tickets/{id}/instance_values.json` | no | `{attribute_values}` |
| `zendesk.set_routing_instance_values` | `POST /api/v2/routing/agents/{id}/instance_values.json` or `/api/v2/routing/tickets/{id}/instance_values.json` | yes | `{attribute_values}` |
| `zendesk.list_workspaces` | `GET /api/v2/workspaces.json` | no | `{workspaces}` |
| `zendesk.get_workspace` | `GET /api/v2/workspaces/{id}.json` | no | `{workspace}` |
| `zendesk.create_workspace` | `POST /api/v2/workspaces.json` | yes | `{workspace}` |
| `zendesk.update_workspace` | `PUT /api/v2/workspaces/{id}.json` | yes | `{workspace}` |
| `zendesk.delete_workspace` | `DELETE /api/v2/workspaces/{id}.json` | yes, `confirm` | `{deleted, workspace_id}` |
| `zendesk.delete_many_workspaces` | `DELETE /api/v2/workspaces/destroy_many.json?ids=` | yes, `confirm` | `{deleted, workspace_ids}` |
| `zendesk.reorder_workspaces` | `PUT /api/v2/workspaces/reorder.json` | yes | `{reordered, workspace_ids}` |
| `zendesk.list_bookmarks` | `GET /api/v2/bookmarks.json` | no | `{bookmarks, meta}` |
| `zendesk.create_bookmark` | `POST /api/v2/bookmarks.json` | yes | `{bookmark}` |
| `zendesk.delete_bookmark` | `DELETE /api/v2/bookmarks/{id}.json` | yes, `confirm` | `{deleted, bookmark_id}` |

### Known gaps

These documented endpoints work with API-token auth but have no capability yet:

- Organization tags: `GET/PUT/DELETE /api/v2/organizations/{id}/tags.json`.
- Macros: `GET /api/v2/macros/active.json`, `PUT /api/v2/macros/update_many.json`,
  `DELETE /api/v2/macros/destroy_many.json`.
- Active triggers and views: `GET /api/v2/triggers/active.json`,
  `GET /api/v2/views/active.json` (the list caps take an `active` filter instead).
- Requests API for end-user requests: `/api/v2/requests*`.
- Custom Objects API: `/api/v2/custom_objects*` (objects, fields, records).
- Help Center article comments, labels and attachments.

## Scope options (OAuth only)

Not applicable — API-token auth inherits the agent's role permissions. Document in connect-modal hint: "the integration acts as this agent and can do anything they can do."

## Verify method

**Probe:** `zendesk.get_me` (`GET https://{subdomain}.zendesk.com/api/v2/users/me.json`). The adapter's `verify()` runs this one capability once with no params. Any error is the verify result; nothing else is tried.

**Credentials exercised:** EITHER the OAuth2 access token in `Authorization: Bearer` OR HTTP Basic with `{email}/token : {api_token}` (Zendesk supports both; the adapter chooses by which credential fields are populated). The stored `subdomain` is also exercised — verify is the canonical check that it resolves.

**Status mapping:**
- 200 → `verified=true`. Capture `role` (`admin` / `agent` / `end-user`) for least-privilege awareness; some capabilities (org create, ticket merge) require `admin`.
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 404 → `BAD_REQUEST` with hint "check `subdomain`" (operator typo at connect time).
- 429 → `RATE_LIMITED` (transient; Zendesk returns `Retry-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **Subdomain-baked base URL.** Every API call is `https://{subdomain}.zendesk.com/api/v2/...`. The subdomain is stored as a credential, not in code.
- **HTTP Basic auth format.** Username = `{email}/token`, password = `{api_token}`. The trailing `/token` is the magic that tells Zendesk this is token auth, not password auth.
- **Cursor pagination.** Zendesk migrated most list endpoints to cursor pagination (`meta.has_more`, `meta.after_cursor`, `page[after]` param). Older endpoints still return offset pagination — the adapter normalizes to `meta.has_more` / `meta.after_cursor` in returns.
- **Search syntax is its own language.** `status<solved`, `type:ticket`, `tags:billing`, `requester:foo@bar.com`. Pass `query` through verbatim; don't try to invent a friendlier surface.
- **Status semantics.** `new` → `open` → `pending` (waiting on requester) → `hold` (waiting on third party) → `solved` → `closed` (immutable). Closed tickets cannot be re-opened; the agent should create a follow-up instead. Flag this in the agent-facing description if `update_ticket` is called with `status=closed`.
- **Custom fields.** Pass as `[{id: 12345, value: "..."}]`. The field IDs are workspace-specific; an `intercom.list_ticket_fields`-style resolver would be a future addition.
- **Tag semantics.** Setting `tags: [...]` REPLACES the set. To add/remove without replace, use `additional_tags` / `remove_tags`. Easy footgun.
- **Rate limits.** Plan-dependent (400-700 req/min for most paid plans). 429 returned with `Retry-After`; return `ErrRateLimited` retryable.
- **API token permissions.** The token inherits the email-owner's agent role. If the owner is a light agent (read-only), writes fail; surface as `ErrBadRequest`.
- **Help Center is optional.** Operators without a published KB get `404` on `/help_center/...` endpoints. Surface as `ErrNotFound`.

