# Resend Connector Spec

**Provider ID:** `resend`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowAPIKey`
**Mission-fit (V/E/M):** V=3 E=5 M=4 (Σ=12) — transactional email; distinct from Gmail (inbox) — agents send templated/programmatic mail
**Status:** Spec draft — 2026-05-29

## Summary
Send transactional and broadcast email through Resend, manage sending domains, audiences (subscriber lists), contacts within audiences, broadcasts (campaigns), and inspect deliverability events. This is the "developer-friendly transactional email" lane — distinct from Gmail (personal inbox) and SendGrid (incumbent). The agent uses it to notify users, send receipts, run small drip campaigns, and triage deliverability.

## Provider config

```go
"resend": {
    ID:          "resend",
    DisplayName: "Resend",
    Description: "Send transactional and broadcast email; manage domains, audiences, and contacts",
    Category:    CategoryCommunication,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:        "api_key",
            Label:       "API key",
            Secret:      true,
            HelpText:    "Create a key under API Keys. Use 'Sending access' if the agent only needs to send mail; 'Full access' if it should manage domains/audiences. Keys start with re_.",
            DocURL:      "https://resend.com/api-keys",
            FormatRegex: `^re_[A-Za-z0-9_]+$`,
        },
    },
},
```

## Auth setup (operator notes)

1. Sign in at https://resend.com and go to **API Keys**.
2. Click **Create API Key**. Choose:
   - **Sending access** — only `send_email` and `send_batch` work, plus the inbox reply, forward, create-draft, and send-draft calls. Every other call returns `401 restricted_api_key`. Cheapest blast radius.
   - **Full access** — required for `domains.*`, `audiences.*`, `contacts.*`, `broadcasts.*`.
3. Copy the key (starts with `re_`); Resend only shows it once.
4. Paste the key when `sat auth` asks for it.
5. Key access and Constellation scopes are separate. Key access is what Resend lets the key do; scopes (see Scope options below) are what the operator lets the agent do. For example, a Sending key can create inbox drafts, but `create_inbox_draft` sits in the `resend_inboxes` scope, not `resend_inbox_send`.
6. **Verify a sending domain first.** Resend won't deliver mail from an unverified `from` address. The operator needs to add SPF/DKIM/DMARC records at their DNS provider (the connector exposes `list_domains` so the agent can read the current status).

## Capabilities

Base URL: `https://api.resend.com`. All calls authenticate with `Authorization: Bearer {api_key}`. List endpoints take optional `limit` / `after` / `before` cursor params. Resolver-bound IDs: `domain_id` -> `list_domains`, `audience_id` -> `list_audiences`, `broadcast_id` -> `list_broadcasts`, `segment_id` -> `list_segments`, `topic_id` -> `list_topics`, `template_id` -> `list_templates`, `webhook_id` -> `list_webhooks`, `contact_id` (new capabilities) -> `list_contacts`, `property_id` -> `list_contact_properties`, `automation_id` -> `list_automations`, `event` -> `list_events`, `api_key_id` -> `list_api_keys`, `grant_id` -> `list_oauth_grants`, `inbox_id` -> `list_inboxes`. Child IDs (`attachment_id`, webhook `event_id`, `run_id`, inbox `label_id`, `thread_id`, thread `email_id`, `draft_id`) resolve against their parent with `x-enum-depends-on`.

