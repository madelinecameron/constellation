# Zendesk Connector — Schema Notes

Companion to [`../docs/zendesk.md`](../docs/zendesk.md).
This file records connector-local decisions and the deltas where the
implementation diverges (intentionally) from the upstream spec.

## Provider & auth

- **Provider ID:** `zendesk`
- **Auth flow:** API token (HTTP Basic). OAuth is deferred until the
  platform supports `{subdomain}`-templated authorize URLs — Zendesk's
  OAuth endpoints live at `https://{subdomain}.zendesk.com/oauth/...` and
  the current `IntegrationProvider.AuthorizeURL` / `TokenURL` fields are
  static strings. See `_platform-changes.md` (OAuth redirect URI pattern)
  for the existing platform contract; a `zendesk_oauth` sibling provider
  is the planned follow-up.
- **API base:** `https://{subdomain}.zendesk.com/api/v2/...` — every call
  is rooted at the operator-specified subdomain.
- **Basic auth shape:** `username = {email}/token`, `password =
  {api_token}`. The trailing `/token` is mandatory; without it Zendesk
  treats the password as the user's login password and the call fails.

## Credentials shape

The connector reads three keys from `credentials`:

| Key | Required | Source | Notes |
|---|---|---|---|
| `subdomain` | yes | Connect modal | Just `acme`, not `https://...` and not `acme.zendesk.com`. Validated against `^[a-z0-9][a-z0-9-]{0,62}$`. |
| `email` | yes | Connect modal | The agent/admin who owns the token. Token inherits this user's role. |
| `api_token` | yes | Admin Center → Apps and integrations → APIs → Zendesk API → Add API token | Zendesk only shows the token once; the operator must paste it on creation. |

## Capability namespace

All capabilities use the `zendesk.*` namespace. See `capabilities.py` for
the full declaration list and the "Extended capabilities" tables in
`../docs/zendesk.md` for the endpoint map.

## No scopes

API-token auth in Zendesk has no per-token narrowing. The token inherits
every permission of the email-owner's agent role. `required_scopes` is
empty on every capability and `scope_options` is unused. Operators
controlling exposure should create the token under an account whose role
matches the desired permission surface (light-agent for read-only,
admin for full write).

## Destructive-operation guards

- **Deletes, redactions and merges require `confirm: true`.** Every
  `delete_*`, `delete_many_*`, `permanently_delete_*`,
  `redact_comment_string`, `redact_comment_content`, `redact_attachment`,
  `merge_tickets`, `merge_users` and `merge_organization` capability
  declares a required `confirm` boolean and the adapter enforces it with
  a strict `is not True` check, because JSON Schema validation alone does
  not reject `confirm: false`. Merges cannot be undone in Zendesk.
- **Other writes added after v1** (bulk updates, spam marking, restores,
  configuration changes) are flagged `destructive: true` so grants can
  gate them, but do not take `confirm`.
- **`update_ticket` with `status=closed`** is not destructive per se.
  Zendesk treats `closed` as terminal but the ticket still exists. The
  capability documents the immutability in its schema description.
- **`apply_macro` stays destructive; `preview_macro` is not.** Both are
  GET previews that change nothing in Zendesk. `apply_macro` was shipped
  in v1 as destructive and existing grants rely on that flag, so it keeps
  it. `preview_macro` (`GET /macros/{id}/apply`) is new and read-only, so
  it is not flagged. Neither persists the macro; use `update_ticket` for
  that.
- **`reply_ticket`, `update_ticket`, `create_ticket`, `update_user`,
  `create_user`** keep their v1 contract (not flagged destructive). They
  are reversible via a follow-up call and follow the same convention as
  `intercom.update_contact`.

## Path safety

Numeric IDs that go into a URL path are checked to be all digits before
use. String IDs (job statuses, webhooks, webhook invocations, side
conversations, brand agent memberships) must match `^[A-Za-z0-9_-]{1,128}$`.
Locale path segments are either numeric or match the locale pattern.
Enum-valued path segments (for example `list_user_tickets.relation`) are
checked against the allowed set. No parameter can change the host.

## Response scrubbing

