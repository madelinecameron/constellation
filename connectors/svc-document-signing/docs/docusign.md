# DocuSign Connector Spec

**Provider ID:** `docusign`
**Category:** `CategoryProductivity`
**Auth flow:** `FlowGenericOAuth2` — Authorization Code grant (JWT Grant supported by passing a pre-fetched access token)
**Status:** Spec draft — 2026-05-29

## Summary
Manage DocuSign eSignature envelopes end-to-end: list and inspect envelopes, create envelopes from templates (preferred) or inline documents, send drafts, void in-flight envelopes, list recipients (with optional per-recipient tab definitions), list/get templates, download signed PDFs (combined, certificate, individual document), and poll envelope status. The DocuSign account is required on every call — a single user can belong to multiple accounts and the connector cannot guess which to act against.

## Provider config

```go
"docusign": {
    ID:              "docusign",
    DisplayName:     "DocuSign",
    Description:     "Manage DocuSign envelopes, recipients, templates, and document downloads",
    Category:        CategoryProductivity,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://account.docusign.com/oauth/auth",
    TokenURL:        "https://account.docusign.com/oauth/token",
    ClientIDEnv:     "DOCUSIGN_CLIENT_ID",
    ClientSecretEnv: "DOCUSIGN_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

DocuSign separates the **OAuth identity host** (`account.docusign.com` in production, `account-d.docusign.com` in demo) from each user's **API base URI** (`https://na3.docusign.net`, `https://eu.docusign.net`, `https://demo.docusign.net`, etc.) Both must be tracked.


Platform (operator) steps:

1. Create an integration at the [DocuSign Developer Center](https://apps.docusign.com/admin/api-integrator-key) for the production tenant. For testing, mirror the integration in the [demo developer environment](https://apps-d.docusign.com).
2. Register the redirect URI `{host}/v1/integrations/docusign/connect/callback` (e.g. `https://app.constellation.io/v1/integrations/docusign/connect/callback`). Add the equivalent demo-environment URL if smoke-testing against `account-d.docusign.com`.
3. Under the integration's **Service Integration → Allowed Grant Types**, enable **Authorization Code Grant**. If using JWT Grant for system-to-system installs, also enable that and upload an RSA public key.
4. Populate `DOCUSIGN_CLIENT_ID` and `DOCUSIGN_CLIENT_SECRET` from the integration page.
5. **Submit for promotion to production.** DocuSign requires a manual review (20+ successful demo API calls + an integration questionnaire) before the integration can run against production accounts. Sandbox use needs no review.

Per-user setup:

1. Constellation sends the user to `https://account.docusign.com/oauth/auth?response_type=code&scope=signature&client_id=…&redirect_uri={host}/v1/integrations/docusign/connect/callback&state=…`.
2. After consent, Constellation exchanges the code, then calls DocuSign's userinfo endpoint (`GET https://account.docusign.com/oauth/userinfo`) to discover the user's accounts and each account's `base_uri`. **The base URI is per-user-per-account and must be persisted on the credential record** — the adapter falls back to `https://demo.docusign.net` when absent (demo/sandbox use).
3. Access tokens last 8 hours; the backend refreshes via the stored refresh token and re-injects on `INVALID_TOKEN` from the adapter.

## Capabilities

Adapter file: [`svc-document-signing/connector-docusign/adapter.py`](../../../svc-document-signing/connector-docusign/adapter.py). Schema reference: [`svc-document-signing/connector-docusign/SCHEMA.md`](../../../svc-document-signing/connector-docusign/SCHEMA.md). All paths are under `{base_uri}/restapi/v2.1/accounts/{account_id}`.

| Capability | HTTP | Params | Destructive | Notes |
|---|---|---|---|---|
| `docusign.list_envelopes` | `GET /envelopes` | `account_id`, `status`, `from_date`, `to_date`, `count`, `start_position` | no | `status` enum (`created`, `sent`, `delivered`, `signed`, `completed`, `declined`, `voided`, `any`); `count` 1–100 (default 25). |
| `docusign.get_envelope` | `GET /envelopes/{envelope_id}` | `account_id`, `envelope_id (x-enum-from: list_envelopes)` | no | Full envelope detail. |
| `docusign.create_envelope` | `POST /envelopes` | `account_id`, `status`, `template_id (x-enum-from: list_templates)`, `template_roles[]`, `documents[]`, `recipients` | yes | Template or inline path. Creates a draft, or sends immediately when `status='sent'`. |
| `docusign.send_envelope` | `PUT /envelopes/{envelope_id}` (`status: sent`) | `account_id`, `envelope_id (x-enum-from: list_envelopes)`, `confirm` | yes | Transitions a draft to sent. |
| `docusign.void_envelope` | `PUT /envelopes/{envelope_id}` (`status: voided`) | `account_id`, `envelope_id (x-enum-from: list_envelopes)`, `voided_reason`, `confirm` | yes | Recall an in-flight envelope. Irreversible; reason surfaced to signers. |
| `docusign.list_recipients` | `GET /envelopes/{envelope_id}/recipients` | `account_id`, `envelope_id (x-enum-from: list_envelopes)`, `include_tabs` | no | Optional `include_tabs` for per-recipient field definitions. |
| `docusign.list_templates` | `GET /templates` | `account_id`, `search_text`, `folder_ids`, `count`, `start_position` | no | Resolver feed for `template_id`. |
| `docusign.get_template` | `GET /templates/{template_id}` | `account_id`, `template_id (x-enum-from: list_templates)` | no | Includes document list. |
| `docusign.download_document` | `GET /envelopes/{envelope_id}/documents/{document_id}` | `account_id`, `envelope_id (x-enum-from: list_envelopes)`, `document_id` | no | `document_id` default `"combined"`. Returns base64-encoded PDF + size. |
| `docusign.get_envelope_status` | `GET /envelopes/{envelope_id}` | `account_id`, `envelope_id (x-enum-from: list_envelopes)` | no | Lightweight poll variant. |
| `docusign.update_recipients` | `PUT /envelopes/{envelope_id}/recipients` | `account_id`, `envelope_id (x-enum-from: list_envelopes)`, `signers[]`, `confirm` | yes | Add or correct recipients on an in-flight envelope. |
| `docusign.delete_recipient` | `DELETE /envelopes/{envelope_id}/recipients/{recipient_id}` | `account_id`, `envelope_id (x-enum-from: list_envelopes)`, `recipient_id (x-enum-from: list_recipients)`, `confirm` | yes | Remove a recipient who hasn't yet signed. |
| `docusign.resend_envelope` | `PUT /envelopes/{envelope_id}/recipients?resend_envelope=true` | `account_id`, `envelope_id (x-enum-from: list_envelopes)`, `confirm` | yes | Re-send the signing notification email to outstanding recipients. |
| `docusign.list_envelope_audit_events` | `GET /envelopes/{envelope_id}/audit_events` | `account_id`, `envelope_id (x-enum-from: list_envelopes)` | no | Per-envelope event log. |
| `docusign.list_documents` | `GET /envelopes/{envelope_id}/documents` | `account_id`, `envelope_id (x-enum-from: list_envelopes)` | no | Enumerate individual document IDs inside an envelope. |
| `docusign.list_folders` | `GET /folders` | `account_id` | no | List the user's envelope folders. |
| `docusign.list_folder_envelopes` | `GET /folders/{folder_id}` | `account_id`, `folder_id (x-enum-from: list_folders)` | no | List envelopes inside a specific folder. |
| `docusign.search_envelopes` | `GET /envelopes?search_text=...&email=...` | `account_id`, `search_text`, `email`, `status` | no | Broader filter set than `list_envelopes`. |
| `docusign.get_recipient_tabs` | `GET /envelopes/{envelope_id}/recipients/{recipient_id}/tabs` | `account_id`, `envelope_id (x-enum-from: list_envelopes)`, `recipient_id (x-enum-from: list_recipients)` | no | Fetch tab definitions and current values. |
| `docusign.get_signing_url` | `POST /envelopes/{envelope_id}/views/recipient` | `account_id`, `envelope_id (x-enum-from: list_envelopes)`, `recipient_id (x-enum-from: list_recipients)`, `return_url` | no | Embedded-signing URL. |

`template_id` resolver-binds to `docusign.list_templates` with `x-enum-depends-on: [account_id]`; `account_id` and `envelope_id` are operator-supplied (`envelope_id` is runtime-opaque).

### Envelopes, recipients, documents and views (extended)

Envelope sub-resources: reminders, recipients, tabs, custom fields, documents, pages, email overrides, locks, applied templates, embedded views, attachments and folder moves. Views that open an editing or sending UI (sender, correct, edit, console) are destructive: the URL is a signed-in DocuSign session that can send, correct or void envelopes. Recipient preview and shared views are not. Binary downloads (page images, signature images, attachments, comment transcripts) return base64 like `download_document`. Lock updates and releases send the lock token in the `X-DocuSign-Edit` header.

| Capability | HTTP | Params (`?` = optional) | Destructive | Notes |
|---|---|---|---|---|
| `docusign.update_envelope` | `PUT /envelopes/{envelope_id}` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `email_subject`?, `email_blurb`?, `resend_envelope`? | yes | Change the email subject or body of a draft or in-flight envelope. |
| `docusign.purge_envelope_documents` | `PUT /envelopes/{envelope_id}` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `purge_state` | yes | Queue a completed or voided envelope's documents for permanent purge. |
| `docusign.list_envelope_statuses` | `PUT /envelopes/status` | `account_id`, `envelope_ids` | no | Get the status of up to 100 specific envelopes in one call. |
| `docusign.get_envelope_notification` | `GET /envelopes/{envelope_id}/notification` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | no | Get the reminder and expiration settings for an envelope. |
| `docusign.update_envelope_notification` | `PUT /envelopes/{envelope_id}/notification` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `use_account_defaults`?, `reminder_enabled`?, `reminder_delay`?, `reminder_frequency`?, `expire_enabled`?, `expire_after`?, `expire_warn`? | yes | Change the reminder and expiration settings for an envelope. |
| `docusign.add_recipients` | `POST /envelopes/{envelope_id}/recipients` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `signers`?, `carbon_copies`?, `certified_deliveries`?, `agents`?, `editors`?, `intermediaries`?, `in_person_signers`?, `witnesses`?, `resend_envelope`? | yes | Add recipients to a draft or in-flight envelope. |
| `docusign.create_recipient_preview_view` | `POST /envelopes/{envelope_id}/views/recipient_preview` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `return_url`, `recipient_id`? | no | Create a URL that previews the envelope as a recipient would see it. |
| `docusign.create_recipient_tabs` | `POST /envelopes/{envelope_id}/recipients/{recipient_id}/tabs` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `recipient_id` (x-enum-from: list_recipients), `tabs` | yes | Add tabs (fields) for a recipient on an envelope. |
| `docusign.update_recipient_tabs` | `PUT /envelopes/{envelope_id}/recipients/{recipient_id}/tabs` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `recipient_id` (x-enum-from: list_recipients), `tabs` | yes | Update a recipient's existing tabs (fields) on an envelope. |
| `docusign.delete_recipient_tabs` | `DELETE /envelopes/{envelope_id}/recipients/{recipient_id}/tabs` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `recipient_id` (x-enum-from: list_recipients), `tabs` | yes | Delete tabs (fields) from a recipient on an envelope. |
| `docusign.get_recipient_document_visibility` | `GET /envelopes/{envelope_id}/recipients/{recipient_id}/document_visibility` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `recipient_id` (x-enum-from: list_recipients) | no | Get which envelope documents a recipient can see. |
| `docusign.update_recipient_document_visibility` | `PUT /envelopes/{envelope_id}/recipients/{recipient_id}/document_visibility` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `recipient_id` (x-enum-from: list_recipients), `document_visibility` | yes | Change which envelope documents a recipient can see. |
| `docusign.get_recipient_consumer_disclosure` | `GET /envelopes/{envelope_id}/recipients/{recipient_id}/consumer_disclosure[/{lang_code}]` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `recipient_id` (x-enum-from: list_recipients), `lang_code`? | no | Get the electronic record and signature disclosure shown to a recipient. |
| `docusign.get_recipient_signature` | `GET /envelopes/{envelope_id}/recipients/{recipient_id}/signature` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `recipient_id` (x-enum-from: list_recipients) | no | Get signature details a recipient adopted on an envelope. |
| `docusign.get_recipient_signature_image` | `GET /envelopes/{envelope_id}/recipients/{recipient_id}/signature_image` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `recipient_id` (x-enum-from: list_recipients), `include_chrome`? | no | Download a recipient's adopted signature image as base64. |
| `docusign.get_recipient_initials_image` | `GET /envelopes/{envelope_id}/recipients/{recipient_id}/initials_image` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `recipient_id` (x-enum-from: list_recipients), `include_chrome`? | no | Download a recipient's adopted initials image as base64. |
| `docusign.list_envelope_custom_fields` | `GET /envelopes/{envelope_id}/custom_fields` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | no | List the custom metadata fields on an envelope. |
| `docusign.create_envelope_custom_fields` | `POST /envelopes/{envelope_id}/custom_fields` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `text_custom_fields`?, `list_custom_fields`? | yes | Add custom metadata fields to an envelope. |
| `docusign.update_envelope_custom_fields` | `PUT /envelopes/{envelope_id}/custom_fields` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `text_custom_fields`?, `list_custom_fields`? | yes | Update custom metadata fields on an envelope. |
| `docusign.delete_envelope_custom_fields` | `DELETE /envelopes/{envelope_id}/custom_fields` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `text_custom_fields`?, `list_custom_fields`? | yes | Delete custom metadata fields from an envelope. |
| `docusign.list_document_fields` | `GET /envelopes/{envelope_id}/documents/{document_id}/fields` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents) | no | List the custom name and value fields stored on an envelope document. |
| `docusign.create_document_fields` | `POST /envelopes/{envelope_id}/documents/{document_id}/fields` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents), `document_fields` | yes | Add custom name and value fields to an envelope document. |
| `docusign.update_document_fields` | `PUT /envelopes/{envelope_id}/documents/{document_id}/fields` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents), `document_fields` | yes | Update custom name and value fields on an envelope document. |
| `docusign.delete_document_fields` | `DELETE /envelopes/{envelope_id}/documents/{document_id}/fields` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents), `document_fields` | yes | Delete custom name and value fields from an envelope document. |
| `docusign.add_envelope_documents` | `PUT /envelopes/{envelope_id}/documents` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `documents` | yes | Add or replace documents on a draft envelope. |
| `docusign.delete_envelope_documents` | `DELETE /envelopes/{envelope_id}/documents` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_ids` | yes | Remove documents from a draft envelope. |
| `docusign.update_envelope_document` | `PUT /envelopes/{envelope_id}/documents/{document_id}` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents), `document_base64`, `file_name`?, `content_type`? | yes | Replace one document's file on a draft or in-process envelope, keeping its tabs. Sends the decoded file as the raw request body. |
| `docusign.list_document_tabs` | `GET /envelopes/{envelope_id}/documents/{document_id}[/pages/{page_number}]/tabs` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents), `page_number`? | no | List the tabs (fields) placed on an envelope document or one of its pages. |
| `docusign.create_document_tabs` | `POST /envelopes/{envelope_id}/documents/{document_id}/tabs` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents), `tabs` | yes | Add tabs (fields) to an envelope document. |
| `docusign.update_document_tabs` | `PUT /envelopes/{envelope_id}/documents/{document_id}/tabs` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents), `tabs` | yes | Update tabs (fields) on an envelope document. |
| `docusign.delete_document_tabs` | `DELETE /envelopes/{envelope_id}/documents/{document_id}/tabs` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents), `tabs` | yes | Delete tabs (fields) from an envelope document. |
| `docusign.list_document_pages` | `GET /envelopes/{envelope_id}/documents/{document_id}/pages` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents), `count`?, `start_position`?, `dpi`?, `max_height`?, `max_width`? | no | List page metadata for an envelope document. |
| `docusign.get_page_image` | `GET /envelopes/{envelope_id}/documents/{document_id}/pages/{page_number}/page_image` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents), `page_number`, `dpi`?, `max_height`?, `max_width`? | no | Download one page of an envelope document as a base64 PNG. |
| `docusign.rotate_document_page` | `PUT /envelopes/{envelope_id}/documents/{document_id}/pages/{page_number}/page_image` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents), `page_number`, `rotate` | yes | Rotate one page of a draft envelope document. |
| `docusign.delete_document_page` | `DELETE /envelopes/{envelope_id}/documents/{document_id}/pages/{page_number}` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents), `page_number` | yes | Delete one page from a draft envelope document. |
| `docusign.get_envelope_html_definitions` | `GET /envelopes/{envelope_id}[/documents/{document_id}]/html_definitions` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id`? | no | Get the responsive signing HTML definitions for an envelope or document. |
| `docusign.get_envelope_email_settings` | `GET /envelopes/{envelope_id}/email_settings` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | no | Get the reply-to and BCC email overrides for an envelope. |
| `docusign.create_envelope_email_settings` | `POST /envelopes/{envelope_id}/email_settings` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `reply_email_address_override`?, `reply_email_name_override`?, `bcc_email_addresses`? | yes | Set reply-to and BCC email overrides on an envelope. |
| `docusign.update_envelope_email_settings` | `PUT /envelopes/{envelope_id}/email_settings` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `reply_email_address_override`?, `reply_email_name_override`?, `bcc_email_addresses`? | yes | Change reply-to and BCC email overrides on an envelope. |
| `docusign.delete_envelope_email_settings` | `DELETE /envelopes/{envelope_id}/email_settings` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | yes | Remove reply-to and BCC email overrides from an envelope. |
| `docusign.get_envelope_form_data` | `GET /envelopes/{envelope_id}/form_data` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | no | Get the values recipients entered into an envelope's fields. |
| `docusign.get_envelope_lock` | `GET /envelopes/{envelope_id}/lock` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | no | Get the edit lock on an envelope, if any. |
| `docusign.create_envelope_lock` | `POST /envelopes/{envelope_id}/lock` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `lock_duration_in_seconds`?, `locked_by_app`? | yes | Lock an envelope so only this caller can edit it. |
| `docusign.update_envelope_lock` | `PUT /envelopes/{envelope_id}/lock` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `lock_token`, `lock_duration_in_seconds`?, `locked_by_app`? | yes | Extend or change the edit lock on an envelope. |
| `docusign.delete_envelope_lock` | `DELETE /envelopes/{envelope_id}/lock` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `lock_token` | yes | Release the edit lock on an envelope. |
| `docusign.list_envelope_templates` | `GET /envelopes/{envelope_id}[/documents/{document_id}]/templates` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id`?, `include`? | no | List templates applied to, or matching, an envelope or one of its documents. |
| `docusign.apply_envelope_templates` | `POST /envelopes/{envelope_id}[/documents/{document_id}]/templates` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id`?, `document_templates`, `preserve_template_recipient`? | yes | Apply server templates to a draft envelope or one of its documents. |
| `docusign.remove_document_template` | `DELETE /envelopes/{envelope_id}/documents/{document_id}/templates/{template_id}` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents), `template_id` (x-enum-from: list_templates) | yes | Remove an applied template from an envelope document. |
| `docusign.create_sender_view` | `POST /envelopes/{envelope_id}/views/sender` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `return_url` | yes | Create a URL that opens a draft envelope in the DocuSign sending screen. |
| `docusign.create_correct_view` | `POST /envelopes/{envelope_id}/views/correct` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `return_url` | yes | Create a URL that opens an in-flight envelope in the correction screen. |
| `docusign.revoke_correct_view` | `DELETE /envelopes/{envelope_id}/views/correct` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | yes | Revoke an open correction view URL for an envelope. |
| `docusign.create_edit_view` | `POST /envelopes/{envelope_id}/views/edit` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `return_url` | yes | Create a URL that opens a draft envelope in the DocuSign editor. |
| `docusign.create_shared_view` | `POST /envelopes/{envelope_id}/views/shared` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `return_url`, `recipient_id`, `user_name`?, `email`? | no | Create a URL for a shared-access user to view an envelope as a recipient. |
| `docusign.create_console_view` | `POST /views/console` | `account_id`, `return_url`, `envelope_id`? (x-enum-from: list_envelopes) | yes | Create a URL that opens the DocuSign web console, optionally at an envelope. |
| `docusign.download_comments_transcript` | `GET /envelopes/{envelope_id}/comments/transcript` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | no | Download the envelope's comment history as a base64 PDF. |
| `docusign.list_envelope_attachments` | `GET /envelopes/{envelope_id}/attachments` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | no | List the sender attachments on an envelope. |
| `docusign.get_envelope_attachment` | `GET /envelopes/{envelope_id}/attachments/{attachment_id}` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `attachment_id` (x-enum-from: list_envelope_attachments) | no | Download one envelope attachment as base64. |
| `docusign.add_envelope_attachments` | `PUT /envelopes/{envelope_id}/attachments` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `attachments` | yes | Add or replace sender attachments on an envelope. |
| `docusign.delete_envelope_attachments` | `DELETE /envelopes/{envelope_id}/attachments` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `attachment_ids` | yes | Delete sender attachments from an envelope. |
| `docusign.move_envelopes` | `PUT /folders/{to_folder_id}` | `account_id`, `to_folder_id` (x-enum-from: list_folders), `envelope_ids`, `from_folder_id`? | yes | Move envelopes to a folder. Moving drafts to recyclebin deletes them. |
| `docusign.list_search_folder_envelopes` | `GET /search_folders/{search_folder_id}` | `account_id`, `search_folder_id`, `from_date`?, `to_date`?, `include_recipients`?, `order`?, `order_by`?, `count`?, `start_position`? | no | List envelopes in a built-in view such as drafts. Deprecated by DocuSign, prefer list_envelopes. |