| Name | Description | Key access | Params | Destructive |
|---|---|---|---|---|
| `resend.list_domains` | List sending domains and their verification status. Resolver feed for every domain_id parameter. | Full | limit, after, before | no |
| `resend.get_domain` | Get one domain with DNS record state | Full | domain_id* | no |
| `resend.create_domain` | Register a new sending domain. The operator still needs to publish the returned DNS records before sends will succeed. | Full | name*, region, custom_return_path, open_tracking, click_tracking, tls, capabilities, tracking_subdomain | yes |
| `resend.verify_domain` | Re-trigger DNS verification | Full | domain_id* | yes |
| `resend.send_email` | Send a single transactional email. The from-address's domain must be a verified sending domain (see list_domains). | Sending or Full | from, to*, cc, bcc, reply_to, subject, html, text, headers, tags, attachments, scheduled_at, template, topic_id, idempotency_key | yes |
| `resend.send_batch` | Send up to 100 emails in one call (transactional fan-out). | Sending or Full | emails*, idempotency_key | yes |
| `resend.get_email` | Look up a sent email by ID (includes `last_event`) | Full | email_id* | no |
| `resend.cancel_scheduled_email` | Cancel a scheduled send before it fires | Full | email_id* | yes |
| `resend.list_audiences` | List audiences (subscriber lists) | Full | — | no |
| `resend.create_audience` | Create a new audience | Full | name* | yes |
| `resend.list_contacts` | List contacts, optionally limited to one legacy audience. Resolver feed for contact_id. | Full | audience_id, limit, after, before | no |
| `resend.create_contact` | Create a contact, optionally inside a legacy audience. | Full | audience_id, email*, first_name, last_name, unsubscribed, properties, segment_ids, topics | yes |
| `resend.update_contact` | Update or unsubscribe a contact. | Full | audience_id, contact_id*, email, first_name, last_name, unsubscribed, properties | yes |
| `resend.delete_contact` | Delete a contact, globally or from one audience. | Full | audience_id, contact_id* | yes |
| `resend.list_broadcasts` | List broadcasts (campaigns). Resolver feed for broadcast_id. | Full | limit, after, before | no |
| `resend.create_broadcast` | Create a broadcast targeting a segment (or legacy audience). Set send to true to send it right away. | Full | segment_id, audience_id, from*, subject*, html, text, name, reply_to, preview_text, topic_id, send, scheduled_at | yes |
| `resend.send_broadcast` | Send (or schedule) a draft broadcast | Full | broadcast_id*, scheduled_at | yes |
| `resend.list_api_keys` | List API keys on the account (read-only). Returns IDs and names only; secret values are scrubbed. | Full | limit, after, before | no |
| `resend.update_domain` | Change tracking, TLS, or send/receive settings on a domain. | Full | domain_id*, open_tracking, click_tracking, tls, capabilities, tracking_subdomain | yes |
| `resend.delete_domain` | Delete a sending domain. Sends from it stop working. | Full | domain_id* | yes |
| `resend.claim_domain` | Start claiming a domain another Resend account verified. Returns a TXT record to publish. | Full | name*, region, custom_return_path, open_tracking, click_tracking, tracking_subdomain | yes |
| `resend.get_domain_claim` | Check the status of a domain claim and its TXT record. | Full | domain_id* | no |
| `resend.verify_domain_claim` | Verify the claim TXT record and move the domain to this account. | Full | domain_id* | yes |
| `resend.list_emails` | List sent emails, newest first. Resolver feed for email_id. | Full | limit, after, before | no |
| `resend.update_email` | Reschedule a scheduled email. | Full | email_id*, scheduled_at* | yes |
| `resend.share_email` | Create a public link to view a sent or received email. Anyone with the link can read it until it expires. | Full | email_id*, expires_in | yes |
| `resend.list_email_attachments` | List attachments of a sent email with short-lived download URLs. | Full | email_id*, limit, after, before | no |
| `resend.get_email_attachment` | Get one attachment of a sent email, including its download URL. | Full | email_id*, attachment_id* | no |
| `resend.get_email_metrics` | Get delivery, open, click, and bounce metrics over a date range, optionally broken down. | Full | start_date, end_date, timezone, granularity, metrics, dimensions, domain_ids, email_ids, broadcast_ids | no |
| `resend.list_received_emails` | List inbound emails received on your domains. | Full | limit, after, before | no |
| `resend.get_received_email` | Get one received email with its body, headers, and attachment list. | Full | email_id* | no |
| `resend.list_received_email_attachments` | List attachments of a received email with download URLs. | Full | email_id*, limit, after, before | no |
| `resend.get_received_email_attachment` | Get one attachment of a received email, including its download URL. | Full | email_id*, attachment_id* | no |
| `resend.get_contact` | Get one contact with its custom properties. | Full | contact_id* | no |
| `resend.list_contact_segments` | List the segments a contact belongs to. | Full | contact_id*, limit, after, before | no |
| `resend.add_contact_to_segment` | Add a contact to a segment. | Full | contact_id*, segment_id* | yes |
| `resend.remove_contact_from_segment` | Remove a contact from a segment. The contact itself is kept. | Full | contact_id*, segment_id* | yes |
| `resend.list_contact_topics` | List a contact's topic subscriptions (opt_in or opt_out). | Full | contact_id*, limit, after, before | no |
| `resend.update_contact_topics` | Opt a contact in or out of topics. | Full | contact_id*, topics* | yes |
| `resend.create_contact_import` | Bulk import contacts from CSV text. Runs async; poll get_contact_import. | Full | csv*, column_map, on_conflict, segment_ids, topics | yes |
| `resend.list_contact_imports` | List contact import jobs and their counts. | Full | status, limit, after, before | no |
| `resend.get_contact_import` | Get the status and created/updated/failed counts of an import. | Full | import_id* | no |
| `resend.list_contact_properties` | List custom contact properties. Resolver feed for property_id. | Full | limit, after, before | no |
| `resend.get_contact_property` | Get one custom contact property. | Full | property_id* | no |
| `resend.create_contact_property` | Define a custom contact property usable in templates and segments. | Full | key*, type*, fallback_value | yes |
| `resend.update_contact_property` | Change the fallback value of a custom contact property. | Full | property_id*, fallback_value* | yes |
| `resend.delete_contact_property` | Delete a custom contact property and its values on every contact. | Full | property_id* | yes |
| `resend.list_segments` | List contact segments. Resolver feed for segment_id. | Full | limit, after, before | no |
| `resend.get_segment` | Get one segment with its filter. | Full | segment_id* | no |
| `resend.create_segment` | Create a contact segment. | Full | name*, audience_id, filter | yes |
| `resend.update_segment` | Rename a segment. | Full | segment_id*, name* | yes |
| `resend.delete_segment` | Delete a segment. Its contacts are kept. | Full | segment_id* | yes |
| `resend.list_segment_contacts` | List the contacts in a segment. | Full | segment_id*, limit, after, before | no |
| `resend.list_topics` | List subscription topics. Resolver feed for topic_id. | Full | limit, after, before | no |
| `resend.get_topic` | Get one subscription topic. | Full | topic_id* | no |
| `resend.create_topic` | Create a subscription topic contacts can opt in or out of. | Full | name*, default_subscription*, description, visibility | yes |
| `resend.update_topic` | Update a topic's name, description, or visibility. | Full | topic_id*, name, description, visibility | yes |
| `resend.delete_topic` | Delete a subscription topic. | Full | topic_id* | yes |
| `resend.get_broadcast` | Get one broadcast with its content and send status. | Full | broadcast_id* | no |
| `resend.update_broadcast` | Edit a draft broadcast. | Full | broadcast_id*, name, segment_id, audience_id, from, subject, reply_to, preview_text, html, text, topic_id | yes |
| `resend.delete_broadcast` | Delete a draft broadcast. | Full | broadcast_id* | yes |
| `resend.cancel_broadcast` | Cancel a scheduled broadcast before it sends. | Full | broadcast_id* | yes |
| `resend.duplicate_broadcast` | Copy a broadcast into a new draft. | Full | broadcast_id* | yes |
| `resend.list_broadcast_recipients` | List recipients of a sent broadcast by event, e.g. who opened or bounced. | Full | broadcast_id*, type*, email, bounce_type, limit, after, before | no |
| `resend.list_broadcast_clicked_links` | List links clicked in a broadcast with total and unique clicks. | Full | broadcast_id*, limit, after, before | no |
| `resend.list_templates` | List email templates. Resolver feed for template_id. | Full | limit, after, before | no |
| `resend.get_template` | Get one template with its HTML and variables. | Full | template_id* | no |
| `resend.create_template` | Create a draft email template. Publish it before sending with it. | Full | name*, alias, from, subject, reply_to, html*, text, variables | yes |
| `resend.update_template` | Edit a template. Changes stay as a draft until published. | Full | template_id*, name, alias, from, subject, reply_to, html, text, variables | yes |
| `resend.delete_template` | Delete a template. | Full | template_id* | yes |
| `resend.publish_template` | Publish the current draft of a template so sends use it. | Full | template_id* | yes |
| `resend.duplicate_template` | Copy a template into a new draft. | Full | template_id* | yes |
| `resend.list_webhooks` | List delivery-event webhook subscriptions | Full | limit, after, before | no |
| `resend.get_webhook` | Get one webhook endpoint. The signing secret is scrubbed. | Full | webhook_id* | no |
| `resend.create_webhook` | Create a webhook subscription | Full | endpoint_url*, events* | yes |
| `resend.update_webhook` | Update a webhook subscription | Full | webhook_id*, endpoint_url, events, status | yes |
| `resend.delete_webhook` | Delete a webhook subscription | Full | webhook_id* | yes |
| `resend.rotate_webhook_signing_secret` | Rotate a webhook's signing secret. The new secret is scrubbed; read it in the dashboard. | Full | webhook_id* | yes |
| `resend.list_webhook_events` | List events sent to a webhook and their delivery status. | Full | webhook_id*, limit, after | no |
| `resend.get_webhook_event` | Get one webhook event with its payload and next retry time. | Full | webhook_id*, event_id* | no |
| `resend.replay_webhook_event` | Deliver a webhook event to the endpoint again. | Full | webhook_id*, event_id* | yes |
| `resend.list_webhook_event_attempts` | List delivery attempts for a webhook event with HTTP status codes. | Full | webhook_id*, event_id*, limit, after | no |
| `resend.list_suppressions` | List suppressed addresses Resend will not send to. | Full | origin, limit, after, before | no |
| `resend.get_suppression` | Check whether an address is suppressed and why. | Full | suppression* | no |
| `resend.add_suppression` | Suppress an address so Resend stops sending to it. | Full | email* | yes |
| `resend.remove_suppression` | Remove an address from the suppression list so sends resume. | Full | suppression* | yes |
| `resend.add_suppressions_batch` | Suppress many addresses in one call. | Full | emails* | yes |
| `resend.remove_suppressions_batch` | Unsuppress many addresses or suppression IDs in one call. | Full | emails, ids | yes |
| `resend.list_logs` | List recent API requests made with this account's keys. | Full | limit, after, before | no |
| `resend.get_log` | Get one API request log with request and response bodies (secrets scrubbed). | Full | log_id* | no |
| `resend.get_usage` | Get plan usage and limits for emails, contacts, domains, and rate limits. | Full | — | no |
| `resend.list_automations` | List automations. Resolver feed for automation_id. | Full | status, limit, after, before | no |
| `resend.get_automation` | Get one automation with its steps and connections. | Full | automation_id* | no |
| `resend.create_automation` | Create an automation workflow. It starts disabled unless status is enabled. | Full | name*, status, steps*, connections | yes |
| `resend.update_automation` | Rename, enable, disable, or replace the steps of an automation. | Full | automation_id*, name, status, steps, connections | yes |
| `resend.delete_automation` | Delete an automation. | Full | automation_id* | yes |
| `resend.duplicate_automation` | Copy an automation into a new disabled automation. | Full | automation_id* | yes |
| `resend.stop_automation` | Stop an automation and its in-flight runs. | Full | automation_id* | yes |
| `resend.list_automation_runs` | List runs of an automation. | Full | automation_id*, status, limit, after, before | no |
| `resend.get_automation_run` | Get one automation run with per-step status, output, and errors. | Full | automation_id*, run_id* | no |
| `resend.list_events` | List custom event definitions. Resolver feed for event. | Full | limit, after, before | no |
| `resend.get_event` | Get one custom event definition and its payload schema. | Full | event* | no |
| `resend.create_event` | Define a custom event that can trigger automations. | Full | name*, schema | yes |
| `resend.update_event` | Replace the payload schema of a custom event. | Full | event*, schema* | yes |
| `resend.delete_event` | Delete a custom event definition. | Full | event* | yes |
| `resend.send_event` | Record an event for a contact, which can start automations that email them. | Full | event*, contact_id, email, payload | yes |
| `resend.update_api_key` | Rename an API key. | Full | api_key_id*, name* | yes |
| `resend.delete_api_key` | Revoke an API key. Anything using it stops working. | Full | api_key_id* | yes |
| `resend.list_oauth_grants` | List third-party apps granted OAuth access to the account. | Full | limit, after, before | no |
| `resend.revoke_oauth_grant` | Revoke a third-party app's OAuth access to the account. | Full | grant_id* | yes |
| `resend.get_segment_metrics` | Get contact, subscriber, and unsubscriber counts for the account or per segment. Private beta upstream. | Full | metrics, dimensions, segment_ids | no |
| `resend.list_inboxes` | List inboxes, newest first. Resolver feed for inbox_id. | Full | limit, after, before | no |
| `resend.get_inbox` | Get one inbox with its address, sender name, and unread count. | Full | inbox_id* | no |
| `resend.create_inbox` | Create an inbox that sends and receives at an address on one of your domains. | Full | email_address*, name, from_name, forwarding | yes |
| `resend.update_inbox` | Change an inbox's internal name or the sender name recipients see. | Full | inbox_id*, name, from_name | yes |
| `resend.delete_inbox` | Delete an inbox and stop receiving mail at its address. | Full | inbox_id* | yes |
| `resend.get_inbox_agent` | Get the AI agent settings of an inbox: instructions, tone, and actions. | Full | inbox_id* | no |
| `resend.update_inbox_agent` | Change the AI agent settings of an inbox. Omitted fields keep their value. | Full | inbox_id*, instructions, tone, actions | yes |
| `resend.list_inbox_labels` | List the labels of an inbox. Resolver feed for label_id. | Full | inbox_id* | no |
| `resend.create_inbox_label` | Create a colored label for tagging threads in an inbox. | Full | inbox_id*, name*, color | yes |
| `resend.update_inbox_label` | Rename or recolor an inbox label. | Full | inbox_id*, label_id*, name, color | yes |
| `resend.delete_inbox_label` | Delete an inbox label and take it off every thread. | Full | inbox_id*, label_id* | yes |
| `resend.list_inbox_threads` | List conversation threads in an inbox, most recently active first. Resolver feed for thread_id. | Full | inbox_id*, folders, labels, read, limit, after, before | no |
| `resend.search_inbox_threads` | Search inbox threads by text, sender, recipient, attachment, or date. All filters must match. | Full | inbox_id*, query, from, to, cc, bcc, has_attachment, start_date, end_date, folders, labels, read, limit, after, before | no |
| `resend.get_inbox_thread` | Get a thread summary: subject, folder, labels, and read state. | Full | inbox_id*, thread_id* | no |
| `resend.update_inbox_thread` | Mark a thread read or unread, or move it to another folder. | Full | inbox_id*, thread_id*, read, folder | yes |
| `resend.delete_inbox_thread` | Move a thread to trash. It is deleted after 30 days unless moved back out. | Full | inbox_id*, thread_id* | yes |
| `resend.add_inbox_thread_labels` | Apply labels to a thread. Labels already on it stay. | Full | inbox_id*, thread_id*, labels* | yes |
| `resend.set_inbox_thread_labels` | Replace all labels on a thread with the given set. An empty list clears them. | Full | inbox_id*, thread_id*, labels* | yes |
| `resend.remove_inbox_thread_label` | Take one label off a thread. The label itself is kept. | Full | inbox_id*, thread_id*, label_id* | yes |
| `resend.list_inbox_thread_emails` | List the emails in a thread, oldest first, with bodies. Resolver feed for email_id. | Full | inbox_id*, thread_id*, limit, after, before | no |
| `resend.get_inbox_thread_email` | Get one email in a thread with its body and attachment list. | Full | inbox_id*, thread_id*, email_id* | no |
| `resend.reply_inbox_thread_email` | Send a reply to an email in a thread right away, from the inbox address. Recipients come from the original. | Sending or Full | inbox_id*, thread_id*, email_id*, html, text, reply_all, cc, bcc, subject, attachments, headers, idempotency_key* | yes |
| `resend.forward_inbox_thread_email` | Forward an email in a thread right away, from the inbox address, with its original attachments. | Sending or Full | inbox_id*, thread_id*, email_id*, to*, cc, bcc, html, text, subject, attachments, headers, idempotency_key* | yes |
| `resend.list_inbox_drafts` | List unsent drafts in an inbox, most recently updated first. Resolver feed for draft_id. | Full | inbox_id*, limit, after, before | no |
| `resend.create_inbox_draft` | Save an unsent draft, either a new thread or a reply in an existing one. Nothing is sent. | Sending or Full | inbox_id*, to, cc, bcc, subject, html, text, attachments, thread_id, reply_to_email_id, idempotency_key | yes |
| `resend.get_inbox_draft` | Get one draft with its recipients, body, and attachments. | Full | inbox_id*, draft_id* | no |
| `resend.update_inbox_draft` | Edit an unsent draft. Setting html or text replaces the whole body; null clears a field. | Full | inbox_id*, draft_id*, to, cc, bcc, subject, html, text, attachments | yes |
| `resend.delete_inbox_draft` | Discard an unsent draft. | Full | inbox_id*, draft_id* | yes |
| `resend.send_inbox_draft` | Send a draft from the inbox address. Needs a to recipient and an html or text body. | Sending or Full | inbox_id*, draft_id*, headers, idempotency_key* | yes |

