# WhatsApp Business Connector Spec

**Provider ID:** `whatsapp`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Send every WhatsApp message type (text, media, location, contacts, reactions, interactive buttons, lists, CTA URLs, flows, product and catalog messages, templates and Marketing Messages API templates), manage media, and administer the WhatsApp Business Account: phone numbers and registration, business profile, settings, conversational components, blocked users, QR codes, message templates and template groups, Flows, groups, webhook subscriptions, and analytics. Targets the **Meta Cloud API** and the WhatsApp Business Management API directly (not Twilio's WhatsApp surface — that's the `twilio` connector).

## Provider config

```go
"whatsapp": {
    ID:          "whatsapp",
    DisplayName: "WhatsApp Business",
    Description: "Send WhatsApp messages via the Cloud API",
    Category:    CategoryCommunication,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "access_token", HelpText: "Both values live in your WhatsApp Business app's API setup page in Meta for Developers.", DocURL: "https://developers.facebook.com/apps"},
        {Name: "phone_number_id", DocURL: "https://developers.facebook.com/apps"},
    },
},
```

## Auth setup (operator notes)

No platform setup. The user must:

1. Create a Meta for Developers app, add the **WhatsApp** product, and complete the WhatsApp Business account setup.
2. From **WhatsApp → API Setup**, copy:
   - The **access token** (use a **System User long-lived token** in production; temporary tokens expire in 24 h).
   - The **Phone Number ID** of the WhatsApp Business phone number (not the phone number itself).
3. Paste both into the Connect modal.
4. Add the recipient's phone number to the allowlist in API Setup (test mode), or complete Meta's business verification + app review (production).

## Capabilities

Meta Graph API — `https://graph.facebook.com/{api_version}` (defaults to `v20.0`; overridable via `params.api_version` or `credentials.api_version`).

