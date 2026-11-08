# Twilio Connector Spec

**Provider ID:** `twilio`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Send SMS, MMS, and WhatsApp messages and place calls through the user's Twilio account; read message, call, recording, and usage history; buy and configure phone numbers; manage TwiML apps, SIP, queues, conferences, Messaging Services, A2P and toll-free registration; send and check Verify codes; look up numbers and prices; and work with the product APIs on the same credentials (Conversations, Sync, Studio, TaskRouter, Serverless, Video, Voice, Elastic SIP Trunking, Numbers porting and regulatory bundles, Trust Hub, Event Streams, Content, Conversational Intelligence, Insights, Flex, Proxy, Super SIM, Wireless, Bulk Exports, Knowledge, and Memory). HTTP Basic auth with the account SID + auth token (or an API key SID/secret pair).

## Provider config

```go
"twilio": {
    ID:          "twilio",
    DisplayName: "Twilio",
    Description: "Send SMS/MMS/WhatsApp messages via Twilio",
    Category:    CategoryCommunication,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "account_sid", DocURL: "https://console.twilio.com"},
        {Name: "auth_token", DocURL: "https://console.twilio.com"},
    },
},
```

## Auth setup (operator notes)

No platform setup. The user must:

1. Sign in at https://console.twilio.com and copy the **Account SID** and **Auth Token** from the project dashboard.
2. Provision at least one Twilio phone number (for SMS) or onboard a WhatsApp sender via Twilio's WhatsApp setup.
3. Paste both values into the Connect modal.

The adapter also accepts an API Key SID + Secret pair (`api_key_sid`/`api_key_secret`) instead of the auth token — preferred for production because keys can be rotated without changing the account credentials. A Standard API key cannot manage other API keys, subaccounts, or account settings; those capabilities need the auth token or a Main key.

## Capabilities

Twilio REST. Core resources: `https://api.twilio.com/2010-04-01` (paths below are relative to it). Product APIs use their own hosts (`verify.twilio.com/v2`, `conversations.twilio.com/v1`, `taskrouter.twilio.com/v1`, and so on); the tables below show the full URL. POST bodies are `application/x-www-form-urlencoded` except where Twilio's reference takes JSON (Verify passkeys, Lookups bulk, Content, Monitor alarms, Voice v2/v3, Conversation Orchestrator, Intelligence v3, Insights v3, Knowledge, Memory, and a few Flex and Numbers calls).

