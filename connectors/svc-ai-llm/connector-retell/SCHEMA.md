# Retell AI Connector — Target Schema Spec

Target `parameter_schema` for every Retell capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Provider spec: [`../docs/retell.md`](../docs/retell.md)
- Provider docs: <https://docs.retellai.com/api-references>

## Design decisions (settled)

1. **No OAuth.** Auth is a single account-wide API key sent as
   `Authorization: Bearer <api_key>`. The key holder has full account power;
   per-agent / per-number scoping must be enforced at the permissioning layer.
2. **Resolver-bound id selectors everywhere.** `agent_id`, `voice_id`,
   `llm_id`, `phone_number`, and `call_id` bind to their list capability via
   `x-enum-from`. Operators narrow allowed values at the permissioning layer.
3. **E.164 numbers only.** `from_number`, `to_number`, and `phone_number` must
   start with `+` and a country code. Validated locally as `BAD_REQUEST` to
   fail fast before hitting the provider.
4. **Destructive ops require `confirm: true`.** Delete-agent, buy-phone-number,
   and delete-phone-number all gate behind `confirm: {type: boolean, enum:
   [true, false]}` and reject with `BAD_REQUEST` when missing.
5. **Cost containment is permission-layer.** Per-call ceilings (max minutes,
   allowed `to_number` patterns, batch size) are NOT encoded in schema — they
   are policy on top of these capabilities. The connector forwards faithfully.
6. **`response_engine`, `general_tools`, `states`, `metadata`, and
   `retell_llm_dynamic_variables` are passed through opaquely.** Their shape
   varies and is not load-bearing for permissioning.
7. **Streaming / realtime is out of scope.** `get_call` returns transcripts
   only after `call_status=ended`. Real-time signal lives on the agent's
   webhook (configured at agent-create time, observed outside the connector).
8. **Webhook secret is out of scope.** Retell webhook signatures use a
   per-agent secret managed in the dashboard; this connector does not list,
   create, or rotate it.

## Capability inventory

107 capabilities. The full list with HTTP endpoint, scope and destructive flag
lives in [`../docs/retell.md`](../docs/retell.md#capability-index). Areas:
voice agents and versions, chat agents and versions, Retell LLMs,
conversation flows and subflows, MCP tools, knowledge bases, voices, calls
(including live call control), chats and SMS, agent playground, phone
numbers, batch calls, contacts, connected apps, CRM, simulated tests, and
account info (concurrency, API key identity, exports).

List capabilities return `{<items_key>: [...], pagination_key, has_more}`.
Every id used as a URL path segment is rejected locally if it contains `/` or
is a dot-segment.

## Scope options

ClawBand groupings over one account-wide key. Only `retell:read` defaults on.

| Scope | Default | Capabilities |
|---|---|---|
| `retell:read` | true | every list/get/search, including contacts (PII), chats, app and CRM config, tests, export URLs and API key info |
| `retell:manage_agents` | false | agents, chat agents, versions, LLMs, flows, subflows, playground, tests |
| `retell:manage_knowledge_bases` | false | knowledge base create/delete, sources |
| `retell:place_calls` | false | phone/web/registered calls, live call control, end call, batch, chats, SMS |
| `retell:manage_call_records` | false | update/delete/re-analyse calls and chats |
| `retell:manage_phone_numbers` | false | buy/import/update/delete phone numbers |
| `retell:manage_voices` | false | add community voice |
| `retell:manage_contacts` | false | contact create/update/delete, analysis backfill |
| `retell:manage_integrations` | false | apps, CRM config, CRM sync, app auth test |

## Response scrubbing

- App responses (`get_app`, `list_apps`, `create_app`, `update_app`): only
  `type`, `client_id` and `username` survive in `auth_config`.
- `access_token` from `create_web_call` is a per-call browser token, not a
  management credential; it is the capability's purpose and is returned.
- `get_api_key_info` returns org and key names only, never key material.
- Recording and export URLs are presigned and time-limited.

## Excluded

- Voice cloning, asset upload, contact CSV import, knowledge base file
  sources: multipart binary uploads.
- Listen-live / take-over-live, monitor and LLM WebSockets: realtime media
  or WebSocket protocols.

## Platform gap flagged

`general_tools` inside `create_llm` is an opaque array of provider-specific
tool definitions (function-calling JSON Schemas). The policy editor cannot
constrain individual tools — operators must trust the tool set the agent
constructs. Flagged for the platform team when tool-level permissioning lands.

## Self-contained — no connector-to-connector dependency

Retell bundles its own carrier, STT, and TTS. Outbound calls require a
Retell-managed (or BYO Twilio) `from_number` provisioned **inside the
Retell account**; the connector never calls Twilio or another connector to
place a call. This sidesteps the current platform limitation that connectors
cannot express dependencies on other connectors.