| Capability | HTTP | Scope option | Destructive |
|---|---|---|---|
| `whatsapp.send_text` | `POST /{phone_number_id}/messages (text)` | `wa_send` | yes |
| `whatsapp.send_template` | `POST /{phone_number_id}/messages (template)` | `wa_send` | yes |
| `whatsapp.send_image` | `POST /{phone_number_id}/messages (image)` | `wa_send` | yes |
| `whatsapp.mark_read` | `POST /{phone_number_id}/messages (status read)` | `wa_send` | no |
| `whatsapp.upload_media` | `POST /{phone_number_id}/media (multipart)` | `wa_send` | no |
| `whatsapp.get_media_url` | `GET /{media_id}` | `wa_read` | no |
| `whatsapp.upload_file_handle` | `POST /{app_id}/uploads`, then `POST /upload:{session_id}` | `wa_manage` | yes |
| `whatsapp.get_business_profile` | `GET /{phone_number_id}/whatsapp_business_profile` | `wa_read` | no |
| `whatsapp.list_templates` | `GET /{waba_id}/message_templates` | `wa_read` | no |
| `whatsapp.send_audio` | `POST /{phone_number_id}/messages (audio)` | `wa_send` | yes |
| `whatsapp.send_video` | `POST /{phone_number_id}/messages (video)` | `wa_send` | yes |
| `whatsapp.send_document` | `POST /{phone_number_id}/messages (document)` | `wa_send` | yes |
| `whatsapp.send_sticker` | `POST /{phone_number_id}/messages (sticker)` | `wa_send` | yes |
| `whatsapp.send_location` | `POST /{phone_number_id}/messages (location)` | `wa_send` | yes |
| `whatsapp.send_contacts` | `POST /{phone_number_id}/messages (contacts)` | `wa_send` | yes |
| `whatsapp.send_reaction` | `POST /{phone_number_id}/messages (reaction)` | `wa_send` | yes |
| `whatsapp.send_reply_buttons` | `POST /{phone_number_id}/messages (interactive button)` | `wa_send` | yes |
| `whatsapp.send_list` | `POST /{phone_number_id}/messages (list)` | `wa_send` | yes |
| `whatsapp.send_cta_url` | `POST /{phone_number_id}/messages (cta_url)` | `wa_send` | yes |
| `whatsapp.send_location_request` | `POST /{phone_number_id}/messages (location_request)` | `wa_send` | yes |
| `whatsapp.send_flow` | `POST /{phone_number_id}/messages (interactive flow)` | `wa_send` | yes |
| `whatsapp.send_interactive` | `POST /{phone_number_id}/messages (interactive)` | `wa_send` | yes |
| `whatsapp.send_typing_indicator` | `POST /{phone_number_id}/messages (typing_indicator)` | `wa_send` | no |
| `whatsapp.send_marketing_template` | `POST /{phone_number_id}/marketing_messages` | `wa_send` | yes |
| `whatsapp.delete_media` | `DELETE /{media_id}` | `wa_send` | yes |
| `whatsapp.list_phone_numbers` | `GET /{waba_id}/phone_numbers` | `wa_account_read` | no |
| `whatsapp.add_phone_number` | `POST /{waba_id}/phone_numbers` | `wa_manage` | yes |
| `whatsapp.get_phone_number` | `GET /{phone_number_id}` | `wa_account_read` | no |
| `whatsapp.set_two_step_pin` | `POST /{phone_number_id}` | `wa_manage` | yes |
| `whatsapp.request_display_name_change` | `POST /{phone_number_id}` | `wa_manage` | yes |
| `whatsapp.set_phone_webhook_override` | `POST /{phone_number_id}` | `wa_manage` | yes |
| `whatsapp.request_verification_code` | `POST /{phone_number_id}/request_code` | `wa_manage` | yes |
| `whatsapp.verify_code` | `POST /{phone_number_id}/verify_code` | `wa_manage` | yes |
| `whatsapp.register_phone_number` | `POST /{phone_number_id}/register` | `wa_manage` | yes |
| `whatsapp.deregister_phone_number` | `POST /{phone_number_id}/deregister` | `wa_manage` | yes |
| `whatsapp.get_phone_settings` | `GET /{phone_number_id}/settings` | `wa_account_read` | no |
| `whatsapp.update_phone_settings` | `POST /{phone_number_id}/settings` | `wa_manage` | yes |
| `whatsapp.get_conversational_automation` | `GET /{phone_number_id}?fields=conversational_automation` | `wa_account_read` | no |
| `whatsapp.update_conversational_automation` | `POST /{phone_number_id}/conversational_automation` | `wa_manage` | yes |
| `whatsapp.update_business_profile` | `POST /{phone_number_id}/whatsapp_business_profile` | `wa_manage` | yes |
| `whatsapp.get_official_business_account` | `GET /{phone_number_id}/official_business_account` | `wa_account_read` | no |
| `whatsapp.request_official_business_account` | `POST /{phone_number_id}/official_business_account` | `wa_manage` | yes |
| `whatsapp.get_commerce_settings` | `GET /{phone_number_id}/whatsapp_commerce_settings` | `wa_account_read` | no |
| `whatsapp.update_commerce_settings` | `POST /{phone_number_id}/whatsapp_commerce_settings` | `wa_manage` | yes |
| `whatsapp.get_business_compliance_info` | `GET /{phone_number_id}/business_compliance_info` | `wa_account_read` | no |
| `whatsapp.update_business_compliance_info` | `POST /{phone_number_id}/business_compliance_info` | `wa_manage` | yes |
| `whatsapp.get_business_encryption` | `GET /{phone_number_id}/whatsapp_business_encryption` | `wa_account_read` | no |
| `whatsapp.set_business_public_key` | `POST /{phone_number_id}/whatsapp_business_encryption` | `wa_manage` | yes |
| `whatsapp.get_health_status` | `GET /{node_id}?fields=health_status` | `wa_account_read` | no |
| `whatsapp.get_call_permissions` | `GET /{phone_number_id}/call_permissions` | `wa_account_read` | no |
| `whatsapp.list_blocked_users` | `GET /{phone_number_id}/block_users` | `wa_account_read` | no |
| `whatsapp.block_users` | `POST /{phone_number_id}/block_users` | `wa_manage` | yes |
| `whatsapp.unblock_users` | `DELETE /{phone_number_id}/block_users` | `wa_manage` | yes |
| `whatsapp.list_qr_codes` | `GET /{phone_number_id}/message_qrdls` | `wa_account_read` | no |
| `whatsapp.get_qr_code` | `GET /{phone_number_id}/message_qrdls/{code}` | `wa_account_read` | no |
| `whatsapp.create_qr_code` | `POST /{phone_number_id}/message_qrdls` | `wa_manage` | yes |
| `whatsapp.update_qr_code` | `POST /{phone_number_id}/message_qrdls` | `wa_manage` | yes |
| `whatsapp.delete_qr_code` | `DELETE /{phone_number_id}/message_qrdls/{code}` | `wa_manage` | yes |
| `whatsapp.get_template` | `GET /{template_id}` | `wa_read` | no |
| `whatsapp.create_template` | `POST /{waba_id}/message_templates` | `wa_manage` | yes |
| `whatsapp.update_template` | `POST /{template_id}` | `wa_manage` | yes |
| `whatsapp.delete_template` | `DELETE /{waba_id}/message_templates` | `wa_manage` | yes |
| `whatsapp.compare_templates` | `GET /{template_id}/compare` | `wa_read` | no |
| `whatsapp.list_template_library` | `GET /message_template_library` | `wa_read` | no |
| `whatsapp.upsert_authentication_templates` | `POST /{waba_id}/upsert_message_templates` | `wa_manage` | yes |
| `whatsapp.migrate_templates` | `POST /{waba_id}/migrate_message_templates` | `wa_manage` | yes |
| `whatsapp.preview_authentication_templates` | `GET /{waba_id}/message_template_previews` | `wa_read` | no |
| `whatsapp.unpause_template` | `POST /{template_id}/unpause` | `wa_manage` | yes |
| `whatsapp.archive_templates` | `POST /{waba_id}/message_templates/archive` | `wa_manage` | yes |
| `whatsapp.unarchive_templates` | `POST /{waba_id}/message_templates/unarchive` | `wa_manage` | yes |
| `whatsapp.list_template_groups` | `GET /{waba_id}/template_groups` | `wa_read` | no |
| `whatsapp.create_template_group` | `POST /{waba_id}/template_groups` | `wa_manage` | yes |
| `whatsapp.get_template_group` | `GET /{template_group_id}` | `wa_read` | no |
| `whatsapp.update_template_group` | `POST /{template_group_id}` | `wa_manage` | yes |
| `whatsapp.delete_template_group` | `DELETE /{template_group_id}` | `wa_manage` | yes |
| `whatsapp.get_business_account` | `GET /{waba_id}` | `wa_account_read` | no |
| `whatsapp.update_business_account` | `POST /{waba_id}` | `wa_manage` | yes |
| `whatsapp.list_subscribed_apps` | `GET /{waba_id}/subscribed_apps` | `wa_account_read` | no |
| `whatsapp.subscribe_app` | `POST /{waba_id}/subscribed_apps` | `wa_manage` | yes |
| `whatsapp.unsubscribe_app` | `DELETE /{waba_id}/subscribed_apps` | `wa_manage` | yes |
| `whatsapp.list_product_catalogs` | `GET /{waba_id}/product_catalogs` | `wa_account_read` | no |
| `whatsapp.list_activities` | `GET /{waba_id}/activities` | `wa_account_read` | no |
| `whatsapp.list_schedules` | `GET /{waba_id}/schedules` | `wa_account_read` | no |
| `whatsapp.create_schedule` | `POST /{waba_id}/schedules` | `wa_send` | yes |
| `whatsapp.list_welcome_message_sequences` | `GET /{waba_id}/welcome_message_sequences` | `wa_account_read` | no |
| `whatsapp.create_welcome_message_sequence` | `POST /{waba_id}/welcome_message_sequences` | `wa_manage` | yes |
| `whatsapp.update_welcome_message_sequence` | `POST /{waba_id}/welcome_message_sequences (sequence_id)` | `wa_manage` | yes |
| `whatsapp.delete_welcome_message_sequence` | `DELETE /{waba_id}/welcome_message_sequences?sequence_id=` | `wa_manage` | yes |
| `whatsapp.list_message_history_events` | `GET /{message_history_id}/events` | `wa_account_read` | no |
| `whatsapp.get_bot` | `GET /{bot_id}` | `wa_account_read` | no |
| `whatsapp.get_messaging_analytics` | `GET /{waba_id}?fields=analytics...` | `wa_account_read` | no |
| `whatsapp.get_pricing_analytics` | `GET /{waba_id}?fields=pricing_analytics...` | `wa_account_read` | no |
| `whatsapp.get_call_analytics` | `GET /{waba_id}?fields=call_analytics...` | `wa_account_read` | no |
| `whatsapp.get_template_analytics` | `GET /{waba_id}/template_analytics` | `wa_account_read` | no |
| `whatsapp.get_template_group_analytics` | `GET /{waba_id}/template_group_analytics` | `wa_account_read` | no |
| `whatsapp.get_group_analytics` | `GET /{waba_id}/group_analytics` | `wa_account_read` | no |
| `whatsapp.list_payment_configurations` | `GET /{waba_id}/payment_configurations` | `wa_payments` | no |
| `whatsapp.get_payment_configuration` | `GET /{waba_id}/payment_configuration/{configuration_name}` | `wa_payments` | no |
| `whatsapp.create_payment_configuration` | `POST /{waba_id}/payment_configuration` | `wa_payments` | yes |
| `whatsapp.update_payment_configuration` | `POST /{waba_id}/payment_configuration/{configuration_name}` | `wa_payments` | yes |
| `whatsapp.generate_payment_oauth_link` | `POST /{waba_id}/generate_payment_configuration_oauth_link` | `wa_payments` | yes |
| `whatsapp.delete_payment_configuration` | `DELETE /{waba_id}/payment_configuration` | `wa_payments` | yes |
| `whatsapp.get_payment_status` | `GET /{phone_number_id}/payments/{configuration_name}/{reference_id}` | `wa_payments` | no |
| `whatsapp.refund_payment` | `POST /{phone_number_id}/payments_refund` | `wa_payments` | yes |
| `whatsapp.list_flows` | `GET /{waba_id}/flows` | `wa_account_read` | no |
| `whatsapp.create_flow` | `POST /{waba_id}/flows` | `wa_manage` | yes |
| `whatsapp.get_flow` | `GET /{flow_id}` | `wa_account_read` | no |
| `whatsapp.get_flow_metrics` | `GET /{flow_id}?fields=metric...` | `wa_account_read` | no |
| `whatsapp.update_flow_metadata` | `POST /{flow_id}` | `wa_manage` | yes |
| `whatsapp.update_flow_json` | `POST /{flow_id}/assets (multipart)` | `wa_manage` | yes |
| `whatsapp.list_flow_assets` | `GET /{flow_id}/assets` | `wa_account_read` | no |
| `whatsapp.publish_flow` | `POST /{flow_id}/publish` | `wa_manage` | yes |
| `whatsapp.deprecate_flow` | `POST /{flow_id}/deprecate` | `wa_manage` | yes |
| `whatsapp.delete_flow` | `DELETE /{flow_id}` | `wa_manage` | yes |
| `whatsapp.migrate_flows` | `POST /{waba_id}/migrate_flows` | `wa_manage` | yes |
| `whatsapp.create_group` | `POST /{phone_number_id}/groups` | `wa_groups` | yes |
| `whatsapp.list_groups` | `GET /{phone_number_id}/groups` | `wa_groups` | no |
| `whatsapp.get_group` | `GET /{group_id}` | `wa_groups` | no |
| `whatsapp.update_group` | `POST /{group_id}` | `wa_groups` | yes |
| `whatsapp.delete_group` | `DELETE /{group_id}` | `wa_groups` | yes |
| `whatsapp.get_group_invite_link` | `GET /{group_id}/invite_link` | `wa_groups` | no |
| `whatsapp.reset_group_invite_link` | `POST /{group_id}/invite_link` | `wa_groups` | yes |
| `whatsapp.delete_group_invite_link` | `DELETE /{group_id}/invite_link` | `wa_groups` | yes |
| `whatsapp.set_group_picture` | `POST /{group_id} (multipart file)` | `wa_groups` | yes |
| `whatsapp.remove_group_participants` | `DELETE /{group_id}/participants` | `wa_groups` | yes |
| `whatsapp.list_group_join_requests` | `GET /{group_id}/join_requests` | `wa_groups` | no |
| `whatsapp.approve_group_join_requests` | `POST /{group_id}/join_requests` | `wa_groups` | yes |
| `whatsapp.reject_group_join_requests` | `DELETE /{group_id}/join_requests` | `wa_groups` | yes |