List capabilities accept `page_size` (default 50, or the call's maximum if lower) and `page_token`, and return `next_page_token` (null on the last page). `page_size` goes up to 1000 unless Twilio documents a lower maximum for the call (for example 5 for conversation-scoped webhooks, 25 for Insights call summaries); each schema states its own limit. Responses drop Twilio's `subresource_uris` and `links` blocks. Delete capabilities return `{"deleted": true}`. The newer JSON APIs (Orchestrator, Intelligence v3, Insights v3, Knowledge, Memory, Voice v3) page with a cursor: the same `page_size` / `page_token` params map to `pageSize` / `pageToken`, with each call's own page size limit. Two calls page differently: `twilio.list_numbers_port_in_requests` maps `page_size` / `page_token` to `Size` / `Token` and reads `meta.next_token`; `twilio.list_numbers_short_code_applications` takes a zero-based `page` number and returns `has_next` and `current_page` in place of `next_page_token`. `twilio.list_memory_profile_identifiers` is not paged.

Some JSON calls take a request body Twilio defines as a free-form or one-of object (Flex configuration, Numbers eligibility checks, Orchestrator actions, Voice v3 transcriptions, Messaging v3 typing indicators, Intelligence v3 operators). Those capabilities take one `body` object that is sent as-is. Calls that accept Twilio's optional `Idempotency-Key`, `If-Match` or `X-Twilio-Webhook-Enabled` headers expose them as `idempotency_key`, `if_match` and `webhook_enabled`.

### Messages, calls, numbers, usage

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.send_sms` | `POST /Accounts/{sid}/Messages.json` | yes |
| `twilio.send_whatsapp` | `POST /Accounts/{sid}/Messages.json` (To/From prefixed `whatsapp:`) | yes |
| `twilio.send_content_message` | `POST /Accounts/{sid}/Messages.json` (ContentSid template) | yes |
| `twilio.update_message` | `POST /Accounts/{sid}/Messages/{message_sid}.json` (redact or cancel) | yes |
| `twilio.list_messages` | `GET /Accounts/{sid}/Messages.json` | no |
| `twilio.get_message` | `GET /Accounts/{sid}/Messages/{message_sid}.json` | no |
| `twilio.list_phone_numbers` | `GET /Accounts/{sid}/IncomingPhoneNumbers[/Local|/Mobile|/TollFree].json` | no |
| `twilio.search_available_phone_numbers` | `GET /Accounts/{sid}/AvailablePhoneNumbers/{country_code}/{type}.json` | no |
| `twilio.lookup_number` | `GET https://lookups.twilio.com/v2/PhoneNumbers/{e164}` | no |
| `twilio.make_call` | `POST /Accounts/{sid}/Calls.json` | yes |
| `twilio.list_calls` | `GET /Accounts/{sid}/Calls.json` | no |
| `twilio.get_call` | `GET /Accounts/{sid}/Calls/{call_sid}.json` | no |
| `twilio.list_usage_records` | `GET /Accounts/{sid}/Usage/Records[/{granularity}].json` | no |
| `twilio.get_account` | `GET /Accounts/{account_sid}.json` | no |
| `twilio.list_accounts` | `GET /Accounts.json` | no |
| `twilio.create_subaccount` | `POST /Accounts.json` | yes |
| `twilio.update_account` | `POST /Accounts/{account_sid}.json` | yes |

`send_sms` / `send_whatsapp` require `to` + `body` plus either `from` (a Twilio number you own) or `messaging_service_sid` (mutually exclusive). Optional: `media_urls`, `status_callback`, `max_price`, `validity_period`, `send_at` + `schedule_type` (scheduled send, needs a Messaging Service), `shorten_urls`, `application_sid`, `provide_feedback`.

`make_call` requires `to` (E.164), `from` (a Twilio number), plus either `url` (TwiML endpoint), `twiml` (inline TwiML string), or `application_sid`. Optional: `method`, `status_callback`, `status_callback_event`, `record`, `timeout`, `machine_detection`.

`list_usage_records` supports `category` (e.g. `sms`, `calls`, `mms`), `start_date`, `end_date`, `include_subaccounts`, and subresource shortcuts (`daily`, `monthly`, `yearly`, `all_time`, `today`, `yesterday`, `this_month`, `last_month`).

### Account

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.get_balance` | `GET /Accounts/{sid}/Balance.json` | no |

### Addresses

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_addresses` | `GET /Accounts/{sid}/Addresses.json` | no |
| `twilio.get_address` | `GET /Accounts/{sid}/Addresses/{address_sid}.json` | no |
| `twilio.create_address` | `POST /Accounts/{sid}/Addresses.json` | yes |
| `twilio.update_address` | `POST /Accounts/{sid}/Addresses/{address_sid}.json` | yes |
| `twilio.delete_address` | `DELETE /Accounts/{sid}/Addresses/{address_sid}.json` | yes |
| `twilio.list_address_phone_numbers` | `GET /Accounts/{sid}/Addresses/{address_sid}/DependentPhoneNumbers.json` | no |

### TwiML applications

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_applications` | `GET /Accounts/{sid}/Applications.json` | no |
| `twilio.get_application` | `GET /Accounts/{sid}/Applications/{application_sid}.json` | no |
| `twilio.create_application` | `POST /Accounts/{sid}/Applications.json` | yes |
| `twilio.update_application` | `POST /Accounts/{sid}/Applications/{application_sid}.json` | yes |
| `twilio.delete_application` | `DELETE /Accounts/{sid}/Applications/{application_sid}.json` | yes |

### Connect apps

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_authorized_connect_apps` | `GET /Accounts/{sid}/AuthorizedConnectApps.json` | no |
| `twilio.get_authorized_connect_app` | `GET /Accounts/{sid}/AuthorizedConnectApps/{connect_app_sid}.json` | no |
| `twilio.list_connect_apps` | `GET /Accounts/{sid}/ConnectApps.json` | no |
| `twilio.get_connect_app` | `GET /Accounts/{sid}/ConnectApps/{connect_app_sid}.json` | no |
| `twilio.update_connect_app` | `POST /Accounts/{sid}/ConnectApps/{connect_app_sid}.json` | yes |
| `twilio.delete_connect_app` | `DELETE /Accounts/{sid}/ConnectApps/{connect_app_sid}.json` | yes |

### Phone numbers, short codes, caller IDs

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_available_number_countries` | `GET /Accounts/{sid}/AvailablePhoneNumbers.json` | no |
| `twilio.get_available_number_country` | `GET /Accounts/{sid}/AvailablePhoneNumbers/{country_code}.json` | no |
| `twilio.get_phone_number` | `GET /Accounts/{sid}/IncomingPhoneNumbers/{phone_number_sid}.json` | no |
| `twilio.purchase_phone_number` | `POST /Accounts/{sid}/IncomingPhoneNumbers.json` | yes |
| `twilio.update_phone_number` | `POST /Accounts/{sid}/IncomingPhoneNumbers/{phone_number_sid}.json` | yes |
| `twilio.release_phone_number` | `DELETE /Accounts/{sid}/IncomingPhoneNumbers/{phone_number_sid}.json` | yes |
| `twilio.list_phone_number_add_ons` | `GET /Accounts/{sid}/IncomingPhoneNumbers/{phone_number_sid}/AssignedAddOns.json` | no |
| `twilio.get_phone_number_add_on` | `GET /Accounts/{sid}/IncomingPhoneNumbers/{phone_number_sid}/AssignedAddOns/{assigned_add_on_sid}.json` | no |
| `twilio.assign_phone_number_add_on` | `POST /Accounts/{sid}/IncomingPhoneNumbers/{phone_number_sid}/AssignedAddOns.json` | yes |
| `twilio.remove_phone_number_add_on` | `DELETE /Accounts/{sid}/IncomingPhoneNumbers/{phone_number_sid}/AssignedAddOns/{assigned_add_on_sid}.json` | yes |
| `twilio.list_phone_number_add_on_extensions` | `GET /Accounts/{sid}/IncomingPhoneNumbers/{phone_number_sid}/AssignedAddOns/{assigned_add_on_sid}/Extensions.json` | no |
| `twilio.get_phone_number_add_on_extension` | `GET /Accounts/{sid}/IncomingPhoneNumbers/{phone_number_sid}/AssignedAddOns/{assigned_add_on_sid}/Extensions/{extension_sid}.json` | no |
| `twilio.list_short_codes` | `GET /Accounts/{sid}/SMS/ShortCodes.json` | no |
| `twilio.get_short_code` | `GET /Accounts/{sid}/SMS/ShortCodes/{short_code_sid}.json` | no |
| `twilio.update_short_code` | `POST /Accounts/{sid}/SMS/ShortCodes/{short_code_sid}.json` | yes |
| `twilio.list_outgoing_caller_ids` | `GET /Accounts/{sid}/OutgoingCallerIds.json` | no |
| `twilio.get_outgoing_caller_id` | `GET /Accounts/{sid}/OutgoingCallerIds/{outgoing_caller_id_sid}.json` | no |
| `twilio.update_outgoing_caller_id` | `POST /Accounts/{sid}/OutgoingCallerIds/{outgoing_caller_id_sid}.json` | yes |
| `twilio.delete_outgoing_caller_id` | `DELETE /Accounts/{sid}/OutgoingCallerIds/{outgoing_caller_id_sid}.json` | yes |
| `twilio.create_caller_id_validation` | `POST /Accounts/{sid}/OutgoingCallerIds.json` | yes |

### Messages

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.delete_message` | `DELETE /Accounts/{sid}/Messages/{message_sid}.json` | yes |
| `twilio.create_message_feedback` | `POST /Accounts/{sid}/Messages/{message_sid}/Feedback.json` | yes |
| `twilio.list_message_media` | `GET /Accounts/{sid}/Messages/{message_sid}/Media.json` | no |
| `twilio.get_message_media` | `GET /Accounts/{sid}/Messages/{message_sid}/Media/{media_sid}.json` | no |
| `twilio.delete_message_media` | `DELETE /Accounts/{sid}/Messages/{message_sid}/Media/{media_sid}.json` | yes |

### Calls

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.update_call` | `POST /Accounts/{sid}/Calls/{call_sid}.json` | yes |
| `twilio.delete_call` | `DELETE /Accounts/{sid}/Calls/{call_sid}.json` | yes |
| `twilio.list_call_events` | `GET /Accounts/{sid}/Calls/{call_sid}/Events.json` | no |
| `twilio.list_call_notifications` | `GET /Accounts/{sid}/Calls/{call_sid}/Notifications.json` | no |
| `twilio.get_call_notification` | `GET /Accounts/{sid}/Calls/{call_sid}/Notifications/{notification_sid}.json` | no |
| `twilio.list_call_recordings` | `GET /Accounts/{sid}/Calls/{call_sid}/Recordings.json` | no |
| `twilio.start_call_recording` | `POST /Accounts/{sid}/Calls/{call_sid}/Recordings.json` | yes |
| `twilio.get_call_recording` | `GET /Accounts/{sid}/Calls/{call_sid}/Recordings/{recording_sid}.json` | no |
| `twilio.update_call_recording` | `POST /Accounts/{sid}/Calls/{call_sid}/Recordings/{recording_sid}.json` | yes |
| `twilio.delete_call_recording` | `DELETE /Accounts/{sid}/Calls/{call_sid}/Recordings/{recording_sid}.json` | yes |
| `twilio.start_call_payment` | `POST /Accounts/{sid}/Calls/{call_sid}/Payments.json` | yes |
| `twilio.update_call_payment` | `POST /Accounts/{sid}/Calls/{call_sid}/Payments/{payment_sid}.json` | yes |
| `twilio.start_call_transcription` | `POST /Accounts/{sid}/Calls/{call_sid}/Transcriptions.json` | yes |
| `twilio.stop_call_transcription` | `POST /Accounts/{sid}/Calls/{call_sid}/Transcriptions/{transcription_sid}.json` | yes |
| `twilio.start_call_siprec` | `POST /Accounts/{sid}/Calls/{call_sid}/Siprec.json` | yes |
| `twilio.stop_call_siprec` | `POST /Accounts/{sid}/Calls/{call_sid}/Siprec/{siprec_sid}.json` | yes |
| `twilio.start_call_stream` | `POST /Accounts/{sid}/Calls/{call_sid}/Streams.json` | yes |
| `twilio.stop_call_stream` | `POST /Accounts/{sid}/Calls/{call_sid}/Streams/{stream_sid}.json` | yes |
| `twilio.send_call_user_message` | `POST /Accounts/{sid}/Calls/{call_sid}/UserDefinedMessages.json` | yes |
| `twilio.create_call_message_subscription` | `POST /Accounts/{sid}/Calls/{call_sid}/UserDefinedMessageSubscriptions.json` | yes |
| `twilio.delete_call_message_subscription` | `DELETE /Accounts/{sid}/Calls/{call_sid}/UserDefinedMessageSubscriptions/{user_defined_message_subscription_sid}.json` | yes |

### Conferences

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_conferences` | `GET /Accounts/{sid}/Conferences.json` | no |
| `twilio.get_conference` | `GET /Accounts/{sid}/Conferences/{conference_sid}.json` | no |
| `twilio.update_conference` | `POST /Accounts/{sid}/Conferences/{conference_sid}.json` | yes |
| `twilio.list_conference_recordings` | `GET /Accounts/{sid}/Conferences/{conference_sid}/Recordings.json` | no |
| `twilio.get_conference_recording` | `GET /Accounts/{sid}/Conferences/{conference_sid}/Recordings/{recording_sid}.json` | no |
| `twilio.update_conference_recording` | `POST /Accounts/{sid}/Conferences/{conference_sid}/Recordings/{recording_sid}.json` | yes |
| `twilio.delete_conference_recording` | `DELETE /Accounts/{sid}/Conferences/{conference_sid}/Recordings/{recording_sid}.json` | yes |
| `twilio.list_conference_participants` | `GET /Accounts/{sid}/Conferences/{conference_sid}/Participants.json` | no |
| `twilio.get_conference_participant` | `GET /Accounts/{sid}/Conferences/{conference_sid}/Participants/{call_sid}.json` | no |
| `twilio.add_conference_participant` | `POST /Accounts/{sid}/Conferences/{conference_sid}/Participants.json` | yes |
| `twilio.update_conference_participant` | `POST /Accounts/{sid}/Conferences/{conference_sid}/Participants/{call_sid}.json` | yes |
| `twilio.remove_conference_participant` | `DELETE /Accounts/{sid}/Conferences/{conference_sid}/Participants/{call_sid}.json` | yes |

### Queues

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_queues` | `GET /Accounts/{sid}/Queues.json` | no |
| `twilio.get_queue` | `GET /Accounts/{sid}/Queues/{queue_sid}.json` | no |
| `twilio.create_queue` | `POST /Accounts/{sid}/Queues.json` | yes |
| `twilio.update_queue` | `POST /Accounts/{sid}/Queues/{queue_sid}.json` | yes |
| `twilio.delete_queue` | `DELETE /Accounts/{sid}/Queues/{queue_sid}.json` | yes |
| `twilio.list_queue_members` | `GET /Accounts/{sid}/Queues/{queue_sid}/Members.json` | no |
| `twilio.get_queue_member` | `GET /Accounts/{sid}/Queues/{queue_sid}/Members/{call_sid}.json` | no |
| `twilio.dequeue_queue_member` | `POST /Accounts/{sid}/Queues/{queue_sid}/Members/{call_sid}.json` | yes |

### Recordings and transcriptions

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_recordings` | `GET /Accounts/{sid}/Recordings.json` | no |
| `twilio.get_recording` | `GET /Accounts/{sid}/Recordings/{recording_sid}.json` | no |
| `twilio.delete_recording` | `DELETE /Accounts/{sid}/Recordings/{recording_sid}.json` | yes |
| `twilio.list_recording_add_on_results` | `GET /Accounts/{sid}/Recordings/{recording_sid}/AddOnResults.json` | no |
| `twilio.get_recording_add_on_result` | `GET /Accounts/{sid}/Recordings/{recording_sid}/AddOnResults/{add_on_result_sid}.json` | no |
| `twilio.delete_recording_add_on_result` | `DELETE /Accounts/{sid}/Recordings/{recording_sid}/AddOnResults/{add_on_result_sid}.json` | yes |
| `twilio.list_recording_add_on_payloads` | `GET /Accounts/{sid}/Recordings/{recording_sid}/AddOnResults/{add_on_result_sid}/Payloads.json` | no |
| `twilio.get_recording_add_on_payload` | `GET /Accounts/{sid}/Recordings/{recording_sid}/AddOnResults/{add_on_result_sid}/Payloads/{payload_sid}.json` | no |
| `twilio.delete_recording_add_on_payload` | `DELETE /Accounts/{sid}/Recordings/{recording_sid}/AddOnResults/{add_on_result_sid}/Payloads/{payload_sid}.json` | yes |
| `twilio.get_recording_add_on_payload_data` | `GET /Accounts/{sid}/Recordings/{recording_sid}/AddOnResults/{add_on_result_sid}/Payloads/{payload_sid}/Data.json` | no |
| `twilio.list_recording_transcriptions` | `GET /Accounts/{sid}/Recordings/{recording_sid}/Transcriptions.json` | no |
| `twilio.get_recording_transcription` | `GET /Accounts/{sid}/Recordings/{recording_sid}/Transcriptions/{transcription_sid}.json` | no |
| `twilio.delete_recording_transcription` | `DELETE /Accounts/{sid}/Recordings/{recording_sid}/Transcriptions/{transcription_sid}.json` | yes |
| `twilio.list_transcriptions` | `GET /Accounts/{sid}/Transcriptions.json` | no |
| `twilio.get_transcription` | `GET /Accounts/{sid}/Transcriptions/{transcription_sid}.json` | no |
| `twilio.delete_transcription` | `DELETE /Accounts/{sid}/Transcriptions/{transcription_sid}.json` | yes |

### Account notifications

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_notifications` | `GET /Accounts/{sid}/Notifications.json` | no |
| `twilio.get_notification` | `GET /Accounts/{sid}/Notifications/{notification_sid}.json` | no |

### API and signing keys

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_api_keys` | `GET /Accounts/{sid}/Keys.json` | no |
| `twilio.get_api_key` | `GET /Accounts/{sid}/Keys/{key_sid}.json` | no |
| `twilio.update_api_key` | `POST /Accounts/{sid}/Keys/{key_sid}.json` | yes |
| `twilio.delete_api_key` | `DELETE /Accounts/{sid}/Keys/{key_sid}.json` | yes |
| `twilio.list_signing_keys` | `GET /Accounts/{sid}/SigningKeys.json` | no |
| `twilio.get_signing_key` | `GET /Accounts/{sid}/SigningKeys/{signing_key_sid}.json` | no |
| `twilio.update_signing_key` | `POST /Accounts/{sid}/SigningKeys/{signing_key_sid}.json` | yes |
| `twilio.delete_signing_key` | `DELETE /Accounts/{sid}/SigningKeys/{signing_key_sid}.json` | yes |

### Usage triggers

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_usage_triggers` | `GET /Accounts/{sid}/Usage/Triggers.json` | no |
| `twilio.get_usage_trigger` | `GET /Accounts/{sid}/Usage/Triggers/{usage_trigger_sid}.json` | no |
| `twilio.create_usage_trigger` | `POST /Accounts/{sid}/Usage/Triggers.json` | yes |
| `twilio.update_usage_trigger` | `POST /Accounts/{sid}/Usage/Triggers/{usage_trigger_sid}.json` | yes |
| `twilio.delete_usage_trigger` | `DELETE /Accounts/{sid}/Usage/Triggers/{usage_trigger_sid}.json` | yes |

### SIP

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_sip_domains` | `GET /Accounts/{sid}/SIP/Domains.json` | no |
| `twilio.get_sip_domain` | `GET /Accounts/{sid}/SIP/Domains/{domain_sid}.json` | no |
| `twilio.create_sip_domain` | `POST /Accounts/{sid}/SIP/Domains.json` | yes |
| `twilio.update_sip_domain` | `POST /Accounts/{sid}/SIP/Domains/{domain_sid}.json` | yes |
| `twilio.delete_sip_domain` | `DELETE /Accounts/{sid}/SIP/Domains/{domain_sid}.json` | yes |
| `twilio.list_sip_credential_lists` | `GET /Accounts/{sid}/SIP/CredentialLists.json` | no |
| `twilio.get_sip_credential_list` | `GET /Accounts/{sid}/SIP/CredentialLists/{credential_list_sid}.json` | no |
| `twilio.create_sip_credential_list` | `POST /Accounts/{sid}/SIP/CredentialLists.json` | yes |
| `twilio.update_sip_credential_list` | `POST /Accounts/{sid}/SIP/CredentialLists/{credential_list_sid}.json` | yes |
| `twilio.delete_sip_credential_list` | `DELETE /Accounts/{sid}/SIP/CredentialLists/{credential_list_sid}.json` | yes |
| `twilio.list_sip_credentials` | `GET /Accounts/{sid}/SIP/CredentialLists/{credential_list_sid}/Credentials.json` | no |
| `twilio.get_sip_credential` | `GET /Accounts/{sid}/SIP/CredentialLists/{credential_list_sid}/Credentials/{credential_sid}.json` | no |
| `twilio.create_sip_credential` | `POST /Accounts/{sid}/SIP/CredentialLists/{credential_list_sid}/Credentials.json` | yes |
| `twilio.update_sip_credential` | `POST /Accounts/{sid}/SIP/CredentialLists/{credential_list_sid}/Credentials/{credential_sid}.json` | yes |
| `twilio.delete_sip_credential` | `DELETE /Accounts/{sid}/SIP/CredentialLists/{credential_list_sid}/Credentials/{credential_sid}.json` | yes |
| `twilio.list_sip_ip_access_control_lists` | `GET /Accounts/{sid}/SIP/IpAccessControlLists.json` | no |
| `twilio.get_sip_ip_access_control_list` | `GET /Accounts/{sid}/SIP/IpAccessControlLists/{ip_access_control_list_sid}.json` | no |
| `twilio.create_sip_ip_access_control_list` | `POST /Accounts/{sid}/SIP/IpAccessControlLists.json` | yes |
| `twilio.update_sip_ip_access_control_list` | `POST /Accounts/{sid}/SIP/IpAccessControlLists/{ip_access_control_list_sid}.json` | yes |
| `twilio.delete_sip_ip_access_control_list` | `DELETE /Accounts/{sid}/SIP/IpAccessControlLists/{ip_access_control_list_sid}.json` | yes |
| `twilio.list_sip_ip_addresses` | `GET /Accounts/{sid}/SIP/IpAccessControlLists/{ip_access_control_list_sid}/IpAddresses.json` | no |
| `twilio.get_sip_ip_address` | `GET /Accounts/{sid}/SIP/IpAccessControlLists/{ip_access_control_list_sid}/IpAddresses/{ip_address_sid}.json` | no |
| `twilio.create_sip_ip_address` | `POST /Accounts/{sid}/SIP/IpAccessControlLists/{ip_access_control_list_sid}/IpAddresses.json` | yes |
| `twilio.update_sip_ip_address` | `POST /Accounts/{sid}/SIP/IpAccessControlLists/{ip_access_control_list_sid}/IpAddresses/{ip_address_sid}.json` | yes |
| `twilio.delete_sip_ip_address` | `DELETE /Accounts/{sid}/SIP/IpAccessControlLists/{ip_access_control_list_sid}/IpAddresses/{ip_address_sid}.json` | yes |
| `twilio.list_sip_domain_credential_list_mappings` | `GET /Accounts/{sid}/SIP/Domains/{domain_sid}/CredentialListMappings.json` | no |
| `twilio.get_sip_domain_credential_list_mapping` | `GET /Accounts/{sid}/SIP/Domains/{domain_sid}/CredentialListMappings/{mapping_sid}.json` | no |
| `twilio.create_sip_domain_credential_list_mapping` | `POST /Accounts/{sid}/SIP/Domains/{domain_sid}/CredentialListMappings.json` | yes |
| `twilio.delete_sip_domain_credential_list_mapping` | `DELETE /Accounts/{sid}/SIP/Domains/{domain_sid}/CredentialListMappings/{mapping_sid}.json` | yes |
| `twilio.list_sip_domain_ip_acl_mappings` | `GET /Accounts/{sid}/SIP/Domains/{domain_sid}/IpAccessControlListMappings.json` | no |
| `twilio.get_sip_domain_ip_acl_mapping` | `GET /Accounts/{sid}/SIP/Domains/{domain_sid}/IpAccessControlListMappings/{mapping_sid}.json` | no |
| `twilio.create_sip_domain_ip_acl_mapping` | `POST /Accounts/{sid}/SIP/Domains/{domain_sid}/IpAccessControlListMappings.json` | yes |
| `twilio.delete_sip_domain_ip_acl_mapping` | `DELETE /Accounts/{sid}/SIP/Domains/{domain_sid}/IpAccessControlListMappings/{mapping_sid}.json` | yes |
| `twilio.list_sip_call_auth_credential_list_mappings` | `GET /Accounts/{sid}/SIP/Domains/{domain_sid}/Auth/Calls/CredentialListMappings.json` | no |
| `twilio.get_sip_call_auth_credential_list_mapping` | `GET /Accounts/{sid}/SIP/Domains/{domain_sid}/Auth/Calls/CredentialListMappings/{mapping_sid}.json` | no |
| `twilio.create_sip_call_auth_credential_list_mapping` | `POST /Accounts/{sid}/SIP/Domains/{domain_sid}/Auth/Calls/CredentialListMappings.json` | yes |
| `twilio.delete_sip_call_auth_credential_list_mapping` | `DELETE /Accounts/{sid}/SIP/Domains/{domain_sid}/Auth/Calls/CredentialListMappings/{mapping_sid}.json` | yes |
| `twilio.list_sip_call_auth_ip_acl_mappings` | `GET /Accounts/{sid}/SIP/Domains/{domain_sid}/Auth/Calls/IpAccessControlListMappings.json` | no |
| `twilio.get_sip_call_auth_ip_acl_mapping` | `GET /Accounts/{sid}/SIP/Domains/{domain_sid}/Auth/Calls/IpAccessControlListMappings/{mapping_sid}.json` | no |
| `twilio.create_sip_call_auth_ip_acl_mapping` | `POST /Accounts/{sid}/SIP/Domains/{domain_sid}/Auth/Calls/IpAccessControlListMappings.json` | yes |
| `twilio.delete_sip_call_auth_ip_acl_mapping` | `DELETE /Accounts/{sid}/SIP/Domains/{domain_sid}/Auth/Calls/IpAccessControlListMappings/{mapping_sid}.json` | yes |
| `twilio.list_sip_registration_auth_credential_list_mappings` | `GET /Accounts/{sid}/SIP/Domains/{domain_sid}/Auth/Registrations/CredentialListMappings.json` | no |
| `twilio.get_sip_registration_auth_credential_list_mapping` | `GET /Accounts/{sid}/SIP/Domains/{domain_sid}/Auth/Registrations/CredentialListMappings/{mapping_sid}.json` | no |
| `twilio.create_sip_registration_auth_credential_list_mapping` | `POST /Accounts/{sid}/SIP/Domains/{domain_sid}/Auth/Registrations/CredentialListMappings.json` | yes |
| `twilio.delete_sip_registration_auth_credential_list_mapping` | `DELETE /Accounts/{sid}/SIP/Domains/{domain_sid}/Auth/Registrations/CredentialListMappings/{mapping_sid}.json` | yes |

### Verify

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_verify_services` | `GET https://verify.twilio.com/v2/Services` | no |
| `twilio.get_verify_service` | `GET https://verify.twilio.com/v2/Services/{service_sid}` | no |
| `twilio.create_verify_service` | `POST https://verify.twilio.com/v2/Services` | yes |
| `twilio.update_verify_service` | `POST https://verify.twilio.com/v2/Services/{service_sid}` | yes |
| `twilio.delete_verify_service` | `DELETE https://verify.twilio.com/v2/Services/{service_sid}` | yes |
| `twilio.start_verification` | `POST https://verify.twilio.com/v2/Services/{service_sid}/Verifications` | yes |
| `twilio.get_verification` | `GET https://verify.twilio.com/v2/Services/{service_sid}/Verifications/{verification_sid}` | no |
| `twilio.update_verification` | `POST https://verify.twilio.com/v2/Services/{service_sid}/Verifications/{verification_sid}` | yes |
| `twilio.check_verification` | `POST https://verify.twilio.com/v2/Services/{service_sid}/VerificationCheck` | yes |
| `twilio.list_verification_attempts` | `GET https://verify.twilio.com/v2/Attempts` | no |
| `twilio.get_verification_attempt` | `GET https://verify.twilio.com/v2/Attempts/{attempt_sid}` | no |
| `twilio.get_verification_attempts_summary` | `GET https://verify.twilio.com/v2/Attempts/Summary` | no |
| `twilio.list_verification_templates` | `GET https://verify.twilio.com/v2/Templates` | no |
| `twilio.get_verify_form` | `GET https://verify.twilio.com/v2/Forms/{form_type}` | no |
| `twilio.list_verify_messaging_configurations` | `GET https://verify.twilio.com/v2/Services/{service_sid}/MessagingConfigurations` | no |
| `twilio.get_verify_messaging_configuration` | `GET https://verify.twilio.com/v2/Services/{service_sid}/MessagingConfigurations/{country}` | no |
| `twilio.create_verify_messaging_configuration` | `POST https://verify.twilio.com/v2/Services/{service_sid}/MessagingConfigurations` | yes |
| `twilio.update_verify_messaging_configuration` | `POST https://verify.twilio.com/v2/Services/{service_sid}/MessagingConfigurations/{country}` | yes |
| `twilio.delete_verify_messaging_configuration` | `DELETE https://verify.twilio.com/v2/Services/{service_sid}/MessagingConfigurations/{country}` | yes |
| `twilio.list_verify_rate_limits` | `GET https://verify.twilio.com/v2/Services/{service_sid}/RateLimits` | no |
| `twilio.get_verify_rate_limit` | `GET https://verify.twilio.com/v2/Services/{service_sid}/RateLimits/{rate_limit_sid}` | no |
| `twilio.create_verify_rate_limit` | `POST https://verify.twilio.com/v2/Services/{service_sid}/RateLimits` | yes |
| `twilio.update_verify_rate_limit` | `POST https://verify.twilio.com/v2/Services/{service_sid}/RateLimits/{rate_limit_sid}` | yes |
| `twilio.delete_verify_rate_limit` | `DELETE https://verify.twilio.com/v2/Services/{service_sid}/RateLimits/{rate_limit_sid}` | yes |
| `twilio.list_verify_rate_limit_buckets` | `GET https://verify.twilio.com/v2/Services/{service_sid}/RateLimits/{rate_limit_sid}/Buckets` | no |
| `twilio.get_verify_rate_limit_bucket` | `GET https://verify.twilio.com/v2/Services/{service_sid}/RateLimits/{rate_limit_sid}/Buckets/{bucket_sid}` | no |
| `twilio.create_verify_rate_limit_bucket` | `POST https://verify.twilio.com/v2/Services/{service_sid}/RateLimits/{rate_limit_sid}/Buckets` | yes |
| `twilio.update_verify_rate_limit_bucket` | `POST https://verify.twilio.com/v2/Services/{service_sid}/RateLimits/{rate_limit_sid}/Buckets/{bucket_sid}` | yes |
| `twilio.delete_verify_rate_limit_bucket` | `DELETE https://verify.twilio.com/v2/Services/{service_sid}/RateLimits/{rate_limit_sid}/Buckets/{bucket_sid}` | yes |
| `twilio.list_verify_entities` | `GET https://verify.twilio.com/v2/Services/{service_sid}/Entities` | no |
| `twilio.get_verify_entity` | `GET https://verify.twilio.com/v2/Services/{service_sid}/Entities/{identity}` | no |
| `twilio.create_verify_entity` | `POST https://verify.twilio.com/v2/Services/{service_sid}/Entities` | yes |
| `twilio.delete_verify_entity` | `DELETE https://verify.twilio.com/v2/Services/{service_sid}/Entities/{identity}` | yes |
| `twilio.list_verify_factors` | `GET https://verify.twilio.com/v2/Services/{service_sid}/Entities/{identity}/Factors` | no |
| `twilio.get_verify_factor` | `GET https://verify.twilio.com/v2/Services/{service_sid}/Entities/{identity}/Factors/{factor_sid}` | no |
| `twilio.create_verify_factor` | `POST https://verify.twilio.com/v2/Services/{service_sid}/Entities/{identity}/Factors` | yes |
| `twilio.update_verify_factor` | `POST https://verify.twilio.com/v2/Services/{service_sid}/Entities/{identity}/Factors/{factor_sid}` | yes |
| `twilio.delete_verify_factor` | `DELETE https://verify.twilio.com/v2/Services/{service_sid}/Entities/{identity}/Factors/{factor_sid}` | yes |
| `twilio.list_verify_challenges` | `GET https://verify.twilio.com/v2/Services/{service_sid}/Entities/{identity}/Challenges` | no |
| `twilio.get_verify_challenge` | `GET https://verify.twilio.com/v2/Services/{service_sid}/Entities/{identity}/Challenges/{challenge_sid}` | no |
| `twilio.create_verify_challenge` | `POST https://verify.twilio.com/v2/Services/{service_sid}/Entities/{identity}/Challenges` | yes |
| `twilio.update_verify_challenge` | `POST https://verify.twilio.com/v2/Services/{service_sid}/Entities/{identity}/Challenges/{challenge_sid}` | yes |
| `twilio.create_verify_challenge_notification` | `POST https://verify.twilio.com/v2/Services/{service_sid}/Entities/{identity}/Challenges/{challenge_sid}/Notifications` | yes |
| `twilio.list_verify_webhooks` | `GET https://verify.twilio.com/v2/Services/{service_sid}/Webhooks` | no |
| `twilio.get_verify_webhook` | `GET https://verify.twilio.com/v2/Services/{service_sid}/Webhooks/{webhook_sid}` | no |
| `twilio.create_verify_webhook` | `POST https://verify.twilio.com/v2/Services/{service_sid}/Webhooks` | yes |
| `twilio.update_verify_webhook` | `POST https://verify.twilio.com/v2/Services/{service_sid}/Webhooks/{webhook_sid}` | yes |
| `twilio.delete_verify_webhook` | `DELETE https://verify.twilio.com/v2/Services/{service_sid}/Webhooks/{webhook_sid}` | yes |
| `twilio.add_verify_safelist_number` | `POST https://verify.twilio.com/v2/SafeList/Numbers` | yes |
| `twilio.get_verify_safelist_number` | `GET https://verify.twilio.com/v2/SafeList/Numbers/{phone_number}` | no |
| `twilio.remove_verify_safelist_number` | `DELETE https://verify.twilio.com/v2/SafeList/Numbers/{phone_number}` | yes |
| `twilio.create_verify_passkey_factor` | `POST https://verify.twilio.com/v2/Services/{service_sid}/Passkeys/Factors` | yes |
| `twilio.verify_verify_passkey_factor` | `POST https://verify.twilio.com/v2/Services/{service_sid}/Passkeys/VerifyFactor` | yes |
| `twilio.create_verify_passkey_challenge` | `POST https://verify.twilio.com/v2/Services/{service_sid}/Passkeys/Challenges` | yes |
| `twilio.approve_verify_passkey_challenge` | `POST https://verify.twilio.com/v2/Services/{service_sid}/Passkeys/ApproveChallenge` | yes |

### Messaging Services and compliance

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_messaging_services` | `GET https://messaging.twilio.com/v1/Services` | no |
| `twilio.get_messaging_service` | `GET https://messaging.twilio.com/v1/Services/{service_sid}` | no |
| `twilio.create_messaging_service` | `POST https://messaging.twilio.com/v1/Services` | yes |
| `twilio.update_messaging_service` | `POST https://messaging.twilio.com/v1/Services/{service_sid}` | yes |
| `twilio.delete_messaging_service` | `DELETE https://messaging.twilio.com/v1/Services/{service_sid}` | yes |
| `twilio.list_messaging_service_phone_numbers` | `GET https://messaging.twilio.com/v1/Services/{service_sid}/PhoneNumbers` | no |
| `twilio.get_messaging_service_phone_number` | `GET https://messaging.twilio.com/v1/Services/{service_sid}/PhoneNumbers/{phone_number_sid}` | no |
| `twilio.add_messaging_service_phone_number` | `POST https://messaging.twilio.com/v1/Services/{service_sid}/PhoneNumbers` | yes |
| `twilio.remove_messaging_service_phone_number` | `DELETE https://messaging.twilio.com/v1/Services/{service_sid}/PhoneNumbers/{phone_number_sid}` | yes |
| `twilio.list_messaging_service_short_codes` | `GET https://messaging.twilio.com/v1/Services/{service_sid}/ShortCodes` | no |
| `twilio.get_messaging_service_short_code` | `GET https://messaging.twilio.com/v1/Services/{service_sid}/ShortCodes/{short_code_sid}` | no |
| `twilio.add_messaging_service_short_code` | `POST https://messaging.twilio.com/v1/Services/{service_sid}/ShortCodes` | yes |
| `twilio.remove_messaging_service_short_code` | `DELETE https://messaging.twilio.com/v1/Services/{service_sid}/ShortCodes/{short_code_sid}` | yes |
| `twilio.list_messaging_service_alpha_senders` | `GET https://messaging.twilio.com/v1/Services/{service_sid}/AlphaSenders` | no |
| `twilio.get_messaging_service_alpha_sender` | `GET https://messaging.twilio.com/v1/Services/{service_sid}/AlphaSenders/{alpha_sender_sid}` | no |
| `twilio.add_messaging_service_alpha_sender` | `POST https://messaging.twilio.com/v1/Services/{service_sid}/AlphaSenders` | yes |
| `twilio.remove_messaging_service_alpha_sender` | `DELETE https://messaging.twilio.com/v1/Services/{service_sid}/AlphaSenders/{alpha_sender_sid}` | yes |
| `twilio.list_messaging_service_destination_alpha_senders` | `GET https://messaging.twilio.com/v1/Services/{service_sid}/DestinationAlphaSenders` | no |
| `twilio.get_messaging_service_destination_alpha_sender` | `GET https://messaging.twilio.com/v1/Services/{service_sid}/DestinationAlphaSenders/{destination_alpha_sender_sid}` | no |
| `twilio.add_messaging_service_destination_alpha_sender` | `POST https://messaging.twilio.com/v1/Services/{service_sid}/DestinationAlphaSenders` | yes |
| `twilio.remove_messaging_service_destination_alpha_sender` | `DELETE https://messaging.twilio.com/v1/Services/{service_sid}/DestinationAlphaSenders/{destination_alpha_sender_sid}` | yes |
| `twilio.list_messaging_service_channel_senders` | `GET https://messaging.twilio.com/v1/Services/{service_sid}/ChannelSenders` | no |
| `twilio.get_messaging_service_channel_sender` | `GET https://messaging.twilio.com/v1/Services/{service_sid}/ChannelSenders/{channel_sender_sid}` | no |
| `twilio.add_messaging_service_channel_sender` | `POST https://messaging.twilio.com/v1/Services/{service_sid}/ChannelSenders` | yes |
| `twilio.remove_messaging_service_channel_sender` | `DELETE https://messaging.twilio.com/v1/Services/{service_sid}/ChannelSenders/{channel_sender_sid}` | yes |
| `twilio.list_messaging_usecases` | `GET https://messaging.twilio.com/v1/Services/Usecases` | no |
| `twilio.list_us_a2p_campaigns` | `GET https://messaging.twilio.com/v1/Services/{service_sid}/Compliance/Usa2p` | no |
| `twilio.get_us_a2p_campaign` | `GET https://messaging.twilio.com/v1/Services/{service_sid}/Compliance/Usa2p/{campaign_sid}` | no |
| `twilio.create_us_a2p_campaign` | `POST https://messaging.twilio.com/v1/Services/{service_sid}/Compliance/Usa2p` | yes |
| `twilio.update_us_a2p_campaign` | `POST https://messaging.twilio.com/v1/Services/{service_sid}/Compliance/Usa2p/{campaign_sid}` | yes |
| `twilio.delete_us_a2p_campaign` | `DELETE https://messaging.twilio.com/v1/Services/{service_sid}/Compliance/Usa2p/{campaign_sid}` | yes |
| `twilio.list_us_a2p_campaign_usecases` | `GET https://messaging.twilio.com/v1/Services/{service_sid}/Compliance/Usa2p/Usecases` | no |
| `twilio.create_preregistered_us_a2p_campaign` | `POST https://messaging.twilio.com/v1/Services/PreregisteredUsa2p` | yes |
| `twilio.list_brand_registrations` | `GET https://messaging.twilio.com/v1/a2p/BrandRegistrations` | no |
| `twilio.get_brand_registration` | `GET https://messaging.twilio.com/v1/a2p/BrandRegistrations/{brand_registration_sid}` | no |
| `twilio.create_brand_registration` | `POST https://messaging.twilio.com/v1/a2p/BrandRegistrations` | yes |
| `twilio.update_brand_registration` | `POST https://messaging.twilio.com/v1/a2p/BrandRegistrations/{brand_registration_sid}` | yes |
| `twilio.create_brand_registration_otp` | `POST https://messaging.twilio.com/v1/a2p/BrandRegistrations/{brand_registration_sid}/SmsOtp` | yes |
| `twilio.list_brand_vettings` | `GET https://messaging.twilio.com/v1/a2p/BrandRegistrations/{brand_registration_sid}/Vettings` | no |
| `twilio.get_brand_vetting` | `GET https://messaging.twilio.com/v1/a2p/BrandRegistrations/{brand_registration_sid}/Vettings/{brand_vetting_sid}` | no |
| `twilio.create_brand_vetting` | `POST https://messaging.twilio.com/v1/a2p/BrandRegistrations/{brand_registration_sid}/Vettings` | yes |
| `twilio.list_tollfree_verifications` | `GET https://messaging.twilio.com/v1/Tollfree/Verifications` | no |
| `twilio.get_tollfree_verification` | `GET https://messaging.twilio.com/v1/Tollfree/Verifications/{tollfree_verification_sid}` | no |
| `twilio.create_tollfree_verification` | `POST https://messaging.twilio.com/v1/Tollfree/Verifications` | yes |
| `twilio.update_tollfree_verification` | `POST https://messaging.twilio.com/v1/Tollfree/Verifications/{tollfree_verification_sid}` | yes |
| `twilio.delete_tollfree_verification` | `DELETE https://messaging.twilio.com/v1/Tollfree/Verifications/{tollfree_verification_sid}` | yes |
| `twilio.get_messaging_deactivations` | `GET https://messaging.twilio.com/v1/Deactivations` | no |
| `twilio.get_link_shortening_domain_config` | `GET https://messaging.twilio.com/v1/LinkShortening/Domains/{domain_sid}/Config` | no |
| `twilio.update_link_shortening_domain_config` | `POST https://messaging.twilio.com/v1/LinkShortening/Domains/{domain_sid}/Config` | yes |
| `twilio.get_messaging_service_domain_config` | `GET https://messaging.twilio.com/v1/LinkShortening/MessagingService/{messaging_service_sid}/DomainConfig` | no |
| `twilio.validate_link_shortening_domain_dns` | `GET https://messaging.twilio.com/v1/LinkShortening/Domains/{domain_sid}/ValidateDns` | no |
| `twilio.get_link_shortening_domain_cert` | `GET https://messaging.twilio.com/v1/LinkShortening/Domains/{domain_sid}/Certificate` | no |
| `twilio.update_link_shortening_domain_cert` | `POST https://messaging.twilio.com/v1/LinkShortening/Domains/{domain_sid}/Certificate` | yes |
| `twilio.delete_link_shortening_domain_cert` | `DELETE https://messaging.twilio.com/v1/LinkShortening/Domains/{domain_sid}/Certificate` | yes |
| `twilio.request_link_shortening_managed_cert` | `POST https://messaging.twilio.com/v1/LinkShortening/Domains/{domain_sid}/RequestManagedCert` | yes |
| `twilio.add_link_shortening_messaging_service` | `POST https://messaging.twilio.com/v1/LinkShortening/Domains/{domain_sid}/MessagingServices/{messaging_service_sid}` | yes |
| `twilio.remove_link_shortening_messaging_service` | `DELETE https://messaging.twilio.com/v1/LinkShortening/Domains/{domain_sid}/MessagingServices/{messaging_service_sid}` | yes |
| `twilio.get_messaging_service_link_shortening_domain` | `GET https://messaging.twilio.com/v1/LinkShortening/MessagingServices/{messaging_service_sid}/Domain` | no |

### Lookups

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.bulk_lookup_numbers` | `POST https://lookups.twilio.com/v2/batch/query` | yes |
| `twilio.get_lookup_rate_limits` | `GET https://lookups.twilio.com/v2/RateLimits` | no |
| `twilio.get_lookup_field_rate_limit` | `GET https://lookups.twilio.com/v2/RateLimits/Fields/{field}/Bucket/{bucket}` | no |
| `twilio.update_lookup_field_rate_limit` | `PUT https://lookups.twilio.com/v2/RateLimits/Fields/{field}/Bucket/{bucket}` | yes |
| `twilio.delete_lookup_field_rate_limit` | `DELETE https://lookups.twilio.com/v2/RateLimits/Fields/{field}/Bucket/{bucket}` | yes |
| `twilio.get_lookup_override` | `GET https://lookups.twilio.com/v2/PhoneNumbers/{phone_number}/Overrides/{field}` | no |
| `twilio.create_lookup_override` | `POST https://lookups.twilio.com/v2/PhoneNumbers/{phone_number}/Overrides/{field}` | yes |
| `twilio.update_lookup_override` | `PUT https://lookups.twilio.com/v2/PhoneNumbers/{phone_number}/Overrides/{field}` | yes |
| `twilio.delete_lookup_override` | `DELETE https://lookups.twilio.com/v2/PhoneNumbers/{phone_number}/Overrides/{field}` | yes |

### Pricing

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_messaging_pricing_countries` | `GET https://pricing.twilio.com/v1/Messaging/Countries` | no |
| `twilio.get_messaging_pricing` | `GET https://pricing.twilio.com/v1/Messaging/Countries/{iso_country}` | no |
| `twilio.list_phone_number_pricing_countries` | `GET https://pricing.twilio.com/v1/PhoneNumbers/Countries` | no |
| `twilio.get_phone_number_pricing` | `GET https://pricing.twilio.com/v1/PhoneNumbers/Countries/{iso_country}` | no |
| `twilio.list_voice_pricing_countries` | `GET https://pricing.twilio.com/v2/Voice/Countries` | no |
| `twilio.get_voice_pricing` | `GET https://pricing.twilio.com/v2/Voice/Countries/{iso_country}` | no |
| `twilio.get_voice_number_pricing` | `GET https://pricing.twilio.com/v2/Voice/Numbers/{destination_number}` | no |
| `twilio.list_trunking_pricing_countries` | `GET https://pricing.twilio.com/v2/Trunking/Countries` | no |
| `twilio.get_trunking_pricing` | `GET https://pricing.twilio.com/v2/Trunking/Countries/{iso_country}` | no |
| `twilio.get_trunking_number_pricing` | `GET https://pricing.twilio.com/v2/Trunking/Numbers/{destination_number}` | no |

### Monitor (alerts and audit events)

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_alerts` | `GET https://monitor.twilio.com/v1/Alerts` | no |
| `twilio.get_alert` | `GET https://monitor.twilio.com/v1/Alerts/{alert_sid}` | no |
| `twilio.list_monitor_events` | `GET https://monitor.twilio.com/v1/Events` | no |
| `twilio.get_monitor_event` | `GET https://monitor.twilio.com/v1/Events/{event_sid}` | no |

### Accounts (consents, contacts, credentials, safe list)

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.create_accounts_bulk_consents` | `POST https://accounts.twilio.com/v1/Consents/Bulk` | yes |
| `twilio.create_accounts_bulk_contacts` | `POST https://accounts.twilio.com/v1/Contacts/Bulk` | yes |
| `twilio.list_accounts_credential_aws` | `GET https://accounts.twilio.com/v1/Credentials/AWS` | no |
| `twilio.create_accounts_credential_aws` | `POST https://accounts.twilio.com/v1/Credentials/AWS` | yes |
| `twilio.get_accounts_credential_aws` | `GET https://accounts.twilio.com/v1/Credentials/AWS/{aws_sid}` | no |
| `twilio.update_accounts_credential_aws` | `POST https://accounts.twilio.com/v1/Credentials/AWS/{aws_sid}` | yes |
| `twilio.delete_accounts_credential_aws` | `DELETE https://accounts.twilio.com/v1/Credentials/AWS/{aws_sid}` | yes |
| `twilio.list_accounts_credential_public_keys` | `GET https://accounts.twilio.com/v1/Credentials/PublicKeys` | no |
| `twilio.create_accounts_credential_public_key` | `POST https://accounts.twilio.com/v1/Credentials/PublicKeys` | yes |
| `twilio.get_accounts_credential_public_key` | `GET https://accounts.twilio.com/v1/Credentials/PublicKeys/{public_key_sid}` | no |
| `twilio.update_accounts_credential_public_key` | `POST https://accounts.twilio.com/v1/Credentials/PublicKeys/{public_key_sid}` | yes |
| `twilio.delete_accounts_credential_public_key` | `DELETE https://accounts.twilio.com/v1/Credentials/PublicKeys/{public_key_sid}` | yes |
| `twilio.get_accounts_messaging_geopermissions` | `GET https://accounts.twilio.com/v1/Messaging/GeoPermissions` | no |
| `twilio.update_accounts_messaging_geopermissions` | `PATCH https://accounts.twilio.com/v1/Messaging/GeoPermissions` | yes |
| `twilio.get_accounts_safelist` | `GET https://accounts.twilio.com/v1/SafeList/Numbers` | no |
| `twilio.create_accounts_safelist` | `POST https://accounts.twilio.com/v1/SafeList/Numbers` | yes |
| `twilio.delete_accounts_safelist` | `DELETE https://accounts.twilio.com/v1/SafeList/Numbers` | yes |

### Bulk Exports

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.get_bulk_export_day` | `GET https://bulkexports.twilio.com/v1/Exports/{resource_type}/Days/{day}` | no |
| `twilio.list_bulk_export_days` | `GET https://bulkexports.twilio.com/v1/Exports/{resource_type}/Days` | no |
| `twilio.get_bulk_export` | `GET https://bulkexports.twilio.com/v1/Exports/{resource_type}` | no |
| `twilio.get_bulk_export_configuration` | `GET https://bulkexports.twilio.com/v1/Exports/{resource_type}/Configuration` | no |
| `twilio.update_bulk_export_configuration` | `POST https://bulkexports.twilio.com/v1/Exports/{resource_type}/Configuration` | yes |
| `twilio.list_bulk_export_custom_jobs` | `GET https://bulkexports.twilio.com/v1/Exports/{resource_type}/Jobs` | no |
| `twilio.create_bulk_export_custom_job` | `POST https://bulkexports.twilio.com/v1/Exports/{resource_type}/Jobs` | yes |
| `twilio.get_bulk_export_job` | `GET https://bulkexports.twilio.com/v1/Exports/Jobs/{job_sid}` | no |
| `twilio.delete_bulk_export_job` | `DELETE https://bulkexports.twilio.com/v1/Exports/Jobs/{job_sid}` | yes |

### Content templates

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.create_content_approval_request` | `POST https://content.twilio.com/v1/Content/{content_sid}/ApprovalRequests/whatsapp` | yes |
| `twilio.get_content_approvals` | `GET https://content.twilio.com/v1/Content/{content_sid}/ApprovalRequests` | no |
| `twilio.get_content` | `GET https://content.twilio.com/v1/Content/{content_sid}` | no |
| `twilio.update_content` | `PUT https://content.twilio.com/v1/Content/{content_sid}` | yes |
| `twilio.delete_content` | `DELETE https://content.twilio.com/v1/Content/{content_sid}` | yes |
| `twilio.create_content` | `POST https://content.twilio.com/v1/Content` | yes |
| `twilio.list_legacy_contents` | `GET https://content.twilio.com/v1/LegacyContent` | no |
| `twilio.list_contents` | `GET https://content.twilio.com/v2/Content` | no |
| `twilio.list_content_and_approvals` | `GET https://content.twilio.com/v2/ContentAndApprovals` | no |

### Conversations

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.get_conversations_configuration` | `GET https://conversations.twilio.com/v1/Configuration` | no |
| `twilio.update_conversations_configuration` | `POST https://conversations.twilio.com/v1/Configuration` | yes |
| `twilio.list_conversations_configuration_addresses` | `GET https://conversations.twilio.com/v1/Configuration/Addresses` | no |
| `twilio.create_conversations_configuration_address` | `POST https://conversations.twilio.com/v1/Configuration/Addresses` | yes |
| `twilio.get_conversations_configuration_address` | `GET https://conversations.twilio.com/v1/Configuration/Addresses/{address_sid}` | no |
| `twilio.update_conversations_configuration_address` | `POST https://conversations.twilio.com/v1/Configuration/Addresses/{address_sid}` | yes |
| `twilio.delete_conversations_configuration_address` | `DELETE https://conversations.twilio.com/v1/Configuration/Addresses/{address_sid}` | yes |
| `twilio.get_conversations_configuration_webhook` | `GET https://conversations.twilio.com/v1/Configuration/Webhooks` | no |
| `twilio.update_conversations_configuration_webhook` | `POST https://conversations.twilio.com/v1/Configuration/Webhooks` | yes |
| `twilio.list_conversations` | `GET https://conversations.twilio.com/v1/Conversations` | no |
| `twilio.create_conversation` | `POST https://conversations.twilio.com/v1/Conversations` | yes |
| `twilio.get_conversation` | `GET https://conversations.twilio.com/v1/Conversations/{conversation_sid}` | no |
| `twilio.update_conversation` | `POST https://conversations.twilio.com/v1/Conversations/{conversation_sid}` | yes |
| `twilio.delete_conversation` | `DELETE https://conversations.twilio.com/v1/Conversations/{conversation_sid}` | yes |
| `twilio.list_conversation_messages` | `GET https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Messages` | no |
| `twilio.create_conversation_message` | `POST https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Messages` | yes |
| `twilio.get_conversation_message` | `GET https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Messages/{message_sid}` | no |
| `twilio.update_conversation_message` | `POST https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Messages/{message_sid}` | yes |
| `twilio.delete_conversation_message` | `DELETE https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Messages/{message_sid}` | yes |
| `twilio.get_conversation_message_receipt` | `GET https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Messages/{message_sid}/Receipts/{receipt_sid}` | no |
| `twilio.list_conversation_message_receipts` | `GET https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Messages/{message_sid}/Receipts` | no |
| `twilio.list_conversation_participants` | `GET https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Participants` | no |
| `twilio.create_conversation_participant` | `POST https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Participants` | yes |
| `twilio.get_conversation_participant` | `GET https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Participants/{participant_sid}` | no |
| `twilio.update_conversation_participant` | `POST https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Participants/{participant_sid}` | yes |
| `twilio.delete_conversation_participant` | `DELETE https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Participants/{participant_sid}` | yes |
| `twilio.list_conversation_scoped_webhooks` | `GET https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Webhooks` | no |
| `twilio.create_conversation_scoped_webhook` | `POST https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Webhooks` | yes |
| `twilio.get_conversation_scoped_webhook` | `GET https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Webhooks/{webhook_sid}` | no |
| `twilio.update_conversation_scoped_webhook` | `POST https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Webhooks/{webhook_sid}` | yes |
| `twilio.delete_conversation_scoped_webhook` | `DELETE https://conversations.twilio.com/v1/Conversations/{conversation_sid}/Webhooks/{webhook_sid}` | yes |
| `twilio.create_conversation_with_participants` | `POST https://conversations.twilio.com/v1/ConversationWithParticipants` | yes |
| `twilio.list_conversations_credentials` | `GET https://conversations.twilio.com/v1/Credentials` | no |
| `twilio.create_conversations_credential` | `POST https://conversations.twilio.com/v1/Credentials` | yes |
| `twilio.get_conversations_credential` | `GET https://conversations.twilio.com/v1/Credentials/{credential_sid}` | no |
| `twilio.update_conversations_credential` | `POST https://conversations.twilio.com/v1/Credentials/{credential_sid}` | yes |
| `twilio.delete_conversations_credential` | `DELETE https://conversations.twilio.com/v1/Credentials/{credential_sid}` | yes |
| `twilio.list_conversations_participant_conversations` | `GET https://conversations.twilio.com/v1/ParticipantConversations` | no |
| `twilio.list_conversations_roles` | `GET https://conversations.twilio.com/v1/Roles` | no |
| `twilio.create_conversations_role` | `POST https://conversations.twilio.com/v1/Roles` | yes |
| `twilio.get_conversations_role` | `GET https://conversations.twilio.com/v1/Roles/{role_sid}` | no |
| `twilio.update_conversations_role` | `POST https://conversations.twilio.com/v1/Roles/{role_sid}` | yes |
| `twilio.delete_conversations_role` | `DELETE https://conversations.twilio.com/v1/Roles/{role_sid}` | yes |
| `twilio.list_conversations_services` | `GET https://conversations.twilio.com/v1/Services` | no |
| `twilio.create_conversations_service` | `POST https://conversations.twilio.com/v1/Services` | yes |
| `twilio.get_conversations_service` | `GET https://conversations.twilio.com/v1/Services/{service_sid}` | no |
| `twilio.delete_conversations_service` | `DELETE https://conversations.twilio.com/v1/Services/{service_sid}` | yes |
| `twilio.get_conversations_service_binding` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Bindings/{binding_sid}` | no |
| `twilio.delete_conversations_service_binding` | `DELETE https://conversations.twilio.com/v1/Services/{chat_service_sid}/Bindings/{binding_sid}` | yes |
| `twilio.list_conversations_service_bindings` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Bindings` | no |
| `twilio.get_conversations_service_configuration` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Configuration` | no |
| `twilio.update_conversations_service_configuration` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Configuration` | yes |
| `twilio.list_conversations_service_conversations` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations` | no |
| `twilio.create_conversations_service_conversation` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations` | yes |
| `twilio.get_conversations_service_conversation` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}` | no |
| `twilio.update_conversations_service_conversation` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}` | yes |
| `twilio.delete_conversations_service_conversation` | `DELETE https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}` | yes |
| `twilio.list_conversations_service_conversation_messages` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Messages` | no |
| `twilio.create_conversations_service_conversation_message` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Messages` | yes |
| `twilio.get_conversations_service_conversation_message` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Messages/{message_sid}` | no |
| `twilio.update_conversations_service_conversation_message` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Messages/{message_sid}` | yes |
| `twilio.delete_conversations_service_conversation_message` | `DELETE https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Messages/{message_sid}` | yes |
| `twilio.get_conversations_service_conversation_message_receipt` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Messages/{message_sid}/Receipts/{receipt_sid}` | no |
| `twilio.list_conversations_service_conversation_message_receipts` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Messages/{message_sid}/Receipts` | no |
| `twilio.list_conversations_service_conversation_participants` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Participants` | no |
| `twilio.create_conversations_service_conversation_participant` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Participants` | yes |
| `twilio.get_conversations_service_conversation_participant` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Participants/{participant_sid}` | no |
| `twilio.update_conversations_service_conversation_participant` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Participants/{participant_sid}` | yes |
| `twilio.delete_conversations_service_conversation_participant` | `DELETE https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Participants/{participant_sid}` | yes |
| `twilio.list_conversations_service_conversation_scoped_webhooks` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Webhooks` | no |
| `twilio.create_conversations_service_conversation_scoped_webhook` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Webhooks` | yes |
| `twilio.get_conversations_service_conversation_scoped_webhook` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Webhooks/{webhook_sid}` | no |
| `twilio.update_conversations_service_conversation_scoped_webhook` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Webhooks/{webhook_sid}` | yes |
| `twilio.delete_conversations_service_conversation_scoped_webhook` | `DELETE https://conversations.twilio.com/v1/Services/{chat_service_sid}/Conversations/{conversation_sid}/Webhooks/{webhook_sid}` | yes |
| `twilio.create_conversations_service_conversation_with_participants` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/ConversationWithParticipants` | yes |
| `twilio.get_conversations_service_notification` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Configuration/Notifications` | no |
| `twilio.update_conversations_service_notification` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Configuration/Notifications` | yes |
| `twilio.list_conversations_service_participant_conversations` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/ParticipantConversations` | no |
| `twilio.list_conversations_service_roles` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Roles` | no |
| `twilio.create_conversations_service_role` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Roles` | yes |
| `twilio.get_conversations_service_role` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Roles/{role_sid}` | no |
| `twilio.update_conversations_service_role` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Roles/{role_sid}` | yes |
| `twilio.delete_conversations_service_role` | `DELETE https://conversations.twilio.com/v1/Services/{chat_service_sid}/Roles/{role_sid}` | yes |
| `twilio.list_conversations_service_users` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Users` | no |
| `twilio.create_conversations_service_user` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Users` | yes |
| `twilio.get_conversations_service_user` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Users/{user_sid}` | no |
| `twilio.update_conversations_service_user` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Users/{user_sid}` | yes |
| `twilio.delete_conversations_service_user` | `DELETE https://conversations.twilio.com/v1/Services/{chat_service_sid}/Users/{user_sid}` | yes |
| `twilio.get_conversations_service_user_conversation` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Users/{user_sid}/Conversations/{conversation_sid}` | no |
| `twilio.update_conversations_service_user_conversation` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Users/{user_sid}/Conversations/{conversation_sid}` | yes |
| `twilio.delete_conversations_service_user_conversation` | `DELETE https://conversations.twilio.com/v1/Services/{chat_service_sid}/Users/{user_sid}/Conversations/{conversation_sid}` | yes |
| `twilio.list_conversations_service_user_conversations` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Users/{user_sid}/Conversations` | no |
| `twilio.get_conversations_service_webhook_configuration` | `GET https://conversations.twilio.com/v1/Services/{chat_service_sid}/Configuration/Webhooks` | no |
| `twilio.update_conversations_service_webhook_configuration` | `POST https://conversations.twilio.com/v1/Services/{chat_service_sid}/Configuration/Webhooks` | yes |
| `twilio.list_conversations_users` | `GET https://conversations.twilio.com/v1/Users` | no |
| `twilio.create_conversations_user` | `POST https://conversations.twilio.com/v1/Users` | yes |
| `twilio.get_conversations_user` | `GET https://conversations.twilio.com/v1/Users/{user_sid}` | no |
| `twilio.update_conversations_user` | `POST https://conversations.twilio.com/v1/Users/{user_sid}` | yes |
| `twilio.delete_conversations_user` | `DELETE https://conversations.twilio.com/v1/Users/{user_sid}` | yes |
| `twilio.get_conversations_user_conversation` | `GET https://conversations.twilio.com/v1/Users/{user_sid}/Conversations/{conversation_sid}` | no |
| `twilio.update_conversations_user_conversation` | `POST https://conversations.twilio.com/v1/Users/{user_sid}/Conversations/{conversation_sid}` | yes |
| `twilio.delete_conversations_user_conversation` | `DELETE https://conversations.twilio.com/v1/Users/{user_sid}/Conversations/{conversation_sid}` | yes |
| `twilio.list_conversations_user_conversations` | `GET https://conversations.twilio.com/v1/Users/{user_sid}/Conversations` | no |

