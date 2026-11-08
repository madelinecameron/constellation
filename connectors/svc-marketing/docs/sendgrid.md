# SendGrid Connector Spec

**Provider ID:** `sendgrid`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Send transactional email and manage marketing assets — fire one-off mail or template sends, list/get dynamic templates, upsert marketing contacts, list lists and verified senders, read suppression lists, and pull aggregate send stats. Static Bearer-token API key.

## Provider config

```go
"sendgrid": {
    ID:          "sendgrid",
    DisplayName: "SendGrid",
    Description: "Send transactional email and manage contacts, lists, and templates",
    Category:    CategoryCommunication,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "api_key", DocURL: "https://app.sendgrid.com/settings/api_keys"},
    },
},
```

## Auth setup (operator notes)

No platform setup. The user must:

1. Sign in to https://app.sendgrid.com, go to **Settings → API Keys**, and create a key with the scope set matching the chosen scope options below (SendGrid's keys are scope-restricted at creation time).
2. Verify at least one sender (single sender verification or domain authentication) — `send_mail` rejects unverified `from` addresses.
3. Paste the `SG.xxx` key into the Connect modal.

Sent as `Authorization: Bearer SG.xxx`.

## Capabilities

REST v3 — `https://api.sendgrid.com/v3`.

| Capability | HTTP |
|---|---|
| `sendgrid.send_mail` | `POST /mail/send` |
| `sendgrid.list_templates` | `GET /templates?generations=dynamic` |
| `sendgrid.get_template` | `GET /templates/{template_id}` |
| `sendgrid.list_contacts` | `GET /marketing/contacts` |
| `sendgrid.add_contacts` | `PUT /marketing/contacts` (async — returns `job_id`) |
| `sendgrid.list_lists` | `GET /marketing/lists` |
| `sendgrid.get_list` | `GET /marketing/lists/{list_id}` |
| `sendgrid.list_suppressions` | `GET /asm/suppressions/global` |
| `sendgrid.get_email_stats` | `GET /stats` |
| `sendgrid.list_senders` | `GET /marketing/senders` |

### Extended capabilities

Every other capability is a declarative route in `adapter.ROUTES`. Path IDs are URL-quoted and `.`/`..` are rejected. Only declared query and body params are forwarded. Most routes accept an optional `on_behalf_of` (subuser username from `sendgrid.list_subusers`), sent as the `on-behalf-of` header. List routes return the items under the listed key and pass through `_metadata` (page tokens) when SendGrid returns it. Calls answered with `204` return `{"deleted": true}` or `{<key>: true}` plus the path IDs.

