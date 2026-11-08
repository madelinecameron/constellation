# Mailchimp Connector Spec

**Provider ID:** `mailchimp`
**Category:** `CategoryMarketing`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Covers the Mailchimp Marketing API v3: account, audiences and members, omni-channel contacts (Audiences beta), segments, email and SMS campaigns, templates, Classic Automations and Customer Journey triggers, reports, landing pages, File Manager, and e-commerce stores. API key auth; data center derived from the key's suffix.

## Provider config

```go
"mailchimp": {
    ID:          "mailchimp",
    DisplayName: "Mailchimp",
    Description: "Manage Mailchimp audiences, members, and campaigns",
    Category:    CategoryMarketing,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "api_key", HelpText: "The suffix on your key indicates your data center, e.g. -us1; keep it intact.", DocURL: "https://mailchimp.com/help/about-api-keys/"},
    },
},
```

## Auth setup (operator notes)

No platform setup. The user must:

1. Sign in to Mailchimp, go to **Account → Extras → API keys**, and create a new key.
2. Paste the full key — including the `-us17` (etc.) data-center suffix — into the Connect modal.

Auth is HTTP Basic: username `anystring`, password `<api_key>`. The data center (e.g. `us17`) is parsed from the key's suffix to build `https://{dc}.api.mailchimp.com/3.0`.

## Capabilities

Marketing API v3 — `https://{dc}.api.mailchimp.com/3.0`.

