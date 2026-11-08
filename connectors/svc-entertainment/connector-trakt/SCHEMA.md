# Trakt.tv Connector — Target Schema Spec

Target `parameter_schema` for every Trakt capability in this connector.
Follows the conventions in `clawband/docs/capability-schema-conventions.md`.

## References

- Provider docs: <https://trakt.docs.apiary.io/>
- Spec: [`../docs/trakt.md`](../docs/trakt.md)

## Design decisions (settled)

1. **OAuth bearer + two provider headers.** Every Trakt call carries
   `Authorization: Bearer <token>` AND `trakt-api-version: 2` AND
   `trakt-api-key: <client_id>`. The client ID is read from
   `TRAKT_CLIENT_ID` at adapter init. Omitting either Trakt-specific
   header returns 403.
2. **Refresh tokens via standard OAuth2 grant.** Adapter wires
   `OAuth2Client` to `https://api.trakt.tv/oauth/token`. Trakt rotates
   the refresh token on each grant — the shared client persists the new
   one via `on_refresh`.
3. **No fine-grained OAuth scopes.** Trakt's grant is all-or-nothing.
   We declare a single virtual scope `trakt:full` on every capability so
   the proto contract remains uniform. Policy gating is done at the
   allowlist layer per capability.
4. **Writes are marked `destructive`.** Every capability that creates,
   changes, deletes, or sends data (including list edits, ratings,
   scrobbles, comments, follows, reports, and sync triggers) sets
   `destructive: true`. A test enforces that every non-`get_*` /
   `list_*` / `search` capability is destructive.
5. **`list_id` is resolver-bound.** `get_list_items`, `update_list`,
   `delete_list`, `add_to_list`, `remove_from_list` all declare
   `x-enum-from: trakt.list_user_lists` for `list_id`, using the list
   slug as the value and the list name as the label.
6. **Item passthrough.** `movies` / `shows` / `seasons` / `episodes`
   arrays are forwarded to Trakt unchanged. Trakt accepts any of
   `trakt`, `imdb`, `tmdb`, `tvdb`, or `slug` inside `ids` — the adapter
   does not force ID resolution. Agents pass through whatever they have.
7. **Pagination via response headers.** Trakt returns
   `X-Pagination-Page`, `-Limit`, `-Page-Count`, `-Item-Count`. The
   adapter surfaces those as top-level integer fields next to `items` /
   `results` for every list/search endpoint.
8. **`checkin` / `scrobble` 409 maps to `BAD_REQUEST`.** Trakt rejects a
   second check-in while one is active and rejects duplicate scrobbles
   inside a ~5-minute debounce window with HTTP 409. Both are
   non-retryable agent errors, not transient upstream failures.
9. **`get_watching` 204 → null.** Trakt returns 204 (no body) when the
   user isn't watching anything. The adapter surfaces this as
   `{"watching": null}` instead of an error.
10. **Response scrubbing.** `get_settings` and `update_settings` drop
    `account.token` (the user's private calendar/feed token). `get_plex_settings` and
    `update_plex_settings` drop `webhook.url`, which embeds a token that
    can post scrobbles as the user. `/users/me` and other reads return no
    credential material.
11. **Path segments are encoded.** Every ID or slug taken from params is
    URL encoded as one path segment (`_seg`), and `.` / `..` are
    rejected, so params can never add segments or change the host.
12. **`target` addressing.** Capabilities that work on movies, shows,
    seasons, and episodes take `target` + `id` (+ `season` / `episode`)
    and build `/movies/{id}`, `/shows/{id}`,
    `/shows/{id}/seasons/{n}`, or `/shows/{id}/seasons/{n}/episodes/{m}`.

## Platform reality (2026-05-30)

- **SSRF defense**: not applicable — Trakt is a single fixed host
  (`api.trakt.tv`). No user-supplied URLs flow through the adapter.
- **Webhook auto-refresh**: not applicable — Trakt has no webhook
  surface. Polling only (the calendar / progress endpoints are the
  freshness story).
- **`confirm` enforcement**: local `if params.get("confirm") is not
  True: raise ExecutionError(BAD_REQUEST, ...)` per platform convention.
- **USD-only currency**: not applicable — Trakt is free / VIP-tier;
  no money flows.

## Scope strategy

Single virtual scope `trakt:full` on every capability declaration. See
the [scope table in the
spec](../docs/trakt.md#scope-options-oauth-only).

## OAuth setup checklist (operator)

1. Sign in at <https://trakt.tv/oauth/applications> and create an app.
2. Set redirect URI to
   `https://<clawband-host>/v1/integrations/trakt/connect/callback`.
3. Populate `TRAKT_CLIENT_ID` and `TRAKT_CLIENT_SECRET` in the connector
   environment.
4. Sandbox testing uses `https://api-staging.trakt.tv` with separate
   client credentials.

## Known follow-ups / spec gaps

1. **Virtual scope groups.** The spec suggests fabricating `trakt:read`
   / `trakt:write` / `trakt:lists` virtual scopes for UX, since Trakt's
   real grant is all-or-nothing. Deferred — we ship a single
   `trakt:full` and gate at the allowlist layer.
2. **VIP features.** Notes, smart lists, stats, saved filters, rewatch
   reset, and JustWatch refresh are exposed; non-VIP users get Trakt's
   own error (often 420 for limits, surfaced as `BAD_REQUEST`).
3. **EventSub-style real-time.** Trakt has no push surface; agents
   needing freshness must poll `get_watching` / `list_progress` /
   `list_calendar`.
4. **`add_to_collection` / `remove_from_collection`.** Included per
   spec; consider trimming if the catalog feels too broad in practice.
5. **Excluded endpoints.** `oauth/*` (the auth flow itself);
   "Limited Access" endpoints that Trakt does not open to API apps
   (watch now sources, `*/watchnow/{country}`, JustWatch link reads,
   avatar and cover uploads, social activity feeds); the deprecated
   `GET /people/{id}/lists/{type}/{sort}`; and the Plex / streaming
   connect flows, which only return to trakt-owned URLs.