### Event Streams

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_event_types` | `GET https://events.twilio.com/v1/Types` | no |
| `twilio.get_event_type` | `GET https://events.twilio.com/v1/Types/{type}` | no |
| `twilio.get_events_schema` | `GET https://events.twilio.com/v1/Schemas/{id}` | no |
| `twilio.list_events_schema_versions` | `GET https://events.twilio.com/v1/Schemas/{id}/Versions` | no |
| `twilio.get_events_schema_version` | `GET https://events.twilio.com/v1/Schemas/{id}/Versions/{schema_version}` | no |
| `twilio.get_events_sink` | `GET https://events.twilio.com/v1/Sinks/{sink_sid}` | no |
| `twilio.update_events_sink` | `POST https://events.twilio.com/v1/Sinks/{sink_sid}` | yes |
| `twilio.delete_events_sink` | `DELETE https://events.twilio.com/v1/Sinks/{sink_sid}` | yes |
| `twilio.list_events_sinks` | `GET https://events.twilio.com/v1/Sinks` | no |
| `twilio.create_events_sink` | `POST https://events.twilio.com/v1/Sinks` | yes |
| `twilio.create_events_sink_test` | `POST https://events.twilio.com/v1/Sinks/{sink_sid}/Test` | yes |
| `twilio.create_events_sink_validate` | `POST https://events.twilio.com/v1/Sinks/{sink_sid}/Validate` | yes |
| `twilio.list_events_subscribed_events` | `GET https://events.twilio.com/v1/Subscriptions/{subscription_sid}/SubscribedEvents` | no |
| `twilio.create_events_subscribed_event` | `POST https://events.twilio.com/v1/Subscriptions/{subscription_sid}/SubscribedEvents` | yes |
| `twilio.get_events_subscribed_event` | `GET https://events.twilio.com/v1/Subscriptions/{subscription_sid}/SubscribedEvents/{type}` | no |
| `twilio.update_events_subscribed_event` | `POST https://events.twilio.com/v1/Subscriptions/{subscription_sid}/SubscribedEvents/{type}` | yes |
| `twilio.delete_events_subscribed_event` | `DELETE https://events.twilio.com/v1/Subscriptions/{subscription_sid}/SubscribedEvents/{type}` | yes |
| `twilio.list_events_subscriptions` | `GET https://events.twilio.com/v1/Subscriptions` | no |
| `twilio.create_events_subscription` | `POST https://events.twilio.com/v1/Subscriptions` | yes |
| `twilio.get_events_subscription` | `GET https://events.twilio.com/v1/Subscriptions/{subscription_sid}` | no |
| `twilio.update_events_subscription` | `POST https://events.twilio.com/v1/Subscriptions/{subscription_sid}` | yes |
| `twilio.delete_events_subscription` | `DELETE https://events.twilio.com/v1/Subscriptions/{subscription_sid}` | yes |