| Capability | HTTP | Required params | Scope | Destructive |
|---|---|---|---|---|
| `mailchimp.list_audiences` | `GET /lists` | none | `audiences:read` | no |
| `mailchimp.get_audience` | `GET /lists/{list_id}` | `list_id` | `audiences:read` | no |
| `mailchimp.list_members` | `GET /lists/{list_id}/members` | `list_id` | `audiences:read` | no |
| `mailchimp.get_member` | `GET /lists/{list_id}/members/{md5(email)}` | `list_id`, `email` | `audiences:read` | no |
| `mailchimp.add_or_update_member` | `PUT /lists/{list_id}/members/{md5(email)}` | `list_id`, `email` | `audiences:write` | yes |
| `mailchimp.archive_member` | `DELETE /lists/{list_id}/members/{md5(email)}` | `list_id`, `email` | `audiences:write` | yes |
| `mailchimp.list_campaigns` | `GET /campaigns` | none | `campaigns:read` | no |
| `mailchimp.get_campaign` | `GET /campaigns/{campaign_id}` | `campaign_id` | `campaigns:read` | no |
| `mailchimp.create_campaign` | `POST /campaigns` | `list_id`, `subject_line`, `from_name`, `reply_to` | `campaigns:write` | yes |
| `mailchimp.send_campaign` | `POST /campaigns/{campaign_id}/actions/send` | `campaign_id` | `campaigns:write` | yes |
| `mailchimp.schedule_campaign` | `POST /campaigns/{campaign_id}/actions/schedule` | `campaign_id`, `schedule_time` | `campaigns:write` | yes |
| `mailchimp.unschedule_campaign` | `POST /campaigns/{campaign_id}/actions/unschedule` | `campaign_id` | `campaigns:write` | yes |
| `mailchimp.delete_campaign` | `DELETE /campaigns/{campaign_id}` | `campaign_id` | `campaigns:write` | yes |
| `mailchimp.list_templates` | `GET /templates` | none | `templates:read` | no |
| `mailchimp.get_template` | `GET /templates/{template_id}` | `template_id` | `templates:read` | no |
| `mailchimp.list_segments` | `GET /lists/{list_id}/segments` | `list_id` | `segments:read` | no |
| `mailchimp.get_segment` | `GET /lists/{list_id}/segments/{segment_id}` | `list_id`, `segment_id` | `segments:read` | no |
| `mailchimp.list_segment_members` | `GET /lists/{list_id}/segments/{segment_id}/members` | `list_id`, `segment_id` | `segments:read` | no |
| `mailchimp.list_automations` | `GET /automations` | none | `automations:read` | no |
| `mailchimp.get_automation` | `GET /automations/{workflow_id}` | `workflow_id` | `automations:read` | no |
| `mailchimp.list_member_tags` | `GET /lists/{list_id}/members/{md5(email)}/tags` | `list_id`, `email` | `audiences:read` | no |
| `mailchimp.update_member_tags` | `POST /lists/{list_id}/members/{md5(email)}/tags` | `list_id`, `email`, `tags` | `audiences:write` | yes |
| `mailchimp.get_report` | `GET /reports/{campaign_id}` | `campaign_id` | `reports:read` | no |
| `mailchimp.list_reports` | `GET /reports` | none | `reports:read` | no |
| `mailchimp.ping` | `GET /ping` | none | `account:read` | no |
| `mailchimp.get_account` | `GET /` | none | `account:read` | no |
| `mailchimp.list_activity_feed` | `GET /activity-feed/chimp-chatter` | none | `account:read` | no |
| `mailchimp.list_authorized_apps` | `GET /authorized-apps` | none | `account:read` | no |
| `mailchimp.get_authorized_app` | `GET /authorized-apps/{app_id}` | `app_id` | `account:read` | no |
| `mailchimp.list_account_exports` | `GET /account-exports` | none | `account:read` | no |
| `mailchimp.get_account_export` | `GET /account-exports/{export_id}` | `export_id` | `account:read` | no |
| `mailchimp.create_account_export` | `POST /account-exports` | `include_stages` | `account:write` | yes |
| `mailchimp.list_connected_sites` | `GET /connected-sites` | none | `account:read` | no |
| `mailchimp.get_connected_site` | `GET /connected-sites/{connected_site_id}` | `connected_site_id` | `account:read` | no |
| `mailchimp.create_connected_site` | `POST /connected-sites` | `foreign_id`, `domain` | `account:write` | yes |
| `mailchimp.delete_connected_site` | `DELETE /connected-sites/{connected_site_id}` | `connected_site_id` | `account:write` | yes |
| `mailchimp.verify_connected_site` | `POST /connected-sites/{connected_site_id}/actions/verify-script-installation` | `connected_site_id` | `account:write` | yes |
| `mailchimp.enable_connected_site_pixel` | `POST /connected-sites/{connected_site_id}/actions/enable-pixel` | `connected_site_id` | `account:write` | yes |
| `mailchimp.disable_connected_site_pixel` | `POST /connected-sites/{connected_site_id}/actions/disable-pixel` | `connected_site_id` | `account:write` | yes |
| `mailchimp.list_verified_domains` | `GET /verified-domains` | none | `account:read` | no |
| `mailchimp.get_verified_domain` | `GET /verified-domains/{domain_name}` | `domain_name` | `account:read` | no |
| `mailchimp.create_verified_domain` | `POST /verified-domains` | `verification_email` | `account:write` | yes |
| `mailchimp.delete_verified_domain` | `DELETE /verified-domains/{domain_name}` | `domain_name` | `account:write` | yes |
| `mailchimp.verify_domain` | `POST /verified-domains/{domain_name}/actions/verify` | `domain_name`, `code` | `account:write` | yes |
| `mailchimp.list_batch_webhooks` | `GET /batch-webhooks` | none | `account:read` | no |
| `mailchimp.get_batch_webhook` | `GET /batch-webhooks/{batch_webhook_id}` | `batch_webhook_id` | `account:read` | no |
| `mailchimp.create_batch_webhook` | `POST /batch-webhooks` | `url` | `account:write` | yes |
| `mailchimp.update_batch_webhook` | `PATCH /batch-webhooks/{batch_webhook_id}` | `batch_webhook_id` | `account:write` | yes |
| `mailchimp.delete_batch_webhook` | `DELETE /batch-webhooks/{batch_webhook_id}` | `batch_webhook_id` | `account:write` | yes |
| `mailchimp.list_batches` | `GET /batches` | none | `account:read` | no |
| `mailchimp.get_batch` | `GET /batches/{batch_id}` | `batch_id` | `account:read` | no |
| `mailchimp.delete_batch` | `DELETE /batches/{batch_id}` | `batch_id` | `account:write` | yes |
| `mailchimp.list_facebook_ads` | `GET /facebook-ads` | none | `campaigns:read` | no |
| `mailchimp.get_facebook_ad` | `GET /facebook-ads/{outreach_id}` | `outreach_id` | `campaigns:read` | no |
| `mailchimp.create_audience` | `POST /lists` | `name`, `contact`, `permission_reminder`, `campaign_defaults`, `email_type_option` | `audiences:admin` | yes |
| `mailchimp.update_audience` | `PATCH /lists/{list_id}` | `list_id` | `audiences:admin` | yes |
| `mailchimp.delete_audience` | `DELETE /lists/{list_id}` | `list_id` | `audiences:admin` | yes |
| `mailchimp.batch_subscribe_members` | `POST /lists/{list_id}` | `list_id`, `members` | `audiences:admin` | yes |
| `mailchimp.list_audience_abuse_reports` | `GET /lists/{list_id}/abuse-reports` | `list_id` | `audiences:read` | no |
| `mailchimp.get_audience_abuse_report` | `GET /lists/{list_id}/abuse-reports/{report_id}` | `list_id`, `report_id` | `audiences:read` | no |
| `mailchimp.list_audience_activity` | `GET /lists/{list_id}/activity` | `list_id` | `audiences:read` | no |
| `mailchimp.list_audience_clients` | `GET /lists/{list_id}/clients` | `list_id` | `audiences:read` | no |
| `mailchimp.list_audience_growth_history` | `GET /lists/{list_id}/growth-history` | `list_id` | `audiences:read` | no |
| `mailchimp.get_audience_growth_month` | `GET /lists/{list_id}/growth-history/{month}` | `list_id`, `month` | `audiences:read` | no |
| `mailchimp.list_audience_locations` | `GET /lists/{list_id}/locations` | `list_id` | `audiences:read` | no |
| `mailchimp.search_audience_tags` | `GET /lists/{list_id}/tag-search` | `list_id` | `audiences:read` | no |
| `mailchimp.list_interest_categories` | `GET /lists/{list_id}/interest-categories` | `list_id` | `audiences:read` | no |
| `mailchimp.get_interest_category` | `GET /lists/{list_id}/interest-categories/{interest_category_id}` | `list_id`, `interest_category_id` | `audiences:read` | no |
| `mailchimp.create_interest_category` | `POST /lists/{list_id}/interest-categories` | `list_id`, `title`, `type` | `audiences:admin` | yes |
| `mailchimp.update_interest_category` | `PATCH /lists/{list_id}/interest-categories/{interest_category_id}` | `list_id`, `interest_category_id` | `audiences:admin` | yes |
| `mailchimp.delete_interest_category` | `DELETE /lists/{list_id}/interest-categories/{interest_category_id}` | `list_id`, `interest_category_id` | `audiences:admin` | yes |
| `mailchimp.list_interests` | `GET /lists/{list_id}/interest-categories/{interest_category_id}/interests` | `list_id`, `interest_category_id` | `audiences:read` | no |
| `mailchimp.get_interest` | `GET /lists/{list_id}/interest-categories/{interest_category_id}/interests/{interest_id}` | `list_id`, `interest_category_id`, `interest_id` | `audiences:read` | no |
| `mailchimp.create_interest` | `POST /lists/{list_id}/interest-categories/{interest_category_id}/interests` | `list_id`, `interest_category_id`, `name` | `audiences:admin` | yes |
| `mailchimp.update_interest` | `PATCH /lists/{list_id}/interest-categories/{interest_category_id}/interests/{interest_id}` | `list_id`, `interest_category_id`, `interest_id` | `audiences:admin` | yes |
| `mailchimp.delete_interest` | `DELETE /lists/{list_id}/interest-categories/{interest_category_id}/interests/{interest_id}` | `list_id`, `interest_category_id`, `interest_id` | `audiences:admin` | yes |
| `mailchimp.list_merge_fields` | `GET /lists/{list_id}/merge-fields` | `list_id` | `audiences:read` | no |
| `mailchimp.get_merge_field` | `GET /lists/{list_id}/merge-fields/{merge_id}` | `list_id`, `merge_id` | `audiences:read` | no |
| `mailchimp.create_merge_field` | `POST /lists/{list_id}/merge-fields` | `list_id`, `name`, `type` | `audiences:admin` | yes |
| `mailchimp.update_merge_field` | `PATCH /lists/{list_id}/merge-fields/{merge_id}` | `list_id`, `merge_id` | `audiences:admin` | yes |
| `mailchimp.delete_merge_field` | `DELETE /lists/{list_id}/merge-fields/{merge_id}` | `list_id`, `merge_id` | `audiences:admin` | yes |
| `mailchimp.list_audience_webhooks` | `GET /lists/{list_id}/webhooks` | `list_id` | `audiences:read` | no |
| `mailchimp.get_audience_webhook` | `GET /lists/{list_id}/webhooks/{webhook_id}` | `list_id`, `webhook_id` | `audiences:read` | no |
| `mailchimp.create_audience_webhook` | `POST /lists/{list_id}/webhooks` | `list_id`, `url` | `audiences:admin` | yes |
| `mailchimp.update_audience_webhook` | `PATCH /lists/{list_id}/webhooks/{webhook_id}` | `list_id`, `webhook_id` | `audiences:admin` | yes |
| `mailchimp.delete_audience_webhook` | `DELETE /lists/{list_id}/webhooks/{webhook_id}` | `list_id`, `webhook_id` | `audiences:admin` | yes |
| `mailchimp.list_signup_forms` | `GET /lists/{list_id}/signup-forms` | `list_id` | `audiences:read` | no |
| `mailchimp.update_signup_form` | `POST /lists/{list_id}/signup-forms` | `list_id` | `audiences:admin` | yes |
| `mailchimp.list_audience_surveys` | `GET /lists/{list_id}/surveys` | `list_id` | `audiences:read` | no |
| `mailchimp.get_audience_survey` | `GET /lists/{list_id}/surveys/{survey_id}` | `list_id`, `survey_id` | `audiences:read` | no |
| `mailchimp.publish_survey` | `POST /lists/{list_id}/surveys/{survey_id}/actions/publish` | `list_id`, `survey_id` | `audiences:admin` | yes |
| `mailchimp.unpublish_survey` | `POST /lists/{list_id}/surveys/{survey_id}/actions/unpublish` | `list_id`, `survey_id` | `audiences:admin` | yes |
| `mailchimp.create_survey_campaign` | `POST /lists/{list_id}/surveys/{survey_id}/actions/create-email` | `list_id`, `survey_id` | `campaigns:write` | yes |
| `mailchimp.create_audience_survey` | `POST /lists/{list_id}/surveys` | `list_id` | `audiences:admin` | yes |
| `mailchimp.update_audience_survey` | `PATCH /lists/{list_id}/surveys/{survey_id}` | `list_id`, `survey_id` | `audiences:admin` | yes |
| `mailchimp.delete_audience_survey` | `DELETE /lists/{list_id}/surveys/{survey_id}` | `list_id`, `survey_id` | `audiences:admin` | yes |
| `mailchimp.replicate_audience_survey` | `POST /lists/{list_id}/surveys/{survey_id}/actions/replicate` | `list_id`, `survey_id` | `audiences:admin` | yes |
| `mailchimp.list_contact_audiences` | `GET /audiences` | none | `contacts:read` | no |
| `mailchimp.get_contact_audience` | `GET /audiences/{audience_id}` | `audience_id` | `contacts:read` | no |
| `mailchimp.list_contacts` | `GET /audiences/{audience_id}/contacts` | `audience_id` | `contacts:read` | no |
| `mailchimp.get_contact` | `GET /audiences/{audience_id}/contacts/{contact_id}` | `audience_id`, `contact_id` | `contacts:read` | no |
| `mailchimp.create_contact` | `POST /audiences/{audience_id}/contacts` | `audience_id` | `contacts:write` | yes |
| `mailchimp.update_contact` | `PATCH /audiences/{audience_id}/contacts/{contact_id}` | `audience_id`, `contact_id` | `contacts:write` | yes |
| `mailchimp.archive_contact` | `POST /audiences/{audience_id}/contacts/{contact_id}/actions/archive` | `audience_id`, `contact_id` | `contacts:write` | yes |
| `mailchimp.forget_contact` | `POST /audiences/{audience_id}/contacts/{contact_id}/actions/forget` | `audience_id`, `contact_id` | `audiences:admin` | yes |
| `mailchimp.add_member` | `POST /lists/{list_id}/members` | `list_id`, `email`, `status` | `audiences:write` | yes |
| `mailchimp.update_member` | `PATCH /lists/{list_id}/members/{md5(email)}` | `list_id`, `email` | `audiences:write` | yes |
| `mailchimp.delete_member_permanently` | `POST /lists/{list_id}/members/{md5(email)}/actions/delete-permanent` | `list_id`, `email` | `audiences:admin` | yes |
| `mailchimp.list_member_activity` | `GET /lists/{list_id}/members/{md5(email)}/activity` | `list_id`, `email` | `audiences:read` | no |
| `mailchimp.list_member_activity_feed` | `GET /lists/{list_id}/members/{md5(email)}/activity-feed` | `list_id`, `email` | `audiences:read` | no |
| `mailchimp.list_member_events` | `GET /lists/{list_id}/members/{md5(email)}/events` | `list_id`, `email` | `audiences:read` | no |
| `mailchimp.add_member_event` | `POST /lists/{list_id}/members/{md5(email)}/events` | `list_id`, `email`, `name` | `audiences:write` | yes |
| `mailchimp.list_member_goals` | `GET /lists/{list_id}/members/{md5(email)}/goals` | `list_id`, `email` | `audiences:read` | no |
| `mailchimp.list_member_notes` | `GET /lists/{list_id}/members/{md5(email)}/notes` | `list_id`, `email` | `audiences:read` | no |
| `mailchimp.get_member_note` | `GET /lists/{list_id}/members/{md5(email)}/notes/{note_id}` | `list_id`, `email`, `note_id` | `audiences:read` | no |
| `mailchimp.create_member_note` | `POST /lists/{list_id}/members/{md5(email)}/notes` | `list_id`, `email`, `note` | `audiences:write` | yes |
| `mailchimp.update_member_note` | `PATCH /lists/{list_id}/members/{md5(email)}/notes/{note_id}` | `list_id`, `email`, `note_id`, `note` | `audiences:write` | yes |
| `mailchimp.delete_member_note` | `DELETE /lists/{list_id}/members/{md5(email)}/notes/{note_id}` | `list_id`, `email`, `note_id` | `audiences:write` | yes |
| `mailchimp.search_members` | `GET /search-members` | `query`, `list_id` | `audiences:read` | no |
| `mailchimp.create_segment` | `POST /lists/{list_id}/segments` | `list_id`, `name` | `segments:write` | yes |
| `mailchimp.update_segment` | `PATCH /lists/{list_id}/segments/{segment_id}` | `list_id`, `segment_id` | `segments:write` | yes |
| `mailchimp.delete_segment` | `DELETE /lists/{list_id}/segments/{segment_id}` | `list_id`, `segment_id` | `segments:write` | yes |
| `mailchimp.batch_update_segment_members` | `POST /lists/{list_id}/segments/{segment_id}` | `list_id`, `segment_id` | `segments:write` | yes |
| `mailchimp.add_segment_member` | `POST /lists/{list_id}/segments/{segment_id}/members` | `list_id`, `segment_id`, `email` | `segments:write` | yes |
| `mailchimp.remove_segment_member` | `DELETE /lists/{list_id}/segments/{segment_id}/members/{md5(email)}` | `list_id`, `segment_id`, `email` | `segments:write` | yes |
| `mailchimp.update_campaign` | `PATCH /campaigns/{campaign_id}` | `campaign_id`, `settings` | `campaigns:write` | yes |
| `mailchimp.cancel_campaign_send` | `POST /campaigns/{campaign_id}/actions/cancel-send` | `campaign_id` | `campaigns:write` | yes |
| `mailchimp.replicate_campaign` | `POST /campaigns/{campaign_id}/actions/replicate` | `campaign_id` | `campaigns:write` | yes |
| `mailchimp.send_test_email` | `POST /campaigns/{campaign_id}/actions/test` | `campaign_id`, `test_emails`, `send_type` | `campaigns:write` | yes |
| `mailchimp.pause_rss_campaign` | `POST /campaigns/{campaign_id}/actions/pause` | `campaign_id` | `campaigns:write` | yes |
| `mailchimp.resume_rss_campaign` | `POST /campaigns/{campaign_id}/actions/resume` | `campaign_id` | `campaigns:write` | yes |
| `mailchimp.resend_campaign` | `POST /campaigns/{campaign_id}/actions/create-resend` | `campaign_id` | `campaigns:write` | yes |
| `mailchimp.get_campaign_content` | `GET /campaigns/{campaign_id}/content` | `campaign_id` | `campaigns:read` | no |
| `mailchimp.set_campaign_content` | `PUT /campaigns/{campaign_id}/content` | `campaign_id` | `campaigns:write` | yes |
| `mailchimp.get_campaign_send_checklist` | `GET /campaigns/{campaign_id}/send-checklist` | `campaign_id` | `campaigns:read` | no |
| `mailchimp.list_campaign_feedback` | `GET /campaigns/{campaign_id}/feedback` | `campaign_id` | `campaigns:read` | no |
| `mailchimp.get_campaign_feedback` | `GET /campaigns/{campaign_id}/feedback/{feedback_id}` | `campaign_id`, `feedback_id` | `campaigns:read` | no |
| `mailchimp.add_campaign_feedback` | `POST /campaigns/{campaign_id}/feedback` | `campaign_id`, `message` | `campaigns:write` | yes |
| `mailchimp.update_campaign_feedback` | `PATCH /campaigns/{campaign_id}/feedback/{feedback_id}` | `campaign_id`, `feedback_id` | `campaigns:write` | yes |
| `mailchimp.delete_campaign_feedback` | `DELETE /campaigns/{campaign_id}/feedback/{feedback_id}` | `campaign_id`, `feedback_id` | `campaigns:write` | yes |
| `mailchimp.search_campaigns` | `GET /search-campaigns` | `query` | `campaigns:read` | no |
| `mailchimp.list_campaign_folders` | `GET /campaign-folders` | none | `campaigns:read` | no |
| `mailchimp.get_campaign_folder` | `GET /campaign-folders/{folder_id}` | `folder_id` | `campaigns:read` | no |
| `mailchimp.create_campaign_folder` | `POST /campaign-folders` | `name` | `campaigns:write` | yes |
| `mailchimp.update_campaign_folder` | `PATCH /campaign-folders/{folder_id}` | `folder_id`, `name` | `campaigns:write` | yes |
| `mailchimp.delete_campaign_folder` | `DELETE /campaign-folders/{folder_id}` | `folder_id` | `campaigns:write` | yes |
| `mailchimp.list_sms_campaigns` | `GET /sms-campaigns` | none | `sms_campaigns:read` | no |
| `mailchimp.get_sms_campaign` | `GET /sms-campaigns/{sms_campaign_id}` | `sms_campaign_id` | `sms_campaigns:read` | no |
| `mailchimp.create_sms_campaign` | `POST /sms-campaigns` | `name` | `sms_campaigns:write` | yes |
| `mailchimp.update_sms_campaign` | `PATCH /sms-campaigns/{sms_campaign_id}` | `sms_campaign_id` | `sms_campaigns:write` | yes |
| `mailchimp.delete_sms_campaign` | `DELETE /sms-campaigns/{sms_campaign_id}` | `sms_campaign_id` | `sms_campaigns:write` | yes |
| `mailchimp.get_sms_campaign_content` | `GET /sms-campaigns/{sms_campaign_id}/content` | `sms_campaign_id` | `sms_campaigns:read` | no |
| `mailchimp.set_sms_campaign_content` | `PUT /sms-campaigns/{sms_campaign_id}/content` | `sms_campaign_id`, `message_body` | `sms_campaigns:write` | yes |
| `mailchimp.send_sms_campaign` | `POST /sms-campaigns/{sms_campaign_id}/actions/send` | `sms_campaign_id` | `sms_campaigns:write` | yes |
| `mailchimp.schedule_sms_campaign` | `POST /sms-campaigns/{sms_campaign_id}/actions/schedule` | `sms_campaign_id`, `schedule_time` | `sms_campaigns:write` | yes |
| `mailchimp.cancel_sms_campaign` | `POST /sms-campaigns/{sms_campaign_id}/actions/cancel-send` | `sms_campaign_id` | `sms_campaigns:write` | yes |
| `mailchimp.create_template` | `POST /templates` | `name`, `html` | `templates:write` | yes |
| `mailchimp.update_template` | `PATCH /templates/{template_id}` | `template_id` | `templates:write` | yes |
| `mailchimp.delete_template` | `DELETE /templates/{template_id}` | `template_id` | `templates:write` | yes |
| `mailchimp.get_template_default_content` | `GET /templates/{template_id}/default-content` | `template_id` | `templates:read` | no |
| `mailchimp.list_template_folders` | `GET /template-folders` | none | `templates:read` | no |
| `mailchimp.get_template_folder` | `GET /template-folders/{folder_id}` | `folder_id` | `templates:read` | no |
| `mailchimp.create_template_folder` | `POST /template-folders` | `name` | `templates:write` | yes |
| `mailchimp.update_template_folder` | `PATCH /template-folders/{folder_id}` | `folder_id`, `name` | `templates:write` | yes |
| `mailchimp.delete_template_folder` | `DELETE /template-folders/{folder_id}` | `folder_id` | `templates:write` | yes |
| `mailchimp.create_automation` | `POST /automations` | `recipients`, `trigger_settings` | `automations:write` | yes |
| `mailchimp.pause_automation` | `POST /automations/{workflow_id}/actions/pause-all-emails` | `workflow_id` | `automations:write` | yes |
| `mailchimp.start_automation` | `POST /automations/{workflow_id}/actions/start-all-emails` | `workflow_id` | `automations:write` | yes |
| `mailchimp.archive_automation` | `POST /automations/{workflow_id}/actions/archive` | `workflow_id` | `automations:write` | yes |
| `mailchimp.list_automation_emails` | `GET /automations/{workflow_id}/emails` | `workflow_id` | `automations:read` | no |
| `mailchimp.get_automation_email` | `GET /automations/{workflow_id}/emails/{workflow_email_id}` | `workflow_id`, `workflow_email_id` | `automations:read` | no |
| `mailchimp.update_automation_email` | `PATCH /automations/{workflow_id}/emails/{workflow_email_id}` | `workflow_id`, `workflow_email_id` | `automations:write` | yes |
| `mailchimp.delete_automation_email` | `DELETE /automations/{workflow_id}/emails/{workflow_email_id}` | `workflow_id`, `workflow_email_id` | `automations:write` | yes |
| `mailchimp.pause_automation_email` | `POST /automations/{workflow_id}/emails/{workflow_email_id}/actions/pause` | `workflow_id`, `workflow_email_id` | `automations:write` | yes |
| `mailchimp.start_automation_email` | `POST /automations/{workflow_id}/emails/{workflow_email_id}/actions/start` | `workflow_id`, `workflow_email_id` | `automations:write` | yes |
| `mailchimp.list_automation_queue` | `GET /automations/{workflow_id}/emails/{workflow_email_id}/queue` | `workflow_id`, `workflow_email_id` | `automations:read` | no |
| `mailchimp.get_automation_queue_member` | `GET /automations/{workflow_id}/emails/{workflow_email_id}/queue/{md5(email)}` | `workflow_id`, `workflow_email_id`, `email` | `automations:read` | no |
| `mailchimp.add_automation_queue_member` | `POST /automations/{workflow_id}/emails/{workflow_email_id}/queue` | `workflow_id`, `workflow_email_id`, `email` | `automations:write` | yes |
| `mailchimp.list_automation_removed_members` | `GET /automations/{workflow_id}/removed-subscribers` | `workflow_id` | `automations:read` | no |
| `mailchimp.get_automation_removed_member` | `GET /automations/{workflow_id}/removed-subscribers/{md5(email)}` | `workflow_id`, `email` | `automations:read` | no |
| `mailchimp.remove_automation_member` | `POST /automations/{workflow_id}/removed-subscribers` | `workflow_id`, `email` | `automations:write` | yes |
| `mailchimp.trigger_journey_step` | `POST /customer-journeys/journeys/{journey_id}/steps/{step_id}/actions/trigger` | `journey_id`, `step_id`, `email` | `automations:write` | yes |
| `mailchimp.list_report_abuse_reports` | `GET /reports/{campaign_id}/abuse-reports` | `campaign_id` | `reports:read` | no |
| `mailchimp.get_report_abuse_report` | `GET /reports/{campaign_id}/abuse-reports/{report_id}` | `campaign_id`, `report_id` | `reports:read` | no |
| `mailchimp.list_report_advice` | `GET /reports/{campaign_id}/advice` | `campaign_id` | `reports:read` | no |
| `mailchimp.list_report_click_details` | `GET /reports/{campaign_id}/click-details` | `campaign_id` | `reports:read` | no |
| `mailchimp.get_report_click_detail` | `GET /reports/{campaign_id}/click-details/{link_id}` | `campaign_id`, `link_id` | `reports:read` | no |
| `mailchimp.list_report_click_members` | `GET /reports/{campaign_id}/click-details/{link_id}/members` | `campaign_id`, `link_id` | `reports:read` | no |
| `mailchimp.get_report_click_member` | `GET /reports/{campaign_id}/click-details/{link_id}/members/{md5(email)}` | `campaign_id`, `link_id`, `email` | `reports:read` | no |
| `mailchimp.get_report_domain_performance` | `GET /reports/{campaign_id}/domain-performance` | `campaign_id` | `reports:read` | no |
| `mailchimp.list_report_product_activity` | `GET /reports/{campaign_id}/ecommerce-product-activity` | `campaign_id` | `reports:read` | no |
| `mailchimp.get_report_eepurl` | `GET /reports/{campaign_id}/eepurl` | `campaign_id` | `reports:read` | no |
| `mailchimp.list_report_email_activity` | `GET /reports/{campaign_id}/email-activity` | `campaign_id` | `reports:read` | no |
| `mailchimp.get_report_member_email_activity` | `GET /reports/{campaign_id}/email-activity/{md5(email)}` | `campaign_id`, `email` | `reports:read` | no |
| `mailchimp.list_report_locations` | `GET /reports/{campaign_id}/locations` | `campaign_id` | `reports:read` | no |
| `mailchimp.list_report_open_details` | `GET /reports/{campaign_id}/open-details` | `campaign_id` | `reports:read` | no |
| `mailchimp.get_report_open_member` | `GET /reports/{campaign_id}/open-details/{md5(email)}` | `campaign_id`, `email` | `reports:read` | no |
| `mailchimp.list_report_sent_to` | `GET /reports/{campaign_id}/sent-to` | `campaign_id` | `reports:read` | no |
| `mailchimp.get_report_sent_to_member` | `GET /reports/{campaign_id}/sent-to/{md5(email)}` | `campaign_id`, `email` | `reports:read` | no |
| `mailchimp.list_report_sub_reports` | `GET /reports/{campaign_id}/sub-reports` | `campaign_id` | `reports:read` | no |
| `mailchimp.list_report_unsubscribes` | `GET /reports/{campaign_id}/unsubscribed` | `campaign_id` | `reports:read` | no |
| `mailchimp.get_report_unsubscribed_member` | `GET /reports/{campaign_id}/unsubscribed/{md5(email)}` | `campaign_id`, `email` | `reports:read` | no |
| `mailchimp.list_landing_page_reports` | `GET /reporting/landing-pages` | none | `reports:read` | no |
| `mailchimp.get_landing_page_report` | `GET /reporting/landing-pages/{outreach_id}` | `outreach_id` | `reports:read` | no |
| `mailchimp.list_facebook_ad_reports` | `GET /reporting/facebook-ads` | none | `reports:read` | no |
| `mailchimp.get_facebook_ad_report` | `GET /reporting/facebook-ads/{outreach_id}` | `outreach_id` | `reports:read` | no |
| `mailchimp.list_facebook_ad_product_activity` | `GET /reporting/facebook-ads/{outreach_id}/ecommerce-product-activity` | `outreach_id` | `reports:read` | no |
| `mailchimp.list_survey_reports` | `GET /reporting/surveys` | none | `reports:read` | no |
| `mailchimp.get_survey_report` | `GET /reporting/surveys/{survey_id}` | `survey_id` | `reports:read` | no |
| `mailchimp.list_survey_question_reports` | `GET /reporting/surveys/{survey_id}/questions` | `survey_id` | `reports:read` | no |
| `mailchimp.get_survey_question_report` | `GET /reporting/surveys/{survey_id}/questions/{question_id}` | `survey_id`, `question_id` | `reports:read` | no |
| `mailchimp.list_survey_question_answers` | `GET /reporting/surveys/{survey_id}/questions/{question_id}/answers` | `survey_id`, `question_id` | `reports:read` | no |
| `mailchimp.list_survey_responses` | `GET /reporting/surveys/{survey_id}/responses` | `survey_id` | `reports:read` | no |
| `mailchimp.get_survey_response` | `GET /reporting/surveys/{survey_id}/responses/{response_id}` | `survey_id`, `response_id` | `reports:read` | no |
| `mailchimp.list_landing_pages` | `GET /landing-pages` | none | `landing_pages:read` | no |
| `mailchimp.get_landing_page` | `GET /landing-pages/{page_id}` | `page_id` | `landing_pages:read` | no |
| `mailchimp.create_landing_page` | `POST /landing-pages` | none | `landing_pages:write` | yes |
| `mailchimp.update_landing_page` | `PATCH /landing-pages/{page_id}` | `page_id` | `landing_pages:write` | yes |
| `mailchimp.delete_landing_page` | `DELETE /landing-pages/{page_id}` | `page_id` | `landing_pages:write` | yes |
| `mailchimp.publish_landing_page` | `POST /landing-pages/{page_id}/actions/publish` | `page_id` | `landing_pages:write` | yes |
| `mailchimp.unpublish_landing_page` | `POST /landing-pages/{page_id}/actions/unpublish` | `page_id` | `landing_pages:write` | yes |
| `mailchimp.get_landing_page_content` | `GET /landing-pages/{page_id}/content` | `page_id` | `landing_pages:read` | no |
| `mailchimp.list_files` | `GET /file-manager/files` | none | `files:read` | no |
| `mailchimp.get_file` | `GET /file-manager/files/{file_id}` | `file_id` | `files:read` | no |
| `mailchimp.upload_file` | `POST /file-manager/files` | `name`, `file_data` | `files:write` | yes |
| `mailchimp.update_file` | `PATCH /file-manager/files/{file_id}` | `file_id` | `files:write` | yes |
| `mailchimp.delete_file` | `DELETE /file-manager/files/{file_id}` | `file_id` | `files:write` | yes |
| `mailchimp.list_file_folders` | `GET /file-manager/folders` | none | `files:read` | no |
| `mailchimp.get_file_folder` | `GET /file-manager/folders/{folder_id}` | `folder_id` | `files:read` | no |
| `mailchimp.create_file_folder` | `POST /file-manager/folders` | `name` | `files:write` | yes |
| `mailchimp.update_file_folder` | `PATCH /file-manager/folders/{folder_id}` | `folder_id`, `name` | `files:write` | yes |
| `mailchimp.delete_file_folder` | `DELETE /file-manager/folders/{folder_id}` | `folder_id` | `files:write` | yes |
| `mailchimp.list_folder_files` | `GET /file-manager/folders/{folder_id}/files` | `folder_id` | `files:read` | no |
| `mailchimp.list_all_orders` | `GET /ecommerce/orders` | none | `ecommerce:read` | no |
| `mailchimp.list_stores` | `GET /ecommerce/stores` | none | `ecommerce:read` | no |
| `mailchimp.get_store` | `GET /ecommerce/stores/{store_id}` | `store_id` | `ecommerce:read` | no |
| `mailchimp.create_store` | `POST /ecommerce/stores` | `id`, `list_id`, `name`, `currency_code` | `ecommerce:write` | yes |
| `mailchimp.update_store` | `PATCH /ecommerce/stores/{store_id}` | `store_id` | `ecommerce:write` | yes |
| `mailchimp.delete_store` | `DELETE /ecommerce/stores/{store_id}` | `store_id` | `ecommerce:write` | yes |
| `mailchimp.list_carts` | `GET /ecommerce/stores/{store_id}/carts` | `store_id` | `ecommerce:read` | no |
| `mailchimp.get_cart` | `GET /ecommerce/stores/{store_id}/carts/{cart_id}` | `store_id`, `cart_id` | `ecommerce:read` | no |
| `mailchimp.create_cart` | `POST /ecommerce/stores/{store_id}/carts` | `store_id`, `id`, `customer`, `currency_code`, `order_total`, `lines` | `ecommerce:write` | yes |
| `mailchimp.update_cart` | `PATCH /ecommerce/stores/{store_id}/carts/{cart_id}` | `store_id`, `cart_id` | `ecommerce:write` | yes |
| `mailchimp.delete_cart` | `DELETE /ecommerce/stores/{store_id}/carts/{cart_id}` | `store_id`, `cart_id` | `ecommerce:write` | yes |
| `mailchimp.list_cart_lines` | `GET /ecommerce/stores/{store_id}/carts/{cart_id}/lines` | `store_id`, `cart_id` | `ecommerce:read` | no |
| `mailchimp.get_cart_line` | `GET /ecommerce/stores/{store_id}/carts/{cart_id}/lines/{line_id}` | `store_id`, `cart_id`, `line_id` | `ecommerce:read` | no |
| `mailchimp.add_cart_line` | `POST /ecommerce/stores/{store_id}/carts/{cart_id}/lines` | `store_id`, `cart_id`, `id`, `product_id`, `product_variant_id`, `quantity`, `price` | `ecommerce:write` | yes |
| `mailchimp.update_cart_line` | `PATCH /ecommerce/stores/{store_id}/carts/{cart_id}/lines/{line_id}` | `store_id`, `cart_id`, `line_id` | `ecommerce:write` | yes |
| `mailchimp.delete_cart_line` | `DELETE /ecommerce/stores/{store_id}/carts/{cart_id}/lines/{line_id}` | `store_id`, `cart_id`, `line_id` | `ecommerce:write` | yes |
| `mailchimp.list_customers` | `GET /ecommerce/stores/{store_id}/customers` | `store_id` | `ecommerce:read` | no |
| `mailchimp.get_customer` | `GET /ecommerce/stores/{store_id}/customers/{customer_id}` | `store_id`, `customer_id` | `ecommerce:read` | no |
| `mailchimp.create_customer` | `POST /ecommerce/stores/{store_id}/customers` | `store_id`, `id`, `email_address`, `opt_in_status` | `ecommerce:write` | yes |
| `mailchimp.upsert_customer` | `PUT /ecommerce/stores/{store_id}/customers/{customer_id}` | `store_id`, `customer_id`, `id`, `email_address`, `opt_in_status` | `ecommerce:write` | yes |
| `mailchimp.update_customer` | `PATCH /ecommerce/stores/{store_id}/customers/{customer_id}` | `store_id`, `customer_id` | `ecommerce:write` | yes |
| `mailchimp.delete_customer` | `DELETE /ecommerce/stores/{store_id}/customers/{customer_id}` | `store_id`, `customer_id` | `ecommerce:write` | yes |
| `mailchimp.list_orders` | `GET /ecommerce/stores/{store_id}/orders` | `store_id` | `ecommerce:read` | no |
| `mailchimp.get_order` | `GET /ecommerce/stores/{store_id}/orders/{order_id}` | `store_id`, `order_id` | `ecommerce:read` | no |
| `mailchimp.create_order` | `POST /ecommerce/stores/{store_id}/orders` | `store_id`, `id`, `customer`, `currency_code`, `order_total`, `lines` | `ecommerce:write` | yes |
| `mailchimp.upsert_order` | `PUT /ecommerce/stores/{store_id}/orders/{order_id}` | `store_id`, `order_id`, `id` | `ecommerce:write` | yes |
| `mailchimp.update_order` | `PATCH /ecommerce/stores/{store_id}/orders/{order_id}` | `store_id`, `order_id` | `ecommerce:write` | yes |
| `mailchimp.delete_order` | `DELETE /ecommerce/stores/{store_id}/orders/{order_id}` | `store_id`, `order_id` | `ecommerce:write` | yes |
| `mailchimp.list_order_lines` | `GET /ecommerce/stores/{store_id}/orders/{order_id}/lines` | `store_id`, `order_id` | `ecommerce:read` | no |
| `mailchimp.get_order_line` | `GET /ecommerce/stores/{store_id}/orders/{order_id}/lines/{line_id}` | `store_id`, `order_id`, `line_id` | `ecommerce:read` | no |
| `mailchimp.add_order_line` | `POST /ecommerce/stores/{store_id}/orders/{order_id}/lines` | `store_id`, `order_id`, `id`, `product_id`, `product_variant_id`, `quantity`, `price` | `ecommerce:write` | yes |
| `mailchimp.update_order_line` | `PATCH /ecommerce/stores/{store_id}/orders/{order_id}/lines/{line_id}` | `store_id`, `order_id`, `line_id` | `ecommerce:write` | yes |
| `mailchimp.delete_order_line` | `DELETE /ecommerce/stores/{store_id}/orders/{order_id}/lines/{line_id}` | `store_id`, `order_id`, `line_id` | `ecommerce:write` | yes |
| `mailchimp.list_products` | `GET /ecommerce/stores/{store_id}/products` | `store_id` | `ecommerce:read` | no |
| `mailchimp.get_product` | `GET /ecommerce/stores/{store_id}/products/{product_id}` | `store_id`, `product_id` | `ecommerce:read` | no |
| `mailchimp.create_product` | `POST /ecommerce/stores/{store_id}/products` | `store_id`, `id`, `title`, `variants` | `ecommerce:write` | yes |
| `mailchimp.upsert_product` | `PUT /ecommerce/stores/{store_id}/products/{product_id}` | `store_id`, `product_id`, `id` | `ecommerce:write` | yes |
| `mailchimp.update_product` | `PATCH /ecommerce/stores/{store_id}/products/{product_id}` | `store_id`, `product_id` | `ecommerce:write` | yes |
| `mailchimp.delete_product` | `DELETE /ecommerce/stores/{store_id}/products/{product_id}` | `store_id`, `product_id` | `ecommerce:write` | yes |
| `mailchimp.list_product_variants` | `GET /ecommerce/stores/{store_id}/products/{product_id}/variants` | `store_id`, `product_id` | `ecommerce:read` | no |
| `mailchimp.get_product_variant` | `GET /ecommerce/stores/{store_id}/products/{product_id}/variants/{variant_id}` | `store_id`, `product_id`, `variant_id` | `ecommerce:read` | no |
| `mailchimp.create_product_variant` | `POST /ecommerce/stores/{store_id}/products/{product_id}/variants` | `store_id`, `product_id`, `id`, `title` | `ecommerce:write` | yes |
| `mailchimp.upsert_product_variant` | `PUT /ecommerce/stores/{store_id}/products/{product_id}/variants/{variant_id}` | `store_id`, `product_id`, `variant_id`, `id`, `title` | `ecommerce:write` | yes |
| `mailchimp.update_product_variant` | `PATCH /ecommerce/stores/{store_id}/products/{product_id}/variants/{variant_id}` | `store_id`, `product_id`, `variant_id` | `ecommerce:write` | yes |
| `mailchimp.delete_product_variant` | `DELETE /ecommerce/stores/{store_id}/products/{product_id}/variants/{variant_id}` | `store_id`, `product_id`, `variant_id` | `ecommerce:write` | yes |
| `mailchimp.list_product_images` | `GET /ecommerce/stores/{store_id}/products/{product_id}/images` | `store_id`, `product_id` | `ecommerce:read` | no |
| `mailchimp.get_product_image` | `GET /ecommerce/stores/{store_id}/products/{product_id}/images/{image_id}` | `store_id`, `product_id`, `image_id` | `ecommerce:read` | no |
| `mailchimp.add_product_image` | `POST /ecommerce/stores/{store_id}/products/{product_id}/images` | `store_id`, `product_id`, `id`, `url` | `ecommerce:write` | yes |
| `mailchimp.update_product_image` | `PATCH /ecommerce/stores/{store_id}/products/{product_id}/images/{image_id}` | `store_id`, `product_id`, `image_id` | `ecommerce:write` | yes |
| `mailchimp.delete_product_image` | `DELETE /ecommerce/stores/{store_id}/products/{product_id}/images/{image_id}` | `store_id`, `product_id`, `image_id` | `ecommerce:write` | yes |
| `mailchimp.list_promo_rules` | `GET /ecommerce/stores/{store_id}/promo-rules` | `store_id` | `ecommerce:read` | no |
| `mailchimp.get_promo_rule` | `GET /ecommerce/stores/{store_id}/promo-rules/{promo_rule_id}` | `store_id`, `promo_rule_id` | `ecommerce:read` | no |
| `mailchimp.create_promo_rule` | `POST /ecommerce/stores/{store_id}/promo-rules` | `store_id`, `id`, `description`, `amount`, `type`, `target` | `ecommerce:write` | yes |
| `mailchimp.update_promo_rule` | `PATCH /ecommerce/stores/{store_id}/promo-rules/{promo_rule_id}` | `store_id`, `promo_rule_id` | `ecommerce:write` | yes |
| `mailchimp.delete_promo_rule` | `DELETE /ecommerce/stores/{store_id}/promo-rules/{promo_rule_id}` | `store_id`, `promo_rule_id` | `ecommerce:write` | yes |
| `mailchimp.list_promo_codes` | `GET /ecommerce/stores/{store_id}/promo-rules/{promo_rule_id}/promo-codes` | `store_id`, `promo_rule_id` | `ecommerce:read` | no |
| `mailchimp.get_promo_code` | `GET /ecommerce/stores/{store_id}/promo-rules/{promo_rule_id}/promo-codes/{promo_code_id}` | `store_id`, `promo_rule_id`, `promo_code_id` | `ecommerce:read` | no |
| `mailchimp.create_promo_code` | `POST /ecommerce/stores/{store_id}/promo-rules/{promo_rule_id}/promo-codes` | `store_id`, `promo_rule_id`, `id`, `code`, `redemption_url` | `ecommerce:write` | yes |
| `mailchimp.update_promo_code` | `PATCH /ecommerce/stores/{store_id}/promo-rules/{promo_rule_id}/promo-codes/{promo_code_id}` | `store_id`, `promo_rule_id`, `promo_code_id` | `ecommerce:write` | yes |
| `mailchimp.delete_promo_code` | `DELETE /ecommerce/stores/{store_id}/promo-rules/{promo_rule_id}/promo-codes/{promo_code_id}` | `store_id`, `promo_rule_id`, `promo_code_id` | `ecommerce:write` | yes |