Phone numbers are E.164 without the `+`. `send_template` requires a pre-approved template `name` and `language` (default `en_US`); `components` carries the per-template variables.

`list_templates` requires the WhatsApp Business Account (WABA) ID — distinct from `phone_number_id`. Supports `name`, `language`, `status` (`APPROVED`, `PENDING`, `REJECTED`), `category`, and cursor pagination via `limit`+`after`/`before`. Needs `whatsapp_business_management` permission on the token.

## Scope options

Meta uses its own permission model. Connector-local scope groupings for the operator UI:

| Scope | Default | Covers |
|---|---|---|
| `wa_send` | no | every `send_*` capability, `mark_read`, `send_typing_indicator`, `upload_media`, `delete_media`, `create_schedule` (template campaigns to an audience) |
| `wa_read` | yes | media URLs, business profile, and message template reads: templates, template library, comparisons, authentication previews and template groups |
| `wa_account_read` | no | phone numbers and their settings, WABA details, product catalogs, webhook apps, activity log, analytics, blocked users, call permissions, QR codes, Flows, campaign schedules, welcome message sequences, message history and bots |
| `wa_manage` | no | phone number registration and settings, profile, upload handles, conversational components, commerce and compliance settings, encryption key, blocked users, QR codes, templates, template groups, WABA settings, webhook subscriptions, welcome message sequences, Flows |
| `wa_payments` | no | payment configuration reads, create, data endpoint update, OAuth link regeneration and removal, payment status, order refunds |
| `wa_groups` | no | group list and details, invite link read, reset and deletion, create, update, delete, profile picture, participant removal, join request listing, approval and rejection |

