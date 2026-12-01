"""Zendesk Support (REST API v2) provider adapter — pure business logic.

Capability map:
    zendesk.list_groups            -> GET    /api/v2/groups.json
    zendesk.list_views             -> GET    /api/v2/views.json
    zendesk.list_agents            -> GET    /api/v2/users.json?role[]=agent&role[]=admin
    zendesk.list_tickets           -> GET    /api/v2/tickets.json
    zendesk.search_tickets         -> GET    /api/v2/search.json
    zendesk.get_ticket             -> GET    /api/v2/tickets/{id}.json
    zendesk.list_ticket_comments   -> GET    /api/v2/tickets/{id}/comments.json
    zendesk.reply_ticket           -> PUT    /api/v2/tickets/{id}.json
    zendesk.update_ticket          -> PUT    /api/v2/tickets/{id}.json
    zendesk.create_ticket          -> POST   /api/v2/tickets.json
    zendesk.search_users           -> GET    /api/v2/users/search.json
    zendesk.get_user               -> GET    /api/v2/users/{id}.json
    zendesk.update_user            -> PUT    /api/v2/users/{id}.json
    zendesk.create_user            -> POST   /api/v2/users.json
    zendesk.search_help_center     -> GET    /api/v2/help_center/articles/search.json
    zendesk.list_view_tickets      -> GET    /api/v2/views/{view_id}/tickets.json
    zendesk.list_ticket_fields     -> GET    /api/v2/ticket_fields.json
    zendesk.list_organizations     -> GET    /api/v2/organizations.json
    zendesk.get_organization       -> GET    /api/v2/organizations/{id}.json
    zendesk.list_organization_tickets -> GET /api/v2/organizations/{id}/tickets.json
    zendesk.add_ticket_tags        -> PUT    /api/v2/tickets/{id}/tags.json
    zendesk.remove_ticket_tags     -> DELETE /api/v2/tickets/{id}/tags.json
    zendesk.list_macros            -> GET    /api/v2/macros.json
    zendesk.apply_macro            -> GET    /api/v2/tickets/{id}/macros/{macro_id}/apply.json
    zendesk.list_satisfaction_ratings -> GET /api/v2/satisfaction_ratings.json
    zendesk.get_me                 -> GET    /api/v2/users/me.json

    The remaining capabilities are mapped in the "Extended capabilities"
    tables of docs/zendesk.md.

Notes:
    - Auth: HTTP Basic with username = ``{email}/token`` and password =
      ``{api_token}``. The trailing ``/token`` is the magic that tells
      Zendesk this is token auth, not password auth.
    - Subdomain-baked base URL: ``https://{subdomain}.zendesk.com``. The
      subdomain is stored as a credential, not in code.
    - API token inherits the email-owner's agent role. Light-agent owners
      will get 403 on writes; the shared HTTPClient maps that to
      INVALID_TOKEN, which the agent should surface as a permissions issue.
    - Cursor pagination: list endpoints expose ``meta.has_more`` and
      ``meta.after_cursor``; older endpoints return offset pagination. The
      adapter normalizes return shapes to ``meta`` when present.
    - OAuth is deferred until the platform supports {subdomain}-templated
      authorize URLs (see SCHEMA.md and _platform-changes.md).
"""

import base64
import binascii
import re
from typing import Any, Optional
from urllib.parse import urlsplit

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
)

SUBDOMAIN_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
LOCALE_RE = re.compile(r"^[a-z]{2,3}(-[a-z0-9]{2,8}){0,2}$")
MIME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+-]*/[A-Za-z0-9][A-Za-z0-9.+-]*$")
MAX_UPLOAD_BYTES = 2 * 1024 * 1024