Path identifiers are URL-quoted, and `.`/`..` are rejected. List capabilities page with `count` (default 25, max 1000) and `offset`, and return `{<items>, total_items}`. `list_contacts` is the exception: it pages with `count` and `cursor` and returns `{contacts, next_cursor}`; pass `next_cursor` back as `cursor` until it is empty. Writes forward only the body fields declared in the schema. Optional filters are forwarded only when set, and boolean query params are sent as `true`/`false`.

Member `status` enum: `subscribed | unsubscribed | cleaned | pending | transactional`. `update_member` (PATCH) does not accept `transactional`. Campaign `status` enum: `save | paused | schedule | sending | sent`.

## Scope options

Mailchimp keys are unscoped (full account). These scope groupings are local to the connector and exist for the operator UI and capability gating. `capabilities.py` registers every capability under the option for its `required_scopes[0]`.

`audiences:write` covers member-level writes only. Writes that change or delete a whole audience, its fields, interests, forms, surveys, or webhooks, or that erase member data for good (`delete_member_permanently`, `forget_contact`), need `audiences:admin`. `batch_subscribe_members` is also under `audiences:admin` because it imports up to 500 members at once. Omni-channel contacts use `contacts:read` and `contacts:write`, since they address audiences by `audience_id` rather than `list_id`. `search_members` requires `list_id`, so a grant pinned to one audience cannot search the others.