\* required

Per-capability HTTP details:

### `resend.list_domains`
- **Description:** Resolver feed for sending domains and their verification status.
- **HTTP:** `GET https://api.resend.com/domains`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Returns:** `{ data: [{id, name, status, region, created_at, records: [{record, name, type, value, status}]}] }`

### `resend.get_domain`
- **Description:** Fetch one domain plus its DNS record state (handy for "why won't my email send" triage).
- **HTTP:** `GET https://api.resend.com/domains/{id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "domain_id": {
        "type": "string",
        "x-enum-from": "resend.list_domains",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name"
      }
    },
    "required": ["domain_id"]
  }
  ```
- **Returns:** `{ id, name, status, records: [...], region }`

### `resend.create_domain`
- **Description:** Register a new sending domain (the operator still needs to publish DNS records — surfaced in the response).
- **HTTP:** `POST https://api.resend.com/domains`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "name": {"type": "string", "description": "FQDN, e.g. mail.example.com"},
      "region": {"type": "string", "enum": ["us-east-1", "eu-west-1", "sa-east-1", "ap-northeast-1"], "default": "us-east-1"}
    },
    "required": ["name"]
  }
  ```
- **Returns:** `{ id, name, status, records: [{record, name, type, value, ttl}], region }`

### `resend.verify_domain`
- **Description:** Re-trigger DNS verification after the operator publishes records.
- **HTTP:** `POST https://api.resend.com/domains/{id}/verify`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "domain_id": {
        "type": "string",
        "x-enum-from": "resend.list_domains",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name"
      }
    },
    "required": ["domain_id"]
  }
  ```
- **Returns:** `{ id, status }`

### `resend.send_email`
- **Description:** Send a single transactional email.
- **HTTP:** `POST https://api.resend.com/emails`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "from": {
        "type": "string",
        "description": "RFC 5322 address; the local part is free, the domain must be a verified sending domain. e.g. 'Acme <hello@mail.acme.com>'"
      },
      "to": {"type": "array", "items": {"type": "string", "format": "email"}, "minItems": 1, "maxItems": 50},
      "cc": {"type": "array", "items": {"type": "string", "format": "email"}, "maxItems": 50},
      "bcc": {"type": "array", "items": {"type": "string", "format": "email"}, "maxItems": 50},
      "reply_to": {"type": "array", "items": {"type": "string", "format": "email"}},
      "subject": {"type": "string", "maxLength": 998},
      "html": {"type": "string", "description": "HTML body; mutually optional with text"},
      "text": {"type": "string", "description": "Plain text body; mutually optional with html"},
      "headers": {"type": "object", "additionalProperties": {"type": "string"}},
      "tags": {"type": "array", "items": {"type": "object", "properties": {"name": {"type": "string"}, "value": {"type": "string"}}}},
      "attachments": {"type": "array", "items": {"type": "object", "properties": {"filename": {"type": "string"}, "content": {"type": "string", "description": "Base64-encoded"}, "content_type": {"type": "string"}, "path": {"type": "string", "format": "uri", "description": "Alternative to content"}, "content_id": {"type": "string", "description": "cid for inline images"}}}, "maxItems": 40},
      "scheduled_at": {"type": "string", "format": "date-time", "description": "Schedule send up to 30 days out"},
      "template": {"type": "object", "properties": {"id": {"type": "string"}, "variables": {"type": "object"}}, "required": ["id"]},
      "topic_id": {"type": "string"},
      "idempotency_key": {"type": "string", "maxLength": 256}
    },
    "required": ["to"],
    "anyOf": [
      {"required": ["from", "subject"], "not": {"required": ["template"]}, "anyOf": [{"required": ["html"]}, {"required": ["text"]}]},
      {"required": ["template"], "not": {"anyOf": [{"required": ["html"]}, {"required": ["text"]}]}}
    ]
  }
  ```
- **Returns:** `{ id }`

### `resend.send_batch`
- **Description:** Send up to 100 emails in one call (transactional fan-out).
- **HTTP:** `POST https://api.resend.com/emails/batch`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "emails": {
        "type": "array",
        "minItems": 1,
        "maxItems": 100,
        "items": {
          "type": "object",
          "properties": {
            "from": {"type": "string"},
            "to": {"type": "array", "items": {"type": "string", "format": "email"}},
            "subject": {"type": "string"},
            "html": {"type": "string"},
            "text": {"type": "string"},
            "headers": {"type": "object"},
            "tags": {"type": "array"}
          },
          "required": ["from", "to", "subject"]
        }
      }
    },
    "required": ["emails"]
  }
  ```
- **Returns:** `{ data: [{id}, ...] }`

### `resend.get_email`
- **Description:** Look up a sent email by ID; includes deliverability state.
- **HTTP:** `GET https://api.resend.com/emails/{id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "email_id": {"type": "string", "description": "ID returned from send_email"}
    },
    "required": ["email_id"]
  }
  ```
- **Returns:** `{ id, from, to, subject, last_event, created_at, scheduled_at }`

### `resend.cancel_scheduled_email`
- **Description:** Cancel a scheduled send before it fires.
- **HTTP:** `POST https://api.resend.com/emails/{id}/cancel`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "email_id": {"type": "string"}
    },
    "required": ["email_id"]
  }
  ```
- **Returns:** `{ id, status }`

### `resend.list_audiences`
- **Description:** Resolver feed for audience (subscriber list) IDs.
- **HTTP:** `GET https://api.resend.com/audiences`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Returns:** `{ data: [{id, name, created_at}] }`