class ZendeskAdapter:
    def __init__(self):
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "zendesk.get_me", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "zendesk.list_groups": self._list_groups,
            "zendesk.list_views": self._list_views,
            "zendesk.list_agents": self._list_agents,
            "zendesk.list_tickets": self._list_tickets,
            "zendesk.search_tickets": self._search_tickets,
            "zendesk.get_ticket": self._get_ticket,
            "zendesk.list_ticket_comments": self._list_ticket_comments,
            "zendesk.reply_ticket": self._reply_ticket,
            "zendesk.update_ticket": self._update_ticket,
            "zendesk.create_ticket": self._create_ticket,
            "zendesk.search_users": self._search_users,
            "zendesk.get_user": self._get_user,
            "zendesk.update_user": self._update_user,
            "zendesk.create_user": self._create_user,
            "zendesk.search_help_center": self._search_help_center,
            "zendesk.list_view_tickets": self._list_view_tickets,
            "zendesk.list_ticket_fields": self._list_ticket_fields,
            "zendesk.list_organizations": self._list_organizations,
            "zendesk.get_organization": self._get_organization,
            "zendesk.list_organization_tickets": self._list_organization_tickets,
            "zendesk.add_ticket_tags": self._add_ticket_tags,
            "zendesk.remove_ticket_tags": self._remove_ticket_tags,
            "zendesk.list_macros": self._list_macros,
            "zendesk.apply_macro": self._apply_macro,
            "zendesk.list_satisfaction_ratings": self._list_satisfaction_ratings,
            "zendesk.get_me": self._get_me,
            "zendesk.delete_ticket": self._delete_ticket,
            "zendesk.delete_many_tickets": self._delete_many_tickets,
            "zendesk.show_many_tickets": self._show_many_tickets,
            "zendesk.count_tickets": self._count_tickets,
            "zendesk.update_many_tickets": self._update_many_tickets,
            "zendesk.merge_tickets": self._merge_tickets,
            "zendesk.mark_ticket_spam": self._mark_ticket_spam,
            "zendesk.list_ticket_collaborators": self._list_ticket_collaborators,
            "zendesk.list_ticket_followers": self._list_ticket_followers,
            "zendesk.list_ticket_email_ccs": self._list_ticket_email_ccs,
            "zendesk.list_ticket_incidents": self._list_ticket_incidents,
            "zendesk.list_problem_tickets": self._list_problem_tickets,
            "zendesk.get_ticket_related": self._get_ticket_related,
            "zendesk.list_user_tickets": self._list_user_tickets,
            "zendesk.list_ticket_audits": self._list_ticket_audits,
            "zendesk.get_ticket_audit": self._get_ticket_audit,
            "zendesk.get_ticket_metrics": self._get_ticket_metrics,
            "zendesk.list_ticket_metrics": self._list_ticket_metrics,
            "zendesk.redact_comment_string": self._redact_comment_string,
            "zendesk.make_comment_private": self._make_comment_private,
            "zendesk.list_deleted_tickets": self._list_deleted_tickets,
            "zendesk.restore_deleted_ticket": self._restore_deleted_ticket,
            "zendesk.permanently_delete_ticket": self._permanently_delete_ticket,
            "zendesk.list_suspended_tickets": self._list_suspended_tickets,
            "zendesk.get_suspended_ticket": self._get_suspended_ticket,
            "zendesk.recover_suspended_ticket": self._recover_suspended_ticket,
            "zendesk.delete_suspended_ticket": self._delete_suspended_ticket,
            "zendesk.list_job_statuses": self._list_job_statuses,
            "zendesk.get_job_status": self._get_job_status,
            "zendesk.get_ticket_field": self._get_ticket_field,
            "zendesk.create_ticket_field": self._create_ticket_field,
            "zendesk.update_ticket_field": self._update_ticket_field,
            "zendesk.delete_ticket_field": self._delete_ticket_field,
            "zendesk.list_ticket_forms": self._list_ticket_forms,
            "zendesk.get_ticket_form": self._get_ticket_form,
            "zendesk.create_ticket_form": self._create_ticket_form,
            "zendesk.update_ticket_form": self._update_ticket_form,
            "zendesk.delete_ticket_form": self._delete_ticket_form,
            "zendesk.list_custom_statuses": self._list_custom_statuses,
            "zendesk.get_custom_status": self._get_custom_status,
            "zendesk.create_custom_status": self._create_custom_status,
            "zendesk.update_custom_status": self._update_custom_status,
            "zendesk.list_users": self._list_users,
            "zendesk.count_users": self._count_users,
            "zendesk.show_many_users": self._show_many_users,
            "zendesk.autocomplete_users": self._autocomplete_users,
            "zendesk.get_user_related": self._get_user_related,
            "zendesk.merge_users": self._merge_users,
            "zendesk.delete_user": self._delete_user,
            "zendesk.list_deleted_users": self._list_deleted_users,
            "zendesk.permanently_delete_user": self._permanently_delete_user,
            "zendesk.list_user_identities": self._list_user_identities,
            "zendesk.get_user_identity": self._get_user_identity,
            "zendesk.create_user_identity": self._create_user_identity,
            "zendesk.update_user_identity": self._update_user_identity,
            "zendesk.make_user_identity_primary": self._make_user_identity_primary,
            "zendesk.verify_user_identity": self._verify_user_identity,
            "zendesk.request_user_verification": self._request_user_verification,
            "zendesk.delete_user_identity": self._delete_user_identity,
            "zendesk.list_user_fields": self._list_user_fields,
            "zendesk.get_user_field": self._get_user_field,
            "zendesk.create_user_field": self._create_user_field,
            "zendesk.update_user_field": self._update_user_field,
            "zendesk.delete_user_field": self._delete_user_field,
            "zendesk.create_organization": self._create_organization,
            "zendesk.update_organization": self._update_organization,
            "zendesk.delete_organization": self._delete_organization,
            "zendesk.search_organizations": self._search_organizations,
            "zendesk.autocomplete_organizations": self._autocomplete_organizations,
            "zendesk.list_organization_users": self._list_organization_users,
            "zendesk.get_organization_related": self._get_organization_related,
            "zendesk.merge_organization": self._merge_organization,
            "zendesk.list_organization_merges": self._list_organization_merges,
            "zendesk.get_organization_merge": self._get_organization_merge,
            "zendesk.reorder_ticket_fields": self._reorder_ticket_fields,
            "zendesk.reorder_user_fields": self._reorder_user_fields,
            "zendesk.reorder_organization_fields": self._reorder_organization_fields,
            "zendesk.list_organization_memberships": self._list_organization_memberships,
            "zendesk.get_organization_membership": self._get_organization_membership,
            "zendesk.create_organization_membership": self._create_organization_membership,
            "zendesk.delete_organization_membership": self._delete_organization_membership,
            "zendesk.set_default_organization": self._set_default_organization,
            "zendesk.list_organization_fields": self._list_organization_fields,
            "zendesk.get_organization_field": self._get_organization_field,
            "zendesk.create_organization_field": self._create_organization_field,
            "zendesk.update_organization_field": self._update_organization_field,
            "zendesk.delete_organization_field": self._delete_organization_field,
            "zendesk.get_group": self._get_group,
            "zendesk.list_assignable_groups": self._list_assignable_groups,
            "zendesk.create_group": self._create_group,
            "zendesk.update_group": self._update_group,
            "zendesk.delete_group": self._delete_group,
            "zendesk.list_group_memberships": self._list_group_memberships,
            "zendesk.get_group_membership": self._get_group_membership,
            "zendesk.create_group_membership": self._create_group_membership,
            "zendesk.delete_group_membership": self._delete_group_membership,
            "zendesk.set_default_group": self._set_default_group,
            "zendesk.list_triggers": self._list_triggers,
            "zendesk.search_triggers": self._search_triggers,
            "zendesk.get_trigger": self._get_trigger,
            "zendesk.create_trigger": self._create_trigger,
            "zendesk.update_trigger": self._update_trigger,
            "zendesk.delete_trigger": self._delete_trigger,
            "zendesk.list_trigger_categories": self._list_trigger_categories,
            "zendesk.get_trigger_category": self._get_trigger_category,
            "zendesk.create_trigger_category": self._create_trigger_category,
            "zendesk.update_trigger_category": self._update_trigger_category,
            "zendesk.delete_trigger_category": self._delete_trigger_category,
            "zendesk.list_automations": self._list_automations,
            "zendesk.search_automations": self._search_automations,
            "zendesk.get_automation": self._get_automation,
            "zendesk.create_automation": self._create_automation,
            "zendesk.update_automation": self._update_automation,
            "zendesk.delete_automation": self._delete_automation,
            "zendesk.search_macros": self._search_macros,
            "zendesk.get_macro": self._get_macro,
            "zendesk.create_macro": self._create_macro,
            "zendesk.update_macro": self._update_macro,
            "zendesk.delete_macro": self._delete_macro,
            "zendesk.search_views": self._search_views,
            "zendesk.get_view": self._get_view,
            "zendesk.create_view": self._create_view,
            "zendesk.update_view": self._update_view,
            "zendesk.delete_view": self._delete_view,
            "zendesk.count_view_tickets": self._count_view_tickets,
            "zendesk.list_sla_policies": self._list_sla_policies,
            "zendesk.get_sla_policy": self._get_sla_policy,
            "zendesk.create_sla_policy": self._create_sla_policy,
            "zendesk.update_sla_policy": self._update_sla_policy,
            "zendesk.delete_sla_policy": self._delete_sla_policy,
            "zendesk.list_tags": self._list_tags,
            "zendesk.autocomplete_tags": self._autocomplete_tags,
            "zendesk.list_ticket_tags": self._list_ticket_tags,
            "zendesk.set_ticket_tags": self._set_ticket_tags,
            "zendesk.search_all": self._search_all,
            "zendesk.count_search_results": self._count_search_results,
            "zendesk.export_search_results": self._export_search_results,
            "zendesk.get_satisfaction_rating": self._get_satisfaction_rating,
            "zendesk.list_satisfaction_reasons": self._list_satisfaction_reasons,
            "zendesk.incremental_tickets": self._incremental_tickets,
            "zendesk.incremental_users": self._incremental_users,
            "zendesk.incremental_organizations": self._incremental_organizations,
            "zendesk.incremental_ticket_events": self._incremental_ticket_events,
            "zendesk.incremental_ticket_metric_events": self._incremental_ticket_metric_events,
            "zendesk.list_articles": self._list_articles,
            "zendesk.get_article": self._get_article,
            "zendesk.create_article": self._create_article,
            "zendesk.update_article": self._update_article,
            "zendesk.update_article_translation": self._update_article_translation,
            "zendesk.list_article_translations": self._list_article_translations,
            "zendesk.archive_article": self._archive_article,
            "zendesk.list_sections": self._list_sections,
            "zendesk.get_section": self._get_section,
            "zendesk.create_section": self._create_section,
            "zendesk.update_section": self._update_section,
            "zendesk.delete_section": self._delete_section,
            "zendesk.list_categories": self._list_categories,
            "zendesk.get_category": self._get_category,
            "zendesk.create_category": self._create_category,
            "zendesk.update_category": self._update_category,
            "zendesk.delete_category": self._delete_category,
            "zendesk.list_permission_groups": self._list_permission_groups,
            "zendesk.list_user_segments": self._list_user_segments,
            "zendesk.create_many_tickets": self._create_many_tickets,
            "zendesk.mark_many_tickets_spam": self._mark_many_tickets_spam,
            "zendesk.autocomplete_problems": self._autocomplete_problems,
            "zendesk.import_ticket": self._import_ticket,
            "zendesk.import_many_tickets": self._import_many_tickets,
            "zendesk.restore_many_deleted_tickets": self._restore_many_deleted_tickets,
            "zendesk.permanently_delete_many_tickets": self._permanently_delete_many_tickets,
            "zendesk.count_ticket_comments": self._count_ticket_comments,
            "zendesk.redact_comment_content": self._redact_comment_content,
            "zendesk.list_all_ticket_audits": self._list_all_ticket_audits,
            "zendesk.make_ticket_audit_private": self._make_ticket_audit_private,
            "zendesk.list_ticket_activities": self._list_ticket_activities,
            "zendesk.get_ticket_activity": self._get_ticket_activity,
            "zendesk.list_ticket_skips": self._list_ticket_skips,
            "zendesk.create_ticket_skip": self._create_ticket_skip,
            "zendesk.recover_many_suspended_tickets": self._recover_many_suspended_tickets,
            "zendesk.delete_many_suspended_tickets": self._delete_many_suspended_tickets,
            "zendesk.export_suspended_tickets": self._export_suspended_tickets,
            "zendesk.get_attachment": self._get_attachment,
            "zendesk.upload_attachment": self._upload_attachment,
            "zendesk.delete_upload": self._delete_upload,
            "zendesk.update_attachment_malware_override": self._update_attachment_malware_override,
            "zendesk.redact_attachment": self._redact_attachment,
            "zendesk.list_email_notifications": self._list_email_notifications,
            "zendesk.get_email_notification": self._get_email_notification,
            "zendesk.get_ticket_conversation_log": self._get_ticket_conversation_log,
            "zendesk.list_ticket_field_options": self._list_ticket_field_options,
            "zendesk.get_ticket_field_option": self._get_ticket_field_option,
            "zendesk.upsert_ticket_field_option": self._upsert_ticket_field_option,
            "zendesk.delete_ticket_field_option": self._delete_ticket_field_option,
            "zendesk.list_user_field_options": self._list_user_field_options,
            "zendesk.get_user_field_option": self._get_user_field_option,
            "zendesk.upsert_user_field_option": self._upsert_user_field_option,
            "zendesk.delete_user_field_option": self._delete_user_field_option,
            "zendesk.clone_ticket_form": self._clone_ticket_form,
            "zendesk.reorder_ticket_forms": self._reorder_ticket_forms,
            "zendesk.show_many_ticket_forms": self._show_many_ticket_forms,
            "zendesk.list_sharing_agreements": self._list_sharing_agreements,
            "zendesk.get_sharing_agreement": self._get_sharing_agreement,
            "zendesk.create_sharing_agreement": self._create_sharing_agreement,
            "zendesk.update_sharing_agreement": self._update_sharing_agreement,
            "zendesk.delete_sharing_agreement": self._delete_sharing_agreement,
            "zendesk.list_brands": self._list_brands,
            "zendesk.get_brand": self._get_brand,
            "zendesk.create_brand": self._create_brand,
            "zendesk.update_brand": self._update_brand,
            "zendesk.delete_brand": self._delete_brand,
            "zendesk.check_brand_host_mapping": self._check_brand_host_mapping,
            "zendesk.list_brand_agents": self._list_brand_agents,
            "zendesk.get_brand_agent": self._get_brand_agent,
            "zendesk.create_brand_agent": self._create_brand_agent,
            "zendesk.delete_brand_agent": self._delete_brand_agent,
            "zendesk.list_locales": self._list_locales,
            "zendesk.get_locale": self._get_locale,
            "zendesk.get_current_locale": self._get_current_locale,
            "zendesk.get_account_settings": self._get_account_settings,
            "zendesk.update_account_settings": self._update_account_settings,
            "zendesk.list_support_addresses": self._list_support_addresses,
            "zendesk.get_support_address": self._get_support_address,
            "zendesk.create_support_address": self._create_support_address,
            "zendesk.update_support_address": self._update_support_address,
            "zendesk.delete_support_address": self._delete_support_address,
            "zendesk.verify_support_address_forwarding": self._verify_support_address_forwarding,
            "zendesk.list_custom_roles": self._list_custom_roles,
            "zendesk.get_custom_role": self._get_custom_role,
            "zendesk.create_custom_role": self._create_custom_role,
            "zendesk.update_custom_role": self._update_custom_role,
            "zendesk.delete_custom_role": self._delete_custom_role,
            "zendesk.list_schedules": self._list_schedules,
            "zendesk.get_schedule": self._get_schedule,
            "zendesk.create_schedule": self._create_schedule,
            "zendesk.update_schedule": self._update_schedule,
            "zendesk.delete_schedule": self._delete_schedule,
            "zendesk.update_schedule_intervals": self._update_schedule_intervals,
            "zendesk.list_schedule_holidays": self._list_schedule_holidays,
            "zendesk.get_schedule_holiday": self._get_schedule_holiday,
            "zendesk.create_schedule_holiday": self._create_schedule_holiday,
            "zendesk.update_schedule_holiday": self._update_schedule_holiday,
            "zendesk.delete_schedule_holiday": self._delete_schedule_holiday,
            "zendesk.list_audit_logs": self._list_audit_logs,
            "zendesk.get_audit_log": self._get_audit_log,
            "zendesk.export_audit_logs": self._export_audit_logs,
            "zendesk.list_access_logs": self._list_access_logs,
            "zendesk.list_webhooks": self._list_webhooks,
            "zendesk.get_webhook": self._get_webhook,
            "zendesk.create_webhook": self._create_webhook,
            "zendesk.update_webhook": self._update_webhook,
            "zendesk.delete_webhook": self._delete_webhook,
            "zendesk.test_webhook": self._test_webhook,
            "zendesk.list_webhook_invocations": self._list_webhook_invocations,
            "zendesk.list_webhook_invocation_attempts": self._list_webhook_invocation_attempts,
            "zendesk.list_side_conversations": self._list_side_conversations,
            "zendesk.get_side_conversation": self._get_side_conversation,
            "zendesk.create_side_conversation": self._create_side_conversation,
            "zendesk.update_side_conversation": self._update_side_conversation,
            "zendesk.reply_side_conversation": self._reply_side_conversation,
            "zendesk.list_side_conversation_events": self._list_side_conversation_events,
            "zendesk.list_dynamic_content_items": self._list_dynamic_content_items,
            "zendesk.get_dynamic_content_item": self._get_dynamic_content_item,
            "zendesk.create_dynamic_content_item": self._create_dynamic_content_item,
            "zendesk.update_dynamic_content_item": self._update_dynamic_content_item,
            "zendesk.delete_dynamic_content_item": self._delete_dynamic_content_item,
            "zendesk.list_dynamic_content_variants": self._list_dynamic_content_variants,
            "zendesk.get_dynamic_content_variant": self._get_dynamic_content_variant,
            "zendesk.create_dynamic_content_variant": self._create_dynamic_content_variant,
            "zendesk.update_dynamic_content_variant": self._update_dynamic_content_variant,
            "zendesk.delete_dynamic_content_variant": self._delete_dynamic_content_variant,
            "zendesk.create_many_users": self._create_many_users,
            "zendesk.create_or_update_user": self._create_or_update_user,
            "zendesk.create_or_update_many_users": self._create_or_update_many_users,
            "zendesk.update_many_users": self._update_many_users,
            "zendesk.delete_many_users": self._delete_many_users,
            "zendesk.show_many_organizations": self._show_many_organizations,
            "zendesk.count_organizations": self._count_organizations,
            "zendesk.create_many_organizations": self._create_many_organizations,
            "zendesk.create_or_update_organization": self._create_or_update_organization,
            "zendesk.update_many_organizations": self._update_many_organizations,
            "zendesk.delete_many_organizations": self._delete_many_organizations,
            "zendesk.list_organization_subscriptions": self._list_organization_subscriptions,
            "zendesk.get_organization_subscription": self._get_organization_subscription,
            "zendesk.create_organization_subscription": self._create_organization_subscription,
            "zendesk.delete_organization_subscription": self._delete_organization_subscription,
            "zendesk.count_groups": self._count_groups,
            "zendesk.list_assignable_group_memberships": self._list_assignable_group_memberships,
            "zendesk.execute_view": self._execute_view,
            "zendesk.preview_view": self._preview_view,
            "zendesk.show_many_views": self._show_many_views,
            "zendesk.count_many_views": self._count_many_views,
            "zendesk.list_macro_categories": self._list_macro_categories,
            "zendesk.list_macro_actions": self._list_macro_actions,
            "zendesk.list_macro_definitions": self._list_macro_definitions,
            "zendesk.preview_macro": self._preview_macro,
            "zendesk.list_trigger_definitions": self._list_trigger_definitions,
            "zendesk.reorder_triggers": self._reorder_triggers,
            "zendesk.list_group_sla_policies": self._list_group_sla_policies,
            "zendesk.get_group_sla_policy": self._get_group_sla_policy,
            "zendesk.create_group_sla_policy": self._create_group_sla_policy,
            "zendesk.update_group_sla_policy": self._update_group_sla_policy,
            "zendesk.delete_group_sla_policy": self._delete_group_sla_policy,
            "zendesk.list_deletion_schedules": self._list_deletion_schedules,
            "zendesk.get_deletion_schedule": self._get_deletion_schedule,
            "zendesk.create_deletion_schedule": self._create_deletion_schedule,
            "zendesk.update_deletion_schedule": self._update_deletion_schedule,
            "zendesk.delete_deletion_schedule": self._delete_deletion_schedule,
            "zendesk.list_routing_attributes": self._list_routing_attributes,
            "zendesk.get_routing_attribute": self._get_routing_attribute,
            "zendesk.create_routing_attribute": self._create_routing_attribute,
            "zendesk.update_routing_attribute": self._update_routing_attribute,
            "zendesk.delete_routing_attribute": self._delete_routing_attribute,
            "zendesk.list_routing_attribute_definitions": self._list_routing_attribute_definitions,
            "zendesk.list_routing_attribute_values": self._list_routing_attribute_values,
            "zendesk.get_routing_attribute_value": self._get_routing_attribute_value,
            "zendesk.create_routing_attribute_value": self._create_routing_attribute_value,
            "zendesk.update_routing_attribute_value": self._update_routing_attribute_value,
            "zendesk.delete_routing_attribute_value": self._delete_routing_attribute_value,
            "zendesk.list_routing_instance_values": self._list_routing_instance_values,
            "zendesk.set_routing_instance_values": self._set_routing_instance_values,
            "zendesk.list_workspaces": self._list_workspaces,
            "zendesk.get_workspace": self._get_workspace,
            "zendesk.create_workspace": self._create_workspace,
            "zendesk.update_workspace": self._update_workspace,
            "zendesk.delete_workspace": self._delete_workspace,
            "zendesk.delete_many_workspaces": self._delete_many_workspaces,
            "zendesk.reorder_workspaces": self._reorder_workspaces,
            "zendesk.list_bookmarks": self._list_bookmarks,
            "zendesk.create_bookmark": self._create_bookmark,
            "zendesk.delete_bookmark": self._delete_bookmark,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- HTTP plumbing --------------------------------------------------------

    def _http(self, credentials: dict) -> tuple[HTTPClient, tuple[str, str], dict]:
        subdomain = (credentials.get("subdomain") or "").strip().lower()
        email = (credentials.get("email") or "").strip()
        token = credentials.get("api_token")
        if not subdomain:
            raise ExecutionError(BAD_REQUEST, "missing subdomain in credentials")
        if not SUBDOMAIN_RE.match(subdomain):
            raise ExecutionError(
                BAD_REQUEST,
                "invalid subdomain: expected lowercase alphanumeric/hyphen, e.g. 'acme'",
            )
        if not email:
            raise ExecutionError(BAD_REQUEST, "missing email in credentials")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing api_token in credentials")
        base_url = f"https://{subdomain}.zendesk.com"
        # HTTP Basic: {email}/token : {api_token} — the trailing "/token"
        # tells Zendesk to treat password as an API token.
        auth = (f"{email}/token", token)
        headers = {"Accept": "application/json"}
        return self._http_factory(base_url), auth, headers

    def _json_headers(self, headers: dict) -> dict:
        return {**headers, "Content-Type": "application/json"}

    def _get(
        self,
        credentials: dict,
        path: str,
        query: Optional[list[tuple[str, str]]] = None,
    ) -> dict:
        http, auth, h = self._http(credentials)
        return http.get_json(path, params=query or None, auth=auth, headers=h) or {}

    def _send(
        self,
        credentials: dict,
        method: str,
        path: str,
        body: Optional[dict] = None,
        query: Optional[list[tuple[str, str]]] = None,
    ) -> dict:
        http, auth, h = self._http(credentials)
        resp = http.request(
            method,
            path,
            json=body,
            params=query or None,
            auth=auth,
            headers=self._json_headers(h),
        )
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json() or {}

    def _show(self, credentials: dict, path: str, key: str, shape) -> dict:
        resp = self._get(credentials, path)
        return {key: shape(resp.get(key))}

    def _write_one(
        self,
        credentials: dict,
        method: str,
        path: str,
        key: str,
        payload: dict,
        shape,
    ) -> dict:
        resp = self._send(credentials, method, path, body={key: payload})
        return {key: shape(resp.get(key))}

    def _destroy(
        self, params: dict, credentials: dict, path: str, id_name: str, action: str
    ) -> dict:
        _require_confirm(params, action)
        self._send(credentials, "DELETE", path)
        return {"deleted": True, id_name: str(params[id_name])}

    # -- Resolver feeds -------------------------------------------------------

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        http, auth, h = self._http(credentials)
        query = _page_query(params)
        resp = http.get_json("/api/v2/groups.json", params=query, auth=auth, headers=h)
        return {
            "groups": [
                {
                    "id": _id_str(g.get("id")),
                    "name": g.get("name"),
                    "description": g.get("description"),
                    "default": g.get("default"),
                }
                for g in (resp.get("groups") or [])
            ],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _list_views(self, params: dict, credentials: dict) -> dict:
        http, auth, h = self._http(credentials)
        active = params.get("active")
        query: list[tuple[str, str]] = []
        if active is not None:
            query.append(("active", "true" if active else "false"))
        resp = http.get_json(
            "/api/v2/views.json", params=query or None, auth=auth, headers=h
        )
        return {
            "views": [
                {
                    "id": _id_str(v.get("id")),
                    "title": v.get("title"),
                    "active": v.get("active"),
                    "position": v.get("position"),
                }
                for v in (resp.get("views") or [])
            ]
        }

    def _list_agents(self, params: dict, credentials: dict) -> dict:
        http, auth, h = self._http(credentials)
        query: list[tuple[str, str]] = [("role[]", "agent"), ("role[]", "admin")]
        query.extend(_page_query(params))
        resp = http.get_json("/api/v2/users.json", params=query, auth=auth, headers=h)
        return {
            "users": [_strip_user(u) for u in (resp.get("users") or [])],
            "meta": _strip_meta(resp.get("meta")),
        }

    # -- Tickets: read --------------------------------------------------------

    def _list_tickets(self, params: dict, credentials: dict) -> dict:
        http, auth, h = self._http(credentials)
        view_id = _path_id(params, "view_id") if params.get("view_id") else None
        path = (
            f"/api/v2/views/{view_id}/tickets.json"
            if view_id
            else "/api/v2/tickets.json"
        )
        query: list[tuple[str, str]] = []
        sort_by = params.get("sort_by")
        if sort_by:
            query.append(("sort_by", sort_by))
        sort_order = params.get("sort_order")
        if sort_order:
            query.append(("sort_order", sort_order))
        query.extend(_page_query(params, default_size=50))
        if params.get("page[after]"):
            query.append(("page[after]", params["page[after]"]))
        resp = http.get_json(path, params=query, auth=auth, headers=h)
        return {
            "tickets": [_strip_ticket(t) for t in (resp.get("tickets") or [])],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _search_tickets(self, params: dict, credentials: dict) -> dict:
        query_str = _required(params, "query")
        # Zendesk Search returns mixed-type results unless ``type:ticket`` is
        # in the query; auto-append for safety so the caller's "results" are
        # actually tickets.
        if "type:" not in query_str:
            query_str = f"type:ticket {query_str}".strip()
        http, auth, h = self._http(credentials)
        per_page = _clamp(params.get("per_page", 50), 1, 100)
        api_query: list[tuple[str, str]] = [
            ("query", query_str),
            ("per_page", str(per_page)),
        ]
        if params.get("sort_by"):
            api_query.append(("sort_by", params["sort_by"]))
        if params.get("sort_order"):
            api_query.append(("sort_order", params["sort_order"]))
        resp = http.get_json(
            "/api/v2/search.json", params=api_query, auth=auth, headers=h
        )
        return {
            "results": [_strip_ticket(t) for t in (resp.get("results") or [])],
            "count": resp.get("count"),
            "next_page": resp.get("next_page"),
        }

    def _get_ticket(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        http, auth, h = self._http(credentials)
        resp = http.get_json(
            f"/api/v2/tickets/{ticket_id}.json",
            params=[("include", "users,groups")],
            auth=auth,
            headers=h,
        )
        return {
            "ticket": _strip_ticket(resp.get("ticket"), include_full=True),
            "users": [_strip_user(u) for u in (resp.get("users") or [])],
            "groups": [
                {"id": _id_str(g.get("id")), "name": g.get("name")}
                for g in (resp.get("groups") or [])
            ],
        }

    def _list_ticket_comments(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        http, auth, h = self._http(credentials)
        query: list[tuple[str, str]] = []
        if params.get("include_inline_images") is not None:
            query.append(
                (
                    "include_inline_images",
                    "true" if params["include_inline_images"] else "false",
                )
            )
        sort_order = params.get("sort_order")
        if sort_order:
            query.append(("sort_order", sort_order))
        resp = http.get_json(
            f"/api/v2/tickets/{ticket_id}/comments.json",
            params=query or None,
            auth=auth,
            headers=h,
        )
        return {
            "comments": [_strip_comment(c) for c in (resp.get("comments") or [])],
            "meta": _strip_meta(resp.get("meta")),
        }

    # -- Tickets: writes ------------------------------------------------------

    def _reply_ticket(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        body_text = params.get("body")
        html_body = params.get("html_body")
        if not body_text and not html_body:
            raise ExecutionError(BAD_REQUEST, "either body or html_body is required")
        comment: dict[str, Any] = {"public": bool(params.get("public", True))}
        if body_text:
            comment["body"] = body_text
        if html_body:
            comment["html_body"] = html_body
        if params.get("author_id"):
            comment["author_id"] = _int_id(params["author_id"], "author_id")
        if params.get("uploads"):
            comment["uploads"] = _upload_tokens(params["uploads"])
        http, auth, h = self._http(credentials)
        payload = {"ticket": {"comment": comment}}
        resp = http.put(
            f"/api/v2/tickets/{ticket_id}.json",
            json=payload,
            auth=auth,
            headers=self._json_headers(h),
        ).json()
        return {
            "ticket": _strip_ticket(resp.get("ticket"), include_full=True),
            "audit": _strip_audit(resp.get("audit")),
        }

    def _update_ticket(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        ticket: dict[str, Any] = {}
        for k in ("status", "priority", "type", "subject"):
            if params.get(k) is not None:
                ticket[k] = params[k]
        if params.get("assignee_id") is not None:
            ticket["assignee_id"] = _int_id(params["assignee_id"], "assignee_id")
        if params.get("group_id") is not None:
            ticket["group_id"] = _int_id(params["group_id"], "group_id")
        if params.get("tags") is not None:
            ticket["tags"] = list(params["tags"])
        if params.get("additional_tags") is not None:
            ticket["additional_tags"] = list(params["additional_tags"])
        if params.get("remove_tags") is not None:
            ticket["remove_tags"] = list(params["remove_tags"])
        if params.get("custom_fields") is not None:
            ticket["custom_fields"] = list(params["custom_fields"])
        if not ticket:
            raise ExecutionError(
                BAD_REQUEST, "update_ticket requires at least one field to change"
            )
        # Closed tickets are immutable in Zendesk — make sure the agent sees
        # the same error shape we'd otherwise get from a 422.
        if ticket.get("status") == "closed":
            # Per spec provider notes: closed is terminal. We don't block the
            # call (the operator may be migrating data), but surface a note.
            pass
        http, auth, h = self._http(credentials)
        resp = http.put(
            f"/api/v2/tickets/{ticket_id}.json",
            json={"ticket": ticket},
            auth=auth,
            headers=self._json_headers(h),
        ).json()
        return {"ticket": _strip_ticket(resp.get("ticket"), include_full=True)}

    def _create_ticket(self, params: dict, credentials: dict) -> dict:
        subject = _required(params, "subject")
        comment_in = _required(params, "comment")
        if not isinstance(comment_in, dict) or not comment_in.get("body"):
            raise ExecutionError(
                BAD_REQUEST, "comment.body is required when creating a ticket"
            )
        comment: dict[str, Any] = {
            "body": comment_in["body"],
            "public": bool(comment_in.get("public", True)),
        }
        if comment_in.get("html_body"):
            comment["html_body"] = comment_in["html_body"]
        if comment_in.get("uploads"):
            comment["uploads"] = _upload_tokens(comment_in["uploads"])
        ticket: dict[str, Any] = {"subject": subject, "comment": comment}
        if params.get("requester_id") is not None:
            ticket["requester_id"] = _int_id(params["requester_id"], "requester_id")
        if params.get("requester") is not None:
            req = params["requester"]
            if not isinstance(req, dict) or not req.get("email") or not req.get("name"):
                raise ExecutionError(
                    BAD_REQUEST,
                    "requester must include both 'name' and 'email'",
                )
            ticket["requester"] = {"name": req["name"], "email": req["email"]}
        if params.get("assignee_id") is not None:
            ticket["assignee_id"] = _int_id(params["assignee_id"], "assignee_id")
        if params.get("group_id") is not None:
            ticket["group_id"] = _int_id(params["group_id"], "group_id")
        for k in ("priority", "type"):
            if params.get(k) is not None:
                ticket[k] = params[k]
        if params.get("tags") is not None:
            ticket["tags"] = list(params["tags"])
        http, auth, h = self._http(credentials)
        resp = http.post(
            "/api/v2/tickets.json",
            json={"ticket": ticket},
            auth=auth,
            headers=self._json_headers(h),
        ).json()
        return {"ticket": _strip_ticket(resp.get("ticket"), include_full=True)}

    # -- Users ----------------------------------------------------------------

    def _search_users(self, params: dict, credentials: dict) -> dict:
        query = params.get("query")
        external_id = params.get("external_id")
        if not query and not external_id:
            raise ExecutionError(
                BAD_REQUEST, "either 'query' or 'external_id' is required"
            )
        http, auth, h = self._http(credentials)
        api_query: list[tuple[str, str]] = []
        if query:
            api_query.append(("query", query))
        if external_id:
            api_query.append(("external_id", external_id))
        per_page = _clamp(params.get("per_page", 50), 1, 100)
        api_query.append(("per_page", str(per_page)))
        resp = http.get_json(
            "/api/v2/users/search.json", params=api_query, auth=auth, headers=h
        )
        return {
            "users": [_strip_user(u) for u in (resp.get("users") or [])],
            "count": resp.get("count"),
        }

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = _path_id(params, "user_id")
        http, auth, h = self._http(credentials)
        resp = http.get_json(f"/api/v2/users/{user_id}.json", auth=auth, headers=h)
        return {"user": _strip_user(resp.get("user"), include_full=True)}

    def _update_user(self, params: dict, credentials: dict) -> dict:
        user_id = _path_id(params, "user_id")
        user: dict[str, Any] = {}
        for k in ("name", "email", "phone", "external_id", "details", "notes"):
            if params.get(k) is not None:
                user[k] = params[k]
        if params.get("organization_id") is not None:
            user["organization_id"] = _int_id(
                params["organization_id"], "organization_id"
            )
        if params.get("tags") is not None:
            user["tags"] = list(params["tags"])
        if params.get("user_fields") is not None:
            user["user_fields"] = dict(params["user_fields"])
        if not user:
            raise ExecutionError(
                BAD_REQUEST, "update_user requires at least one field to change"
            )
        http, auth, h = self._http(credentials)
        resp = http.put(
            f"/api/v2/users/{user_id}.json",
            json={"user": user},
            auth=auth,
            headers=self._json_headers(h),
        ).json()
        return {"user": _strip_user(resp.get("user"), include_full=True)}

    def _create_user(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        email = _required(params, "email")
        user: dict[str, Any] = {
            "name": name,
            "email": email,
            "role": params.get("role", "end-user"),
            "verified": bool(params.get("verified", False)),
        }
        for k in ("phone", "external_id"):
            if params.get(k) is not None:
                user[k] = params[k]
        if params.get("tags") is not None:
            user["tags"] = list(params["tags"])
        http, auth, h = self._http(credentials)
        resp = http.post(
            "/api/v2/users.json",
            json={"user": user},
            auth=auth,
            headers=self._json_headers(h),
        ).json()
        return {"user": _strip_user(resp.get("user"), include_full=True)}

    # -- Help Center ----------------------------------------------------------

    def _search_help_center(self, params: dict, credentials: dict) -> dict:
        query = _required(params, "query")
        http, auth, h = self._http(credentials)
        api_query: list[tuple[str, str]] = [("query", query)]
        if params.get("locale"):
            api_query.append(("locale", params["locale"]))
        per_page = _clamp(params.get("per_page", 25), 1, 100)
        api_query.append(("per_page", str(per_page)))
        resp = http.get_json(
            "/api/v2/help_center/articles/search.json",
            params=api_query,
            auth=auth,
            headers=h,
        )
        return {
            "results": [
                {
                    "id": _id_str(a.get("id")),
                    "title": a.get("title"),
                    "html_url": a.get("html_url"),
                    "snippet": a.get("snippet"),
                    "section_id": _id_str(a.get("section_id")),
                    "locale": a.get("locale"),
                    "label_names": a.get("label_names") or [],
                }
                for a in (resp.get("results") or [])
            ],
            "count": resp.get("count"),
        }

    # -- Views ----------------------------------------------------------------

    def _list_view_tickets(self, params: dict, credentials: dict) -> dict:
        view_id = _path_id(params, "view_id")
        http, auth, h = self._http(credentials)
        query = _page_query(params, default_size=50)
        if params.get("page[after]"):
            query.append(("page[after]", params["page[after]"]))
        resp = http.get_json(
            f"/api/v2/views/{view_id}/tickets.json",
            params=query,
            auth=auth,
            headers=h,
        )
        return {
            "tickets": [_strip_ticket(t) for t in (resp.get("tickets") or [])],
            "meta": _strip_meta(resp.get("meta")),
        }

    # -- Ticket fields --------------------------------------------------------

    def _list_ticket_fields(self, params: dict, credentials: dict) -> dict:
        http, auth, h = self._http(credentials)
        query: list[tuple[str, str]] = []
        if params.get("locale"):
            query.append(("locale", params["locale"]))
        resp = http.get_json(
            "/api/v2/ticket_fields.json",
            params=query or None,
            auth=auth,
            headers=h,
        )
        return {
            "ticket_fields": [
                {
                    "id": _id_str(f.get("id")),
                    "type": f.get("type"),
                    "title": f.get("title"),
                    "description": f.get("description"),
                    "required": f.get("required"),
                    "active": f.get("active"),
                    "custom_field_options": [
                        {
                            "id": _id_str(o.get("id")),
                            "name": o.get("name"),
                            "value": o.get("value"),
                        }
                        for o in (f.get("custom_field_options") or [])
                        if isinstance(o, dict)
                    ],
                }
                for f in (resp.get("ticket_fields") or [])
            ],
            "meta": _strip_meta(resp.get("meta")),
        }

    # -- Organizations --------------------------------------------------------

    def _list_organizations(self, params: dict, credentials: dict) -> dict:
        http, auth, h = self._http(credentials)
        query = _page_query(params)
        if params.get("page[after]"):
            query.append(("page[after]", params["page[after]"]))
        resp = http.get_json(
            "/api/v2/organizations.json", params=query, auth=auth, headers=h
        )
        return {
            "organizations": [
                _strip_organization(o) for o in (resp.get("organizations") or [])
            ],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_organization(self, params: dict, credentials: dict) -> dict:
        org_id = _path_id(params, "organization_id")
        http, auth, h = self._http(credentials)
        resp = http.get_json(
            f"/api/v2/organizations/{org_id}.json", auth=auth, headers=h
        )
        return {
            "organization": _strip_organization(
                resp.get("organization"), include_full=True
            )
        }

    def _list_organization_tickets(self, params: dict, credentials: dict) -> dict:
        org_id = _path_id(params, "organization_id")
        http, auth, h = self._http(credentials)
        query = _page_query(params, default_size=50)
        if params.get("page[after]"):
            query.append(("page[after]", params["page[after]"]))
        resp = http.get_json(
            f"/api/v2/organizations/{org_id}/tickets.json",
            params=query,
            auth=auth,
            headers=h,
        )
        return {
            "tickets": [_strip_ticket(t) for t in (resp.get("tickets") or [])],
            "meta": _strip_meta(resp.get("meta")),
        }

    # -- Tag delta ------------------------------------------------------------

    def _add_ticket_tags(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        tags = _required(params, "tags")
        if not isinstance(tags, list) or not tags:
            raise ExecutionError(BAD_REQUEST, "tags must be a non-empty array")
        http, auth, h = self._http(credentials)
        resp = http.put(
            f"/api/v2/tickets/{ticket_id}/tags.json",
            json={"tags": list(tags)},
            auth=auth,
            headers=self._json_headers(h),
        ).json()
        return {"tags": list(resp.get("tags") or [])}

    def _remove_ticket_tags(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        tags = _required(params, "tags")
        if not isinstance(tags, list) or not tags:
            raise ExecutionError(BAD_REQUEST, "tags must be a non-empty array")
        http, auth, h = self._http(credentials)
        resp = http.delete(
            f"/api/v2/tickets/{ticket_id}/tags.json",
            json={"tags": list(tags)},
            auth=auth,
            headers=self._json_headers(h),
        )
        body = resp.json() if hasattr(resp, "json") and resp.status_code != 204 else {}
        return {"tags": list(body.get("tags") or [])}

    # -- Macros ---------------------------------------------------------------

    def _list_macros(self, params: dict, credentials: dict) -> dict:
        http, auth, h = self._http(credentials)
        query = _page_query(params)
        if params.get("access"):
            query.append(("access", params["access"]))
        if params.get("active") is not None:
            query.append(("active", "true" if params["active"] else "false"))
        if params.get("category"):
            query.append(("category", params["category"]))
        if params.get("group_id"):
            query.append(("group_id", str(_int_id(params["group_id"], "group_id"))))
        if params.get("page[after]"):
            query.append(("page[after]", params["page[after]"]))
        resp = http.get_json("/api/v2/macros.json", params=query, auth=auth, headers=h)
        return {
            "macros": [
                {
                    "id": _id_str(m.get("id")),
                    "title": m.get("title"),
                    "description": m.get("description"),
                    "active": m.get("active"),
                    "restriction": m.get("restriction"),
                    "actions": m.get("actions") or [],
                    "created_at": m.get("created_at"),
                    "updated_at": m.get("updated_at"),
                }
                for m in (resp.get("macros") or [])
            ],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _apply_macro(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        macro_id = _path_id(params, "macro_id")
        http, auth, h = self._http(credentials)
        resp = http.get_json(
            f"/api/v2/tickets/{ticket_id}/macros/{macro_id}/apply.json",
            auth=auth,
            headers=h,
        )
        result = resp.get("result") or {}
        return {
            "result": {
                "ticket": _strip_ticket(result.get("ticket"), include_full=True),
            }
        }

    # -- Satisfaction ---------------------------------------------------------

    def _list_satisfaction_ratings(self, params: dict, credentials: dict) -> dict:
        http, auth, h = self._http(credentials)
        query = _page_query(params)
        if params.get("score"):
            query.append(("score", params["score"]))
        if params.get("start_time") is not None:
            query.append(
                ("start_time", str(_int_param(params["start_time"], "start_time")))
            )
        if params.get("end_time") is not None:
            query.append(("end_time", str(_int_param(params["end_time"], "end_time"))))
        if params.get("page[after]"):
            query.append(("page[after]", params["page[after]"]))
        resp = http.get_json(
            "/api/v2/satisfaction_ratings.json",
            params=query,
            auth=auth,
            headers=h,
        )
        return {
            "satisfaction_ratings": [
                {
                    "id": _id_str(r.get("id")),
                    "ticket_id": _id_str(r.get("ticket_id")),
                    "score": r.get("score"),
                    "comment": r.get("comment"),
                    "reason": r.get("reason"),
                    "requester_id": _id_str(r.get("requester_id")),
                    "assignee_id": _id_str(r.get("assignee_id")),
                    "group_id": _id_str(r.get("group_id")),
                    "created_at": r.get("created_at"),
                    "updated_at": r.get("updated_at"),
                }
                for r in (resp.get("satisfaction_ratings") or [])
            ],
            "meta": _strip_meta(resp.get("meta")),
        }

    # -- Identity -------------------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        http, auth, h = self._http(credentials)
        resp = http.get_json("/api/v2/users/me.json", auth=auth, headers=h)
        user = resp.get("user") or {}
        # /users/me does not echo the API token (Zendesk's token is HTTP-Basic
        # only; the user record carries no credential material). No scrub
        # needed — we still strip down to a documented set of fields so any
        # future Zendesk addition to the user payload doesn't silently leak.
        subdomain = (credentials.get("subdomain") or "").strip().lower()
        return {
            "user": {
                "id": _id_str(user.get("id")),
                "name": user.get("name"),
                "email": user.get("email"),
                "role": user.get("role"),
                "subdomain": subdomain,
            }
        }

    # -- Tickets: lifecycle ---------------------------------------------------

    def _delete_ticket(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        _require_confirm(params, "delete this ticket")
        self._send(credentials, "DELETE", f"/api/v2/tickets/{ticket_id}.json")
        return {"deleted": True, "ticket_id": ticket_id}

    def _delete_many_tickets(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "ticket_ids")
        _require_confirm(params, "delete these tickets")
        resp = self._send(
            credentials,
            "DELETE",
            "/api/v2/tickets/destroy_many.json",
            query=[("ids", ids)],
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    def _show_many_tickets(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "ticket_ids")
        resp = self._get(credentials, "/api/v2/tickets/show_many.json", [("ids", ids)])
        return {
            "tickets": [
                _strip_ticket(t, include_full=True) for t in (resp.get("tickets") or [])
            ]
        }

    def _count_tickets(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, "/api/v2/tickets/count.json")
        return {"count": _pick(resp.get("count"), ("value", "refreshed_at"))}

    def _update_many_tickets(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "ticket_ids")
        ticket = _body(
            params,
            plain=("status", "priority", "type", "additional_tags", "remove_tags"),
            ids=("assignee_id", "group_id"),
        )
        if not ticket:
            raise ExecutionError(
                BAD_REQUEST, "update_many_tickets requires at least one field to change"
            )
        resp = self._send(
            credentials,
            "PUT",
            "/api/v2/tickets/update_many.json",
            body={"ticket": ticket},
            query=[("ids", ids)],
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    def _merge_tickets(self, params: dict, credentials: dict) -> dict:
        target_id = _path_id(params, "target_ticket_id")
        ids = _id_csv(params, "source_ticket_ids", max_items=5)
        _require_confirm(params, "merge these tickets")
        body: dict[str, Any] = {"ids": [int(i) for i in ids.split(",")]}
        body.update(
            _body(
                params,
                plain=(
                    "target_comment",
                    "source_comment",
                    "target_comment_is_public",
                    "source_comment_is_public",
                ),
            )
        )
        resp = self._send(
            credentials, "POST", f"/api/v2/tickets/{target_id}/merge.json", body=body
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    def _mark_ticket_spam(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        self._send(credentials, "PUT", f"/api/v2/tickets/{ticket_id}/mark_as_spam.json")
        return {"marked_as_spam": True, "ticket_id": ticket_id}

    # -- Tickets: people and relationships ------------------------------------

    def _ticket_users(self, params: dict, credentials: dict, relation: str) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        resp = self._get(credentials, f"/api/v2/tickets/{ticket_id}/{relation}.json")
        return {"users": [_strip_user(u) for u in (resp.get("users") or [])]}

    def _list_ticket_collaborators(self, params: dict, credentials: dict) -> dict:
        return self._ticket_users(params, credentials, "collaborators")

    def _list_ticket_followers(self, params: dict, credentials: dict) -> dict:
        return self._ticket_users(params, credentials, "followers")

    def _list_ticket_email_ccs(self, params: dict, credentials: dict) -> dict:
        return self._ticket_users(params, credentials, "email_ccs")

    def _list_ticket_incidents(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        resp = self._get(
            credentials,
            f"/api/v2/tickets/{ticket_id}/incidents.json",
            _cursor_query(params),
        )
        return {
            "tickets": [_strip_ticket(t) for t in (resp.get("tickets") or [])],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _list_problem_tickets(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, "/api/v2/problems.json", _cursor_query(params))
        return {
            "tickets": [_strip_ticket(t) for t in (resp.get("tickets") or [])],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_ticket_related(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        resp = self._get(credentials, f"/api/v2/tickets/{ticket_id}/related.json")
        return {"ticket_related": _pick(resp.get("ticket_related"), _RELATED_FIELDS)}

    def _list_user_tickets(self, params: dict, credentials: dict) -> dict:
        user_id = _path_id(params, "user_id")
        relation = params.get("relation") or "requested"
        if relation not in ("requested", "ccd", "followed", "assigned"):
            raise ExecutionError(BAD_REQUEST, f"unsupported relation: {relation}")
        resp = self._get(
            credentials,
            f"/api/v2/users/{user_id}/tickets/{relation}.json",
            _cursor_query(params, default_size=50),
        )
        return {
            "tickets": [_strip_ticket(t) for t in (resp.get("tickets") or [])],
            "meta": _strip_meta(resp.get("meta")),
        }

    # -- Tickets: audits, metrics, comments -----------------------------------

    def _list_ticket_audits(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        resp = self._get(
            credentials,
            f"/api/v2/tickets/{ticket_id}/audits.json",
            _cursor_query(params),
        )
        return {
            "audits": [_strip_audit_full(a) for a in (resp.get("audits") or [])],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_ticket_audit(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        audit_id = _path_id(params, "audit_id")
        resp = self._get(
            credentials, f"/api/v2/tickets/{ticket_id}/audits/{audit_id}.json"
        )
        return {"audit": _strip_audit_full(resp.get("audit"))}

    def _get_ticket_metrics(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        resp = self._get(credentials, f"/api/v2/tickets/{ticket_id}/metrics.json")
        return {"ticket_metric": _pick(resp.get("ticket_metric"), _METRIC_FIELDS)}

    def _list_ticket_metrics(self, params: dict, credentials: dict) -> dict:
        resp = self._get(
            credentials, "/api/v2/ticket_metrics.json", _cursor_query(params)
        )
        return {
            "ticket_metrics": _pick_all(resp.get("ticket_metrics"), _METRIC_FIELDS),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _redact_comment_string(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        comment_id = _path_id(params, "comment_id")
        text = _required(params, "text")
        _require_confirm(params, "permanently redact this text")
        resp = self._send(
            credentials,
            "PUT",
            f"/api/v2/tickets/{ticket_id}/comments/{comment_id}/redact.json",
            body={"text": text},
        )
        comment = resp.get("comment")
        return {
            "comment": _strip_comment(comment) if isinstance(comment, dict) else None
        }

    def _make_comment_private(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        comment_id = _path_id(params, "comment_id")
        self._send(
            credentials,
            "PUT",
            f"/api/v2/tickets/{ticket_id}/comments/{comment_id}/make_private.json",
        )
        return {"made_private": True, "comment_id": comment_id}

    # -- Tickets: deleted and suspended ---------------------------------------

    def _list_deleted_tickets(self, params: dict, credentials: dict) -> dict:
        query = _cursor_query(params)
        if params.get("sort_by"):
            query.append(("sort_by", params["sort_by"]))
        if params.get("sort_order"):
            query.append(("sort_order", params["sort_order"]))
        resp = self._get(credentials, "/api/v2/deleted_tickets.json", query)
        return {
            "deleted_tickets": [
                _strip_deleted_ticket(t) for t in (resp.get("deleted_tickets") or [])
            ],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _restore_deleted_ticket(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        self._send(
            credentials, "PUT", f"/api/v2/deleted_tickets/{ticket_id}/restore.json"
        )
        return {"restored": True, "ticket_id": ticket_id}

    def _permanently_delete_ticket(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        _require_confirm(params, "permanently delete this ticket")
        resp = self._send(
            credentials, "DELETE", f"/api/v2/deleted_tickets/{ticket_id}.json"
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    def _list_suspended_tickets(self, params: dict, credentials: dict) -> dict:
        query = _cursor_query(params)
        if params.get("sort_by"):
            query.append(("sort_by", params["sort_by"]))
        if params.get("sort_order"):
            query.append(("sort_order", params["sort_order"]))
        resp = self._get(credentials, "/api/v2/suspended_tickets.json", query)
        return {
            "suspended_tickets": _pick_all(
                resp.get("suspended_tickets"), _SUSPENDED_FIELDS
            ),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_suspended_ticket(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "suspended_ticket_id")
        resp = self._get(credentials, f"/api/v2/suspended_tickets/{sid}.json")
        return {
            "suspended_ticket": _pick(resp.get("suspended_ticket"), _SUSPENDED_FIELDS)
        }

    def _recover_suspended_ticket(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "suspended_ticket_id")
        resp = self._send(
            credentials, "PUT", f"/api/v2/suspended_tickets/{sid}/recover.json"
        )
        return {"ticket": _strip_ticket(resp.get("ticket"), include_full=True)}

    def _delete_suspended_ticket(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "suspended_ticket_id")
        _require_confirm(params, "delete this suspended ticket")
        self._send(credentials, "DELETE", f"/api/v2/suspended_tickets/{sid}.json")
        return {"deleted": True, "suspended_ticket_id": sid}

    # -- Job statuses ---------------------------------------------------------

    def _list_job_statuses(self, params: dict, credentials: dict) -> dict:
        resp = self._get(
            credentials, "/api/v2/job_statuses.json", _cursor_query(params)
        )
        return {
            "job_statuses": [
                _strip_job_status(j) for j in (resp.get("job_statuses") or [])
            ],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_job_status(self, params: dict, credentials: dict) -> dict:
        job_id = _path_token(params, "job_status_id")
        resp = self._get(credentials, f"/api/v2/job_statuses/{job_id}.json")
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    # -- Ticket fields, forms and statuses ------------------------------------

    def _get_ticket_field(self, params: dict, credentials: dict) -> dict:
        fid = _path_id(params, "ticket_field_id")
        return self._show(
            credentials,
            f"/api/v2/ticket_fields/{fid}.json",
            "ticket_field",
            _strip_ticket_field,
        )

    def _create_ticket_field(self, params: dict, credentials: dict) -> dict:
        payload = {
            "type": _required(params, "type"),
            "title": _required(params, "title"),
        }
        payload.update(_ticket_field_body(params))
        return self._write_one(
            credentials,
            "POST",
            "/api/v2/ticket_fields.json",
            "ticket_field",
            payload,
            _strip_ticket_field,
        )

    def _update_ticket_field(self, params: dict, credentials: dict) -> dict:
        fid = _path_id(params, "ticket_field_id")
        payload = _ticket_field_body(params)
        if params.get("title") is not None:
            payload["title"] = params["title"]
        _require_changes(payload, "update_ticket_field")
        return self._write_one(
            credentials,
            "PUT",
            f"/api/v2/ticket_fields/{fid}.json",
            "ticket_field",
            payload,
            _strip_ticket_field,
        )

    def _delete_ticket_field(self, params: dict, credentials: dict) -> dict:
        fid = _path_id(params, "ticket_field_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/ticket_fields/{fid}.json",
            "ticket_field_id",
            "delete this ticket field",
        )

    def _list_ticket_forms(self, params: dict, credentials: dict) -> dict:
        query: list[tuple[str, str]] = []
        for k in ("active", "end_user_visible", "fallback_to_default"):
            if params.get(k) is not None:
                query.append((k, _bool_str(params[k])))
        if params.get("associated_to_brand") is not None:
            query.append(
                ("associated_to_brand", _bool_str(params["associated_to_brand"]))
            )
        resp = self._get(credentials, "/api/v2/ticket_forms.json", query)
        return {
            "ticket_forms": _pick_all(resp.get("ticket_forms"), _TICKET_FORM_FIELDS)
        }

    def _get_ticket_form(self, params: dict, credentials: dict) -> dict:
        fid = _path_id(params, "ticket_form_id")
        return self._show(
            credentials,
            f"/api/v2/ticket_forms/{fid}.json",
            "ticket_form",
            lambda o: _pick(o, _TICKET_FORM_FIELDS),
        )

    def _create_ticket_form(self, params: dict, credentials: dict) -> dict:
        payload = {"name": _required(params, "name")}
        payload.update(_ticket_form_body(params))
        return self._write_one(
            credentials,
            "POST",
            "/api/v2/ticket_forms.json",
            "ticket_form",
            payload,
            lambda o: _pick(o, _TICKET_FORM_FIELDS),
        )

    def _update_ticket_form(self, params: dict, credentials: dict) -> dict:
        fid = _path_id(params, "ticket_form_id")
        payload = _ticket_form_body(params)
        if params.get("name") is not None:
            payload["name"] = params["name"]
        _require_changes(payload, "update_ticket_form")
        return self._write_one(
            credentials,
            "PUT",
            f"/api/v2/ticket_forms/{fid}.json",
            "ticket_form",
            payload,
            lambda o: _pick(o, _TICKET_FORM_FIELDS),
        )

    def _delete_ticket_form(self, params: dict, credentials: dict) -> dict:
        fid = _path_id(params, "ticket_form_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/ticket_forms/{fid}.json",
            "ticket_form_id",
            "delete this ticket form",
        )

    def _list_custom_statuses(self, params: dict, credentials: dict) -> dict:
        query: list[tuple[str, str]] = []
        if params.get("status_categories"):
            query.append(("status_categories", ",".join(params["status_categories"])))
        for k in ("active", "default"):
            if params.get(k) is not None:
                query.append((k, _bool_str(params[k])))
        resp = self._get(credentials, "/api/v2/custom_statuses.json", query)
        return {
            "custom_statuses": _pick_all(
                resp.get("custom_statuses"), _CUSTOM_STATUS_FIELDS
            )
        }

    def _get_custom_status(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "custom_status_id")
        return self._show(
            credentials,
            f"/api/v2/custom_statuses/{sid}.json",
            "custom_status",
            lambda o: _pick(o, _CUSTOM_STATUS_FIELDS),
        )

    def _create_custom_status(self, params: dict, credentials: dict) -> dict:
        payload = {
            "status_category": _required(params, "status_category"),
            "agent_label": _required(params, "agent_label"),
        }
        payload.update(_body(params, plain=_CUSTOM_STATUS_WRITABLE))
        return self._write_one(
            credentials,
            "POST",
            "/api/v2/custom_statuses.json",
            "custom_status",
            payload,
            lambda o: _pick(o, _CUSTOM_STATUS_FIELDS),
        )

    def _update_custom_status(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "custom_status_id")
        payload = _body(params, plain=("agent_label", *_CUSTOM_STATUS_WRITABLE))
        _require_changes(payload, "update_custom_status")
        return self._write_one(
            credentials,
            "PUT",
            f"/api/v2/custom_statuses/{sid}.json",
            "custom_status",
            payload,
            lambda o: _pick(o, _CUSTOM_STATUS_FIELDS),
        )

    # -- Users: directory and lifecycle ---------------------------------------

    def _list_users(self, params: dict, credentials: dict) -> dict:
        query: list[tuple[str, str]] = []
        for role in params.get("roles") or []:
            if role not in ("end-user", "agent", "admin"):
                raise ExecutionError(BAD_REQUEST, f"unsupported role: {role}")
            query.append(("role[]", role))
        if params.get("permission_set"):
            query.append(
                (
                    "permission_set",
                    str(_int_id(params["permission_set"], "permission_set")),
                )
            )
        if params.get("external_id"):
            query.append(("external_id", params["external_id"]))
        query.extend(_cursor_query(params))
        resp = self._get(credentials, "/api/v2/users.json", query)
        return {
            "users": [_strip_user(u) for u in (resp.get("users") or [])],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _count_users(self, params: dict, credentials: dict) -> dict:
        query: list[tuple[str, str]] = []
        for role in params.get("roles") or []:
            query.append(("role[]", role))
        resp = self._get(credentials, "/api/v2/users/count.json", query)
        return {"count": _pick(resp.get("count"), ("value", "refreshed_at"))}

    def _show_many_users(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "user_ids")
        resp = self._get(credentials, "/api/v2/users/show_many.json", [("ids", ids)])
        return {
            "users": [
                _strip_user(u, include_full=True) for u in (resp.get("users") or [])
            ]
        }

    def _autocomplete_users(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        resp = self._get(
            credentials, "/api/v2/users/autocomplete.json", [("name", name)]
        )
        return {"users": [_strip_user(u) for u in (resp.get("users") or [])]}

    def _get_user_related(self, params: dict, credentials: dict) -> dict:
        user_id = _path_id(params, "user_id")
        resp = self._get(credentials, f"/api/v2/users/{user_id}/related.json")
        return {
            "user_related": _pick(
                resp.get("user_related"),
                (
                    "assigned_tickets",
                    "requested_tickets",
                    "ccd_tickets",
                    "organization_subscriptions",
                ),
            )
        }

    def _merge_users(self, params: dict, credentials: dict) -> dict:
        source_id = _path_id(params, "source_user_id")
        target_id = _int_id(_required(params, "target_user_id"), "target_user_id")
        _require_confirm(params, "merge these users")
        return self._write_one(
            credentials,
            "PUT",
            f"/api/v2/users/{source_id}/merge.json",
            "user",
            {"id": target_id},
            lambda u: _strip_user(u, include_full=True),
        )

    def _delete_user(self, params: dict, credentials: dict) -> dict:
        user_id = _path_id(params, "user_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/users/{user_id}.json",
            "user_id",
            "delete this user",
        )

    def _list_deleted_users(self, params: dict, credentials: dict) -> dict:
        resp = self._get(
            credentials, "/api/v2/deleted_users.json", _cursor_query(params)
        )
        return {
            "deleted_users": [
                _strip_user(u) for u in (resp.get("deleted_users") or [])
            ],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _permanently_delete_user(self, params: dict, credentials: dict) -> dict:
        user_id = _path_id(params, "user_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/deleted_users/{user_id}.json",
            "user_id",
            "permanently delete this user",
        )

    # -- Users: identities ----------------------------------------------------

    def _identity_path(self, params: dict, suffix: str = "") -> str:
        user_id = _path_id(params, "user_id")
        base = f"/api/v2/users/{user_id}/identities"
        if params.get("identity_id") is not None or suffix:
            base = f"{base}/{_path_id(params, 'identity_id')}"
        return f"{base}{suffix}.json"

    def _list_user_identities(self, params: dict, credentials: dict) -> dict:
        user_id = _path_id(params, "user_id")
        resp = self._get(
            credentials,
            f"/api/v2/users/{user_id}/identities.json",
            _cursor_query(params),
        )
        return {
            "identities": _pick_all(resp.get("identities"), _IDENTITY_FIELDS),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_user_identity(self, params: dict, credentials: dict) -> dict:
        _path_id(params, "identity_id")
        return self._show(
            credentials,
            self._identity_path(params),
            "identity",
            lambda o: _pick(o, _IDENTITY_FIELDS),
        )

    def _create_user_identity(self, params: dict, credentials: dict) -> dict:
        user_id = _path_id(params, "user_id")
        payload = {
            "type": _required(params, "type"),
            "value": _required(params, "value"),
        }
        payload.update(_body(params, plain=("verified", "primary")))
        return self._write_one(
            credentials,
            "POST",
            f"/api/v2/users/{user_id}/identities.json",
            "identity",
            payload,
            lambda o: _pick(o, _IDENTITY_FIELDS),
        )

    def _update_user_identity(self, params: dict, credentials: dict) -> dict:
        _path_id(params, "identity_id")
        payload = _body(params, plain=("value", "verified"))
        _require_changes(payload, "update_user_identity")
        return self._write_one(
            credentials,
            "PUT",
            self._identity_path(params),
            "identity",
            payload,
            lambda o: _pick(o, _IDENTITY_FIELDS),
        )

    def _make_user_identity_primary(self, params: dict, credentials: dict) -> dict:
        resp = self._send(
            credentials, "PUT", self._identity_path(params, "/make_primary")
        )
        return {"identities": _pick_all(resp.get("identities"), _IDENTITY_FIELDS)}

    def _verify_user_identity(self, params: dict, credentials: dict) -> dict:
        resp = self._send(credentials, "PUT", self._identity_path(params, "/verify"))
        return {"identity": _pick(resp.get("identity"), _IDENTITY_FIELDS)}

    def _request_user_verification(self, params: dict, credentials: dict) -> dict:
        self._send(
            credentials, "PUT", self._identity_path(params, "/request_verification")
        )
        return {
            "verification_requested": True,
            "identity_id": str(params["identity_id"]),
        }

    def _delete_user_identity(self, params: dict, credentials: dict) -> dict:
        _path_id(params, "identity_id")
        return self._destroy(
            params,
            credentials,
            self._identity_path(params),
            "identity_id",
            "delete this identity",
        )

    # -- Users: custom user fields --------------------------------------------

    def _list_user_fields(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, "/api/v2/user_fields.json", _cursor_query(params))
        return {
            "user_fields": [
                _strip_custom_field(f) for f in (resp.get("user_fields") or [])
            ],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_user_field(self, params: dict, credentials: dict) -> dict:
        fid = _path_id(params, "user_field_id")
        return self._show(
            credentials,
            f"/api/v2/user_fields/{fid}.json",
            "user_field",
            _strip_custom_field,
        )

    def _create_user_field(self, params: dict, credentials: dict) -> dict:
        payload = {
            "type": _required(params, "type"),
            "key": _required(params, "key"),
            "title": _required(params, "title"),
        }
        payload.update(_custom_field_body(params))
        return self._write_one(
            credentials,
            "POST",
            "/api/v2/user_fields.json",
            "user_field",
            payload,
            _strip_custom_field,
        )

    def _update_user_field(self, params: dict, credentials: dict) -> dict:
        fid = _path_id(params, "user_field_id")
        payload = _custom_field_body(params)
        if params.get("title") is not None:
            payload["title"] = params["title"]
        _require_changes(payload, "update_user_field")
        return self._write_one(
            credentials,
            "PUT",
            f"/api/v2/user_fields/{fid}.json",
            "user_field",
            payload,
            _strip_custom_field,
        )

    def _delete_user_field(self, params: dict, credentials: dict) -> dict:
        fid = _path_id(params, "user_field_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/user_fields/{fid}.json",
            "user_field_id",
            "delete this user field",
        )

    # -- Organizations: writes and lookups ------------------------------------

    def _create_organization(self, params: dict, credentials: dict) -> dict:
        payload = {"name": _required(params, "name")}
        payload.update(_organization_body(params))
        return self._write_one(
            credentials,
            "POST",
            "/api/v2/organizations.json",
            "organization",
            payload,
            lambda o: _strip_organization(o, include_full=True),
        )

    def _update_organization(self, params: dict, credentials: dict) -> dict:
        org_id = _path_id(params, "organization_id")
        payload = _organization_body(params)
        if params.get("name") is not None:
            payload["name"] = params["name"]
        _require_changes(payload, "update_organization")
        return self._write_one(
            credentials,
            "PUT",
            f"/api/v2/organizations/{org_id}.json",
            "organization",
            payload,
            lambda o: _strip_organization(o, include_full=True),
        )

    def _delete_organization(self, params: dict, credentials: dict) -> dict:
        org_id = _path_id(params, "organization_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/organizations/{org_id}.json",
            "organization_id",
            "delete this organization",
        )

    def _search_organizations(self, params: dict, credentials: dict) -> dict:
        query: list[tuple[str, str]] = []
        if params.get("name"):
            query.append(("name", params["name"]))
        if params.get("external_id"):
            query.append(("external_id", params["external_id"]))
        if not query:
            raise ExecutionError(
                BAD_REQUEST, "either 'name' or 'external_id' is required"
            )
        resp = self._get(credentials, "/api/v2/organizations/search.json", query)
        return {
            "organizations": [
                _strip_organization(o) for o in (resp.get("organizations") or [])
            ]
        }

    def _autocomplete_organizations(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        resp = self._get(
            credentials, "/api/v2/organizations/autocomplete.json", [("name", name)]
        )
        return {
            "organizations": [
                _strip_organization(o) for o in (resp.get("organizations") or [])
            ]
        }

    def _list_organization_users(self, params: dict, credentials: dict) -> dict:
        org_id = _path_id(params, "organization_id")
        resp = self._get(
            credentials,
            f"/api/v2/organizations/{org_id}/users.json",
            _cursor_query(params),
        )
        return {
            "users": [_strip_user(u) for u in (resp.get("users") or [])],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_organization_related(self, params: dict, credentials: dict) -> dict:
        org_id = _path_id(params, "organization_id")
        resp = self._get(credentials, f"/api/v2/organizations/{org_id}/related.json")
        return {
            "organization_related": _pick(
                resp.get("organization_related"), ("tickets_count", "users_count")
            )
        }

    # -- Organizations: merges ------------------------------------------------

    def _merge_organization(self, params: dict, credentials: dict) -> dict:
        org_id = _path_id(params, "organization_id")
        winner_id = _int_id(_required(params, "winner_id"), "winner_id")
        if str(winner_id) == org_id:
            raise ExecutionError(
                BAD_REQUEST, "winner_id must differ from organization_id"
            )
        _require_confirm(params, "merge these organizations")
        return self._write_one(
            credentials,
            "POST",
            f"/api/v2/organizations/{org_id}/merge.json",
            "organization_merge",
            {"winner_id": winner_id},
            lambda m: _pick(m, _ORG_MERGE_FIELDS),
        )

    def _list_organization_merges(self, params: dict, credentials: dict) -> dict:
        org_id = _path_id(params, "organization_id")
        resp = self._get(
            credentials,
            f"/api/v2/organizations/{org_id}/merges.json",
            _cursor_query(params),
        )
        return {
            "organization_merges": _pick_all(
                resp.get("organization_merges"), _ORG_MERGE_FIELDS
            ),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_organization_merge(self, params: dict, credentials: dict) -> dict:
        merge_id = _path_token(params, "organization_merge_id")
        return self._show(
            credentials,
            f"/api/v2/organization_merges/{merge_id}.json",
            "organization_merge",
            lambda m: _pick(m, _ORG_MERGE_FIELDS),
        )

    # -- Custom field order ---------------------------------------------------

    def _reorder_fields(self, params: dict, credentials: dict, resource: str) -> dict:
        key = f"{resource}_ids"
        ids = _id_csv(params, key, max_items=500)
        self._send(
            credentials,
            "PUT",
            f"/api/v2/{resource}s/reorder.json",
            body={key: [int(i) for i in ids.split(",")]},
        )
        return {"reordered": True, key: ids.split(",")}

    def _reorder_ticket_fields(self, params: dict, credentials: dict) -> dict:
        return self._reorder_fields(params, credentials, "ticket_field")

    def _reorder_user_fields(self, params: dict, credentials: dict) -> dict:
        return self._reorder_fields(params, credentials, "user_field")

    def _reorder_organization_fields(self, params: dict, credentials: dict) -> dict:
        return self._reorder_fields(params, credentials, "organization_field")

    # -- Organizations: memberships -------------------------------------------

    def _list_organization_memberships(self, params: dict, credentials: dict) -> dict:
        if params.get("user_id"):
            path = f"/api/v2/users/{_path_id(params, 'user_id')}/organization_memberships.json"
        elif params.get("organization_id"):
            org_id = _path_id(params, "organization_id")
            path = f"/api/v2/organizations/{org_id}/organization_memberships.json"
        else:
            path = "/api/v2/organization_memberships.json"
        resp = self._get(credentials, path, _cursor_query(params))
        return {
            "organization_memberships": _pick_all(
                resp.get("organization_memberships"), _ORG_MEMBERSHIP_FIELDS
            ),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_organization_membership(self, params: dict, credentials: dict) -> dict:
        mid = _path_id(params, "organization_membership_id")
        return self._show(
            credentials,
            f"/api/v2/organization_memberships/{mid}.json",
            "organization_membership",
            lambda o: _pick(o, _ORG_MEMBERSHIP_FIELDS),
        )

    def _create_organization_membership(self, params: dict, credentials: dict) -> dict:
        payload = {
            "user_id": _int_id(_required(params, "user_id"), "user_id"),
            "organization_id": _int_id(
                _required(params, "organization_id"), "organization_id"
            ),
        }
        payload.update(_body(params, plain=("default",)))
        return self._write_one(
            credentials,
            "POST",
            "/api/v2/organization_memberships.json",
            "organization_membership",
            payload,
            lambda o: _pick(o, _ORG_MEMBERSHIP_FIELDS),
        )

    def _delete_organization_membership(self, params: dict, credentials: dict) -> dict:
        mid = _path_id(params, "organization_membership_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/organization_memberships/{mid}.json",
            "organization_membership_id",
            "remove this user from the organization",
        )

    def _set_default_organization(self, params: dict, credentials: dict) -> dict:
        user_id = _path_id(params, "user_id")
        mid = _path_id(params, "organization_membership_id")
        resp = self._send(
            credentials,
            "PUT",
            f"/api/v2/users/{user_id}/organization_memberships/{mid}/make_default.json",
        )
        return {
            "organization_memberships": _pick_all(
                resp.get("organization_memberships"), _ORG_MEMBERSHIP_FIELDS
            )
        }

    # -- Organizations: custom organization fields ----------------------------

    def _list_organization_fields(self, params: dict, credentials: dict) -> dict:
        resp = self._get(
            credentials, "/api/v2/organization_fields.json", _cursor_query(params)
        )
        return {
            "organization_fields": [
                _strip_custom_field(f) for f in (resp.get("organization_fields") or [])
            ],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_organization_field(self, params: dict, credentials: dict) -> dict:
        fid = _path_id(params, "organization_field_id")
        return self._show(
            credentials,
            f"/api/v2/organization_fields/{fid}.json",
            "organization_field",
            _strip_custom_field,
        )

    def _create_organization_field(self, params: dict, credentials: dict) -> dict:
        payload = {
            "type": _required(params, "type"),
            "key": _required(params, "key"),
            "title": _required(params, "title"),
        }
        payload.update(_custom_field_body(params))
        return self._write_one(
            credentials,
            "POST",
            "/api/v2/organization_fields.json",
            "organization_field",
            payload,
            _strip_custom_field,
        )

    def _update_organization_field(self, params: dict, credentials: dict) -> dict:
        fid = _path_id(params, "organization_field_id")
        payload = _custom_field_body(params)
        if params.get("title") is not None:
            payload["title"] = params["title"]
        _require_changes(payload, "update_organization_field")
        return self._write_one(
            credentials,
            "PUT",
            f"/api/v2/organization_fields/{fid}.json",
            "organization_field",
            payload,
            _strip_custom_field,
        )

    def _delete_organization_field(self, params: dict, credentials: dict) -> dict:
        fid = _path_id(params, "organization_field_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/organization_fields/{fid}.json",
            "organization_field_id",
            "delete this organization field",
        )

    # -- Groups and group memberships -----------------------------------------

    def _get_group(self, params: dict, credentials: dict) -> dict:
        gid = _path_id(params, "group_id")
        return self._show(
            credentials,
            f"/api/v2/groups/{gid}.json",
            "group",
            lambda o: _pick(o, _GROUP_FIELDS),
        )

    def _list_assignable_groups(self, params: dict, credentials: dict) -> dict:
        resp = self._get(
            credentials, "/api/v2/groups/assignable.json", _cursor_query(params)
        )
        return {
            "groups": _pick_all(resp.get("groups"), _GROUP_FIELDS),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _create_group(self, params: dict, credentials: dict) -> dict:
        payload = {"name": _required(params, "name")}
        payload.update(_body(params, plain=("description", "is_public", "default")))
        return self._write_one(
            credentials,
            "POST",
            "/api/v2/groups.json",
            "group",
            payload,
            lambda o: _pick(o, _GROUP_FIELDS),
        )

    def _update_group(self, params: dict, credentials: dict) -> dict:
        gid = _path_id(params, "group_id")
        payload = _body(params, plain=("name", "description", "is_public", "default"))
        _require_changes(payload, "update_group")
        return self._write_one(
            credentials,
            "PUT",
            f"/api/v2/groups/{gid}.json",
            "group",
            payload,
            lambda o: _pick(o, _GROUP_FIELDS),
        )

    def _delete_group(self, params: dict, credentials: dict) -> dict:
        gid = _path_id(params, "group_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/groups/{gid}.json",
            "group_id",
            "delete this group",
        )

    def _list_group_memberships(self, params: dict, credentials: dict) -> dict:
        if params.get("user_id"):
            path = f"/api/v2/users/{_path_id(params, 'user_id')}/group_memberships.json"
        elif params.get("group_id"):
            path = f"/api/v2/groups/{_path_id(params, 'group_id')}/memberships.json"
        else:
            path = "/api/v2/group_memberships.json"
        resp = self._get(credentials, path, _cursor_query(params))
        return {
            "group_memberships": _pick_all(
                resp.get("group_memberships"), _GROUP_MEMBERSHIP_FIELDS
            ),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_group_membership(self, params: dict, credentials: dict) -> dict:
        mid = _path_id(params, "group_membership_id")
        return self._show(
            credentials,
            f"/api/v2/group_memberships/{mid}.json",
            "group_membership",
            lambda o: _pick(o, _GROUP_MEMBERSHIP_FIELDS),
        )

    def _create_group_membership(self, params: dict, credentials: dict) -> dict:
        payload = {
            "user_id": _int_id(_required(params, "user_id"), "user_id"),
            "group_id": _int_id(_required(params, "group_id"), "group_id"),
        }
        payload.update(_body(params, plain=("default",)))
        return self._write_one(
            credentials,
            "POST",
            "/api/v2/group_memberships.json",
            "group_membership",
            payload,
            lambda o: _pick(o, _GROUP_MEMBERSHIP_FIELDS),
        )

    def _delete_group_membership(self, params: dict, credentials: dict) -> dict:
        mid = _path_id(params, "group_membership_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/group_memberships/{mid}.json",
            "group_membership_id",
            "remove this agent from the group",
        )

    def _set_default_group(self, params: dict, credentials: dict) -> dict:
        user_id = _path_id(params, "user_id")
        mid = _path_id(params, "group_membership_id")
        resp = self._send(
            credentials,
            "PUT",
            f"/api/v2/users/{user_id}/group_memberships/{mid}/make_default.json",
        )
        return {
            "group_memberships": _pick_all(
                resp.get("group_memberships"), _GROUP_MEMBERSHIP_FIELDS
            )
        }

    # -- Business rules: shared plumbing --------------------------------------

    def _rule_list(
        self, params: dict, credentials: dict, rule: str, filters: tuple[str, ...] = ()
    ) -> dict:
        path, key, _, fields, paginate = _RULES[rule]
        query: list[tuple[str, str]] = []
        for k in filters:
            v = params.get(k)
            if v is not None:
                query.append((k, _bool_str(v) if isinstance(v, bool) else str(v)))
        if paginate:
            query.extend(_cursor_query(params))
        resp = self._get(credentials, f"{path}.json", query)
        out: dict[str, Any] = {key: _pick_all(resp.get(key), fields)}
        if paginate:
            out["meta"] = _strip_meta(resp.get("meta"))
        return out

    def _rule_search(self, params: dict, credentials: dict, rule: str) -> dict:
        path, key, _, fields, _ = _RULES[rule]
        query: list[tuple[str, str]] = [("query", _required(params, "query"))]
        if params.get("active") is not None:
            query.append(("active", _bool_str(params["active"])))
        resp = self._get(credentials, f"{path}/search.json", query)
        return {
            key: _pick_all(resp.get(key), fields),
            "count": resp.get("count"),
            "next_page": resp.get("next_page"),
        }

    def _rule_get(
        self, params: dict, credentials: dict, rule: str, id_name: str
    ) -> dict:
        path, _, item, fields, _ = _RULES[rule]
        rid = _path_id(params, id_name)
        return self._show(
            credentials, f"{path}/{rid}.json", item, lambda o: _pick(o, fields)
        )

    def _rule_create(
        self, params: dict, credentials: dict, rule: str, required: tuple[str, ...]
    ) -> dict:
        path, _, item, fields, _ = _RULES[rule]
        for k in required:
            _required(params, k)
        payload = _rule_body(params, rule)
        return self._write_one(
            credentials,
            "POST",
            f"{path}.json",
            item,
            payload,
            lambda o: _pick(o, fields),
        )

    def _rule_update(
        self, params: dict, credentials: dict, rule: str, id_name: str
    ) -> dict:
        path, _, item, fields, _ = _RULES[rule]
        rid = _path_id(params, id_name)
        payload = _rule_body(params, rule)
        _require_changes(payload, f"update_{rule}")
        return self._write_one(
            credentials,
            "PUT",
            f"{path}/{rid}.json",
            item,
            payload,
            lambda o: _pick(o, fields),
        )

    def _rule_delete(
        self, params: dict, credentials: dict, rule: str, id_name: str
    ) -> dict:
        path = _RULES[rule][0]
        rid = _path_id(params, id_name)
        return self._destroy(
            params,
            credentials,
            f"{path}/{rid}.json",
            id_name,
            f"delete this {rule.replace('_', ' ')}",
        )

    # -- Business rules: triggers ---------------------------------------------

    def _list_triggers(self, params: dict, credentials: dict) -> dict:
        return self._rule_list(
            params,
            credentials,
            "trigger",
            ("active", "category_id", "sort_by", "sort_order"),
        )

    def _search_triggers(self, params: dict, credentials: dict) -> dict:
        return self._rule_search(params, credentials, "trigger")

    def _get_trigger(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(params, credentials, "trigger", "trigger_id")

    def _create_trigger(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(
            params, credentials, "trigger", ("title", "conditions", "actions")
        )

    def _update_trigger(self, params: dict, credentials: dict) -> dict:
        return self._rule_update(params, credentials, "trigger", "trigger_id")

    def _delete_trigger(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(params, credentials, "trigger", "trigger_id")

    def _list_trigger_categories(self, params: dict, credentials: dict) -> dict:
        return self._rule_list(params, credentials, "trigger_category", ("sort",))

    def _get_trigger_category(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(
            params, credentials, "trigger_category", "trigger_category_id"
        )

    def _create_trigger_category(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(params, credentials, "trigger_category", ("name",))

    def _update_trigger_category(self, params: dict, credentials: dict) -> dict:
        path, _, item, fields, _ = _RULES["trigger_category"]
        rid = _path_id(params, "trigger_category_id")
        payload = _rule_body(params, "trigger_category")
        _require_changes(payload, "update_trigger_category")
        return self._write_one(
            credentials,
            "PATCH",
            f"{path}/{rid}.json",
            item,
            payload,
            lambda o: _pick(o, fields),
        )

    def _delete_trigger_category(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(
            params, credentials, "trigger_category", "trigger_category_id"
        )

    # -- Business rules: automations ------------------------------------------

    def _list_automations(self, params: dict, credentials: dict) -> dict:
        return self._rule_list(
            params, credentials, "automation", ("active", "sort_by", "sort_order")
        )

    def _search_automations(self, params: dict, credentials: dict) -> dict:
        return self._rule_search(params, credentials, "automation")

    def _get_automation(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(params, credentials, "automation", "automation_id")

    def _create_automation(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(
            params, credentials, "automation", ("title", "conditions", "actions")
        )

    def _update_automation(self, params: dict, credentials: dict) -> dict:
        return self._rule_update(params, credentials, "automation", "automation_id")

    def _delete_automation(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(params, credentials, "automation", "automation_id")

    # -- Business rules: macros -----------------------------------------------

    def _search_macros(self, params: dict, credentials: dict) -> dict:
        return self._rule_search(params, credentials, "macro")

    def _get_macro(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(params, credentials, "macro", "macro_id")

    def _create_macro(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(params, credentials, "macro", ("title", "actions"))

    def _update_macro(self, params: dict, credentials: dict) -> dict:
        return self._rule_update(params, credentials, "macro", "macro_id")

    def _delete_macro(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(params, credentials, "macro", "macro_id")

    # -- Business rules: views ------------------------------------------------

    def _search_views(self, params: dict, credentials: dict) -> dict:
        return self._rule_search(params, credentials, "view")

    def _get_view(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(params, credentials, "view", "view_id")

    def _create_view(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(params, credentials, "view", ("title", "all"))

    def _update_view(self, params: dict, credentials: dict) -> dict:
        return self._rule_update(params, credentials, "view", "view_id")

    def _delete_view(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(params, credentials, "view", "view_id")

    def _count_view_tickets(self, params: dict, credentials: dict) -> dict:
        view_id = _path_id(params, "view_id")
        resp = self._get(credentials, f"/api/v2/views/{view_id}/count.json")
        return {
            "view_count": _pick(
                resp.get("view_count"), ("view_id", "value", "pretty", "fresh")
            )
        }

    # -- Business rules: SLA policies -----------------------------------------

    def _list_sla_policies(self, params: dict, credentials: dict) -> dict:
        return self._rule_list(params, credentials, "sla_policy")

    def _get_sla_policy(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(params, credentials, "sla_policy", "sla_policy_id")

    def _create_sla_policy(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(
            params, credentials, "sla_policy", ("title", "filter", "policy_metrics")
        )

    def _update_sla_policy(self, params: dict, credentials: dict) -> dict:
        return self._rule_update(params, credentials, "sla_policy", "sla_policy_id")

    def _delete_sla_policy(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(params, credentials, "sla_policy", "sla_policy_id")

    # -- Tags -----------------------------------------------------------------

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, "/api/v2/tags.json", _cursor_query(params))
        return {
            "tags": _pick_all(resp.get("tags"), ("name", "count")),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _autocomplete_tags(self, params: dict, credentials: dict) -> dict:
        name = _required(params, "name")
        resp = self._get(
            credentials, "/api/v2/autocomplete/tags.json", [("name", name)]
        )
        return {"tags": list(resp.get("tags") or [])}

    def _list_ticket_tags(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        resp = self._get(credentials, f"/api/v2/tickets/{ticket_id}/tags.json")
        return {"tags": list(resp.get("tags") or [])}

    def _set_ticket_tags(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        tags = _required(params, "tags")
        if not isinstance(tags, list):
            raise ExecutionError(BAD_REQUEST, "tags must be an array")
        resp = self._send(
            credentials,
            "POST",
            f"/api/v2/tickets/{ticket_id}/tags.json",
            body={"tags": list(tags)},
        )
        return {"tags": list(resp.get("tags") or [])}

    # -- Search ---------------------------------------------------------------

    def _search_all(self, params: dict, credentials: dict) -> dict:
        query: list[tuple[str, str]] = [("query", _required(params, "query"))]
        for k in ("sort_by", "sort_order"):
            if params.get(k):
                query.append((k, params[k]))
        query.append(("per_page", str(_clamp(params.get("per_page", 50), 1, 100))))
        if params.get("page") is not None:
            query.append(("page", str(_clamp(params["page"], 1, 10))))
        resp = self._get(credentials, "/api/v2/search.json", query)
        return {
            "results": _pick_all(resp.get("results"), _SEARCH_RESULT_FIELDS),
            "count": resp.get("count"),
            "next_page": resp.get("next_page"),
        }

    def _count_search_results(self, params: dict, credentials: dict) -> dict:
        resp = self._get(
            credentials,
            "/api/v2/search/count.json",
            [("query", _required(params, "query"))],
        )
        return {"count": resp.get("count")}

    def _export_search_results(self, params: dict, credentials: dict) -> dict:
        result_type = _required(params, "type")
        if result_type not in ("ticket", "user", "organization", "group"):
            raise ExecutionError(BAD_REQUEST, f"unsupported type: {result_type}")
        query: list[tuple[str, str]] = [
            ("query", _required(params, "query")),
            ("filter[type]", result_type),
        ]
        query.extend(_cursor_query(params))
        resp = self._get(credentials, "/api/v2/search/export.json", query)
        return {
            "results": _pick_all(resp.get("results"), _SEARCH_RESULT_FIELDS),
            "meta": _strip_meta(resp.get("meta")),
        }

    # -- Satisfaction ---------------------------------------------------------

    def _get_satisfaction_rating(self, params: dict, credentials: dict) -> dict:
        rid = _path_id(params, "satisfaction_rating_id")
        return self._show(
            credentials,
            f"/api/v2/satisfaction_ratings/{rid}.json",
            "satisfaction_rating",
            lambda o: _pick(o, _SATISFACTION_FIELDS),
        )

    def _list_satisfaction_reasons(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, "/api/v2/satisfaction_reasons.json")
        return {
            "reasons": _pick_all(
                resp.get("reasons"),
                ("id", "reason_code", "value", "raw_value", "deleted_at", "created_at"),
            )
        }

    # -- Incremental exports --------------------------------------------------

    def _incremental_cursor(
        self, params: dict, credentials: dict, resource: str
    ) -> dict:
        query: list[tuple[str, str]] = []
        if params.get("cursor"):
            query.append(("cursor", str(params["cursor"])))
        elif params.get("start_time") is not None:
            query.append(
                ("start_time", str(_int_param(params["start_time"], "start_time")))
            )
        else:
            raise ExecutionError(
                BAD_REQUEST, "either 'start_time' or 'cursor' is required"
            )
        if params.get("per_page") is not None:
            query.append(("per_page", str(_clamp(params["per_page"], 1, 1000))))
        resp = self._get(
            credentials, f"/api/v2/incremental/{resource}/cursor.json", query
        )
        return resp

    def _incremental_tickets(self, params: dict, credentials: dict) -> dict:
        resp = self._incremental_cursor(params, credentials, "tickets")
        return {
            "tickets": [
                _strip_ticket(t, include_full=True) for t in (resp.get("tickets") or [])
            ],
            "after_cursor": resp.get("after_cursor"),
            "end_of_stream": resp.get("end_of_stream"),
        }

    def _incremental_users(self, params: dict, credentials: dict) -> dict:
        resp = self._incremental_cursor(params, credentials, "users")
        return {
            "users": [
                _strip_user(u, include_full=True) for u in (resp.get("users") or [])
            ],
            "after_cursor": resp.get("after_cursor"),
            "end_of_stream": resp.get("end_of_stream"),
        }

    def _incremental_time(self, params: dict, credentials: dict, resource: str) -> dict:
        start_time = _required(params, "start_time")
        query = [("start_time", str(_int_param(start_time, "start_time")))]
        if params.get("per_page") is not None:
            query.append(("per_page", str(_clamp(params["per_page"], 1, 1000))))
        return self._get(credentials, f"/api/v2/incremental/{resource}.json", query)

    def _incremental_organizations(self, params: dict, credentials: dict) -> dict:
        resp = self._incremental_time(params, credentials, "organizations")
        return {
            "organizations": [
                _strip_organization(o, include_full=True)
                for o in (resp.get("organizations") or [])
            ],
            "end_time": resp.get("end_time"),
            "end_of_stream": resp.get("end_of_stream"),
        }

    def _incremental_ticket_events(self, params: dict, credentials: dict) -> dict:
        resp = self._incremental_time(params, credentials, "ticket_events")
        return {
            "ticket_events": _pick_all(
                resp.get("ticket_events"),
                (
                    "id",
                    "ticket_id",
                    "updater_id",
                    "timestamp",
                    "event_type",
                    "via",
                    "child_events",
                ),
            ),
            "end_time": resp.get("end_time"),
            "end_of_stream": resp.get("end_of_stream"),
        }

    def _incremental_ticket_metric_events(
        self, params: dict, credentials: dict
    ) -> dict:
        resp = self._incremental_time(params, credentials, "ticket_metric_events")
        return {
            "ticket_metric_events": _pick_all(
                resp.get("ticket_metric_events"),
                (
                    "id",
                    "ticket_id",
                    "metric",
                    "instance_id",
                    "type",
                    "time",
                    "status",
                    "sla",
                ),
            ),
            "end_time": resp.get("end_time"),
            "end_of_stream": resp.get("end_of_stream"),
        }

    # -- Help Center: articles ------------------------------------------------

    def _list_articles(self, params: dict, credentials: dict) -> dict:
        base = _hc_base(params)
        if params.get("section_id"):
            path = f"{base}/sections/{_path_id(params, 'section_id')}/articles.json"
        elif params.get("category_id"):
            path = f"{base}/categories/{_path_id(params, 'category_id')}/articles.json"
        elif params.get("author_id"):
            path = f"/api/v2/help_center/users/{_path_id(params, 'author_id')}/articles.json"
        else:
            path = f"{base}/articles.json"
        query: list[tuple[str, str]] = []
        for k in ("sort_by", "sort_order"):
            if params.get(k):
                query.append((k, params[k]))
        if params.get("label_names"):
            query.append(("label_names", ",".join(params["label_names"])))
        query.extend(_cursor_query(params, default_size=30))
        resp = self._get(credentials, path, query)
        return {
            "articles": _pick_all(resp.get("articles"), _ARTICLE_FIELDS),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_article(self, params: dict, credentials: dict) -> dict:
        aid = _path_id(params, "article_id")
        return self._show(
            credentials,
            f"{_hc_base(params)}/articles/{aid}.json",
            "article",
            lambda o: _pick(o, _ARTICLE_FIELDS),
        )

    def _create_article(self, params: dict, credentials: dict) -> dict:
        section_id = _path_id(params, "section_id")
        payload = {
            "title": _required(params, "title"),
            "permission_group_id": _int_id(
                _required(params, "permission_group_id"), "permission_group_id"
            ),
            "user_segment_id": (
                _int_id(params["user_segment_id"], "user_segment_id")
                if params.get("user_segment_id") is not None
                else None
            ),
        }
        payload.update(
            _body(
                params,
                plain=(
                    "body",
                    "locale",
                    "draft",
                    "promoted",
                    "position",
                    "label_names",
                ),
                ids=("author_id",),
            )
        )
        body: dict[str, Any] = {"article": payload}
        if params.get("notify_subscribers") is not None:
            body["notify_subscribers"] = bool(params["notify_subscribers"])
        resp = self._send(
            credentials,
            "POST",
            f"{_hc_base(params)}/sections/{section_id}/articles.json",
            body=body,
        )
        return {"article": _pick(resp.get("article"), _ARTICLE_FIELDS)}

    def _update_article(self, params: dict, credentials: dict) -> dict:
        aid = _path_id(params, "article_id")
        payload = _body(
            params,
            plain=("draft", "promoted", "position", "label_names", "comments_disabled"),
            ids=("author_id", "section_id", "permission_group_id", "user_segment_id"),
        )
        _require_changes(payload, "update_article")
        return self._write_one(
            credentials,
            "PUT",
            f"/api/v2/help_center/articles/{aid}.json",
            "article",
            payload,
            lambda o: _pick(o, _ARTICLE_FIELDS),
        )

    def _update_article_translation(self, params: dict, credentials: dict) -> dict:
        aid = _path_id(params, "article_id")
        locale = _locale(params, required=True)
        payload = _body(params, plain=("title", "body", "draft", "outdated"))
        _require_changes(payload, "update_article_translation")
        return self._write_one(
            credentials,
            "PUT",
            f"/api/v2/help_center/articles/{aid}/translations/{locale}.json",
            "translation",
            payload,
            lambda o: _pick(o, _TRANSLATION_FIELDS),
        )

    def _list_article_translations(self, params: dict, credentials: dict) -> dict:
        aid = _path_id(params, "article_id")
        resp = self._get(
            credentials, f"/api/v2/help_center/articles/{aid}/translations.json"
        )
        return {
            "translations": _pick_all(resp.get("translations"), _TRANSLATION_FIELDS)
        }

    def _archive_article(self, params: dict, credentials: dict) -> dict:
        aid = _path_id(params, "article_id")
        self._send(credentials, "DELETE", f"/api/v2/help_center/articles/{aid}.json")
        return {"archived": True, "article_id": aid}

    # -- Help Center: sections and categories ---------------------------------

    def _list_sections(self, params: dict, credentials: dict) -> dict:
        base = _hc_base(params)
        if params.get("category_id"):
            path = f"{base}/categories/{_path_id(params, 'category_id')}/sections.json"
        else:
            path = f"{base}/sections.json"
        query: list[tuple[str, str]] = []
        for k in ("sort_by", "sort_order"):
            if params.get(k):
                query.append((k, params[k]))
        query.extend(_cursor_query(params, default_size=30))
        resp = self._get(credentials, path, query)
        return {
            "sections": _pick_all(resp.get("sections"), _SECTION_FIELDS),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_section(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "section_id")
        return self._show(
            credentials,
            f"{_hc_base(params)}/sections/{sid}.json",
            "section",
            lambda o: _pick(o, _SECTION_FIELDS),
        )

    def _create_section(self, params: dict, credentials: dict) -> dict:
        cid = _path_id(params, "category_id")
        payload = {"name": _required(params, "name")}
        payload.update(
            _body(
                params,
                plain=("description", "locale", "position"),
                ids=("parent_section_id",),
            )
        )
        return self._write_one(
            credentials,
            "POST",
            f"{_hc_base(params)}/categories/{cid}/sections.json",
            "section",
            payload,
            lambda o: _pick(o, _SECTION_FIELDS),
        )

    def _update_section(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "section_id")
        payload = _body(
            params,
            plain=("name", "description", "position"),
            ids=("category_id", "parent_section_id"),
        )
        _require_changes(payload, "update_section")
        return self._write_one(
            credentials,
            "PUT",
            f"{_hc_base(params)}/sections/{sid}.json",
            "section",
            payload,
            lambda o: _pick(o, _SECTION_FIELDS),
        )

    def _delete_section(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "section_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/help_center/sections/{sid}.json",
            "section_id",
            "delete this section and all its articles",
        )

    def _list_categories(self, params: dict, credentials: dict) -> dict:
        query: list[tuple[str, str]] = []
        for k in ("sort_by", "sort_order"):
            if params.get(k):
                query.append((k, params[k]))
        query.extend(_cursor_query(params, default_size=30))
        resp = self._get(credentials, f"{_hc_base(params)}/categories.json", query)
        return {
            "categories": _pick_all(resp.get("categories"), _CATEGORY_FIELDS),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_category(self, params: dict, credentials: dict) -> dict:
        cid = _path_id(params, "category_id")
        return self._show(
            credentials,
            f"{_hc_base(params)}/categories/{cid}.json",
            "category",
            lambda o: _pick(o, _CATEGORY_FIELDS),
        )

    def _create_category(self, params: dict, credentials: dict) -> dict:
        payload = {"name": _required(params, "name")}
        payload.update(_body(params, plain=("description", "locale", "position")))
        return self._write_one(
            credentials,
            "POST",
            f"{_hc_base(params)}/categories.json",
            "category",
            payload,
            lambda o: _pick(o, _CATEGORY_FIELDS),
        )

    def _update_category(self, params: dict, credentials: dict) -> dict:
        cid = _path_id(params, "category_id")
        payload = _body(params, plain=("name", "description", "position"))
        _require_changes(payload, "update_category")
        return self._write_one(
            credentials,
            "PUT",
            f"{_hc_base(params)}/categories/{cid}.json",
            "category",
            payload,
            lambda o: _pick(o, _CATEGORY_FIELDS),
        )

    def _delete_category(self, params: dict, credentials: dict) -> dict:
        cid = _path_id(params, "category_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/help_center/categories/{cid}.json",
            "category_id",
            "delete this category with its sections and articles",
        )

    # -- Help Center: access control ------------------------------------------

    def _list_permission_groups(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, "/api/v2/guide/permission_groups.json")
        return {
            "permission_groups": _pick_all(
                resp.get("permission_groups"),
                (
                    "id",
                    "name",
                    "built_in",
                    "edit",
                    "publish",
                    "created_at",
                    "updated_at",
                ),
            )
        }

    def _list_user_segments(self, params: dict, credentials: dict) -> dict:
        query = []
        if params.get("built_in") is not None:
            query.append(("built_in", _bool_str(params["built_in"])))
        resp = self._get(credentials, "/api/v2/help_center/user_segments.json", query)
        return {
            "user_segments": _pick_all(
                resp.get("user_segments"),
                (
                    "id",
                    "name",
                    "user_type",
                    "built_in",
                    "group_ids",
                    "organization_ids",
                    "tags",
                    "or_tags",
                    "created_at",
                    "updated_at",
                ),
            )
        }

    # -- Tickets: bulk, import and housekeeping -------------------------------

    def _create_many_tickets(self, params: dict, credentials: dict) -> dict:
        tickets = _object_list(params, "tickets")
        resp = self._send(
            credentials,
            "POST",
            "/api/v2/tickets/create_many.json",
            body={"tickets": [_bulk_ticket(t) for t in tickets]},
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    def _mark_many_tickets_spam(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "ticket_ids")
        resp = self._send(
            credentials,
            "PUT",
            "/api/v2/tickets/mark_many_as_spam.json",
            query=[("ids", ids)],
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    def _autocomplete_problems(self, params: dict, credentials: dict) -> dict:
        text = str(_required(params, "text"))
        resp = self._send(
            credentials,
            "POST",
            "/api/v2/problems/autocomplete.json",
            query=[("text", text)],
        )
        return {"tickets": [_strip_ticket(t) for t in (resp.get("tickets") or [])]}

    def _import_ticket(self, params: dict, credentials: dict) -> dict:
        query = []
        if params.get("archive_immediately") is not None:
            query.append(
                ("archive_immediately", _bool_str(params["archive_immediately"]))
            )
        resp = self._send(
            credentials,
            "POST",
            "/api/v2/imports/tickets.json",
            body={"ticket": _import_ticket_body(params)},
            query=query,
        )
        return {"ticket": _strip_ticket(resp.get("ticket"), include_full=True)}

    def _import_many_tickets(self, params: dict, credentials: dict) -> dict:
        tickets = _object_list(params, "tickets")
        query = []
        if params.get("archive_immediately") is not None:
            query.append(
                ("archive_immediately", _bool_str(params["archive_immediately"]))
            )
        resp = self._send(
            credentials,
            "POST",
            "/api/v2/imports/tickets/create_many.json",
            body={"tickets": [_import_ticket_body(t) for t in tickets]},
            query=query,
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    def _restore_many_deleted_tickets(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "ticket_ids")
        self._send(
            credentials,
            "PUT",
            "/api/v2/deleted_tickets/restore_many.json",
            query=[("ids", ids)],
        )
        return {"restored": True, "ticket_ids": ids.split(",")}

    def _permanently_delete_many_tickets(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "ticket_ids")
        _require_confirm(params, "permanently delete these tickets")
        resp = self._send(
            credentials,
            "DELETE",
            "/api/v2/deleted_tickets/destroy_many.json",
            query=[("ids", ids)],
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    def _count_ticket_comments(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        resp = self._get(
            credentials, f"/api/v2/tickets/{ticket_id}/comments/count.json"
        )
        return {"count": _pick(resp.get("count"), ("value", "refreshed_at"))}

    def _redact_comment_content(self, params: dict, credentials: dict) -> dict:
        comment_id = _path_id(params, "comment_id")
        ticket_id = _int_id(_required(params, "ticket_id"), "ticket_id")
        body: dict[str, Any] = {"ticket_id": ticket_id}
        body.update(_body(params, plain=("html_body", "external_attachment_urls")))
        if len(body) == 1:
            raise ExecutionError(
                BAD_REQUEST,
                "redact_comment_content requires html_body or external_attachment_urls",
            )
        _require_confirm(params, "permanently redact this comment content")
        resp = self._send(
            credentials,
            "PUT",
            f"/api/v2/comment_redactions/{comment_id}.json",
            body=body,
        )
        comment = resp.get("comment")
        return {
            "comment": _strip_comment(comment) if isinstance(comment, dict) else None
        }

    def _list_all_ticket_audits(self, params: dict, credentials: dict) -> dict:
        resp = self._get(
            credentials, "/api/v2/ticket_audits.json", _cursor_query(params)
        )
        return {
            "audits": [_strip_audit_full(a) for a in (resp.get("audits") or [])],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _make_ticket_audit_private(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        audit_id = _path_id(params, "audit_id")
        self._send(
            credentials,
            "PUT",
            f"/api/v2/tickets/{ticket_id}/audits/{audit_id}/make_private.json",
        )
        return {"made_private": True, "audit_id": audit_id}

    def _list_ticket_activities(self, params: dict, credentials: dict) -> dict:
        query = _cursor_query(params)
        if params.get("since"):
            query.append(("since", str(params["since"])))
        resp = self._get(credentials, "/api/v2/activities.json", query)
        return {
            "activities": _pick_all(resp.get("activities"), _ACTIVITY_FIELDS),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_ticket_activity(self, params: dict, credentials: dict) -> dict:
        activity_id = _path_id(params, "activity_id")
        return self._show(
            credentials,
            f"/api/v2/activities/{activity_id}.json",
            "activity",
            lambda o: _pick(o, _ACTIVITY_FIELDS),
        )

    def _list_ticket_skips(self, params: dict, credentials: dict) -> dict:
        if params.get("ticket_id") and params.get("user_id"):
            raise ExecutionError(BAD_REQUEST, "pass ticket_id or user_id, not both")
        if params.get("ticket_id"):
            path = f"/api/v2/tickets/{_path_id(params, 'ticket_id')}/skips.json"
        elif params.get("user_id"):
            path = f"/api/v2/users/{_path_id(params, 'user_id')}/skips.json"
        else:
            path = "/api/v2/skips.json"
        query = _cursor_query(params)
        if params.get("sort_order"):
            query.append(("sort_order", params["sort_order"]))
        resp = self._get(credentials, path, query)
        return {
            "skips": _pick_all(resp.get("skips"), _SKIP_FIELDS),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _create_ticket_skip(self, params: dict, credentials: dict) -> dict:
        payload = {
            "ticket_id": _int_id(_required(params, "ticket_id"), "ticket_id"),
            "reason": _required(params, "reason"),
        }
        return self._write_one(
            credentials,
            "POST",
            "/api/v2/skips.json",
            "skip",
            payload,
            lambda o: _pick(o, _SKIP_FIELDS),
        )

    def _recover_many_suspended_tickets(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "suspended_ticket_ids")
        resp = self._send(
            credentials,
            "PUT",
            "/api/v2/suspended_tickets/recover_many.json",
            query=[("ids", ids)],
        )
        return {
            "tickets": [
                _strip_ticket(t, include_full=True) for t in (resp.get("tickets") or [])
            ]
        }

    def _delete_many_suspended_tickets(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "suspended_ticket_ids")
        _require_confirm(params, "delete these suspended tickets")
        self._send(
            credentials,
            "DELETE",
            "/api/v2/suspended_tickets/destroy_many.json",
            query=[("ids", ids)],
        )
        return {"deleted": True, "suspended_ticket_ids": ids.split(",")}

    def _export_suspended_tickets(self, params: dict, credentials: dict) -> dict:
        resp = self._send(credentials, "POST", "/api/v2/suspended_tickets/export.json")
        return {"export": _pick(resp.get("export"), ("status", "view_id", "url"))}

    # -- Tickets: attachments, notifications, conversation log ----------------

    def _upload_attachment(self, params: dict, credentials: dict) -> dict:
        filename = str(_required(params, "filename")).strip()
        if not filename or len(filename) > 255:
            raise ExecutionError(BAD_REQUEST, "filename must be 1 to 255 characters")
        data = _upload_bytes(params)
        content_type = params.get("content_type") or "application/binary"
        if not MIME_RE.match(str(content_type)):
            raise ExecutionError(BAD_REQUEST, "content_type must look like image/png")
        query = [("filename", filename)]
        if params.get("token"):
            query.append(("token", _path_token(params, "token")))
        http, auth, h = self._http(credentials)
        resp = http.post(
            "/api/v2/uploads.json",
            data=data,
            params=query,
            auth=auth,
            headers={**h, "Content-Type": content_type},
        ).json()
        upload = resp.get("upload") or {}
        return {
            "upload": {
                "token": upload.get("token"),
                "expires_at": upload.get("expires_at"),
                "attachment": _pick(upload.get("attachment"), _ATTACHMENT_FIELDS),
                "attachments": _pick_all(upload.get("attachments"), _ATTACHMENT_FIELDS),
            }
        }

    def _delete_upload(self, params: dict, credentials: dict) -> dict:
        token = _path_token(params, "token")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/uploads/{token}.json",
            "token",
            "delete this upload",
        )

    def _get_attachment(self, params: dict, credentials: dict) -> dict:
        attachment_id = _path_id(params, "attachment_id")
        return self._show(
            credentials,
            f"/api/v2/attachments/{attachment_id}.json",
            "attachment",
            lambda o: _pick(o, _ATTACHMENT_FIELDS),
        )

    def _update_attachment_malware_override(
        self, params: dict, credentials: dict
    ) -> dict:
        attachment_id = _path_id(params, "attachment_id")
        override = _required(params, "malware_access_override")
        return self._write_one(
            credentials,
            "PUT",
            f"/api/v2/attachments/{attachment_id}.json",
            "attachment",
            {"malware_access_override": bool(override)},
            lambda o: _pick(o, _ATTACHMENT_FIELDS),
        )

    def _redact_attachment(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        comment_id = _path_id(params, "comment_id")
        attachment_id = _path_id(params, "attachment_id")
        _require_confirm(params, "permanently redact this attachment")
        resp = self._send(
            credentials,
            "PUT",
            f"/api/v2/tickets/{ticket_id}/comments/{comment_id}"
            f"/attachments/{attachment_id}/redact.json",
        )
        return {"attachment": _pick(resp.get("attachment"), _ATTACHMENT_FIELDS)}

    def _list_email_notifications(self, params: dict, credentials: dict) -> dict:
        query = _cursor_query(params)
        for k in ("ticket_id", "comment_id", "notification_id"):
            if params.get(k) is not None:
                query.append((f"filter[{k}]", str(_int_id(params[k], k))))
        resp = self._get(credentials, "/api/v2/email_notifications.json", query)
        return {
            "email_notifications": _pick_all(
                resp.get("email_notifications"), _EMAIL_NOTIFICATION_FIELDS
            ),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_email_notification(self, params: dict, credentials: dict) -> dict:
        nid = _path_id(params, "notification_id")
        return self._show(
            credentials,
            f"/api/v2/email_notifications/{nid}.json",
            "email_notification",
            lambda o: _pick(o, _EMAIL_NOTIFICATION_FIELDS),
        )

    def _get_ticket_conversation_log(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        resp = self._get(
            credentials,
            f"/api/v2/tickets/{ticket_id}/conversation_log.json",
            _cursor_query(params),
        )
        return {
            "events": [e for e in (resp.get("events") or []) if isinstance(e, dict)],
            "meta": _strip_meta(resp.get("meta")),
        }

    # -- Field options (ticket, user and organization fields) -----------------

    def _field_options(
        self, params: dict, credentials: dict, resource: str, id_name: str
    ) -> dict:
        fid = _path_id(params, id_name)
        resp = self._get(
            credentials,
            f"/api/v2/{resource}/{fid}/options.json",
            _cursor_query(params),
        )
        return {
            "custom_field_options": _pick_all(
                resp.get("custom_field_options"), _FIELD_OPTION_FIELDS
            ),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _field_option_get(
        self, params: dict, credentials: dict, resource: str, id_name: str
    ) -> dict:
        fid = _path_id(params, id_name)
        oid = _path_id(params, "option_id")
        return self._show(
            credentials,
            f"/api/v2/{resource}/{fid}/options/{oid}.json",
            "custom_field_option",
            lambda o: _pick(o, _FIELD_OPTION_FIELDS),
        )

    def _field_option_upsert(
        self, params: dict, credentials: dict, resource: str, id_name: str
    ) -> dict:
        fid = _path_id(params, id_name)
        payload: dict[str, Any] = {
            "name": _required(params, "name"),
            "value": _required(params, "value"),
        }
        payload.update(_body(params, plain=("position",), ids=("option_id",)))
        if "option_id" in payload:
            payload["id"] = payload.pop("option_id")
        return self._write_one(
            credentials,
            "POST",
            f"/api/v2/{resource}/{fid}/options.json",
            "custom_field_option",
            payload,
            lambda o: _pick(o, _FIELD_OPTION_FIELDS),
        )

    def _field_option_delete(
        self, params: dict, credentials: dict, resource: str, id_name: str
    ) -> dict:
        fid = _path_id(params, id_name)
        oid = _path_id(params, "option_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/{resource}/{fid}/options/{oid}.json",
            "option_id",
            "delete this field option",
        )

    def _list_ticket_field_options(self, params: dict, credentials: dict) -> dict:
        return self._field_options(
            params, credentials, "ticket_fields", "ticket_field_id"
        )

    def _get_ticket_field_option(self, params: dict, credentials: dict) -> dict:
        return self._field_option_get(
            params, credentials, "ticket_fields", "ticket_field_id"
        )

    def _upsert_ticket_field_option(self, params: dict, credentials: dict) -> dict:
        return self._field_option_upsert(
            params, credentials, "ticket_fields", "ticket_field_id"
        )

    def _delete_ticket_field_option(self, params: dict, credentials: dict) -> dict:
        return self._field_option_delete(
            params, credentials, "ticket_fields", "ticket_field_id"
        )

    def _list_user_field_options(self, params: dict, credentials: dict) -> dict:
        return self._field_options(params, credentials, "user_fields", "user_field_id")

    def _get_user_field_option(self, params: dict, credentials: dict) -> dict:
        return self._field_option_get(
            params, credentials, "user_fields", "user_field_id"
        )

    def _upsert_user_field_option(self, params: dict, credentials: dict) -> dict:
        return self._field_option_upsert(
            params, credentials, "user_fields", "user_field_id"
        )

    def _delete_user_field_option(self, params: dict, credentials: dict) -> dict:
        return self._field_option_delete(
            params, credentials, "user_fields", "user_field_id"
        )

    # -- Ticket forms: bulk ---------------------------------------------------

    def _clone_ticket_form(self, params: dict, credentials: dict) -> dict:
        fid = _path_id(params, "ticket_form_id")
        body = _body(params, plain=("prepend_clone_title",))
        resp = self._send(
            credentials,
            "POST",
            f"/api/v2/ticket_forms/{fid}/clone.json",
            body=body or None,
        )
        return {"ticket_form": _pick(resp.get("ticket_form"), _TICKET_FORM_FIELDS)}

    def _reorder_ticket_forms(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "ticket_form_ids", max_items=500)
        resp = self._send(
            credentials,
            "PUT",
            "/api/v2/ticket_forms/reorder.json",
            body={"ticket_form_ids": [int(i) for i in ids.split(",")]},
        )
        return {
            "ticket_forms": _pick_all(resp.get("ticket_forms"), _TICKET_FORM_FIELDS)
        }

    def _show_many_ticket_forms(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "ticket_form_ids")
        resp = self._get(
            credentials, "/api/v2/ticket_forms/show_many.json", [("ids", ids)]
        )
        return {
            "ticket_forms": _pick_all(resp.get("ticket_forms"), _TICKET_FORM_FIELDS)
        }

    # -- Sharing agreements ---------------------------------------------------

    def _list_sharing_agreements(self, params: dict, credentials: dict) -> dict:
        return self._rule_list(params, credentials, "sharing_agreement")

    def _get_sharing_agreement(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(
            params, credentials, "sharing_agreement", "sharing_agreement_id"
        )

    def _create_sharing_agreement(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(
            params, credentials, "sharing_agreement", ("remote_subdomain",)
        )

    def _update_sharing_agreement(self, params: dict, credentials: dict) -> dict:
        aid = _path_id(params, "sharing_agreement_id")
        return self._write_one(
            credentials,
            "PUT",
            f"/api/v2/sharing_agreements/{aid}.json",
            "sharing_agreement",
            {"status": _required(params, "status")},
            lambda o: _pick(o, _SHARING_AGREEMENT_FIELDS),
        )

    def _delete_sharing_agreement(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(
            params, credentials, "sharing_agreement", "sharing_agreement_id"
        )

    # -- Account configuration: brands ---------------------------------------

    def _list_brands(self, params: dict, credentials: dict) -> dict:
        return self._rule_list(params, credentials, "brand")

    def _get_brand(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(params, credentials, "brand", "brand_id")

    def _create_brand(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(params, credentials, "brand", ("name", "subdomain"))

    def _update_brand(self, params: dict, credentials: dict) -> dict:
        return self._rule_update(params, credentials, "brand", "brand_id")

    def _delete_brand(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(params, credentials, "brand", "brand_id")

    def _check_brand_host_mapping(self, params: dict, credentials: dict) -> dict:
        query = [
            ("host_mapping", str(_required(params, "host_mapping"))),
            ("subdomain", str(_required(params, "subdomain"))),
        ]
        resp = self._get(credentials, "/api/v2/brands/check_host_mapping.json", query)
        return _pick(resp, ("is_valid", "cname", "reason", "expected_cnames")) or {}

    def _list_brand_agents(self, params: dict, credentials: dict) -> dict:
        if params.get("brand_id") and params.get("user_id"):
            raise ExecutionError(BAD_REQUEST, "pass brand_id or user_id, not both")
        if params.get("brand_id"):
            path = f"/api/v2/brands/{_path_id(params, 'brand_id')}/agents.json"
        elif params.get("user_id"):
            path = f"/api/v2/users/{_path_id(params, 'user_id')}/brand_agents.json"
        else:
            path = "/api/v2/brand_agents.json"
        resp = self._get(credentials, path, _cursor_query(params))
        return {
            "brand_agents": _pick_all(resp.get("brand_agents"), _BRAND_AGENT_FIELDS),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_brand_agent(self, params: dict, credentials: dict) -> dict:
        bid = _path_token(params, "brand_agent_id")
        return self._show(
            credentials,
            f"/api/v2/brand_agents/{bid}.json",
            "brand_agent",
            lambda o: _pick(o, _BRAND_AGENT_FIELDS),
        )

    def _create_brand_agent(self, params: dict, credentials: dict) -> dict:
        payload = {
            "user_id": _int_id(_required(params, "user_id"), "user_id"),
            "brand_id": _int_id(_required(params, "brand_id"), "brand_id"),
        }
        return self._write_one(
            credentials,
            "POST",
            "/api/v2/brand_agents.json",
            "brand_agent",
            payload,
            lambda o: _pick(o, _BRAND_AGENT_FIELDS),
        )

    def _delete_brand_agent(self, params: dict, credentials: dict) -> dict:
        bid = _path_token(params, "brand_agent_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/brand_agents/{bid}.json",
            "brand_agent_id",
            "remove this agent from the brand",
        )

    # -- Account configuration: locales and settings --------------------------

    def _list_locales(self, params: dict, credentials: dict) -> dict:
        kind = params.get("kind") or "all"
        paths = {
            "all": "/api/v2/locales.json",
            "public": "/api/v2/locales/public.json",
            "agent": "/api/v2/locales/agent.json",
        }
        if kind not in paths:
            raise ExecutionError(BAD_REQUEST, f"unsupported kind: {kind}")
        resp = self._get(credentials, paths[kind])
        return {"locales": _pick_all(resp.get("locales"), _LOCALE_FIELDS)}

    def _get_locale(self, params: dict, credentials: dict) -> dict:
        value = str(_required(params, "locale")).strip()
        if not value.isdigit():
            value = _locale(params, required=True)
        return self._show(
            credentials,
            f"/api/v2/locales/{value}.json",
            "locale",
            lambda o: _pick(o, _LOCALE_FIELDS),
        )

    def _get_current_locale(self, params: dict, credentials: dict) -> dict:
        return self._show(
            credentials,
            "/api/v2/locales/current.json",
            "locale",
            lambda o: _pick(o, _LOCALE_FIELDS),
        )

    def _get_account_settings(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, "/api/v2/account/settings.json")
        settings = resp.get("settings")
        return {"settings": settings if isinstance(settings, dict) else {}}

    def _update_account_settings(self, params: dict, credentials: dict) -> dict:
        settings = _required(params, "settings")
        if not isinstance(settings, dict) or not settings:
            raise ExecutionError(BAD_REQUEST, "settings must be a non-empty object")
        resp = self._send(
            credentials,
            "PUT",
            "/api/v2/account/settings.json",
            body={"settings": settings},
        )
        out = resp.get("settings")
        return {"settings": out if isinstance(out, dict) else {}}

    # -- Account configuration: support addresses -----------------------------

    def _list_support_addresses(self, params: dict, credentials: dict) -> dict:
        return self._rule_list(params, credentials, "support_address")

    def _get_support_address(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(
            params, credentials, "support_address", "support_address_id"
        )

    def _create_support_address(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(params, credentials, "support_address", ("email",))

    def _update_support_address(self, params: dict, credentials: dict) -> dict:
        return self._rule_update(
            params, credentials, "support_address", "support_address_id"
        )

    def _delete_support_address(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(
            params, credentials, "support_address", "support_address_id"
        )

    def _verify_support_address_forwarding(
        self, params: dict, credentials: dict
    ) -> dict:
        aid = _path_id(params, "support_address_id")
        self._send(
            credentials,
            "PUT",
            f"/api/v2/recipient_addresses/{aid}/verify.json",
            body={"type": "forwarding"},
        )
        return {"verification_requested": True, "support_address_id": aid}

    # -- Account configuration: custom roles ----------------------------------

    def _list_custom_roles(self, params: dict, credentials: dict) -> dict:
        return self._rule_list(params, credentials, "custom_role")

    def _get_custom_role(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(params, credentials, "custom_role", "custom_role_id")

    def _create_custom_role(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(params, credentials, "custom_role", ("name",))

    def _update_custom_role(self, params: dict, credentials: dict) -> dict:
        return self._rule_update(params, credentials, "custom_role", "custom_role_id")

    def _delete_custom_role(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(params, credentials, "custom_role", "custom_role_id")

    # -- Account configuration: schedules and holidays ------------------------

    def _list_schedules(self, params: dict, credentials: dict) -> dict:
        return self._rule_list(params, credentials, "schedule")

    def _get_schedule(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(params, credentials, "schedule", "schedule_id")

    def _create_schedule(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(params, credentials, "schedule", ("name", "time_zone"))

    def _update_schedule(self, params: dict, credentials: dict) -> dict:
        return self._rule_update(params, credentials, "schedule", "schedule_id")

    def _delete_schedule(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(params, credentials, "schedule", "schedule_id")

    def _update_schedule_intervals(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "schedule_id")
        intervals = _object_list(params, "intervals", max_items=500)
        body = {
            "workweek": {
                "intervals": [
                    {
                        "start_time": _int_id(i.get("start_time"), "start_time"),
                        "end_time": _int_id(i.get("end_time"), "end_time"),
                    }
                    for i in intervals
                ]
            }
        }
        resp = self._send(
            credentials,
            "PUT",
            f"/api/v2/business_hours/schedules/{sid}/workweek.json",
            body=body,
        )
        workweek = resp.get("workweek")
        return {"workweek": workweek if isinstance(workweek, dict) else {}}

    def _list_schedule_holidays(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "schedule_id")
        resp = self._get(
            credentials, f"/api/v2/business_hours/schedules/{sid}/holidays.json"
        )
        return {"holidays": _pick_all(resp.get("holidays"), _HOLIDAY_FIELDS)}

    def _get_schedule_holiday(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "schedule_id")
        hid = _path_id(params, "holiday_id")
        return self._show(
            credentials,
            f"/api/v2/business_hours/schedules/{sid}/holidays/{hid}.json",
            "holiday",
            lambda o: _pick(o, _HOLIDAY_FIELDS),
        )

    def _create_schedule_holiday(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "schedule_id")
        payload = {
            "name": _required(params, "name"),
            "start_date": _required(params, "start_date"),
            "end_date": _required(params, "end_date"),
        }
        return self._write_one(
            credentials,
            "POST",
            f"/api/v2/business_hours/schedules/{sid}/holidays.json",
            "holiday",
            payload,
            lambda o: _pick(o, _HOLIDAY_FIELDS),
        )

    def _update_schedule_holiday(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "schedule_id")
        hid = _path_id(params, "holiday_id")
        payload = _body(params, plain=("name", "start_date", "end_date"))
        _require_changes(payload, "update_schedule_holiday")
        return self._write_one(
            credentials,
            "PUT",
            f"/api/v2/business_hours/schedules/{sid}/holidays/{hid}.json",
            "holiday",
            payload,
            lambda o: _pick(o, _HOLIDAY_FIELDS),
        )

    def _delete_schedule_holiday(self, params: dict, credentials: dict) -> dict:
        sid = _path_id(params, "schedule_id")
        hid = _path_id(params, "holiday_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/business_hours/schedules/{sid}/holidays/{hid}.json",
            "holiday_id",
            "delete this holiday",
        )

    # -- Account configuration: audit and access logs -------------------------

    def _audit_log_query(self, params: dict) -> list[tuple[str, str]]:
        query: list[tuple[str, str]] = []
        for k in ("source_type", "action", "ip_address"):
            if params.get(k):
                query.append((f"filter[{k}]", str(params[k])))
        for k in ("source_id", "actor_id"):
            if params.get(k) is not None:
                query.append((f"filter[{k}]", str(_int_id(params[k], k))))
        if params.get("created_after") or params.get("created_before"):
            if not (params.get("created_after") and params.get("created_before")):
                raise ExecutionError(
                    BAD_REQUEST, "created_after and created_before go together"
                )
            query.append(("filter[created_at][]", str(params["created_after"])))
            query.append(("filter[created_at][]", str(params["created_before"])))
        return query

    def _list_audit_logs(self, params: dict, credentials: dict) -> dict:
        query = self._audit_log_query(params)
        if params.get("sort"):
            query.append(("sort", params["sort"]))
        query.extend(_cursor_query(params))
        resp = self._get(credentials, "/api/v2/audit_logs.json", query)
        return {
            "audit_logs": _pick_all(resp.get("audit_logs"), _AUDIT_LOG_FIELDS),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_audit_log(self, params: dict, credentials: dict) -> dict:
        lid = _path_id(params, "audit_log_id")
        return self._show(
            credentials,
            f"/api/v2/audit_logs/{lid}.json",
            "audit_log",
            lambda o: _pick(o, _AUDIT_LOG_FIELDS),
        )

    def _export_audit_logs(self, params: dict, credentials: dict) -> dict:
        self._send(
            credentials,
            "POST",
            "/api/v2/audit_logs/export.json",
            query=self._audit_log_query(params),
        )
        return {"export_requested": True}

    def _list_access_logs(self, params: dict, credentials: dict) -> dict:
        query: list[tuple[str, str]] = []
        for k in ("start", "end", "path", "browser_url"):
            if params.get(k):
                query.append((f"filter[{k}]", str(params[k])))
        if params.get("user_id") is not None:
            query.append(
                ("filter[user_id]", str(_int_id(params["user_id"], "user_id")))
            )
        if params.get("exclude_graphql") is not None:
            query.append(("filter[graphql]", _bool_str(params["exclude_graphql"])))
        if params.get("after"):
            query.append(("filter[after]", str(params["after"])))
        if params.get("sort"):
            query.append(("sort", params["sort"]))
        size = params.get("page[size]")
        query.append(("page[size]", str(_clamp(size if size else 100, 1, 2500))))
        resp = self._get(credentials, "/api/v2/access_logs.json", query)
        return {
            "access_logs": _pick_all(resp.get("access_logs"), _ACCESS_LOG_FIELDS),
            "meta": _strip_meta(resp.get("meta")),
        }

    # -- Webhooks -------------------------------------------------------------

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        query = _cursor_query(params)
        if params.get("name_contains"):
            query.append(("filter[name_contains]", str(params["name_contains"])))
        if params.get("status"):
            query.append(("filter[status]", params["status"]))
        if params.get("sort"):
            query.append(("sort", params["sort"]))
        resp = self._get(credentials, "/api/v2/webhooks", query)
        return {
            "webhooks": [_strip_webhook(w) for w in (resp.get("webhooks") or [])],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        wid = _path_token(params, "webhook_id")
        resp = self._get(credentials, f"/api/v2/webhooks/{wid}")
        return {"webhook": _strip_webhook(resp.get("webhook"))}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        for k in ("name", "endpoint", "http_method", "request_format"):
            _required(params, k)
        payload = _webhook_body(params)
        payload.setdefault("status", "active")
        query = []
        if params.get("clone_webhook_id"):
            query.append(("clone_webhook_id", _path_token(params, "clone_webhook_id")))
        resp = self._send(
            credentials,
            "POST",
            "/api/v2/webhooks",
            body={"webhook": payload},
            query=query,
        )
        return {"webhook": _strip_webhook(resp.get("webhook"))}

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        wid = _path_token(params, "webhook_id")
        payload = _webhook_body(params)
        _require_changes(payload, "update_webhook")
        self._send(
            credentials, "PATCH", f"/api/v2/webhooks/{wid}", body={"webhook": payload}
        )
        return {"updated": True, "webhook_id": wid}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        wid = _path_token(params, "webhook_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/webhooks/{wid}",
            "webhook_id",
            "delete this webhook",
        )

    def _test_webhook(self, params: dict, credentials: dict) -> dict:
        query = []
        request: dict[str, Any] = {}
        if params.get("webhook_id"):
            query.append(("webhook_id", _path_token(params, "webhook_id")))
        else:
            needed = ("endpoint", "http_method", "request_format")
            if any(params.get(k) in (None, "") for k in needed):
                raise ExecutionError(
                    BAD_REQUEST,
                    "give webhook_id, or endpoint with http_method and request_format",
                )
            request.update({k: params[k] for k in needed})
        if params.get("payload") is not None:
            request["payload"] = params["payload"]
        resp = self._send(
            credentials,
            "POST",
            "/api/v2/webhooks/test",
            body={"request": request},
            query=query,
        )
        return {"response": _pick(resp.get("response"), ("status", "headers", "body"))}

    def _list_webhook_invocations(self, params: dict, credentials: dict) -> dict:
        wid = _path_token(params, "webhook_id")
        query = _cursor_query(params)
        for k in ("from_ts", "to_ts", "status"):
            if params.get(k):
                query.append((f"filter[{k}]", str(params[k])))
        if params.get("sort"):
            query.append(("sort", params["sort"]))
        resp = self._get(credentials, f"/api/v2/webhooks/{wid}/invocations", query)
        return {
            "invocations": _pick_all(
                resp.get("invocations"),
                ("id", "status", "status_code", "latest_completed_at"),
            ),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _list_webhook_invocation_attempts(
        self, params: dict, credentials: dict
    ) -> dict:
        wid = _path_token(params, "webhook_id")
        iid = _path_token(params, "invocation_id")
        resp = self._get(
            credentials, f"/api/v2/webhooks/{wid}/invocations/{iid}/attempts"
        )
        return {
            "attempts": _pick_all(
                resp.get("attempts"),
                ("id", "invocation_id", "status", "status_code", "completed_at"),
            )
        }

    # -- Side conversations ---------------------------------------------------

    def _side_conversation_path(self, params: dict, suffix: str = "") -> str:
        ticket_id = _path_id(params, "ticket_id")
        sid = _path_token(params, "side_conversation_id")
        return f"/api/v2/tickets/{ticket_id}/side_conversations/{sid}{suffix}"

    def _list_side_conversations(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        resp = self._get(credentials, f"/api/v2/tickets/{ticket_id}/side_conversations")
        return {
            "side_conversations": _pick_all(
                resp.get("side_conversations"), _SIDE_CONVERSATION_FIELDS
            ),
            "next_page": resp.get("next_page"),
        }

    def _get_side_conversation(self, params: dict, credentials: dict) -> dict:
        return self._show(
            credentials,
            self._side_conversation_path(params),
            "side_conversation",
            lambda o: _pick(o, _SIDE_CONVERSATION_FIELDS),
        )

    def _create_side_conversation(self, params: dict, credentials: dict) -> dict:
        ticket_id = _path_id(params, "ticket_id")
        message = {
            "subject": _required(params, "subject"),
            "body": _required(params, "body"),
            "to": _side_conversation_to(params, required=True),
        }
        message.update(_body(params, plain=("html_body",)))
        resp = self._send(
            credentials,
            "POST",
            f"/api/v2/tickets/{ticket_id}/side_conversations",
            body={"message": message},
        )
        return _side_conversation_result(resp)

    def _update_side_conversation(self, params: dict, credentials: dict) -> dict:
        payload = _body(params, plain=("state", "subject"))
        _require_changes(payload, "update_side_conversation")
        return self._write_one(
            credentials,
            "PUT",
            self._side_conversation_path(params),
            "side_conversation",
            payload,
            lambda o: _pick(o, _SIDE_CONVERSATION_FIELDS),
        )

    def _reply_side_conversation(self, params: dict, credentials: dict) -> dict:
        message: dict[str, Any] = {"body": _required(params, "body")}
        message.update(_body(params, plain=("html_body",)))
        to = _side_conversation_to(params)
        if to:
            message["to"] = to
        resp = self._send(
            credentials,
            "POST",
            self._side_conversation_path(params, "/reply"),
            body={"message": message},
        )
        return _side_conversation_result(resp)

    def _list_side_conversation_events(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, self._side_conversation_path(params, "/events"))
        return {
            "events": _pick_all(resp.get("events"), _SIDE_CONVERSATION_EVENT_FIELDS),
            "next_page": resp.get("next_page"),
        }

    # -- Dynamic content ------------------------------------------------------

    def _list_dynamic_content_items(self, params: dict, credentials: dict) -> dict:
        return self._rule_list(params, credentials, "dynamic_content_item")

    def _get_dynamic_content_item(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(params, credentials, "dynamic_content_item", "item_id")

    def _create_dynamic_content_item(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(
            params,
            credentials,
            "dynamic_content_item",
            ("name", "default_locale_id", "variants"),
        )

    def _update_dynamic_content_item(self, params: dict, credentials: dict) -> dict:
        return self._rule_update(params, credentials, "dynamic_content_item", "item_id")

    def _delete_dynamic_content_item(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(params, credentials, "dynamic_content_item", "item_id")

    def _list_dynamic_content_variants(self, params: dict, credentials: dict) -> dict:
        item_id = _path_id(params, "item_id")
        resp = self._get(
            credentials, f"/api/v2/dynamic_content/items/{item_id}/variants.json"
        )
        return {"variants": _pick_all(resp.get("variants"), _VARIANT_FIELDS)}

    def _get_dynamic_content_variant(self, params: dict, credentials: dict) -> dict:
        item_id = _path_id(params, "item_id")
        vid = _path_id(params, "variant_id")
        return self._show(
            credentials,
            f"/api/v2/dynamic_content/items/{item_id}/variants/{vid}.json",
            "variant",
            lambda o: _pick(o, _VARIANT_FIELDS),
        )

    def _create_dynamic_content_variant(self, params: dict, credentials: dict) -> dict:
        item_id = _path_id(params, "item_id")
        _required(params, "locale_id")
        _required(params, "content")
        return self._write_one(
            credentials,
            "POST",
            f"/api/v2/dynamic_content/items/{item_id}/variants.json",
            "variant",
            _variant_body(params),
            lambda o: _pick(o, _VARIANT_FIELDS),
        )

    def _update_dynamic_content_variant(self, params: dict, credentials: dict) -> dict:
        item_id = _path_id(params, "item_id")
        vid = _path_id(params, "variant_id")
        payload = _variant_body(params)
        _require_changes(payload, "update_dynamic_content_variant")
        return self._write_one(
            credentials,
            "PUT",
            f"/api/v2/dynamic_content/items/{item_id}/variants/{vid}.json",
            "variant",
            payload,
            lambda o: _pick(o, _VARIANT_FIELDS),
        )

    def _delete_dynamic_content_variant(self, params: dict, credentials: dict) -> dict:
        item_id = _path_id(params, "item_id")
        vid = _path_id(params, "variant_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/dynamic_content/items/{item_id}/variants/{vid}.json",
            "variant_id",
            "delete this variant",
        )

    # -- Users: bulk ----------------------------------------------------------

    def _create_many_users(self, params: dict, credentials: dict) -> dict:
        users = _object_list(params, "users")
        resp = self._send(
            credentials,
            "POST",
            "/api/v2/users/create_many.json",
            body={"users": [_bulk_user(u) for u in users]},
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    def _create_or_update_user(self, params: dict, credentials: dict) -> dict:
        user = _bulk_user(params)
        if not user.get("email") and not user.get("external_id"):
            raise ExecutionError(
                BAD_REQUEST, "email or external_id is required to match the user"
            )
        resp = self._send(
            credentials,
            "POST",
            "/api/v2/users/create_or_update.json",
            body={"user": user},
        )
        return {"user": _strip_user(resp.get("user"), include_full=True)}

    def _create_or_update_many_users(self, params: dict, credentials: dict) -> dict:
        users = _object_list(params, "users")
        resp = self._send(
            credentials,
            "POST",
            "/api/v2/users/create_or_update_many.json",
            body={"users": [_bulk_user(u) for u in users]},
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    def _update_many_users(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "user_ids")
        user = _user_changes(params)
        _require_changes(user, "update_many_users")
        resp = self._send(
            credentials,
            "PUT",
            "/api/v2/users/update_many.json",
            body={"user": user},
            query=[("ids", ids)],
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    def _delete_many_users(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "user_ids")
        _require_confirm(params, "delete these users")
        resp = self._send(
            credentials,
            "DELETE",
            "/api/v2/users/destroy_many.json",
            query=[("ids", ids)],
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    # -- Organizations: bulk and subscriptions --------------------------------

    def _show_many_organizations(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "organization_ids")
        resp = self._get(
            credentials, "/api/v2/organizations/show_many.json", [("ids", ids)]
        )
        return {
            "organizations": [
                _strip_organization(o, include_full=True)
                for o in (resp.get("organizations") or [])
            ]
        }

    def _count_organizations(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, "/api/v2/organizations/count.json")
        return {"count": _pick(resp.get("count"), ("value", "refreshed_at"))}

    def _create_many_organizations(self, params: dict, credentials: dict) -> dict:
        orgs = _object_list(params, "organizations")
        body = [{"name": _required(o, "name"), **_organization_body(o)} for o in orgs]
        resp = self._send(
            credentials,
            "POST",
            "/api/v2/organizations/create_many.json",
            body={"organizations": body},
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    def _create_or_update_organization(self, params: dict, credentials: dict) -> dict:
        payload = _organization_body(params)
        payload.update(_body(params, plain=("name",), ids=("organization_id",)))
        if "organization_id" in payload:
            payload["id"] = payload.pop("organization_id")
        if not payload.get("id") and not payload.get("external_id"):
            raise ExecutionError(
                BAD_REQUEST,
                "organization_id or external_id is required to match the organization",
            )
        return self._write_one(
            credentials,
            "POST",
            "/api/v2/organizations/create_or_update.json",
            "organization",
            payload,
            lambda o: _strip_organization(o, include_full=True),
        )

    def _update_many_organizations(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "organization_ids")
        payload = _organization_body(params)
        _require_changes(payload, "update_many_organizations")
        resp = self._send(
            credentials,
            "PUT",
            "/api/v2/organizations/update_many.json",
            body={"organization": payload},
            query=[("ids", ids)],
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    def _delete_many_organizations(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "organization_ids")
        _require_confirm(params, "delete these organizations")
        resp = self._send(
            credentials,
            "DELETE",
            "/api/v2/organizations/destroy_many.json",
            query=[("ids", ids)],
        )
        return {"job_status": _strip_job_status(resp.get("job_status"))}

    def _list_organization_subscriptions(self, params: dict, credentials: dict) -> dict:
        if params.get("organization_id") and params.get("user_id"):
            raise ExecutionError(
                BAD_REQUEST, "pass organization_id or user_id, not both"
            )
        if params.get("organization_id"):
            oid = _path_id(params, "organization_id")
            path = f"/api/v2/organizations/{oid}/subscriptions.json"
        elif params.get("user_id"):
            uid = _path_id(params, "user_id")
            path = f"/api/v2/users/{uid}/organization_subscriptions.json"
        else:
            path = "/api/v2/organization_subscriptions.json"
        resp = self._get(credentials, path, _cursor_query(params))
        return {
            "organization_subscriptions": _pick_all(
                resp.get("organization_subscriptions"), _ORG_SUBSCRIPTION_FIELDS
            ),
            "meta": _strip_meta(resp.get("meta")),
        }

    def _get_organization_subscription(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(
            params,
            credentials,
            "organization_subscription",
            "organization_subscription_id",
        )

    def _create_organization_subscription(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._rule_create(
            params,
            credentials,
            "organization_subscription",
            ("user_id", "organization_id"),
        )

    def _delete_organization_subscription(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._rule_delete(
            params,
            credentials,
            "organization_subscription",
            "organization_subscription_id",
        )

    # -- Groups: counts and assignable memberships ----------------------------

    def _count_groups(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, "/api/v2/groups/count.json")
        return {"count": _pick(resp.get("count"), ("value", "refreshed_at"))}

    def _list_assignable_group_memberships(
        self, params: dict, credentials: dict
    ) -> dict:
        resp = self._get(
            credentials,
            "/api/v2/group_memberships/assignable.json",
            _cursor_query(params),
        )
        return {
            "group_memberships": _pick_all(
                resp.get("group_memberships"), _GROUP_MEMBERSHIP_FIELDS
            ),
            "meta": _strip_meta(resp.get("meta")),
        }

    # -- Business rules: views, macros and triggers extras --------------------

    def _execute_view(self, params: dict, credentials: dict) -> dict:
        view_id = _path_id(params, "view_id")
        query = _cursor_query(params)
        for k in ("sort_by", "sort_order", "group_by", "group_order"):
            if params.get(k):
                query.append((k, str(params[k])))
        resp = self._get(credentials, f"/api/v2/views/{view_id}/execute.json", query)
        return _view_rows(resp)

    def _preview_view(self, params: dict, credentials: dict) -> dict:
        view = _body(params, plain=("all", "any", "output"))
        if not view.get("all") and not view.get("any"):
            raise ExecutionError(BAD_REQUEST, "preview_view requires all or any")
        resp = self._send(
            credentials, "POST", "/api/v2/views/preview.json", body={"view": view}
        )
        return _view_rows(resp)

    def _show_many_views(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "view_ids")
        query = [("ids", ids)]
        if params.get("active") is not None:
            query.append(("active", _bool_str(params["active"])))
        resp = self._get(credentials, "/api/v2/views/show_many.json", query)
        return {"views": _pick_all(resp.get("views"), _VIEW_FIELDS)}

    def _count_many_views(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "view_ids", max_items=20)
        resp = self._get(credentials, "/api/v2/views/count_many.json", [("ids", ids)])
        return {
            "view_counts": _pick_all(
                resp.get("view_counts"), ("view_id", "value", "pretty", "fresh")
            )
        }

    def _list_macro_categories(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, "/api/v2/macros/categories.json")
        return {"categories": [c for c in (resp.get("categories") or []) if c]}

    def _list_macro_actions(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, "/api/v2/macros/actions.json")
        return {
            "actions": [a for a in (resp.get("actions") or []) if isinstance(a, dict)]
        }

    def _list_macro_definitions(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, "/api/v2/macros/definitions.json")
        definitions = resp.get("definitions")
        return {"definitions": definitions if isinstance(definitions, dict) else {}}

    def _preview_macro(self, params: dict, credentials: dict) -> dict:
        macro_id = _path_id(params, "macro_id")
        resp = self._get(credentials, f"/api/v2/macros/{macro_id}/apply.json")
        result = resp.get("result")
        return {"result": result if isinstance(result, dict) else {}}

    def _list_trigger_definitions(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, "/api/v2/triggers/definitions.json")
        definitions = resp.get("definitions")
        return {"definitions": definitions if isinstance(definitions, dict) else {}}

    def _reorder_triggers(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "trigger_ids", max_items=1000)
        resp = self._send(
            credentials,
            "PUT",
            "/api/v2/triggers/reorder.json",
            body={"trigger_ids": [int(i) for i in ids.split(",")]},
        )
        return {"triggers": _pick_all(resp.get("triggers"), _TRIGGER_FIELDS)}

    # -- Business rules: group SLAs and deletion schedules --------------------

    def _list_group_sla_policies(self, params: dict, credentials: dict) -> dict:
        return self._rule_list(params, credentials, "group_sla_policy")

    def _get_group_sla_policy(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(
            params, credentials, "group_sla_policy", "group_sla_policy_id"
        )

    def _create_group_sla_policy(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(
            params, credentials, "group_sla_policy", ("title", "policy_metrics")
        )

    def _update_group_sla_policy(self, params: dict, credentials: dict) -> dict:
        return self._rule_update(
            params, credentials, "group_sla_policy", "group_sla_policy_id"
        )

    def _delete_group_sla_policy(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(
            params, credentials, "group_sla_policy", "group_sla_policy_id"
        )

    def _list_deletion_schedules(self, params: dict, credentials: dict) -> dict:
        return self._rule_list(params, credentials, "deletion_schedule")

    def _get_deletion_schedule(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(
            params, credentials, "deletion_schedule", "deletion_schedule_id"
        )

    def _create_deletion_schedule(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(
            params, credentials, "deletion_schedule", ("title", "object", "conditions")
        )

    def _update_deletion_schedule(self, params: dict, credentials: dict) -> dict:
        return self._rule_update(
            params, credentials, "deletion_schedule", "deletion_schedule_id"
        )

    def _delete_deletion_schedule(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(
            params, credentials, "deletion_schedule", "deletion_schedule_id"
        )

    # -- Skills-based routing -------------------------------------------------

    def _list_routing_attributes(self, params: dict, credentials: dict) -> dict:
        return self._rule_list(params, credentials, "routing_attribute")

    def _get_routing_attribute(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(params, credentials, "routing_attribute", "attribute_id")

    def _create_routing_attribute(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(params, credentials, "routing_attribute", ("name",))

    def _update_routing_attribute(self, params: dict, credentials: dict) -> dict:
        return self._rule_update(
            params, credentials, "routing_attribute", "attribute_id"
        )

    def _delete_routing_attribute(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(
            params, credentials, "routing_attribute", "attribute_id"
        )

    def _list_routing_attribute_definitions(
        self, params: dict, credentials: dict
    ) -> dict:
        resp = self._get(credentials, "/api/v2/routing/attributes/definitions.json")
        definitions = resp.get("definitions")
        return {"definitions": definitions if isinstance(definitions, dict) else {}}

    def _list_routing_attribute_values(self, params: dict, credentials: dict) -> dict:
        aid = _path_id(params, "attribute_id")
        resp = self._get(credentials, f"/api/v2/routing/attributes/{aid}/values.json")
        return {
            "attribute_values": _pick_all(
                resp.get("attribute_values"), _ATTRIBUTE_VALUE_FIELDS
            )
        }

    def _get_routing_attribute_value(self, params: dict, credentials: dict) -> dict:
        aid = _path_id(params, "attribute_id")
        vid = _path_id(params, "attribute_value_id")
        return self._show(
            credentials,
            f"/api/v2/routing/attributes/{aid}/values/{vid}.json",
            "attribute_value",
            lambda o: _pick(o, _ATTRIBUTE_VALUE_FIELDS),
        )

    def _create_routing_attribute_value(self, params: dict, credentials: dict) -> dict:
        aid = _path_id(params, "attribute_id")
        return self._write_one(
            credentials,
            "POST",
            f"/api/v2/routing/attributes/{aid}/values.json",
            "attribute_value",
            {"name": _required(params, "name")},
            lambda o: _pick(o, _ATTRIBUTE_VALUE_FIELDS),
        )

    def _update_routing_attribute_value(self, params: dict, credentials: dict) -> dict:
        aid = _path_id(params, "attribute_id")
        vid = _path_id(params, "attribute_value_id")
        return self._write_one(
            credentials,
            "PATCH",
            f"/api/v2/routing/attributes/{aid}/values/{vid}.json",
            "attribute_value",
            {"name": _required(params, "name")},
            lambda o: _pick(o, _ATTRIBUTE_VALUE_FIELDS),
        )

    def _delete_routing_attribute_value(self, params: dict, credentials: dict) -> dict:
        aid = _path_id(params, "attribute_id")
        vid = _path_id(params, "attribute_value_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/routing/attributes/{aid}/values/{vid}.json",
            "attribute_value_id",
            "delete this attribute value",
        )

    def _routing_instance_path(self, params: dict) -> str:
        if params.get("user_id") and params.get("ticket_id"):
            raise ExecutionError(BAD_REQUEST, "pass user_id or ticket_id, not both")
        if params.get("user_id"):
            return f"/api/v2/routing/agents/{_path_id(params, 'user_id')}/instance_values.json"
        if params.get("ticket_id"):
            return f"/api/v2/routing/tickets/{_path_id(params, 'ticket_id')}/instance_values.json"
        raise ExecutionError(BAD_REQUEST, "user_id or ticket_id is required")

    def _list_routing_instance_values(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, self._routing_instance_path(params))
        return {
            "attribute_values": _pick_all(
                resp.get("attribute_values"), _ATTRIBUTE_VALUE_FIELDS
            )
        }

    def _set_routing_instance_values(self, params: dict, credentials: dict) -> dict:
        path = self._routing_instance_path(params)
        values = _required(params, "attribute_value_ids")
        if not isinstance(values, list):
            raise ExecutionError(BAD_REQUEST, "attribute_value_ids must be an array")
        resp = self._send(
            credentials,
            "POST",
            path,
            body={
                "attribute_value_ids": [
                    str(_int_id(v, "attribute_value_ids")) for v in values
                ]
            },
        )
        return {
            "attribute_values": _pick_all(
                resp.get("attribute_values"), _ATTRIBUTE_VALUE_FIELDS
            )
        }

    # -- Contextual workspaces and bookmarks ----------------------------------

    def _list_workspaces(self, params: dict, credentials: dict) -> dict:
        return self._rule_list(params, credentials, "workspace")

    def _get_workspace(self, params: dict, credentials: dict) -> dict:
        return self._rule_get(params, credentials, "workspace", "workspace_id")

    def _create_workspace(self, params: dict, credentials: dict) -> dict:
        return self._rule_create(
            params, credentials, "workspace", ("title", "conditions")
        )

    def _update_workspace(self, params: dict, credentials: dict) -> dict:
        return self._rule_update(params, credentials, "workspace", "workspace_id")

    def _delete_workspace(self, params: dict, credentials: dict) -> dict:
        return self._rule_delete(params, credentials, "workspace", "workspace_id")

    def _delete_many_workspaces(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "workspace_ids")
        _require_confirm(params, "delete these workspaces")
        self._send(
            credentials,
            "DELETE",
            "/api/v2/workspaces/destroy_many.json",
            query=[("ids", ids)],
        )
        return {"deleted": True, "workspace_ids": ids.split(",")}

    def _reorder_workspaces(self, params: dict, credentials: dict) -> dict:
        ids = _id_csv(params, "workspace_ids", max_items=500)
        self._send(
            credentials,
            "PUT",
            "/api/v2/workspaces/reorder.json",
            body={"ids": [int(i) for i in ids.split(",")]},
        )
        return {"reordered": True, "workspace_ids": ids.split(",")}

    def _list_bookmarks(self, params: dict, credentials: dict) -> dict:
        resp = self._get(credentials, "/api/v2/bookmarks.json", _cursor_query(params))
        return {
            "bookmarks": [_strip_bookmark(b) for b in (resp.get("bookmarks") or [])],
            "meta": _strip_meta(resp.get("meta")),
        }

    def _create_bookmark(self, params: dict, credentials: dict) -> dict:
        ticket_id = _int_id(_required(params, "ticket_id"), "ticket_id")
        resp = self._send(
            credentials,
            "POST",
            "/api/v2/bookmarks.json",
            body={"bookmark": {"ticket_id": ticket_id}},
        )
        return {"bookmark": _strip_bookmark(resp.get("bookmark"))}

    def _delete_bookmark(self, params: dict, credentials: dict) -> dict:
        bid = _path_id(params, "bookmark_id")
        return self._destroy(
            params,
            credentials,
            f"/api/v2/bookmarks/{bid}.json",
            "bookmark_id",
            "delete this bookmark",
        )


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _path_id(params: dict, name: str) -> str:
    """Return a numeric Zendesk ID safe to interpolate into a URL path."""
    value = str(_required(params, name)).strip()
    if not value.isdigit():
        raise ExecutionError(BAD_REQUEST, f"{name} must be a numeric id")
    return value


def _path_token(params: dict, name: str) -> str:
    """Return an alphanumeric (non-numeric) ID safe to put in a URL path."""
    value = str(_required(params, name)).strip()
    if not TOKEN_RE.match(value):
        raise ExecutionError(BAD_REQUEST, f"{name} has an invalid format")
    return value


def _upload_bytes(params: dict) -> bytes:
    encoded = _required(params, "content_base64")
    try:
        data = base64.b64decode(str(encoded), validate=True)
    except (binascii.Error, ValueError) as e:
        raise ExecutionError(BAD_REQUEST, "content_base64 is not valid base64") from e
    if not data:
        raise ExecutionError(BAD_REQUEST, "file content is empty")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ExecutionError(BAD_REQUEST, "file is larger than 2 MB")
    return data


def _upload_tokens(values: Any) -> list[str]:
    if not isinstance(values, list) or len(values) > 50:
        raise ExecutionError(BAD_REQUEST, "uploads must be an array of up to 50 tokens")
    tokens = [str(v).strip() for v in values]
    if not all(TOKEN_RE.match(t) for t in tokens):
        raise ExecutionError(BAD_REQUEST, "uploads has a token with an invalid format")
    return tokens


def _id_csv(params: dict, name: str, max_items: int = 100) -> str:
    values = _required(params, name)
    if not isinstance(values, list) or not values:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty array")
    if len(values) > max_items:
        raise ExecutionError(BAD_REQUEST, f"{name} accepts at most {max_items} ids")
    return ",".join(str(_int_id(v, name)) for v in values)


def _require_confirm(params: dict, action: str) -> None:
    if params.get("confirm") is not True:
        raise ExecutionError(BAD_REQUEST, f"set confirm to true to {action}")


def _cursor_query(params: dict, default_size: int = 100) -> list[tuple[str, str]]:
    query = _page_query(params, default_size=default_size)
    if params.get("page[after]"):
        query.append(("page[after]", str(params["page[after]"])))
    return query


def _bool_str(value: Any) -> str:
    return "true" if value else "false"


def _body(
    params: dict,
    plain: tuple[str, ...] = (),
    ids: tuple[str, ...] = (),
    id_lists: tuple[str, ...] = (),
) -> dict:
    """Copy the provided optional params into a request body, coercing IDs."""
    out: dict[str, Any] = {}
    for k in plain:
        if params.get(k) is not None:
            out[k] = params[k]
    for k in ids:
        if params.get(k) is not None:
            out[k] = _int_id(params[k], k)
    for k in id_lists:
        if params.get(k) is not None:
            out[k] = [_int_id(v, k) for v in params[k]]
    return out


def _pick(obj: Any, fields: tuple[str, ...]) -> Optional[dict]:
    """Allowlist ``fields`` from ``obj``; ``*_id``/``*_ids`` values become strings."""
    if not isinstance(obj, dict):
        return None
    out: dict[str, Any] = {}
    for f in fields:
        v = obj.get(f)
        if f == "id" or f.endswith("_id"):
            v = _id_str(v)
        elif f.endswith("_ids") and isinstance(v, list):
            v = [_id_str(x) for x in v]
        out[f] = v
    return out


def _pick_all(items: Any, fields: tuple[str, ...]) -> list[dict]:
    return [_pick(i, fields) for i in (items or []) if isinstance(i, dict)]


def _locale(params: dict, required: bool = False) -> Optional[str]:
    value = params.get("locale")
    if value in (None, ""):
        if required:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: locale")
        return None
    value = str(value).strip().lower()
    if not LOCALE_RE.match(value):
        raise ExecutionError(BAD_REQUEST, "locale must look like en-us")
    return value


def _hc_base(params: dict) -> str:
    """Help Center base path, locale-scoped when the caller passes a locale."""
    locale = _locale(params)
    return f"/api/v2/help_center/{locale}" if locale else "/api/v2/help_center"


def _require_changes(payload: dict, capability: str) -> None:
    if not payload:
        raise ExecutionError(
            BAD_REQUEST, f"{capability} requires at least one field to change"
        )


def _clamp(value, low: int, high: int, name: str = "page size") -> int:
    n = _int_param(value, name) if value is not None else low
    return max(low, min(n, high))


def _int_param(value: Any, name: str) -> int:
    if isinstance(value, bool):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer")
    try:
        return int(value)
    except (TypeError, ValueError) as e:
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer") from e


def _int_id(value: Any, name: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as e:
        raise ExecutionError(BAD_REQUEST, f"{name} must be an integer id") from e


def _id_str(value: Any) -> Optional[str]:
    """Normalize Zendesk numeric IDs to strings so resolver paths work uniformly."""
    if value is None:
        return None
    return str(value)


def _page_query(params: dict, default_size: int = 100) -> list[tuple[str, str]]:
    """Build a Zendesk cursor-pagination ``page[size]`` query fragment."""
    size = params.get("page[size]")
    n = _clamp(size if size is not None else default_size, 1, 100)
    return [("page[size]", str(n))]


def _strip_meta(meta: Optional[dict]) -> dict:
    if not isinstance(meta, dict):
        return {}
    return {
        "has_more": meta.get("has_more"),
        "after_cursor": meta.get("after_cursor"),
    }


def _strip_ticket(t: Optional[dict], include_full: bool = False) -> Optional[dict]:
    if not isinstance(t, dict):
        return t
    out: dict[str, Any] = {
        "id": _id_str(t.get("id")),
        "subject": t.get("subject"),
        "status": t.get("status"),
        "priority": t.get("priority"),
        "type": t.get("type"),
        "requester_id": _id_str(t.get("requester_id")),
        "assignee_id": _id_str(t.get("assignee_id")),
        "group_id": _id_str(t.get("group_id")),
        "tags": t.get("tags") or [],
        "created_at": t.get("created_at"),
        "updated_at": t.get("updated_at"),
    }
    if include_full:
        out["description"] = t.get("description")
        out["url"] = t.get("url")
        out["organization_id"] = _id_str(t.get("organization_id"))
        out["submitter_id"] = _id_str(t.get("submitter_id"))
        out["external_id"] = t.get("external_id")
        out["due_at"] = t.get("due_at")
        out["satisfaction_rating"] = t.get("satisfaction_rating")
        out["custom_fields"] = t.get("custom_fields") or []
        out["via"] = _strip_via(t.get("via"))
    return out


def _strip_via(via: Optional[dict]) -> Optional[dict]:
    if not isinstance(via, dict):
        return None
    return {
        "channel": via.get("channel"),
        "source": via.get("source"),
    }


def _strip_user(u: Optional[dict], include_full: bool = False) -> Optional[dict]:
    if not isinstance(u, dict):
        return u
    out: dict[str, Any] = {
        "id": _id_str(u.get("id")),
        "name": u.get("name"),
        "email": u.get("email"),
        "role": u.get("role"),
        "active": u.get("active"),
    }
    if include_full:
        out["external_id"] = u.get("external_id")
        out["organization_id"] = _id_str(u.get("organization_id"))
        out["phone"] = u.get("phone")
        out["tags"] = u.get("tags") or []
        out["user_fields"] = u.get("user_fields") or {}
        out["created_at"] = u.get("created_at")
        out["updated_at"] = u.get("updated_at")
        out["time_zone"] = u.get("time_zone")
        out["locale"] = u.get("locale")
        out["verified"] = u.get("verified")
    return out


def _strip_comment(c: dict) -> dict:
    return {
        "id": _id_str(c.get("id")),
        "type": c.get("type"),
        "body": c.get("body"),
        "html_body": c.get("html_body"),
        "public": c.get("public"),
        "author_id": _id_str(c.get("author_id")),
        "attachments": [_strip_attachment(a) for a in (c.get("attachments") or [])],
        "created_at": c.get("created_at"),
    }


def _strip_attachment(a: dict) -> dict:
    return {
        "id": _id_str(a.get("id")),
        "file_name": a.get("file_name"),
        "content_url": a.get("content_url"),
        "content_type": a.get("content_type"),
        "size": a.get("size"),
        "inline": a.get("inline"),
    }


def _strip_organization(
    o: Optional[dict], include_full: bool = False
) -> Optional[dict]:
    if not isinstance(o, dict):
        return o
    out: dict[str, Any] = {
        "id": _id_str(o.get("id")),
        "name": o.get("name"),
        "domain_names": list(o.get("domain_names") or []),
        "tags": list(o.get("tags") or []),
        "created_at": o.get("created_at"),
        "updated_at": o.get("updated_at"),
    }
    if include_full:
        out["external_id"] = o.get("external_id")
        out["details"] = o.get("details")
        out["notes"] = o.get("notes")
        out["group_id"] = _id_str(o.get("group_id"))
        out["shared_tickets"] = o.get("shared_tickets")
        out["shared_comments"] = o.get("shared_comments")
        out["organization_fields"] = o.get("organization_fields") or {}
    return out


def _strip_audit(audit: Optional[dict]) -> Optional[dict]:
    if not isinstance(audit, dict):
        return None
    events = audit.get("events") or []
    return {
        "id": _id_str(audit.get("id")),
        "ticket_id": _id_str(audit.get("ticket_id")),
        "created_at": audit.get("created_at"),
        "author_id": _id_str(audit.get("author_id")),
        "events": [
            {
                "id": _id_str(e.get("id")),
                "type": e.get("type"),
                "body": e.get("body"),
                "public": e.get("public"),
            }
            for e in events
            if isinstance(e, dict)
        ],
    }


_RELATED_FIELDS = (
    "topic_id",
    "jira_issue_ids",
    "followup_source_ids",
    "from_archive",
    "incidents",
    "twitter",
)

_METRIC_FIELDS = (
    "id",
    "ticket_id",
    "group_stations",
    "assignee_stations",
    "reopens",
    "replies",
    "assignee_updated_at",
    "requester_updated_at",
    "status_updated_at",
    "initially_assigned_at",
    "assigned_at",
    "solved_at",
    "latest_comment_added_at",
    "reply_time_in_minutes",
    "first_resolution_time_in_minutes",
    "full_resolution_time_in_minutes",
    "agent_wait_time_in_minutes",
    "requester_wait_time_in_minutes",
    "on_hold_time_in_minutes",
    "created_at",
    "updated_at",
)

_SUSPENDED_FIELDS = (
    "id",
    "subject",
    "content",
    "cause",
    "cause_id",
    "ticket_id",
    "brand_id",
    "recipient",
    "author",
    "via",
    "created_at",
    "updated_at",
)


def _strip_job_status(job: Optional[dict]) -> Optional[dict]:
    if not isinstance(job, dict):
        return None
    return {
        "id": job.get("id"),
        "job_type": job.get("job_type"),
        "status": job.get("status"),
        "total": job.get("total"),
        "progress": job.get("progress"),
        "message": job.get("message"),
        "results": job.get("results"),
    }


def _strip_audit_full(audit: Optional[dict]) -> Optional[dict]:
    if not isinstance(audit, dict):
        return None
    return {
        "id": _id_str(audit.get("id")),
        "ticket_id": _id_str(audit.get("ticket_id")),
        "author_id": _id_str(audit.get("author_id")),
        "created_at": audit.get("created_at"),
        "via": _strip_via(audit.get("via")),
        "events": [
            {
                "id": _id_str(e.get("id")),
                "type": e.get("type"),
                "field_name": e.get("field_name"),
                "value": e.get("value"),
                "previous_value": e.get("previous_value"),
                "body": e.get("body"),
                "public": e.get("public"),
            }
            for e in (audit.get("events") or [])
            if isinstance(e, dict)
        ],
    }


def _strip_deleted_ticket(t: dict) -> dict:
    actor = t.get("actor") if isinstance(t.get("actor"), dict) else {}
    return {
        "id": _id_str(t.get("id")),
        "subject": t.get("subject"),
        "description": t.get("description"),
        "previous_state": t.get("previous_state"),
        "deleted_at": t.get("deleted_at"),
        "actor": {"id": _id_str(actor.get("id")), "name": actor.get("name")},
    }


_TICKET_FIELD_FIELDS = (
    "id",
    "type",
    "title",
    "raw_title",
    "description",
    "agent_description",
    "position",
    "active",
    "required",
    "collapsed_for_agents",
    "visible_in_portal",
    "editable_in_portal",
    "required_in_portal",
    "title_in_portal",
    "tag",
    "removable",
    "created_at",
    "updated_at",
)

_TICKET_FIELD_WRITABLE = (
    "description",
    "agent_description",
    "position",
    "active",
    "required",
    "collapsed_for_agents",
    "visible_in_portal",
    "editable_in_portal",
    "required_in_portal",
    "title_in_portal",
    "tag",
)

_TICKET_FORM_FIELDS = (
    "id",
    "name",
    "display_name",
    "raw_name",
    "position",
    "active",
    "default",
    "end_user_visible",
    "in_all_brands",
    "restricted_brand_ids",
    "ticket_field_ids",
    "agent_conditions",
    "end_user_conditions",
    "created_at",
    "updated_at",
)

_CUSTOM_STATUS_FIELDS = (
    "id",
    "status_category",
    "agent_label",
    "end_user_label",
    "description",
    "end_user_description",
    "active",
    "default",
    "created_at",
    "updated_at",
)

_CUSTOM_STATUS_WRITABLE = (
    "end_user_label",
    "description",
    "end_user_description",
    "active",
)


def _strip_ticket_field(f: Optional[dict]) -> Optional[dict]:
    out = _pick(f, _TICKET_FIELD_FIELDS)
    if out is None:
        return None
    out["custom_field_options"] = [
        {
            "id": _id_str(o.get("id")),
            "name": o.get("name"),
            "value": o.get("value"),
            "default": o.get("default"),
        }
        for o in (f.get("custom_field_options") or [])
        if isinstance(o, dict)
    ]
    return out


def _ticket_field_body(params: dict) -> dict:
    payload = _body(params, plain=_TICKET_FIELD_WRITABLE)
    if params.get("custom_field_options") is not None:
        payload["custom_field_options"] = [
            {"name": o.get("name"), "value": o.get("value")}
            for o in params["custom_field_options"]
            if isinstance(o, dict)
        ]
    return payload


def _ticket_form_body(params: dict) -> dict:
    return _body(
        params,
        plain=(
            "display_name",
            "position",
            "active",
            "default",
            "end_user_visible",
            "in_all_brands",
        ),
        id_lists=("ticket_field_ids", "restricted_brand_ids"),
    )


_IDENTITY_FIELDS = (
    "id",
    "user_id",
    "type",
    "value",
    "verified",
    "primary",
    "deliverable_state",
    "undeliverable_count",
    "created_at",
    "updated_at",
)

_CUSTOM_FIELD_FIELDS = (
    "id",
    "key",
    "type",
    "title",
    "raw_title",
    "description",
    "position",
    "active",
    "system",
    "regexp_for_validation",
    "tag",
    "created_at",
    "updated_at",
)


def _strip_custom_field(f: Optional[dict]) -> Optional[dict]:
    """Shape a user or organization field definition."""
    out = _pick(f, _CUSTOM_FIELD_FIELDS)
    if out is None:
        return None
    out["custom_field_options"] = [
        {"id": _id_str(o.get("id")), "name": o.get("name"), "value": o.get("value")}
        for o in (f.get("custom_field_options") or [])
        if isinstance(o, dict)
    ]
    return out


def _custom_field_body(params: dict) -> dict:
    payload = _body(
        params,
        plain=("description", "position", "active", "regexp_for_validation", "tag"),
    )
    if params.get("custom_field_options") is not None:
        payload["custom_field_options"] = [
            {"name": o.get("name"), "value": o.get("value")}
            for o in params["custom_field_options"]
            if isinstance(o, dict)
        ]
    return payload


_ORG_MEMBERSHIP_FIELDS = (
    "id",
    "user_id",
    "organization_id",
    "organization_name",
    "default",
    "view_tickets",
    "created_at",
    "updated_at",
)


def _organization_body(params: dict) -> dict:
    payload = _body(
        params,
        plain=(
            "details",
            "notes",
            "external_id",
            "shared_tickets",
            "shared_comments",
            "domain_names",
            "tags",
        ),
        ids=("group_id",),
    )
    if params.get("organization_fields") is not None:
        payload["organization_fields"] = dict(params["organization_fields"])
    return payload


_ORG_MERGE_FIELDS = ("id", "loser_id", "winner_id", "status", "url")

_GROUP_FIELDS = (
    "id",
    "name",
    "description",
    "default",
    "is_public",
    "deleted",
    "created_at",
    "updated_at",
)

_GROUP_MEMBERSHIP_FIELDS = (
    "id",
    "user_id",
    "group_id",
    "default",
    "created_at",
    "updated_at",
)


_TRIGGER_FIELDS = (
    "id",
    "title",
    "raw_title",
    "description",
    "active",
    "position",
    "default",
    "category_id",
    "conditions",
    "actions",
    "created_at",
    "updated_at",
)

_TRIGGER_CATEGORY_FIELDS = ("id", "name", "position", "created_at", "updated_at")

_AUTOMATION_FIELDS = (
    "id",
    "title",
    "raw_title",
    "active",
    "position",
    "default",
    "conditions",
    "actions",
    "created_at",
    "updated_at",
)

_MACRO_FIELDS = (
    "id",
    "title",
    "raw_title",
    "description",
    "active",
    "position",
    "default",
    "restriction",
    "actions",
    "created_at",
    "updated_at",
)

_VIEW_FIELDS = (
    "id",
    "title",
    "raw_title",
    "description",
    "active",
    "position",
    "default",
    "restriction",
    "conditions",
    "execution",
    "created_at",
    "updated_at",
)

_SLA_POLICY_FIELDS = (
    "id",
    "title",
    "description",
    "position",
    "filter",
    "policy_metrics",
    "created_at",
    "updated_at",
)

_SHARING_AGREEMENT_FIELDS = (
    "id",
    "name",
    "type",
    "partner_name",
    "remote_subdomain",
    "status",
    "created_at",
    "updated_at",
)

_BRAND_FIELDS = (
    "id",
    "name",
    "subdomain",
    "brand_url",
    "host_mapping",
    "has_help_center",
    "help_center_state",
    "active",
    "default",
    "is_deleted",
    "signature_template",
    "ticket_form_ids",
    "created_at",
    "updated_at",
)

_SUPPORT_ADDRESS_FIELDS = (
    "id",
    "brand_id",
    "email",
    "name",
    "default",
    "forwarding_status",
    "spf_status",
    "cname_status",
    "domain_verification_status",
    "created_at",
    "updated_at",
)

_CUSTOM_ROLE_FIELDS = (
    "id",
    "name",
    "description",
    "role_type",
    "team_member_count",
    "configuration",
    "created_at",
    "updated_at",
)

_SCHEDULE_FIELDS = ("id", "name", "time_zone", "intervals", "created_at", "updated_at")

_DYNAMIC_CONTENT_ITEM_FIELDS = (
    "id",
    "name",
    "placeholder",
    "default_locale_id",
    "outdated",
    "variants",
    "created_at",
    "updated_at",
)

_GROUP_SLA_POLICY_FIELDS = (
    "id",
    "title",
    "description",
    "position",
    "filter",
    "policy_metrics",
    "created_at",
    "updated_at",
)

_DELETION_SCHEDULE_FIELDS = (
    "id",
    "title",
    "description",
    "active",
    "default",
    "object",
    "conditions",
    "created_at",
    "updated_at",
)

_ROUTING_ATTRIBUTE_FIELDS = ("id", "name", "created_at", "updated_at")

_WORKSPACE_FIELDS = (
    "id",
    "title",
    "description",
    "activated",
    "position",
    "ticket_form_id",
    "macro_ids",
    "conditions",
    "prefer_workspace_app_order",
    "created_at",
    "updated_at",
)

_ORG_SUBSCRIPTION_FIELDS = ("id", "user_id", "organization_id", "created_at")

# resource -> (path, list key, item key, response fields, cursor-paginated)
_RULES: dict[str, tuple[str, str, str, tuple[str, ...], bool]] = {
    "trigger": ("/api/v2/triggers", "triggers", "trigger", _TRIGGER_FIELDS, True),
    "trigger_category": (
        "/api/v2/trigger_categories",
        "trigger_categories",
        "trigger_category",
        _TRIGGER_CATEGORY_FIELDS,
        True,
    ),
    "automation": (
        "/api/v2/automations",
        "automations",
        "automation",
        _AUTOMATION_FIELDS,
        True,
    ),
    "macro": ("/api/v2/macros", "macros", "macro", _MACRO_FIELDS, True),
    "view": ("/api/v2/views", "views", "view", _VIEW_FIELDS, True),
    "sla_policy": (
        "/api/v2/slas/policies",
        "sla_policies",
        "sla_policy",
        _SLA_POLICY_FIELDS,
        False,
    ),
    "sharing_agreement": (
        "/api/v2/sharing_agreements",
        "sharing_agreements",
        "sharing_agreement",
        _SHARING_AGREEMENT_FIELDS,
        False,
    ),
    "brand": ("/api/v2/brands", "brands", "brand", _BRAND_FIELDS, True),
    "support_address": (
        "/api/v2/recipient_addresses",
        "recipient_addresses",
        "recipient_address",
        _SUPPORT_ADDRESS_FIELDS,
        True,
    ),
    "custom_role": (
        "/api/v2/custom_roles",
        "custom_roles",
        "custom_role",
        _CUSTOM_ROLE_FIELDS,
        False,
    ),
    "schedule": (
        "/api/v2/business_hours/schedules",
        "schedules",
        "schedule",
        _SCHEDULE_FIELDS,
        False,
    ),
    "dynamic_content_item": (
        "/api/v2/dynamic_content/items",
        "items",
        "item",
        _DYNAMIC_CONTENT_ITEM_FIELDS,
        True,
    ),
    "group_sla_policy": (
        "/api/v2/group_slas/policies",
        "group_sla_policies",
        "group_sla_policy",
        _GROUP_SLA_POLICY_FIELDS,
        False,
    ),
    "deletion_schedule": (
        "/api/v2/deletion_schedules",
        "deletion_schedules",
        "deletion_schedule",
        _DELETION_SCHEDULE_FIELDS,
        False,
    ),
    "routing_attribute": (
        "/api/v2/routing/attributes",
        "attributes",
        "attribute",
        _ROUTING_ATTRIBUTE_FIELDS,
        False,
    ),
    "workspace": (
        "/api/v2/workspaces",
        "workspaces",
        "workspace",
        _WORKSPACE_FIELDS,
        False,
    ),
    "organization_subscription": (
        "/api/v2/organization_subscriptions",
        "organization_subscriptions",
        "organization_subscription",
        _ORG_SUBSCRIPTION_FIELDS,
        True,
    ),
}

_RULE_WRITABLE: dict[str, tuple[str, ...]] = {
    "trigger": (
        "title",
        "description",
        "active",
        "position",
        "category_id",
        "conditions",
        "actions",
    ),
    "trigger_category": ("name", "position"),
    "automation": ("title", "active", "position", "conditions", "actions"),
    "macro": ("title", "description", "active", "restriction", "actions"),
    "view": (
        "title",
        "description",
        "active",
        "position",
        "restriction",
        "all",
        "any",
        "output",
    ),
    "sla_policy": ("title", "description", "position", "filter", "policy_metrics"),
    "sharing_agreement": ("remote_subdomain",),
    "brand": (
        "name",
        "subdomain",
        "host_mapping",
        "active",
        "default",
        "signature_template",
    ),
    "support_address": ("email", "name", "default"),
    "custom_role": ("name", "description", "configuration"),
    "schedule": ("name", "time_zone"),
    "dynamic_content_item": ("name", "variants"),
    "group_sla_policy": (
        "title",
        "description",
        "position",
        "filter",
        "policy_metrics",
    ),
    "deletion_schedule": ("title", "description", "active", "object", "conditions"),
    "routing_attribute": ("name",),
    "workspace": (
        "title",
        "description",
        "activated",
        "position",
        "conditions",
        "macros",
        "prefer_workspace_app_order",
    ),
    "organization_subscription": (),
}

_RULE_IDS: dict[str, tuple[str, ...]] = {
    "support_address": ("brand_id",),
    "dynamic_content_item": ("default_locale_id",),
    "workspace": ("ticket_form_id",),
    "organization_subscription": ("user_id", "organization_id"),
}


def _rule_body(params: dict, rule: str) -> dict:
    payload = _body(params, plain=_RULE_WRITABLE[rule], ids=_RULE_IDS.get(rule, ()))
    if "category_id" in payload:
        payload["category_id"] = str(_int_id(payload["category_id"], "category_id"))
    return payload


_SEARCH_RESULT_FIELDS = (
    "result_type",
    "id",
    "name",
    "subject",
    "title",
    "email",
    "role",
    "status",
    "priority",
    "requester_id",
    "assignee_id",
    "organization_id",
    "group_id",
    "tags",
    "created_at",
    "updated_at",
)

_SATISFACTION_FIELDS = (
    "id",
    "ticket_id",
    "score",
    "comment",
    "reason",
    "reason_id",
    "requester_id",
    "assignee_id",
    "group_id",
    "created_at",
    "updated_at",
)


_ARTICLE_FIELDS = (
    "id",
    "title",
    "body",
    "locale",
    "source_locale",
    "author_id",
    "section_id",
    "permission_group_id",
    "user_segment_id",
    "draft",
    "promoted",
    "position",
    "outdated",
    "comments_disabled",
    "vote_sum",
    "vote_count",
    "label_names",
    "html_url",
    "created_at",
    "updated_at",
    "edited_at",
)

_TRANSLATION_FIELDS = (
    "id",
    "source_id",
    "source_type",
    "locale",
    "title",
    "body",
    "draft",
    "outdated",
    "html_url",
    "created_at",
    "updated_at",
)

_SECTION_FIELDS = (
    "id",
    "name",
    "description",
    "locale",
    "source_locale",
    "category_id",
    "parent_section_id",
    "position",
    "outdated",
    "html_url",
    "created_at",
    "updated_at",
)

_CATEGORY_FIELDS = (
    "id",
    "name",
    "description",
    "locale",
    "source_locale",
    "position",
    "outdated",
    "html_url",
    "created_at",
    "updated_at",
)


def _object_list(params: dict, name: str, max_items: int = 100) -> list[dict]:
    values = _required(params, name)
    if not isinstance(values, list) or not values:
        raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty array")
    if len(values) > max_items:
        raise ExecutionError(BAD_REQUEST, f"{name} accepts at most {max_items} items")
    if not all(isinstance(v, dict) for v in values):
        raise ExecutionError(BAD_REQUEST, f"every {name} entry must be an object")
    return values


def _bulk_ticket(item: dict) -> dict:
    if not item.get("subject") or not item.get("comment_body"):
        raise ExecutionError(
            BAD_REQUEST, "every ticket needs a subject and a comment_body"
        )
    ticket: dict[str, Any] = {
        "subject": item["subject"],
        "comment": {
            "body": item["comment_body"],
            "public": bool(item.get("public", True)),
        },
    }
    ticket.update(
        _body(
            item,
            plain=("status", "priority", "type", "tags", "external_id"),
            ids=("requester_id", "assignee_id", "group_id", "organization_id"),
        )
    )
    return ticket


def _import_ticket_body(item: dict) -> dict:
    ticket: dict[str, Any] = {
        "subject": _required(item, "subject"),
        "requester_id": _int_id(_required(item, "requester_id"), "requester_id"),
    }
    ticket.update(
        _body(
            item,
            plain=(
                "description",
                "status",
                "priority",
                "type",
                "tags",
                "external_id",
                "created_at",
                "updated_at",
                "solved_at",
            ),
            ids=("assignee_id", "group_id", "organization_id"),
        )
    )
    comments = item.get("comments")
    if comments is not None:
        if not isinstance(comments, list):
            raise ExecutionError(BAD_REQUEST, "comments must be an array")
        ticket["comments"] = [
            {
                "body": _required(c, "body"),
                **_body(
                    c, plain=("html_body", "public", "created_at"), ids=("author_id",)
                ),
            }
            for c in comments
            if isinstance(c, dict)
        ]
    return ticket


def _bulk_user(item: dict) -> dict:
    user: dict[str, Any] = {"name": _required(item, "name")}
    user.update(
        _body(
            item,
            plain=(
                "email",
                "role",
                "phone",
                "external_id",
                "tags",
                "verified",
                "user_fields",
                "details",
                "notes",
            ),
            ids=("organization_id", "custom_role_id", "default_group_id"),
        )
    )
    return user


def _user_changes(params: dict) -> dict:
    return _body(
        params,
        plain=("role", "suspended", "tags", "user_fields", "details", "notes"),
        ids=("organization_id", "custom_role_id", "default_group_id"),
    )


_ACTIVITY_FIELDS = (
    "id",
    "title",
    "verb",
    "user_id",
    "actor_id",
    "created_at",
    "updated_at",
)

_SKIP_FIELDS = ("id", "ticket_id", "user_id", "reason", "created_at", "updated_at")

_ATTACHMENT_FIELDS = (
    "id",
    "file_name",
    "content_url",
    "content_type",
    "size",
    "inline",
    "deleted",
    "malware_access_override",
    "malware_scan_result",
)

_EMAIL_NOTIFICATION_FIELDS = (
    "notification_id",
    "ticket_id",
    "comment_id",
    "email_id",
    "message_id",
    "recipients",
    "created_at",
    "updated_at",
)

_FIELD_OPTION_FIELDS = ("id", "name", "raw_name", "value", "position")

_BRAND_AGENT_FIELDS = ("id", "brand_id", "user_id", "created_at", "updated_at")

_LOCALE_FIELDS = (
    "id",
    "locale",
    "name",
    "native_name",
    "presentation_name",
    "rtl",
    "default",
    "created_at",
    "updated_at",
)

_HOLIDAY_FIELDS = ("id", "name", "start_date", "end_date")

_AUDIT_LOG_FIELDS = (
    "id",
    "action",
    "action_label",
    "actor_id",
    "actor_name",
    "source_id",
    "source_type",
    "source_label",
    "change_description",
    "ip_address",
    "created_at",
)

_ACCESS_LOG_FIELDS = (
    "id",
    "timestamp",
    "url",
    "method",
    "status",
    "user_id",
    "ip_address",
    "client",
    "authorization_type",
    "category",
    "summary",
    "referer",
)

_WEBHOOK_FIELDS = (
    "id",
    "name",
    "description",
    "endpoint",
    "http_method",
    "request_format",
    "status",
    "subscriptions",
    "created_at",
    "created_by",
    "updated_at",
    "updated_by",
)


def _mask_endpoint(url: Any) -> Optional[str]:
    """Keep only scheme and host; userinfo, path and query can hold secrets."""
    if not isinstance(url, str) or not url:
        return None
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
        port = parts.port
    except ValueError:
        return "***"
    if not parts.scheme or not host:
        return "***"
    base = f"{parts.scheme}://{host}" + (f":{port}" if port else "")
    rest = parts.path not in ("", "/") or parts.query or parts.fragment
    return base + "/***" if rest else base


def _strip_webhook(w: Optional[dict]) -> Optional[dict]:
    out = _pick(w, _WEBHOOK_FIELDS)
    if out is None:
        return None
    # endpoint URLs often embed a secret (Slack hook paths, ?token=, user:pass@)
    out["endpoint"] = _mask_endpoint(out.get("endpoint"))
    auth = w.get("authentication")
    # authentication.data holds the basic-auth password or bearer token
    out["authentication"] = (
        {"type": auth.get("type"), "add_position": auth.get("add_position")}
        if isinstance(auth, dict)
        else None
    )
    headers = w.get("custom_headers")
    # custom header values can carry API keys, so only names are returned
    out["custom_header_names"] = (
        sorted(headers.keys()) if isinstance(headers, dict) else []
    )
    return out


def _webhook_body(params: dict) -> dict:
    payload = _body(
        params,
        plain=(
            "name",
            "description",
            "endpoint",
            "http_method",
            "request_format",
            "status",
            "subscriptions",
            "custom_headers",
        ),
    )
    auth = params.get("authentication")
    if auth is not None:
        if not isinstance(auth, dict) or not auth.get("type"):
            raise ExecutionError(BAD_REQUEST, "authentication needs a type")
        payload["authentication"] = {
            "type": auth["type"],
            "add_position": auth.get("add_position", "header"),
            "data": auth.get("data") or {},
        }
    return payload


_SIDE_CONVERSATION_FIELDS = (
    "id",
    "ticket_id",
    "subject",
    "state",
    "preview_text",
    "participants",
    "external_ids",
    "message_added_at",
    "state_updated_at",
    "created_at",
    "updated_at",
)

_SIDE_CONVERSATION_EVENT_FIELDS = (
    "id",
    "side_conversation_id",
    "type",
    "actor",
    "via",
    "message",
    "created_at",
    "updated_at",
)

_PARTICIPANT_KEYS = ("email", "name", "user_id", "support_group_id", "support_agent_id")


def _side_conversation_to(params: dict, required: bool = False) -> list[dict]:
    to = _required(params, "to") if required else params.get("to")
    if to is None:
        return []
    if not isinstance(to, list) or not to:
        raise ExecutionError(BAD_REQUEST, "to must be a non-empty array")
    out = []
    for p in to:
        if not isinstance(p, dict):
            raise ExecutionError(BAD_REQUEST, "every to entry must be an object")
        entry = {k: p[k] for k in _PARTICIPANT_KEYS if p.get(k) is not None}
        if not entry:
            raise ExecutionError(
                BAD_REQUEST, "each recipient needs an email, user_id or group id"
            )
        out.append(entry)
    return out


def _side_conversation_result(resp: dict) -> dict:
    return {
        "side_conversation": _pick(
            resp.get("side_conversation"), _SIDE_CONVERSATION_FIELDS
        ),
        "event": _pick(resp.get("event"), _SIDE_CONVERSATION_EVENT_FIELDS),
    }


_VARIANT_FIELDS = (
    "id",
    "locale_id",
    "content",
    "active",
    "default",
    "outdated",
    "created_at",
    "updated_at",
)


def _variant_body(params: dict) -> dict:
    return _body(params, plain=("content", "active", "default"), ids=("locale_id",))


def _view_rows(resp: dict) -> dict:
    return {
        "rows": [r for r in (resp.get("rows") or []) if isinstance(r, dict)],
        "columns": [c for c in (resp.get("columns") or []) if isinstance(c, dict)],
        "count": resp.get("count"),
        "meta": _strip_meta(resp.get("meta")),
    }


_ATTRIBUTE_VALUE_FIELDS = ("id", "name", "attribute_id", "created_at", "updated_at")


def _strip_bookmark(b: Optional[dict]) -> Optional[dict]:
    if not isinstance(b, dict):
        return None
    return {
        "id": _id_str(b.get("id")),
        "ticket": _strip_ticket(b.get("ticket")),
        "created_at": b.get("created_at"),
    }