| Scope | Default | Label | Capabilities |
|---|---|---|---|
| `audiences:read` | yes | Read audiences, members, and surveys | 31 |
| `audiences:write` | no | Add, update, and archive audience members, tags, events, and notes | 9 |
| `campaigns:read` | yes | Read campaigns | 11 |
| `campaigns:write` | no | Create, edit, schedule, and send campaigns | 20 |
| `templates:read` | yes | Read email templates | 5 |
| `segments:read` | yes | Read audience segments | 3 |
| `automations:read` | yes | Read Classic Automations | 8 |
| `reports:read` | yes | Read campaign send reports | 34 |
| `account:read` | yes | Read account details, sites, domains, exports, and batches | 15 |
| `account:write` | no | Manage sites, sending domains, exports, batches, and batch webhooks | 13 |
| `audiences:admin` | no | Create and delete audiences, edit fields, forms, surveys, and webhooks, and erase members | 25 |
| `contacts:read` | yes | Read omni-channel audiences and contacts | 4 |
| `contacts:write` | no | Create, edit, and archive omni-channel contacts | 3 |
| `segments:write` | no | Create, edit, and delete segments and their members | 6 |
| `sms_campaigns:read` | yes | Read SMS campaigns and their content | 3 |
| `sms_campaigns:write` | no | Create, edit, send, and schedule SMS campaigns, which use SMS credits | 7 |
| `templates:write` | no | Create, edit, and delete templates and template folders | 6 |
| `automations:write` | no | Start, pause, and edit automations and trigger journeys | 11 |
| `landing_pages:read` | yes | Read landing pages | 3 |
| `landing_pages:write` | no | Create, publish, and delete landing pages | 5 |
| `files:read` | yes | Read File Manager files and folders | 5 |
| `files:write` | no | Upload, edit, and delete File Manager files and folders | 6 |
| `ecommerce:read` | yes | Read e-commerce stores, customers, orders, and products | 23 |
| `ecommerce:write` | no | Create, edit, and delete e-commerce stores and their data | 37 |