### Flex

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_flex_channels` | `GET https://flex-api.twilio.com/v1/Channels` | no |
| `twilio.create_flex_channel` | `POST https://flex-api.twilio.com/v1/Channels` | yes |
| `twilio.get_flex_channel` | `GET https://flex-api.twilio.com/v1/Channels/{channel_sid}` | no |
| `twilio.delete_flex_channel` | `DELETE https://flex-api.twilio.com/v1/Channels/{channel_sid}` | yes |
| `twilio.get_flex_configuration` | `GET https://flex-api.twilio.com/v1/Configuration` | no |
| `twilio.update_flex_configuration` | `POST https://flex-api.twilio.com/v1/Configuration` | yes |
| `twilio.list_flex_configured_plugins` | `GET https://flex-api.twilio.com/v1/PluginService/Configurations/{configuration_sid}/Plugins` | no |
| `twilio.get_flex_configured_plugin` | `GET https://flex-api.twilio.com/v1/PluginService/Configurations/{configuration_sid}/Plugins/{plugin_sid}` | no |
| `twilio.list_flex_flows` | `GET https://flex-api.twilio.com/v1/FlexFlows` | no |
| `twilio.create_flex_flow` | `POST https://flex-api.twilio.com/v1/FlexFlows` | yes |
| `twilio.get_flex_flow` | `GET https://flex-api.twilio.com/v1/FlexFlows/{flex_flow_sid}` | no |
| `twilio.update_flex_flow` | `POST https://flex-api.twilio.com/v1/FlexFlows/{flex_flow_sid}` | yes |
| `twilio.delete_flex_flow` | `DELETE https://flex-api.twilio.com/v1/FlexFlows/{flex_flow_sid}` | yes |
| `twilio.list_flex_insights_assessments` | `GET https://flex-api.twilio.com/v1/Insights/QualityManagement/Assessments` | no |
| `twilio.create_flex_insights_assessments` | `POST https://flex-api.twilio.com/v1/Insights/QualityManagement/Assessments` | yes |
| `twilio.update_flex_insights_assessments` | `POST https://flex-api.twilio.com/v1/Insights/QualityManagement/Assessments/{assessment_sid}` | yes |
| `twilio.list_flex_insights_assessments_comments` | `GET https://flex-api.twilio.com/v1/Insights/QualityManagement/Assessments/Comments` | no |
| `twilio.create_flex_insights_assessments_comment` | `POST https://flex-api.twilio.com/v1/Insights/QualityManagement/Assessments/Comments` | yes |
| `twilio.list_flex_insights_conversations` | `GET https://flex-api.twilio.com/v1/Insights/Conversations` | no |
| `twilio.list_flex_insights_questionnaires` | `GET https://flex-api.twilio.com/v1/Insights/QualityManagement/Questionnaires` | no |
| `twilio.create_flex_insights_questionnaires` | `POST https://flex-api.twilio.com/v1/Insights/QualityManagement/Questionnaires` | yes |
| `twilio.get_flex_insights_questionnaires` | `GET https://flex-api.twilio.com/v1/Insights/QualityManagement/Questionnaires/{questionnaire_sid}` | no |
| `twilio.update_flex_insights_questionnaires` | `POST https://flex-api.twilio.com/v1/Insights/QualityManagement/Questionnaires/{questionnaire_sid}` | yes |
| `twilio.delete_flex_insights_questionnaires` | `DELETE https://flex-api.twilio.com/v1/Insights/QualityManagement/Questionnaires/{questionnaire_sid}` | yes |
| `twilio.list_flex_insights_questionnaires_categories` | `GET https://flex-api.twilio.com/v1/Insights/QualityManagement/Categories` | no |
| `twilio.create_flex_insights_questionnaires_category` | `POST https://flex-api.twilio.com/v1/Insights/QualityManagement/Categories` | yes |
| `twilio.update_flex_insights_questionnaires_category` | `POST https://flex-api.twilio.com/v1/Insights/QualityManagement/Categories/{category_sid}` | yes |
| `twilio.delete_flex_insights_questionnaires_category` | `DELETE https://flex-api.twilio.com/v1/Insights/QualityManagement/Categories/{category_sid}` | yes |
| `twilio.list_flex_insights_questionnaires_questions` | `GET https://flex-api.twilio.com/v1/Insights/QualityManagement/Questions` | no |
| `twilio.create_flex_insights_questionnaires_question` | `POST https://flex-api.twilio.com/v1/Insights/QualityManagement/Questions` | yes |
| `twilio.update_flex_insights_questionnaires_question` | `POST https://flex-api.twilio.com/v1/Insights/QualityManagement/Questions/{question_sid}` | yes |
| `twilio.delete_flex_insights_questionnaires_question` | `DELETE https://flex-api.twilio.com/v1/Insights/QualityManagement/Questions/{question_sid}` | yes |
| `twilio.list_flex_insights_segments` | `GET https://flex-api.twilio.com/v1/Insights/Segments` | no |
| `twilio.create_flex_insights_session` | `POST https://flex-api.twilio.com/v1/Insights/Session` | yes |
| `twilio.get_flex_insights_settings_answersets` | `GET https://flex-api.twilio.com/v1/Insights/QualityManagement/Settings/AnswerSets` | no |
| `twilio.get_flex_insights_settings_comment` | `GET https://flex-api.twilio.com/v1/Insights/QualityManagement/Settings/CommentTags` | no |
| `twilio.get_flex_insights_user_roles` | `GET https://flex-api.twilio.com/v1/Insights/UserRoles` | no |
| `twilio.get_flex_interaction` | `GET https://flex-api.twilio.com/v1/Interactions/{interaction_sid}` | no |
| `twilio.update_flex_interaction` | `POST https://flex-api.twilio.com/v1/Interactions/{interaction_sid}` | yes |
| `twilio.create_flex_interaction` | `POST https://flex-api.twilio.com/v1/Interactions` | yes |
| `twilio.get_flex_interaction_channel` | `GET https://flex-api.twilio.com/v1/Interactions/{interaction_sid}/Channels/{channel_sid}` | no |
| `twilio.update_flex_interaction_channel` | `POST https://flex-api.twilio.com/v1/Interactions/{interaction_sid}/Channels/{channel_sid}` | yes |
| `twilio.list_flex_interaction_channels` | `GET https://flex-api.twilio.com/v1/Interactions/{interaction_sid}/Channels` | no |
| `twilio.list_flex_interaction_channel_invites` | `GET https://flex-api.twilio.com/v1/Interactions/{interaction_sid}/Channels/{channel_sid}/Invites` | no |
| `twilio.create_flex_interaction_channel_invite` | `POST https://flex-api.twilio.com/v1/Interactions/{interaction_sid}/Channels/{channel_sid}/Invites` | yes |
| `twilio.list_flex_interaction_channel_participants` | `GET https://flex-api.twilio.com/v1/Interactions/{interaction_sid}/Channels/{channel_sid}/Participants` | no |
| `twilio.create_flex_interaction_channel_participant` | `POST https://flex-api.twilio.com/v1/Interactions/{interaction_sid}/Channels/{channel_sid}/Participants` | yes |
| `twilio.update_flex_interaction_channel_participant` | `POST https://flex-api.twilio.com/v1/Interactions/{interaction_sid}/Channels/{channel_sid}/Participants/{participant_sid}` | yes |
| `twilio.create_flex_interaction_transfer` | `POST https://flex-api.twilio.com/v1/Interactions/{interaction_sid}/Channels/{channel_sid}/Transfers` | yes |
| `twilio.get_flex_interaction_transfer` | `GET https://flex-api.twilio.com/v1/Interactions/{interaction_sid}/Channels/{channel_sid}/Transfers/{transfer_sid}` | no |
| `twilio.update_flex_interaction_transfer` | `POST https://flex-api.twilio.com/v1/Interactions/{interaction_sid}/Channels/{channel_sid}/Transfers/{transfer_sid}` | yes |
| `twilio.list_flex_plugins` | `GET https://flex-api.twilio.com/v1/PluginService/Plugins` | no |
| `twilio.create_flex_plugin` | `POST https://flex-api.twilio.com/v1/PluginService/Plugins` | yes |
| `twilio.get_flex_plugin` | `GET https://flex-api.twilio.com/v1/PluginService/Plugins/{plugin_sid}` | no |
| `twilio.update_flex_plugin` | `POST https://flex-api.twilio.com/v1/PluginService/Plugins/{plugin_sid}` | yes |
| `twilio.update_flex_plugin_archive` | `POST https://flex-api.twilio.com/v1/PluginService/Plugins/{plugin_sid}/Archive` | yes |
| `twilio.list_flex_plugin_configurations` | `GET https://flex-api.twilio.com/v1/PluginService/Configurations` | no |
| `twilio.create_flex_plugin_configuration` | `POST https://flex-api.twilio.com/v1/PluginService/Configurations` | yes |
| `twilio.get_flex_plugin_configuration` | `GET https://flex-api.twilio.com/v1/PluginService/Configurations/{configuration_sid}` | no |
| `twilio.update_flex_plugin_configuration_archive` | `POST https://flex-api.twilio.com/v1/PluginService/Configurations/{configuration_sid}/Archive` | yes |
| `twilio.list_flex_plugin_releases` | `GET https://flex-api.twilio.com/v1/PluginService/Releases` | no |
| `twilio.create_flex_plugin_release` | `POST https://flex-api.twilio.com/v1/PluginService/Releases` | yes |
| `twilio.get_flex_plugin_release` | `GET https://flex-api.twilio.com/v1/PluginService/Releases/{release_sid}` | no |
| `twilio.list_flex_plugin_versions` | `GET https://flex-api.twilio.com/v1/PluginService/Plugins/{plugin_sid}/Versions` | no |
| `twilio.create_flex_plugin_version` | `POST https://flex-api.twilio.com/v1/PluginService/Plugins/{plugin_sid}/Versions` | yes |
| `twilio.get_flex_plugin_version` | `GET https://flex-api.twilio.com/v1/PluginService/Plugins/{plugin_sid}/Versions/{version_sid}` | no |
| `twilio.update_flex_plugin_version_archive` | `POST https://flex-api.twilio.com/v1/PluginService/Plugins/{plugin_sid}/Versions/{version_sid}/Archive` | yes |
| `twilio.get_flex_provisioning_status` | `GET https://flex-api.twilio.com/v1/account/provision/status` | no |
| `twilio.list_flex_web_channels` | `GET https://flex-api.twilio.com/v1/WebChannels` | no |
| `twilio.create_flex_web_channel` | `POST https://flex-api.twilio.com/v1/WebChannels` | yes |
| `twilio.get_flex_web_channel` | `GET https://flex-api.twilio.com/v1/WebChannels/{web_channel_sid}` | no |
| `twilio.update_flex_web_channel` | `POST https://flex-api.twilio.com/v1/WebChannels/{web_channel_sid}` | yes |
| `twilio.delete_flex_web_channel` | `DELETE https://flex-api.twilio.com/v1/WebChannels/{web_channel_sid}` | yes |
| `twilio.get_flex_user` | `GET https://flex-api.twilio.com/v2/Instances/{instance_sid}/Users/{flex_user_sid}` | no |
| `twilio.update_flex_user` | `POST https://flex-api.twilio.com/v2/Instances/{instance_sid}/Users/{flex_user_sid}` | yes |
| `twilio.create_flex_webchat` | `POST https://flex-api.twilio.com/v2/WebChats` | yes |

### IAM (API keys and OAuth apps)

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_iam_keys` | `GET https://iam.twilio.com/v1/Keys` | no |
| `twilio.get_iam_key` | `GET https://iam.twilio.com/v1/Keys/{key_sid}` | no |
| `twilio.update_iam_key` | `POST https://iam.twilio.com/v1/Keys/{key_sid}` | yes |
| `twilio.delete_iam_key` | `DELETE https://iam.twilio.com/v1/Keys/{key_sid}` | yes |
| `twilio.list_iam_role_permissions` | `GET https://iam.twilio.com/v1/Roles/{role_sid}/Permissions` | no |
| `twilio.update_iam_oauth_app` | `PUT https://iam.twilio.com/v1/Account/OAuthApps/{o_auth_app_sid}` | yes |
| `twilio.delete_iam_oauth_app` | `DELETE https://iam.twilio.com/v1/Account/OAuthApps/{o_auth_app_sid}` | yes |

### Voice and Video Insights

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.get_insights_account_settings` | `GET https://insights.twilio.com/v1/Voice/Settings` | no |
| `twilio.update_insights_account_settings` | `POST https://insights.twilio.com/v1/Voice/Settings` | yes |
| `twilio.get_insights_annotation` | `GET https://insights.twilio.com/v1/Voice/{call_sid}/Annotation` | no |
| `twilio.update_insights_annotation` | `POST https://insights.twilio.com/v1/Voice/{call_sid}/Annotation` | yes |
| `twilio.get_insights_call` | `GET https://insights.twilio.com/v1/Voice/{voice_sid}` | no |
| `twilio.list_insights_call_summaries` | `GET https://insights.twilio.com/v1/Voice/Summaries` | no |
| `twilio.get_insights_conference` | `GET https://insights.twilio.com/v1/Conferences/{conference_sid}` | no |
| `twilio.list_insights_conferences` | `GET https://insights.twilio.com/v1/Conferences` | no |
| `twilio.get_insights_conference_participant` | `GET https://insights.twilio.com/v1/Conferences/{conference_sid}/Participants/{participant_sid}` | no |
| `twilio.list_insights_conference_participants` | `GET https://insights.twilio.com/v1/Conferences/{conference_sid}/Participants` | no |
| `twilio.list_insights_events` | `GET https://insights.twilio.com/v1/Voice/{call_sid}/Events` | no |
| `twilio.list_insights_metrics` | `GET https://insights.twilio.com/v1/Voice/{call_sid}/Metrics` | no |
| `twilio.get_insights_summary` | `GET https://insights.twilio.com/v1/Voice/{call_sid}/Summary` | no |
| `twilio.get_insights_video_participant_summary` | `GET https://insights.twilio.com/v1/Video/Rooms/{room_sid}/Participants/{participant_sid}` | no |
| `twilio.list_insights_video_participant_summaries` | `GET https://insights.twilio.com/v1/Video/Rooms/{room_sid}/Participants` | no |
| `twilio.get_insights_video_room_summary` | `GET https://insights.twilio.com/v1/Video/Rooms/{room_sid}` | no |
| `twilio.list_insights_video_room_summaries` | `GET https://insights.twilio.com/v1/Video/Rooms` | no |
| `twilio.create_insights_account_report` | `POST https://insights.twilio.com/v2/Voice/Reports` | yes |
| `twilio.get_insights_account_report` | `GET https://insights.twilio.com/v2/Voice/Reports/{report_id}` | no |
| `twilio.create_insights_inbound_phone_numbers_report` | `POST https://insights.twilio.com/v2/Voice/Reports/PhoneNumbers/Inbound` | yes |
| `twilio.list_insights_inbound_phone_numbers_reports` | `GET https://insights.twilio.com/v2/Voice/Reports/PhoneNumbers/Inbound/{report_id}` | no |
| `twilio.create_insights_outbound_phone_numbers_report` | `POST https://insights.twilio.com/v2/Voice/Reports/PhoneNumbers/Outbound` | yes |
| `twilio.list_insights_outbound_phone_numbers_reports` | `GET https://insights.twilio.com/v2/Voice/Reports/PhoneNumbers/Outbound/{report_id}` | no |

### Conversational Intelligence (v2)

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_intelligence_custom_operators` | `GET https://intelligence.twilio.com/v2/Operators/Custom` | no |
| `twilio.create_intelligence_custom_operator` | `POST https://intelligence.twilio.com/v2/Operators/Custom` | yes |
| `twilio.get_intelligence_custom_operator` | `GET https://intelligence.twilio.com/v2/Operators/Custom/{custom_sid}` | no |
| `twilio.update_intelligence_custom_operator` | `POST https://intelligence.twilio.com/v2/Operators/Custom/{custom_sid}` | yes |
| `twilio.delete_intelligence_custom_operator` | `DELETE https://intelligence.twilio.com/v2/Operators/Custom/{custom_sid}` | yes |
| `twilio.get_intelligence_encrypted_operator_results` | `GET https://intelligence.twilio.com/v2/Transcripts/{transcript_sid}/OperatorResults/Encrypted` | no |
| `twilio.get_intelligence_encrypted_sentences` | `GET https://intelligence.twilio.com/v2/Transcripts/{transcript_sid}/Sentences/Encrypted` | no |
| `twilio.get_intelligence_media` | `GET https://intelligence.twilio.com/v2/Transcripts/{transcript_sid}/Media` | no |
| `twilio.get_intelligence_operator` | `GET https://intelligence.twilio.com/v2/Operators/{operator_sid}` | no |
| `twilio.list_intelligence_operators` | `GET https://intelligence.twilio.com/v2/Operators` | no |
| `twilio.create_intelligence_operator_attachment` | `POST https://intelligence.twilio.com/v2/Services/{service_sid}/Operators/{operator_sid}` | yes |
| `twilio.delete_intelligence_operator_attachment` | `DELETE https://intelligence.twilio.com/v2/Services/{service_sid}/Operators/{operator_sid}` | yes |
| `twilio.get_intelligence_operator_attachments` | `GET https://intelligence.twilio.com/v2/Services/{service_sid}/Operators` | no |
| `twilio.list_intelligence_operator_results` | `GET https://intelligence.twilio.com/v2/Transcripts/{transcript_sid}/OperatorResults` | no |
| `twilio.get_intelligence_operator_result` | `GET https://intelligence.twilio.com/v2/Transcripts/{transcript_sid}/OperatorResults/{operator_sid}` | no |
| `twilio.list_intelligence_operator_types` | `GET https://intelligence.twilio.com/v2/OperatorTypes` | no |
| `twilio.get_intelligence_operator_type` | `GET https://intelligence.twilio.com/v2/OperatorTypes/{operator_type_sid}` | no |
| `twilio.get_intelligence_prebuilt_operator` | `GET https://intelligence.twilio.com/v2/Operators/PreBuilt/{pre_built_sid}` | no |
| `twilio.list_intelligence_prebuilt_operators` | `GET https://intelligence.twilio.com/v2/Operators/PreBuilt` | no |
| `twilio.list_intelligence_sentences` | `GET https://intelligence.twilio.com/v2/Transcripts/{transcript_sid}/Sentences` | no |
| `twilio.list_intelligence_services` | `GET https://intelligence.twilio.com/v2/Services` | no |
| `twilio.create_intelligence_service` | `POST https://intelligence.twilio.com/v2/Services` | yes |
| `twilio.get_intelligence_service` | `GET https://intelligence.twilio.com/v2/Services/{service_sid}` | no |
| `twilio.update_intelligence_service` | `POST https://intelligence.twilio.com/v2/Services/{service_sid}` | yes |
| `twilio.delete_intelligence_service` | `DELETE https://intelligence.twilio.com/v2/Services/{service_sid}` | yes |
| `twilio.list_intelligence_transcripts` | `GET https://intelligence.twilio.com/v2/Transcripts` | no |
| `twilio.create_intelligence_transcript` | `POST https://intelligence.twilio.com/v2/Transcripts` | yes |
| `twilio.get_intelligence_transcript` | `GET https://intelligence.twilio.com/v2/Transcripts/{transcript_sid}` | no |
| `twilio.delete_intelligence_transcript` | `DELETE https://intelligence.twilio.com/v2/Transcripts/{transcript_sid}` | yes |