### Templates (extended)

Template authoring: create and update templates, share with groups, manage recipient roles, tabs, documents, pages, custom fields, locks and favorites. DocuSign v2.1 has no endpoint to delete a template outright.

| Capability | HTTP | Params (`?` = optional) | Destructive | Notes |
|---|---|---|---|---|
| `docusign.create_template` | `POST /templates` | `account_id`, `name`, `description`?, `email_subject`?, `email_blurb`?, `documents`?, `recipients`?, `shared`?, `folder_id`? | yes | Create a reusable template from documents and recipient roles. |
| `docusign.update_template` | `PUT /templates/{template_id}` | `account_id`, `template_id` (x-enum-from: list_templates), `name`?, `description`?, `email_subject`?, `email_blurb`?, `documents`?, `recipients`?, `shared`?, `folder_id`? | yes | Update a template's name, description, email, documents or roles. |
| `docusign.share_template_with_groups` | `PUT /templates/{template_id}/groups` | `account_id`, `template_id` (x-enum-from: list_templates), `group_ids` | yes | Share a template with account groups. |
| `docusign.unshare_template_from_groups` | `DELETE /templates/{template_id}/groups` | `account_id`, `template_id` (x-enum-from: list_templates), `group_ids` | yes | Stop sharing a template with account groups. |
| `docusign.get_template_notification` | `GET /templates/{template_id}/notification` | `account_id`, `template_id` (x-enum-from: list_templates) | no | Get the default reminder and expiration settings for a template. |
| `docusign.update_template_notification` | `PUT /templates/{template_id}/notification` | `account_id`, `template_id` (x-enum-from: list_templates), `use_account_defaults`?, `reminder_enabled`?, `reminder_delay`?, `reminder_frequency`?, `expire_enabled`?, `expire_after`?, `expire_warn`? | yes | Change the default reminder and expiration settings for a template. |
| `docusign.list_template_recipients` | `GET /templates/{template_id}/recipients` | `account_id`, `template_id` (x-enum-from: list_templates), `include_tabs`? | no | List the recipient roles defined on a template. |
| `docusign.add_template_recipients` | `POST /templates/{template_id}/recipients` | `account_id`, `template_id` (x-enum-from: list_templates), `signers`?, `carbon_copies`?, `certified_deliveries`?, `agents`?, `editors`?, `intermediaries`?, `in_person_signers`?, `witnesses`? | yes | Add recipient roles to a template. |
| `docusign.update_template_recipients` | `PUT /templates/{template_id}/recipients` | `account_id`, `template_id` (x-enum-from: list_templates), `signers`?, `carbon_copies`?, `certified_deliveries`?, `agents`?, `editors`?, `intermediaries`?, `in_person_signers`?, `witnesses`? | yes | Update recipient roles on a template. |
| `docusign.delete_template_recipient` | `DELETE /templates/{template_id}/recipients/{recipient_id}` | `account_id`, `template_id` (x-enum-from: list_templates), `recipient_id` (x-enum-from: list_template_recipients) | yes | Remove a recipient role from a template. |
| `docusign.get_template_recipient_tabs` | `GET /templates/{template_id}/recipients/{recipient_id}/tabs` | `account_id`, `template_id` (x-enum-from: list_templates), `recipient_id` (x-enum-from: list_template_recipients) | no | Get the tabs (fields) assigned to a template recipient role. |
| `docusign.create_template_recipient_tabs` | `POST /templates/{template_id}/recipients/{recipient_id}/tabs` | `account_id`, `template_id` (x-enum-from: list_templates), `recipient_id` (x-enum-from: list_template_recipients), `tabs` | yes | Add tabs (fields) for a template recipient role. |
| `docusign.update_template_recipient_tabs` | `PUT /templates/{template_id}/recipients/{recipient_id}/tabs` | `account_id`, `template_id` (x-enum-from: list_templates), `recipient_id` (x-enum-from: list_template_recipients), `tabs` | yes | Update tabs (fields) for a template recipient role. |
| `docusign.delete_template_recipient_tabs` | `DELETE /templates/{template_id}/recipients/{recipient_id}/tabs` | `account_id`, `template_id` (x-enum-from: list_templates), `recipient_id` (x-enum-from: list_template_recipients), `tabs` | yes | Delete tabs (fields) from a template recipient role. |
| `docusign.get_template_recipient_document_visibility` | `GET /templates/{template_id}/recipients/{recipient_id}/document_visibility` | `account_id`, `template_id` (x-enum-from: list_templates), `recipient_id` (x-enum-from: list_template_recipients) | no | Get which template documents a recipient role can see. |
| `docusign.update_template_recipient_document_visibility` | `PUT /templates/{template_id}/recipients/{recipient_id}/document_visibility` | `account_id`, `template_id` (x-enum-from: list_templates), `recipient_id` (x-enum-from: list_template_recipients), `document_visibility` | yes | Change which template documents a recipient role can see. |
| `docusign.list_template_documents` | `GET /templates/{template_id}/documents` | `account_id`, `template_id` (x-enum-from: list_templates) | no | List the documents in a template. |
| `docusign.download_template_document` | `GET /templates/{template_id}/documents/{document_id}` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id`? | no | Download a template document as a base64 PDF. |
| `docusign.add_template_documents` | `PUT /templates/{template_id}/documents` | `account_id`, `template_id` (x-enum-from: list_templates), `documents` | yes | Add or replace documents in a template. |
| `docusign.delete_template_documents` | `DELETE /templates/{template_id}/documents` | `account_id`, `template_id` (x-enum-from: list_templates), `document_ids` | yes | Remove documents from a template. |
| `docusign.update_template_document` | `PUT /templates/{template_id}/documents/{document_id}` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id` (x-enum-from: list_template_documents), `name`, `document_base64`, `file_extension`? | yes | Replace one document in a template. |
| `docusign.list_template_document_tabs` | `GET /templates/{template_id}/documents/{document_id}[/pages/{page_number}]/tabs` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id` (x-enum-from: list_template_documents), `page_number`? | no | List the tabs (fields) placed on a template document or one of its pages. |
| `docusign.list_template_document_fields` | `GET /templates/{template_id}/documents/{document_id}/fields` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id` (x-enum-from: list_template_documents) | no | List the custom name and value fields stored on a template document. |
| `docusign.list_template_document_pages` | `GET /templates/{template_id}/documents/{document_id}/pages` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id` (x-enum-from: list_template_documents), `count`?, `start_position`?, `dpi`?, `max_height`?, `max_width`? | no | List page metadata for a template document. |
| `docusign.get_template_page_image` | `GET /templates/{template_id}/documents/{document_id}/pages/{page_number}/page_image` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id` (x-enum-from: list_template_documents), `page_number`, `dpi`?, `max_height`?, `max_width`? | no | Download one page of a template document as a base64 PNG. |
| `docusign.rotate_template_page` | `PUT /templates/{template_id}/documents/{document_id}/pages/{page_number}/page_image` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id` (x-enum-from: list_template_documents), `page_number`, `rotate` | yes | Rotate one page of a template document. |
| `docusign.delete_template_page` | `DELETE /templates/{template_id}/documents/{document_id}/pages/{page_number}` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id` (x-enum-from: list_template_documents), `page_number` | yes | Delete one page from a template document. |
| `docusign.list_template_custom_fields` | `GET /templates/{template_id}/custom_fields` | `account_id`, `template_id` (x-enum-from: list_templates) | no | List the custom metadata fields on a template. |
| `docusign.create_template_custom_fields` | `POST /templates/{template_id}/custom_fields` | `account_id`, `template_id` (x-enum-from: list_templates), `text_custom_fields`?, `list_custom_fields`? | yes | Add custom metadata fields to a template. |
| `docusign.update_template_custom_fields` | `PUT /templates/{template_id}/custom_fields` | `account_id`, `template_id` (x-enum-from: list_templates), `text_custom_fields`?, `list_custom_fields`? | yes | Update custom metadata fields on a template. |
| `docusign.delete_template_custom_fields` | `DELETE /templates/{template_id}/custom_fields` | `account_id`, `template_id` (x-enum-from: list_templates), `text_custom_fields`?, `list_custom_fields`? | yes | Delete custom metadata fields from a template. |
| `docusign.get_template_lock` | `GET /templates/{template_id}/lock` | `account_id`, `template_id` (x-enum-from: list_templates) | no | Get the edit lock on a template, if any. |
| `docusign.create_template_lock` | `POST /templates/{template_id}/lock` | `account_id`, `template_id` (x-enum-from: list_templates), `lock_duration_in_seconds`?, `locked_by_app`? | yes | Lock a template so only this caller can edit it. |
| `docusign.update_template_lock` | `PUT /templates/{template_id}/lock` | `account_id`, `template_id` (x-enum-from: list_templates), `lock_token`, `lock_duration_in_seconds`?, `locked_by_app`? | yes | Extend or change the edit lock on a template. |
| `docusign.delete_template_lock` | `DELETE /templates/{template_id}/lock` | `account_id`, `template_id` (x-enum-from: list_templates), `lock_token` | yes | Release the edit lock on a template. |
| `docusign.create_template_edit_view` | `POST /templates/{template_id}/views/edit` | `account_id`, `template_id` (x-enum-from: list_templates), `return_url` | yes | Create a URL that opens a template in the DocuSign editor. |
| `docusign.create_template_recipient_preview_view` | `POST /templates/{template_id}/views/recipient_preview` | `account_id`, `template_id` (x-enum-from: list_templates), `return_url`, `recipient_id`? | no | Create a URL that previews a template as a recipient would see it. |
| `docusign.list_favorite_templates` | `GET /favorite_templates` | `account_id` | no | List the templates the user marked as favorites. |
| `docusign.add_favorite_templates` | `PUT /favorite_templates` | `account_id`, `template_ids` | yes | Mark templates as favorites for the user. |
| `docusign.remove_favorite_templates` | `DELETE /favorite_templates` | `account_id`, `template_ids` | yes | Unmark templates as favorites for the user. |