## Excluded endpoints

| Endpoint | Reason |
|---|---|
| `POST /batches` | Creating a batch wraps arbitrary API calls, which would make it an untyped passthrough. Listing, reading, and deleting batches are covered |
| `fields` / `exclude_fields` query params | Response projection can drop the keys the adapter shapes (such as `total_items`), so the connector fixes the projection |
| `POST /authorized-apps` | Deprecated (it issued OAuth tokens for apps) and returns credential material |
| `/conversations/*` | Deprecated by Mailchimp; inbox conversations were retired |
| `GET https://login.mailchimp.com/oauth2/metadata` | Different host, only used during OAuth setup to find the data center |
| Transactional API (`mandrillapp.com/api/1.0`) | Separate product with its own API key and host |

## Verify method

**Probe:** `mailchimp.get_account` (`GET https://{dc}.api.mailchimp.com/3.0/`). The adapter's `verify()` runs this one capability once with no params. Any error is the verify result; nothing else is tried.

**Credentials exercised:** the stored API key via HTTP Basic Auth with any username (conventionally `anystring`) and the key as the password (NOT `Authorization: Bearer` — Mailchimp uses Basic). The data center `{dc}` is parsed from the suffix of the API key (e.g. `…-us20` → `us20`) — verify is also the canonical check that the parsed DC matches a reachable Mailchimp host.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (account disabled).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).
- DNS / TLS / connection-refused on `{dc}.api.mailchimp.com` → `NETWORK_ERROR` with the parsed DC surfaced — usually means the operator pasted a key with a corrupted suffix.