The underlying Meta permissions are `whatsapp_business_messaging` (messages, media, groups, blocked users, Flows encryption key, call permissions, registration) and `whatsapp_business_management` (WABA, phone number metadata, templates, Flows, QR codes, analytics). `send_marketing_template` also needs `whatsapp_business_manage_events` and an onboarded Marketing Messages API account, and `list_product_catalogs` needs `catalog_management`. All are conferred by the system-user token at creation time; `required_scopes` on each capability names the permission it needs.

## Verify method

**Probe:** custom verify hook in the adapter (`WhatsAppAdapter.verify`, reported as `whatsapp.get_phone_number`) — `GET https://graph.facebook.com/{api_version}/{phone_number_id}?fields=verified_name,display_phone_number`. One request, no fallback. Confirms the token has access to the configured phone number (which is the credential operators actually rotate when they swap WhatsApp Business numbers).

**Credentials exercised:** the stored access token in `Authorization: Bearer` AND the stored `phone_number_id` (verify is the canonical check that the token still maps to the configured phone number — operators sometimes regenerate the token without re-checking the phone-number binding).

**Status mapping:**
- 200 with `verified_name` populated → `verified=true` (surface `display_phone_number` for the platform UI).
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect" (system-user token expired or app removed from the WABA).
- 403 → `INVALID_TOKEN` (token valid but the phone number was reassigned to a different app).
- 404 → `UPSTREAM_ERROR` (the SDK maps a 404 to `NOT_FOUND`; verify reports it as an upstream error) — usually an operator typo in `phone_number_id` at connect time.
- 429 → `RATE_LIMITED` (transient; Meta returns `X-Business-Use-Case-Usage`).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** every public messaging capability needs the phone number ID, so verify is the right place to bind it. No new capability needed.