### Marketplace add-ons

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_marketplace_available_add_ons` | `GET https://marketplace.twilio.com/v1/AvailableAddOns` | no |
| `twilio.get_marketplace_available_add_on` | `GET https://marketplace.twilio.com/v1/AvailableAddOns/{available_add_on_sid}` | no |
| `twilio.list_marketplace_available_add_on_extensions` | `GET https://marketplace.twilio.com/v1/AvailableAddOns/{available_add_on_sid}/Extensions` | no |
| `twilio.get_marketplace_available_add_on_extension` | `GET https://marketplace.twilio.com/v1/AvailableAddOns/{available_add_on_sid}/Extensions/{extension_sid}` | no |
| `twilio.list_marketplace_installed_add_ons` | `GET https://marketplace.twilio.com/v1/InstalledAddOns` | no |
| `twilio.create_marketplace_installed_add_on` | `POST https://marketplace.twilio.com/v1/InstalledAddOns` | yes |
| `twilio.get_marketplace_installed_add_on` | `GET https://marketplace.twilio.com/v1/InstalledAddOns/{installed_add_on_sid}` | no |
| `twilio.update_marketplace_installed_add_on` | `POST https://marketplace.twilio.com/v1/InstalledAddOns/{installed_add_on_sid}` | yes |
| `twilio.delete_marketplace_installed_add_on` | `DELETE https://marketplace.twilio.com/v1/InstalledAddOns/{installed_add_on_sid}` | yes |
| `twilio.list_marketplace_installed_add_on_extensions` | `GET https://marketplace.twilio.com/v1/InstalledAddOns/{installed_add_on_sid}/Extensions` | no |
| `twilio.get_marketplace_installed_add_on_extension` | `GET https://marketplace.twilio.com/v1/InstalledAddOns/{installed_add_on_sid}/Extensions/{extension_sid}` | no |
| `twilio.update_marketplace_installed_add_on_extension` | `POST https://marketplace.twilio.com/v1/InstalledAddOns/{installed_add_on_sid}/Extensions/{extension_sid}` | yes |

### Messaging senders and typing indicators

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.create_messaging_typing_indicator` | `POST https://messaging.twilio.com/v2/Indicators/Typing.json` | yes |
| `twilio.list_messaging_senders` | `GET https://messaging.twilio.com/v2/Channels/Senders` | no |
| `twilio.create_messaging_sender` | `POST https://messaging.twilio.com/v2/Channels/Senders` | yes |
| `twilio.get_messaging_sender` | `GET https://messaging.twilio.com/v2/Channels/Senders/{sender_sid}` | no |
| `twilio.update_messaging_sender` | `POST https://messaging.twilio.com/v2/Channels/Senders/{sender_sid}` | yes |
| `twilio.delete_messaging_sender` | `DELETE https://messaging.twilio.com/v2/Channels/Senders/{sender_sid}` | yes |
| `twilio.create_messaging_v3_typing_indicator` | `POST https://messaging.twilio.com/v3/Indicators/Typing.json` | yes |

### Monitor alarms

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_monitor_alarms` | `GET https://monitor.twilio.com/v2/Alarms` | no |
| `twilio.create_monitor_alarm` | `POST https://monitor.twilio.com/v2/Alarms` | yes |
| `twilio.get_monitor_alarm` | `GET https://monitor.twilio.com/v2/Alarms/{alarm_sid}` | no |
| `twilio.update_monitor_alarm` | `PUT https://monitor.twilio.com/v2/Alarms/{alarm_sid}` | yes |
| `twilio.delete_monitor_alarm` | `DELETE https://monitor.twilio.com/v2/Alarms/{alarm_sid}` | yes |
| `twilio.update_monitor_alarm_status` | `PUT https://monitor.twilio.com/v2/Alarms/{alarm_sid}/status` | yes |

### Numbers: porting, eligibility, caller ID verification

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.create_numbers_bulk_eligibility` | `POST https://numbers.twilio.com/v1/HostedNumber/Eligibility/Bulk` | yes |
| `twilio.get_numbers_bulk_eligibility` | `GET https://numbers.twilio.com/v1/HostedNumber/Eligibility/Bulk/{request_id}` | no |
| `twilio.create_numbers_eligibility` | `POST https://numbers.twilio.com/v1/HostedNumber/Eligibility` | yes |
| `twilio.create_numbers_porting_port_in` | `POST https://numbers.twilio.com/v1/Porting/PortIn` | yes |
| `twilio.get_numbers_porting_port_in` | `GET https://numbers.twilio.com/v1/Porting/PortIn/{port_in_request_sid}` | no |
| `twilio.delete_numbers_porting_port_in` | `DELETE https://numbers.twilio.com/v1/Porting/PortIn/{port_in_request_sid}` | yes |
| `twilio.list_numbers_port_in_requests` | `GET https://numbers.twilio.com/v1/Porting/PortIn/PortInRequests` | no |
| `twilio.get_numbers_porting_port_in_phone_number` | `GET https://numbers.twilio.com/v1/Porting/PortIn/{port_in_request_sid}/PhoneNumber/{phone_number_sid}` | no |
| `twilio.delete_numbers_porting_port_in_phone_number` | `DELETE https://numbers.twilio.com/v1/Porting/PortIn/{port_in_request_sid}/PhoneNumber/{phone_number_sid}` | yes |
| `twilio.get_numbers_porting_portability` | `GET https://numbers.twilio.com/v1/Porting/Portability/PhoneNumber/{phone_number}` | no |
| `twilio.get_numbers_porting_webhook_configuration` | `GET https://numbers.twilio.com/v1/Porting/Configuration/Webhook` | no |
| `twilio.create_numbers_porting_webhook_configuration` | `POST https://numbers.twilio.com/v1/Porting/Configuration/Webhook` | yes |
| `twilio.delete_numbers_porting_webhook_configuration` | `DELETE https://numbers.twilio.com/v1/Porting/Configuration/Webhook/{webhook_type}` | yes |
| `twilio.list_numbers_signing_request_configurations` | `GET https://numbers.twilio.com/v1/SigningRequest/Configuration` | no |
| `twilio.create_numbers_signing_request_configuration` | `POST https://numbers.twilio.com/v1/SigningRequest/Configuration` | yes |
| `twilio.create_numbers_sender_id_registration` | `POST https://numbers.twilio.com/v1/SenderIdRegistrations` | yes |
| `twilio.create_numbers_caller_id_sms_verification` | `POST https://numbers.twilio.com/v1/CallerIds/SmsVerifications` | yes |
| `twilio.check_numbers_caller_id_sms_verification` | `POST https://numbers.twilio.com/v1/CallerIds/SmsVerificationChecks` | yes |
| `twilio.create_numbers_caller_id_voice_verification` | `POST https://numbers.twilio.com/v1/CallerIds/VoiceVerifications` | yes |

### Numbers: regulatory bundles and hosted numbers

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.get_numbers_authorization_document` | `GET https://numbers.twilio.com/v2/HostedNumber/AuthorizationDocuments/{authorization_document_sid}` | no |
| `twilio.delete_numbers_authorization_document` | `DELETE https://numbers.twilio.com/v2/HostedNumber/AuthorizationDocuments/{authorization_document_sid}` | yes |
| `twilio.list_numbers_authorization_documents` | `GET https://numbers.twilio.com/v2/HostedNumber/AuthorizationDocuments` | no |
| `twilio.create_numbers_authorization_document` | `POST https://numbers.twilio.com/v2/HostedNumber/AuthorizationDocuments` | yes |
| `twilio.get_numbers_bulk_hosted_number_order` | `GET https://numbers.twilio.com/v2/HostedNumber/Orders/Bulk/{bulk_hosting_sid}` | no |
| `twilio.create_numbers_bulk_hosted_number_order` | `POST https://numbers.twilio.com/v2/HostedNumber/Orders/Bulk` | yes |
| `twilio.list_numbers_bundles` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles` | no |
| `twilio.create_numbers_bundle` | `POST https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles` | yes |
| `twilio.get_numbers_bundle` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles/{bundle_sid}` | no |
| `twilio.update_numbers_bundle` | `POST https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles/{bundle_sid}` | yes |
| `twilio.delete_numbers_bundle` | `DELETE https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles/{bundle_sid}` | yes |
| `twilio.create_numbers_bundle_clone` | `POST https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles/{bundle_sid}/Clones` | yes |
| `twilio.list_numbers_bundle_copies` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles/{bundle_sid}/Copies` | no |
| `twilio.create_numbers_bundle_copy` | `POST https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles/{bundle_sid}/Copies` | yes |
| `twilio.list_numbers_dependent_hosted_number_orders` | `GET https://numbers.twilio.com/v2/HostedNumber/AuthorizationDocuments/{signing_document_sid}/DependentHostedNumberOrders` | no |
| `twilio.list_numbers_end_users` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/EndUsers` | no |
| `twilio.create_numbers_end_user` | `POST https://numbers.twilio.com/v2/RegulatoryCompliance/EndUsers` | yes |
| `twilio.get_numbers_end_user` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/EndUsers/{end_user_sid}` | no |
| `twilio.update_numbers_end_user` | `POST https://numbers.twilio.com/v2/RegulatoryCompliance/EndUsers/{end_user_sid}` | yes |
| `twilio.delete_numbers_end_user` | `DELETE https://numbers.twilio.com/v2/RegulatoryCompliance/EndUsers/{end_user_sid}` | yes |
| `twilio.list_numbers_end_user_types` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/EndUserTypes` | no |
| `twilio.get_numbers_end_user_type` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/EndUserTypes/{end_user_type_sid}` | no |
| `twilio.list_numbers_evaluations` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles/{bundle_sid}/Evaluations` | no |
| `twilio.create_numbers_evaluation` | `POST https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles/{bundle_sid}/Evaluations` | yes |
| `twilio.get_numbers_evaluation` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles/{bundle_sid}/Evaluations/{evaluation_sid}` | no |
| `twilio.get_numbers_hosted_number_order` | `GET https://numbers.twilio.com/v2/HostedNumber/Orders/{order_sid}` | no |
| `twilio.update_numbers_hosted_number_order` | `POST https://numbers.twilio.com/v2/HostedNumber/Orders/{order_sid}` | yes |
| `twilio.delete_numbers_hosted_number_order` | `DELETE https://numbers.twilio.com/v2/HostedNumber/Orders/{order_sid}` | yes |
| `twilio.list_numbers_hosted_number_orders` | `GET https://numbers.twilio.com/v2/HostedNumber/Orders` | no |
| `twilio.create_numbers_hosted_number_order` | `POST https://numbers.twilio.com/v2/HostedNumber/Orders` | yes |
| `twilio.list_numbers_item_assignments` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles/{bundle_sid}/ItemAssignments` | no |
| `twilio.create_numbers_item_assignment` | `POST https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles/{bundle_sid}/ItemAssignments` | yes |
| `twilio.get_numbers_item_assignment` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles/{bundle_sid}/ItemAssignments/{item_assignment_sid}` | no |
| `twilio.delete_numbers_item_assignment` | `DELETE https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles/{bundle_sid}/ItemAssignments/{item_assignment_sid}` | yes |
| `twilio.list_numbers_regulations` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/Regulations` | no |
| `twilio.get_numbers_regulation` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/Regulations/{regulation_sid}` | no |
| `twilio.create_numbers_replace_items` | `POST https://numbers.twilio.com/v2/RegulatoryCompliance/Bundles/{bundle_sid}/ReplaceItems` | yes |
| `twilio.list_numbers_supporting_documents` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/SupportingDocuments` | no |
| `twilio.create_numbers_supporting_document` | `POST https://numbers.twilio.com/v2/RegulatoryCompliance/SupportingDocuments` | yes |
| `twilio.get_numbers_supporting_document` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/SupportingDocuments/{supporting_document_sid}` | no |
| `twilio.update_numbers_supporting_document` | `POST https://numbers.twilio.com/v2/RegulatoryCompliance/SupportingDocuments/{supporting_document_sid}` | yes |
| `twilio.delete_numbers_supporting_document` | `DELETE https://numbers.twilio.com/v2/RegulatoryCompliance/SupportingDocuments/{supporting_document_sid}` | yes |
| `twilio.list_numbers_supporting_document_types` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/SupportingDocumentTypes` | no |
| `twilio.get_numbers_supporting_document_type` | `GET https://numbers.twilio.com/v2/RegulatoryCompliance/SupportingDocumentTypes/{supporting_document_type_sid}` | no |
| `twilio.list_numbers_short_code_applications` | `GET https://numbers.twilio.com/v2/ShortCodes/Applications` | no |
| `twilio.create_numbers_short_code_application` | `POST https://numbers.twilio.com/v2/ShortCodes/Applications` | yes |
| `twilio.get_numbers_short_code_application` | `GET https://numbers.twilio.com/v2/ShortCodes/Applications/{application_sid}` | no |
| `twilio.create_numbers_v3_hosted_number_order` | `POST https://numbers.twilio.com/v3/HostedNumbers/HostedNumberOrders` | yes |

### Proxy

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.get_proxy_interaction` | `GET https://proxy.twilio.com/v1/Services/{service_sid}/Sessions/{session_sid}/Interactions/{interaction_sid}` | no |
| `twilio.delete_proxy_interaction` | `DELETE https://proxy.twilio.com/v1/Services/{service_sid}/Sessions/{session_sid}/Interactions/{interaction_sid}` | yes |
| `twilio.list_proxy_interactions` | `GET https://proxy.twilio.com/v1/Services/{service_sid}/Sessions/{session_sid}/Interactions` | no |
| `twilio.list_proxy_message_interactions` | `GET https://proxy.twilio.com/v1/Services/{service_sid}/Sessions/{session_sid}/Participants/{participant_sid}/MessageInteractions` | no |
| `twilio.create_proxy_message_interaction` | `POST https://proxy.twilio.com/v1/Services/{service_sid}/Sessions/{session_sid}/Participants/{participant_sid}/MessageInteractions` | yes |
| `twilio.get_proxy_message_interaction` | `GET https://proxy.twilio.com/v1/Services/{service_sid}/Sessions/{session_sid}/Participants/{participant_sid}/MessageInteractions/{message_interaction_sid}` | no |
| `twilio.get_proxy_participant` | `GET https://proxy.twilio.com/v1/Services/{service_sid}/Sessions/{session_sid}/Participants/{participant_sid}` | no |
| `twilio.delete_proxy_participant` | `DELETE https://proxy.twilio.com/v1/Services/{service_sid}/Sessions/{session_sid}/Participants/{participant_sid}` | yes |
| `twilio.list_proxy_participants` | `GET https://proxy.twilio.com/v1/Services/{service_sid}/Sessions/{session_sid}/Participants` | no |
| `twilio.create_proxy_participant` | `POST https://proxy.twilio.com/v1/Services/{service_sid}/Sessions/{session_sid}/Participants` | yes |
| `twilio.list_proxy_phone_numbers` | `GET https://proxy.twilio.com/v1/Services/{service_sid}/PhoneNumbers` | no |
| `twilio.create_proxy_phone_number` | `POST https://proxy.twilio.com/v1/Services/{service_sid}/PhoneNumbers` | yes |
| `twilio.get_proxy_phone_number` | `GET https://proxy.twilio.com/v1/Services/{service_sid}/PhoneNumbers/{phone_number_sid}` | no |
| `twilio.update_proxy_phone_number` | `POST https://proxy.twilio.com/v1/Services/{service_sid}/PhoneNumbers/{phone_number_sid}` | yes |
| `twilio.delete_proxy_phone_number` | `DELETE https://proxy.twilio.com/v1/Services/{service_sid}/PhoneNumbers/{phone_number_sid}` | yes |
| `twilio.get_proxy_service` | `GET https://proxy.twilio.com/v1/Services/{service_sid}` | no |
| `twilio.update_proxy_service` | `POST https://proxy.twilio.com/v1/Services/{service_sid}` | yes |
| `twilio.delete_proxy_service` | `DELETE https://proxy.twilio.com/v1/Services/{service_sid}` | yes |
| `twilio.list_proxy_services` | `GET https://proxy.twilio.com/v1/Services` | no |
| `twilio.create_proxy_service` | `POST https://proxy.twilio.com/v1/Services` | yes |
| `twilio.get_proxy_session` | `GET https://proxy.twilio.com/v1/Services/{service_sid}/Sessions/{session_sid}` | no |
| `twilio.update_proxy_session` | `POST https://proxy.twilio.com/v1/Services/{service_sid}/Sessions/{session_sid}` | yes |
| `twilio.delete_proxy_session` | `DELETE https://proxy.twilio.com/v1/Services/{service_sid}/Sessions/{session_sid}` | yes |
| `twilio.list_proxy_sessions` | `GET https://proxy.twilio.com/v1/Services/{service_sid}/Sessions` | no |
| `twilio.create_proxy_session` | `POST https://proxy.twilio.com/v1/Services/{service_sid}/Sessions` | yes |

### Routes (processing regions)

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.get_routes_sip_domain` | `GET https://routes.twilio.com/v2/SipDomains/{sip_domain}` | no |
| `twilio.update_routes_sip_domain` | `POST https://routes.twilio.com/v2/SipDomains/{sip_domain}` | yes |
| `twilio.get_routes_trunk` | `GET https://routes.twilio.com/v2/Trunks/{sip_trunk_domain}` | no |
| `twilio.update_routes_trunk` | `POST https://routes.twilio.com/v2/Trunks/{sip_trunk_domain}` | yes |
| `twilio.get_routes_phone_number` | `GET https://routes.twilio.com/v3/PhoneNumbers/{phone_number}` | no |
| `twilio.update_routes_phone_number` | `POST https://routes.twilio.com/v3/PhoneNumbers/{phone_number}` | yes |
| `twilio.get_routes_short_code` | `GET https://routes.twilio.com/v3/ShortCodes/{iso_country_code}/{short_code}` | no |
| `twilio.update_routes_short_code` | `POST https://routes.twilio.com/v3/ShortCodes/{iso_country_code}/{short_code}` | yes |

### Serverless (Functions and Assets)

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_serverless_assets` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Assets` | no |
| `twilio.create_serverless_asset` | `POST https://serverless.twilio.com/v1/Services/{service_sid}/Assets` | yes |
| `twilio.get_serverless_asset` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Assets/{asset_sid}` | no |
| `twilio.update_serverless_asset` | `POST https://serverless.twilio.com/v1/Services/{service_sid}/Assets/{asset_sid}` | yes |
| `twilio.delete_serverless_asset` | `DELETE https://serverless.twilio.com/v1/Services/{service_sid}/Assets/{asset_sid}` | yes |
| `twilio.list_serverless_asset_versions` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Assets/{asset_sid}/Versions` | no |
| `twilio.get_serverless_asset_version` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Assets/{asset_sid}/Versions/{version_sid}` | no |
| `twilio.list_serverless_builds` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Builds` | no |
| `twilio.create_serverless_build` | `POST https://serverless.twilio.com/v1/Services/{service_sid}/Builds` | yes |
| `twilio.get_serverless_build` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Builds/{build_sid}` | no |
| `twilio.delete_serverless_build` | `DELETE https://serverless.twilio.com/v1/Services/{service_sid}/Builds/{build_sid}` | yes |
| `twilio.get_serverless_build_status` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Builds/{build_sid}/Status` | no |
| `twilio.list_serverless_deployments` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Environments/{environment_sid}/Deployments` | no |
| `twilio.create_serverless_deployment` | `POST https://serverless.twilio.com/v1/Services/{service_sid}/Environments/{environment_sid}/Deployments` | yes |
| `twilio.get_serverless_deployment` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Environments/{environment_sid}/Deployments/{deployment_sid}` | no |
| `twilio.list_serverless_environments` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Environments` | no |
| `twilio.create_serverless_environment` | `POST https://serverless.twilio.com/v1/Services/{service_sid}/Environments` | yes |
| `twilio.get_serverless_environment` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Environments/{environment_sid}` | no |
| `twilio.delete_serverless_environment` | `DELETE https://serverless.twilio.com/v1/Services/{service_sid}/Environments/{environment_sid}` | yes |
| `twilio.list_serverless_functions` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Functions` | no |
| `twilio.create_serverless_function` | `POST https://serverless.twilio.com/v1/Services/{service_sid}/Functions` | yes |
| `twilio.get_serverless_function` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Functions/{function_sid}` | no |
| `twilio.update_serverless_function` | `POST https://serverless.twilio.com/v1/Services/{service_sid}/Functions/{function_sid}` | yes |
| `twilio.delete_serverless_function` | `DELETE https://serverless.twilio.com/v1/Services/{service_sid}/Functions/{function_sid}` | yes |
| `twilio.list_serverless_function_versions` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Functions/{function_sid}/Versions` | no |
| `twilio.get_serverless_function_version` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Functions/{function_sid}/Versions/{version_sid}` | no |
| `twilio.get_serverless_function_version_content` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Functions/{function_sid}/Versions/{version_sid}/Content` | no |
| `twilio.list_serverless_logs` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Environments/{environment_sid}/Logs` | no |
| `twilio.get_serverless_log` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Environments/{environment_sid}/Logs/{log_sid}` | no |
| `twilio.list_serverless_services` | `GET https://serverless.twilio.com/v1/Services` | no |
| `twilio.create_serverless_service` | `POST https://serverless.twilio.com/v1/Services` | yes |
| `twilio.get_serverless_service` | `GET https://serverless.twilio.com/v1/Services/{service_sid}` | no |
| `twilio.update_serverless_service` | `POST https://serverless.twilio.com/v1/Services/{service_sid}` | yes |
| `twilio.delete_serverless_service` | `DELETE https://serverless.twilio.com/v1/Services/{service_sid}` | yes |
| `twilio.list_serverless_variables` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Environments/{environment_sid}/Variables` | no |
| `twilio.create_serverless_variable` | `POST https://serverless.twilio.com/v1/Services/{service_sid}/Environments/{environment_sid}/Variables` | yes |
| `twilio.get_serverless_variable` | `GET https://serverless.twilio.com/v1/Services/{service_sid}/Environments/{environment_sid}/Variables/{variable_sid}` | no |
| `twilio.update_serverless_variable` | `POST https://serverless.twilio.com/v1/Services/{service_sid}/Environments/{environment_sid}/Variables/{variable_sid}` | yes |
| `twilio.delete_serverless_variable` | `DELETE https://serverless.twilio.com/v1/Services/{service_sid}/Environments/{environment_sid}/Variables/{variable_sid}` | yes |