### Account, users, groups, signing groups and PowerForms

Account directory reads and group membership changes. `get_user` and `get_user_profile` drop `password`, `activationAccessCode` and `forgottenPasswordInfo` before returning. User, group, brand and settings writes are under [Workflow, administration and Connect](#workflow-administration-and-connect).

| Capability | HTTP | Params (`?` = optional) | Destructive | Notes |
|---|---|---|---|---|
| `docusign.get_account` | `GET` (account root) | `account_id`, `include_account_settings`? | no | Get account details such as name, plan and billing period. |
| `docusign.get_account_settings` | `GET /settings` | `account_id` | no | Get the account's settings as one object keyed by setting name. |
| `docusign.get_billing_plan` | `GET /billing_plan` | `account_id`, `include_successor_plans`?, `include_downgrade_information`?, `include_metadata`?, `include_tax_exempt_id`? | no | Get the account's billing plan and address. Card, bank and payment processor details are dropped. |
| `docusign.list_billing_charges` | `GET /billing_charges` | `account_id`, `include_charges`? | no | List the account's recurring and usage charges. |
| `docusign.list_billing_invoices` | `GET /billing_invoices` | `account_id`, `from_date`?, `to_date`? | no | List the account's invoices, by default for the last 365 days. |
| `docusign.list_past_due_billing_invoices` | `GET /billing_invoices_past_due` | `account_id` | no | List the account's past due invoices and balance. |
| `docusign.get_billing_invoice` | `GET /billing_invoices/{invoice_id}` | `account_id`, `invoice_id` (x-enum-from: list_billing_invoices) | no | Get one invoice with its line items. |
| `docusign.download_billing_invoice` | `GET /billing_invoices/{invoice_id}` | `account_id`, `invoice_id` (x-enum-from: list_billing_invoices) | no | Download one invoice as a base64 PDF (`Accept: application/pdf`) when its pdfAvailable flag is true. |
| `docusign.list_billing_payments` | `GET /billing_payments` | `account_id`, `from_date`?, `to_date`? | no | List payments made on the account, by default for the last 365 days. |
| `docusign.get_billing_payment` | `GET /billing_payments/{payment_id}` | `account_id`, `payment_id` (x-enum-from: list_billing_payments) | no | Get one payment made on the account. |
| `docusign.list_supported_languages` | `GET /supported_languages` | `account_id` | no | List the languages supported for recipient emails. |
| `docusign.list_unsupported_file_types` | `GET /unsupported_file_types` | `account_id` | no | List file types DocuSign will not accept as documents. |
| `docusign.get_notification_defaults` | `GET /settings/notification_defaults` | `account_id` | no | Get the account's default email notification settings. |
| `docusign.list_account_custom_fields` | `GET /custom_fields` | `account_id` | no | List the account-level envelope custom field definitions. |
| `docusign.list_permission_profiles` | `GET /permission_profiles` | `account_id` | no | List the account's user permission profiles. |
| `docusign.list_brands` | `GET /brands` | `account_id` | no | List the account's sending and signing brands. |
| `docusign.get_brand` | `GET /brands/{brand_id}` | `account_id`, `brand_id` (x-enum-from: list_brands) | no | Get one brand's colors, logos and email content. |
| `docusign.list_custom_tabs` | `GET /tab_definitions` | `account_id`, `custom_tab_only`? | no | List the account's custom tab (field) definitions. |
| `docusign.get_custom_tab` | `GET /tab_definitions/{custom_tab_id}` | `account_id`, `custom_tab_id` (x-enum-from: list_custom_tabs) | no | Get one custom tab (field) definition. |
| `docusign.list_users` | `GET /users` | `account_id`, `email`?, `email_substring`?, `user_name_substring`?, `status`?, `group_id`? (x-enum-from: list_groups), `count`?, `start_position`? | no | List users in the account, optionally filtered by email, name or status. |
| `docusign.get_user` | `GET /users/{user_id}` | `account_id`, `user_id` (x-enum-from: list_users) | no | Get one account user's details. |
| `docusign.get_user_profile` | `GET /users/{user_id}/profile` | `account_id`, `user_id` (x-enum-from: list_users) | no | Get one account user's profile. |
| `docusign.get_user_settings` | `GET /users/{user_id}/settings` | `account_id`, `user_id` (x-enum-from: list_users) | no | Get one account user's settings. |
| `docusign.list_groups` | `GET /groups` | `account_id`, `search_text`?, `group_type`?, `count`?, `start_position`? | no | List the account's user groups. |
| `docusign.list_group_users` | `GET /groups/{group_id}/users` | `account_id`, `group_id` (x-enum-from: list_groups), `count`?, `start_position`? | no | List the users in a group. |
| `docusign.add_group_users` | `PUT /groups/{group_id}/users` | `account_id`, `group_id` (x-enum-from: list_groups), `user_ids` | yes | Add account users to a group. |
| `docusign.remove_group_users` | `DELETE /groups/{group_id}/users` | `account_id`, `group_id` (x-enum-from: list_groups), `user_ids` | yes | Remove users from a group. |
| `docusign.list_signing_groups` | `GET /signing_groups` | `account_id`, `group_type`? | no | List the account's signing groups. |
| `docusign.get_signing_group` | `GET /signing_groups/{signing_group_id}` | `account_id`, `signing_group_id` (x-enum-from: list_signing_groups) | no | Get one signing group and its members. |
| `docusign.list_signing_group_users` | `GET /signing_groups/{signing_group_id}/users` | `account_id`, `signing_group_id` (x-enum-from: list_signing_groups) | no | List the members of a signing group. |
| `docusign.list_powerforms` | `GET /powerforms` | `account_id`, `search_text`?, `from_date`?, `to_date`?, `order`?, `order_by`?, `count`?, `start_position`? | no | List the account's PowerForms (self-service signing links). |
| `docusign.get_powerform` | `GET /powerforms/{powerform_id}` | `account_id`, `powerform_id` (x-enum-from: list_powerforms) | no | Get one PowerForm's settings and recipients. |
| `docusign.get_powerform_form_data` | `GET /powerforms/{powerform_id}/form_data` | `account_id`, `powerform_id` (x-enum-from: list_powerforms), `from_date`?, `to_date`? | no | Get the field values submitted through a PowerForm. |

### Bulk send

Bulk send lists and batches. `send_bulk_send_list` sends a legally binding envelope to every copy; use `test_bulk_send_list` first. DocuSign has no idempotency key for bulk sends, so a retried send can create a second batch.

| Capability | HTTP | Params (`?` = optional) | Destructive | Notes |
|---|---|---|---|---|
| `docusign.list_bulk_send_lists` | `GET /bulk_send_lists` | `account_id` | no | List the account's bulk send recipient lists. |
| `docusign.get_bulk_send_list` | `GET /bulk_send_lists/{bulk_send_list_id}` | `account_id`, `bulk_send_list_id` (x-enum-from: list_bulk_send_lists) | no | Get one bulk send list and its copies. |
| `docusign.create_bulk_send_list` | `POST /bulk_send_lists` | `account_id`, `name`, `bulk_copies` | yes | Create a bulk send list of recipients for mass sending. |
| `docusign.update_bulk_send_list` | `PUT /bulk_send_lists/{bulk_send_list_id}` | `account_id`, `bulk_send_list_id` (x-enum-from: list_bulk_send_lists), `name`, `bulk_copies` | yes | Replace the name and copies of a bulk send list. |
| `docusign.delete_bulk_send_list` | `DELETE /bulk_send_lists/{bulk_send_list_id}` | `account_id`, `bulk_send_list_id` (x-enum-from: list_bulk_send_lists) | yes | Delete a bulk send list. |
| `docusign.send_bulk_send_list` | `POST /bulk_send_lists/{bulk_send_list_id}/send` | `account_id`, `bulk_send_list_id` (x-enum-from: list_bulk_send_lists), `envelope_or_template_id`, `batch_name`? | yes | Send one envelope or template to every copy in a bulk send list. |
| `docusign.test_bulk_send_list` | `POST /bulk_send_lists/{bulk_send_list_id}/test` | `account_id`, `bulk_send_list_id` (x-enum-from: list_bulk_send_lists), `envelope_or_template_id` | no | Check that a bulk send list and envelope can be sent, without sending. |
| `docusign.list_bulk_send_batches` | `GET /bulk_send_batch` | `account_id`, `status`?, `search_text`?, `from_date`?, `to_date`?, `count`?, `start_position`? | no | List bulk send batches and their progress. |
| `docusign.get_bulk_send_batch` | `GET /bulk_send_batch/{bulk_send_batch_id}` | `account_id`, `bulk_send_batch_id` (x-enum-from: list_bulk_send_batches) | no | Get one bulk send batch's status and counts. |
| `docusign.rename_bulk_send_batch` | `PUT /bulk_send_batch/{bulk_send_batch_id}` | `account_id`, `bulk_send_batch_id` (x-enum-from: list_bulk_send_batches), `batch_name` | yes | Rename a bulk send batch. |
| `docusign.list_bulk_send_batch_envelopes` | `GET /bulk_send_batch/{bulk_send_batch_id}/envelopes` | `account_id`, `bulk_send_batch_id` (x-enum-from: list_bulk_send_batches), `status`?, `search_text`?, `count`?, `start_position`? | no | List the envelopes created by a bulk send batch. |
| `docusign.apply_bulk_send_batch_action` | `PUT /bulk_send_batch/{bulk_send_batch_id}/{action}` | `account_id`, `bulk_send_batch_id` (x-enum-from: list_bulk_send_batches), `action`, `void_reason`? | yes | Resend, correct or void every envelope in a bulk send batch. |

### Workflow, administration and Connect

Workflow scheduling, envelope sharing, user and account administration, Connect webhooks, notary and diagnostics. Write payloads with many optional fields (workflow steps, Connect configurations, account settings, custom tab definitions) are objects in DocuSign's camelCase shape. Image uploads (`upload_*_image`, `upload_brand_logo`) send the decoded `image_base64` as the raw request body; `update_brand_resource` sends the XML file as multipart form data.

Responses are scrubbed before they are returned: `create_users` drops each new user's `apiPassword`; eNote settings drop `apiKey` and `password`; Connect configurations drop `password`, `salesforceAuthcode` and the OAuth `clientSecret`; Connect HMAC key values are dropped; `get_request_log` and Connect debug logs have `Authorization`, `X-DocuSign-Authentication` and `X-DocuSign-Signature-*` header values replaced with `[redacted]`, and the values of secret JSON or XML fields in logged bodies (`password`, `apiPassword`, `clientSecret`, `apiKey`, `secret`, `secretKey`, `hmacSecret`, `hmacKey`, `key`, `salesforceAuthcode`, access and refresh tokens, and view `url`s) masked the same way. The masking is pattern based, so treat request logs as sensitive.

The notary, diagnostics and service information capabilities are not account scoped, so they take no `account_id` and an `account_id` allowlist does not limit them. Request logs cover calls made against every account the user belongs to; grant them separately from envelope access. Their HTTP column shows the full path under the user's `base_uri`.

#### Workflow, scheduled sending and delayed routing

| Capability | HTTP | Params (`?` = optional) | Destructive | Notes |
|---|---|---|---|---|
| `docusign.get_envelope_workflow` | `GET /envelopes/{envelope_id}/workflow` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | no | Get the envelope's workflow steps, schedule and status. |
| `docusign.update_envelope_workflow` | `PUT /envelopes/{envelope_id}/workflow` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `workflow_steps`?, `workflow_status`?, `current_workflow_step_id`?, `scheduled_sending`?, `resume_date`? | yes | Replace the envelope's workflow steps or scheduled sending. |
| `docusign.delete_envelope_workflow` | `DELETE /envelopes/{envelope_id}/workflow` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | yes | Delete the envelope's workflow, including schedules and pauses. |
| `docusign.get_envelope_scheduled_sending` | `GET /envelopes/{envelope_id}/workflow/scheduledSending` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | no | Get when the envelope is scheduled to be sent. |
| `docusign.update_envelope_scheduled_sending` | `PUT /envelopes/{envelope_id}/workflow/scheduledSending` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `rules`?, `resume_date`?, `status`?, `bulk_list_id`? (x-enum-from: list_bulk_send_lists) | yes | Schedule or reschedule when the envelope is sent. |
| `docusign.delete_envelope_scheduled_sending` | `DELETE /envelopes/{envelope_id}/workflow/scheduledSending` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | yes | Cancel the scheduled send for the envelope. |
| `docusign.create_envelope_workflow_step` | `POST /envelopes/{envelope_id}/workflow/steps` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `action`?, `trigger_on_item`?, `item_id`?, `status`?, `delayed_routing`?, `recipient_routing`? | yes | Add a workflow step, such as a pause, to the envelope. |
| `docusign.get_envelope_workflow_step` | `GET /envelopes/{envelope_id}/workflow/steps/{workflow_step_id}` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `workflow_step_id` (x-enum-from: get_envelope_workflow) | no | Get one workflow step on the envelope. |
| `docusign.update_envelope_workflow_step` | `PUT /envelopes/{envelope_id}/workflow/steps/{workflow_step_id}` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `workflow_step_id` (x-enum-from: get_envelope_workflow), `action`?, `trigger_on_item`?, `item_id`?, `status`?, `delayed_routing`?, `recipient_routing`? | yes | Change one workflow step on the envelope. |
| `docusign.delete_envelope_workflow_step` | `DELETE /envelopes/{envelope_id}/workflow/steps/{workflow_step_id}` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `workflow_step_id` (x-enum-from: get_envelope_workflow) | yes | Delete one workflow step from the envelope. |
| `docusign.get_envelope_delayed_routing` | `GET /envelopes/{envelope_id}/workflow/steps/{workflow_step_id}/delayedRouting` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `workflow_step_id` (x-enum-from: get_envelope_workflow) | no | Get the delayed routing rules on an envelope workflow step. |
| `docusign.update_envelope_delayed_routing` | `PUT /envelopes/{envelope_id}/workflow/steps/{workflow_step_id}/delayedRouting` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `workflow_step_id` (x-enum-from: get_envelope_workflow), `rules`?, `resume_date`?, `status`? | yes | Set how long an envelope waits before routing to the next recipients. |
| `docusign.delete_envelope_delayed_routing` | `DELETE /envelopes/{envelope_id}/workflow/steps/{workflow_step_id}/delayedRouting` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `workflow_step_id` (x-enum-from: get_envelope_workflow) | yes | Remove the delayed routing rules from an envelope workflow step. |
| `docusign.get_template_workflow` | `GET /templates/{template_id}/workflow` | `account_id`, `template_id` (x-enum-from: list_templates) | no | Get the template's workflow steps, schedule and status. |
| `docusign.update_template_workflow` | `PUT /templates/{template_id}/workflow` | `account_id`, `template_id` (x-enum-from: list_templates), `workflow_steps`?, `workflow_status`?, `current_workflow_step_id`?, `scheduled_sending`?, `resume_date`? | yes | Replace the template's workflow steps or scheduled sending. |
| `docusign.delete_template_workflow` | `DELETE /templates/{template_id}/workflow` | `account_id`, `template_id` (x-enum-from: list_templates) | yes | Delete the template's workflow, including schedules and pauses. |
| `docusign.get_template_scheduled_sending` | `GET /templates/{template_id}/workflow/scheduledSending` | `account_id`, `template_id` (x-enum-from: list_templates) | no | Get when the template is scheduled to be sent. |
| `docusign.update_template_scheduled_sending` | `PUT /templates/{template_id}/workflow/scheduledSending` | `account_id`, `template_id` (x-enum-from: list_templates), `rules`?, `resume_date`?, `status`?, `bulk_list_id`? (x-enum-from: list_bulk_send_lists) | yes | Schedule or reschedule when the template is sent. |
| `docusign.delete_template_scheduled_sending` | `DELETE /templates/{template_id}/workflow/scheduledSending` | `account_id`, `template_id` (x-enum-from: list_templates) | yes | Cancel the scheduled send for the template. |
| `docusign.create_template_workflow_step` | `POST /templates/{template_id}/workflow/steps` | `account_id`, `template_id` (x-enum-from: list_templates), `action`?, `trigger_on_item`?, `item_id`?, `status`?, `delayed_routing`?, `recipient_routing`? | yes | Add a workflow step, such as a pause, to the template. |
| `docusign.get_template_workflow_step` | `GET /templates/{template_id}/workflow/steps/{workflow_step_id}` | `account_id`, `template_id` (x-enum-from: list_templates), `workflow_step_id` (x-enum-from: get_template_workflow) | no | Get one workflow step on the template. |
| `docusign.update_template_workflow_step` | `PUT /templates/{template_id}/workflow/steps/{workflow_step_id}` | `account_id`, `template_id` (x-enum-from: list_templates), `workflow_step_id` (x-enum-from: get_template_workflow), `action`?, `trigger_on_item`?, `item_id`?, `status`?, `delayed_routing`?, `recipient_routing`? | yes | Change one workflow step on the template. |
| `docusign.delete_template_workflow_step` | `DELETE /templates/{template_id}/workflow/steps/{workflow_step_id}` | `account_id`, `template_id` (x-enum-from: list_templates), `workflow_step_id` (x-enum-from: get_template_workflow) | yes | Delete one workflow step from the template. |
| `docusign.get_template_delayed_routing` | `GET /templates/{template_id}/workflow/steps/{workflow_step_id}/delayedRouting` | `account_id`, `template_id` (x-enum-from: list_templates), `workflow_step_id` (x-enum-from: get_template_workflow) | no | Get the delayed routing rules on a template workflow step. |
| `docusign.update_template_delayed_routing` | `PUT /templates/{template_id}/workflow/steps/{workflow_step_id}/delayedRouting` | `account_id`, `template_id` (x-enum-from: list_templates), `workflow_step_id` (x-enum-from: get_template_workflow), `rules`?, `resume_date`?, `status`? | yes | Set how long a template waits before routing to the next recipients. |
| `docusign.delete_template_delayed_routing` | `DELETE /templates/{template_id}/workflow/steps/{workflow_step_id}/delayedRouting` | `account_id`, `template_id` (x-enum-from: list_templates), `workflow_step_id` (x-enum-from: get_template_workflow) | yes | Remove the delayed routing rules from a template workflow step. |

#### Envelope sharing, transfer rules and authoring extras

| Capability | HTTP | Params (`?` = optional) | Destructive | Notes |
|---|---|---|---|---|
| `docusign.list_envelope_shares` | `GET /envelopes/{envelope_id}/shares` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | no | List the users an envelope is shared with. |
| `docusign.get_envelope_share` | `GET /envelopes/{envelope_id}/shares/{share_id}` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `share_id` (x-enum-from: list_envelope_shares) | no | Get one envelope share and its permission. |
| `docusign.create_envelope_shares` | `POST /envelopes/{envelope_id}/shares` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `shares` | yes | Share an envelope with other account users. |
| `docusign.update_envelope_shares` | `PUT /envelopes/{envelope_id}/shares` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `shares` | yes | Change the permissions of several envelope shares. |
| `docusign.delete_envelope_shares` | `DELETE /envelopes/{envelope_id}/shares` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `shares` | yes | Stop sharing an envelope with the listed users. |
| `docusign.update_envelope_share` | `PUT /envelopes/{envelope_id}/shares/{share_id}` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `share_id` (x-enum-from: list_envelope_shares), `permission`?, `custom_message`? | yes | Change the permission or message of one envelope share. |
| `docusign.delete_envelope_share` | `DELETE /envelopes/{envelope_id}/shares/{share_id}` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `share_id` (x-enum-from: list_envelope_shares) | yes | Stop one envelope share. |
| `docusign.list_shared_envelopes` | `GET /envelopes/shared` | `account_id`, `status`?, `from_date`?, `to_date`?, `search_text`?, `order`?, `order_by`?, `include`?, `count`?, `start_position`? | no | List envelopes other users have shared with the caller. |
| `docusign.list_envelope_transfer_rules` | `GET /envelopes/transfer_rules` | `account_id`, `count`?, `start_position`? | no | List the rules that move envelopes between users. |
| `docusign.create_envelope_transfer_rule` | `POST /envelopes/transfer_rules` | `account_id`, `from_user_ids`?, `from_group_ids`?, `event_type`, `to_user_id` (x-enum-from: list_users), `to_folder_id`?, `carbon_copy_original_owner`?, `enabled`? | yes | Create a rule that transfers envelopes from users or groups. |
| `docusign.update_envelope_transfer_rule` | `PUT /envelopes/transfer_rules/{envelope_transfer_rule_id}` | `account_id`, `envelope_transfer_rule_id` (x-enum-from: list_envelope_transfer_rules), `event_type`?, `to_user_id`? (x-enum-from: list_users), `to_folder_id`?, `carbon_copy_original_owner`?, `enabled`? | yes | Change one envelope transfer rule. |
| `docusign.update_envelope_transfer_rules` | `PUT /envelopes/transfer_rules` | `account_id`, `envelope_transfer_rules` | yes | Replace several envelope transfer rules at once. |
| `docusign.delete_envelope_transfer_rule` | `DELETE /envelopes/transfer_rules/{envelope_transfer_rule_id}` | `account_id`, `envelope_transfer_rule_id` (x-enum-from: list_envelope_transfer_rules) | yes | Delete an envelope transfer rule. |
| `docusign.delete_recipients` | `DELETE /envelopes/{envelope_id}/recipients` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `signers`?, `carbon_copies`?, `certified_deliveries`?, `agents`?, `editors`?, `intermediaries`?, `in_person_signers`?, `witnesses`? | yes | Remove several recipients from a draft or in-flight envelope. |
| `docusign.update_recipients_document_visibility` | `PUT /envelopes/{envelope_id}/recipients/document_visibility` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_visibility` | yes | Change document visibility for several envelope recipients. |
| `docusign.update_envelope_attachment` | `PUT /envelopes/{envelope_id}/attachments/{attachment_id}` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `attachment_id` (x-enum-from: list_envelope_attachments), `name`?, `data`?, `attachment_type`?, `label`?, `access_control`?, `remote_url`? | yes | Replace one sender attachment on an envelope. |
| `docusign.get_envelope_docgen_form_fields` | `GET /envelopes/{envelope_id}/docGenFormFields` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | no | List the document generation form fields on a draft envelope. |
| `docusign.update_envelope_docgen_form_fields` | `PUT /envelopes/{envelope_id}/docGenFormFields` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `docgen_form_fields`, `update_docgen_formfields_only`? | yes | Fill the document generation form fields on a draft envelope. |
| `docusign.get_envelope_responsive_html_preview` | `POST /envelopes/{envelope_id}/responsive_html_preview` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `source`, `display_anchors`?, `display_anchor_prefix`?, `display_order`?, `display_page_number`?, `header_label`?, `max_screen_width`?, `remove_empty_tags`?, `show_mobile_optimized_toggle`? | no | Preview how an envelope's documents render as responsive HTML. |
| `docusign.get_document_responsive_html_preview` | `POST /envelopes/{envelope_id}/documents/{document_id}/responsive_html_preview` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `document_id` (x-enum-from: list_documents), `source`, `display_anchors`?, `display_anchor_prefix`?, `display_order`?, `display_page_number`?, `header_label`?, `max_screen_width`?, `remove_empty_tags`?, `show_mobile_optimized_toggle`? | no | Preview how one envelope document renders as responsive HTML. |
| `docusign.upload_recipient_signature_image` | `PUT /envelopes/{envelope_id}/recipients/{recipient_id}/signature_image` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `recipient_id` (x-enum-from: list_recipients), `image_base64`, `content_type`? | yes | Set the signature image for an in-person or captive recipient. |
| `docusign.upload_recipient_initials_image` | `PUT /envelopes/{envelope_id}/recipients/{recipient_id}/initials_image` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `recipient_id` (x-enum-from: list_recipients), `image_base64`, `content_type`? | yes | Set the initials image for an in-person or captive recipient. |
| `docusign.create_identity_manual_review_view` | `POST /envelopes/{envelope_id}/recipients/{recipient_id}/views/identity_manual_review` | `account_id`, `envelope_id` (x-enum-from: list_envelopes), `recipient_id` (x-enum-from: list_recipients) | yes | Create a URL to manually review a recipient's ID verification. |
| `docusign.create_template_document_tabs` | `POST /templates/{template_id}/documents/{document_id}/tabs` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id` (x-enum-from: list_template_documents), `tabs` | yes | Add tabs (fields) to a template document. |
| `docusign.update_template_document_tabs` | `PUT /templates/{template_id}/documents/{document_id}/tabs` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id` (x-enum-from: list_template_documents), `tabs` | yes | Update tabs (fields) on a template document. |
| `docusign.delete_template_document_tabs` | `DELETE /templates/{template_id}/documents/{document_id}/tabs` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id` (x-enum-from: list_template_documents), `tabs` | yes | Delete tabs (fields) from a template document. |
| `docusign.create_template_document_fields` | `POST /templates/{template_id}/documents/{document_id}/fields` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id` (x-enum-from: list_template_documents), `document_fields` | yes | Add custom name and value fields to a template document. |
| `docusign.update_template_document_fields` | `PUT /templates/{template_id}/documents/{document_id}/fields` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id` (x-enum-from: list_template_documents), `document_fields` | yes | Update custom name and value fields on a template document. |
| `docusign.delete_template_document_fields` | `DELETE /templates/{template_id}/documents/{document_id}/fields` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id` (x-enum-from: list_template_documents), `document_fields` | yes | Delete custom name and value fields from a template document. |
| `docusign.delete_template_recipients` | `DELETE /templates/{template_id}/recipients` | `account_id`, `template_id` (x-enum-from: list_templates), `signers`?, `carbon_copies`?, `certified_deliveries`?, `agents`?, `editors`?, `intermediaries`?, `in_person_signers`?, `witnesses`? | yes | Remove several recipient roles from a template. |
| `docusign.update_template_recipients_document_visibility` | `PUT /templates/{template_id}/recipients/document_visibility` | `account_id`, `template_id` (x-enum-from: list_templates), `document_visibility` | yes | Change document visibility for several template recipient roles. |
| `docusign.get_template_html_definitions` | `GET /templates/{template_id}/documents/{document_id}/html_definitions` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id`? | no | Get the responsive signing HTML definitions for a template or document. |
| `docusign.get_template_responsive_html_preview` | `POST /templates/{template_id}/responsive_html_preview` | `account_id`, `template_id` (x-enum-from: list_templates), `source`, `display_anchors`?, `display_anchor_prefix`?, `display_order`?, `display_page_number`?, `header_label`?, `max_screen_width`?, `remove_empty_tags`?, `show_mobile_optimized_toggle`? | no | Preview how a template's documents render as responsive HTML. |
| `docusign.get_template_document_responsive_html_preview` | `POST /templates/{template_id}/documents/{document_id}/responsive_html_preview` | `account_id`, `template_id` (x-enum-from: list_templates), `document_id` (x-enum-from: list_template_documents), `source`, `display_anchors`?, `display_anchor_prefix`?, `display_order`?, `display_page_number`?, `header_label`?, `max_screen_width`?, `remove_empty_tags`?, `show_mobile_optimized_toggle`? | no | Preview how one template document renders as responsive HTML. |
| `docusign.update_template_auto_match` | `PUT /templates/auto_match` | `account_id`, `templates` | yes | Turn template auto-matching on or off for uploaded documents. |

#### User, group, signature and cloud storage administration

| Capability | HTTP | Params (`?` = optional) | Destructive | Notes |
|---|---|---|---|---|
| `docusign.create_users` | `POST /users` | `account_id`, `new_users` | yes | Add new users to the account. |
| `docusign.update_users` | `PUT /users` | `account_id`, `users`, `allow_all_languages`? | yes | Change the details of several account users. |
| `docusign.update_user` | `PUT /users/{user_id}` | `account_id`, `user_id` (x-enum-from: list_users), `user_name`?, `first_name`?, `middle_name`?, `last_name`?, `suffix_name`?, `title`?, `job_title`?, `company`?, `email`?, `permission_profile_id`?, `user_settings`?, `allow_all_languages`? | yes | Change one account user's name, email or permission profile. |
| `docusign.close_users` | `DELETE /users` | `account_id`, `user_ids`, `delete`? | yes | Close user memberships, or remove them from groups or profiles. |
| `docusign.update_user_settings` | `PUT /users/{user_id}/settings` | `account_id`, `user_id` (x-enum-from: list_users), `settings`, `allow_all_languages`? | yes | Change one account user's settings. |
| `docusign.update_user_profile` | `PUT /users/{user_id}/profile` | `account_id`, `user_id` (x-enum-from: list_users), `profile` | yes | Change one account user's profile, such as title and address. |
| `docusign.get_user_profile_image` | `GET /users/{user_id}/profile/image` | `account_id`, `user_id` (x-enum-from: list_users) | no | Download a user's profile image as base64. |
| `docusign.upload_user_profile_image` | `PUT /users/{user_id}/profile/image` | `account_id`, `user_id` (x-enum-from: list_users), `image_base64`, `content_type`? | yes | Set a user's profile image. |
| `docusign.delete_user_profile_image` | `DELETE /users/{user_id}/profile/image` | `account_id`, `user_id` (x-enum-from: list_users) | yes | Remove a user's profile image. |
| `docusign.list_user_custom_settings` | `GET /users/{user_id}/custom_settings` | `account_id`, `user_id` (x-enum-from: list_users), `settings_key`? | no | List the custom name and value settings stored for a user. |
| `docusign.update_user_custom_settings` | `PUT /users/{user_id}/custom_settings` | `account_id`, `user_id` (x-enum-from: list_users), `custom_settings`, `settings_key`? | yes | Add or change custom name and value settings for a user. |
| `docusign.delete_user_custom_settings` | `DELETE /users/{user_id}/custom_settings` | `account_id`, `user_id` (x-enum-from: list_users), `names`, `settings_key`? | yes | Delete custom settings stored for a user. |
| `docusign.create_groups` | `POST /groups` | `account_id`, `groups` | yes | Create user groups. |
| `docusign.update_groups` | `PUT /groups` | `account_id`, `groups` | yes | Rename groups or change their permission profile. |
| `docusign.delete_groups` | `DELETE /groups` | `account_id`, `group_ids` | yes | Delete user groups. |
| `docusign.list_group_brands` | `GET /groups/{group_id}/brands` | `account_id`, `group_id` (x-enum-from: list_groups) | no | List the brands available to a group. |
| `docusign.add_group_brands` | `PUT /groups/{group_id}/brands` | `account_id`, `group_id` (x-enum-from: list_groups), `brand_ids` | yes | Make brands available to a group. |
| `docusign.remove_group_brands` | `DELETE /groups/{group_id}/brands` | `account_id`, `group_id` (x-enum-from: list_groups), `brand_ids` | yes | Remove brands from a group. |
| `docusign.create_signing_groups` | `POST /signing_groups` | `account_id`, `signing_groups` | yes | Create signing groups that any member can sign for. |
| `docusign.update_signing_groups` | `PUT /signing_groups` | `account_id`, `signing_groups` | yes | Change several signing groups at once. |
| `docusign.update_signing_group` | `PUT /signing_groups/{signing_group_id}` | `account_id`, `signing_group_id` (x-enum-from: list_signing_groups), `group_name`?, `group_email`?, `users`? | yes | Rename a signing group or replace its members. |
| `docusign.delete_signing_groups` | `DELETE /signing_groups` | `account_id`, `signing_group_ids` | yes | Delete several signing groups from the account by ID. |
| `docusign.add_signing_group_users` | `PUT /signing_groups/{signing_group_id}/users` | `account_id`, `signing_group_id` (x-enum-from: list_signing_groups), `users` | yes | Add members to a signing group. |
| `docusign.remove_signing_group_users` | `DELETE /signing_groups/{signing_group_id}/users` | `account_id`, `signing_group_id` (x-enum-from: list_signing_groups), `users` | yes | Remove members from a signing group. |
| `docusign.get_contact` | `GET /contacts/{contact_id}` | `account_id`, `contact_id`, `cloud_provider`? | no | Get one address book contact. |
| `docusign.create_contacts` | `POST /contacts` | `account_id`, `contacts` | yes | Add contacts to the caller's address book. |
| `docusign.update_contacts` | `PUT /contacts` | `account_id`, `contacts` | yes | Change contacts in the caller's address book. |
| `docusign.delete_contacts` | `DELETE /contacts` | `account_id`, `contact_ids` | yes | Delete several address book contacts. |
| `docusign.delete_contact` | `DELETE /contacts/{contact_id}` | `account_id`, `contact_id` | yes | Delete one address book contact. |
| `docusign.list_user_signatures` | `GET /users/{user_id}/signatures` | `account_id`, `user_id` (x-enum-from: list_users), `stamp_type`? | no | List the user's adopted signatures, initials and stamps. |
| `docusign.get_user_signature` | `GET /users/{user_id}/signatures/{signature_id}` | `account_id`, `user_id` (x-enum-from: list_users), `signature_id` (x-enum-from: list_user_signatures) | no | Get one of the user's signatures or stamps. |
| `docusign.create_user_signatures` | `POST /users/{user_id}/signatures` | `account_id`, `user_id` (x-enum-from: list_users), `signatures` | yes | Add signatures or stamps to the user's list. |
| `docusign.update_user_signatures` | `PUT /users/{user_id}/signatures` | `account_id`, `user_id` (x-enum-from: list_users), `signatures` | yes | Change several of the user's signatures or stamps. |
| `docusign.update_user_signature` | `PUT /users/{user_id}/signatures/{signature_id}` | `account_id`, `user_id` (x-enum-from: list_users), `signature_id` (x-enum-from: list_user_signatures), `signature_name`?, `signature_initials`?, `signature_font`?, `signature_type`?, `stamp_format`?, `phonetic_name`?, `close_existing_signature`? | yes | Change one of the user's signatures or stamps. |
| `docusign.delete_user_signature` | `DELETE /users/{user_id}/signatures/{signature_id}` | `account_id`, `user_id` (x-enum-from: list_users), `signature_id` (x-enum-from: list_user_signatures) | yes | Delete one of the user's signatures or stamps. |
| `docusign.get_user_signature_image` | `GET /users/{user_id}/signatures/{signature_id}/{image_type}` | `account_id`, `user_id` (x-enum-from: list_users), `signature_id` (x-enum-from: list_user_signatures), `image_type`, `include_chrome`? | no | Download the image of one of the user's signatures as base64. |
| `docusign.upload_user_signature_image` | `PUT /users/{user_id}/signatures/{signature_id}/{image_type}` | `account_id`, `user_id` (x-enum-from: list_users), `signature_id` (x-enum-from: list_user_signatures), `image_type`, `transparent_png`?, `image_base64`, `content_type`? | yes | Upload the image for one of the user's signatures. |
| `docusign.delete_user_signature_image` | `DELETE /users/{user_id}/signatures/{signature_id}/{image_type}` | `account_id`, `user_id` (x-enum-from: list_users), `signature_id` (x-enum-from: list_user_signatures), `image_type` | yes | Delete the image of one of the user's signatures. |
| `docusign.list_account_signatures` | `GET /signatures` | `account_id`, `stamp_type`?, `stamp_format`?, `stamp_name`? | no | List the account's adopted signatures, initials and stamps. |
| `docusign.get_account_signature` | `GET /signatures/{signature_id}` | `account_id`, `signature_id` (x-enum-from: list_account_signatures) | no | Get one of the account's signatures or stamps. |
| `docusign.create_account_signatures` | `POST /signatures` | `account_id`, `signatures`, `decode_only`? | yes | Add signatures or stamps to the account's list. |
| `docusign.update_account_signatures` | `PUT /signatures` | `account_id`, `signatures` | yes | Change several of the account's signatures or stamps. |
| `docusign.update_account_signature` | `PUT /signatures/{signature_id}` | `account_id`, `signature_id` (x-enum-from: list_account_signatures), `signature_name`?, `signature_initials`?, `signature_font`?, `signature_type`?, `stamp_format`?, `phonetic_name`?, `close_existing_signature`? | yes | Change one of the account's signatures or stamps. |
| `docusign.delete_account_signature` | `DELETE /signatures/{signature_id}` | `account_id`, `signature_id` (x-enum-from: list_account_signatures) | yes | Delete one of the account's signatures or stamps. |
| `docusign.get_account_signature_image` | `GET /signatures/{signature_id}/{image_type}` | `account_id`, `signature_id` (x-enum-from: list_account_signatures), `image_type`, `include_chrome`? | no | Download the image of one of the account's signatures as base64. |
| `docusign.upload_account_signature_image` | `PUT /signatures/{signature_id}/{image_type}` | `account_id`, `signature_id` (x-enum-from: list_account_signatures), `image_type`, `transparent_png`?, `image_base64`, `content_type`? | yes | Upload the image for one of the account's signatures. |
| `docusign.delete_account_signature_image` | `DELETE /signatures/{signature_id}/{image_type}` | `account_id`, `signature_id` (x-enum-from: list_account_signatures), `image_type` | yes | Delete the image of one of the account's signatures. |
| `docusign.list_user_authorizations` | `GET /users/{user_id}/authorizations` | `account_id`, `user_id` (x-enum-from: list_users), `active_only`?, `email_substring`?, `user_name_substring`?, `include_closed_users`?, `permissions`?, `count`?, `start_position`? | no | List who a user has granted shared access to as principal. |
| `docusign.list_agent_user_authorizations` | `GET /users/{user_id}/authorizations/agent` | `account_id`, `user_id` (x-enum-from: list_users), `active_only`?, `email_substring`?, `user_name_substring`?, `include_closed_users`?, `permissions`?, `count`?, `start_position`? | no | List the shared access a user has been granted as agent. |
| `docusign.get_user_authorization` | `GET /users/{user_id}/authorization/{authorization_id}` | `account_id`, `user_id` (x-enum-from: list_users), `authorization_id` (x-enum-from: list_user_authorizations) | no | Get one shared access authorization. |
| `docusign.create_user_authorization` | `POST /users/{user_id}/authorization` | `account_id`, `user_id` (x-enum-from: list_users), `agent_user_id` (x-enum-from: list_users), `permission`, `start_date`?, `end_date`? | yes | Let another user send, sign or manage envelopes for this user. |
| `docusign.create_user_authorizations` | `POST /users/{user_id}/authorizations` | `account_id`, `user_id` (x-enum-from: list_users), `authorizations` | yes | Grant several shared access authorizations for a user. |
| `docusign.update_user_authorization` | `PUT /users/{user_id}/authorization/{authorization_id}` | `account_id`, `user_id` (x-enum-from: list_users), `authorization_id` (x-enum-from: list_user_authorizations), `start_date`?, `end_date`? | yes | Change the start or end date of a shared access authorization. |
| `docusign.delete_user_authorization` | `DELETE /users/{user_id}/authorization/{authorization_id}` | `account_id`, `user_id` (x-enum-from: list_users), `authorization_id` (x-enum-from: list_user_authorizations) | yes | Revoke one shared access authorization. |
| `docusign.delete_user_authorizations` | `DELETE /users/{user_id}/authorizations` | `account_id`, `user_id` (x-enum-from: list_users), `authorization_ids` | yes | Revoke several shared access authorizations. |
| `docusign.list_cloud_storage_providers` | `GET /users/{user_id}/cloud_storage` | `account_id`, `user_id` (x-enum-from: list_users), `redirect_url`? | no | List the cloud storage services a user has connected. |
| `docusign.get_cloud_storage_provider` | `GET /users/{user_id}/cloud_storage/{service_id}` | `account_id`, `user_id` (x-enum-from: list_users), `service_id` (x-enum-from: list_cloud_storage_providers), `redirect_url`? | no | Get one cloud storage connection for a user. |
| `docusign.connect_cloud_storage_providers` | `POST /users/{user_id}/cloud_storage` | `account_id`, `user_id` (x-enum-from: list_users), `storage_providers` | yes | Start connecting cloud storage services and get their sign-in URLs. |
| `docusign.disconnect_cloud_storage_providers` | `DELETE /users/{user_id}/cloud_storage` | `account_id`, `user_id` (x-enum-from: list_users), `service_ids` | yes | Disconnect several cloud storage services from a user. |
| `docusign.disconnect_cloud_storage_provider` | `DELETE /users/{user_id}/cloud_storage/{service_id}` | `account_id`, `user_id` (x-enum-from: list_users), `service_id` (x-enum-from: list_cloud_storage_providers) | yes | Disconnect one cloud storage service from a user. |
| `docusign.list_cloud_storage_items` | `GET /users/{user_id}/cloud_storage/{service_id}/folders` | `account_id`, `user_id` (x-enum-from: list_users), `service_id` (x-enum-from: list_cloud_storage_providers), `cloud_storage_folder_path`?, `search_text`?, `order`?, `order_by`?, `count`?, `start_position`? | no | List files and folders at the top of a connected cloud storage service. |
| `docusign.get_cloud_storage_folder` | `GET /users/{user_id}/cloud_storage/{service_id}/folders/{folder_id}` | `account_id`, `user_id` (x-enum-from: list_users), `service_id` (x-enum-from: list_cloud_storage_providers), `folder_id`, `cloud_storage_folderid_plain`?, `sky_drive_skip_token`?, `cloud_storage_folder_path`?, `search_text`?, `order`?, `order_by`?, `count`?, `start_position`? | no | List the files and folders in one cloud storage folder. |

#### Account administration: brands, definitions and settings

| Capability | HTTP | Params (`?` = optional) | Destructive | Notes |
|---|---|---|---|---|
| `docusign.create_brand` | `POST /brands` | `account_id`, `brand_name`, `brand_company`?, `brand_languages`?, `default_brand_language`?, `colors`?, `links`?, `email_content`?, `landing_pages`?, `is_sending_default`?, `is_signing_default`?, `is_overriding_company_name`? | yes | Create a sending or signing brand. |
| `docusign.update_brand` | `PUT /brands/{brand_id}` | `account_id`, `brand_id` (x-enum-from: list_brands), `brand_name`?, `brand_company`?, `brand_languages`?, `default_brand_language`?, `colors`?, `links`?, `email_content`?, `landing_pages`?, `is_sending_default`?, `is_signing_default`?, `is_overriding_company_name`?, `replace_brand`? | yes | Change a brand's name, colors, links or defaults. |
| `docusign.delete_brand` | `DELETE /brands/{brand_id}` | `account_id`, `brand_id` (x-enum-from: list_brands) | yes | Delete one brand. |
| `docusign.delete_brands` | `DELETE /brands` | `account_id`, `brand_ids` | yes | Delete several brands. |
| `docusign.download_brand_file` | `GET /brands/{brand_id}/file` | `account_id`, `brand_id` (x-enum-from: list_brands) | no | Export a brand definition as an XML file in base64. |
| `docusign.get_brand_logo` | `GET /brands/{brand_id}/logos/{logo_type}` | `account_id`, `brand_id` (x-enum-from: list_brands), `logo_type` | no | Download one of a brand's logos as base64. |
| `docusign.upload_brand_logo` | `PUT /brands/{brand_id}/logos/{logo_type}` | `account_id`, `brand_id` (x-enum-from: list_brands), `logo_type`, `image_base64`, `content_type`? | yes | Upload one of a brand's logos. |
| `docusign.delete_brand_logo` | `DELETE /brands/{brand_id}/logos/{logo_type}` | `account_id`, `brand_id` (x-enum-from: list_brands), `logo_type` | yes | Delete one of a brand's logos. |
| `docusign.list_brand_resources` | `GET /brands/{brand_id}/resources` | `account_id`, `brand_id` (x-enum-from: list_brands) | no | List the resource files a brand customizes. |
| `docusign.get_brand_resource` | `GET /brands/{brand_id}/resources/{resource_content_type}` | `account_id`, `brand_id` (x-enum-from: list_brands), `resource_content_type`, `langcode`?, `return_master`? | no | Download one brand resource file as base64 XML. |
| `docusign.update_brand_resource` | `PUT /brands/{brand_id}/resources/{resource_content_type}` | `account_id`, `brand_id` (x-enum-from: list_brands), `resource_content_type`, `file_base64`, `file_name`? | yes | Replace one brand resource file with new XML. |
| `docusign.create_account_custom_field` | `POST /custom_fields` | `account_id`, `name`, `value`?, `list_items`?, `required`?, `show`?, `apply_to_templates`? | yes | Create an account-level envelope custom field. |
| `docusign.update_account_custom_field` | `PUT /custom_fields/{custom_field_id}` | `account_id`, `custom_field_id`, `name`?, `value`?, `list_items`?, `required`?, `show`?, `apply_to_templates`? | yes | Change an account-level envelope custom field. |
| `docusign.delete_account_custom_field` | `DELETE /custom_fields/{custom_field_id}` | `account_id`, `custom_field_id`, `apply_to_templates`? | yes | Delete an account-level envelope custom field. |
| `docusign.create_custom_tab` | `POST /tab_definitions` | `account_id`, `custom_tab` | yes | Create a reusable custom tab (field) definition. |
| `docusign.update_custom_tab` | `PUT /tab_definitions/{custom_tab_id}` | `account_id`, `custom_tab_id` (x-enum-from: list_custom_tabs), `custom_tab` | yes | Change a custom tab (field) definition. |
| `docusign.delete_custom_tab` | `DELETE /tab_definitions/{custom_tab_id}` | `account_id`, `custom_tab_id` (x-enum-from: list_custom_tabs) | yes | Delete a custom tab (field) definition. |
| `docusign.get_permission_profile` | `GET /permission_profiles/{permission_profile_id}` | `account_id`, `permission_profile_id` (x-enum-from: list_permission_profiles), `include`? | no | Get one permission profile and its settings. |
| `docusign.create_permission_profile` | `POST /permission_profiles` | `account_id`, `permission_profile_name`, `settings`?, `include`? | yes | Create a user permission profile. |
| `docusign.update_permission_profile` | `PUT /permission_profiles/{permission_profile_id}` | `account_id`, `permission_profile_id` (x-enum-from: list_permission_profiles), `permission_profile_name`?, `settings`?, `include`? | yes | Rename a permission profile or change its settings. |
| `docusign.delete_permission_profile` | `DELETE /permission_profiles/{permission_profile_id}` | `account_id`, `permission_profile_id` (x-enum-from: list_permission_profiles), `move_users_to`? | yes | Delete a permission profile. |
| `docusign.create_powerform` | `POST /powerforms` | `account_id`, `template_id` (x-enum-from: list_templates), `name`, `email_subject`?, `email_body`?, `signing_mode`?, `instructions`?, `sender_name`?, `sender_user_id`?, `recipients`?, `is_active`?, `max_use_enabled`?, `uses_remaining`?, `limit_use_interval_enabled`?, `limit_use_interval`?, `limit_use_interval_units`? | yes | Create a PowerForm self-service signing link from a template. |
| `docusign.update_powerform` | `PUT /powerforms/{powerform_id}` | `account_id`, `powerform_id` (x-enum-from: list_powerforms), `name`?, `email_subject`?, `email_body`?, `signing_mode`?, `instructions`?, `sender_name`?, `sender_user_id`?, `recipients`?, `is_active`?, `max_use_enabled`?, `uses_remaining`?, `limit_use_interval_enabled`?, `limit_use_interval`?, `limit_use_interval_units`? | yes | Change a PowerForm's settings or recipients. |
| `docusign.delete_powerform` | `DELETE /powerforms/{powerform_id}` | `account_id`, `powerform_id` (x-enum-from: list_powerforms) | yes | Delete one PowerForm. |
| `docusign.delete_powerforms` | `DELETE /powerforms` | `account_id`, `powerform_ids` | yes | Delete several PowerForms. |
| `docusign.list_powerform_senders` | `GET /powerforms/senders` | `account_id`, `start_position`? | no | List the users who have created PowerForms. |
| `docusign.update_account_settings` | `PUT /settings` | `account_id`, `settings` | yes | Change account settings. |
| `docusign.update_notification_defaults` | `PUT /settings/notification_defaults` | `account_id`, `notification_defaults` | yes | Change the account's default email notification settings. |
| `docusign.get_password_rules` | `GET /settings/password_rules` | `account_id` | no | Get the account's password rules. |
| `docusign.update_password_rules` | `PUT /settings/password_rules` | `account_id`, `password_rules` | yes | Change the account's password rules. |
| `docusign.get_tab_settings` | `GET /settings/tabs` | `account_id` | no | Get which tab (field) types and features the account allows. |
| `docusign.update_tab_settings` | `PUT /settings/tabs` | `account_id`, `tab_settings` | yes | Turn tab (field) types and features on or off for the account. |
| `docusign.get_watermark` | `GET /watermark` | `account_id` | no | Get the account's document watermark settings. |
| `docusign.update_watermark` | `PUT /watermark` | `account_id`, `watermark_text`?, `display_angle`?, `font`?, `font_color`?, `font_size`?, `transparency`?, `enabled`? | yes | Change the account's document watermark. |
| `docusign.get_watermark_preview` | `PUT /watermark/preview` | `account_id`, `watermark_text`?, `display_angle`?, `font`?, `font_color`?, `font_size`?, `transparency`?, `enabled`? | no | Preview a watermark as a base64 image without saving it. |
| `docusign.get_consumer_disclosure` | `GET /consumer_disclosure/{lang_code}` | `account_id`, `lang_code`? | no | Get the account's electronic record and signature disclosure. |
| `docusign.update_consumer_disclosure` | `PUT /consumer_disclosure/{lang_code}` | `account_id`, `lang_code`, `disclosure`, `include_metadata`? | yes | Change the account's electronic record and signature disclosure. |
| `docusign.list_bcc_email_archives` | `GET /settings/bcc_email_archives` | `account_id`, `count`?, `start_position`? | no | List the BCC addresses that archive copies of account emails. |
| `docusign.list_bcc_email_archive_history` | `GET /settings/bcc_email_archives/{bcc_email_archive_id}` | `account_id`, `bcc_email_archive_id` (x-enum-from: list_bcc_email_archives), `count`?, `start_position`? | no | List the change history of one BCC email archive. |
| `docusign.create_bcc_email_archive` | `POST /settings/bcc_email_archives` | `account_id`, `email` | yes | Add a BCC address that receives copies of account emails. |
| `docusign.delete_bcc_email_archive` | `DELETE /settings/bcc_email_archives/{bcc_email_archive_id}` | `account_id`, `bcc_email_archive_id` (x-enum-from: list_bcc_email_archives) | yes | Remove a BCC email archive address. |
| `docusign.get_enote_configuration` | `GET /settings/enote_configuration` | `account_id` | no | Get the account's eOriginal eNote integration settings. |
| `docusign.update_enote_configuration` | `PUT /settings/enote_configuration` | `account_id`, `organization`?, `user_name`?, `password`?, `api_key`?, `connect_configured`?, `enote_configured`? | yes | Change the account's eOriginal eNote integration settings. |
| `docusign.delete_enote_configuration` | `DELETE /settings/enote_configuration` | `account_id` | yes | Remove the account's eOriginal eNote integration. |
| `docusign.get_envelope_purge_configuration` | `GET /settings/envelope_purge_configuration` | `account_id` | no | Get the account's automatic envelope purge settings. |
| `docusign.update_envelope_purge_configuration` | `PUT /settings/envelope_purge_configuration` | `account_id`, `purge_envelopes`?, `retention_days`?, `redact_pii`?, `remove_tabs_and_envelope_attachments`? | yes | Change when completed envelopes are automatically purged. |
| `docusign.get_shared_access` | `GET /shared_access` | `account_id`, `item_type`?, `shared`?, `user_ids`?, `folder_ids`?, `search_text`?, `envelopes_not_shared_user_status`?, `count`?, `start_position`? | no | List which users share envelopes and templates with each other. |
| `docusign.update_shared_access` | `PUT /shared_access` | `account_id`, `shared_access`, `item_type`?, `user_ids`?, `preserve_existing_shared_access`? | yes | Change which users share envelopes and templates with each other. |
| `docusign.list_seal_providers` | `GET /seals` | `account_id` | no | List the electronic seal providers available to the account. |
| `docusign.list_signature_providers` | `GET /signatureProviders` | `account_id` | no | List the standards-based signature providers available to the account. |
| `docusign.list_payment_gateway_accounts` | `GET /payment_gateway_accounts` | `account_id` | no | List the payment gateways connected for payment tabs. |
| `docusign.list_identity_verifications` | `GET /identity_verification` | `account_id`, `identity_verification_workflow_status`? | no | List the identity verification workflows available to the account. |
| `docusign.delete_captive_recipients` | `DELETE /captive_recipients/{recipient_part}` | `account_id`, `recipient_part`, `captive_recipients` | yes | Delete stored signatures of embedded (captive) recipients. |

#### Connect (webhooks)

| Capability | HTTP | Params (`?` = optional) | Destructive | Notes |
|---|---|---|---|---|
| `docusign.list_connect_configurations` | `GET /connect` | `account_id` | no | List the account's Connect webhook configurations. |
| `docusign.get_connect_configuration` | `GET /connect/{connect_id}` | `account_id`, `connect_id` (x-enum-from: list_connect_configurations) | no | Get one Connect webhook configuration. |
| `docusign.create_connect_configuration` | `POST /connect` | `account_id`, `configuration` | yes | Create a Connect webhook that publishes envelope events. |
| `docusign.update_connect_configuration` | `PUT /connect` | `account_id`, `connect_id` (x-enum-from: list_connect_configurations), `configuration` | yes | Change a Connect webhook configuration. |
| `docusign.delete_connect_configuration` | `DELETE /connect/{connect_id}` | `account_id`, `connect_id` (x-enum-from: list_connect_configurations) | yes | Delete a Connect webhook configuration. |
| `docusign.list_connect_users` | `GET /connect/{connect_id}/users` | `account_id`, `connect_id` (x-enum-from: list_connect_configurations), `list_included_users`?, `email_substring`?, `user_name_substring`?, `status`?, `count`?, `start_position`? | no | List the users whose envelopes a Connect configuration publishes. |
| `docusign.list_connect_all_users` | `GET /connect/{connect_id}/all/users` | `account_id`, `connect_id` (x-enum-from: list_connect_configurations), `domain_users_only`?, `email_substring`?, `user_name_substring`?, `status`?, `count`?, `start_position`? | no | List every user who could be added to a Connect configuration. |
| `docusign.get_connect_oauth_config` | `GET /connect/oauth` | `account_id` | no | Get the OAuth settings Connect uses to call webhook listeners. |
| `docusign.create_connect_oauth_config` | `POST /connect/oauth` | `account_id`, `authorization_server_url`, `client_id`, `client_secret`?, `scope`?, `custom_parameters`? | yes | Set the OAuth settings Connect uses to call webhook listeners. |
| `docusign.update_connect_oauth_config` | `PUT /connect/oauth` | `account_id`, `authorization_server_url`?, `client_id`?, `client_secret`?, `scope`?, `custom_parameters`? | yes | Change the OAuth settings Connect uses to call webhook listeners. |
| `docusign.delete_connect_oauth_config` | `DELETE /connect/oauth` | `account_id` | yes | Remove the OAuth settings Connect uses to call webhook listeners. |
| `docusign.list_connect_secrets` | `GET /connect/secret` | `account_id` | no | List the HMAC keys that sign Connect messages, without key values. |
| `docusign.create_connect_secret` | `POST /connect/secret` | `account_id` | yes | Generate a new HMAC key for signing Connect messages. |
| `docusign.delete_connect_secret` | `DELETE /connect/secret/{key_id}` | `account_id`, `key_id` | yes | Delete an HMAC key used to sign Connect messages. |
| `docusign.list_connect_logs` | `GET /connect/logs` | `account_id`, `from_date`?, `to_date`? | no | List recent Connect delivery logs. |
| `docusign.list_connect_failures` | `GET /connect/failures` | `account_id`, `from_date`?, `to_date`? | no | List Connect deliveries that failed. |
| `docusign.get_connect_log` | `GET /connect/logs/{log_id}` | `account_id`, `log_id` (x-enum-from: list_connect_logs), `additional_info`? | no | Get one Connect delivery log. |
| `docusign.delete_connect_log` | `DELETE /connect/logs/{log_id}` | `account_id`, `log_id` (x-enum-from: list_connect_logs) | yes | Delete one Connect delivery log. |
| `docusign.delete_connect_logs` | `DELETE /connect/logs` | `account_id` | yes | Delete all Connect delivery logs. |
| `docusign.delete_connect_failure` | `DELETE /connect/failures/{failure_id}` | `account_id`, `failure_id` | yes | Delete a Connect failure log entry. |
| `docusign.retry_connect_envelope` | `PUT /connect/envelopes/{envelope_id}/retry_queue` | `account_id`, `envelope_id` (x-enum-from: list_envelopes) | yes | Retry failed Connect deliveries for one envelope. |
| `docusign.retry_connect_envelopes` | `PUT /connect/envelopes/retry_queue` | `account_id`, `envelope_ids`, `synchronous`? | yes | Retry failed Connect deliveries for several envelopes. |
| `docusign.republish_connect_envelopes` | `POST /connect/envelopes/publish/historical` | `account_id`, `envelope_ids`, `configuration` | yes | Publish past envelopes to a Connect listener again. |

#### Notary, diagnostics and service information (not account scoped)

| Capability | HTTP | Params (`?` = optional) | Destructive | Notes |
|---|---|---|---|---|
| `docusign.get_notary` | `GET /restapi/v2.1/current_user/notary` | `include_jurisdictions`? | no | Get the caller's notary settings. |
| `docusign.create_notary` | `POST /restapi/v2.1/current_user/notary` | `enabled`?, `searchable`? | yes | Register the caller as a DocuSign notary. |
| `docusign.update_notary` | `PUT /restapi/v2.1/current_user/notary` | `enabled`?, `searchable`? | yes | Change the caller's notary settings. |
| `docusign.list_notary_journals` | `GET /restapi/v2.1/current_user/notary/journals` | `search_text`?, `count`?, `start_position`? | no | List the caller's notary journal entries. |
| `docusign.list_notary_jurisdictions` | `GET /restapi/v2.1/current_user/notary/jurisdictions` |  | no | List the jurisdictions where the caller is a notary. |
| `docusign.get_notary_jurisdiction` | `GET /restapi/v2.1/current_user/notary/jurisdictions/{jurisdiction_id}` | `jurisdiction_id` (x-enum-from: list_notary_jurisdictions) | no | Get one of the caller's notary jurisdictions. |
| `docusign.create_notary_jurisdiction` | `POST /restapi/v2.1/current_user/notary/jurisdictions` | `jurisdiction_id`, `commission_id`?, `commission_expiration`?, `county`?, `registered_name`?, `seal_type`? | yes | Add a jurisdiction where the caller is a notary. |
| `docusign.update_notary_jurisdiction` | `PUT /restapi/v2.1/current_user/notary/jurisdictions/{jurisdiction_id}` | `jurisdiction_id` (x-enum-from: list_notary_jurisdictions), `commission_id`?, `commission_expiration`?, `county`?, `registered_name`?, `seal_type`? | yes | Change one of the caller's notary jurisdictions. |
| `docusign.delete_notary_jurisdiction` | `DELETE /restapi/v2.1/current_user/notary/jurisdictions/{jurisdiction_id}` | `jurisdiction_id` (x-enum-from: list_notary_jurisdictions) | yes | Remove one of the caller's notary jurisdictions. |
| `docusign.get_current_user_password_rules` | `GET /restapi/v2.1/current_user/password_rules` |  | no | Get the password rules that apply to the caller. |
| `docusign.list_request_logs` | `GET /restapi/v2.1/diagnostics/request_logs` |  | no | List the caller's recent API request log entries. |
| `docusign.get_request_log` | `GET /restapi/v2.1/diagnostics/request_logs/{request_log_id}` | `request_log_id` | no | Get one API request log as text, with auth headers and secret fields masked. |
| `docusign.delete_request_logs` | `DELETE /restapi/v2.1/diagnostics/request_logs` |  | yes | Delete all of the caller's API request logs. |
| `docusign.get_request_log_settings` | `GET /restapi/v2.1/diagnostics/settings` |  | no | Get whether API request logging is on for the caller. |
| `docusign.update_request_log_settings` | `PUT /restapi/v2.1/diagnostics/settings` | `api_request_logging`?, `api_request_log_max_entries`? | yes | Turn API request logging on or off for the caller. |
| `docusign.get_service_information` | `GET /restapi/service_information` |  | no | Get the DocuSign API versions and build served by this host. |
| `docusign.list_api_resources` | `GET /restapi/v2.1` |  | no | List the top-level resources of the eSignature REST API. |

### Not covered

These parts of the eSignature REST API v2.1 are left out on purpose:

- **Account creation, closure and provisioning** (`POST /accounts`, `DELETE /accounts/{accountId}`, `GET /accounts/provisioning`): distributor and partner only.
- **Billing writes** (`PUT /billing_plan`, plan downgrades, purchased envelopes, `POST /billing_payments`) and **card details** (`GET /billing_plan/credit_card`): they change the plan, move money or return payment card data. Billing reads (plan, charges, invoices, payments) are covered and need an account administrator.
- **Chunked uploads**: multi-part large binary transfer that the JSON contract cannot carry. Send documents inline as base64 instead.
- **Workspaces** and **TabsBlob**: retired or deprecated by DocuSign.
- **Other DocuSign APIs** (Admin, Rooms, Click, Monitor, Navigator, Maestro): separate OAuth scopes this connector does not request.
- **Identity proof resource token** (`POST .../recipients/{recipientId}/identity_proof_token`): its only output is a bearer token for the separate ID Evidence API, which the scrubbing rules forbid returning.
- **`PUT /templates`**: takes the same body as `PUT /templates/auto_match` and does the same thing, so `update_template_auto_match` covers both.

DocuSign has no idempotency keys, so retries of send-type calls can duplicate work.

## Scope options

Single OAuth scope set on the authorize URL: `signature`. (JWT Grant additionally requires `impersonation` to mint tokens on behalf of users.)

| Scope | Capabilities | Default | DocuSign OAuth scope |
|---|---|---|---|
| `signature` | every capability listed above | yes | `signature` |

When the user-facing setup helper is wired up, expose:

| OAuth scope | Required for |
|---|---|
| `signature` | every capability — read and write envelopes/templates |
| `impersonation` | only when using JWT Grant for service-account installs |

## Verify method

**Probe:** `docusign.get_current_user_password_rules` (`GET {base_uri}/restapi/v2.1/current_user/password_rules`). One request, no fallback. It needs no `account_id`, and it checks the stored `base_uri` together with the access token.

**Status mapping:** 2xx is verified. 401/403 is `INVALID_TOKEN`, 429 is `RATE_LIMITED`, anything else is `UPSTREAM_ERROR`.

## Provider notes

- **Heavy scrubbing expected.** Access tokens, refresh tokens, integration `CLIENT_SECRET`, and per-user `base_uri` all need scrub treatment. Persist tokens encrypted; never log; never include in API responses. Downloaded PDFs (`download_document`) may contain PII/PHI/contract data — apply the connector ecosystem's sensitive-payload handling to the base64 body.
- **`base_uri` is per-user-per-account, not per-tenant.** Storing a single global API host breaks any user routed to a different DocuSign data center. The userinfo call at OAuth completion is the source of truth; persist on the credential record.
- **Demo vs production.** The adapter falls back to `https://demo.docusign.net` when `base_uri` is absent. Production credentials with no `base_uri` should be treated as misconfigured, not silently routed to demo. Consider failing-closed in the platform layer.
- **`account_id` is the permissioning hinge.** A user belonging to multiple DocuSign accounts can switch between them at OAuth time; Constellation should allow the operator to pin one `account_id` per credential record (or expose all of them — open question below).
- **`create_envelope.status='sent'` is the send button.** Treat as a separate authorization-grant surface from `status='created'` even though both share the capability. Operator UI should make the distinction loud.
- **`create_envelope.template_roles` / `recipients` / `documents`** are free-form. DocuSign documents the shapes but the unions don't encode meaningfully in JSON Schema. Granting `create_envelope` is broad — anyone who can craft a recipient list can send a binding contract.
- **`download_document` returns base64-encoded PDF bytes.** Base64 is verbose (~33% size inflation) and the payload routes through the agent's context. Cap envelope size or stream via a separate file channel if/when one exists.
- **Production promotion.** New integrations require DocuSign's manual go-live review before they work against real accounts. Demo and production use different OAuth hosts (`account.docusign.com` vs `account-d.docusign.com`) — keep the env-var-driven hostname configurable if we ever need to flip a tenant for testing.
- **Webhooks (Connect).** DocuSign Connect can push envelope status updates instead of polling `get_envelope_status`. The `*_connect_*` capabilities manage Connect configurations, but Constellation does not receive the pushed events; agents still poll.
- **Token lifetime.** 8 hours for AuthCode tokens. JWT Grant tokens are 1 hour and re-minted from the platform's RSA key.