## Provider notes

- **24-hour customer service window.** WhatsApp only permits **template messages** outside the 24 h window since the recipient's last inbound message. Inside the window, freeform text/image is allowed. The adapter does not enforce this — Meta returns `131047` if you violate it.
- **Templates must be pre-approved.** Submit and approve templates in WhatsApp Manager before referencing them; `template_name` is the approved template's name.
- **Token longevity.** The token shown in API Setup is short-lived (~24 h). Production deployments must mint a **system user permanent token** in Meta Business Settings.
- **`phone_number_id` is not the phone number.** It's a Meta-internal ID (numeric string). Both the credential and per-call `params.phone_number_id` are accepted; per-call overrides the credential.
- **`api_version` overridable.** Defaults to `v20.0`; Meta deprecates versions on a ~2-year cycle.
- **Allowlist in test mode.** Until business verification + app review pass, only allowlisted recipient numbers can receive messages. Surface this in the UX.
- **Media uploads.** `upload_media` takes base64-encoded bytes; the adapter handcrafts a multipart body with boundary `----constellationboundary`. Returned `media_id` is short-lived (~30 days).
- **Upload handles.** `upload_file_handle` runs the Resumable Upload API in one call: it opens a session on `/{app_id}/uploads` and sends all bytes at `file_offset: 0` with an `Authorization: OAuth` header. The session ID (`upload:...`, often with a `?sig=` suffix) is sent back unchanged. The returned `handle` goes into `update_business_profile.profile_picture_handle` or a template header `example.header_handle`. The app ID must be the app that issued the token.
- **Pricing per conversation.** Meta bills per 24-hour "conversation" by category (utility, marketing, authentication, service) — not per message.