### Studio

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_studio_executions` | `GET https://studio.twilio.com/v2/Flows/{flow_sid}/Executions` | no |
| `twilio.create_studio_execution` | `POST https://studio.twilio.com/v2/Flows/{flow_sid}/Executions` | yes |
| `twilio.get_studio_execution` | `GET https://studio.twilio.com/v2/Flows/{flow_sid}/Executions/{execution_sid}` | no |
| `twilio.update_studio_execution` | `POST https://studio.twilio.com/v2/Flows/{flow_sid}/Executions/{execution_sid}` | yes |
| `twilio.delete_studio_execution` | `DELETE https://studio.twilio.com/v2/Flows/{flow_sid}/Executions/{execution_sid}` | yes |
| `twilio.get_studio_execution_context` | `GET https://studio.twilio.com/v2/Flows/{flow_sid}/Executions/{execution_sid}/Context` | no |
| `twilio.list_studio_execution_steps` | `GET https://studio.twilio.com/v2/Flows/{flow_sid}/Executions/{execution_sid}/Steps` | no |
| `twilio.get_studio_execution_step` | `GET https://studio.twilio.com/v2/Flows/{flow_sid}/Executions/{execution_sid}/Steps/{step_sid}` | no |
| `twilio.get_studio_execution_step_context` | `GET https://studio.twilio.com/v2/Flows/{flow_sid}/Executions/{execution_sid}/Steps/{step_sid}/Context` | no |
| `twilio.list_studio_flows` | `GET https://studio.twilio.com/v2/Flows` | no |
| `twilio.create_studio_flow` | `POST https://studio.twilio.com/v2/Flows` | yes |
| `twilio.get_studio_flow` | `GET https://studio.twilio.com/v2/Flows/{flow_sid}` | no |
| `twilio.update_studio_flow` | `POST https://studio.twilio.com/v2/Flows/{flow_sid}` | yes |
| `twilio.delete_studio_flow` | `DELETE https://studio.twilio.com/v2/Flows/{flow_sid}` | yes |
| `twilio.list_studio_flow_revisions` | `GET https://studio.twilio.com/v2/Flows/{flow_sid}/Revisions` | no |
| `twilio.get_studio_flow_revision` | `GET https://studio.twilio.com/v2/Flows/{flow_sid}/Revisions/{revision}` | no |
| `twilio.validate_studio_flow` | `POST https://studio.twilio.com/v2/Flows/Validate` | yes |
| `twilio.get_studio_test_user` | `GET https://studio.twilio.com/v2/Flows/{flow_sid}/TestUsers` | no |
| `twilio.update_studio_test_user` | `POST https://studio.twilio.com/v2/Flows/{flow_sid}/TestUsers` | yes |

### Super SIM

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_supersim_billing_periods` | `GET https://supersim.twilio.com/v1/Sims/{sim_sid}/BillingPeriods` | no |
| `twilio.list_supersim_esim_profiles` | `GET https://supersim.twilio.com/v1/ESimProfiles` | no |
| `twilio.create_supersim_esim_profile` | `POST https://supersim.twilio.com/v1/ESimProfiles` | yes |
| `twilio.get_supersim_esim_profile` | `GET https://supersim.twilio.com/v1/ESimProfiles/{e_sim_profile_sid}` | no |
| `twilio.list_supersim_fleets` | `GET https://supersim.twilio.com/v1/Fleets` | no |
| `twilio.create_supersim_fleet` | `POST https://supersim.twilio.com/v1/Fleets` | yes |
| `twilio.get_supersim_fleet` | `GET https://supersim.twilio.com/v1/Fleets/{fleet_sid}` | no |
| `twilio.update_supersim_fleet` | `POST https://supersim.twilio.com/v1/Fleets/{fleet_sid}` | yes |
| `twilio.list_supersim_ip_commands` | `GET https://supersim.twilio.com/v1/IpCommands` | no |
| `twilio.create_supersim_ip_command` | `POST https://supersim.twilio.com/v1/IpCommands` | yes |
| `twilio.get_supersim_ip_command` | `GET https://supersim.twilio.com/v1/IpCommands/{ip_command_sid}` | no |
| `twilio.get_supersim_network` | `GET https://supersim.twilio.com/v1/Networks/{network_sid}` | no |
| `twilio.list_supersim_networks` | `GET https://supersim.twilio.com/v1/Networks` | no |
| `twilio.list_supersim_network_access_profiles` | `GET https://supersim.twilio.com/v1/NetworkAccessProfiles` | no |
| `twilio.create_supersim_network_access_profile` | `POST https://supersim.twilio.com/v1/NetworkAccessProfiles` | yes |
| `twilio.get_supersim_network_access_profile` | `GET https://supersim.twilio.com/v1/NetworkAccessProfiles/{network_access_profile_sid}` | no |
| `twilio.update_supersim_network_access_profile` | `POST https://supersim.twilio.com/v1/NetworkAccessProfiles/{network_access_profile_sid}` | yes |
| `twilio.list_supersim_network_access_profile_networks` | `GET https://supersim.twilio.com/v1/NetworkAccessProfiles/{network_access_profile_sid}/Networks` | no |
| `twilio.create_supersim_network_access_profile_network` | `POST https://supersim.twilio.com/v1/NetworkAccessProfiles/{network_access_profile_sid}/Networks` | yes |
| `twilio.get_supersim_network_access_profile_network` | `GET https://supersim.twilio.com/v1/NetworkAccessProfiles/{network_access_profile_sid}/Networks/{network_sid}` | no |
| `twilio.delete_supersim_network_access_profile_network` | `DELETE https://supersim.twilio.com/v1/NetworkAccessProfiles/{network_access_profile_sid}/Networks/{network_sid}` | yes |
| `twilio.list_supersim_settings_updates` | `GET https://supersim.twilio.com/v1/SettingsUpdates` | no |
| `twilio.list_supersim_sims` | `GET https://supersim.twilio.com/v1/Sims` | no |
| `twilio.create_supersim_sim` | `POST https://supersim.twilio.com/v1/Sims` | yes |
| `twilio.get_supersim_sim` | `GET https://supersim.twilio.com/v1/Sims/{sim_sid}` | no |
| `twilio.update_supersim_sim` | `POST https://supersim.twilio.com/v1/Sims/{sim_sid}` | yes |
| `twilio.list_supersim_sim_ip_addresses` | `GET https://supersim.twilio.com/v1/Sims/{sim_sid}/IpAddresses` | no |
| `twilio.list_supersim_sms_commands` | `GET https://supersim.twilio.com/v1/SmsCommands` | no |
| `twilio.create_supersim_sms_command` | `POST https://supersim.twilio.com/v1/SmsCommands` | yes |
| `twilio.get_supersim_sms_command` | `GET https://supersim.twilio.com/v1/SmsCommands/{sms_command_sid}` | no |
| `twilio.list_supersim_usage_records` | `GET https://supersim.twilio.com/v1/UsageRecords` | no |

### Sync

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.get_sync_document` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Documents/{document_sid}` | no |
| `twilio.update_sync_document` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Documents/{document_sid}` | yes |
| `twilio.delete_sync_document` | `DELETE https://sync.twilio.com/v1/Services/{service_sid}/Documents/{document_sid}` | yes |
| `twilio.list_sync_documents` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Documents` | no |
| `twilio.create_sync_document` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Documents` | yes |
| `twilio.get_sync_document_permission` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Documents/{document_sid}/Permissions/{identity}` | no |
| `twilio.update_sync_document_permission` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Documents/{document_sid}/Permissions/{identity}` | yes |
| `twilio.delete_sync_document_permission` | `DELETE https://sync.twilio.com/v1/Services/{service_sid}/Documents/{document_sid}/Permissions/{identity}` | yes |
| `twilio.list_sync_document_permissions` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Documents/{document_sid}/Permissions` | no |
| `twilio.get_sync_service` | `GET https://sync.twilio.com/v1/Services/{service_sid}` | no |
| `twilio.update_sync_service` | `POST https://sync.twilio.com/v1/Services/{service_sid}` | yes |
| `twilio.delete_sync_service` | `DELETE https://sync.twilio.com/v1/Services/{service_sid}` | yes |
| `twilio.list_sync_services` | `GET https://sync.twilio.com/v1/Services` | no |
| `twilio.create_sync_service` | `POST https://sync.twilio.com/v1/Services` | yes |
| `twilio.create_sync_stream_message` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Streams/{stream_sid}/Messages` | yes |
| `twilio.get_sync_list` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Lists/{list_sid}` | no |
| `twilio.update_sync_list` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Lists/{list_sid}` | yes |
| `twilio.delete_sync_list` | `DELETE https://sync.twilio.com/v1/Services/{service_sid}/Lists/{list_sid}` | yes |
| `twilio.list_sync_lists` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Lists` | no |
| `twilio.create_sync_list` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Lists` | yes |
| `twilio.get_sync_list_item` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Lists/{list_sid}/Items/{index}` | no |
| `twilio.update_sync_list_item` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Lists/{list_sid}/Items/{index}` | yes |
| `twilio.delete_sync_list_item` | `DELETE https://sync.twilio.com/v1/Services/{service_sid}/Lists/{list_sid}/Items/{index}` | yes |
| `twilio.list_sync_list_items` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Lists/{list_sid}/Items` | no |
| `twilio.create_sync_list_item` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Lists/{list_sid}/Items` | yes |
| `twilio.get_sync_list_permission` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Lists/{list_sid}/Permissions/{identity}` | no |
| `twilio.update_sync_list_permission` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Lists/{list_sid}/Permissions/{identity}` | yes |
| `twilio.delete_sync_list_permission` | `DELETE https://sync.twilio.com/v1/Services/{service_sid}/Lists/{list_sid}/Permissions/{identity}` | yes |
| `twilio.list_sync_list_permissions` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Lists/{list_sid}/Permissions` | no |
| `twilio.get_sync_map` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Maps/{map_sid}` | no |
| `twilio.update_sync_map` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Maps/{map_sid}` | yes |
| `twilio.delete_sync_map` | `DELETE https://sync.twilio.com/v1/Services/{service_sid}/Maps/{map_sid}` | yes |
| `twilio.list_sync_maps` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Maps` | no |
| `twilio.create_sync_map` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Maps` | yes |
| `twilio.get_sync_map_item` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Maps/{map_sid}/Items/{key}` | no |
| `twilio.update_sync_map_item` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Maps/{map_sid}/Items/{key}` | yes |
| `twilio.delete_sync_map_item` | `DELETE https://sync.twilio.com/v1/Services/{service_sid}/Maps/{map_sid}/Items/{key}` | yes |
| `twilio.list_sync_map_items` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Maps/{map_sid}/Items` | no |
| `twilio.create_sync_map_item` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Maps/{map_sid}/Items` | yes |
| `twilio.get_sync_map_permission` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Maps/{map_sid}/Permissions/{identity}` | no |
| `twilio.update_sync_map_permission` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Maps/{map_sid}/Permissions/{identity}` | yes |
| `twilio.delete_sync_map_permission` | `DELETE https://sync.twilio.com/v1/Services/{service_sid}/Maps/{map_sid}/Permissions/{identity}` | yes |
| `twilio.list_sync_map_permissions` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Maps/{map_sid}/Permissions` | no |
| `twilio.get_sync_stream` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Streams/{stream_sid}` | no |
| `twilio.update_sync_stream` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Streams/{stream_sid}` | yes |
| `twilio.delete_sync_stream` | `DELETE https://sync.twilio.com/v1/Services/{service_sid}/Streams/{stream_sid}` | yes |
| `twilio.list_sync_streams` | `GET https://sync.twilio.com/v1/Services/{service_sid}/Streams` | no |
| `twilio.create_sync_stream` | `POST https://sync.twilio.com/v1/Services/{service_sid}/Streams` | yes |

### TaskRouter

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.get_taskrouter_activity` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Activities/{activity_sid}` | no |
| `twilio.update_taskrouter_activity` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Activities/{activity_sid}` | yes |
| `twilio.delete_taskrouter_activity` | `DELETE https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Activities/{activity_sid}` | yes |
| `twilio.list_taskrouter_activities` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Activities` | no |
| `twilio.create_taskrouter_activity` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Activities` | yes |
| `twilio.get_taskrouter_event` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Events/{event_sid}` | no |
| `twilio.list_taskrouter_events` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Events` | no |
| `twilio.get_taskrouter_task` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Tasks/{task_sid}` | no |
| `twilio.update_taskrouter_task` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Tasks/{task_sid}` | yes |
| `twilio.delete_taskrouter_task` | `DELETE https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Tasks/{task_sid}` | yes |
| `twilio.list_taskrouter_tasks` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Tasks` | no |
| `twilio.create_taskrouter_task` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Tasks` | yes |
| `twilio.get_taskrouter_task_channel` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskChannels/{task_channel_sid}` | no |
| `twilio.update_taskrouter_task_channel` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskChannels/{task_channel_sid}` | yes |
| `twilio.delete_taskrouter_task_channel` | `DELETE https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskChannels/{task_channel_sid}` | yes |
| `twilio.list_taskrouter_task_channels` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskChannels` | no |
| `twilio.create_taskrouter_task_channel` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskChannels` | yes |
| `twilio.get_taskrouter_task_queue` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskQueues/{task_queue_sid}` | no |
| `twilio.update_taskrouter_task_queue` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskQueues/{task_queue_sid}` | yes |
| `twilio.delete_taskrouter_task_queue` | `DELETE https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskQueues/{task_queue_sid}` | yes |
| `twilio.list_taskrouter_task_queues` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskQueues` | no |
| `twilio.create_taskrouter_task_queue` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskQueues` | yes |
| `twilio.create_taskrouter_task_queue_bulk_real_time_statistics` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskQueues/RealTimeStatistics` | yes |
| `twilio.get_taskrouter_task_queue_cumulative_statistics` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskQueues/{task_queue_sid}/CumulativeStatistics` | no |
| `twilio.get_taskrouter_task_queue_real_time_statistics` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskQueues/{task_queue_sid}/RealTimeStatistics` | no |
| `twilio.get_taskrouter_task_queue_statistics` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskQueues/{task_queue_sid}/Statistics` | no |
| `twilio.list_taskrouter_task_queues_statistics` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/TaskQueues/Statistics` | no |
| `twilio.list_taskrouter_task_reservations` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Tasks/{task_sid}/Reservations` | no |
| `twilio.get_taskrouter_task_reservation` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Tasks/{task_sid}/Reservations/{reservation_sid}` | no |
| `twilio.update_taskrouter_task_reservation` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Tasks/{task_sid}/Reservations/{reservation_sid}` | yes |
| `twilio.list_taskrouter_workers` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers` | no |
| `twilio.create_taskrouter_worker` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers` | yes |
| `twilio.get_taskrouter_worker` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers/{worker_sid}` | no |
| `twilio.update_taskrouter_worker` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers/{worker_sid}` | yes |
| `twilio.delete_taskrouter_worker` | `DELETE https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers/{worker_sid}` | yes |
| `twilio.list_taskrouter_worker_channels` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers/{worker_sid}/Channels` | no |
| `twilio.get_taskrouter_worker_channel` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers/{worker_sid}/Channels/{channel_sid}` | no |
| `twilio.update_taskrouter_worker_channel` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers/{worker_sid}/Channels/{channel_sid}` | yes |
| `twilio.get_taskrouter_worker_instance_statistics` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers/{worker_sid}/Statistics` | no |
| `twilio.list_taskrouter_worker_reservations` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers/{worker_sid}/Reservations` | no |
| `twilio.get_taskrouter_worker_reservation` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers/{worker_sid}/Reservations/{reservation_sid}` | no |
| `twilio.update_taskrouter_worker_reservation` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers/{worker_sid}/Reservations/{reservation_sid}` | yes |
| `twilio.get_taskrouter_worker_statistics` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers/Statistics` | no |
| `twilio.get_taskrouter_workers_cumulative_statistics` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers/CumulativeStatistics` | no |
| `twilio.get_taskrouter_workers_real_time_statistics` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workers/RealTimeStatistics` | no |
| `twilio.get_taskrouter_workflow` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workflows/{workflow_sid}` | no |
| `twilio.update_taskrouter_workflow` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workflows/{workflow_sid}` | yes |
| `twilio.delete_taskrouter_workflow` | `DELETE https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workflows/{workflow_sid}` | yes |
| `twilio.list_taskrouter_workflows` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workflows` | no |
| `twilio.create_taskrouter_workflow` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workflows` | yes |
| `twilio.get_taskrouter_workflow_cumulative_statistics` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workflows/{workflow_sid}/CumulativeStatistics` | no |
| `twilio.get_taskrouter_workflow_real_time_statistics` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workflows/{workflow_sid}/RealTimeStatistics` | no |
| `twilio.get_taskrouter_workflow_statistics` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Workflows/{workflow_sid}/Statistics` | no |
| `twilio.get_taskrouter_workspace` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}` | no |
| `twilio.update_taskrouter_workspace` | `POST https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}` | yes |
| `twilio.delete_taskrouter_workspace` | `DELETE https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}` | yes |
| `twilio.list_taskrouter_workspaces` | `GET https://taskrouter.twilio.com/v1/Workspaces` | no |
| `twilio.create_taskrouter_workspace` | `POST https://taskrouter.twilio.com/v1/Workspaces` | yes |
| `twilio.get_taskrouter_workspace_cumulative_statistics` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/CumulativeStatistics` | no |
| `twilio.get_taskrouter_workspace_real_time_statistics` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/RealTimeStatistics` | no |
| `twilio.get_taskrouter_workspace_statistics` | `GET https://taskrouter.twilio.com/v1/Workspaces/{workspace_sid}/Statistics` | no |

### Elastic SIP Trunking

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.get_trunking_credential_list` | `GET https://trunking.twilio.com/v1/Trunks/{trunk_sid}/CredentialLists/{credential_list_sid}` | no |
| `twilio.delete_trunking_credential_list` | `DELETE https://trunking.twilio.com/v1/Trunks/{trunk_sid}/CredentialLists/{credential_list_sid}` | yes |
| `twilio.list_trunking_credential_lists` | `GET https://trunking.twilio.com/v1/Trunks/{trunk_sid}/CredentialLists` | no |
| `twilio.create_trunking_credential_list` | `POST https://trunking.twilio.com/v1/Trunks/{trunk_sid}/CredentialLists` | yes |
| `twilio.get_trunking_ip_access_control_list` | `GET https://trunking.twilio.com/v1/Trunks/{trunk_sid}/IpAccessControlLists/{ip_access_control_list_sid}` | no |
| `twilio.delete_trunking_ip_access_control_list` | `DELETE https://trunking.twilio.com/v1/Trunks/{trunk_sid}/IpAccessControlLists/{ip_access_control_list_sid}` | yes |
| `twilio.list_trunking_ip_access_control_lists` | `GET https://trunking.twilio.com/v1/Trunks/{trunk_sid}/IpAccessControlLists` | no |
| `twilio.create_trunking_ip_access_control_list` | `POST https://trunking.twilio.com/v1/Trunks/{trunk_sid}/IpAccessControlLists` | yes |
| `twilio.get_trunking_origination_url` | `GET https://trunking.twilio.com/v1/Trunks/{trunk_sid}/OriginationUrls/{origination_url_sid}` | no |
| `twilio.update_trunking_origination_url` | `POST https://trunking.twilio.com/v1/Trunks/{trunk_sid}/OriginationUrls/{origination_url_sid}` | yes |
| `twilio.delete_trunking_origination_url` | `DELETE https://trunking.twilio.com/v1/Trunks/{trunk_sid}/OriginationUrls/{origination_url_sid}` | yes |
| `twilio.list_trunking_origination_urls` | `GET https://trunking.twilio.com/v1/Trunks/{trunk_sid}/OriginationUrls` | no |
| `twilio.create_trunking_origination_url` | `POST https://trunking.twilio.com/v1/Trunks/{trunk_sid}/OriginationUrls` | yes |
| `twilio.get_trunking_phone_number` | `GET https://trunking.twilio.com/v1/Trunks/{trunk_sid}/PhoneNumbers/{phone_number_sid}` | no |
| `twilio.delete_trunking_phone_number` | `DELETE https://trunking.twilio.com/v1/Trunks/{trunk_sid}/PhoneNumbers/{phone_number_sid}` | yes |
| `twilio.list_trunking_phone_numbers` | `GET https://trunking.twilio.com/v1/Trunks/{trunk_sid}/PhoneNumbers` | no |
| `twilio.create_trunking_phone_number` | `POST https://trunking.twilio.com/v1/Trunks/{trunk_sid}/PhoneNumbers` | yes |
| `twilio.get_trunking_recording` | `GET https://trunking.twilio.com/v1/Trunks/{trunk_sid}/Recording` | no |
| `twilio.update_trunking_recording` | `POST https://trunking.twilio.com/v1/Trunks/{trunk_sid}/Recording` | yes |
| `twilio.get_trunking_trunk` | `GET https://trunking.twilio.com/v1/Trunks/{trunk_sid}` | no |
| `twilio.update_trunking_trunk` | `POST https://trunking.twilio.com/v1/Trunks/{trunk_sid}` | yes |
| `twilio.delete_trunking_trunk` | `DELETE https://trunking.twilio.com/v1/Trunks/{trunk_sid}` | yes |
| `twilio.list_trunking_trunks` | `GET https://trunking.twilio.com/v1/Trunks` | no |
| `twilio.create_trunking_trunk` | `POST https://trunking.twilio.com/v1/Trunks` | yes |