## Provider notes

- **Data center suffix is load-bearing.** Mailchimp keys end with `-<dc>` (e.g. `abc123-us17`); the adapter parses this to build the base URL. A bare key triggers a `BAD_REQUEST` unless `credentials.dc` is also supplied.
- **MD5 hashing on member IDs.** Member endpoints use `md5(lowercase(email))` as the URL identifier. The capability surface takes plain `email`; the adapter hashes.
- **`status` = `subscribed` bypasses double opt-in.** Mailchimp's default audience setting is double opt-in. `PUT /members` with `status: subscribed` directly subscribes the contact without confirmation — only safe when the operator already has consent. The spec sets both `status` and `status_if_new` to the supplied value, so the same call subscribes new and reactivates archived contacts.
- **Send is irreversible.** `send_campaign` mails real recipients with no recall. Treat as the keystone privileged action — operators should default-deny.
- **Merge fields are per-audience.** `merge_fields` (e.g. `FNAME`, `LNAME`, custom) vary per audience; schema cannot enumerate them. Inline-document.
- **Archive ≠ delete.** Archived contacts remain on the audience as `archived` and can be re-subscribed. `delete_member_permanently` calls `POST /actions/delete-permanent`, which removes the contact's data and blocks re-import.
- **`list_landing_pages` has no offset.** `GET /landing-pages` accepts only `count` (max 1000), so the capability takes `count` and no `offset`.
- **File uploads are base64 JSON.** `upload_file` sends `file_data` inline, as the File Manager API expects. Keep files small.
- **SMS sends spend credits.** `send_sms_campaign` and `schedule_sms_campaign` use the account's SMS credits. They sit under their own `sms_campaigns:write` scope so an email-campaign grant does not allow SMS sends.
- **Forget is permanent.** `forget_contact` erases an omni-channel contact's personal data for privacy requests. It cannot be undone.
- **No idempotency keys.** The Marketing API does not accept an idempotency key, so retried sends and creates are not deduplicated by Mailchimp. Use `upsert_*` capabilities (PUT by ID) where repeat calls must be safe.
- **Rate limit.** 10 simultaneous connections per API key; per-endpoint throttles vary.