| Capability | HTTP | Scope |
|---|---|---|
| `sendgrid.create_alert` | `POST /alerts` | `alerts.create` (destructive) |
| `sendgrid.list_alerts` | `GET /alerts` | `alerts.read` |
| `sendgrid.get_alert` | `GET /alerts/{alert_id}` | `alerts.read` |
| `sendgrid.update_alert` | `PATCH /alerts/{alert_id}` | `alerts.update` (destructive) |
| `sendgrid.delete_alert` | `DELETE /alerts/{alert_id}` | `alerts.delete` (destructive) |
| `sendgrid.list_api_keys` | `GET /api_keys` | `api_keys.read` |
| `sendgrid.get_api_key` | `GET /api_keys/{api_key_id}` | `api_keys.read` |
| `sendgrid.rename_api_key` | `PATCH /api_keys/{api_key_id}` | `api_keys.update` (destructive) |
| `sendgrid.update_api_key` | `PUT /api_keys/{api_key_id}` | `api_keys.update` (destructive) |
| `sendgrid.delete_api_key` | `DELETE /api_keys/{api_key_id}` | `api_keys.delete` (destructive) |
| `sendgrid.list_authenticated_domains` | `GET /whitelabel/domains` | `whitelabel.read` |
| `sendgrid.create_authenticated_domain` | `POST /whitelabel/domains` | `whitelabel.create` (destructive) |
| `sendgrid.get_authenticated_domain` | `GET /whitelabel/domains/{domain_id}` | `whitelabel.read` |
| `sendgrid.update_authenticated_domain` | `PATCH /whitelabel/domains/{domain_id}` | `whitelabel.update` (destructive) |
| `sendgrid.delete_authenticated_domain` | `DELETE /whitelabel/domains/{domain_id}` | `whitelabel.delete` (destructive) |
| `sendgrid.validate_authenticated_domain` | `POST /whitelabel/domains/{domain_id}/validate` | `whitelabel.create` (destructive) |
| `sendgrid.add_authenticated_domain_ip` | `POST /whitelabel/domains/{domain_id}/ips` | `whitelabel.create` (destructive) |
| `sendgrid.remove_authenticated_domain_ip` | `DELETE /whitelabel/domains/{domain_id}/ips/{ip}` | `whitelabel.delete` (destructive) |
| `sendgrid.get_default_authenticated_domain` | `GET /whitelabel/domains/default` | `whitelabel.read` |
| `sendgrid.associate_authenticated_domain_subuser` | `POST /whitelabel/domains/{domain_id}/subuser` | `whitelabel.create` (destructive) |
| `sendgrid.associate_authenticated_domain_subusers` | `POST /whitelabel/domains/{domain_id}/subuser:add` | `whitelabel.create` (destructive) |
| `sendgrid.disassociate_authenticated_domain_subuser` | `DELETE /whitelabel/domains/{domain_id}/subuser` | `whitelabel.delete` (destructive) |
| `sendgrid.get_subuser_authenticated_domain` | `GET /whitelabel/domains/subuser` | `whitelabel.read` |
| `sendgrid.list_subuser_authenticated_domains` | `GET /whitelabel/domains/subuser/all` | `whitelabel.read` |
| `sendgrid.disassociate_subuser_authenticated_domains` | `DELETE /whitelabel/domains/subuser` | `whitelabel.delete` (destructive) |
| `sendgrid.email_dns_records` | `POST /whitelabel/dns/email` | `whitelabel.create` (destructive) |
| `sendgrid.list_branded_links` | `GET /whitelabel/links` | `whitelabel.read` |
| `sendgrid.create_branded_link` | `POST /whitelabel/links` | `whitelabel.create` (destructive) |
| `sendgrid.get_branded_link` | `GET /whitelabel/links/{link_id}` | `whitelabel.read` |
| `sendgrid.update_branded_link` | `PATCH /whitelabel/links/{link_id}` | `whitelabel.update` (destructive) |
| `sendgrid.delete_branded_link` | `DELETE /whitelabel/links/{link_id}` | `whitelabel.delete` (destructive) |
| `sendgrid.validate_branded_link` | `POST /whitelabel/links/{link_id}/validate` | `whitelabel.create` (destructive) |
| `sendgrid.get_default_branded_link` | `GET /whitelabel/links/default` | `whitelabel.read` |
| `sendgrid.associate_branded_link_subuser` | `POST /whitelabel/links/{link_id}/subuser` | `whitelabel.create` (destructive) |
| `sendgrid.get_subuser_branded_link` | `GET /whitelabel/links/subuser` | `whitelabel.read` |
| `sendgrid.disassociate_branded_link_subuser` | `DELETE /whitelabel/links/subuser` | `whitelabel.delete` (destructive) |
| `sendgrid.list_reverse_dns` | `GET /whitelabel/ips` | `whitelabel.read` |
| `sendgrid.create_reverse_dns` | `POST /whitelabel/ips` | `whitelabel.create` (destructive) |
| `sendgrid.get_reverse_dns` | `GET /whitelabel/ips/{reverse_dns_id}` | `whitelabel.read` |
| `sendgrid.delete_reverse_dns` | `DELETE /whitelabel/ips/{reverse_dns_id}` | `whitelabel.delete` (destructive) |
| `sendgrid.validate_reverse_dns` | `POST /whitelabel/ips/{reverse_dns_id}/validate` | `whitelabel.create` (destructive) |
| `sendgrid.list_messages` | `GET /messages` | `email_activity.read` |
| `sendgrid.get_message` | `GET /messages/{msg_id}` | `email_activity.read` |
| `sendgrid.request_messages_csv` | `POST /messages/download` | `email_activity.read` (destructive) |
| `sendgrid.get_messages_csv_download` | `GET /messages/download/{download_uuid}` | `email_activity.read` |
| `sendgrid.search_email_logs` | `POST /logs` | `email_activity.read` |
| `sendgrid.get_email_log` | `GET /logs/{sg_message_id}` | `email_activity.read` |
| `sendgrid.validate_email` | `POST /validations/email` | `validations.email.create` (destructive) |
| `sendgrid.list_email_validation_jobs` | `GET /validations/email/jobs` | `validations.email.read` |
| `sendgrid.get_email_validation_job` | `GET /validations/email/jobs/{job_id}` | `validations.email.read` |
| `sendgrid.get_enforced_tls` | `GET /user/settings/enforced_tls` | `user.settings.enforced_tls.read` |
| `sendgrid.update_enforced_tls` | `PATCH /user/settings/enforced_tls` | `user.settings.enforced_tls.update` (destructive) |
| `sendgrid.list_integrations` | `GET /marketing/integrations` | `marketing.read` |
| `sendgrid.create_integration` | `POST /marketing/integrations` | `marketing.write` (destructive) |
| `sendgrid.get_integration` | `GET /marketing/integrations/{integration_id}` | `marketing.read` |
| `sendgrid.update_integration` | `PATCH /marketing/integrations/{integration_id}` | `marketing.write` (destructive) |
| `sendgrid.delete_integrations` | `DELETE /marketing/integrations` | `marketing.write` (destructive) |
| `sendgrid.list_access_activity` | `GET /access_settings/activity` | `access_settings.activity.read` |
| `sendgrid.list_allowed_ips` | `GET /access_settings/whitelist` | `access_settings.whitelist.read` |
| `sendgrid.add_allowed_ips` | `POST /access_settings/whitelist` | `access_settings.whitelist.create` (destructive) |
| `sendgrid.get_allowed_ip` | `GET /access_settings/whitelist/{rule_id}` | `access_settings.whitelist.read` |
| `sendgrid.delete_allowed_ips` | `DELETE /access_settings/whitelist` | `access_settings.whitelist.delete` (destructive) |
| `sendgrid.delete_allowed_ip` | `DELETE /access_settings/whitelist/{rule_id}` | `access_settings.whitelist.delete` (destructive) |
| `sendgrid.list_send_ips` | `GET /send_ips/ips` | `ips.read` |
| `sendgrid.add_send_ip` | `POST /send_ips/ips` | `ips.create` (destructive) |
| `sendgrid.get_send_ip` | `GET /send_ips/ips/{ip}` | `ips.read` |
| `sendgrid.update_send_ip` | `PATCH /send_ips/ips/{ip}` | `ips.update` (destructive) |
| `sendgrid.list_send_ip_subusers` | `GET /send_ips/ips/{ip}/subusers` | `ips.read` |
| `sendgrid.add_send_ip_subusers` | `POST /send_ips/ips/{ip}/subusers:batchAdd` | `ips.update` (destructive) |
| `sendgrid.remove_send_ip_subusers` | `POST /send_ips/ips/{ip}/subusers:batchDelete` | `ips.update` (destructive) |
| `sendgrid.list_send_ip_pools` | `GET /send_ips/pools` | `ips.pools.read` |
| `sendgrid.create_send_ip_pool` | `POST /send_ips/pools` | `ips.pools.create` (destructive) |
| `sendgrid.get_send_ip_pool` | `GET /send_ips/pools/{pool_id}` | `ips.pools.read` |
| `sendgrid.update_send_ip_pool` | `PUT /send_ips/pools/{pool_id}` | `ips.pools.update` (destructive) |
| `sendgrid.delete_send_ip_pool` | `DELETE /send_ips/pools/{pool_id}` | `ips.pools.delete` (destructive) |
| `sendgrid.list_send_ip_pool_ips` | `GET /send_ips/pools/{pool_id}/ips` | `ips.pools.ips.read` |
| `sendgrid.add_send_ip_pool_ips` | `POST /send_ips/pools/{pool_id}/ips:batchAdd` | `ips.pools.ips.create` (destructive) |
| `sendgrid.remove_send_ip_pool_ips` | `POST /send_ips/pools/{pool_id}/ips:batchDelete` | `ips.pools.ips.delete` (destructive) |
| `sendgrid.list_ips` | `GET /ips` | `ips.read` |
| `sendgrid.add_ips` | `POST /ips` | `ips.create` (destructive) |
| `sendgrid.get_ip` | `GET /ips/{ip_address}` | `ips.read` |
| `sendgrid.list_assigned_ips` | `GET /ips/assigned` | `ips.assigned.read` |
| `sendgrid.get_remaining_ip_count` | `GET /ips/remaining` | `ips.read` |
| `sendgrid.list_ip_pools` | `GET /ips/pools` | `ips.pools.read` |
| `sendgrid.create_ip_pool` | `POST /ips/pools` | `ips.pools.create` (destructive) |
| `sendgrid.get_ip_pool` | `GET /ips/pools/{pool_name}` | `ips.pools.read` |
| `sendgrid.rename_ip_pool` | `PUT /ips/pools/{pool_name}` | `ips.pools.update` (destructive) |
| `sendgrid.delete_ip_pool` | `DELETE /ips/pools/{pool_name}` | `ips.pools.delete` (destructive) |
| `sendgrid.add_ip_to_pool` | `POST /ips/pools/{pool_name}/ips` | `ips.pools.ips.create` (destructive) |
| `sendgrid.remove_ip_from_pool` | `DELETE /ips/pools/{pool_name}/ips/{ip}` | `ips.pools.ips.delete` (destructive) |
| `sendgrid.list_ip_warmups` | `GET /ips/warmup` | `ips.warmup.read` |
| `sendgrid.start_ip_warmup` | `POST /ips/warmup` | `ips.warmup.create` (destructive) |
| `sendgrid.get_ip_warmup` | `GET /ips/warmup/{ip_address}` | `ips.warmup.read` |
| `sendgrid.stop_ip_warmup` | `DELETE /ips/warmup/{ip_address}` | `ips.warmup.delete` (destructive) |
| `sendgrid.list_mail_settings` | `GET /mail_settings` | `mail_settings.read` |
| `sendgrid.get_address_whitelist_setting` | `GET /mail_settings/address_whitelist` | `mail_settings.address_whitelist.read` |
| `sendgrid.update_address_whitelist_setting` | `PATCH /mail_settings/address_whitelist` | `mail_settings.address_whitelist.update` (destructive) |
| `sendgrid.get_bounce_purge_setting` | `GET /mail_settings/bounce_purge` | `mail_settings.bounce_purge.read` |
| `sendgrid.update_bounce_purge_setting` | `PATCH /mail_settings/bounce_purge` | `mail_settings.bounce_purge.update` (destructive) |
| `sendgrid.get_footer_setting` | `GET /mail_settings/footer` | `mail_settings.footer.read` |
| `sendgrid.update_footer_setting` | `PATCH /mail_settings/footer` | `mail_settings.footer.update` (destructive) |
| `sendgrid.get_forward_bounce_setting` | `GET /mail_settings/forward_bounce` | `mail_settings.forward_bounce.read` |
| `sendgrid.update_forward_bounce_setting` | `PATCH /mail_settings/forward_bounce` | `mail_settings.forward_bounce.update` (destructive) |
| `sendgrid.get_forward_spam_setting` | `GET /mail_settings/forward_spam` | `mail_settings.forward_spam.read` |
| `sendgrid.update_forward_spam_setting` | `PATCH /mail_settings/forward_spam` | `mail_settings.forward_spam.update` (destructive) |
| `sendgrid.get_template_setting` | `GET /mail_settings/template` | `mail_settings.template.read` |
| `sendgrid.update_template_setting` | `PATCH /mail_settings/template` | `mail_settings.template.update` (destructive) |
| `sendgrid.create_mail_batch` | `POST /mail/batch` | `mail.batch.create` (destructive) |
| `sendgrid.get_mail_batch` | `GET /mail/batch/{batch_id}` | `mail.batch.read` |
| `sendgrid.list_scheduled_sends` | `GET /user/scheduled_sends` | `user.scheduled_sends.read` |
| `sendgrid.create_scheduled_send` | `POST /user/scheduled_sends` | `user.scheduled_sends.create` (destructive) |
| `sendgrid.get_scheduled_send` | `GET /user/scheduled_sends/{batch_id}` | `user.scheduled_sends.read` |
| `sendgrid.update_scheduled_send` | `PATCH /user/scheduled_sends/{batch_id}` | `user.scheduled_sends.update` (destructive) |
| `sendgrid.delete_scheduled_send` | `DELETE /user/scheduled_sends/{batch_id}` | `user.scheduled_sends.delete` (destructive) |
| `sendgrid.get_contact` | `GET /marketing/contacts/{contact_id}` | `contacts.read` |
| `sendgrid.get_contacts_by_ids` | `POST /marketing/contacts/batch` | `contacts.read` |
| `sendgrid.search_contacts` | `POST /marketing/contacts/search` | `contacts.read` |
| `sendgrid.search_contacts_by_emails` | `POST /marketing/contacts/search/emails` | `contacts.read` |
| `sendgrid.search_contacts_by_identifiers` | `POST /marketing/contacts/search/identifiers/{identifier_type}` | `contacts.read` |
| `sendgrid.get_contact_count` | `GET /marketing/contacts/count` | `contacts.read` |
| `sendgrid.delete_contacts` | `DELETE /marketing/contacts` | `contacts.write` (destructive) |
| `sendgrid.delete_contact_identifier` | `DELETE /marketing/contacts/{contact_id}/identifiers` | `contacts.write` (destructive) |
| `sendgrid.export_contacts` | `POST /marketing/contacts/exports` | `contacts.write` (destructive) |
| `sendgrid.list_contact_exports` | `GET /marketing/contacts/exports` | `contacts.read` |
| `sendgrid.get_contact_export` | `GET /marketing/contacts/exports/{export_id}` | `contacts.read` |
| `sendgrid.get_contact_import` | `GET /marketing/contacts/imports/{job_id}` | `contacts.read` |
| `sendgrid.list_field_definitions` | `GET /marketing/field_definitions` | `contacts.read` |
| `sendgrid.create_field_definition` | `POST /marketing/field_definitions` | `contacts.write` (destructive) |
| `sendgrid.update_field_definition` | `PATCH /marketing/field_definitions/{custom_field_id}` | `contacts.write` (destructive) |
| `sendgrid.delete_field_definition` | `DELETE /marketing/field_definitions/{custom_field_id}` | `contacts.write` (destructive) |
| `sendgrid.create_list` | `POST /marketing/lists` | `contacts.write` (destructive) |
| `sendgrid.update_list` | `PATCH /marketing/lists/{list_id}` | `contacts.write` (destructive) |
| `sendgrid.delete_list` | `DELETE /marketing/lists/{list_id}` | `contacts.write` (destructive) |
| `sendgrid.remove_list_contacts` | `DELETE /marketing/lists/{list_id}/contacts` | `contacts.write` (destructive) |
| `sendgrid.get_list_contact_count` | `GET /marketing/lists/{list_id}/contacts/count` | `contacts.read` |
| `sendgrid.list_segments` | `GET /marketing/segments/2.0` | `contacts.read` |
| `sendgrid.create_segment` | `POST /marketing/segments/2.0` | `contacts.write` (destructive) |
| `sendgrid.get_segment` | `GET /marketing/segments/2.0/{segment_id}` | `contacts.read` |
| `sendgrid.update_segment` | `PATCH /marketing/segments/2.0/{segment_id}` | `contacts.write` (destructive) |
| `sendgrid.delete_segment` | `DELETE /marketing/segments/2.0/{segment_id}` | `contacts.write` (destructive) |
| `sendgrid.refresh_segment` | `POST /marketing/segments/2.0/refresh/{segment_id}` | `contacts.write` (destructive) |
| `sendgrid.create_sender` | `POST /marketing/senders` | `senders.write` (destructive) |
| `sendgrid.get_sender` | `GET /marketing/senders/{sender_id}` | `senders.read` |
| `sendgrid.update_sender` | `PATCH /marketing/senders/{sender_id}` | `senders.write` (destructive) |
| `sendgrid.delete_sender` | `DELETE /marketing/senders/{sender_id}` | `senders.write` (destructive) |
| `sendgrid.resend_sender_verification` | `POST /marketing/senders/{sender_id}/resend_verification` | `senders.write` (destructive) |
| `sendgrid.list_verified_senders` | `GET /verified_senders` | `senders.read` |
| `sendgrid.create_verified_sender` | `POST /verified_senders` | `senders.write` (destructive) |
| `sendgrid.update_verified_sender` | `PATCH /verified_senders/{verified_sender_id}` | `senders.write` (destructive) |
| `sendgrid.delete_verified_sender` | `DELETE /verified_senders/{verified_sender_id}` | `senders.write` (destructive) |
| `sendgrid.resend_verified_sender` | `POST /verified_senders/resend/{verified_sender_id}` | `senders.write` (destructive) |
| `sendgrid.list_verified_sender_domains` | `GET /verified_senders/domains` | `senders.read` |
| `sendgrid.get_verified_sender_steps` | `GET /verified_senders/steps_completed` | `senders.read` |
| `sendgrid.verify_sender_token` | `GET /verified_senders/verify/{token}` | `senders.write` (destructive) |
| `sendgrid.list_designs` | `GET /designs` | `design_library.read` |
| `sendgrid.create_design` | `POST /designs` | `design_library.create` (destructive) |
| `sendgrid.get_design` | `GET /designs/{design_id}` | `design_library.read` |
| `sendgrid.update_design` | `PATCH /designs/{design_id}` | `design_library.update` (destructive) |
| `sendgrid.duplicate_design` | `POST /designs/{design_id}` | `design_library.create` (destructive) |
| `sendgrid.delete_design` | `DELETE /designs/{design_id}` | `design_library.delete` (destructive) |
| `sendgrid.list_prebuilt_designs` | `GET /designs/pre-builts` | `design_library.read` |
| `sendgrid.get_prebuilt_design` | `GET /designs/pre-builts/{prebuilt_design_id}` | `design_library.read` |
| `sendgrid.duplicate_prebuilt_design` | `POST /designs/pre-builts/{prebuilt_design_id}` | `design_library.create` (destructive) |
| `sendgrid.list_single_sends` | `GET /marketing/singlesends` | `marketing.read` |
| `sendgrid.create_single_send` | `POST /marketing/singlesends` | `marketing.write` (destructive) |
| `sendgrid.get_single_send` | `GET /marketing/singlesends/{single_send_id}` | `marketing.read` |
| `sendgrid.update_single_send` | `PATCH /marketing/singlesends/{single_send_id}` | `marketing.write` (destructive) |
| `sendgrid.duplicate_single_send` | `POST /marketing/singlesends/{single_send_id}` | `marketing.write` (destructive) |
| `sendgrid.delete_single_send` | `DELETE /marketing/singlesends/{single_send_id}` | `marketing.write` (destructive) |
| `sendgrid.delete_single_sends` | `DELETE /marketing/singlesends` | `marketing.write` (destructive) |
| `sendgrid.schedule_single_send` | `PUT /marketing/singlesends/{single_send_id}/schedule` | `marketing.write` (destructive) |
| `sendgrid.unschedule_single_send` | `DELETE /marketing/singlesends/{single_send_id}/schedule` | `marketing.write` (destructive) |
| `sendgrid.list_single_send_categories` | `GET /marketing/singlesends/categories` | `marketing.read` |
| `sendgrid.search_single_sends` | `POST /marketing/singlesends/search` | `marketing.read` |
| `sendgrid.send_test_marketing_email` | `POST /marketing/test/send_email` | `marketing.write` (destructive) |
| `sendgrid.list_automation_stats` | `GET /marketing/stats/automations` | `marketing.read` |
| `sendgrid.get_automation_stats` | `GET /marketing/stats/automations/{automation_id}` | `marketing.read` |
| `sendgrid.list_automation_link_stats` | `GET /marketing/stats/automations/{automation_id}/links` | `marketing.read` |
| `sendgrid.export_automation_stats` | `GET /marketing/stats/automations/export` | `marketing.read` |
| `sendgrid.list_single_send_stats` | `GET /marketing/stats/singlesends` | `marketing.read` |
| `sendgrid.get_single_send_stats` | `GET /marketing/stats/singlesends/{single_send_id}` | `marketing.read` |
| `sendgrid.list_single_send_link_stats` | `GET /marketing/stats/singlesends/{single_send_id}/links` | `marketing.read` |
| `sendgrid.export_single_send_stats` | `GET /marketing/stats/singlesends/export` | `marketing.read` |
| `sendgrid.list_browser_stats` | `GET /browsers/stats` | `browsers.stats.read` |
| `sendgrid.list_categories` | `GET /categories` | `categories.read` |
| `sendgrid.list_category_stats` | `GET /categories/stats` | `categories.stats.read` |
| `sendgrid.get_category_stat_sums` | `GET /categories/stats/sums` | `categories.stats.sums.read` |
| `sendgrid.list_client_stats` | `GET /clients/stats` | `clients.stats.read` |
| `sendgrid.list_client_type_stats` | `GET /clients/{client_type}/stats` | `clients.stats.read` |
| `sendgrid.list_device_stats` | `GET /devices/stats` | `devices.stats.read` |
| `sendgrid.list_geo_stats` | `GET /geo/stats` | `geo.stats.read` |
| `sendgrid.list_mailbox_provider_stats` | `GET /mailbox_providers/stats` | `mailbox_providers.stats.read` |
| `sendgrid.list_engagement_quality_scores` | `GET /engagementquality/scores` | `stats.read` |
| `sendgrid.list_subuser_engagement_quality_scores` | `GET /engagementquality/subusers/scores` | `stats.read` |
| `sendgrid.list_parse_stats` | `GET /user/webhooks/parse/stats` | `user.webhooks.parse.stats.read` |
| `sendgrid.list_partner_settings` | `GET /partner_settings` | `partner_settings.read` |
| `sendgrid.list_scopes` | `GET /scopes` | `scopes.read` |
| `sendgrid.erase_recipient_data` | `POST /recipients/erasejob` | `recipients.erasejob.create` (destructive) |
| `sendgrid.list_sso_integrations` | `GET /sso/integrations` | `sso.settings.read` |
| `sendgrid.create_sso_integration` | `POST /sso/integrations` | `sso.settings.create` (destructive) |
| `sendgrid.get_sso_integration` | `GET /sso/integrations/{sso_integration_id}` | `sso.settings.read` |
| `sendgrid.update_sso_integration` | `PATCH /sso/integrations/{sso_integration_id}` | `sso.settings.update` (destructive) |
| `sendgrid.delete_sso_integration` | `DELETE /sso/integrations/{sso_integration_id}` | `sso.settings.delete` (destructive) |
| `sendgrid.list_sso_integration_certificates` | `GET /sso/integrations/{sso_integration_id}/certificates` | `sso.settings.read` |
| `sendgrid.create_sso_certificate` | `POST /sso/certificates` | `sso.settings.create` (destructive) |
| `sendgrid.get_sso_certificate` | `GET /sso/certificates/{cert_id}` | `sso.settings.read` |
| `sendgrid.update_sso_certificate` | `PATCH /sso/certificates/{cert_id}` | `sso.settings.update` (destructive) |
| `sendgrid.delete_sso_certificate` | `DELETE /sso/certificates/{cert_id}` | `sso.settings.delete` (destructive) |
| `sendgrid.create_sso_teammate` | `POST /sso/teammates` | `sso.teammates.create` (destructive) |
| `sendgrid.update_sso_teammate` | `PATCH /sso/teammates/{username}` | `sso.teammates.update` (destructive) |
| `sendgrid.list_subusers` | `GET /subusers` | `subusers.read` |
| `sendgrid.create_subuser` | `POST /subusers` | `subusers.create` (destructive) |
| `sendgrid.update_subuser` | `PATCH /subusers/{subuser_name}` | `subusers.update` (destructive) |
| `sendgrid.delete_subuser` | `DELETE /subusers/{subuser_name}` | `subusers.delete` (destructive) |
| `sendgrid.update_subuser_website_access` | `PATCH /subusers/{subuser_name}/website_access` | `subusers.update` (destructive) |
| `sendgrid.get_subuser_credits` | `GET /subusers/{subuser_name}/credits` | `subusers.credits.read` |
| `sendgrid.update_subuser_credits` | `PUT /subusers/{subuser_name}/credits` | `subusers.credits.update` (destructive) |
| `sendgrid.update_subuser_remaining_credits` | `PATCH /subusers/{subuser_name}/credits/remaining` | `subusers.credits.remaining.update` (destructive) |
| `sendgrid.update_subuser_ips` | `PUT /subusers/{subuser_name}/ips` | `subusers.update` (destructive) |
| `sendgrid.get_subuser_monthly_stats` | `GET /subusers/{subuser_name}/stats/monthly` | `subusers.stats.monthly.read` |
| `sendgrid.list_subuser_reputations` | `GET /subusers/reputations` | `subusers.reputations.read` |
| `sendgrid.list_subuser_stats` | `GET /subusers/stats` | `subusers.stats.read` |
| `sendgrid.list_subusers_monthly_stats` | `GET /subusers/stats/monthly` | `subusers.stats.monthly.read` |
| `sendgrid.get_subuser_stat_sums` | `GET /subusers/stats/sums` | `subusers.stats.sums.read` |
| `sendgrid.list_unsubscribe_groups` | `GET /asm/groups` | `asm.groups.read` |
| `sendgrid.create_unsubscribe_group` | `POST /asm/groups` | `asm.groups.create` (destructive) |
| `sendgrid.get_unsubscribe_group` | `GET /asm/groups/{group_id}` | `asm.groups.read` |
| `sendgrid.update_unsubscribe_group` | `PATCH /asm/groups/{group_id}` | `asm.groups.update` (destructive) |
| `sendgrid.delete_unsubscribe_group` | `DELETE /asm/groups/{group_id}` | `asm.groups.delete` (destructive) |
| `sendgrid.list_group_suppressions` | `GET /asm/groups/{group_id}/suppressions` | `asm.groups.suppressions.read` |
| `sendgrid.add_group_suppressions` | `POST /asm/groups/{group_id}/suppressions` | `asm.groups.suppressions.create` (destructive) |
| `sendgrid.search_group_suppressions` | `POST /asm/groups/{group_id}/suppressions/search` | `asm.groups.suppressions.read` |
| `sendgrid.delete_group_suppression` | `DELETE /asm/groups/{group_id}/suppressions/{email}` | `asm.groups.suppressions.delete` (destructive) |
| `sendgrid.list_all_group_suppressions` | `GET /asm/suppressions` | `asm.groups.suppressions.read` |
| `sendgrid.get_email_group_suppressions` | `GET /asm/suppressions/{email}` | `asm.groups.suppressions.read` |
| `sendgrid.add_global_suppressions` | `POST /asm/suppressions/global` | `asm.suppressions.global.create` (destructive) |
| `sendgrid.get_global_suppression` | `GET /asm/suppressions/global/{email}` | `asm.suppressions.global.read` |
| `sendgrid.delete_global_suppression` | `DELETE /asm/suppressions/global/{email}` | `asm.suppressions.global.delete` (destructive) |
| `sendgrid.list_global_unsubscribes` | `GET /suppression/unsubscribes` | `suppression.unsubscribes.read` |
| `sendgrid.list_blocks` | `GET /suppression/blocks` | `suppression.blocks.read` |
| `sendgrid.get_block` | `GET /suppression/blocks/{email}` | `suppression.blocks.read` |
| `sendgrid.delete_blocks` | `DELETE /suppression/blocks` | `suppression.blocks.delete` (destructive) |
| `sendgrid.delete_block` | `DELETE /suppression/blocks/{email}` | `suppression.blocks.delete` (destructive) |
| `sendgrid.list_bounces` | `GET /suppression/bounces` | `suppression.bounces.read` |
| `sendgrid.get_bounce` | `GET /suppression/bounces/{email}` | `suppression.bounces.read` |
| `sendgrid.delete_bounces` | `DELETE /suppression/bounces` | `suppression.bounces.delete` (destructive) |
| `sendgrid.delete_bounce` | `DELETE /suppression/bounces/{email}` | `suppression.bounces.delete` (destructive) |
| `sendgrid.list_bounce_classifications` | `GET /suppression/bounces/classifications` | `suppression.bounces.read` |
| `sendgrid.get_bounce_classification` | `GET /suppression/bounces/classifications/{classification}` | `suppression.bounces.read` |
| `sendgrid.list_invalid_emails` | `GET /suppression/invalid_emails` | `suppression.invalid_emails.read` |
| `sendgrid.get_invalid_email` | `GET /suppression/invalid_emails/{email}` | `suppression.invalid_emails.read` |
| `sendgrid.delete_invalid_emails` | `DELETE /suppression/invalid_emails` | `suppression.invalid_emails.delete` (destructive) |
| `sendgrid.delete_invalid_email` | `DELETE /suppression/invalid_emails/{email}` | `suppression.invalid_emails.delete` (destructive) |
| `sendgrid.list_spam_reports` | `GET /suppression/spam_reports` | `suppression.spam_reports.read` |
| `sendgrid.get_spam_report` | `GET /suppression/spam_reports/{email}` | `suppression.spam_reports.read` |
| `sendgrid.delete_spam_reports` | `DELETE /suppression/spam_reports` | `suppression.spam_reports.delete` (destructive) |
| `sendgrid.delete_spam_report` | `DELETE /suppression/spam_reports/{email}` | `suppression.spam_reports.delete` (destructive) |
| `sendgrid.list_teammates` | `GET /teammates` | `teammates.read` |
| `sendgrid.invite_teammate` | `POST /teammates` | `teammates.create` (destructive) |
| `sendgrid.get_teammate` | `GET /teammates/{username}` | `teammates.read` |
| `sendgrid.update_teammate` | `PATCH /teammates/{username}` | `teammates.update` (destructive) |
| `sendgrid.delete_teammate` | `DELETE /teammates/{username}` | `teammates.delete` (destructive) |
| `sendgrid.list_teammate_subuser_access` | `GET /teammates/{username}/subuser_access` | `teammates.read` |
| `sendgrid.list_pending_teammates` | `GET /teammates/pending` | `teammates.read` |
| `sendgrid.delete_pending_teammate` | `DELETE /teammates/pending/{token}` | `teammates.delete` (destructive) |
| `sendgrid.resend_teammate_invite` | `POST /teammates/pending/{token}/resend` | `teammates.update` (destructive) |
| `sendgrid.create_template` | `POST /templates` | `templates.create` (destructive) |
| `sendgrid.duplicate_template` | `POST /templates/{template_id}` | `templates.create` (destructive) |
| `sendgrid.update_template` | `PATCH /templates/{template_id}` | `templates.update` (destructive) |
| `sendgrid.delete_template` | `DELETE /templates/{template_id}` | `templates.delete` (destructive) |
| `sendgrid.create_template_version` | `POST /templates/{template_id}/versions` | `templates.versions.create` (destructive) |
| `sendgrid.get_template_version` | `GET /templates/{template_id}/versions/{version_id}` | `templates.versions.read` |
| `sendgrid.update_template_version` | `PATCH /templates/{template_id}/versions/{version_id}` | `templates.versions.update` (destructive) |
| `sendgrid.delete_template_version` | `DELETE /templates/{template_id}/versions/{version_id}` | `templates.versions.delete` (destructive) |
| `sendgrid.activate_template_version` | `POST /templates/{template_id}/versions/{version_id}/activate` | `templates.versions.activate.create` (destructive) |
| `sendgrid.list_tracking_settings` | `GET /tracking_settings` | `tracking_settings.read` |
| `sendgrid.get_click_tracking_setting` | `GET /tracking_settings/click` | `tracking_settings.click.read` |
| `sendgrid.update_click_tracking_setting` | `PATCH /tracking_settings/click` | `tracking_settings.click.update` (destructive) |
| `sendgrid.get_google_analytics_setting` | `GET /tracking_settings/google_analytics` | `tracking_settings.google_analytics.read` |
| `sendgrid.update_google_analytics_setting` | `PATCH /tracking_settings/google_analytics` | `tracking_settings.google_analytics.update` (destructive) |
| `sendgrid.get_open_tracking_setting` | `GET /tracking_settings/open` | `tracking_settings.open.read` |
| `sendgrid.update_open_tracking_setting` | `PATCH /tracking_settings/open` | `tracking_settings.open.update` (destructive) |
| `sendgrid.get_subscription_tracking_setting` | `GET /tracking_settings/subscription` | `tracking_settings.subscription.read` |
| `sendgrid.update_subscription_tracking_setting` | `PATCH /tracking_settings/subscription` | `tracking_settings.subscription.update` (destructive) |
| `sendgrid.get_account` | `GET /user/account` | `user.account.read` |
| `sendgrid.get_credits` | `GET /user/credits` | `user.credits.read` |
| `sendgrid.get_user_email` | `GET /user/email` | `user.email.read` |
| `sendgrid.update_user_email` | `PUT /user/email` | `user.email.update` (destructive) |
| `sendgrid.get_user_profile` | `GET /user/profile` | `user.profile.read` |
| `sendgrid.update_user_profile` | `PATCH /user/profile` | `user.profile.update` (destructive) |
| `sendgrid.get_username` | `GET /user/username` | `user.username.read` |
| `sendgrid.update_username` | `PUT /user/username` | `user.username.update` (destructive) |
| `sendgrid.list_event_webhooks` | `GET /user/webhooks/event/settings/all` | `user.webhooks.event.settings.read` |
| `sendgrid.create_event_webhook` | `POST /user/webhooks/event/settings` | `user.webhooks.event.settings.create` (destructive) |
| `sendgrid.get_event_webhook` | `GET /user/webhooks/event/settings/{webhook_id}` | `user.webhooks.event.settings.read` |
| `sendgrid.update_event_webhook` | `PATCH /user/webhooks/event/settings/{webhook_id}` | `user.webhooks.event.settings.update` (destructive) |
| `sendgrid.delete_event_webhook` | `DELETE /user/webhooks/event/settings/{webhook_id}` | `user.webhooks.event.settings.delete` (destructive) |
| `sendgrid.get_signed_event_webhook` | `GET /user/webhooks/event/settings/signed/{webhook_id}` | `user.webhooks.event.settings.read` |
| `sendgrid.update_signed_event_webhook` | `PATCH /user/webhooks/event/settings/signed/{webhook_id}` | `user.webhooks.event.settings.update` (destructive) |
| `sendgrid.test_event_webhook` | `POST /user/webhooks/event/test` | `user.webhooks.event.test.create` (destructive) |
| `sendgrid.list_parse_settings` | `GET /user/webhooks/parse/settings` | `user.webhooks.parse.settings.read` |
| `sendgrid.create_parse_setting` | `POST /user/webhooks/parse/settings` | `user.webhooks.parse.settings.create` (destructive) |
| `sendgrid.get_parse_setting` | `GET /user/webhooks/parse/settings/{hostname}` | `user.webhooks.parse.settings.read` |
| `sendgrid.update_parse_setting` | `PATCH /user/webhooks/parse/settings/{hostname}` | `user.webhooks.parse.settings.update` (destructive) |
| `sendgrid.delete_parse_setting` | `DELETE /user/webhooks/parse/settings/{hostname}` | `user.webhooks.parse.settings.delete` (destructive) |
| `sendgrid.list_webhook_security_policies` | `GET /user/webhooks/security/policies` | `user.webhooks.event.settings.read` |
| `sendgrid.create_webhook_security_policy` | `POST /user/webhooks/security/policies` | `user.webhooks.event.settings.create` (destructive) |
| `sendgrid.get_webhook_security_policy` | `GET /user/webhooks/security/policies/{policy_id}` | `user.webhooks.event.settings.read` |
| `sendgrid.update_webhook_security_policy` | `PATCH /user/webhooks/security/policies/{policy_id}` | `user.webhooks.event.settings.update` (destructive) |
| `sendgrid.delete_webhook_security_policy` | `DELETE /user/webhooks/security/policies/{policy_id}` | `user.webhooks.event.settings.delete` (destructive) |