### Trust Hub

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.create_trusthub_a2p_brand_registration` | `POST https://trusthub.twilio.com/v1/A2PBrandRegistrations` | yes |
| `twilio.create_trusthub_a2p_campaign_registration` | `POST https://trusthub.twilio.com/v1/A2PCampaignRegistrations` | yes |
| `twilio.create_trusthub_compliance_inquiry` | `POST https://trusthub.twilio.com/v1/ComplianceInquiries/Customers/Initialize` | yes |
| `twilio.update_trusthub_compliance_inquiry` | `POST https://trusthub.twilio.com/v1/ComplianceInquiries/Customers/{customer_id}/Initialize` | yes |
| `twilio.create_trusthub_compliance_registration` | `POST https://trusthub.twilio.com/v1/ComplianceInquiries/Registration/RegulatoryCompliance/GB/Initialize` | yes |
| `twilio.update_trusthub_compliance_registration` | `POST https://trusthub.twilio.com/v1/ComplianceInquiries/Registration/{registration_id}/RegulatoryCompliance/GB/Initialize` | yes |
| `twilio.create_trusthub_compliance_tollfree_inquiry` | `POST https://trusthub.twilio.com/v1/ComplianceInquiries/Tollfree/Initialize` | yes |
| `twilio.list_trusthub_customer_profiles` | `GET https://trusthub.twilio.com/v1/CustomerProfiles` | no |
| `twilio.create_trusthub_customer_profile` | `POST https://trusthub.twilio.com/v1/CustomerProfiles` | yes |
| `twilio.get_trusthub_customer_profile` | `GET https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}` | no |
| `twilio.update_trusthub_customer_profile` | `POST https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}` | yes |
| `twilio.delete_trusthub_customer_profile` | `DELETE https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}` | yes |
| `twilio.list_trusthub_customer_profile_channel_endpoint_assignments` | `GET https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}/ChannelEndpointAssignments` | no |
| `twilio.create_trusthub_customer_profile_channel_endpoint_assignment` | `POST https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}/ChannelEndpointAssignments` | yes |
| `twilio.get_trusthub_customer_profile_channel_endpoint_assignment` | `GET https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}/ChannelEndpointAssignments/{channel_endpoint_assignment_sid}` | no |
| `twilio.delete_trusthub_customer_profile_channel_endpoint_assignment` | `DELETE https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}/ChannelEndpointAssignments/{channel_endpoint_assignment_sid}` | yes |
| `twilio.list_trusthub_customer_profile_entity_assignments` | `GET https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}/EntityAssignments` | no |
| `twilio.create_trusthub_customer_profile_entity_assignment` | `POST https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}/EntityAssignments` | yes |
| `twilio.get_trusthub_customer_profile_entity_assignment` | `GET https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}/EntityAssignments/{entity_assignment_sid}` | no |
| `twilio.delete_trusthub_customer_profile_entity_assignment` | `DELETE https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}/EntityAssignments/{entity_assignment_sid}` | yes |
| `twilio.list_trusthub_customer_profile_evaluations` | `GET https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}/Evaluations` | no |
| `twilio.create_trusthub_customer_profile_evaluation` | `POST https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}/Evaluations` | yes |
| `twilio.get_trusthub_customer_profile_evaluation` | `GET https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}/Evaluations/{evaluation_sid}` | no |
| `twilio.get_trusthub_customer_profile_provisional_copy` | `GET https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}/ProvisionalCopy` | no |
| `twilio.create_trusthub_customer_profile_provisional_copy` | `POST https://trusthub.twilio.com/v1/CustomerProfiles/{customer_profile_sid}/ProvisionalCopy` | yes |
| `twilio.list_trusthub_end_users` | `GET https://trusthub.twilio.com/v1/EndUsers` | no |
| `twilio.create_trusthub_end_user` | `POST https://trusthub.twilio.com/v1/EndUsers` | yes |
| `twilio.get_trusthub_end_user` | `GET https://trusthub.twilio.com/v1/EndUsers/{end_user_sid}` | no |
| `twilio.update_trusthub_end_user` | `POST https://trusthub.twilio.com/v1/EndUsers/{end_user_sid}` | yes |
| `twilio.delete_trusthub_end_user` | `DELETE https://trusthub.twilio.com/v1/EndUsers/{end_user_sid}` | yes |
| `twilio.list_trusthub_end_user_types` | `GET https://trusthub.twilio.com/v1/EndUserTypes` | no |
| `twilio.get_trusthub_end_user_type` | `GET https://trusthub.twilio.com/v1/EndUserTypes/{end_user_type_sid}` | no |
| `twilio.list_trusthub_policies` | `GET https://trusthub.twilio.com/v1/Policies` | no |
| `twilio.get_trusthub_policy` | `GET https://trusthub.twilio.com/v1/Policies/{policy_sid}` | no |
| `twilio.list_trusthub_supporting_documents` | `GET https://trusthub.twilio.com/v1/SupportingDocuments` | no |
| `twilio.create_trusthub_supporting_document` | `POST https://trusthub.twilio.com/v1/SupportingDocuments` | yes |
| `twilio.get_trusthub_supporting_document` | `GET https://trusthub.twilio.com/v1/SupportingDocuments/{supporting_document_sid}` | no |
| `twilio.update_trusthub_supporting_document` | `POST https://trusthub.twilio.com/v1/SupportingDocuments/{supporting_document_sid}` | yes |
| `twilio.delete_trusthub_supporting_document` | `DELETE https://trusthub.twilio.com/v1/SupportingDocuments/{supporting_document_sid}` | yes |
| `twilio.list_trusthub_supporting_document_types` | `GET https://trusthub.twilio.com/v1/SupportingDocumentTypes` | no |
| `twilio.get_trusthub_supporting_document_type` | `GET https://trusthub.twilio.com/v1/SupportingDocumentTypes/{supporting_document_type_sid}` | no |
| `twilio.list_trusthub_trust_products` | `GET https://trusthub.twilio.com/v1/TrustProducts` | no |
| `twilio.create_trusthub_trust_product` | `POST https://trusthub.twilio.com/v1/TrustProducts` | yes |
| `twilio.get_trusthub_trust_product` | `GET https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}` | no |
| `twilio.update_trusthub_trust_product` | `POST https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}` | yes |
| `twilio.delete_trusthub_trust_product` | `DELETE https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}` | yes |
| `twilio.list_trusthub_trust_product_channel_endpoint_assignments` | `GET https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}/ChannelEndpointAssignments` | no |
| `twilio.create_trusthub_trust_product_channel_endpoint_assignment` | `POST https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}/ChannelEndpointAssignments` | yes |
| `twilio.get_trusthub_trust_product_channel_endpoint_assignment` | `GET https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}/ChannelEndpointAssignments/{channel_endpoint_assignment_sid}` | no |
| `twilio.delete_trusthub_trust_product_channel_endpoint_assignment` | `DELETE https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}/ChannelEndpointAssignments/{channel_endpoint_assignment_sid}` | yes |
| `twilio.list_trusthub_trust_product_entity_assignments` | `GET https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}/EntityAssignments` | no |
| `twilio.create_trusthub_trust_product_entity_assignment` | `POST https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}/EntityAssignments` | yes |
| `twilio.get_trusthub_trust_product_entity_assignment` | `GET https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}/EntityAssignments/{entity_assignment_sid}` | no |
| `twilio.delete_trusthub_trust_product_entity_assignment` | `DELETE https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}/EntityAssignments/{entity_assignment_sid}` | yes |
| `twilio.list_trusthub_trust_product_evaluations` | `GET https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}/Evaluations` | no |
| `twilio.create_trusthub_trust_product_evaluation` | `POST https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}/Evaluations` | yes |
| `twilio.get_trusthub_trust_product_evaluation` | `GET https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}/Evaluations/{evaluation_sid}` | no |
| `twilio.get_trusthub_trust_product_provisional_copy` | `GET https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}/ProvisionalCopy` | no |
| `twilio.create_trusthub_trust_product_provisional_copy` | `POST https://trusthub.twilio.com/v1/TrustProducts/{trust_product_sid}/ProvisionalCopy` | yes |

### Video

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.get_video_composition` | `GET https://video.twilio.com/v1/Compositions/{composition_sid}` | no |
| `twilio.delete_video_composition` | `DELETE https://video.twilio.com/v1/Compositions/{composition_sid}` | yes |
| `twilio.list_video_compositions` | `GET https://video.twilio.com/v1/Compositions` | no |
| `twilio.create_video_composition` | `POST https://video.twilio.com/v1/Compositions` | yes |
| `twilio.get_video_composition_hook` | `GET https://video.twilio.com/v1/CompositionHooks/{composition_hook_sid}` | no |
| `twilio.update_video_composition_hook` | `POST https://video.twilio.com/v1/CompositionHooks/{composition_hook_sid}` | yes |
| `twilio.delete_video_composition_hook` | `DELETE https://video.twilio.com/v1/CompositionHooks/{composition_hook_sid}` | yes |
| `twilio.list_video_composition_hooks` | `GET https://video.twilio.com/v1/CompositionHooks` | no |
| `twilio.create_video_composition_hook` | `POST https://video.twilio.com/v1/CompositionHooks` | yes |
| `twilio.get_video_composition_settings` | `GET https://video.twilio.com/v1/CompositionSettings/Default` | no |
| `twilio.create_video_composition_settings` | `POST https://video.twilio.com/v1/CompositionSettings/Default` | yes |
| `twilio.get_video_recording` | `GET https://video.twilio.com/v1/Recordings/{recording_sid}` | no |
| `twilio.delete_video_recording` | `DELETE https://video.twilio.com/v1/Recordings/{recording_sid}` | yes |
| `twilio.list_video_recordings` | `GET https://video.twilio.com/v1/Recordings` | no |
| `twilio.get_video_recording_settings` | `GET https://video.twilio.com/v1/RecordingSettings/Default` | no |
| `twilio.create_video_recording_settings` | `POST https://video.twilio.com/v1/RecordingSettings/Default` | yes |
| `twilio.get_video_room` | `GET https://video.twilio.com/v1/Rooms/{room_sid}` | no |
| `twilio.update_video_room` | `POST https://video.twilio.com/v1/Rooms/{room_sid}` | yes |
| `twilio.list_video_rooms` | `GET https://video.twilio.com/v1/Rooms` | no |
| `twilio.create_video_room` | `POST https://video.twilio.com/v1/Rooms` | yes |
| `twilio.get_video_room_participant` | `GET https://video.twilio.com/v1/Rooms/{room_sid}/Participants/{participant_sid}` | no |
| `twilio.update_video_room_participant` | `POST https://video.twilio.com/v1/Rooms/{room_sid}/Participants/{participant_sid}` | yes |
| `twilio.list_video_room_participants` | `GET https://video.twilio.com/v1/Rooms/{room_sid}/Participants` | no |
| `twilio.update_video_room_participant_anonymize` | `POST https://video.twilio.com/v1/Rooms/{room_sid}/Participants/{participant_sid}/Anonymize` | yes |
| `twilio.get_video_room_participant_published_track` | `GET https://video.twilio.com/v1/Rooms/{room_sid}/Participants/{participant_sid}/PublishedTracks/{published_track_sid}` | no |
| `twilio.list_video_room_participant_published_tracks` | `GET https://video.twilio.com/v1/Rooms/{room_sid}/Participants/{participant_sid}/PublishedTracks` | no |
| `twilio.get_video_room_participant_subscribe_rule` | `GET https://video.twilio.com/v1/Rooms/{room_sid}/Participants/{participant_sid}/SubscribeRules` | no |
| `twilio.update_video_room_participant_subscribe_rule` | `POST https://video.twilio.com/v1/Rooms/{room_sid}/Participants/{participant_sid}/SubscribeRules` | yes |
| `twilio.get_video_room_participant_subscribed_track` | `GET https://video.twilio.com/v1/Rooms/{room_sid}/Participants/{participant_sid}/SubscribedTracks/{subscribed_track_sid}` | no |
| `twilio.list_video_room_participant_subscribed_tracks` | `GET https://video.twilio.com/v1/Rooms/{room_sid}/Participants/{participant_sid}/SubscribedTracks` | no |
| `twilio.get_video_room_recording` | `GET https://video.twilio.com/v1/Rooms/{room_sid}/Recordings/{recording_sid}` | no |
| `twilio.delete_video_room_recording` | `DELETE https://video.twilio.com/v1/Rooms/{room_sid}/Recordings/{recording_sid}` | yes |
| `twilio.list_video_room_recordings` | `GET https://video.twilio.com/v1/Rooms/{room_sid}/Recordings` | no |
| `twilio.get_video_room_recording_rule` | `GET https://video.twilio.com/v1/Rooms/{room_sid}/RecordingRules` | no |
| `twilio.update_video_room_recording_rule` | `POST https://video.twilio.com/v1/Rooms/{room_sid}/RecordingRules` | yes |
| `twilio.get_video_room_transcriptions` | `GET https://video.twilio.com/v1/Rooms/{room_sid}/Transcriptions/{ttid}` | no |
| `twilio.update_video_room_transcriptions` | `POST https://video.twilio.com/v1/Rooms/{room_sid}/Transcriptions/{ttid}` | yes |
| `twilio.list_video_room_transcriptions` | `GET https://video.twilio.com/v1/Rooms/{room_sid}/Transcriptions` | no |
| `twilio.create_video_room_transcriptions` | `POST https://video.twilio.com/v1/Rooms/{room_sid}/Transcriptions` | yes |

### Voice (BYOC, dialing permissions, configurations, transcriptions)

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.delete_voice_archived_call` | `DELETE https://voice.twilio.com/v1/Archives/{date}/Calls/{call_sid}` | yes |
| `twilio.list_voice_byoc_trunks` | `GET https://voice.twilio.com/v1/ByocTrunks` | no |
| `twilio.create_voice_byoc_trunk` | `POST https://voice.twilio.com/v1/ByocTrunks` | yes |
| `twilio.get_voice_byoc_trunk` | `GET https://voice.twilio.com/v1/ByocTrunks/{byoc_trunk_sid}` | no |
| `twilio.update_voice_byoc_trunk` | `POST https://voice.twilio.com/v1/ByocTrunks/{byoc_trunk_sid}` | yes |
| `twilio.delete_voice_byoc_trunk` | `DELETE https://voice.twilio.com/v1/ByocTrunks/{byoc_trunk_sid}` | yes |
| `twilio.list_voice_connection_policies` | `GET https://voice.twilio.com/v1/ConnectionPolicies` | no |
| `twilio.create_voice_connection_policy` | `POST https://voice.twilio.com/v1/ConnectionPolicies` | yes |
| `twilio.get_voice_connection_policy` | `GET https://voice.twilio.com/v1/ConnectionPolicies/{connection_policy_sid}` | no |
| `twilio.update_voice_connection_policy` | `POST https://voice.twilio.com/v1/ConnectionPolicies/{connection_policy_sid}` | yes |
| `twilio.delete_voice_connection_policy` | `DELETE https://voice.twilio.com/v1/ConnectionPolicies/{connection_policy_sid}` | yes |
| `twilio.list_voice_connection_policy_targets` | `GET https://voice.twilio.com/v1/ConnectionPolicies/{connection_policy_sid}/Targets` | no |
| `twilio.create_voice_connection_policy_target` | `POST https://voice.twilio.com/v1/ConnectionPolicies/{connection_policy_sid}/Targets` | yes |
| `twilio.get_voice_connection_policy_target` | `GET https://voice.twilio.com/v1/ConnectionPolicies/{connection_policy_sid}/Targets/{target_sid}` | no |
| `twilio.update_voice_connection_policy_target` | `POST https://voice.twilio.com/v1/ConnectionPolicies/{connection_policy_sid}/Targets/{target_sid}` | yes |
| `twilio.delete_voice_connection_policy_target` | `DELETE https://voice.twilio.com/v1/ConnectionPolicies/{connection_policy_sid}/Targets/{target_sid}` | yes |
| `twilio.get_voice_dialing_permissions_country` | `GET https://voice.twilio.com/v1/DialingPermissions/Countries/{iso_code}` | no |
| `twilio.list_voice_dialing_permissions_countries` | `GET https://voice.twilio.com/v1/DialingPermissions/Countries` | no |
| `twilio.create_voice_dialing_permissions_country_bulk_update` | `POST https://voice.twilio.com/v1/DialingPermissions/BulkCountryUpdates` | yes |
| `twilio.list_voice_dialing_permissions_hrs_prefixes` | `GET https://voice.twilio.com/v1/DialingPermissions/Countries/{iso_code}/HighRiskSpecialPrefixes` | no |
| `twilio.get_voice_dialing_permissions_settings` | `GET https://voice.twilio.com/v1/Settings` | no |
| `twilio.update_voice_dialing_permissions_settings` | `POST https://voice.twilio.com/v1/Settings` | yes |
| `twilio.list_voice_ip_records` | `GET https://voice.twilio.com/v1/IpRecords` | no |
| `twilio.create_voice_ip_record` | `POST https://voice.twilio.com/v1/IpRecords` | yes |
| `twilio.get_voice_ip_record` | `GET https://voice.twilio.com/v1/IpRecords/{ip_record_sid}` | no |
| `twilio.update_voice_ip_record` | `POST https://voice.twilio.com/v1/IpRecords/{ip_record_sid}` | yes |
| `twilio.delete_voice_ip_record` | `DELETE https://voice.twilio.com/v1/IpRecords/{ip_record_sid}` | yes |
| `twilio.list_voice_source_ip_mappings` | `GET https://voice.twilio.com/v1/SourceIpMappings` | no |
| `twilio.create_voice_source_ip_mapping` | `POST https://voice.twilio.com/v1/SourceIpMappings` | yes |
| `twilio.get_voice_source_ip_mapping` | `GET https://voice.twilio.com/v1/SourceIpMappings/{source_ip_mapping_sid}` | no |
| `twilio.update_voice_source_ip_mapping` | `POST https://voice.twilio.com/v1/SourceIpMappings/{source_ip_mapping_sid}` | yes |
| `twilio.delete_voice_source_ip_mapping` | `DELETE https://voice.twilio.com/v1/SourceIpMappings/{source_ip_mapping_sid}` | yes |
| `twilio.create_voice_recording_configuration` | `POST https://voice.twilio.com/v2/Configurations/Recording` | yes |
| `twilio.get_voice_recording_configuration` | `GET https://voice.twilio.com/v2/Configurations/Recording/{id_or_unique_name}` | no |
| `twilio.update_voice_recording_configuration` | `PUT https://voice.twilio.com/v2/Configurations/Recording/{id_or_unique_name}` | yes |
| `twilio.delete_voice_recording_configuration` | `DELETE https://voice.twilio.com/v2/Configurations/Recording/{id_or_unique_name}` | yes |
| `twilio.create_voice_transcription_configuration` | `POST https://voice.twilio.com/v2/Configurations/Transcription` | yes |
| `twilio.get_voice_transcription_configuration` | `GET https://voice.twilio.com/v2/Configurations/Transcription/{id_or_unique_name}` | no |
| `twilio.update_voice_transcription_configuration` | `PUT https://voice.twilio.com/v2/Configurations/Transcription/{id_or_unique_name}` | yes |
| `twilio.delete_voice_transcription_configuration` | `DELETE https://voice.twilio.com/v2/Configurations/Transcription/{id_or_unique_name}` | yes |
| `twilio.get_voice_configuration` | `GET https://voice.twilio.com/v2/Configurations/{type}/{id_or_unique_name}` | no |
| `twilio.update_voice_configuration` | `PUT https://voice.twilio.com/v2/Configurations/{type}/{id_or_unique_name}` | yes |
| `twilio.delete_voice_configuration` | `DELETE https://voice.twilio.com/v2/Configurations/{type}/{id_or_unique_name}` | yes |
| `twilio.create_voice_configuration` | `POST https://voice.twilio.com/v2/Configurations/{type}` | yes |
| `twilio.get_voice_default_configuration` | `GET https://voice.twilio.com/v2/Configurations/{type}/Default` | no |
| `twilio.set_voice_default_configuration` | `POST https://voice.twilio.com/v2/Configurations/{type}/Default` | yes |
| `twilio.get_voice_account_default_configuration` | `GET https://voice.twilio.com/v2/AccountDefaultConfiguration/{type}` | no |
| `twilio.create_voice_account_default_configuration` | `POST https://voice.twilio.com/v2/AccountDefaultConfiguration/{type}` | yes |
| `twilio.update_voice_account_default_configuration` | `PUT https://voice.twilio.com/v2/AccountDefaultConfiguration/{type}` | yes |
| `twilio.delete_voice_account_default_configuration` | `DELETE https://voice.twilio.com/v2/AccountDefaultConfiguration/{type}` | yes |
| `twilio.get_voice_account_default_recording_configuration` | `GET https://voice.twilio.com/v2/AccountDefaultConfiguration/Recording` | no |
| `twilio.create_voice_account_default_recording_configuration` | `POST https://voice.twilio.com/v2/AccountDefaultConfiguration/Recording` | yes |
| `twilio.update_voice_account_default_recording_configuration` | `PUT https://voice.twilio.com/v2/AccountDefaultConfiguration/Recording` | yes |
| `twilio.delete_voice_account_default_recording_configuration` | `DELETE https://voice.twilio.com/v2/AccountDefaultConfiguration/Recording` | yes |
| `twilio.get_voice_v3_transcription` | `GET https://voice.twilio.com/v3/Transcriptions/{transcription_id}` | no |
| `twilio.list_voice_v3_transcriptions` | `GET https://voice.twilio.com/v3/Transcriptions` | no |
| `twilio.create_voice_v3_transcription` | `POST https://voice.twilio.com/v3/Transcriptions` | yes |