- **WABA ID.** WABA-level capabilities (phone numbers, templates, Flows, analytics, subscriptions) read `params.waba_id`, then `credentials.waba_id`. `subscribe_app` and `unsubscribe_app` require it in params so the target account is always explicit.
- **Path safety.** IDs placed in the URL path (`phone_number_id`, `waba_id`, `media_id`, template, flow, group and QR code IDs) must match `[A-Za-z0-9_.:=-]+`, and `api_version` must look like `v20.0`. Anything else is rejected with `BAD_REQUEST` before a request is sent.
- **Scrubbing.** `get_phone_settings` drops SIP server `password` values, and the `include_sip_credentials` query flag is not exposed.
- **Idempotency.** The Cloud API has no idempotency key. Retries of a send can deliver twice; the SDK only retries on 429 and 5xx.
- **Groups.** Group sends use the normal `send_*` capabilities with `recipient_type: group` and the group ID as `to`. Group creation returns the group ID; the invite link arrives on the `group_lifecycle_update` webhook or through `get_group_invite_link`.
- **Campaign schedules.** `create_schedule` maps `template_id` to `hsm_id` and the phone number ID (param or credential) to `waba_cs_id`. `audience_id` comes from Meta Ads Manager.
- **Welcome message sequences.** The API stores the sequence as a JSON string. The adapter builds it from `text`, `prefilled_message` and `ice_breakers` and decodes it again in `list_welcome_message_sequences`. Updating any content field replaces the whole sequence, so pass all content fields together.
- **Payments (India).** Payment configurations, payment lookup and refunds are the Payments API for India. Brazil and Mexico payments run only through `order_details` and `order_status` interactive messages, which `send_interactive` covers. Order IDs and configuration names go in the URL path, so they must match the path-safe pattern below. `refund_payment` sends `amount` in INR with offset 100. Meta has no idempotency key for refunds: every call starts a new refund. The adapter sends a refund once and never retries it; a 5xx or network error comes back as a non-retryable `UPSTREAM_ERROR`, so check `get_payment_status` before trying again.
- **Analytics.** `conversation_analytics` is not exposed: Meta removes it on 2026-11-01. Use `get_pricing_analytics`. Template analytics need `update_business_account` with `enable_template_insights` first.

## Not covered

- **Calling signaling** (`POST /{phone_number_id}/calls`): needs a live WebRTC/SDP media stack. Call settings and call permissions are covered.
- **Media download** (`GET {media_url}`): binary payload. `get_media_url` returns the short-lived CDN URL instead.
- **Partner and Business-ID surfaces**: client and owned WABAs, pre-verified numbers, extended credits, assigned users, Multi-Partner Solutions, billing migration and Embedded Signup. They need `business_management`, a Business ID or partner status this connector does not hold.
- **Duplicate nodes**: `GET /{whatsapp_account_number_id}` and `GET/POST /{whatsapp_business_profile_id}` return the same data as `get_phone_number` and `get/update_business_profile`, and no API hands out those IDs separately.
- **Adding group participants** (`POST /{group_id}/participants`): the groups guide says businesses cannot add participants directly; people join through the invite link.
