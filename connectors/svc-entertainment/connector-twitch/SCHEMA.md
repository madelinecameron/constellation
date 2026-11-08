# Twitch Connector — Target Schema Spec

Target `parameter_schema` for every Twitch Helix capability in this connector.
Follows the conventions in `clawband/docs/capability-schema-conventions.md`.

## References

- Provider docs: <https://dev.twitch.tv/docs/api/reference>
- Spec: [`../docs/twitch.md`](../docs/twitch.md)

## Design decisions (settled)

1. **OAuth bearer + Client-Id header.** Every Helix call requires both
   `Authorization: Bearer <token>` AND `Client-Id: <client_id>`. The Client-Id
   is read from the `TWITCH_CLIENT_ID` env var at adapter init. There is no
   API-key auth mode for Twitch.
2. **Refresh tokens via standard OAuth2 grant.** Adapter wires
   `OAuth2Client` to `https://id.twitch.tv/oauth2/token`. Refresh tokens may
   rotate — the shared client persists the new one via `on_refresh`.
3. **`broadcaster_id` is resolver-bound.** Twitch IDs are opaque numeric
   strings. Every capability that takes one declares
   `x-enum-from: twitch.search_channels` (search by name) or, where a narrower
   source exists, `twitch.list_followed_channels`.
4. **`game_id` is resolver-bound to `twitch.search_categories`.**
5. **"Me" is resolved at call time.** Capabilities that target the
   signed-in user (`update_channel_info`, `send_chat_message`,
   `get_chatters`, `create_poll`, `end_poll`, `create_prediction`,
   `end_prediction`, `list_subscribers`, `send_shoutout`) call
   `GET /helix/users` to resolve the signed-in user's ID. Never accept "me"
   as a parameter — the agent should not be able to act as a different user.
6. **Destructive ops carry `confirm: boolean`.** `create_clip`, `end_poll`,
   `end_prediction` — each requires `confirm=true` to execute. Listed in
   `required`. Following the platform-wide destructive-op convention.
7. **Cursor pagination.** Twitch returns `pagination.cursor`; surfaced as
   top-level `cursor` in responses and accepted as `after` parameter.
8. **`first` clamping per endpoint.** Most endpoints cap `first` at 100;
   `get_chatters` allows up to 1000. Defaults follow Twitch's documented
   defaults (20 most places, 100 for chatters and followed-streams).
9. **`drop_reason` from chat-send surfaces verbatim.** Per spec — agents
   want the reason (slow mode, sub-only, banned) rather than an opaque
   error.
10. **Response scrubbing.** `get_guest_star_settings` drops
   `browser_source_token`, which authorizes the channel's browser source
   URLs. No other capability output contains credential material. The
   `edit_url` from `create_clip` is the creator's legitimate handoff to
   finalize the clip, not a credential token in the scrubbing sense.

## Scope strategy

Per-capability OAuth scopes (Twitch's model). Each capability's
`required_scopes` lists the minimum needed. `twitch.get_me` and a few
other read endpoints work with the public OAuth login — no scope. See
the [scope table in the spec](../docs/twitch.md#scope-options-oauth-only)
for the full breakdown.

## Known follow-ups

1. **EventSub WebSocket.** Real-time follow/sub/cheer events live there,
   not in Helix. Out of scope: needs a live socket session.
2. **`broadcaster_id` allowlist resolver.** If operators want to pin
   shoutouts/chat sends to a fixed roster, a per-operator allowlist source
   for `broadcaster_id` could replace the open `search_channels` resolver.

See the "Not covered" table in [`../docs/twitch.md`](../docs/twitch.md) for
Helix areas excluded by auth type or deprecation.