### `resend.create_audience`
- **Description:** Create a new audience.
- **HTTP:** `POST https://api.resend.com/audiences`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "name": {"type": "string"}
    },
    "required": ["name"]
  }
  ```
- **Returns:** `{ id, name }`

### `resend.list_contacts`
- **Description:** List contacts in an audience.
- **HTTP:** `GET https://api.resend.com/audiences/{audience_id}/contacts`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "audience_id": {
        "type": "string",
        "x-enum-from": "resend.list_audiences",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name"
      }
    },
    "required": ["audience_id"]
  }
  ```
- **Returns:** `{ data: [{id, email, first_name, last_name, unsubscribed, created_at}] }`

### `resend.create_contact`
- **Description:** Add a contact to an audience.
- **HTTP:** `POST https://api.resend.com/audiences/{audience_id}/contacts`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "audience_id": {
        "type": "string",
        "x-enum-from": "resend.list_audiences",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name"
      },
      "email": {"type": "string", "format": "email"},
      "first_name": {"type": "string"},
      "last_name": {"type": "string"},
      "unsubscribed": {"type": "boolean", "default": false}
    },
    "required": ["audience_id", "email"]
  }
  ```
- **Returns:** `{ id, email }`

### `resend.update_contact`
- **Description:** Update or unsubscribe a contact.
- **HTTP:** `PATCH https://api.resend.com/audiences/{audience_id}/contacts/{id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "audience_id": {
        "type": "string",
        "x-enum-from": "resend.list_audiences",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name"
      },
      "contact_id": {"type": "string", "description": "Contact ID or email"},
      "first_name": {"type": "string"},
      "last_name": {"type": "string"},
      "unsubscribed": {"type": "boolean"}
    },
    "required": ["audience_id", "contact_id"]
  }
  ```
- **Returns:** `{ id }`

### `resend.delete_contact`
- **Description:** Remove a contact from an audience.
- **HTTP:** `DELETE https://api.resend.com/audiences/{audience_id}/contacts/{id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "audience_id": {
        "type": "string",
        "x-enum-from": "resend.list_audiences",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name"
      },
      "contact_id": {"type": "string"}
    },
    "required": ["audience_id", "contact_id"]
  }
  ```
- **Returns:** `{ id, deleted: true }`

### `resend.list_broadcasts`
- **Description:** Resolver feed for broadcast (campaign) IDs.
- **HTTP:** `GET https://api.resend.com/broadcasts`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Returns:** `{ data: [{id, name, audience_id, status, created_at, scheduled_at, sent_at}] }`