Resolver bindings: `from_email` → `sendgrid.list_senders`; `template_id` → `sendgrid.list_templates`; `list_id` → `sendgrid.list_lists`. `send_mail` requires either `template_id` or both `subject` + `content`. Optional `batch_id` (from `create_mail_batch`) and `send_at` (unix timestamp, up to 72 hours ahead) let a send be scheduled and then paused or cancelled with `update_scheduled_send`.

## Scope options

SendGrid API keys are scope-restricted at creation time. Connector-local scope groupings (matching SendGrid's scope names):

| Scope | Default | Covers |
|---|---|---|
| `mail.send` | no | `send_mail` |
| `templates.read` | yes | `list_templates`, `get_template` |
| `contacts.read` | yes | `list_contacts`, `list_lists`, `get_list` |
| `contacts.write` | no | `add_contacts` |
| `suppressions.read` | yes | `list_suppressions` |
| `stats.read` | yes | `get_email_stats` |
| `senders.read` | yes | `list_senders` |

Extended capabilities use SendGrid's own permission names (for example `suppression.bounces.read`, `whitelabel.update`, `user.webhooks.event.settings.create`); each scope is its own scope option, and read scopes default on, except `email_activity.read`, which covers the destructive `request_messages_csv` (it emails a CSV of message data to the account owner). Exceptions, which are connector-local because SendGrid does not publish a fine-grained name: `contacts.read`/`contacts.write` (Marketing contacts, lists, segments, custom fields), `senders.read`/`senders.write` (marketing senders and verified senders), `marketing.write` (Single Sends, integrations, test sends; SendGrid documents only `marketing.read` and grants writes through Marketing full access), `scopes.read` (`GET /scopes` needs no scope), `recipients.erasejob.create` (Recipients' Data Erasure has no published permission), and `stats.read` for Engagement Quality scores.