### Programmable Wireless

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_wireless_account_usage_records` | `GET https://wireless.twilio.com/v1/UsageRecords` | no |
| `twilio.get_wireless_command` | `GET https://wireless.twilio.com/v1/Commands/{command_sid}` | no |
| `twilio.delete_wireless_command` | `DELETE https://wireless.twilio.com/v1/Commands/{command_sid}` | yes |
| `twilio.list_wireless_commands` | `GET https://wireless.twilio.com/v1/Commands` | no |
| `twilio.create_wireless_command` | `POST https://wireless.twilio.com/v1/Commands` | yes |
| `twilio.list_wireless_data_sessions` | `GET https://wireless.twilio.com/v1/Sims/{sim_sid}/DataSessions` | no |
| `twilio.list_wireless_rate_plans` | `GET https://wireless.twilio.com/v1/RatePlans` | no |
| `twilio.create_wireless_rate_plan` | `POST https://wireless.twilio.com/v1/RatePlans` | yes |
| `twilio.get_wireless_rate_plan` | `GET https://wireless.twilio.com/v1/RatePlans/{rate_plan_sid}` | no |
| `twilio.update_wireless_rate_plan` | `POST https://wireless.twilio.com/v1/RatePlans/{rate_plan_sid}` | yes |
| `twilio.delete_wireless_rate_plan` | `DELETE https://wireless.twilio.com/v1/RatePlans/{rate_plan_sid}` | yes |
| `twilio.get_wireless_sim` | `GET https://wireless.twilio.com/v1/Sims/{sim_sid}` | no |
| `twilio.update_wireless_sim` | `POST https://wireless.twilio.com/v1/Sims/{sim_sid}` | yes |
| `twilio.delete_wireless_sim` | `DELETE https://wireless.twilio.com/v1/Sims/{sim_sid}` | yes |
| `twilio.list_wireless_sims` | `GET https://wireless.twilio.com/v1/Sims` | no |
| `twilio.list_wireless_usage_records` | `GET https://wireless.twilio.com/v1/Sims/{sim_sid}/UsageRecords` | no |

### Conversation Orchestrator (Conversations v2)

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_orchestrator_configurations` | `GET https://conversations.twilio.com/v2/ControlPlane/Configurations` | no |
| `twilio.create_orchestrator_configuration` | `POST https://conversations.twilio.com/v2/ControlPlane/Configurations` | yes |
| `twilio.get_orchestrator_configuration` | `GET https://conversations.twilio.com/v2/ControlPlane/Configurations/{configuration_id}` | no |
| `twilio.update_orchestrator_configuration` | `PUT https://conversations.twilio.com/v2/ControlPlane/Configurations/{configuration_id}` | yes |
| `twilio.patch_orchestrator_configuration` | `PATCH https://conversations.twilio.com/v2/ControlPlane/Configurations/{configuration_id}` | yes |
| `twilio.delete_orchestrator_configuration` | `DELETE https://conversations.twilio.com/v2/ControlPlane/Configurations/{configuration_id}` | yes |
| `twilio.list_orchestrator_conversations` | `GET https://conversations.twilio.com/v2/Conversations` | no |
| `twilio.create_orchestrator_conversation` | `POST https://conversations.twilio.com/v2/Conversations` | yes |
| `twilio.get_orchestrator_conversation` | `GET https://conversations.twilio.com/v2/Conversations/{conversation_id}` | no |
| `twilio.update_orchestrator_conversation` | `PUT https://conversations.twilio.com/v2/Conversations/{conversation_id}` | yes |
| `twilio.patch_orchestrator_conversation` | `PATCH https://conversations.twilio.com/v2/Conversations/{conversation_id}` | yes |
| `twilio.delete_orchestrator_conversation` | `DELETE https://conversations.twilio.com/v2/Conversations/{conversation_id}` | yes |
| `twilio.create_orchestrator_conversation_action` | `POST https://conversations.twilio.com/v2/Conversations/{conversation_id}/Actions` | yes |
| `twilio.get_orchestrator_conversation_action` | `GET https://conversations.twilio.com/v2/Conversations/{conversation_id}/Actions/{action_id}` | no |
| `twilio.list_orchestrator_participants` | `GET https://conversations.twilio.com/v2/Conversations/{conversation_id}/Participants` | no |
| `twilio.create_orchestrator_participant` | `POST https://conversations.twilio.com/v2/Conversations/{conversation_id}/Participants` | yes |
| `twilio.get_orchestrator_participant` | `GET https://conversations.twilio.com/v2/Conversations/{conversation_id}/Participants/{participant_id}` | no |
| `twilio.update_orchestrator_participant` | `PUT https://conversations.twilio.com/v2/Conversations/{conversation_id}/Participants/{participant_id}` | yes |
| `twilio.list_orchestrator_communications` | `GET https://conversations.twilio.com/v2/Conversations/{conversation_id}/Communications` | no |
| `twilio.create_orchestrator_communication` | `POST https://conversations.twilio.com/v2/Conversations/{conversation_id}/Communications` | yes |
| `twilio.get_orchestrator_communication` | `GET https://conversations.twilio.com/v2/Conversations/{conversation_id}/Communications/{communication_id}` | no |
| `twilio.get_orchestrator_operation` | `GET https://conversations.twilio.com/v2/ControlPlane/Operations/{operation_id}` | no |

### Conversational Intelligence (v3)

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_intelligence_v3_configurations` | `GET https://intelligence.twilio.com/v3/ControlPlane/Configurations` | no |
| `twilio.create_intelligence_v3_configuration` | `POST https://intelligence.twilio.com/v3/ControlPlane/Configurations` | yes |
| `twilio.get_intelligence_v3_configuration` | `GET https://intelligence.twilio.com/v3/ControlPlane/Configurations/{configuration_id}` | no |
| `twilio.update_intelligence_v3_configuration` | `PUT https://intelligence.twilio.com/v3/ControlPlane/Configurations/{configuration_id}` | yes |
| `twilio.delete_intelligence_v3_configuration` | `DELETE https://intelligence.twilio.com/v3/ControlPlane/Configurations/{configuration_id}` | yes |
| `twilio.list_intelligence_v3_operators` | `GET https://intelligence.twilio.com/v3/ControlPlane/Operators` | no |
| `twilio.create_intelligence_v3_operator` | `POST https://intelligence.twilio.com/v3/ControlPlane/Operators` | yes |
| `twilio.get_intelligence_v3_operator` | `GET https://intelligence.twilio.com/v3/ControlPlane/Operators/{operator_id}` | no |
| `twilio.update_intelligence_v3_operator` | `PUT https://intelligence.twilio.com/v3/ControlPlane/Operators/{operator_id}` | yes |
| `twilio.delete_intelligence_v3_operator` | `DELETE https://intelligence.twilio.com/v3/ControlPlane/Operators/{operator_id}` | yes |
| `twilio.list_intelligence_v3_operator_versions` | `GET https://intelligence.twilio.com/v3/ControlPlane/Operators/{operator_id}/Versions` | no |
| `twilio.get_intelligence_v3_operator_version` | `GET https://intelligence.twilio.com/v3/ControlPlane/Operators/{operator_id}/Versions/{version}` | no |
| `twilio.list_intelligence_v3_operator_results` | `GET https://intelligence.twilio.com/v3/OperatorResults` | no |
| `twilio.get_intelligence_v3_operator_result` | `GET https://intelligence.twilio.com/v3/OperatorResults/{operator_result_id}` | no |
| `twilio.delete_intelligence_v3_operator_result` | `DELETE https://intelligence.twilio.com/v3/OperatorResults/{operator_result_id}` | yes |
| `twilio.list_intelligence_v3_conversations` | `GET https://intelligence.twilio.com/v3/Conversations` | no |
| `twilio.get_intelligence_v3_conversation` | `GET https://intelligence.twilio.com/v3/Conversations/{conversation_id}` | no |
| `twilio.create_intelligence_v3_rule_execution` | `POST https://intelligence.twilio.com/v3/RuleExecutions` | yes |

### Conversation Insights (v3)

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.get_insights_query_results` | `GET https://insights.twilio.com/v3/InsightsDomains/Conversations/Query` | no |
| `twilio.create_insights_query_results` | `POST https://insights.twilio.com/v3/InsightsDomains/Conversations/Query` | yes |
| `twilio.get_insights_metadata` | `GET https://insights.twilio.com/v3/InsightsDomains/Conversations/Metadata` | no |
| `twilio.list_insights_query_jobs` | `GET https://insights.twilio.com/v3/InsightsDomains/Conversations/QueryJobs` | no |
| `twilio.create_insights_query_job` | `POST https://insights.twilio.com/v3/InsightsDomains/Conversations/QueryJobs` | yes |
| `twilio.get_insights_query_job_status` | `GET https://insights.twilio.com/v3/InsightsDomains/Conversations/QueryJobs/{operation_id}` | no |
| `twilio.get_insights_query_job_results` | `GET https://insights.twilio.com/v3/InsightsDomains/Conversations/QueryJobs/{operation_id}/Results` | no |
| `twilio.list_insights_custom_field_mappings` | `GET https://insights.twilio.com/v3/ControlPlane/ConversationInsights/CustomFieldMappings` | no |
| `twilio.create_insights_custom_field_mapping` | `POST https://insights.twilio.com/v3/ControlPlane/ConversationInsights/CustomFieldMappings` | yes |
| `twilio.get_insights_custom_field_mapping` | `GET https://insights.twilio.com/v3/ControlPlane/ConversationInsights/CustomFieldMappings/{mapping_id}` | no |
| `twilio.patch_insights_custom_field_mapping` | `PATCH https://insights.twilio.com/v3/ControlPlane/ConversationInsights/CustomFieldMappings/{mapping_id}` | yes |
| `twilio.get_insights_custom_field_mapping_capacity` | `GET https://insights.twilio.com/v3/ControlPlane/ConversationInsights/CustomFieldMappingsCapacity` | no |

### Knowledge bases

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.list_knowledge_sources` | `GET https://knowledge.twilio.com/v2/KnowledgeBases/{kb_id}/Knowledge` | no |
| `twilio.create_knowledge_source` | `POST https://knowledge.twilio.com/v2/KnowledgeBases/{kb_id}/Knowledge` | yes |
| `twilio.search_knowledge_base` | `POST https://knowledge.twilio.com/v2/KnowledgeBases/{kb_id}/Search` | yes |
| `twilio.get_knowledge_source` | `GET https://knowledge.twilio.com/v2/KnowledgeBases/{kb_id}/Knowledge/{knowledge_id}` | no |
| `twilio.update_knowledge_source` | `PATCH https://knowledge.twilio.com/v2/KnowledgeBases/{kb_id}/Knowledge/{knowledge_id}` | yes |
| `twilio.delete_knowledge_source` | `DELETE https://knowledge.twilio.com/v2/KnowledgeBases/{kb_id}/Knowledge/{knowledge_id}` | yes |
| `twilio.list_knowledge_chunks` | `GET https://knowledge.twilio.com/v2/KnowledgeBases/{kb_id}/Knowledge/{knowledge_id}/Chunks` | no |
| `twilio.list_knowledge_bases` | `GET https://knowledge.twilio.com/v2/ControlPlane/KnowledgeBases` | no |
| `twilio.create_knowledge_base` | `POST https://knowledge.twilio.com/v2/ControlPlane/KnowledgeBases` | yes |
| `twilio.get_knowledge_base` | `GET https://knowledge.twilio.com/v2/ControlPlane/KnowledgeBases/{kb_id}` | no |
| `twilio.update_knowledge_base` | `PATCH https://knowledge.twilio.com/v2/ControlPlane/KnowledgeBases/{kb_id}` | yes |
| `twilio.delete_knowledge_base` | `DELETE https://knowledge.twilio.com/v2/ControlPlane/KnowledgeBases/{kb_id}` | yes |
| `twilio.get_knowledge_operation` | `GET https://knowledge.twilio.com/v2/ControlPlane/Operations/{operation_id}` | no |

### Memory stores and profiles

| Capability | HTTP | Destructive |
|---|---|---|
| `twilio.get_memory_profile` | `GET https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}` | no |
| `twilio.patch_memory_profile_traits` | `PATCH https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}` | yes |
| `twilio.delete_memory_profile` | `DELETE https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}` | yes |
| `twilio.lookup_memory_profiles` | `POST https://memory.twilio.com/v1/Stores/{store_id}/Profiles/Lookup` | yes |
| `twilio.list_memory_profile_identifiers` | `GET https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/Identifiers` | no |
| `twilio.create_memory_profile_identifier` | `POST https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/Identifiers` | yes |
| `twilio.get_memory_profile_identifier` | `GET https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/Identifiers/{identifier_type}` | no |
| `twilio.patch_memory_profile_identifier` | `PATCH https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/Identifiers/{identifier_type}` | yes |
| `twilio.delete_memory_profile_identifier` | `DELETE https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/Identifiers/{identifier_type}` | yes |
| `twilio.recall_memory_profile` | `POST https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/Recall` | yes |
| `twilio.list_memory_profile_observations` | `GET https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/Observations` | no |
| `twilio.create_memory_profile_observation` | `POST https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/Observations` | yes |
| `twilio.get_memory_profile_observation` | `GET https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/Observations/{observation_id}` | no |
| `twilio.patch_memory_profile_observation` | `PATCH https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/Observations/{observation_id}` | yes |
| `twilio.delete_memory_profile_observation` | `DELETE https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/Observations/{observation_id}` | yes |
| `twilio.list_memory_observation_revisions` | `GET https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/Observations/{observation_id}/Revisions` | no |
| `twilio.list_memory_profile_conversation_summaries` | `GET https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/ConversationSummaries` | no |
| `twilio.create_memory_profile_conversation_summary` | `POST https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/ConversationSummaries` | yes |
| `twilio.list_memory_profiles` | `GET https://memory.twilio.com/v1/Stores/{store_id}/Profiles` | no |
| `twilio.create_memory_profile` | `POST https://memory.twilio.com/v1/Stores/{store_id}/Profiles` | yes |
| `twilio.upsert_memory_profiles` | `PUT https://memory.twilio.com/v1/Stores/{store_id}/Profiles/Bulk` | yes |
| `twilio.list_memory_profile_traits` | `GET https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/Traits` | no |
| `twilio.list_memory_stores` | `GET https://memory.twilio.com/v1/ControlPlane/Stores` | no |
| `twilio.create_memory_store` | `POST https://memory.twilio.com/v1/ControlPlane/Stores` | yes |
| `twilio.get_memory_store` | `GET https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}` | no |
| `twilio.patch_memory_store` | `PATCH https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}` | yes |
| `twilio.delete_memory_store` | `DELETE https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}` | yes |
| `twilio.get_memory_identity_resolution_settings` | `GET https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}/IdentityResolutionSettings` | no |
| `twilio.update_memory_identity_resolution_settings` | `PUT https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}/IdentityResolutionSettings` | yes |
| `twilio.list_memory_trait_groups` | `GET https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}/TraitGroups` | no |
| `twilio.create_memory_trait_group` | `POST https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}/TraitGroups` | yes |
| `twilio.get_memory_trait_group` | `GET https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}/TraitGroups/{trait_group_name}` | no |
| `twilio.patch_memory_trait_group` | `PATCH https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}/TraitGroups/{trait_group_name}` | yes |
| `twilio.delete_memory_trait_group` | `DELETE https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}/TraitGroups/{trait_group_name}` | yes |
| `twilio.list_memory_data_mappings` | `GET https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}/DataMappings` | no |
| `twilio.create_memory_data_mapping` | `POST https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}/DataMappings` | yes |
| `twilio.get_memory_data_mapping` | `GET https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}/DataMappings/{data_mapping_id}` | no |
| `twilio.patch_memory_data_mapping` | `PATCH https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}/DataMappings/{data_mapping_id}` | yes |
| `twilio.delete_memory_data_mapping` | `DELETE https://memory.twilio.com/v1/ControlPlane/Stores/{store_id}/DataMappings/{data_mapping_id}` | yes |
| `twilio.get_memory_profile_conversation_summary` | `GET https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/ConversationSummaries/{summary_id}` | no |
| `twilio.patch_memory_profile_conversation_summary` | `PATCH https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/ConversationSummaries/{summary_id}` | yes |
| `twilio.delete_memory_profile_conversation_summary` | `DELETE https://memory.twilio.com/v1/Stores/{store_id}/Profiles/{profile_id}/ConversationSummaries/{summary_id}` | yes |
| `twilio.list_memory_profile_imports` | `GET https://memory.twilio.com/v1/Stores/{store_id}/Profiles/Imports` | no |
| `twilio.create_memory_profile_import` | `POST https://memory.twilio.com/v1/Stores/{store_id}/Profiles/Imports` | yes |
| `twilio.get_memory_profile_import` | `GET https://memory.twilio.com/v1/Stores/{store_id}/Profiles/Imports/{import_id}` | no |
| `twilio.get_memory_operation` | `GET https://memory.twilio.com/v1/ControlPlane/Operations/{operation_id}` | no |

## Scope options

Twilio API keys are not scoped — the auth token grants full account access. Connector-local scope groupings for the operator UI:

| Scope | Default | Covers |
|---|---|---|
| `twilio_send` | no | Send SMS, MMS, and WhatsApp messages on your behalf (11 capabilities) |
| `twilio_read` | yes | Read messages, calls, numbers, and account configuration (621 capabilities) |
| `twilio_call` | no | Place and control voice calls and conferences on your behalf (56 capabilities) |
| `twilio_verify` | no | Send and check verification codes and factors (12 capabilities) |
| `twilio_numbers` | no | Buy, configure, and release phone numbers (billed to your account) (40 capabilities) |
| `twilio_manage` | no | Create, change, and delete account resources and settings (497 capabilities) |

## Verify method

**Probe:** `twilio.get_account` (`GET https://api.twilio.com/2010-04-01/Accounts/{account_sid}.json`) with no params, run once through `probe_verify`. No other capability is tried.

**Credentials exercised:** the stored `account_sid` AND `auth_token` via HTTP Basic Auth (SID as username, token as password — NOT a Bearer scheme). The path also embeds the `account_sid`, so a typoed SID surfaces here even before auth runs.

**Status mapping:**
- 200 → `verified=true` (cache `friendly_name` and `status` — useful for "trial" vs "active" diagnostics).
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (subaccount suspended).
- 404 → `NOT_FOUND`; at connect time this usually means a typoed `account_sid`.
- 429 → `RATE_LIMITED` (transient; Twilio enforces per-account concurrency and per-second caps).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** the SID comes from the stored credential. API-key credentials use the same Basic Auth shape with the API key SID and secret.

## Provider notes

- **Two auth modes.** `account_sid` + `auth_token` is full-account; `api_key_sid` + `api_key_secret` (still scoped to that account_sid) is rotatable. Adapter prefers the API-key pair when both are present.
- **WhatsApp uses the same Messages endpoint** with `To`/`From` prefixed `whatsapp:+E164`. The sender number must be a Twilio-onboarded WhatsApp sender; sandbox numbers also work for dev. Business-initiated WhatsApp messages need an approved template, sent with `send_content_message`.
- **Form-encoded only.** Twilio rejects JSON bodies on `Messages.json`.
- **Repeated form fields.** `MediaUrl`, `StatusCallbackEvent` and other array params are sent as repeated form fields.
- **Lookups v2 fields.** `lookup_number` `fields` is comma-joined into `Fields=` (e.g. `line_type_intelligence,caller_name`); each field is billed separately.
- **`DateSent>` / `DateSent<`** and the other `_after` / `_before` filters are URL-encoded as `%3E` / `%3C`.
- **Pricing.** SMS/MMS and WhatsApp messages are billed per-message; `max_price` caps spend per send. Buying numbers, Lookups, and Verify sends are billed too.
- **Subaccount support.** `get_account`, `list_accounts`, `create_subaccount`, and `update_account` manage subaccounts. Other core resources always use the credential `account_sid`; connect a subaccount's own credentials to act inside it.
- **Flex.** Flex capabilities need a Flex-enabled account. The Flex Insights quality management calls (`*_flex_insights_*`) also accept a Flex Insights user token in an `Authorization` header; the connector sends only Basic auth, so calls that need a user context may be refused.
- **POSTs that only read.** Searches and checks that Twilio exposes as POST (`search_knowledge_base`, `lookup_memory_profiles`, `recall_memory_profile`, `create_insights_query_results`, `validate_studio_flow`) are still marked destructive, like every non-GET call.
- **Path safety.** SIDs in paths must be letters, digits, `_` or `-`; free-text segments (Verify identities, phone numbers) are URL-escaped.

## Credential scrubbing

- `auth_token` is removed from every Accounts response.
- `binding` (TOTP seed and provisioning URI) is removed from `create_verify_factor` responses.
- `value` is removed from Serverless environment variable responses (variables often hold API secrets). The variable `key` stays, and create/update still set the value.
- `secret` is removed from `update_iam_oauth_app` responses.
- `sessionToken` / `inquiry_session_token` (short-lived embedded-form tokens) are removed from Trust Hub A2P and compliance inquiry responses and from `create_numbers_sender_id_registration`.

## Not covered

- **Credential minting:** `POST /Keys.json`, `POST /SigningKeys.json`, `POST /Tokens.json` (Network Traversal), Verify access tokens, `iam.twilio.com` key creation, OAuth app creation and `POST /v1/token`, and the `accounts.twilio.com` auth token promotion and secondary auth token endpoints. Each returns secret material the connector would have to scrub, which leaves nothing useful. (AWS and public key credentials are covered: Twilio stores the secret you send and never returns it.)
- **Embedded sessions:** the Trust Hub A2P and Numbers sender ID `EmbeddedSession` calls. Their only output is a short-lived token for a browser form.
- **Binary media:** message media and recording audio downloads, and Serverless asset/function version uploads (they go to `serverless-upload.twilio.com` as multipart files). Metadata capabilities return Twilio's media `uri`.
- **Superseded versions:** Pricing v1 voice (use v2), Lookups v1 (use v2), Content v1 lists (use the v2 lists), Routes v2 phone numbers (use v3), Knowledge v1 (use v2 knowledge bases), Studio v1 (use v2), and the Messaging v2 domain certificate fetch (same resource as the v1 capability).
- **Marketplace publisher calls:** listing data, billing usage and referral conversion need a Marketplace publisher account.
- **Retired products:** Programmable Chat and IP Messaging (end of life), Notify (deprecated), Frontline (end of life), and the `preview.twilio.com` endpoints.
- **Other auth:** the Organizations API (`preview-iam.twilio.com`) and `oauth.twilio.com` need OAuth bearer tokens, not account credentials.