### `resend.create_broadcast`
- **Description:** Create a broadcast targeting an audience.
- **HTTP:** `POST https://api.resend.com/broadcasts`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "audience_id": {
        "type": "string",
        "x-enum-from": "resend.list_audiences",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name"
      },
      "from": {"type": "string"},
      "subject": {"type": "string"},
      "html": {"type": "string"},
      "text": {"type": "string"},
      "name": {"type": "string", "description": "Internal label"},
      "reply_to": {"type": "array", "items": {"type": "string", "format": "email"}}
    },
    "required": ["audience_id", "from", "subject"]
  }
  ```
- **Returns:** `{ id }`

### `resend.send_broadcast`
- **Description:** Send (or schedule) a draft broadcast.
- **HTTP:** `POST https://api.resend.com/broadcasts/{id}/send`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "broadcast_id": {
        "type": "string",
        "x-enum-from": "resend.list_broadcasts",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name"
      },
      "scheduled_at": {"type": "string", "format": "date-time", "description": "ISO-8601 or relative like 'in 1 hour'"}
    },
    "required": ["broadcast_id"]
  }
  ```
- **Returns:** `{ id, status }`

### `resend.list_api_keys`
- **Description:** List API keys on the account (read-only). Useful for the agent to confirm key permissions.
- **HTTP:** `GET https://api.resend.com/api-keys`
- **Parameter schema:** `{"type": "object", "properties": {}}`
- **Returns:** `{ data: [{id, name, created_at}] }`