## Verify method

**Probe:** `sendgrid.list_scopes` (`GET https://api.sendgrid.com/v3/scopes`). `verify()` runs this one capability; no other capability is tried. It returns the scopes granted to the key.

**Credentials exercised:** the stored API key in `Authorization: Bearer`.

**Status mapping:**
- 200 → `verified=true` (response carries `scopes[]` — cache for the platform UI to surface "your key is missing `mail.send`" warnings before the agent hits a 403).
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (key disabled).
- 429 → `RATE_LIMITED` (transient; SendGrid returns `X-RateLimit-Reset`).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** `list_scopes` is parameterless, works as the verify hook directly, and is more useful than `/user/profile` (which requires a heavier scope). No new capability needed.

## Provider notes

- **Send is irreversible** — `send_mail` actually delivers to real recipients. Default-deny in low-trust contexts; the spec flags it explicitly.
- **`/mail/send` returns 202 + empty body.** Message ID is in the `X-Message-Id` response header; the adapter surfaces it.
- **Verified senders only.** `from_email` must be either a verified single sender or an address on a domain-authenticated domain. SendGrid rejects with `403 from address does not match a verified sender identity`.
- **Marketing Contacts upsert is async.** `PUT /marketing/contacts` returns a `job_id`; status must be polled via `GET /marketing/contacts/imports/{job_id}`. The adapter surfaces `job_id` but does not poll.
- **Query encoding.** Array query params are sent comma-separated (`ids=a,b`), as SendGrid's spec declares `style: form, explode: false`; `list_segments.ids` is the one exception and repeats the key. Booleans go out as lowercase `true`/`false`.
- **No retries on purchases.** `add_ips` and `add_send_ip` buy dedicated IPs and SendGrid has no idempotency key, so they are sent once and a 5xx is returned as an error instead of retried.
- **Global suppression endpoint returns a bare array** (not wrapped). Adapter normalises this.
- **Dynamic vs. legacy templates.** `list_templates` defaults to `generations=dynamic`; legacy Marketing Campaigns templates still exist but are deprecated. Pass `generations=legacy,dynamic` to see both.
- **Stats request needs `start_date` (YYYY-MM-DD).** `end_date` defaults to today server-side.
- **Add-contacts is an audience-growth risk.** Spec flags `add_contacts` for default-deny — uncontrolled growth burns sender reputation.


## Not covered

- **Partner account provisioning** (`/partners/accounts*`, `/partners/offerings`, partner IP provisioning): needs reseller partner credentials.
- **Legacy Marketing Campaigns** (`/campaigns`, `/contactdb/*`, `/senders`) and **Segmentation v1** (`/marketing/segments`): deprecated in favor of the new Marketing Campaigns APIs and Segmentation 2.0, which are covered.
- **`POST /api_keys`**: returns new key material, which would have to be scrubbed and so is useless, and minting keys is a privilege escalation path.
- **`PUT /user/password`**: account credential change.
- **`PUT /marketing/contacts/imports`** and **`PUT /validations/email/jobs`**: return a presigned URL for a file upload the JSON contract cannot carry.