| Capability | Field | Reason |
|---|---|---|
| `zendesk.list_webhooks`, `get_webhook`, `create_webhook` | `endpoint` path, query and userinfo | Webhook URLs often carry the target's credential (Slack incoming-webhook paths, `?token=` or `?api_key=` queries, `user:pass@host`). Only the scheme, host and port are returned; a masked tail shows as `/***`. |
| `zendesk.list_webhooks`, `get_webhook`, `create_webhook` | `authentication.data`, `custom_headers` values, `signing_secret` | `authentication.data` holds the basic-auth password or bearer token Zendesk sends to the endpoint, and custom header values often carry API keys. Only the auth `type`/`add_position` and the header names are returned. The signing-secret endpoints are not exposed. |
| `zendesk.get_me` | (none required) | The `/users/me` endpoint does **not** echo the API token — HTTP-Basic credentials live entirely client-side. Out of defense in depth, the adapter still allowlists the returned fields (`id, name, email, role, subdomain`) rather than spreading the upstream `user` dict, so any future Zendesk addition to the payload doesn't silently round-trip. |

Every other endpoint returns operational data the agent is being
explicitly granted access to (ticket bodies, requester emails, agent
names, custom fields). PII is the product surface; no credential
material is in the responses to scrub.

## Pagination

- New endpoints (`groups`, `users`, `tickets`, `comments`, view tickets)
  return `meta.has_more` + `meta.after_cursor`; capability schemas use
  `x-enum-has-more-path: $.meta.has_more` and accept `page[after]` as
  the cursor.
- `search.json` and `users/search.json` still return offset-style
  responses (`count`, `next_page`); the adapter passes them through and
  capability schemas declare `per_page` instead of `page[size]`.
- All `page[size]`/`per_page` values are clamped to Zendesk's max of 100
  server-side.

## Search syntax

Zendesk Search is its own DSL (e.g. `status<solved type:ticket
tags:urgent requester:foo@bar.com`). The `query` parameter on
`zendesk.search_tickets` is passed through verbatim, with one
ergonomics tweak: if the query does not include any `type:` clause,
`type:ticket` is auto-prepended so the agent's "results" are guaranteed
to be tickets (and not a mixed bag of users/orgs that the agent then
has to filter out).

## ID normalization

Zendesk returns IDs as JSON numbers (`12345`). Capability schemas declare
ID parameters as `string` (so resolver feeds compose cleanly across
providers) and the adapter normalizes outgoing IDs to strings in
responses. Writes that take an ID parameter accept either a string or a
number and coerce to `int` for the upstream call, with a `BAD_REQUEST`
error on non-numeric input.

## Tag semantics

`update_ticket.tags` REPLACES the existing tag set; `additional_tags`
and `remove_tags` apply deltas. The schema description spells this out
because it's an easy footgun. The adapter passes through whichever the
caller provides and does not attempt to merge them.

## Status semantics (write side)

The adapter does not block transitions out of `closed`, because Zendesk
returns the canonical error (`Cannot update closed ticket`) as a 422 and
the shared HTTPClient surfaces that as `BAD_REQUEST` to the agent. The
schema description warns that `closed` is terminal so the agent
understands the failure when it happens.

## Spec gaps filled

The upstream spec lists four open questions; this connector resolves
them as follows:

1. **`zendesk_oauth` sibling provider** — deferred. Blocked on platform
   supporting `{subdomain}`-templated authorize URLs (see
   `_platform-changes.md`). API-token ships now; OAuth is a follow-on.
2. **`list_ticket_fields` resolver** — not in v1. Custom field IDs are
   workspace-specific; operators currently need to look them up in
   Zendesk Admin Center. Slated for v1.1 when added.
3. **Macros (canned response templates)** — skipped for v1. The
   `reply_ticket` capability is sufficient for the support-triage
   mission; macro execution is a separate API surface.
4. **Multi-brand workspaces** — not exposed in v1. `brand_id` defaults
   to the workspace default brand. Add when an operator needs it.

## Spec gaps noted but not blocking

- **OAuth redirect URI for the future `zendesk_oauth` provider** will
  follow the existing pattern (`{backendURL}/v1/integrations/zendesk_oauth/connect/callback`),
  but again, the `{subdomain}`-templating constraint blocks shipping it.
- **Webhook lifecycle** doesn't apply to v1 — no capabilities register
  webhooks. If a future `subscribe_ticket_events` capability is added,
  it inherits the "adapter handles expiry" pattern documented in
  `_platform-changes.md` until platform-side refresh lands.
- **SSRF defense** doesn't apply: this connector talks only to
  `{subdomain}.zendesk.com`, which is constructed from a validated,
  format-checked credential — no user-supplied URLs reach the HTTP
  client.
- **USD-only currency** doesn't apply: no monetary fields in the v1
  surface.