## Scope options

Resend has no OAuth scopes; key access ("Sending" vs "Full") is set when the key is created. The connector's `scope_options` are Constellation grant groups the operator picks per agent:

| Scope | Default | Capabilities |
|---|---|---|
| `resend_send` | yes | `send_email`, `send_batch`, `get_email`, `cancel_scheduled_email`, `update_email` |
| `resend_sent_read` | no | `list_emails`, `list_email_attachments`, `get_email_attachment` (every email the account sent, including other apps' mail) |
| `resend_email_share` | no | `share_email` (public link to any sent or received email) |
| `resend_receiving` | no | received email list/get and attachments |
| `resend_domains` | no | domain CRUD, verification, and claims |
| `resend_audiences` | no | audiences, contacts, contact properties, segments, topics, broadcasts, segment metrics |
| `resend_inboxes` | no | inbox, agent, label, thread, and draft management, including `create_inbox_draft` |
| `resend_inbox_send` | no | `reply_inbox_thread_email`, `forward_inbox_thread_email`, `send_inbox_draft` |
| `resend_templates` | no | template CRUD, publish, duplicate |
| `resend_webhooks` | no | webhook CRUD, secret rotation, event inspection and replay |
| `resend_suppressions` | no | suppression list |
| `resend_automations` | no | automations, runs, and custom events |
| `resend_account_read` | no | `get_email_metrics`, `list_logs`, `get_log`, `get_usage` |
| `resend_api_keys_read` | no | `list_api_keys`, `list_oauth_grants` |
| `resend_api_keys_manage` | no | `update_api_key`, `delete_api_key`, `revoke_oauth_grant` |

## Verify method

**Probe:** `resend.list_domains` with `limit=1` (`GET https://api.resend.com/domains?limit=1`). One request, no fallback; needs a Full access key, since a Sending access key gets `401 restricted_api_key`. Empty list (no verified domain) is still 200 and is informational, not a failure.

**Credentials exercised:** the stored Resend API key in `Authorization: Bearer`.

**Status mapping:**
- 200 → `verified=true`. The adapter may surface "no verified domain yet" as a connect-time warning so operators know `send_email` will fail until they verify a domain.
- 401 / 403 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 429 → `RATE_LIMITED` (transient; Resend caps free-tier sends at 2/s).
- 5xx → `UPSTREAM_ERROR` (transient).

## Provider notes

- **`from` domain must be verified.** Resend silently rejects sends with `403 not_verified` if the `from`'s domain isn't a confirmed sending domain. The agent's first instinct should be `list_domains` if a send fails — surface domain status alongside send errors when possible.
- **Idempotency.** `send_email` accepts an `idempotency_key` header (also exposed in body for the connector). Retrying with the same key returns the original email's ID rather than creating a duplicate. Strongly recommend the agent populate it for any "send if not already sent" workflow.
- **Scheduled sends.** `scheduled_at` accepts both ISO-8601 timestamps and Resend's natural-language strings (`"in 1 hour"`, `"tomorrow at 9am"`). Surface both; let the agent pick.
- **Attachments.** Either `content` (base64) or `path` (a public URL Resend fetches at send time). Max 40 per email; 40 MB total per email.
- **Audiences vs contacts.** Resend has deprecated audiences in favour of global contacts plus segments. The contact capabilities take an optional `audience_id`: when set they use the legacy `/audiences/{id}/contacts` routes, otherwise the global `/contacts` routes. New work should use segments (`create_segment`, `add_contact_to_segment`) and `segment_id` on broadcasts.
- **Broadcasts.** The workflow is `create_broadcast` (draft) → `update_broadcast` → `send_broadcast`, or `create_broadcast` with `send: true`. `cancel_broadcast` stops a scheduled send; `list_broadcast_recipients` and `list_broadcast_clicked_links` report results.
- **Rate limits.** 2 req/sec per API key for sends (10/sec on paid plans); `429` returns `Retry-After`. Return `ErrRateLimited` retryable.
- **Bounces/complaints.** Surfaced on the email's `last_event` field via `get_email`, in aggregate via `get_email_metrics`, and in real time via webhooks (`create_webhook`). Bounced and complained addresses land on the suppression list (`list_suppressions`).
- **Regions.** US (`us-east-1`) is the default. Setting the domain region requires writing the key's region as part of `create_domain`; existing sends are routed via the domain's region. Cross-region sends are not a thing.
- **Templates.** Resend hosts templates (`create_template` → `publish_template`). `send_email` and each `send_batch` item accept `template: {id, variables}` in place of `html` / `text`; combining them is rejected locally. With a template, `from` and `subject` are optional and fall back to the template's defaults.
- **Secret scrubbing.** `signing_secret` is dropped from every webhook response (`create_webhook`, `get_webhook`, `list_webhooks`, `rotate_webhook_signing_secret`); operators read it in the Resend dashboard. `get_log` drops `token` / `secret` / `signing_secret` at any depth of the logged `request_body` and `response_body`, since logs of `POST /api-keys` echo the minted key and webhook responses carry signing secrets.
- **Contact imports.** `create_contact_import` uploads CSV text (up to 5 MB) as multipart form data; the import runs asynchronously, poll `get_contact_import`.
- **Inboxes.** An inbox sends and receives at one address and groups mail into threads. Read with `list_inbox_threads` / `search_inbox_threads` and `list_inbox_thread_emails`; organize with `update_inbox_thread` (read state, folder) and the label capabilities; answer with `reply_inbox_thread_email` / `forward_inbox_thread_email`, or `create_inbox_draft` then `send_inbox_draft`. The three send calls require `idempotency_key`, forwarded as the `Idempotency-Key` header, so a retry within 24 hours does not send twice. `delete_inbox_thread` moves the thread to the trash folder for 30 days; moving it to another folder restores it. Array filters are sent as Resend's comma-separated values and booleans as literal `true` / `false`.
- **Segment metrics.** `get_segment_metrics` calls `GET /segments/metrics`, which Resend lists as private beta; accounts without access get an upstream error.
- **Not exposed.** `POST /api-keys` (minting a key would hand the agent a credential that bypasses the gateway), the OAuth client flow endpoints (`/oauth/register`, `/authorize`, `/token`, `/revoke`; a different auth type), and `GET` / `DELETE /audiences/{id}` (deprecated upstream).

