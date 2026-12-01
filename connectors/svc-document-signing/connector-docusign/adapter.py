"""DocuSign eSignature (REST API v2.1) provider adapter.

Capability map (envelope_id, template_id, recipient operations):
    docusign.list_envelopes         -> GET    /accounts/{account_id}/envelopes
    docusign.get_envelope           -> GET    /accounts/{account_id}/envelopes/{envelope_id}
    docusign.create_envelope        -> POST   /accounts/{account_id}/envelopes
    docusign.send_envelope          -> PUT    /accounts/{account_id}/envelopes/{envelope_id}
    docusign.void_envelope          -> PUT    /accounts/{account_id}/envelopes/{envelope_id}
    docusign.resend_envelope        -> PUT    /accounts/{account_id}/envelopes/{envelope_id}/recipients?resend_envelope=true
    docusign.list_recipients        -> GET    /accounts/{account_id}/envelopes/{envelope_id}/recipients
    docusign.update_recipients      -> PUT    /accounts/{account_id}/envelopes/{envelope_id}/recipients
    docusign.delete_recipient       -> DELETE /accounts/{account_id}/envelopes/{envelope_id}/recipients/{recipient_id}
    docusign.get_recipient_tabs     -> GET    /accounts/{account_id}/envelopes/{envelope_id}/recipients/{recipient_id}/tabs
    docusign.get_signing_url        -> POST   /accounts/{account_id}/envelopes/{envelope_id}/views/recipient
    docusign.list_templates         -> GET    /accounts/{account_id}/templates
    docusign.get_template           -> GET    /accounts/{account_id}/templates/{template_id}
    docusign.download_document      -> GET    /accounts/{account_id}/envelopes/{envelope_id}/documents/{document_id}
    docusign.list_documents         -> GET    /accounts/{account_id}/envelopes/{envelope_id}/documents
    docusign.get_envelope_status    -> GET    /accounts/{account_id}/envelopes/{envelope_id}
    docusign.list_envelope_audit_events -> GET /accounts/{account_id}/envelopes/{envelope_id}/audit_events
    docusign.list_folders           -> GET    /accounts/{account_id}/folders
    docusign.list_folder_envelopes  -> GET    /accounts/{account_id}/folders/{folder_id}
    docusign.search_envelopes       -> GET    /accounts/{account_id}/envelopes

Notes:
    - Auth: ``Authorization: Bearer <access_token>``. OAuth 2.0 Authorization Code
      grant by default (8h tokens, backend refreshes). JWT Grant also supported by
      passing a pre-fetched access token.
    - Per-account base URI: DocuSign returns each user's account ``base_uri`` from
      the userinfo endpoint at OAuth time. The backend stores it on the credential
      record as ``base_uri``. Falls back to the demo environment when absent.
    - ``account_id`` (a.k.a. ``api_account_id``) is a required parameter on every
      capability and is the primary permissioning hinge.
    - Destructive caps (``send_envelope``, ``void_envelope``, ``resend_envelope``,
      ``update_recipients``, ``delete_recipient``) are flagged ``destructive: True``.
    - ``download_document`` returns the PDF as base64-encoded bytes.
"""

import base64
import binascii
import json
import re
from functools import partial
from typing import Any, Optional
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_VERSION_PATH = "/restapi/v2.1"
DEMO_BASE_URI = "https://demo.docusign.net"


class DocuSignAdapter:
    def __init__(self):
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "docusign.get_current_user_password_rules", credentials
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handler = self._handlers().get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _handlers(self) -> dict:
        return {
            "docusign.list_envelopes": self._list_envelopes,
            "docusign.get_envelope": self._get_envelope,
            "docusign.create_envelope": self._create_envelope,
            "docusign.send_envelope": self._send_envelope,
            "docusign.void_envelope": self._void_envelope,
            "docusign.resend_envelope": self._resend_envelope,
            "docusign.list_recipients": self._list_recipients,
            "docusign.update_recipients": self._update_recipients,
            "docusign.delete_recipient": self._delete_recipient,
            "docusign.get_recipient_tabs": self._get_recipient_tabs,
            "docusign.get_signing_url": self._get_signing_url,
            "docusign.list_templates": self._list_templates,
            "docusign.get_template": self._get_template,
            "docusign.download_document": self._download_document,
            "docusign.list_documents": self._list_documents,
            "docusign.get_envelope_status": self._get_envelope_status,
            "docusign.list_envelope_audit_events": self._list_envelope_audit_events,
            "docusign.list_folders": self._list_folders,
            "docusign.list_folder_envelopes": self._list_folder_envelopes,
            "docusign.search_envelopes": self._search_envelopes,
            "docusign.update_envelope": self._update_envelope,
            "docusign.purge_envelope_documents": self._purge_envelope_documents,
            "docusign.list_envelope_statuses": self._list_envelope_statuses,
            "docusign.get_envelope_notification": self._get_envelope_notification,
            "docusign.update_envelope_notification": self._update_envelope_notification,
            "docusign.add_recipients": self._add_recipients,
            "docusign.create_recipient_preview_view": self._create_recipient_preview_view,
            "docusign.create_recipient_tabs": self._create_recipient_tabs,
            "docusign.update_recipient_tabs": self._update_recipient_tabs,
            "docusign.delete_recipient_tabs": self._delete_recipient_tabs,
            "docusign.get_recipient_document_visibility": self._get_recipient_document_visibility,
            "docusign.update_recipient_document_visibility": self._update_recipient_document_visibility,
            "docusign.get_recipient_consumer_disclosure": self._get_recipient_consumer_disclosure,
            "docusign.get_recipient_signature": self._get_recipient_signature,
            "docusign.get_recipient_signature_image": self._get_recipient_signature_image,
            "docusign.get_recipient_initials_image": self._get_recipient_initials_image,
            "docusign.list_envelope_custom_fields": self._list_envelope_custom_fields,
            "docusign.create_envelope_custom_fields": self._create_envelope_custom_fields,
            "docusign.update_envelope_custom_fields": self._update_envelope_custom_fields,
            "docusign.delete_envelope_custom_fields": self._delete_envelope_custom_fields,
            "docusign.list_document_fields": self._list_document_fields,
            "docusign.create_document_fields": self._create_document_fields,
            "docusign.update_document_fields": self._update_document_fields,
            "docusign.delete_document_fields": self._delete_document_fields,
            "docusign.add_envelope_documents": self._add_envelope_documents,
            "docusign.delete_envelope_documents": self._delete_envelope_documents,
            "docusign.update_envelope_document": self._update_envelope_document,
            "docusign.list_document_tabs": self._list_document_tabs,
            "docusign.create_document_tabs": self._create_document_tabs,
            "docusign.update_document_tabs": self._update_document_tabs,
            "docusign.delete_document_tabs": self._delete_document_tabs,
            "docusign.list_document_pages": self._list_document_pages,
            "docusign.get_page_image": self._get_page_image,
            "docusign.rotate_document_page": self._rotate_document_page,
            "docusign.delete_document_page": self._delete_document_page,
            "docusign.get_envelope_html_definitions": self._get_envelope_html_definitions,
            "docusign.get_envelope_email_settings": self._get_envelope_email_settings,
            "docusign.create_envelope_email_settings": self._create_envelope_email_settings,
            "docusign.update_envelope_email_settings": self._update_envelope_email_settings,
            "docusign.delete_envelope_email_settings": self._delete_envelope_email_settings,
            "docusign.get_envelope_form_data": self._get_envelope_form_data,
            "docusign.get_envelope_lock": self._get_envelope_lock,
            "docusign.create_envelope_lock": self._create_envelope_lock,
            "docusign.update_envelope_lock": self._update_envelope_lock,
            "docusign.delete_envelope_lock": self._delete_envelope_lock,
            "docusign.list_envelope_templates": self._list_envelope_templates,
            "docusign.apply_envelope_templates": self._apply_envelope_templates,
            "docusign.remove_document_template": self._remove_document_template,
            "docusign.create_sender_view": self._create_sender_view,
            "docusign.create_correct_view": self._create_correct_view,
            "docusign.create_edit_view": self._create_edit_view,
            "docusign.create_shared_view": self._create_shared_view,
            "docusign.revoke_correct_view": self._revoke_correct_view,
            "docusign.create_console_view": self._create_console_view,
            "docusign.download_comments_transcript": self._download_comments_transcript,
            "docusign.list_envelope_attachments": self._list_envelope_attachments,
            "docusign.get_envelope_attachment": self._get_envelope_attachment,
            "docusign.add_envelope_attachments": self._add_envelope_attachments,
            "docusign.delete_envelope_attachments": self._delete_envelope_attachments,
            "docusign.move_envelopes": self._move_envelopes,
            "docusign.list_search_folder_envelopes": self._list_search_folder_envelopes,
            "docusign.create_template": self._create_template,
            "docusign.update_template": self._update_template,
            "docusign.share_template_with_groups": self._share_template_with_groups,
            "docusign.unshare_template_from_groups": self._unshare_template_from_groups,
            "docusign.get_template_notification": self._get_template_notification,
            "docusign.update_template_notification": self._update_template_notification,
            "docusign.list_template_recipients": self._list_template_recipients,
            "docusign.add_template_recipients": self._add_template_recipients,
            "docusign.update_template_recipients": self._update_template_recipients,
            "docusign.delete_template_recipient": self._delete_template_recipient,
            "docusign.get_template_recipient_tabs": self._get_template_recipient_tabs,
            "docusign.create_template_recipient_tabs": self._create_template_recipient_tabs,
            "docusign.update_template_recipient_tabs": self._update_template_recipient_tabs,
            "docusign.delete_template_recipient_tabs": self._delete_template_recipient_tabs,
            "docusign.get_template_recipient_document_visibility": self._get_template_recipient_document_visibility,
            "docusign.update_template_recipient_document_visibility": self._update_template_recipient_document_visibility,
            "docusign.list_template_documents": self._list_template_documents,
            "docusign.download_template_document": self._download_template_document,
            "docusign.add_template_documents": self._add_template_documents,
            "docusign.delete_template_documents": self._delete_template_documents,
            "docusign.update_template_document": self._update_template_document,
            "docusign.list_template_document_tabs": self._list_template_document_tabs,
            "docusign.list_template_document_fields": self._list_template_document_fields,
            "docusign.list_template_document_pages": self._list_template_document_pages,
            "docusign.get_template_page_image": self._get_template_page_image,
            "docusign.rotate_template_page": self._rotate_template_page,
            "docusign.delete_template_page": self._delete_template_page,
            "docusign.list_template_custom_fields": self._list_template_custom_fields,
            "docusign.create_template_custom_fields": self._create_template_custom_fields,
            "docusign.update_template_custom_fields": self._update_template_custom_fields,
            "docusign.delete_template_custom_fields": self._delete_template_custom_fields,
            "docusign.get_template_lock": self._get_template_lock,
            "docusign.create_template_lock": self._create_template_lock,
            "docusign.update_template_lock": self._update_template_lock,
            "docusign.delete_template_lock": self._delete_template_lock,
            "docusign.create_template_edit_view": self._create_template_edit_view,
            "docusign.create_template_recipient_preview_view": self._create_template_recipient_preview_view,
            "docusign.list_favorite_templates": self._list_favorite_templates,
            "docusign.add_favorite_templates": self._add_favorite_templates,
            "docusign.remove_favorite_templates": self._remove_favorite_templates,
            "docusign.get_account": self._get_account,
            "docusign.get_account_settings": self._get_account_settings,
            "docusign.get_billing_plan": self._get_billing_plan,
            "docusign.list_billing_charges": self._list_billing_charges,
            "docusign.list_billing_invoices": self._list_billing_invoices,
            "docusign.list_past_due_billing_invoices": self._list_past_due_billing_invoices,
            "docusign.get_billing_invoice": self._get_billing_invoice,
            "docusign.download_billing_invoice": self._download_billing_invoice,
            "docusign.list_billing_payments": self._list_billing_payments,
            "docusign.get_billing_payment": self._get_billing_payment,
            "docusign.list_supported_languages": self._list_supported_languages,
            "docusign.list_unsupported_file_types": self._list_unsupported_file_types,
            "docusign.get_notification_defaults": self._get_notification_defaults,
            "docusign.list_account_custom_fields": self._list_account_custom_fields,
            "docusign.list_permission_profiles": self._list_permission_profiles,
            "docusign.list_brands": self._list_brands,
            "docusign.get_brand": self._get_brand,
            "docusign.list_custom_tabs": self._list_custom_tabs,
            "docusign.get_custom_tab": self._get_custom_tab,
            "docusign.list_users": self._list_users,
            "docusign.get_user": self._get_user,
            "docusign.get_user_profile": self._get_user_profile,
            "docusign.get_user_settings": self._get_user_settings,
            "docusign.list_groups": self._list_groups,
            "docusign.list_group_users": self._list_group_users,
            "docusign.add_group_users": self._add_group_users,
            "docusign.remove_group_users": self._remove_group_users,
            "docusign.list_signing_groups": self._list_signing_groups,
            "docusign.get_signing_group": self._get_signing_group,
            "docusign.list_signing_group_users": self._list_signing_group_users,
            "docusign.list_powerforms": self._list_powerforms,
            "docusign.get_powerform": self._get_powerform,
            "docusign.get_powerform_form_data": self._get_powerform_form_data,
            "docusign.list_bulk_send_lists": self._list_bulk_send_lists,
            "docusign.get_bulk_send_list": self._get_bulk_send_list,
            "docusign.create_bulk_send_list": self._create_bulk_send_list,
            "docusign.update_bulk_send_list": self._update_bulk_send_list,
            "docusign.delete_bulk_send_list": self._delete_bulk_send_list,
            "docusign.send_bulk_send_list": self._send_bulk_send_list,
            "docusign.test_bulk_send_list": self._test_bulk_send_list,
            "docusign.list_bulk_send_batches": self._list_bulk_send_batches,
            "docusign.get_bulk_send_batch": self._get_bulk_send_batch,
            "docusign.rename_bulk_send_batch": self._rename_bulk_send_batch,
            "docusign.list_bulk_send_batch_envelopes": self._list_bulk_send_batch_envelopes,
            "docusign.apply_bulk_send_batch_action": self._apply_bulk_send_batch_action,
            "docusign.get_envelope_workflow": partial(
                self._workflow, "GET", "envelope"
            ),
            "docusign.update_envelope_workflow": partial(
                self._workflow, "PUT", "envelope"
            ),
            "docusign.delete_envelope_workflow": partial(
                self._workflow, "DELETE", "envelope"
            ),
            "docusign.get_envelope_scheduled_sending": partial(
                self._scheduled_sending, "GET", "envelope"
            ),
            "docusign.update_envelope_scheduled_sending": partial(
                self._scheduled_sending, "PUT", "envelope"
            ),
            "docusign.delete_envelope_scheduled_sending": partial(
                self._scheduled_sending, "DELETE", "envelope"
            ),
            "docusign.create_envelope_workflow_step": partial(
                self._workflow_step, "POST", "envelope"
            ),
            "docusign.get_envelope_workflow_step": partial(
                self._workflow_step, "GET", "envelope"
            ),
            "docusign.update_envelope_workflow_step": partial(
                self._workflow_step, "PUT", "envelope"
            ),
            "docusign.delete_envelope_workflow_step": partial(
                self._workflow_step, "DELETE", "envelope"
            ),
            "docusign.get_envelope_delayed_routing": partial(
                self._delayed_routing, "GET", "envelope"
            ),
            "docusign.update_envelope_delayed_routing": partial(
                self._delayed_routing, "PUT", "envelope"
            ),
            "docusign.delete_envelope_delayed_routing": partial(
                self._delayed_routing, "DELETE", "envelope"
            ),
            "docusign.get_template_workflow": partial(
                self._workflow, "GET", "template"
            ),
            "docusign.update_template_workflow": partial(
                self._workflow, "PUT", "template"
            ),
            "docusign.delete_template_workflow": partial(
                self._workflow, "DELETE", "template"
            ),
            "docusign.get_template_scheduled_sending": partial(
                self._scheduled_sending, "GET", "template"
            ),
            "docusign.update_template_scheduled_sending": partial(
                self._scheduled_sending, "PUT", "template"
            ),
            "docusign.delete_template_scheduled_sending": partial(
                self._scheduled_sending, "DELETE", "template"
            ),
            "docusign.create_template_workflow_step": partial(
                self._workflow_step, "POST", "template"
            ),
            "docusign.get_template_workflow_step": partial(
                self._workflow_step, "GET", "template"
            ),
            "docusign.update_template_workflow_step": partial(
                self._workflow_step, "PUT", "template"
            ),
            "docusign.delete_template_workflow_step": partial(
                self._workflow_step, "DELETE", "template"
            ),
            "docusign.get_template_delayed_routing": partial(
                self._delayed_routing, "GET", "template"
            ),
            "docusign.update_template_delayed_routing": partial(
                self._delayed_routing, "PUT", "template"
            ),
            "docusign.delete_template_delayed_routing": partial(
                self._delayed_routing, "DELETE", "template"
            ),
            "docusign.list_envelope_shares": self._list_envelope_shares,
            "docusign.get_envelope_share": self._get_envelope_share,
            "docusign.create_envelope_shares": partial(self._envelope_shares, "POST"),
            "docusign.update_envelope_shares": partial(self._envelope_shares, "PUT"),
            "docusign.delete_envelope_shares": partial(self._envelope_shares, "DELETE"),
            "docusign.update_envelope_share": self._update_envelope_share,
            "docusign.delete_envelope_share": self._delete_envelope_share,
            "docusign.list_shared_envelopes": self._list_shared_envelopes,
            "docusign.list_envelope_transfer_rules": self._list_envelope_transfer_rules,
            "docusign.create_envelope_transfer_rule": self._create_envelope_transfer_rule,
            "docusign.update_envelope_transfer_rule": self._update_envelope_transfer_rule,
            "docusign.update_envelope_transfer_rules": self._update_envelope_transfer_rules,
            "docusign.delete_envelope_transfer_rule": self._delete_envelope_transfer_rule,
            "docusign.delete_recipients": partial(self._delete_recipients, "envelope"),
            "docusign.update_recipients_document_visibility": partial(
                self._put_visibility_list, "envelope"
            ),
            "docusign.update_envelope_attachment": self._update_envelope_attachment,
            "docusign.get_envelope_docgen_form_fields": partial(
                self._docgen_form_fields, "GET"
            ),
            "docusign.update_envelope_docgen_form_fields": partial(
                self._docgen_form_fields, "PUT"
            ),
            "docusign.get_envelope_responsive_html_preview": partial(
                self._html_preview, "envelope", False
            ),
            "docusign.get_document_responsive_html_preview": partial(
                self._html_preview, "envelope", True
            ),
            "docusign.upload_recipient_signature_image": partial(
                self._upload_recipient_image, "signature_image"
            ),
            "docusign.upload_recipient_initials_image": partial(
                self._upload_recipient_image, "initials_image"
            ),
            "docusign.create_identity_manual_review_view": (
                self._create_identity_manual_review_view
            ),
            "docusign.create_template_document_tabs": partial(
                self._template_document_tabs, "POST"
            ),
            "docusign.update_template_document_tabs": partial(
                self._template_document_tabs, "PUT"
            ),
            "docusign.delete_template_document_tabs": partial(
                self._template_document_tabs, "DELETE"
            ),
            "docusign.create_template_document_fields": partial(
                self._template_document_fields, "POST"
            ),
            "docusign.update_template_document_fields": partial(
                self._template_document_fields, "PUT"
            ),
            "docusign.delete_template_document_fields": partial(
                self._template_document_fields, "DELETE"
            ),
            "docusign.delete_template_recipients": partial(
                self._delete_recipients, "template"
            ),
            "docusign.update_template_recipients_document_visibility": partial(
                self._put_visibility_list, "template"
            ),
            "docusign.get_template_html_definitions": self._get_template_html_definitions,
            "docusign.get_template_responsive_html_preview": partial(
                self._html_preview, "template", False
            ),
            "docusign.get_template_document_responsive_html_preview": partial(
                self._html_preview, "template", True
            ),
            "docusign.update_template_auto_match": self._update_template_auto_match,
            "docusign.create_users": self._create_users,
            "docusign.update_users": self._update_users,
            "docusign.update_user": self._update_user,
            "docusign.close_users": self._close_users,
            "docusign.update_user_settings": self._update_user_settings,
            "docusign.update_user_profile": self._update_user_profile,
            "docusign.get_user_profile_image": self._get_user_profile_image,
            "docusign.upload_user_profile_image": self._upload_user_profile_image,
            "docusign.delete_user_profile_image": self._delete_user_profile_image,
            "docusign.list_user_custom_settings": partial(self._custom_settings, "GET"),
            "docusign.update_user_custom_settings": partial(
                self._custom_settings, "PUT"
            ),
            "docusign.delete_user_custom_settings": partial(
                self._custom_settings, "DELETE"
            ),
            "docusign.create_groups": partial(self._groups, "POST"),
            "docusign.update_groups": partial(self._groups, "PUT"),
            "docusign.delete_groups": self._delete_groups,
            "docusign.list_group_brands": partial(self._group_brands, "GET"),
            "docusign.add_group_brands": partial(self._group_brands, "PUT"),
            "docusign.remove_group_brands": partial(self._group_brands, "DELETE"),
            "docusign.create_signing_groups": partial(self._signing_groups, "POST"),
            "docusign.update_signing_groups": partial(self._signing_groups, "PUT"),
            "docusign.update_signing_group": self._update_signing_group,
            "docusign.delete_signing_groups": self._delete_signing_groups,
            "docusign.add_signing_group_users": partial(
                self._signing_group_members, "PUT"
            ),
            "docusign.remove_signing_group_users": partial(
                self._signing_group_members, "DELETE"
            ),
            "docusign.get_contact": self._get_contact,
            "docusign.create_contacts": partial(self._contacts, "POST"),
            "docusign.update_contacts": partial(self._contacts, "PUT"),
            "docusign.delete_contacts": self._delete_contacts,
            "docusign.delete_contact": self._delete_contact,
            "docusign.list_user_signatures": partial(self._list_signatures, "user"),
            "docusign.get_user_signature": partial(self._get_signature, "user"),
            "docusign.create_user_signatures": partial(
                self._signatures, "POST", "user"
            ),
            "docusign.update_user_signatures": partial(self._signatures, "PUT", "user"),
            "docusign.update_user_signature": partial(self._update_signature, "user"),
            "docusign.delete_user_signature": partial(self._delete_signature, "user"),
            "docusign.get_user_signature_image": partial(
                self._signature_image, "GET", "user"
            ),
            "docusign.upload_user_signature_image": partial(
                self._signature_image, "PUT", "user"
            ),
            "docusign.delete_user_signature_image": partial(
                self._signature_image, "DELETE", "user"
            ),
            "docusign.list_account_signatures": partial(
                self._list_signatures, "account"
            ),
            "docusign.get_account_signature": partial(self._get_signature, "account"),
            "docusign.create_account_signatures": partial(
                self._signatures, "POST", "account"
            ),
            "docusign.update_account_signatures": partial(
                self._signatures, "PUT", "account"
            ),
            "docusign.update_account_signature": partial(
                self._update_signature, "account"
            ),
            "docusign.delete_account_signature": partial(
                self._delete_signature, "account"
            ),
            "docusign.get_account_signature_image": partial(
                self._signature_image, "GET", "account"
            ),
            "docusign.upload_account_signature_image": partial(
                self._signature_image, "PUT", "account"
            ),
            "docusign.delete_account_signature_image": partial(
                self._signature_image, "DELETE", "account"
            ),
            "docusign.list_user_authorizations": partial(
                self._list_authorizations, False
            ),
            "docusign.list_agent_user_authorizations": partial(
                self._list_authorizations, True
            ),
            "docusign.get_user_authorization": self._get_user_authorization,
            "docusign.create_user_authorization": self._create_user_authorization,
            "docusign.create_user_authorizations": self._create_user_authorizations,
            "docusign.update_user_authorization": self._update_user_authorization,
            "docusign.delete_user_authorization": self._delete_user_authorization,
            "docusign.delete_user_authorizations": self._delete_user_authorizations,
            "docusign.list_cloud_storage_providers": (
                self._list_cloud_storage_providers
            ),
            "docusign.get_cloud_storage_provider": self._get_cloud_storage_provider,
            "docusign.connect_cloud_storage_providers": (
                self._connect_cloud_storage_providers
            ),
            "docusign.disconnect_cloud_storage_providers": (
                self._disconnect_cloud_storage_providers
            ),
            "docusign.disconnect_cloud_storage_provider": (
                self._disconnect_cloud_storage_provider
            ),
            "docusign.list_cloud_storage_items": partial(self._cloud_folder, False),
            "docusign.get_cloud_storage_folder": partial(self._cloud_folder, True),
            "docusign.create_brand": self._create_brand,
            "docusign.update_brand": self._update_brand,
            "docusign.delete_brand": self._delete_brand,
            "docusign.delete_brands": self._delete_brands,
            "docusign.download_brand_file": self._download_brand_file,
            "docusign.get_brand_logo": partial(self._brand_logo, "GET"),
            "docusign.upload_brand_logo": partial(self._brand_logo, "PUT"),
            "docusign.delete_brand_logo": partial(self._brand_logo, "DELETE"),
            "docusign.list_brand_resources": self._list_brand_resources,
            "docusign.get_brand_resource": self._get_brand_resource,
            "docusign.update_brand_resource": self._update_brand_resource,
            "docusign.create_account_custom_field": partial(
                self._account_custom_field, "POST"
            ),
            "docusign.update_account_custom_field": partial(
                self._account_custom_field, "PUT"
            ),
            "docusign.delete_account_custom_field": partial(
                self._account_custom_field, "DELETE"
            ),
            "docusign.create_custom_tab": partial(self._custom_tab, "POST"),
            "docusign.update_custom_tab": partial(self._custom_tab, "PUT"),
            "docusign.delete_custom_tab": partial(self._custom_tab, "DELETE"),
            "docusign.get_permission_profile": partial(self._permission_profile, "GET"),
            "docusign.create_permission_profile": partial(
                self._permission_profile, "POST"
            ),
            "docusign.update_permission_profile": partial(
                self._permission_profile, "PUT"
            ),
            "docusign.delete_permission_profile": partial(
                self._permission_profile, "DELETE"
            ),
            "docusign.create_powerform": partial(self._powerform, "POST"),
            "docusign.update_powerform": partial(self._powerform, "PUT"),
            "docusign.delete_powerform": partial(self._powerform, "DELETE"),
            "docusign.delete_powerforms": self._delete_powerforms,
            "docusign.list_powerform_senders": self._list_powerform_senders,
            "docusign.update_account_settings": self._update_account_settings,
            "docusign.update_notification_defaults": self._update_notification_defaults,
            "docusign.get_password_rules": partial(
                self._settings_object, "GET", "password_rules", "password_rules"
            ),
            "docusign.update_password_rules": partial(
                self._settings_object, "PUT", "password_rules", "password_rules"
            ),
            "docusign.get_tab_settings": partial(
                self._settings_object, "GET", "tabs", "tab_settings"
            ),
            "docusign.update_tab_settings": partial(
                self._settings_object, "PUT", "tabs", "tab_settings"
            ),
            "docusign.get_watermark": partial(self._watermark, "GET", False),
            "docusign.update_watermark": partial(self._watermark, "PUT", False),
            "docusign.get_watermark_preview": partial(self._watermark, "PUT", True),
            "docusign.get_consumer_disclosure": self._get_consumer_disclosure,
            "docusign.update_consumer_disclosure": self._update_consumer_disclosure,
            "docusign.list_bcc_email_archives": self._list_bcc_email_archives,
            "docusign.list_bcc_email_archive_history": (
                self._list_bcc_email_archive_history
            ),
            "docusign.create_bcc_email_archive": self._create_bcc_email_archive,
            "docusign.delete_bcc_email_archive": self._delete_bcc_email_archive,
            "docusign.get_enote_configuration": partial(self._enote, "GET"),
            "docusign.update_enote_configuration": partial(self._enote, "PUT"),
            "docusign.delete_enote_configuration": partial(self._enote, "DELETE"),
            "docusign.get_envelope_purge_configuration": partial(
                self._purge_configuration, "GET"
            ),
            "docusign.update_envelope_purge_configuration": partial(
                self._purge_configuration, "PUT"
            ),
            "docusign.get_shared_access": self._get_shared_access,
            "docusign.update_shared_access": self._update_shared_access,
            "docusign.list_seal_providers": partial(
                self._account_list, "seals", "seals", "seals"
            ),
            "docusign.list_signature_providers": partial(
                self._account_list,
                "signatureProviders",
                "signatureProviders",
                "signature_providers",
            ),
            "docusign.list_payment_gateway_accounts": partial(
                self._account_list,
                "payment_gateway_accounts",
                "paymentGatewayAccounts",
                "payment_gateway_accounts",
            ),
            "docusign.list_identity_verifications": self._list_identity_verifications,
            "docusign.delete_captive_recipients": self._delete_captive_recipients,
            "docusign.list_connect_configurations": self._list_connect_configurations,
            "docusign.get_connect_configuration": self._get_connect_configuration,
            "docusign.create_connect_configuration": partial(
                self._write_connect_configuration, "POST"
            ),
            "docusign.update_connect_configuration": partial(
                self._write_connect_configuration, "PUT"
            ),
            "docusign.delete_connect_configuration": self._delete_connect_configuration,
            "docusign.list_connect_users": partial(self._connect_users, False),
            "docusign.list_connect_all_users": partial(self._connect_users, True),
            "docusign.get_connect_oauth_config": partial(self._connect_oauth, "GET"),
            "docusign.create_connect_oauth_config": partial(
                self._connect_oauth, "POST"
            ),
            "docusign.update_connect_oauth_config": partial(self._connect_oauth, "PUT"),
            "docusign.delete_connect_oauth_config": partial(
                self._connect_oauth, "DELETE"
            ),
            "docusign.list_connect_secrets": partial(self._connect_secrets, "GET"),
            "docusign.create_connect_secret": partial(self._connect_secrets, "POST"),
            "docusign.delete_connect_secret": self._delete_connect_secret,
            "docusign.list_connect_logs": partial(self._connect_log_list, "logs"),
            "docusign.list_connect_failures": partial(
                self._connect_log_list, "failures"
            ),
            "docusign.get_connect_log": self._get_connect_log,
            "docusign.delete_connect_log": self._delete_connect_log,
            "docusign.delete_connect_logs": self._delete_connect_logs,
            "docusign.delete_connect_failure": self._delete_connect_failure,
            "docusign.retry_connect_envelope": self._retry_connect_envelope,
            "docusign.retry_connect_envelopes": self._retry_connect_envelopes,
            "docusign.republish_connect_envelopes": self._republish_connect_envelopes,
            "docusign.get_notary": self._get_notary,
            "docusign.create_notary": partial(self._write_notary, "POST"),
            "docusign.update_notary": partial(self._write_notary, "PUT"),
            "docusign.list_notary_journals": self._list_notary_journals,
            "docusign.list_notary_jurisdictions": self._list_notary_jurisdictions,
            "docusign.get_notary_jurisdiction": partial(
                self._notary_jurisdiction, "GET"
            ),
            "docusign.create_notary_jurisdiction": partial(
                self._notary_jurisdiction, "POST"
            ),
            "docusign.update_notary_jurisdiction": partial(
                self._notary_jurisdiction, "PUT"
            ),
            "docusign.delete_notary_jurisdiction": partial(
                self._notary_jurisdiction, "DELETE"
            ),
            "docusign.get_current_user_password_rules": (
                self._get_current_user_password_rules
            ),
            "docusign.list_request_logs": self._list_request_logs,
            "docusign.get_request_log": self._get_request_log,
            "docusign.delete_request_logs": self._delete_request_logs,
            "docusign.get_request_log_settings": partial(
                self._request_log_settings, "GET"
            ),
            "docusign.update_request_log_settings": partial(
                self._request_log_settings, "PUT"
            ),
            "docusign.get_service_information": self._get_service_information,
            "docusign.list_api_resources": self._list_api_resources,
        }

    # -- HTTP plumbing --------------------------------------------------------

    def _http(
        self, credentials: dict, api_path: str = API_VERSION_PATH
    ) -> tuple[HTTPClient, dict]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing access_token in credentials")
        base_uri = (credentials.get("base_uri") or DEMO_BASE_URI).rstrip("/")
        http = self._http_factory(base_uri + api_path)
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        return http, headers

    def _account_path(self, params: dict) -> str:
        account_id = _required(params, "account_id")
        return f"/accounts/{_seg(account_id)}"

    # -- Envelopes ------------------------------------------------------------

    def _list_envelopes(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("status"):
            query["status"] = params["status"]
        if params.get("from_date"):
            query["from_date"] = params["from_date"]
        if params.get("to_date"):
            query["to_date"] = params["to_date"]
        if params.get("folder_ids"):
            query["folder_ids"] = params["folder_ids"]
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        if params.get("start_position") is not None:
            query["start_position"] = str(params["start_position"])

        data = http.get_json(
            f"{self._account_path(params)}/envelopes", params=query, headers=h
        )
        return {
            "envelopes": [_strip_envelope(e) for e in data.get("envelopes") or []],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
            "next_uri": data.get("nextUri"),
        }

    def _get_envelope(self, params: dict, credentials: dict) -> dict:
        envelope_id = _required(params, "envelope_id")
        http, h = self._http(credentials)
        data = http.get_json(
            f"{self._account_path(params)}/envelopes/{_seg(envelope_id)}", headers=h
        )
        return {"envelope": _strip_envelope(data)}

    def _create_envelope(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        template_id = params.get("template_id")
        documents = params.get("documents")
        if not template_id and not documents:
            raise ExecutionError(
                BAD_REQUEST,
                "create_envelope requires either template_id or documents",
            )

        status = params.get("status", "created")

        body: dict[str, Any] = {
            "emailSubject": params.get("email_subject") or "Please sign",
        }
        if params.get("email_blurb"):
            body["emailBlurb"] = params["email_blurb"]
        body["status"] = status

        if template_id:
            body["templateId"] = template_id
            if params.get("template_roles"):
                body["templateRoles"] = params["template_roles"]
        else:
            body["documents"] = documents
            if params.get("recipients"):
                body["recipients"] = params["recipients"]

        resp = http.post(
            f"{self._account_path(params)}/envelopes",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"envelope": _strip_envelope(resp)}

    def _send_envelope(self, params: dict, credentials: dict) -> dict:
        envelope_id = _required(params, "envelope_id")
        http, h = self._http(credentials)
        resp = http.put(
            f"{self._account_path(params)}/envelopes/{_seg(envelope_id)}",
            json={"status": "sent"},
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"envelope": _strip_envelope(resp)}

    def _void_envelope(self, params: dict, credentials: dict) -> dict:
        envelope_id = _required(params, "envelope_id")
        voided_reason = _required(params, "voided_reason")
        http, h = self._http(credentials)
        resp = http.put(
            f"{self._account_path(params)}/envelopes/{_seg(envelope_id)}",
            json={"status": "voided", "voidedReason": voided_reason},
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"envelope": _strip_envelope(resp)}

    def _resend_envelope(self, params: dict, credentials: dict) -> dict:
        envelope_id = _required(params, "envelope_id")
        http, h = self._http(credentials)
        # PUT with resend_envelope=true; empty body re-notifies all outstanding.
        resp = http.put(
            f"{self._account_path(params)}/envelopes/{_seg(envelope_id)}/recipients",
            params={"resend_envelope": "true"},
            json={},
            headers={**h, "Content-Type": "application/json"},
        )
        data = resp.json() if resp.content else {}
        return {
            "envelope_id": envelope_id,
            "recipient_update_results": data.get("recipientUpdateResults") or [],
        }

    # -- Recipients -----------------------------------------------------------

    def _list_recipients(self, params: dict, credentials: dict) -> dict:
        envelope_id = _required(params, "envelope_id")
        http, h = self._http(credentials)
        query = {}
        if params.get("include_tabs"):
            query["include_tabs"] = "true"
        data = http.get_json(
            f"{self._account_path(params)}/envelopes/{_seg(envelope_id)}/recipients",
            params=query or None,
            headers=h,
        )
        return _shape_recipients(data)

    def _update_recipients(self, params: dict, credentials: dict) -> dict:
        envelope_id = _required(params, "envelope_id")
        http, h = self._http(credentials)
        body: dict[str, Any] = {}
        if params.get("signers"):
            body["signers"] = params["signers"]
        if params.get("carbon_copies"):
            body["carbonCopies"] = params["carbon_copies"]
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "update_recipients requires at least one of signers or carbon_copies",
            )
        resp = http.put(
            f"{self._account_path(params)}/envelopes/{_seg(envelope_id)}/recipients",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        )
        data = resp.json() if resp.content else {}
        return {
            "envelope_id": envelope_id,
            "recipient_update_results": data.get("recipientUpdateResults") or [],
        }

    def _delete_recipient(self, params: dict, credentials: dict) -> dict:
        envelope_id = _required(params, "envelope_id")
        recipient_id = _required(params, "recipient_id")
        http, h = self._http(credentials)
        http.request(
            "DELETE",
            f"{self._account_path(params)}/envelopes/{_seg(envelope_id)}/recipients/{_seg(recipient_id)}",
            headers=h,
        )
        return {
            "deleted": True,
            "envelope_id": envelope_id,
            "recipient_id": recipient_id,
        }

    def _get_recipient_tabs(self, params: dict, credentials: dict) -> dict:
        envelope_id = _required(params, "envelope_id")
        recipient_id = _required(params, "recipient_id")
        http, h = self._http(credentials)
        data = http.get_json(
            f"{self._account_path(params)}/envelopes/{_seg(envelope_id)}/recipients/{_seg(recipient_id)}/tabs",
            headers=h,
        )
        return {"tabs": data}

    def _get_signing_url(self, params: dict, credentials: dict) -> dict:
        envelope_id = _required(params, "envelope_id")
        recipient_id = _required(params, "recipient_id")
        return_url = _required(params, "return_url")
        http, h = self._http(credentials)
        body: dict[str, Any] = {
            "returnUrl": return_url,
            "authenticationMethod": params.get("authentication_method") or "none",
            "recipientId": recipient_id,
        }
        for src, dst in (
            ("user_name", "userName"),
            ("email", "email"),
            ("client_user_id", "clientUserId"),
        ):
            if params.get(src):
                body[dst] = params[src]
        resp = http.post(
            f"{self._account_path(params)}/envelopes/{_seg(envelope_id)}/views/recipient",
            json=body,
            headers={**h, "Content-Type": "application/json"},
        ).json()
        return {"url": resp.get("url")}

    # -- Templates ------------------------------------------------------------

    def _list_templates(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        query: dict[str, str] = {
            "count": str(_clamp(params.get("count", 25), 1, 100)),
        }
        if params.get("search_text"):
            query["search_text"] = params["search_text"]
        if params.get("folder_ids"):
            query["folder_ids"] = params["folder_ids"]
        if params.get("start_position") is not None:
            query["start_position"] = str(params["start_position"])

        data = http.get_json(
            f"{self._account_path(params)}/templates", params=query, headers=h
        )
        return {
            "templates": [
                _strip_template(t) for t in data.get("envelopeTemplates") or []
            ],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
            "next_uri": data.get("nextUri"),
        }

    def _get_template(self, params: dict, credentials: dict) -> dict:
        template_id = _required(params, "template_id")
        http, h = self._http(credentials)
        data = http.get_json(
            f"{self._account_path(params)}/templates/{_seg(template_id)}", headers=h
        )
        return {"template": _strip_template(data, include_documents=True)}

    # -- Documents ------------------------------------------------------------

    def _download_document(self, params: dict, credentials: dict) -> dict:
        envelope_id = _required(params, "envelope_id")
        document_id = params.get("document_id") or "combined"
        http, h = self._http(credentials)
        resp = http.get(
            f"{self._account_path(params)}/envelopes/{_seg(envelope_id)}/documents/{_seg(document_id)}",
            headers={**h, "Accept": "application/pdf"},
        )
        return {
            "envelope_id": envelope_id,
            "document_id": document_id,
            "content_type": resp.headers.get("Content-Type", "application/pdf"),
            "content_base64": base64.b64encode(resp.content).decode("ascii"),
            "size_bytes": len(resp.content),
        }

    def _list_documents(self, params: dict, credentials: dict) -> dict:
        envelope_id = _required(params, "envelope_id")
        http, h = self._http(credentials)
        data = http.get_json(
            f"{self._account_path(params)}/envelopes/{_seg(envelope_id)}/documents",
            headers=h,
        )
        return {
            "envelope_id": envelope_id,
            "documents": [
                {
                    "document_id": d.get("documentId"),
                    "name": d.get("name"),
                    "type": d.get("type"),
                    "order": d.get("order"),
                    "pages": d.get("pages"),
                    "uri": d.get("uri"),
                }
                for d in data.get("envelopeDocuments") or []
            ],
        }

    # -- Status / audit -------------------------------------------------------

    def _get_envelope_status(self, params: dict, credentials: dict) -> dict:
        envelope_id = _required(params, "envelope_id")
        http, h = self._http(credentials)
        data = http.get_json(
            f"{self._account_path(params)}/envelopes/{_seg(envelope_id)}", headers=h
        )
        return {
            "envelope_id": data.get("envelopeId") or envelope_id,
            "status": data.get("status"),
            "status_changed_date_time": data.get("statusChangedDateTime"),
            "sent_date_time": data.get("sentDateTime"),
            "completed_date_time": data.get("completedDateTime"),
            "voided_reason": data.get("voidedReason"),
        }

    def _list_envelope_audit_events(self, params: dict, credentials: dict) -> dict:
        envelope_id = _required(params, "envelope_id")
        http, h = self._http(credentials)
        data = http.get_json(
            f"{self._account_path(params)}/envelopes/{_seg(envelope_id)}/audit_events",
            headers=h,
        )
        events = []
        for ev in data.get("auditEvents") or []:
            fields = {
                f.get("name"): f.get("value") for f in ev.get("eventFields") or []
            }
            events.append(fields)
        return {"envelope_id": envelope_id, "events": events}

    # -- Folders --------------------------------------------------------------

    def _list_folders(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        data = http.get_json(f"{self._account_path(params)}/folders", headers=h)
        return {
            "folders": [
                {
                    "folder_id": f.get("folderId"),
                    "name": f.get("name"),
                    "type": f.get("type"),
                    "owner": _strip_user(f.get("owner")),
                }
                for f in data.get("folders") or []
            ]
        }

    def _list_folder_envelopes(self, params: dict, credentials: dict) -> dict:
        folder_id = _required(params, "folder_id")
        http, h = self._http(credentials)
        data = http.get_json(
            f"{self._account_path(params)}/folders/{_seg(folder_id)}", headers=h
        )
        return {
            "folder_id": folder_id,
            "envelopes": [
                _strip_envelope(e)
                for e in data.get("folderItems") or data.get("envelopes") or []
            ],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    # -- Search ---------------------------------------------------------------

    def _search_envelopes(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials)
        query: dict[str, str] = {
            "count": str(_clamp(params.get("count", 25), 1, 100)),
        }
        for src, dst in (
            ("search_text", "search_text"),
            ("email", "email"),
            ("status", "status"),
            ("from_date", "from_date"),
            ("to_date", "to_date"),
        ):
            if params.get(src):
                query[dst] = str(params[src])
        if params.get("start_position") is not None:
            query["start_position"] = str(params["start_position"])
        data = http.get_json(
            f"{self._account_path(params)}/envelopes", params=query, headers=h
        )
        return {
            "envelopes": [_strip_envelope(e) for e in data.get("envelopes") or []],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    # -- Shared request plumbing ---------------------------------------------

    def _call(
        self,
        method: str,
        path: str,
        credentials: dict,
        *,
        json: Any = None,
        params: Optional[dict] = None,
        headers: Optional[dict] = None,
        data: Optional[bytes] = None,
        files: Optional[dict] = None,
    ) -> dict:
        http, h = self._http(credentials)
        kwargs: dict[str, Any] = {"headers": {**h, **(headers or {})}}
        if json is not None:
            kwargs["json"] = json
            kwargs["headers"]["Content-Type"] = "application/json"
        if data is not None:
            kwargs["data"] = data
        if files is not None:
            kwargs["files"] = files
        if params:
            kwargs["params"] = params
        resp = http.request(method, path, **kwargs)
        return resp.json() if resp.content else {}

    def _download(
        self, path: str, credentials: dict, accept: str, params: Optional[dict] = None
    ) -> dict:
        http, h = self._http(credentials)
        resp = http.get(path, params=params or None, headers={**h, "Accept": accept})
        return {
            "content_type": resp.headers.get("Content-Type", accept),
            "content_base64": base64.b64encode(resp.content).decode("ascii"),
            "size_bytes": len(resp.content),
        }

    def _acct(self, params: dict, *parts: str) -> str:
        return "/".join((self._account_path(params), *parts))

    def _upload_image(
        self,
        method: str,
        path: str,
        params: dict,
        credentials: dict,
        query: Optional[dict] = None,
    ) -> dict:
        raw = _decode_base64(params, "image_base64")
        content_type = params.get("content_type") or "image/png"
        return self._call(
            method,
            path,
            credentials,
            data=raw,
            params=query,
            headers={"Content-Type": content_type},
        )

    def _envelope_path(self, params: dict) -> str:
        envelope_id = _seg(_required(params, "envelope_id"))
        return f"{self._account_path(params)}/envelopes/{envelope_id}"

    def _template_path(self, params: dict) -> str:
        template_id = _seg(_required(params, "template_id"))
        return f"{self._account_path(params)}/templates/{template_id}"

    def _parent_path(self, params: dict, parent: str) -> str:
        if parent == "template":
            return self._template_path(params)
        return self._envelope_path(params)

    def _recipient_path(self, params: dict, parent: str = "envelope") -> str:
        recipient_id = _seg(_required(params, "recipient_id"))
        return f"{self._parent_path(params, parent)}/recipients/{recipient_id}"

    def _document_path(self, params: dict, parent: str = "envelope") -> str:
        document_id = _seg(_required(params, "document_id"))
        return f"{self._parent_path(params, parent)}/documents/{document_id}"

    def _page_path(self, params: dict, parent: str = "envelope") -> str:
        page_number = _seg(_required(params, "page_number"))
        return f"{self._document_path(params, parent)}/pages/{page_number}"

    # -- Envelope updates -----------------------------------------------------

    def _update_envelope(self, params: dict, credentials: dict) -> dict:
        body = _body(
            params, (("email_subject", "emailSubject"), ("email_blurb", "emailBlurb"))
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "update_envelope requires email_subject or email_blurb"
            )
        query = {"resend_envelope": "true"} if params.get("resend_envelope") else None
        data = self._call(
            "PUT", self._envelope_path(params), credentials, json=body, params=query
        )
        return {"envelope_id": params["envelope_id"], "update_summary": data}

    def _purge_envelope_documents(self, params: dict, credentials: dict) -> dict:
        purge_state = _required(params, "purge_state")
        data = self._call(
            "PUT",
            self._envelope_path(params),
            credentials,
            json={"purgeState": purge_state},
        )
        return {"envelope_id": params["envelope_id"], "update_summary": data}

    def _list_envelope_statuses(self, params: dict, credentials: dict) -> dict:
        envelope_ids = _required(params, "envelope_ids")
        data = self._call(
            "PUT",
            f"{self._account_path(params)}/envelopes/status",
            credentials,
            json={"envelopeIds": list(envelope_ids)},
            params={"envelope_ids": "request_body"},
        )
        return {
            "envelopes": [_strip_envelope(e) for e in data.get("envelopes") or []],
            "result_set_size": data.get("resultSetSize"),
        }

    # -- Reminders and expirations -------------------------------------------

    def _get_envelope_notification(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", f"{self._envelope_path(params)}/notification", credentials
        )
        return {"notification": data}

    def _update_envelope_notification(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "PUT",
            f"{self._envelope_path(params)}/notification",
            credentials,
            json=_notification_body(params),
        )
        return {"notification": data}

    # -- Recipients (extended) -----------------------------------------------

    def _add_recipients(self, params: dict, credentials: dict) -> dict:
        query = {"resend_envelope": "true"} if params.get("resend_envelope") else None
        data = self._call(
            "POST",
            f"{self._envelope_path(params)}/recipients",
            credentials,
            json=_recipients_body(params),
            params=query,
        )
        return _shape_recipients(data)

    def _create_recipient_preview_view(self, params: dict, credentials: dict) -> dict:
        return self._view(params, credentials, "recipient_preview", "envelope")

    def _create_recipient_tabs(self, params: dict, credentials: dict) -> dict:
        return self._tabs("POST", self._recipient_path(params), params, credentials)

    def _update_recipient_tabs(self, params: dict, credentials: dict) -> dict:
        return self._tabs("PUT", self._recipient_path(params), params, credentials)

    def _delete_recipient_tabs(self, params: dict, credentials: dict) -> dict:
        return self._tabs("DELETE", self._recipient_path(params), params, credentials)

    def _tabs(self, method: str, base: str, params: dict, credentials: dict) -> dict:
        tabs = _required(params, "tabs")
        if not isinstance(tabs, dict):
            raise ExecutionError(
                BAD_REQUEST, "tabs must be an object keyed by tab type"
            )
        data = self._call(method, f"{base}/tabs", credentials, json=tabs)
        return {"tabs": data}

    def _get_recipient_document_visibility(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._get_visibility(params, credentials, "envelope")

    def _update_recipient_document_visibility(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._put_visibility(params, credentials, "envelope")

    def _get_visibility(self, params: dict, credentials: dict, parent: str) -> dict:
        data = self._call(
            "GET",
            f"{self._recipient_path(params, parent)}/document_visibility",
            credentials,
        )
        return {"document_visibility": _shape_visibility(data)}

    def _put_visibility(self, params: dict, credentials: dict, parent: str) -> dict:
        recipient_id = _required(params, "recipient_id")
        items = _required(params, "document_visibility")
        body = {
            "documentVisibility": [
                {
                    "recipientId": str(recipient_id),
                    "documentId": str(_required(item, "document_id")),
                    "visible": "true" if item.get("visible", True) else "false",
                    **({"rights": item["rights"]} if item.get("rights") else {}),
                }
                for item in items
            ]
        }
        data = self._call(
            "PUT",
            f"{self._recipient_path(params, parent)}/document_visibility",
            credentials,
            json=body,
        )
        return {"document_visibility": _shape_visibility(data)}

    def _get_recipient_consumer_disclosure(
        self, params: dict, credentials: dict
    ) -> dict:
        path = f"{self._recipient_path(params)}/consumer_disclosure"
        if params.get("lang_code"):
            path = f"{path}/{_seg(params['lang_code'])}"
        data = self._call("GET", path, credentials)
        return {"consumer_disclosure": data}

    def _get_recipient_signature(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", f"{self._recipient_path(params)}/signature", credentials
        )
        return {"signature": data}

    def _get_recipient_signature_image(self, params: dict, credentials: dict) -> dict:
        return self._recipient_image(params, credentials, "signature_image")

    def _get_recipient_initials_image(self, params: dict, credentials: dict) -> dict:
        return self._recipient_image(params, credentials, "initials_image")

    def _recipient_image(self, params: dict, credentials: dict, kind: str) -> dict:
        query = {"include_chrome": "true"} if params.get("include_chrome") else None
        out = self._download(
            f"{self._recipient_path(params)}/{kind}", credentials, "image/gif", query
        )
        return {
            "envelope_id": params["envelope_id"],
            "recipient_id": params["recipient_id"],
            **out,
        }

    # -- Custom fields --------------------------------------------------------

    def _list_envelope_custom_fields(self, params: dict, credentials: dict) -> dict:
        return self._custom_fields(
            "GET", self._envelope_path(params), params, credentials
        )

    def _create_envelope_custom_fields(self, params: dict, credentials: dict) -> dict:
        return self._custom_fields(
            "POST", self._envelope_path(params), params, credentials
        )

    def _update_envelope_custom_fields(self, params: dict, credentials: dict) -> dict:
        return self._custom_fields(
            "PUT", self._envelope_path(params), params, credentials
        )

    def _delete_envelope_custom_fields(self, params: dict, credentials: dict) -> dict:
        return self._custom_fields(
            "DELETE", self._envelope_path(params), params, credentials
        )

    def _custom_fields(
        self, method: str, base: str, params: dict, credentials: dict
    ) -> dict:
        body = None
        if method != "GET":
            body = _body(
                params,
                (
                    ("text_custom_fields", "textCustomFields"),
                    ("list_custom_fields", "listCustomFields"),
                ),
            )
            if not body:
                raise ExecutionError(
                    BAD_REQUEST,
                    "requires at least one of text_custom_fields or list_custom_fields",
                )
        data = self._call(method, f"{base}/custom_fields", credentials, json=body)
        return {
            "text_custom_fields": data.get("textCustomFields") or [],
            "list_custom_fields": data.get("listCustomFields") or [],
        }

    # -- Document fields ------------------------------------------------------

    def _list_document_fields(self, params: dict, credentials: dict) -> dict:
        return self._document_fields("GET", params, credentials, "envelope")

    def _create_document_fields(self, params: dict, credentials: dict) -> dict:
        return self._document_fields("POST", params, credentials, "envelope")

    def _update_document_fields(self, params: dict, credentials: dict) -> dict:
        return self._document_fields("PUT", params, credentials, "envelope")

    def _delete_document_fields(self, params: dict, credentials: dict) -> dict:
        return self._document_fields("DELETE", params, credentials, "envelope")

    def _document_fields(
        self, method: str, params: dict, credentials: dict, parent: str
    ) -> dict:
        body = None
        if method != "GET":
            fields = _required(params, "document_fields")
            body = {
                "documentFields": [
                    {"name": f.get("name"), "value": f.get("value")} for f in fields
                ]
            }
        data = self._call(
            method,
            f"{self._document_path(params, parent)}/fields",
            credentials,
            json=body,
        )
        return {
            "document_id": params["document_id"],
            "document_fields": [
                {"name": f.get("name"), "value": f.get("value")}
                for f in data.get("documentFields") or []
            ],
        }

    # -- Envelope documents (extended) ---------------------------------------

    def _add_envelope_documents(self, params: dict, credentials: dict) -> dict:
        return self._put_documents(params, credentials, "envelope")

    def _delete_envelope_documents(self, params: dict, credentials: dict) -> dict:
        return self._delete_documents(params, credentials, "envelope")

    def _update_envelope_document(self, params: dict, credentials: dict) -> dict:
        raw = _decode_base64(params, "document_base64")
        headers = {"Content-Type": params.get("content_type") or "application/pdf"}
        if params.get("file_name"):
            name = re.sub(r'["\\\r\n]', "", str(params["file_name"]))
            headers["Content-Disposition"] = f'filename="{name}"'
        data = self._call(
            "PUT", self._document_path(params), credentials, data=raw, headers=headers
        )
        return {"document": _shape_documents({"envelopeDocuments": [data]})[0]}

    def _update_template_document(self, params: dict, credentials: dict) -> dict:
        _decode_base64(params, "document_base64")
        document = {
            "documentId": str(_required(params, "document_id")),
            "name": _required(params, "name"),
            "documentBase64": params["document_base64"],
        }
        if params.get("file_extension"):
            document["fileExtension"] = params["file_extension"]
        data = self._call(
            "PUT",
            self._document_path(params, "template"),
            credentials,
            json={"documents": [document]},
        )
        return {"document": _shape_documents({"templateDocuments": [data]})[0]}

    def _put_documents(self, params: dict, credentials: dict, parent: str) -> dict:
        documents = _required(params, "documents")
        data = self._call(
            "PUT",
            f"{self._parent_path(params, parent)}/documents",
            credentials,
            json={"documents": documents},
        )
        return {"documents": _shape_documents(data)}

    def _delete_documents(self, params: dict, credentials: dict, parent: str) -> dict:
        document_ids = _required(params, "document_ids")
        data = self._call(
            "DELETE",
            f"{self._parent_path(params, parent)}/documents",
            credentials,
            json={"documents": [{"documentId": str(d)} for d in document_ids]},
        )
        return {"deleted": True, "documents": _shape_documents(data)}

    def _list_document_tabs(self, params: dict, credentials: dict) -> dict:
        return self._get_document_tabs(params, credentials, "envelope")

    def _get_document_tabs(self, params: dict, credentials: dict, parent: str) -> dict:
        if params.get("page_number") not in (None, ""):
            path = f"{self._page_path(params, parent)}/tabs"
        else:
            path = f"{self._document_path(params, parent)}/tabs"
        data = self._call("GET", path, credentials)
        return {"document_id": params["document_id"], "tabs": data}

    def _create_document_tabs(self, params: dict, credentials: dict) -> dict:
        return self._tabs("POST", self._document_path(params), params, credentials)

    def _update_document_tabs(self, params: dict, credentials: dict) -> dict:
        return self._tabs("PUT", self._document_path(params), params, credentials)

    def _delete_document_tabs(self, params: dict, credentials: dict) -> dict:
        return self._tabs("DELETE", self._document_path(params), params, credentials)

    # -- Pages ----------------------------------------------------------------

    def _list_document_pages(self, params: dict, credentials: dict) -> dict:
        return self._list_pages(params, credentials, "envelope")

    def _list_pages(self, params: dict, credentials: dict, parent: str) -> dict:
        query = _query(
            params,
            (
                ("start_position", "start_position"),
                ("dpi", "dpi"),
                ("max_height", "max_height"),
                ("max_width", "max_width"),
            ),
        )
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        data = self._call(
            "GET",
            f"{self._document_path(params, parent)}/pages",
            credentials,
            params=query,
        )
        return {
            "document_id": params["document_id"],
            "pages": [
                {
                    "page_id": p.get("pageId"),
                    "sequence": p.get("sequence"),
                    "height": p.get("height"),
                    "width": p.get("width"),
                    "dpi": p.get("dpi"),
                    "mime_type": p.get("mimeType"),
                }
                for p in data.get("pages") or []
            ],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    def _get_page_image(self, params: dict, credentials: dict) -> dict:
        return self._page_image(params, credentials, "envelope")

    def _page_image(self, params: dict, credentials: dict, parent: str) -> dict:
        query = _query(
            params,
            (("dpi", "dpi"), ("max_height", "max_height"), ("max_width", "max_width")),
        )
        out = self._download(
            f"{self._page_path(params, parent)}/page_image",
            credentials,
            "image/png",
            query,
        )
        return {
            "document_id": params["document_id"],
            "page_number": params["page_number"],
            **out,
        }

    def _rotate_document_page(self, params: dict, credentials: dict) -> dict:
        return self._rotate_page(params, credentials, "envelope")

    def _rotate_page(self, params: dict, credentials: dict, parent: str) -> dict:
        rotate = _required(params, "rotate")
        self._call(
            "PUT",
            f"{self._page_path(params, parent)}/page_image",
            credentials,
            json={"rotate": rotate},
        )
        return {
            "rotated": True,
            "document_id": params["document_id"],
            "page_number": params["page_number"],
            "rotate": rotate,
        }

    def _delete_document_page(self, params: dict, credentials: dict) -> dict:
        return self._delete_page(params, credentials, "envelope")

    def _delete_page(self, params: dict, credentials: dict, parent: str) -> dict:
        self._call("DELETE", self._page_path(params, parent), credentials)
        return {
            "deleted": True,
            "document_id": params["document_id"],
            "page_number": params["page_number"],
        }

    def _get_envelope_html_definitions(self, params: dict, credentials: dict) -> dict:
        if params.get("document_id"):
            path = f"{self._document_path(params)}/html_definitions"
        else:
            path = f"{self._envelope_path(params)}/html_definitions"
        data = self._call("GET", path, credentials)
        return {"html_definitions": data.get("htmlDefinitions") or []}

    # -- Email settings -------------------------------------------------------

    def _get_envelope_email_settings(self, params: dict, credentials: dict) -> dict:
        return self._email_settings("GET", params, credentials)

    def _create_envelope_email_settings(self, params: dict, credentials: dict) -> dict:
        return self._email_settings("POST", params, credentials)

    def _update_envelope_email_settings(self, params: dict, credentials: dict) -> dict:
        return self._email_settings("PUT", params, credentials)

    def _delete_envelope_email_settings(self, params: dict, credentials: dict) -> dict:
        return self._email_settings("DELETE", params, credentials)

    def _email_settings(self, method: str, params: dict, credentials: dict) -> dict:
        body = None
        if method in ("POST", "PUT"):
            body = _body(
                params,
                (
                    ("reply_email_address_override", "replyEmailAddressOverride"),
                    ("reply_email_name_override", "replyEmailNameOverride"),
                ),
            )
            if params.get("bcc_email_addresses"):
                body["bccEmailAddresses"] = [
                    {"email": e} for e in params["bcc_email_addresses"]
                ]
            if not body:
                raise ExecutionError(BAD_REQUEST, "no email settings supplied")
        data = self._call(
            method,
            f"{self._envelope_path(params)}/email_settings",
            credentials,
            json=body,
        )
        return {
            "envelope_id": params["envelope_id"],
            "reply_email_address_override": data.get("replyEmailAddressOverride"),
            "reply_email_name_override": data.get("replyEmailNameOverride"),
            "bcc_email_addresses": [
                b.get("email") for b in data.get("bccEmailAddresses") or []
            ],
        }

    def _get_envelope_form_data(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", f"{self._envelope_path(params)}/form_data", credentials
        )
        return {
            "envelope_id": data.get("envelopeId") or params["envelope_id"],
            "status": data.get("status"),
            "form_data": data.get("formData") or [],
            "recipient_form_data": data.get("recipientFormData") or [],
        }

    # -- Locks ----------------------------------------------------------------

    def _get_envelope_lock(self, params: dict, credentials: dict) -> dict:
        return self._lock("GET", params, credentials, "envelope")

    def _create_envelope_lock(self, params: dict, credentials: dict) -> dict:
        return self._lock("POST", params, credentials, "envelope")

    def _update_envelope_lock(self, params: dict, credentials: dict) -> dict:
        return self._lock("PUT", params, credentials, "envelope")

    def _delete_envelope_lock(self, params: dict, credentials: dict) -> dict:
        return self._lock("DELETE", params, credentials, "envelope")

    def _lock(self, method: str, params: dict, credentials: dict, parent: str) -> dict:
        body = None
        headers = None
        if method in ("POST", "PUT"):
            body = {"lockType": "edit"}
            if params.get("lock_duration_in_seconds") is not None:
                body["lockDurationInSeconds"] = str(params["lock_duration_in_seconds"])
            if params.get("locked_by_app"):
                body["lockedByApp"] = params["locked_by_app"]
        if method in ("PUT", "DELETE"):
            token = _required(params, "lock_token")
            headers = {"X-DocuSign-Edit": json.dumps({"LockToken": token})}
        data = self._call(
            method,
            f"{self._parent_path(params, parent)}/lock",
            credentials,
            json=body,
            headers=headers,
        )
        if method == "DELETE":
            return {"deleted": True}
        return {"lock": _strip_lock(data)}

    # -- Templates applied to envelopes --------------------------------------

    def _list_envelope_templates(self, params: dict, credentials: dict) -> dict:
        if params.get("document_id"):
            path = f"{self._document_path(params)}/templates"
        else:
            path = f"{self._envelope_path(params)}/templates"
        query = _query(params, (("include", "include"),))
        data = self._call("GET", path, credentials, params=query)
        return {
            "templates": [
                {
                    "template_id": t.get("templateId"),
                    "name": t.get("name"),
                    "applied": t.get("applied"),
                    "document_id": t.get("documentId"),
                    "document_name": t.get("documentName"),
                    "uri": t.get("uri"),
                }
                for t in data.get("templates") or []
            ]
        }

    def _apply_envelope_templates(self, params: dict, credentials: dict) -> dict:
        items = _required(params, "document_templates")
        if params.get("document_id"):
            path = f"{self._document_path(params)}/templates"
        else:
            path = f"{self._envelope_path(params)}/templates"
        body = {
            "documentTemplates": [
                _body(
                    item,
                    (
                        ("template_id", "templateId"),
                        ("document_id", "documentId"),
                        ("document_start_page", "documentStartPage"),
                        ("document_end_page", "documentEndPage"),
                    ),
                    stringify=True,
                )
                for item in items
            ]
        }
        query = (
            {"preserve_template_recipient": "true"}
            if params.get("preserve_template_recipient")
            else None
        )
        data = self._call("POST", path, credentials, json=body, params=query)
        return {"document_templates": data.get("documentTemplates") or []}

    def _remove_document_template(self, params: dict, credentials: dict) -> dict:
        template_id = _seg(_required(params, "template_id"))
        self._call(
            "DELETE",
            f"{self._document_path(params)}/templates/{template_id}",
            credentials,
        )
        return {
            "deleted": True,
            "document_id": params["document_id"],
            "template_id": params["template_id"],
        }

    # -- Views ----------------------------------------------------------------

    def _view(self, params: dict, credentials: dict, kind: str, parent: str) -> dict:
        body: dict[str, Any] = {"returnUrl": _required(params, "return_url")}
        body.update(
            _body(
                params,
                (
                    ("recipient_id", "recipientId"),
                    ("user_name", "userName"),
                    ("email", "email"),
                    ("authentication_method", "authenticationMethod"),
                ),
            )
        )
        data = self._call(
            "POST",
            f"{self._parent_path(params, parent)}/views/{kind}",
            credentials,
            json=body,
        )
        return {"url": data.get("url")}

    def _create_sender_view(self, params: dict, credentials: dict) -> dict:
        return self._view(params, credentials, "sender", "envelope")

    def _create_correct_view(self, params: dict, credentials: dict) -> dict:
        return self._view(params, credentials, "correct", "envelope")

    def _create_edit_view(self, params: dict, credentials: dict) -> dict:
        return self._view(params, credentials, "edit", "envelope")

    def _create_shared_view(self, params: dict, credentials: dict) -> dict:
        _required(params, "recipient_id")
        return self._view(params, credentials, "shared", "envelope")

    def _revoke_correct_view(self, params: dict, credentials: dict) -> dict:
        self._call(
            "DELETE",
            f"{self._envelope_path(params)}/views/correct",
            credentials,
            json={},
        )
        return {"revoked": True, "envelope_id": params["envelope_id"]}

    def _create_console_view(self, params: dict, credentials: dict) -> dict:
        body = {"returnUrl": _required(params, "return_url")}
        if params.get("envelope_id"):
            body["envelopeId"] = params["envelope_id"]
        data = self._call(
            "POST",
            f"{self._account_path(params)}/views/console",
            credentials,
            json=body,
        )
        return {"url": data.get("url")}

    def _download_comments_transcript(self, params: dict, credentials: dict) -> dict:
        out = self._download(
            f"{self._envelope_path(params)}/comments/transcript",
            credentials,
            "application/pdf",
        )
        return {"envelope_id": params["envelope_id"], **out}

    # -- Envelope attachments ------------------------------------------------

    def _list_envelope_attachments(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", f"{self._envelope_path(params)}/attachments", credentials
        )
        return {
            "envelope_id": params["envelope_id"],
            "attachments": [
                _strip_attachment(a) for a in data.get("attachments") or []
            ],
        }

    def _get_envelope_attachment(self, params: dict, credentials: dict) -> dict:
        attachment_id = _seg(_required(params, "attachment_id"))
        out = self._download(
            f"{self._envelope_path(params)}/attachments/{attachment_id}",
            credentials,
            "application/octet-stream",
        )
        return {
            "envelope_id": params["envelope_id"],
            "attachment_id": params["attachment_id"],
            **out,
        }

    def _add_envelope_attachments(self, params: dict, credentials: dict) -> dict:
        attachments = _required(params, "attachments")
        data = self._call(
            "PUT",
            f"{self._envelope_path(params)}/attachments",
            credentials,
            json={"attachments": attachments},
        )
        return {
            "envelope_id": params["envelope_id"],
            "attachments": [
                _strip_attachment(a) for a in data.get("attachments") or []
            ],
        }

    def _delete_envelope_attachments(self, params: dict, credentials: dict) -> dict:
        attachment_ids = _required(params, "attachment_ids")
        self._call(
            "DELETE",
            f"{self._envelope_path(params)}/attachments",
            credentials,
            json={"attachments": [{"attachmentId": str(a)} for a in attachment_ids]},
        )
        return {
            "deleted": True,
            "envelope_id": params["envelope_id"],
            "attachment_ids": list(attachment_ids),
        }

    # -- Folders (extended) --------------------------------------------------

    def _move_envelopes(self, params: dict, credentials: dict) -> dict:
        to_folder_id = _seg(_required(params, "to_folder_id"))
        envelope_ids = list(_required(params, "envelope_ids"))
        body: dict[str, Any] = {"envelopeIds": envelope_ids}
        if params.get("from_folder_id"):
            body["fromFolderId"] = params["from_folder_id"]
        self._call(
            "PUT",
            f"{self._account_path(params)}/folders/{to_folder_id}",
            credentials,
            json=body,
        )
        return {
            "moved": True,
            "to_folder_id": params["to_folder_id"],
            "envelope_ids": envelope_ids,
        }

    def _list_search_folder_envelopes(self, params: dict, credentials: dict) -> dict:
        search_folder_id = _seg(_required(params, "search_folder_id"))
        query = _query(
            params,
            (
                ("from_date", "from_date"),
                ("to_date", "to_date"),
                ("start_position", "start_position"),
                ("include_recipients", "include_recipients"),
                ("order", "order"),
                ("order_by", "order_by"),
            ),
        )
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        data = self._call(
            "GET",
            f"{self._account_path(params)}/search_folders/{search_folder_id}",
            credentials,
            params=query,
        )
        return {
            "search_folder_id": params["search_folder_id"],
            "envelopes": [
                {
                    "envelope_id": i.get("envelopeId"),
                    "status": i.get("status"),
                    "subject": i.get("subject"),
                    "sender_name": i.get("senderName"),
                    "sender_email": i.get("senderEmail"),
                    "created_date_time": i.get("createdDateTime"),
                    "sent_date_time": i.get("sentDateTime"),
                    "completed_date_time": i.get("completedDateTime"),
                }
                for i in data.get("folderItems") or []
            ],
            "result_set_size": data.get("resultSetSize"),
            "total_rows": data.get("totalRows"),
        }

    # -- Templates (extended) ------------------------------------------------

    def _create_template(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        data = self._call(
            "POST",
            f"{self._account_path(params)}/templates",
            credentials,
            json=_template_body(params),
        )
        return {
            "template": {
                "template_id": data.get("templateId"),
                "name": data.get("name"),
                "uri": data.get("uri"),
            }
        }

    def _update_template(self, params: dict, credentials: dict) -> dict:
        body = _template_body(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "update_template requires a field to set")
        data = self._call("PUT", self._template_path(params), credentials, json=body)
        return {"template_id": params["template_id"], "update_summary": data}

    def _share_template_with_groups(self, params: dict, credentials: dict) -> dict:
        return self._template_groups("PUT", params, credentials)

    def _unshare_template_from_groups(self, params: dict, credentials: dict) -> dict:
        return self._template_groups("DELETE", params, credentials)

    def _template_groups(self, method: str, params: dict, credentials: dict) -> dict:
        group_ids = _required(params, "group_ids")
        data = self._call(
            method,
            f"{self._template_path(params)}/groups",
            credentials,
            json={"groups": [{"groupId": str(g)} for g in group_ids]},
        )
        return {
            "template_id": params["template_id"],
            "groups": [_strip_group(g) for g in data.get("groups") or []],
        }

    def _get_template_notification(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", f"{self._template_path(params)}/notification", credentials
        )
        return {"notification": data}

    def _update_template_notification(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "PUT",
            f"{self._template_path(params)}/notification",
            credentials,
            json=_notification_body(params),
        )
        return {"notification": data}

    def _list_template_recipients(self, params: dict, credentials: dict) -> dict:
        query = {"include_tabs": "true"} if params.get("include_tabs") else None
        data = self._call(
            "GET",
            f"{self._template_path(params)}/recipients",
            credentials,
            params=query,
        )
        return _shape_recipients(data)

    def _add_template_recipients(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "POST",
            f"{self._template_path(params)}/recipients",
            credentials,
            json=_recipients_body(params),
        )
        return _shape_recipients(data)

    def _update_template_recipients(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "PUT",
            f"{self._template_path(params)}/recipients",
            credentials,
            json=_recipients_body(params),
        )
        return {
            "template_id": params["template_id"],
            "recipient_update_results": data.get("recipientUpdateResults") or [],
        }

    def _delete_template_recipient(self, params: dict, credentials: dict) -> dict:
        self._call("DELETE", self._recipient_path(params, "template"), credentials)
        return {
            "deleted": True,
            "template_id": params["template_id"],
            "recipient_id": params["recipient_id"],
        }

    def _get_template_recipient_tabs(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", f"{self._recipient_path(params, 'template')}/tabs", credentials
        )
        return {"tabs": data}

    def _create_template_recipient_tabs(self, params: dict, credentials: dict) -> dict:
        return self._tabs(
            "POST", self._recipient_path(params, "template"), params, credentials
        )

    def _update_template_recipient_tabs(self, params: dict, credentials: dict) -> dict:
        return self._tabs(
            "PUT", self._recipient_path(params, "template"), params, credentials
        )

    def _delete_template_recipient_tabs(self, params: dict, credentials: dict) -> dict:
        return self._tabs(
            "DELETE", self._recipient_path(params, "template"), params, credentials
        )

    def _get_template_recipient_document_visibility(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._get_visibility(params, credentials, "template")

    def _update_template_recipient_document_visibility(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._put_visibility(params, credentials, "template")

    def _list_template_documents(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", f"{self._template_path(params)}/documents", credentials
        )
        return {
            "template_id": params["template_id"],
            "documents": _shape_documents(data),
        }

    def _download_template_document(self, params: dict, credentials: dict) -> dict:
        document_id = params.get("document_id") or "combined"
        out = self._download(
            f"{self._template_path(params)}/documents/{_seg(document_id)}",
            credentials,
            "application/pdf",
        )
        return {
            "template_id": params["template_id"],
            "document_id": document_id,
            **out,
        }

    def _add_template_documents(self, params: dict, credentials: dict) -> dict:
        return self._put_documents(params, credentials, "template")

    def _delete_template_documents(self, params: dict, credentials: dict) -> dict:
        return self._delete_documents(params, credentials, "template")

    def _list_template_document_tabs(self, params: dict, credentials: dict) -> dict:
        return self._get_document_tabs(params, credentials, "template")

    def _list_template_document_fields(self, params: dict, credentials: dict) -> dict:
        return self._document_fields("GET", params, credentials, "template")

    def _list_template_document_pages(self, params: dict, credentials: dict) -> dict:
        return self._list_pages(params, credentials, "template")

    def _get_template_page_image(self, params: dict, credentials: dict) -> dict:
        return self._page_image(params, credentials, "template")

    def _rotate_template_page(self, params: dict, credentials: dict) -> dict:
        return self._rotate_page(params, credentials, "template")

    def _delete_template_page(self, params: dict, credentials: dict) -> dict:
        return self._delete_page(params, credentials, "template")

    def _list_template_custom_fields(self, params: dict, credentials: dict) -> dict:
        return self._custom_fields(
            "GET", self._template_path(params), params, credentials
        )

    def _create_template_custom_fields(self, params: dict, credentials: dict) -> dict:
        return self._custom_fields(
            "POST", self._template_path(params), params, credentials
        )

    def _update_template_custom_fields(self, params: dict, credentials: dict) -> dict:
        return self._custom_fields(
            "PUT", self._template_path(params), params, credentials
        )

    def _delete_template_custom_fields(self, params: dict, credentials: dict) -> dict:
        return self._custom_fields(
            "DELETE", self._template_path(params), params, credentials
        )

    def _get_template_lock(self, params: dict, credentials: dict) -> dict:
        return self._lock("GET", params, credentials, "template")

    def _create_template_lock(self, params: dict, credentials: dict) -> dict:
        return self._lock("POST", params, credentials, "template")

    def _update_template_lock(self, params: dict, credentials: dict) -> dict:
        return self._lock("PUT", params, credentials, "template")

    def _delete_template_lock(self, params: dict, credentials: dict) -> dict:
        return self._lock("DELETE", params, credentials, "template")

    def _create_template_edit_view(self, params: dict, credentials: dict) -> dict:
        return self._view(params, credentials, "edit", "template")

    def _create_template_recipient_preview_view(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._view(params, credentials, "recipient_preview", "template")

    def _list_favorite_templates(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", f"{self._account_path(params)}/favorite_templates", credentials
        )
        return {"favorite_templates": _shape_favorites(data)}

    def _add_favorite_templates(self, params: dict, credentials: dict) -> dict:
        return self._favorites("PUT", params, credentials)

    def _remove_favorite_templates(self, params: dict, credentials: dict) -> dict:
        return self._favorites("DELETE", params, credentials)

    def _favorites(self, method: str, params: dict, credentials: dict) -> dict:
        template_ids = _required(params, "template_ids")
        data = self._call(
            method,
            f"{self._account_path(params)}/favorite_templates",
            credentials,
            json={"favoriteTemplates": [{"templateId": str(t)} for t in template_ids]},
        )
        return {
            "favorite_templates": _shape_favorites(data),
            "templates_updated_count": data.get("templatesUpdatedCount"),
        }

    # -- Account --------------------------------------------------------------

    def _get_account(self, params: dict, credentials: dict) -> dict:
        query = (
            {"include_account_settings": "true"}
            if params.get("include_account_settings")
            else None
        )
        data = self._call("GET", self._account_path(params), credentials, params=query)
        return {"account": data}

    def _get_account_settings(self, params: dict, credentials: dict) -> dict:
        data = self._call("GET", f"{self._account_path(params)}/settings", credentials)
        return {"settings": data}

    # -- Billing (read only) --------------------------------------------------

    def _get_billing_plan(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (
                ("include_successor_plans", "include_successor_plans"),
                ("include_downgrade_information", "include_downgrade_information"),
                ("include_metadata", "include_metadata"),
                ("include_tax_exempt_id", "include_tax_exempt_id"),
            ),
        )
        query["include_credit_card_information"] = "false"
        data = self._call(
            "GET", self._acct(params, "billing_plan"), credentials, params=query
        )
        # Card, bank account and payment processor details are payment instruments.
        return {"billing_plan": scrub.drop(data, _BILLING_INSTRUMENT_FIELDS)}

    def _list_billing_charges(self, params: dict, credentials: dict) -> dict:
        query = _query(params, (("include_charges", "include_charges"),))
        data = self._call(
            "GET", self._acct(params, "billing_charges"), credentials, params=query
        )
        return {"charges": data.get("billingChargeItems") or []}

    def _list_billing_invoices(self, params: dict, credentials: dict) -> dict:
        query = _query(params, (("from_date", "from_date"), ("to_date", "to_date")))
        data = self._call(
            "GET", self._acct(params, "billing_invoices"), credentials, params=query
        )
        return {
            "invoices": data.get("billingInvoices") or [],
            "next_uri": data.get("nextUri"),
        }

    def _list_past_due_billing_invoices(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", self._acct(params, "billing_invoices_past_due"), credentials
        )
        return {
            "invoices": data.get("billingInvoices") or [],
            "past_due_balance": data.get("pastDueBalance"),
            "account_balance": data.get("accountBalance"),
            "currency_code": data.get("currencyCode"),
            "payment_allowed": data.get("paymentAllowed"),
        }

    def _get_billing_invoice(self, params: dict, credentials: dict) -> dict:
        path = self._acct(params, "billing_invoices", _id(params, "invoice_id"))
        return {"invoice": self._call("GET", path, credentials)}

    def _download_billing_invoice(self, params: dict, credentials: dict) -> dict:
        path = self._acct(params, "billing_invoices", _id(params, "invoice_id"))
        out = self._download(path, credentials, "application/pdf")
        return {"invoice_id": params["invoice_id"], **out}

    def _list_billing_payments(self, params: dict, credentials: dict) -> dict:
        query = _query(params, (("from_date", "from_date"), ("to_date", "to_date")))
        data = self._call(
            "GET", self._acct(params, "billing_payments"), credentials, params=query
        )
        return {
            "payments": data.get("billingPayments") or [],
            "next_uri": data.get("nextUri"),
        }

    def _get_billing_payment(self, params: dict, credentials: dict) -> dict:
        path = self._acct(params, "billing_payments", _id(params, "payment_id"))
        return {"payment": self._call("GET", path, credentials)}

    def _list_supported_languages(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", f"{self._account_path(params)}/supported_languages", credentials
        )
        return {"languages": data.get("languages") or []}

    def _list_unsupported_file_types(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", f"{self._account_path(params)}/unsupported_file_types", credentials
        )
        return {"file_types": data.get("fileTypes") or []}

    def _get_notification_defaults(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET",
            f"{self._account_path(params)}/settings/notification_defaults",
            credentials,
        )
        return {"notification_defaults": data}

    def _list_account_custom_fields(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", f"{self._account_path(params)}/custom_fields", credentials
        )
        return {
            "text_custom_fields": data.get("textCustomFields") or [],
            "list_custom_fields": data.get("listCustomFields") or [],
        }

    def _list_permission_profiles(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", f"{self._account_path(params)}/permission_profiles", credentials
        )
        return {
            "permission_profiles": [
                {
                    "permission_profile_id": p.get("permissionProfileId"),
                    "permission_profile_name": p.get("permissionProfileName"),
                    "user_count": p.get("userCount"),
                    "modified_date_time": p.get("modifiedDateTime"),
                }
                for p in data.get("permissionProfiles") or []
            ]
        }

    def _list_brands(self, params: dict, credentials: dict) -> dict:
        data = self._call("GET", f"{self._account_path(params)}/brands", credentials)
        return _shape_brands(data)

    def _get_brand(self, params: dict, credentials: dict) -> dict:
        brand_id = _seg(_required(params, "brand_id"))
        data = self._call(
            "GET", f"{self._account_path(params)}/brands/{brand_id}", credentials
        )
        return {"brand": data}

    def _list_custom_tabs(self, params: dict, credentials: dict) -> dict:
        query = {"custom_tab_only": "true"} if params.get("custom_tab_only") else None
        data = self._call(
            "GET",
            f"{self._account_path(params)}/tab_definitions",
            credentials,
            params=query,
        )
        return {
            "custom_tabs": [
                {
                    "custom_tab_id": t.get("customTabId"),
                    "name": t.get("name"),
                    "type": t.get("type"),
                    "tab_label": t.get("tabLabel"),
                    "last_modified": t.get("lastModified"),
                }
                for t in data.get("tabs") or []
            ]
        }

    def _get_custom_tab(self, params: dict, credentials: dict) -> dict:
        custom_tab_id = _seg(_required(params, "custom_tab_id"))
        data = self._call(
            "GET",
            f"{self._account_path(params)}/tab_definitions/{custom_tab_id}",
            credentials,
        )
        return {"custom_tab": data}

    # -- Users and groups ----------------------------------------------------

    def _list_users(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (
                ("email", "email"),
                ("email_substring", "email_substring"),
                ("user_name_substring", "user_name_substring"),
                ("status", "status"),
                ("group_id", "group_id"),
                ("start_position", "start_position"),
            ),
        )
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        data = self._call(
            "GET", f"{self._account_path(params)}/users", credentials, params=query
        )
        return {
            "users": [_strip_account_user(u) for u in data.get("users") or []],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
            "next_uri": data.get("nextUri"),
        }

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(_required(params, "user_id"))
        data = self._call(
            "GET", f"{self._account_path(params)}/users/{user_id}", credentials
        )
        return {"user": _scrub_user(data)}

    def _get_user_profile(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(_required(params, "user_id"))
        data = self._call(
            "GET", f"{self._account_path(params)}/users/{user_id}/profile", credentials
        )
        if isinstance(data.get("userDetails"), dict):
            data = {**data, "userDetails": _scrub_user(data["userDetails"])}
        return {"profile": data}

    def _get_user_settings(self, params: dict, credentials: dict) -> dict:
        user_id = _seg(_required(params, "user_id"))
        data = self._call(
            "GET", f"{self._account_path(params)}/users/{user_id}/settings", credentials
        )
        return {"settings": data}

    def _list_groups(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (
                ("search_text", "search_text"),
                ("group_type", "group_type"),
                ("start_position", "start_position"),
            ),
        )
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        query["include_usercount"] = "true"
        data = self._call(
            "GET", f"{self._account_path(params)}/groups", credentials, params=query
        )
        return {
            "groups": [_strip_group(g) for g in data.get("groups") or []],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    def _list_group_users(self, params: dict, credentials: dict) -> dict:
        group_id = _seg(_required(params, "group_id"))
        query = _query(params, (("start_position", "start_position"),))
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        data = self._call(
            "GET",
            f"{self._account_path(params)}/groups/{group_id}/users",
            credentials,
            params=query,
        )
        return {
            "group_id": params["group_id"],
            "users": [_strip_account_user(u) for u in data.get("users") or []],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    def _add_group_users(self, params: dict, credentials: dict) -> dict:
        return self._group_users("PUT", params, credentials)

    def _remove_group_users(self, params: dict, credentials: dict) -> dict:
        return self._group_users("DELETE", params, credentials)

    def _group_users(self, method: str, params: dict, credentials: dict) -> dict:
        group_id = _seg(_required(params, "group_id"))
        user_ids = _required(params, "user_ids")
        data = self._call(
            method,
            f"{self._account_path(params)}/groups/{group_id}/users",
            credentials,
            json={"users": [{"userId": str(u)} for u in user_ids]},
        )
        return {
            "group_id": params["group_id"],
            "users": [_strip_account_user(u) for u in data.get("users") or []],
        }

    # -- Signing groups -------------------------------------------------------

    def _list_signing_groups(self, params: dict, credentials: dict) -> dict:
        query = _query(params, (("group_type", "group_type"),))
        data = self._call(
            "GET",
            f"{self._account_path(params)}/signing_groups",
            credentials,
            params=query,
        )
        return {
            "signing_groups": [
                {
                    "signing_group_id": g.get("signingGroupId"),
                    "group_name": g.get("groupName"),
                    "group_email": g.get("groupEmail"),
                    "group_type": g.get("groupType"),
                    "modified": g.get("modified"),
                }
                for g in data.get("groups") or []
            ]
        }

    def _get_signing_group(self, params: dict, credentials: dict) -> dict:
        signing_group_id = _seg(_required(params, "signing_group_id"))
        data = self._call(
            "GET",
            f"{self._account_path(params)}/signing_groups/{signing_group_id}",
            credentials,
        )
        return {"signing_group": data}

    def _list_signing_group_users(self, params: dict, credentials: dict) -> dict:
        signing_group_id = _seg(_required(params, "signing_group_id"))
        data = self._call(
            "GET",
            f"{self._account_path(params)}/signing_groups/{signing_group_id}/users",
            credentials,
        )
        return {
            "signing_group_id": params["signing_group_id"],
            "users": [
                {"user_name": u.get("userName"), "email": u.get("email")}
                for u in data.get("users") or []
            ],
        }

    # -- PowerForms -----------------------------------------------------------

    def _list_powerforms(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (
                ("search_text", "search_text"),
                ("from_date", "from_date"),
                ("to_date", "to_date"),
                ("order", "order"),
                ("order_by", "order_by"),
                ("start_position", "start_position"),
            ),
        )
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        data = self._call(
            "GET", f"{self._account_path(params)}/powerforms", credentials, params=query
        )
        return {
            "powerforms": [
                {
                    "powerform_id": f.get("powerFormId"),
                    "name": f.get("name"),
                    "template_id": f.get("templateId"),
                    "template_name": f.get("templateName"),
                    "is_active": f.get("isActive"),
                    "times_used": f.get("timesUsed"),
                    "powerform_url": f.get("powerFormUrl"),
                    "created_date_time": f.get("createdDateTime"),
                }
                for f in data.get("powerForms") or []
            ],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    def _get_powerform(self, params: dict, credentials: dict) -> dict:
        powerform_id = _seg(_required(params, "powerform_id"))
        data = self._call(
            "GET",
            f"{self._account_path(params)}/powerforms/{powerform_id}",
            credentials,
        )
        return {"powerform": data}

    def _get_powerform_form_data(self, params: dict, credentials: dict) -> dict:
        powerform_id = _seg(_required(params, "powerform_id"))
        query = _query(params, (("from_date", "from_date"), ("to_date", "to_date")))
        query["data_layout"] = "Native"
        data = self._call(
            "GET",
            f"{self._account_path(params)}/powerforms/{powerform_id}/form_data",
            credentials,
            params=query,
        )
        return {
            "powerform_id": params["powerform_id"],
            "envelopes": data.get("envelopes") or [],
        }

    # -- Bulk send ------------------------------------------------------------

    def _list_bulk_send_lists(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", f"{self._account_path(params)}/bulk_send_lists", credentials
        )
        return {
            "bulk_send_lists": [
                {
                    "bulk_send_list_id": item.get("bulkSendListId"),
                    "name": item.get("name"),
                    "created_by_user": item.get("createdByUser"),
                    "created_date": item.get("createdDate"),
                }
                for item in data.get("bulkListSummaries") or []
            ]
        }

    def _bulk_list_path(self, params: dict) -> str:
        list_id = _seg(_required(params, "bulk_send_list_id"))
        return f"{self._account_path(params)}/bulk_send_lists/{list_id}"

    def _get_bulk_send_list(self, params: dict, credentials: dict) -> dict:
        data = self._call("GET", self._bulk_list_path(params), credentials)
        return {"bulk_send_list": data}

    def _create_bulk_send_list(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "bulkCopies": _required(params, "bulk_copies"),
        }
        data = self._call(
            "POST",
            f"{self._account_path(params)}/bulk_send_lists",
            credentials,
            json=body,
        )
        return {"bulk_send_list_id": data.get("listId"), "bulk_send_list": data}

    def _update_bulk_send_list(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _required(params, "name"),
            "bulkCopies": _required(params, "bulk_copies"),
        }
        data = self._call("PUT", self._bulk_list_path(params), credentials, json=body)
        return {
            "bulk_send_list_id": params["bulk_send_list_id"],
            "bulk_send_list": data,
        }

    def _delete_bulk_send_list(self, params: dict, credentials: dict) -> dict:
        self._call("DELETE", self._bulk_list_path(params), credentials)
        return {"deleted": True, "bulk_send_list_id": params["bulk_send_list_id"]}

    def _send_bulk_send_list(self, params: dict, credentials: dict) -> dict:
        return self._bulk_send(params, credentials, "send")

    def _test_bulk_send_list(self, params: dict, credentials: dict) -> dict:
        return self._bulk_send(params, credentials, "test")

    def _bulk_send(self, params: dict, credentials: dict, kind: str) -> dict:
        body = {"envelopeOrTemplateId": _required(params, "envelope_or_template_id")}
        if params.get("batch_name"):
            body["batchName"] = params["batch_name"]
        data = self._call(
            "POST", f"{self._bulk_list_path(params)}/{kind}", credentials, json=body
        )
        if kind == "test":
            return {
                "can_be_sent": data.get("canBeSent"),
                "validation_errors": data.get("validationErrors") or [],
                "validation_error_details": data.get("validationErrorDetails") or [],
            }
        return {
            "batch_id": data.get("batchId"),
            "batch_name": data.get("batchName"),
            "batch_size": data.get("batchSize"),
            "envelope_or_template_id": data.get("envelopeOrTemplateId"),
            "errors": data.get("errors") or [],
            "queue_limit": data.get("queueLimit"),
            "total_queued": data.get("totalQueued"),
        }

    def _list_bulk_send_batches(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (
                ("status", "status"),
                ("search_text", "search_text"),
                ("from_date", "from_date"),
                ("to_date", "to_date"),
                ("start_position", "start_position"),
            ),
        )
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        data = self._call(
            "GET",
            f"{self._account_path(params)}/bulk_send_batch",
            credentials,
            params=query,
        )
        return {
            "batches": [
                {
                    "batch_id": b.get("batchId"),
                    "batch_name": b.get("batchName"),
                    "batch_size": b.get("batchSize"),
                    "sent": b.get("sent"),
                    "failed": b.get("failed"),
                    "queued": b.get("queued"),
                    "submitted_date": b.get("submittedDate"),
                    "action": b.get("action"),
                    "action_status": b.get("actionStatus"),
                }
                for b in data.get("bulkBatchSummaries") or []
            ],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    def _batch_path(self, params: dict) -> str:
        batch_id = _seg(_required(params, "bulk_send_batch_id"))
        return f"{self._account_path(params)}/bulk_send_batch/{batch_id}"

    def _get_bulk_send_batch(self, params: dict, credentials: dict) -> dict:
        data = self._call("GET", self._batch_path(params), credentials)
        return {"batch": data}

    def _rename_bulk_send_batch(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "PUT",
            self._batch_path(params),
            credentials,
            json={"batchName": _required(params, "batch_name")},
        )
        return {"batch": data}

    def _list_bulk_send_batch_envelopes(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (
                ("status", "status"),
                ("search_text", "search_text"),
                ("start_position", "start_position"),
            ),
        )
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        data = self._call(
            "GET", f"{self._batch_path(params)}/envelopes", credentials, params=query
        )
        return {
            "envelopes": [_strip_envelope(e) for e in data.get("envelopes") or []],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    def _apply_bulk_send_batch_action(self, params: dict, credentials: dict) -> dict:
        action = _required(params, "action")
        body: dict[str, Any] = {"action": action}
        if action == "void":
            body["voidReason"] = _required(params, "void_reason")
        data = self._call(
            "PUT", f"{self._batch_path(params)}/{_seg(action)}", credentials, json=body
        )
        return {"batch": data}

    # -- Workflow, scheduled sending and delayed routing ----------------------

    def _workflow(
        self, method: str, parent: str, params: dict, credentials: dict
    ) -> dict:
        body = None
        if method == "PUT":
            body = _required_body(params, _WORKFLOW_FIELDS, "workflow")
        data = self._call(
            method,
            f"{self._parent_path(params, parent)}/workflow",
            credentials,
            json=body,
        )
        if method == "DELETE":
            return _deleted(params, f"{parent}_id")
        return {"workflow": data}

    def _scheduled_sending(
        self, method: str, parent: str, params: dict, credentials: dict
    ) -> dict:
        body = None
        if method == "PUT":
            body = _required_body(params, _SCHEDULE_FIELDS, "scheduled sending")
        data = self._call(
            method,
            f"{self._parent_path(params, parent)}/workflow/scheduledSending",
            credentials,
            json=body,
        )
        if method == "DELETE":
            return _deleted(params, f"{parent}_id")
        return {"scheduled_sending": data}

    def _workflow_step_path(self, params: dict, parent: str) -> str:
        step_id = _id(params, "workflow_step_id")
        return f"{self._parent_path(params, parent)}/workflow/steps/{step_id}"

    def _workflow_step(
        self, method: str, parent: str, params: dict, credentials: dict
    ) -> dict:
        body = None
        if method == "POST":
            path = f"{self._parent_path(params, parent)}/workflow/steps"
        else:
            path = self._workflow_step_path(params, parent)
        if method in ("POST", "PUT"):
            body = _required_body(params, _STEP_FIELDS, "workflow step")
        data = self._call(method, path, credentials, json=body)
        if method == "DELETE":
            return _deleted(params, f"{parent}_id", "workflow_step_id")
        return {"workflow_step": data}

    def _delayed_routing(
        self, method: str, parent: str, params: dict, credentials: dict
    ) -> dict:
        body = None
        if method == "PUT":
            body = _required_body(params, _DELAY_FIELDS, "delayed routing")
        data = self._call(
            method,
            f"{self._workflow_step_path(params, parent)}/delayedRouting",
            credentials,
            json=body,
        )
        if method == "DELETE":
            return _deleted(params, f"{parent}_id", "workflow_step_id")
        return {"delayed_routing": data}

    # -- Envelope sharing -----------------------------------------------------

    def _list_envelope_shares(self, params: dict, credentials: dict) -> dict:
        data = self._call("GET", f"{self._envelope_path(params)}/shares", credentials)
        return {"shares": [_shape_share(s) for s in data.get("shares") or []]}

    def _share_path(self, params: dict) -> str:
        return f"{self._envelope_path(params)}/shares/{_id(params, 'share_id')}"

    def _get_envelope_share(self, params: dict, credentials: dict) -> dict:
        data = self._call("GET", self._share_path(params), credentials)
        return {"share": _shape_share(data)}

    def _envelope_shares(self, method: str, params: dict, credentials: dict) -> dict:
        shares = _required(params, "shares")
        body = {
            "shares": [
                {
                    "agentUser": _body(
                        s, (("user_id", "userId"), ("email", "email"), ("name", "name"))
                    ),
                    **_body(
                        s,
                        (
                            ("permission", "permission"),
                            ("custom_message", "customMessage"),
                        ),
                    ),
                }
                for s in shares
            ]
        }
        data = self._call(
            method, f"{self._envelope_path(params)}/shares", credentials, json=body
        )
        if method == "DELETE":
            return _deleted(params, "envelope_id")
        return {"shares": [_shape_share(s) for s in data.get("shares") or []]}

    def _update_envelope_share(self, params: dict, credentials: dict) -> dict:
        body = _required_body(
            params,
            (("permission", "permission"), ("custom_message", "customMessage")),
            "share",
        )
        data = self._call("PUT", self._share_path(params), credentials, json=body)
        return {"share": _shape_share(data)}

    def _delete_envelope_share(self, params: dict, credentials: dict) -> dict:
        self._call("DELETE", self._share_path(params), credentials)
        return _deleted(params, "envelope_id", "share_id")

    def _list_shared_envelopes(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (
                ("status", "status"),
                ("from_date", "from_date"),
                ("to_date", "to_date"),
                ("search_text", "search_text"),
                ("order", "order"),
                ("order_by", "order_by"),
                ("include", "include"),
                ("start_position", "start_position"),
            ),
        )
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        data = self._call(
            "GET", self._acct(params, "envelopes", "shared"), credentials, params=query
        )
        return {
            "envelopes": [_strip_envelope(e) for e in data.get("envelopes") or []],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    # -- Envelope transfer rules ---------------------------------------------

    def _transfer_rules_path(self, params: dict) -> str:
        return self._acct(params, "envelopes", "transfer_rules")

    def _list_envelope_transfer_rules(self, params: dict, credentials: dict) -> dict:
        query = _query(params, (("start_position", "start_position"),))
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        data = self._call(
            "GET", self._transfer_rules_path(params), credentials, params=query
        )
        return _shape_transfer_rules(data)

    def _create_envelope_transfer_rule(self, params: dict, credentials: dict) -> dict:
        body = _transfer_rule_body(params)
        body["fromUsers"] = [
            {"userId": str(u)} for u in params.get("from_user_ids") or []
        ]
        body["fromGroups"] = [
            {"groupId": str(g)} for g in params.get("from_group_ids") or []
        ]
        if not body["fromUsers"] and not body["fromGroups"]:
            raise ExecutionError(
                BAD_REQUEST, "requires from_user_ids or from_group_ids"
            )
        data = self._call(
            "POST", self._transfer_rules_path(params), credentials, json=body
        )
        return _shape_transfer_rules(data)

    def _update_envelope_transfer_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _id(params, "envelope_transfer_rule_id")
        body = _transfer_rule_body(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no transfer rule fields supplied")
        data = self._call(
            "PUT",
            f"{self._transfer_rules_path(params)}/{rule_id}",
            credentials,
            json=body,
        )
        return {"envelope_transfer_rule": data}

    def _update_envelope_transfer_rules(self, params: dict, credentials: dict) -> dict:
        rules = _required(params, "envelope_transfer_rules")
        data = self._call(
            "PUT",
            self._transfer_rules_path(params),
            credentials,
            json={"envelopeTransferRules": rules},
        )
        return _shape_transfer_rules(data)

    def _delete_envelope_transfer_rule(self, params: dict, credentials: dict) -> dict:
        rule_id = _id(params, "envelope_transfer_rule_id")
        self._call(
            "DELETE", f"{self._transfer_rules_path(params)}/{rule_id}", credentials
        )
        return _deleted(params, "envelope_transfer_rule_id")

    # -- Envelope and template authoring extras ------------------------------

    def _delete_recipients(self, parent: str, params: dict, credentials: dict) -> dict:
        data = self._call(
            "DELETE",
            f"{self._parent_path(params, parent)}/recipients",
            credentials,
            json=_recipients_body(params),
        )
        return {"deleted": True, **_shape_recipients(data)}

    def _put_visibility_list(
        self, parent: str, params: dict, credentials: dict
    ) -> dict:
        items = _required(params, "document_visibility")
        body = {
            "documentVisibility": [
                {
                    "recipientId": str(_required(item, "recipient_id")),
                    "documentId": str(_required(item, "document_id")),
                    "visible": _flag(item.get("visible", True)),
                    **({"rights": item["rights"]} if item.get("rights") else {}),
                }
                for item in items
            ]
        }
        data = self._call(
            "PUT",
            f"{self._parent_path(params, parent)}/recipients/document_visibility",
            credentials,
            json=body,
        )
        return {"document_visibility": _shape_visibility(data)}

    def _update_envelope_attachment(self, params: dict, credentials: dict) -> dict:
        attachment_id = _id(params, "attachment_id")
        body = _required_body(
            params,
            (
                ("name", "name"),
                ("data", "data"),
                ("attachment_type", "attachmentType"),
                ("label", "label"),
                ("access_control", "accessControl"),
                ("remote_url", "remoteUrl"),
            ),
            "attachment",
        )
        body["attachmentId"] = str(params["attachment_id"])
        data = self._call(
            "PUT",
            f"{self._envelope_path(params)}/attachments/{attachment_id}",
            credentials,
            json=body,
        )
        return {
            "envelope_id": params["envelope_id"],
            "attachments": [
                _strip_attachment(a) for a in data.get("attachments") or []
            ],
        }

    def _docgen_form_fields(self, method: str, params: dict, credentials: dict) -> dict:
        body = query = None
        if method == "PUT":
            body = {"docGenFormFields": _required(params, "docgen_form_fields")}
            query = _query(
                params,
                (("update_docgen_formfields_only", "update_docgen_formfields_only"),),
            )
        data = self._call(
            method,
            f"{self._envelope_path(params)}/docGenFormFields",
            credentials,
            json=body,
            params=query,
        )
        return {
            "docgen_form_fields": data.get("docGenFormFields") or [],
            "error_details": data.get("errorDetails"),
        }

    def _html_preview(
        self, parent: str, per_document: bool, params: dict, credentials: dict
    ) -> dict:
        base = (
            self._document_path(params, parent)
            if per_document
            else self._parent_path(params, parent)
        )
        body = _body(
            params,
            (
                ("display_anchor_prefix", "displayAnchorPrefix"),
                ("display_order", "displayOrder"),
                ("display_page_number", "displayPageNumber"),
                ("header_label", "headerLabel"),
                ("max_screen_width", "maxScreenWidth"),
                ("remove_empty_tags", "removeEmptyTags"),
            ),
            stringify=True,
        )
        body["source"] = _required(params, "source")
        if params.get("show_mobile_optimized_toggle") is not None:
            body["showMobileOptimizedToggle"] = _flag(
                params["show_mobile_optimized_toggle"]
            )
        if params.get("display_anchors") is not None:
            body["displayAnchors"] = params["display_anchors"]
        data = self._call(
            "POST", f"{base}/responsive_html_preview", credentials, json=body
        )
        return {"html_definitions": data.get("htmlDefinitions") or []}

    def _upload_recipient_image(
        self, kind: str, params: dict, credentials: dict
    ) -> dict:
        self._upload_image(
            "PUT", f"{self._recipient_path(params)}/{kind}", params, credentials
        )
        return {
            "uploaded": True,
            "envelope_id": params["envelope_id"],
            "recipient_id": params["recipient_id"],
        }

    def _create_identity_manual_review_view(
        self, params: dict, credentials: dict
    ) -> dict:
        data = self._call(
            "POST",
            f"{self._recipient_path(params)}/views/identity_manual_review",
            credentials,
        )
        return {"url": data.get("url")}

    def _template_document_tabs(
        self, method: str, params: dict, credentials: dict
    ) -> dict:
        return self._tabs(
            method, self._document_path(params, "template"), params, credentials
        )

    def _template_document_fields(
        self, method: str, params: dict, credentials: dict
    ) -> dict:
        return self._document_fields(method, params, credentials, "template")

    def _get_template_html_definitions(self, params: dict, credentials: dict) -> dict:
        if params.get("document_id"):
            path = f"{self._document_path(params, 'template')}/html_definitions"
        else:
            path = f"{self._template_path(params)}/html_definitions"
        data = self._call("GET", path, credentials)
        return {"html_definitions": data.get("htmlDefinitions") or []}

    def _update_template_auto_match(self, params: dict, credentials: dict) -> dict:
        templates = _required(params, "templates")
        body = {
            "templates": [
                {
                    "templateId": str(_required(t, "template_id")),
                    "autoMatch": _flag(t.get("auto_match", True)),
                }
                for t in templates
            ]
        }
        data = self._call(
            "PUT", self._acct(params, "templates", "auto_match"), credentials, json=body
        )
        return {
            "templates": [
                {"template_id": t.get("templateId"), "auto_match": t.get("autoMatch")}
                for t in data.get("templates") or []
            ]
        }

    # -- User administration --------------------------------------------------

    def _user_path(self, params: dict) -> str:
        return self._acct(params, "users", _id(params, "user_id"))

    def _create_users(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "POST",
            self._acct(params, "users"),
            credentials,
            json={"newUsers": _required(params, "new_users")},
        )
        # apiPassword is a generated legacy API credential for the new user.
        return {
            "new_users": [
                scrub.drop(u, (*_USER_SECRET_FIELDS, "apiPassword"))
                for u in data.get("newUsers") or []
            ]
        }

    def _update_users(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "PUT",
            self._acct(params, "users"),
            credentials,
            json={"users": _required(params, "users")},
            params=_query(params, (("allow_all_languages", "allow_all_languages"),)),
        )
        return {"users": [_scrub_user(u) for u in data.get("users") or []]}

    def _update_user(self, params: dict, credentials: dict) -> dict:
        body = _required_body(params, _USER_FIELDS, "user")
        data = self._call(
            "PUT",
            self._user_path(params),
            credentials,
            json=body,
            params=_query(params, (("allow_all_languages", "allow_all_languages"),)),
        )
        return {"user": _scrub_user(data)}

    def _close_users(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "DELETE",
            self._acct(params, "users"),
            credentials,
            json=_ids_body("users", "userId", _required(params, "user_ids")),
            params=_query(params, (("delete", "delete"),)),
        )
        return {"users": [_strip_account_user(u) for u in data.get("users") or []]}

    def _update_user_settings(self, params: dict, credentials: dict) -> dict:
        self._call(
            "PUT",
            f"{self._user_path(params)}/settings",
            credentials,
            json=_required(params, "settings"),
            params=_query(params, (("allow_all_languages", "allow_all_languages"),)),
        )
        return {"updated": True, "user_id": params["user_id"]}

    def _update_user_profile(self, params: dict, credentials: dict) -> dict:
        self._call(
            "PUT",
            f"{self._user_path(params)}/profile",
            credentials,
            json=_required(params, "profile"),
        )
        return {"updated": True, "user_id": params["user_id"]}

    def _get_user_profile_image(self, params: dict, credentials: dict) -> dict:
        out = self._download(
            f"{self._user_path(params)}/profile/image", credentials, "image/gif"
        )
        return {"user_id": params["user_id"], **out}

    def _upload_user_profile_image(self, params: dict, credentials: dict) -> dict:
        self._upload_image(
            "PUT", f"{self._user_path(params)}/profile/image", params, credentials
        )
        return {"uploaded": True, "user_id": params["user_id"]}

    def _delete_user_profile_image(self, params: dict, credentials: dict) -> dict:
        self._call("DELETE", f"{self._user_path(params)}/profile/image", credentials)
        return _deleted(params, "user_id")

    def _custom_settings(self, method: str, params: dict, credentials: dict) -> dict:
        body = None
        if method == "PUT":
            body = {
                "customSettings": [
                    {"name": s.get("name"), "value": s.get("value")}
                    for s in _required(params, "custom_settings")
                ]
            }
        elif method == "DELETE":
            body = _ids_body("customSettings", "name", _required(params, "names"))
        headers = None
        if params.get("settings_key"):
            headers = {"X-DocuSign-User-Settings-Key": str(params["settings_key"])}
        data = self._call(
            method,
            f"{self._user_path(params)}/custom_settings",
            credentials,
            json=body,
            headers=headers,
        )
        return {
            "user_id": params["user_id"],
            "custom_settings": [
                {"name": s.get("name"), "value": s.get("value")}
                for s in data.get("customSettings") or []
            ],
        }

    # -- Group administration -------------------------------------------------

    def _groups(self, method: str, params: dict, credentials: dict) -> dict:
        data = self._call(
            method,
            self._acct(params, "groups"),
            credentials,
            json={"groups": _required(params, "groups")},
        )
        return {"groups": [_strip_group(g) for g in data.get("groups") or []]}

    def _delete_groups(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "DELETE",
            self._acct(params, "groups"),
            credentials,
            json=_ids_body("groups", "groupId", _required(params, "group_ids")),
        )
        return {"deleted": True, "groups": data.get("groups") or []}

    def _group_brands(self, method: str, params: dict, credentials: dict) -> dict:
        body = None
        if method != "GET":
            body = _ids_body("brands", "brandId", _required(params, "brand_ids"))
        data = self._call(
            method,
            self._acct(params, "groups", _id(params, "group_id"), "brands"),
            credentials,
            json=body,
        )
        return {
            "group_id": params["group_id"],
            "brands": [
                {"brand_id": b.get("brandId"), "brand_name": b.get("brandName")}
                for b in data.get("brandOptions") or []
            ],
            "sender_brand_id_default": data.get("senderBrandIdDefault"),
            "recipient_brand_id_default": data.get("recipientBrandIdDefault"),
        }

    def _signing_groups(self, method: str, params: dict, credentials: dict) -> dict:
        data = self._call(
            method,
            self._acct(params, "signing_groups"),
            credentials,
            json={"groups": _required(params, "signing_groups")},
        )
        return {"signing_groups": data.get("groups") or []}

    def _update_signing_group(self, params: dict, credentials: dict) -> dict:
        body = _required_body(
            params,
            (
                ("group_name", "groupName"),
                ("group_email", "groupEmail"),
                ("users", "users"),
            ),
            "signing group",
        )
        data = self._call(
            "PUT",
            self._acct(params, "signing_groups", _id(params, "signing_group_id")),
            credentials,
            json=body,
        )
        return {"signing_group": data}

    def _delete_signing_groups(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "DELETE",
            self._acct(params, "signing_groups"),
            credentials,
            json=_ids_body(
                "groups", "signingGroupId", _required(params, "signing_group_ids")
            ),
        )
        return {"deleted": True, "signing_groups": data.get("groups") or []}

    def _signing_group_members(
        self, method: str, params: dict, credentials: dict
    ) -> dict:
        users = [
            _body(u, (("user_name", "userName"), ("email", "email")))
            for u in _required(params, "users")
        ]
        data = self._call(
            method,
            self._acct(
                params, "signing_groups", _id(params, "signing_group_id"), "users"
            ),
            credentials,
            json={"users": users},
        )
        return {
            "signing_group_id": params["signing_group_id"],
            "users": [
                {"user_name": u.get("userName"), "email": u.get("email")}
                for u in data.get("users") or []
            ],
        }

    # -- Contacts -------------------------------------------------------------

    def _get_contact(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET",
            self._acct(params, "contacts", _id(params, "contact_id")),
            credentials,
            params=_query(params, (("cloud_provider", "cloud_provider"),)),
        )
        return {"contacts": data.get("contacts") or []}

    def _contacts(self, method: str, params: dict, credentials: dict) -> dict:
        data = self._call(
            method,
            self._acct(params, "contacts"),
            credentials,
            json={"contactList": _required(params, "contacts")},
        )
        return {"contacts": data.get("contacts") or []}

    def _delete_contacts(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "DELETE",
            self._acct(params, "contacts"),
            credentials,
            json=_ids_body(
                "contactList", "contactId", _required(params, "contact_ids")
            ),
        )
        return {"deleted": True, "contacts": data.get("contacts") or []}

    def _delete_contact(self, params: dict, credentials: dict) -> dict:
        self._call(
            "DELETE",
            self._acct(params, "contacts", _id(params, "contact_id")),
            credentials,
        )
        return _deleted(params, "contact_id")

    # -- Signatures and stamps -----------------------------------------------

    def _signatures_path(self, params: dict, owner: str) -> str:
        if owner == "user":
            return f"{self._user_path(params)}/signatures"
        return self._acct(params, "signatures")

    def _signature_path(self, params: dict, owner: str) -> str:
        return f"{self._signatures_path(params, owner)}/{_id(params, 'signature_id')}"

    def _list_signatures(self, owner: str, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (
                ("stamp_type", "stamp_type"),
                ("stamp_format", "stamp_format"),
                ("stamp_name", "stamp_name"),
            ),
        )
        data = self._call(
            "GET", self._signatures_path(params, owner), credentials, params=query
        )
        key = "userSignatures" if owner == "user" else "accountSignatures"
        return {"signatures": data.get(key) or []}

    def _get_signature(self, owner: str, params: dict, credentials: dict) -> dict:
        data = self._call("GET", self._signature_path(params, owner), credentials)
        return {"signature": data}

    def _signatures(
        self, method: str, owner: str, params: dict, credentials: dict
    ) -> dict:
        key = "userSignatures" if owner == "user" else "accountSignatures"
        query = _query(params, (("decode_only", "decode_only"),))
        data = self._call(
            method,
            self._signatures_path(params, owner),
            credentials,
            json={key: _required(params, "signatures")},
            params=query,
        )
        return {"signatures": data.get(key) or []}

    def _update_signature(self, owner: str, params: dict, credentials: dict) -> dict:
        body = _required_body(
            params,
            (
                ("signature_name", "signatureName"),
                ("signature_initials", "signatureInitials"),
                ("signature_font", "signatureFont"),
                ("signature_type", "signatureType"),
                ("stamp_format", "stampFormat"),
                ("phonetic_name", "phoneticName"),
            ),
            "signature",
        )
        data = self._call(
            "PUT",
            self._signature_path(params, owner),
            credentials,
            json=body,
            params=_query(
                params, (("close_existing_signature", "close_existing_signature"),)
            ),
        )
        return {"signature": data}

    def _delete_signature(self, owner: str, params: dict, credentials: dict) -> dict:
        self._call("DELETE", self._signature_path(params, owner), credentials)
        return _deleted(params, "signature_id")

    def _signature_image(
        self, method: str, owner: str, params: dict, credentials: dict
    ) -> dict:
        path = f"{self._signature_path(params, owner)}/{_id(params, 'image_type')}"
        if method == "GET":
            query = _query(params, (("include_chrome", "include_chrome"),))
            out = self._download(path, credentials, "image/gif", query)
            return {"signature_id": params["signature_id"], **out}
        if method == "PUT":
            query = _query(params, (("transparent_png", "transparent_png"),))
            data = self._upload_image("PUT", path, params, credentials, query)
            return {"uploaded": True, "signature": data}
        data = self._call("DELETE", path, credentials)
        return {"deleted": True, "signature": data}

    # -- Shared access authorizations ----------------------------------------

    def _list_authorizations(
        self, as_agent: bool, params: dict, credentials: dict
    ) -> dict:
        query = _query(
            params,
            (
                ("active_only", "active_only"),
                ("email_substring", "email_substring"),
                ("user_name_substring", "user_name_substring"),
                ("include_closed_users", "include_closed_users"),
                ("permissions", "permissions"),
                ("start_position", "start_position"),
            ),
        )
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        path = f"{self._user_path(params)}/authorizations"
        if as_agent:
            path = f"{path}/agent"
        data = self._call("GET", path, credentials, params=query)
        return {
            "authorizations": data.get("authorizations") or [],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    def _authorization_path(self, params: dict) -> str:
        auth_id = _id(params, "authorization_id")
        return f"{self._user_path(params)}/authorization/{auth_id}"

    def _get_user_authorization(self, params: dict, credentials: dict) -> dict:
        data = self._call("GET", self._authorization_path(params), credentials)
        return {"authorization": data}

    def _create_user_authorization(self, params: dict, credentials: dict) -> dict:
        body = {
            "agentUser": {"userId": str(_required(params, "agent_user_id"))},
            "permission": _required(params, "permission"),
            **_body(params, (("start_date", "startDate"), ("end_date", "endDate"))),
        }
        data = self._call(
            "POST", f"{self._user_path(params)}/authorization", credentials, json=body
        )
        return {"authorization": data}

    def _create_user_authorizations(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "POST",
            f"{self._user_path(params)}/authorizations",
            credentials,
            json={"authorizations": _required(params, "authorizations")},
        )
        return {"results": data.get("results") or []}

    def _update_user_authorization(self, params: dict, credentials: dict) -> dict:
        body = _required_body(
            params, (("start_date", "startDate"), ("end_date", "endDate")), "date"
        )
        data = self._call(
            "PUT", self._authorization_path(params), credentials, json=body
        )
        return {"authorization": data}

    def _delete_user_authorization(self, params: dict, credentials: dict) -> dict:
        self._call("DELETE", self._authorization_path(params), credentials)
        return _deleted(params, "user_id", "authorization_id")

    def _delete_user_authorizations(self, params: dict, credentials: dict) -> dict:
        ids = [str(i) for i in _required(params, "authorization_ids")]
        data = self._call(
            "DELETE",
            f"{self._user_path(params)}/authorizations",
            credentials,
            json={"authorizations": ids},
        )
        return {"deleted": True, "results": data.get("results") or []}

    # -- Cloud storage --------------------------------------------------------

    def _cloud_path(self, params: dict, with_service: bool = False) -> str:
        path = f"{self._user_path(params)}/cloud_storage"
        if with_service:
            path = f"{path}/{_id(params, 'service_id')}"
        return path

    def _list_cloud_storage_providers(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET",
            self._cloud_path(params),
            credentials,
            params=_query(params, (("redirect_url", "redirectUrl"),)),
        )
        return {"storage_providers": data.get("storageProviders") or []}

    def _get_cloud_storage_provider(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET",
            self._cloud_path(params, True),
            credentials,
            params=_query(params, (("redirect_url", "redirectUrl"),)),
        )
        return {"storage_providers": data.get("storageProviders") or []}

    def _connect_cloud_storage_providers(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "POST",
            self._cloud_path(params),
            credentials,
            json={"storageProviders": _required(params, "storage_providers")},
        )
        return {"storage_providers": data.get("storageProviders") or []}

    def _disconnect_cloud_storage_providers(
        self, params: dict, credentials: dict
    ) -> dict:
        data = self._call(
            "DELETE",
            self._cloud_path(params),
            credentials,
            json=_ids_body(
                "storageProviders", "serviceId", _required(params, "service_ids")
            ),
        )
        return {
            "deleted": True,
            "storage_providers": data.get("storageProviders") or [],
        }

    def _disconnect_cloud_storage_provider(
        self, params: dict, credentials: dict
    ) -> dict:
        self._call("DELETE", self._cloud_path(params, True), credentials)
        return _deleted(params, "user_id", "service_id")

    def _cloud_folder(self, one: bool, params: dict, credentials: dict) -> dict:
        path = f"{self._cloud_path(params, True)}/folders"
        mapping = [
            ("cloud_storage_folder_path", "cloud_storage_folder_path"),
            ("search_text", "search_text"),
            ("order", "order"),
            ("order_by", "order_by"),
            ("start_position", "start_position"),
        ]
        if one:
            path = f"{path}/{_id(params, 'folder_id')}"
            mapping += [
                ("cloud_storage_folderid_plain", "cloud_storage_folderid_plain"),
                ("sky_drive_skip_token", "sky_drive_skip_token"),
            ]
        query = _query(params, mapping)
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        data = self._call("GET", path, credentials, params=query)
        return {
            "id": data.get("id"),
            "name": data.get("name"),
            "items": data.get("items") or [],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
            "sky_drive_skip_token": data.get("skyDriveSkipToken"),
        }

    # -- Brands ---------------------------------------------------------------

    def _brand_path(self, params: dict) -> str:
        return self._acct(params, "brands", _id(params, "brand_id"))

    def _create_brand(self, params: dict, credentials: dict) -> dict:
        body = _brand_body(params)
        body["brandName"] = _required(params, "brand_name")
        data = self._call("POST", self._acct(params, "brands"), credentials, json=body)
        return _shape_brands(data)

    def _update_brand(self, params: dict, credentials: dict) -> dict:
        body = _brand_body(params)
        if not body:
            raise ExecutionError(BAD_REQUEST, "no brand fields supplied")
        data = self._call(
            "PUT",
            self._brand_path(params),
            credentials,
            json=body,
            params=_query(params, (("replace_brand", "replace_brand"),)),
        )
        return {"brand": data}

    def _delete_brand(self, params: dict, credentials: dict) -> dict:
        self._call("DELETE", self._brand_path(params), credentials)
        return _deleted(params, "brand_id")

    def _delete_brands(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "DELETE",
            self._acct(params, "brands"),
            credentials,
            json=_ids_body("brands", "brandId", _required(params, "brand_ids")),
        )
        return {"deleted": True, **_shape_brands(data)}

    def _download_brand_file(self, params: dict, credentials: dict) -> dict:
        out = self._download(
            f"{self._brand_path(params)}/file", credentials, "application/xml"
        )
        return {"brand_id": params["brand_id"], **out}

    def _brand_logo(self, method: str, params: dict, credentials: dict) -> dict:
        path = f"{self._brand_path(params)}/logos/{_id(params, 'logo_type')}"
        if method == "GET":
            return {
                "brand_id": params["brand_id"],
                **self._download(path, credentials, "image/png"),
            }
        if method == "PUT":
            self._upload_image("PUT", path, params, credentials)
            return {"uploaded": True, "brand_id": params["brand_id"]}
        self._call("DELETE", path, credentials)
        return _deleted(params, "brand_id", "logo_type")

    def _list_brand_resources(self, params: dict, credentials: dict) -> dict:
        data = self._call("GET", f"{self._brand_path(params)}/resources", credentials)
        return {"resource_content_types": data.get("resourcesContentTypes") or []}

    def _brand_resource_path(self, params: dict) -> str:
        kind = _id(params, "resource_content_type")
        return f"{self._brand_path(params)}/resources/{kind}"

    def _get_brand_resource(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params, (("langcode", "langcode"), ("return_master", "return_master"))
        )
        out = self._download(
            self._brand_resource_path(params), credentials, "application/xml", query
        )
        return {"brand_id": params["brand_id"], **out}

    def _update_brand_resource(self, params: dict, credentials: dict) -> dict:
        raw = _decode_base64(params, "file_base64")
        name = params.get("file_name") or "resource.xml"
        data = self._call(
            "PUT",
            self._brand_resource_path(params),
            credentials,
            files={"file": (name, raw, "text/xml")},
        )
        return {"brand_resource": data}

    # -- Account definitions --------------------------------------------------

    def _account_custom_field(
        self, method: str, params: dict, credentials: dict
    ) -> dict:
        path = self._acct(params, "custom_fields")
        if method != "POST":
            path = f"{path}/{_id(params, 'custom_field_id')}"
        body = None
        if method != "DELETE":
            body = _body(
                params,
                (("name", "name"), ("value", "value"), ("list_items", "listItems")),
            )
            for flag in ("required", "show"):
                if params.get(flag) is not None:
                    body[flag] = _flag(params[flag])
            if method == "POST":
                body["name"] = _required(params, "name")
            elif not body:
                raise ExecutionError(BAD_REQUEST, "no custom field values supplied")
        query = _query(params, (("apply_to_templates", "apply_to_templates"),))
        data = self._call(method, path, credentials, json=body, params=query)
        if method == "DELETE":
            return _deleted(params, "custom_field_id")
        return {
            "text_custom_fields": data.get("textCustomFields") or [],
            "list_custom_fields": data.get("listCustomFields") or [],
        }

    def _custom_tab(self, method: str, params: dict, credentials: dict) -> dict:
        path = self._acct(params, "tab_definitions")
        if method != "POST":
            path = f"{path}/{_id(params, 'custom_tab_id')}"
        body = _required(params, "custom_tab") if method != "DELETE" else None
        data = self._call(method, path, credentials, json=body)
        if method == "DELETE":
            return _deleted(params, "custom_tab_id")
        return {"custom_tab": data}

    def _permission_profile(self, method: str, params: dict, credentials: dict) -> dict:
        path = self._acct(params, "permission_profiles")
        if method != "POST":
            path = f"{path}/{_id(params, 'permission_profile_id')}"
        body = None
        query = _query(params, (("include", "include"),))
        if method == "POST":
            body = {
                "permissionProfileName": _required(params, "permission_profile_name"),
                "settings": params.get("settings") or {},
            }
        elif method == "PUT":
            body = _required_body(
                params,
                (
                    ("permission_profile_name", "permissionProfileName"),
                    ("settings", "settings"),
                ),
                "permission profile",
            )
        elif method == "DELETE":
            query = _query(params, (("move_users_to", "move_users_to"),))
        data = self._call(method, path, credentials, json=body, params=query)
        if method == "DELETE":
            return _deleted(params, "permission_profile_id")
        return {"permission_profile": data}

    def _powerform(self, method: str, params: dict, credentials: dict) -> dict:
        path = self._acct(params, "powerforms")
        if method != "POST":
            path = f"{path}/{_id(params, 'powerform_id')}"
        body = None
        if method == "POST":
            body = _powerform_body(params)
            body["templateId"] = str(_required(params, "template_id"))
        elif method == "PUT":
            body = _powerform_body(params)
            if not body:
                raise ExecutionError(BAD_REQUEST, "no PowerForm fields supplied")
        data = self._call(method, path, credentials, json=body)
        if method == "DELETE":
            return _deleted(params, "powerform_id")
        return {"powerform": data}

    def _delete_powerforms(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "DELETE",
            self._acct(params, "powerforms"),
            credentials,
            json=_ids_body(
                "powerForms", "powerFormId", _required(params, "powerform_ids")
            ),
        )
        return {"deleted": True, "powerforms": data.get("powerForms") or []}

    def _list_powerform_senders(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET",
            self._acct(params, "powerforms", "senders"),
            credentials,
            params=_query(params, (("start_position", "start_position"),)),
        )
        return {
            "senders": [_strip_user(s) for s in data.get("powerFormSenders") or []],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    # -- Account settings -----------------------------------------------------

    def _update_account_settings(self, params: dict, credentials: dict) -> dict:
        self._call(
            "PUT",
            self._acct(params, "settings"),
            credentials,
            json=_required(params, "settings"),
        )
        return {"updated": True}

    def _update_notification_defaults(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "PUT",
            self._acct(params, "settings", "notification_defaults"),
            credentials,
            json=_required(params, "notification_defaults"),
        )
        return {"notification_defaults": data}

    def _settings_object(
        self, method: str, segment: str, key: str, params: dict, credentials: dict
    ) -> dict:
        body = _required(params, key) if method == "PUT" else None
        data = self._call(
            method, self._acct(params, "settings", segment), credentials, json=body
        )
        return {key: data}

    def _watermark(
        self, method: str, preview: bool, params: dict, credentials: dict
    ) -> dict:
        path = self._acct(params, "watermark")
        if preview:
            path = f"{path}/preview"
        body = None
        if method == "PUT":
            body = _required_body(params, _WATERMARK_FIELDS, "watermark")
            body = {k: str(v) for k, v in body.items()}
            if params.get("enabled") is not None:
                body["enabled"] = _flag(params["enabled"])
        data = self._call(method, path, credentials, json=body)
        return {"watermark": data}

    def _get_consumer_disclosure(self, params: dict, credentials: dict) -> dict:
        path = self._acct(params, "consumer_disclosure")
        if params.get("lang_code"):
            path = f"{path}/{_seg(params['lang_code'])}"
        data = self._call("GET", path, credentials)
        return {"consumer_disclosure": data}

    def _update_consumer_disclosure(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "PUT",
            self._acct(params, "consumer_disclosure", _id(params, "lang_code")),
            credentials,
            json=_required(params, "disclosure"),
            params=_query(params, (("include_metadata", "include_metadata"),)),
        )
        return {"consumer_disclosure": data}

    def _bcc_path(self, params: dict) -> str:
        return self._acct(params, "settings", "bcc_email_archives")

    def _list_bcc_email_archives(self, params: dict, credentials: dict) -> dict:
        query = _query(params, (("start_position", "start_position"),))
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        data = self._call("GET", self._bcc_path(params), credentials, params=query)
        return {
            "bcc_email_archives": data.get("bccEmailArchives") or [],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    def _list_bcc_email_archive_history(self, params: dict, credentials: dict) -> dict:
        archive_id = _id(params, "bcc_email_archive_id")
        query = _query(params, (("start_position", "start_position"),))
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        data = self._call(
            "GET", f"{self._bcc_path(params)}/{archive_id}", credentials, params=query
        )
        return {
            "history": data.get("bccEmailArchiveHistory") or [],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    def _create_bcc_email_archive(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "POST",
            self._bcc_path(params),
            credentials,
            json={"email": _required(params, "email")},
        )
        return {"bcc_email_archive": data}

    def _delete_bcc_email_archive(self, params: dict, credentials: dict) -> dict:
        archive_id = _id(params, "bcc_email_archive_id")
        self._call("DELETE", f"{self._bcc_path(params)}/{archive_id}", credentials)
        return _deleted(params, "bcc_email_archive_id")

    def _enote(self, method: str, params: dict, credentials: dict) -> dict:
        body = None
        if method == "PUT":
            body = _required_body(
                params,
                (
                    ("organization", "organization"),
                    ("user_name", "userName"),
                    ("password", "password"),
                    ("api_key", "apiKey"),
                    ("connect_configured", "connectConfigured"),
                    ("enote_configured", "eNoteConfigured"),
                ),
                "eNote",
            )
            body = {k: _flag(v) if isinstance(v, bool) else v for k, v in body.items()}
        data = self._call(
            method,
            self._acct(params, "settings", "enote_configuration"),
            credentials,
            json=body,
        )
        if method == "DELETE":
            return {"deleted": True}
        # apiKey and password are the eOriginal integration credentials.
        return {"enote_configuration": scrub.drop(data, ("apiKey", "password"))}

    def _purge_configuration(
        self, method: str, params: dict, credentials: dict
    ) -> dict:
        body = None
        if method == "PUT":
            body = {}
            for src, dst in (
                ("purge_envelopes", "purgeEnvelopes"),
                ("redact_pii", "redactPII"),
                (
                    "remove_tabs_and_envelope_attachments",
                    "removeTabsAndEnvelopeAttachments",
                ),
            ):
                if params.get(src) is not None:
                    body[dst] = _flag(params[src])
            if params.get("retention_days") is not None:
                body["retentionDays"] = str(params["retention_days"])
            if not body:
                raise ExecutionError(BAD_REQUEST, "no purge settings supplied")
        data = self._call(
            method,
            self._acct(params, "settings", "envelope_purge_configuration"),
            credentials,
            json=body,
        )
        return {"envelope_purge_configuration": data}

    def _get_shared_access(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (
                ("item_type", "item_type"),
                ("shared", "shared"),
                ("user_ids", "user_ids"),
                ("folder_ids", "folder_ids"),
                ("search_text", "search_text"),
                (
                    "envelopes_not_shared_user_status",
                    "envelopes_not_shared_user_status",
                ),
                ("start_position", "start_position"),
            ),
        )
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        data = self._call(
            "GET", self._acct(params, "shared_access"), credentials, params=query
        )
        return {
            "shared_access": data.get("sharedAccess") or [],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    def _update_shared_access(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (
                ("item_type", "item_type"),
                ("user_ids", "user_ids"),
                ("preserve_existing_shared_access", "preserve_existing_shared_access"),
            ),
        )
        data = self._call(
            "PUT",
            self._acct(params, "shared_access"),
            credentials,
            json={"sharedAccess": _required(params, "shared_access")},
            params=query,
        )
        return {"shared_access": data.get("sharedAccess") or []}

    def _account_list(
        self, segment: str, src: str, key: str, params: dict, credentials: dict
    ) -> dict:
        data = self._call("GET", self._acct(params, segment), credentials)
        return {key: data.get(src) or []}

    def _list_identity_verifications(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET",
            self._acct(params, "identity_verification"),
            credentials,
            params=_query(
                params,
                (
                    (
                        "identity_verification_workflow_status",
                        "identity_verification_workflow_status",
                    ),
                ),
            ),
        )
        return {"identity_verifications": data.get("identityVerification") or []}

    def _delete_captive_recipients(self, params: dict, credentials: dict) -> dict:
        recipients = [
            _body(
                r,
                (
                    ("email", "email"),
                    ("user_name", "userName"),
                    ("client_user_id", "clientUserId"),
                ),
            )
            for r in _required(params, "captive_recipients")
        ]
        data = self._call(
            "DELETE",
            self._acct(params, "captive_recipients", _id(params, "recipient_part")),
            credentials,
            json={"captiveRecipients": recipients},
        )
        return {
            "deleted": True,
            "captive_recipients": data.get("captiveRecipients") or [],
        }

    # -- Connect (webhooks) ---------------------------------------------------

    def _connect_path(self, params: dict, *parts: str) -> str:
        return self._acct(params, "connect", *parts)

    def _list_connect_configurations(self, params: dict, credentials: dict) -> dict:
        data = self._call("GET", self._connect_path(params), credentials)
        return _shape_connect_configs(data)

    def _get_connect_configuration(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET", self._connect_path(params, _id(params, "connect_id")), credentials
        )
        return _shape_connect_configs(data)

    def _write_connect_configuration(
        self, method: str, params: dict, credentials: dict
    ) -> dict:
        body = dict(_required(params, "configuration"))
        if method == "PUT":
            body["connectId"] = str(_required(params, "connect_id"))
        data = self._call(method, self._connect_path(params), credentials, json=body)
        return {"configuration": _scrub_connect_config(data)}

    def _delete_connect_configuration(self, params: dict, credentials: dict) -> dict:
        self._call(
            "DELETE", self._connect_path(params, _id(params, "connect_id")), credentials
        )
        return _deleted(params, "connect_id")

    def _connect_users(self, all_users: bool, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (
                ("email_substring", "email_substring"),
                ("user_name_substring", "user_name_substring"),
                ("status", "status"),
                ("list_included_users", "list_included_users"),
                ("domain_users_only", "domain_users_only"),
                ("start_position", "start_position"),
            ),
        )
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        parts = ("all", "users") if all_users else ("users",)
        data = self._call(
            "GET",
            self._connect_path(params, _id(params, "connect_id"), *parts),
            credentials,
            params=query,
        )
        return {
            "users": [_scrub_user(u) for u in data.get("users") or []],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    def _connect_oauth(self, method: str, params: dict, credentials: dict) -> dict:
        body = None
        if method in ("POST", "PUT"):
            body = _required_body(
                params,
                (
                    ("authorization_server_url", "authorizationServerUrl"),
                    ("client_id", "clientId"),
                    ("client_secret", "clientSecret"),
                    ("scope", "scope"),
                    ("custom_parameters", "customParameters"),
                ),
                "OAuth",
            )
        data = self._call(
            method, self._connect_path(params, "oauth"), credentials, json=body
        )
        if method == "DELETE":
            return {"deleted": True}
        # clientSecret is the listener's OAuth client secret.
        return {"oauth_config": scrub.drop(data, ("clientSecret",))}

    def _connect_secrets(self, method: str, params: dict, credentials: dict) -> dict:
        data = self._call(method, self._connect_path(params, "secret"), credentials)
        # HMAC key material signs Connect payloads; only key metadata is returned.
        return {"secrets": _drop_deep(data, _HMAC_SECRET_FIELDS)}

    def _delete_connect_secret(self, params: dict, credentials: dict) -> dict:
        self._call(
            "DELETE",
            self._connect_path(params, "secret", _id(params, "key_id")),
            credentials,
        )
        return _deleted(params, "key_id")

    def _connect_log_list(self, kind: str, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET",
            self._connect_path(params, kind),
            credentials,
            params=_query(params, (("from_date", "from_date"), ("to_date", "to_date"))),
        )
        return {
            kind: [_redact_connect_log(entry) for entry in data.get(kind) or []],
            "total_records": data.get("totalRecords"),
        }

    def _get_connect_log(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET",
            self._connect_path(params, "logs", _id(params, "log_id")),
            credentials,
            params=_query(params, (("additional_info", "additional_info"),)),
        )
        return {"log": _redact_connect_log(data)}

    def _delete_connect_log(self, params: dict, credentials: dict) -> dict:
        self._call(
            "DELETE",
            self._connect_path(params, "logs", _id(params, "log_id")),
            credentials,
        )
        return _deleted(params, "log_id")

    def _delete_connect_logs(self, params: dict, credentials: dict) -> dict:
        self._call("DELETE", self._connect_path(params, "logs"), credentials)
        return {"deleted": True}

    def _delete_connect_failure(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "DELETE",
            self._connect_path(params, "failures", _id(params, "failure_id")),
            credentials,
        )
        return {"deleted": True, "failure_id": params["failure_id"], "result": data}

    def _retry_connect_envelope(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "PUT",
            self._connect_path(
                params, "envelopes", _id(params, "envelope_id"), "retry_queue"
            ),
            credentials,
        )
        return {"retry_queue": data.get("retryQueue") or []}

    def _retry_connect_envelopes(self, params: dict, credentials: dict) -> dict:
        body: dict[str, Any] = {
            "envelopeIds": [str(e) for e in _required(params, "envelope_ids")]
        }
        if params.get("synchronous") is not None:
            body["synchronous"] = _flag(params["synchronous"])
        data = self._call(
            "PUT",
            self._connect_path(params, "envelopes", "retry_queue"),
            credentials,
            json=body,
        )
        return {"retry_queue": data.get("retryQueue") or []}

    def _republish_connect_envelopes(self, params: dict, credentials: dict) -> dict:
        body = {
            "envelopes": [str(e) for e in _required(params, "envelope_ids")],
            "config": _required(params, "configuration"),
        }
        data = self._call(
            "POST",
            self._connect_path(params, "envelopes", "publish", "historical"),
            credentials,
            json=body,
        )
        return {"publish_transaction": data}

    # -- Notary (current user) -----------------------------------------------

    def _get_notary(self, params: dict, credentials: dict) -> dict:
        data = self._call(
            "GET",
            "/current_user/notary",
            credentials,
            params=_query(
                params, (("include_jurisdictions", "include_jurisdictions"),)
            ),
        )
        return {
            "notary": data.get("notary"),
            "jurisdictions": data.get("jurisdictions") or [],
        }

    def _write_notary(self, method: str, params: dict, credentials: dict) -> dict:
        body = {
            dst: _flag(params[src])
            for src, dst in (("enabled", "enabled"), ("searchable", "searchable"))
            if params.get(src) is not None
        }
        if not body:
            raise ExecutionError(BAD_REQUEST, "requires enabled or searchable")
        data = self._call(method, "/current_user/notary", credentials, json=body)
        return {"notary": data}

    def _list_notary_journals(self, params: dict, credentials: dict) -> dict:
        query = _query(
            params,
            (("search_text", "search_text"), ("start_position", "start_position")),
        )
        query["count"] = str(_clamp(params.get("count", 25), 1, 100))
        data = self._call(
            "GET", "/current_user/notary/journals", credentials, params=query
        )
        return {
            "journals": data.get("notaryJournals") or [],
            "result_set_size": data.get("resultSetSize"),
            "total_set_size": data.get("totalSetSize"),
        }

    def _list_notary_jurisdictions(self, params: dict, credentials: dict) -> dict:
        data = self._call("GET", "/current_user/notary/jurisdictions", credentials)
        return {"jurisdictions": data.get("notaryJurisdictions") or []}

    def _notary_jurisdiction(
        self, method: str, params: dict, credentials: dict
    ) -> dict:
        path = "/current_user/notary/jurisdictions"
        if method != "POST":
            path = f"{path}/{_id(params, 'jurisdiction_id')}"
        body = None
        if method in ("POST", "PUT"):
            body = _body(
                params,
                (
                    ("commission_id", "commissionId"),
                    ("commission_expiration", "commissionExpiration"),
                    ("county", "county"),
                    ("registered_name", "registeredName"),
                    ("seal_type", "sealType"),
                ),
            )
            body["jurisdiction"] = {
                "jurisdictionId": str(_required(params, "jurisdiction_id"))
            }
        data = self._call(method, path, credentials, json=body)
        if method == "DELETE":
            return _deleted(params, "jurisdiction_id")
        return {"jurisdiction": data}

    def _get_current_user_password_rules(self, params: dict, credentials: dict) -> dict:
        data = self._call("GET", "/current_user/password_rules", credentials)
        return {"password_rules": data}

    # -- Diagnostics and service information ---------------------------------

    def _list_request_logs(self, params: dict, credentials: dict) -> dict:
        data = self._call("GET", "/diagnostics/request_logs", credentials)
        return {"request_logs": data.get("apiRequestLogs") or []}

    def _get_request_log(self, params: dict, credentials: dict) -> dict:
        log_id = _id(params, "request_log_id")
        http, h = self._http(credentials)
        resp = http.get(
            f"/diagnostics/request_logs/{log_id}", headers={**h, "Accept": "text/plain"}
        )
        return {
            "request_log_id": params["request_log_id"],
            # The raw log echoes auth headers and secret fields of logged bodies.
            "text": _redact_log(resp.text),
        }

    def _delete_request_logs(self, params: dict, credentials: dict) -> dict:
        self._call("DELETE", "/diagnostics/request_logs", credentials)
        return {"deleted": True}

    def _request_log_settings(
        self, method: str, params: dict, credentials: dict
    ) -> dict:
        body = None
        if method == "PUT":
            body = {}
            if params.get("api_request_logging") is not None:
                body["apiRequestLogging"] = _flag(params["api_request_logging"])
            if params.get("api_request_log_max_entries") is not None:
                body["apiRequestLogMaxEntries"] = str(
                    params["api_request_log_max_entries"]
                )
            if not body:
                raise ExecutionError(BAD_REQUEST, "no logging settings supplied")
        data = self._call(method, "/diagnostics/settings", credentials, json=body)
        return {"settings": data}

    def _get_service_information(self, params: dict, credentials: dict) -> dict:
        http, h = self._http(credentials, "/restapi")
        resp = http.get("/service_information", headers=h)
        return {"service_information": resp.json() if resp.content else {}}

    def _list_api_resources(self, params: dict, credentials: dict) -> dict:
        data = self._call("GET", "", credentials)
        return {"resources": data.get("resources") or []}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _seg(value: Any) -> str:
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _strip_envelope(e: dict) -> dict:
    return {
        "envelope_id": e.get("envelopeId"),
        "status": e.get("status"),
        "email_subject": e.get("emailSubject"),
        "email_blurb": e.get("emailBlurb"),
        "sender": _strip_user(e.get("sender")),
        "created_date_time": e.get("createdDateTime"),
        "sent_date_time": e.get("sentDateTime"),
        "completed_date_time": e.get("completedDateTime"),
        "status_changed_date_time": e.get("statusChangedDateTime"),
        "voided_reason": e.get("voidedReason"),
        "template_id": e.get("templateId"),
        "uri": e.get("uri"),
    }


def _strip_recipient(r: dict) -> Optional[dict]:
    if not r:
        return None
    return {
        "recipient_id": r.get("recipientId"),
        "name": r.get("name"),
        "email": r.get("email"),
        "status": r.get("status"),
        "routing_order": r.get("routingOrder"),
        "delivered_date_time": r.get("deliveredDateTime"),
        "signed_date_time": r.get("signedDateTime"),
        "role_name": r.get("roleName"),
    }


def _strip_template(t: dict, include_documents: bool = False) -> dict:
    out = {
        "template_id": t.get("templateId"),
        "name": t.get("name"),
        "description": t.get("description"),
        "shared": t.get("shared"),
        "owner": _strip_user(t.get("owner")),
        "created": t.get("created"),
        "last_modified": t.get("lastModified"),
        "uri": t.get("uri"),
    }
    if include_documents:
        out["documents"] = [
            {
                "document_id": d.get("documentId"),
                "name": d.get("name"),
                "order": d.get("order"),
            }
            for d in t.get("documents") or []
        ]
    return out


def _strip_user(u: Optional[dict]) -> Optional[dict]:
    if not u:
        return None
    return {
        "user_id": u.get("userId"),
        "user_name": u.get("userName"),
        "email": u.get("email"),
    }


_RECIPIENT_TYPES = (
    ("signers", "signers"),
    ("carbon_copies", "carbonCopies"),
    ("certified_deliveries", "certifiedDeliveries"),
    ("agents", "agents"),
    ("editors", "editors"),
    ("intermediaries", "intermediaries"),
    ("in_person_signers", "inPersonSigners"),
    ("witnesses", "witnesses"),
)

_USER_SECRET_FIELDS = ("password", "activationAccessCode", "forgottenPasswordInfo")


def _body(params: dict, mapping, stringify: bool = False) -> dict:
    out: dict[str, Any] = {}
    for src, dst in mapping:
        value = params.get(src)
        if value is None or value == "":
            continue
        if stringify and not isinstance(value, str):
            value = str(value)
        out[dst] = value
    return out


def _query(params: dict, mapping) -> dict:
    out: dict[str, str] = {}
    for src, dst in mapping:
        value = params.get(src)
        if value is None or value == "":
            continue
        if isinstance(value, bool):
            out[dst] = "true" if value else "false"
        else:
            out[dst] = str(value)
    return out


def _flag(value: bool) -> str:
    return "true" if value else "false"


def _notification_body(params: dict) -> dict:
    body: dict[str, Any] = {}
    if params.get("use_account_defaults") is not None:
        body["useAccountDefaults"] = _flag(params["use_account_defaults"])
    reminders: dict[str, str] = {}
    if params.get("reminder_enabled") is not None:
        reminders["reminderEnabled"] = _flag(params["reminder_enabled"])
    if params.get("reminder_delay") is not None:
        reminders["reminderDelay"] = str(params["reminder_delay"])
    if params.get("reminder_frequency") is not None:
        reminders["reminderFrequency"] = str(params["reminder_frequency"])
    if reminders:
        body["reminders"] = reminders
    expirations: dict[str, str] = {}
    if params.get("expire_enabled") is not None:
        expirations["expireEnabled"] = _flag(params["expire_enabled"])
    if params.get("expire_after") is not None:
        expirations["expireAfter"] = str(params["expire_after"])
    if params.get("expire_warn") is not None:
        expirations["expireWarn"] = str(params["expire_warn"])
    if expirations:
        body["expirations"] = expirations
    if not body:
        raise ExecutionError(BAD_REQUEST, "no reminder or expiration settings supplied")
    return body


def _recipients_body(params: dict) -> dict:
    body = _body(params, _RECIPIENT_TYPES)
    if not body:
        raise ExecutionError(
            BAD_REQUEST,
            "requires at least one recipient list, such as signers or carbon_copies",
        )
    return body


def _shape_recipients(data: dict) -> dict:
    out: dict[str, Any] = {
        src: [_strip_recipient(r) for r in data.get(dst) or []]
        for src, dst in _RECIPIENT_TYPES
    }
    out["recipient_count"] = data.get("recipientCount")
    return out


def _shape_visibility(data: dict) -> list:
    return [
        {
            "document_id": v.get("documentId"),
            "recipient_id": v.get("recipientId"),
            "visible": v.get("visible"),
            "rights": v.get("rights"),
        }
        for v in data.get("documentVisibility") or []
    ]


def _shape_documents(data: dict) -> list:
    docs = data.get("envelopeDocuments") or data.get("templateDocuments") or []
    return [
        {
            "document_id": d.get("documentId"),
            "name": d.get("name"),
            "type": d.get("type"),
            "order": d.get("order"),
            "pages": d.get("pages"),
            "uri": d.get("uri"),
        }
        for d in docs
    ]


def _shape_favorites(data: dict) -> list:
    return [
        {
            "template_id": f.get("templateId"),
            "favorited_date": f.get("favoritedDate"),
        }
        for f in data.get("favoriteTemplates") or []
    ]


def _template_body(params: dict) -> dict:
    body = _body(
        params,
        (
            ("name", "name"),
            ("description", "description"),
            ("email_subject", "emailSubject"),
            ("email_blurb", "emailBlurb"),
            ("documents", "documents"),
            ("recipients", "recipients"),
            ("folder_id", "folderId"),
        ),
    )
    if params.get("shared") is not None:
        body["shared"] = _flag(params["shared"])
    return body


def _strip_lock(data: dict) -> dict:
    return {
        "lock_token": data.get("lockToken"),
        "lock_type": data.get("lockType"),
        "locked_by_app": data.get("lockedByApp"),
        "locked_by_user": _strip_user(data.get("lockedByUser")),
        "locked_until_date_time": data.get("lockedUntilDateTime"),
        "lock_duration_in_seconds": data.get("lockDurationInSeconds"),
    }


def _strip_attachment(a: dict) -> dict:
    return {
        "attachment_id": a.get("attachmentId"),
        "attachment_type": a.get("attachmentType"),
        "label": a.get("label"),
        "name": a.get("name"),
        "access_control": a.get("accessControl"),
    }


def _strip_group(g: dict) -> dict:
    return {
        "group_id": g.get("groupId"),
        "group_name": g.get("groupName"),
        "group_type": g.get("groupType"),
        "permission_profile_id": g.get("permissionProfileId"),
        "users_count": g.get("usersCount"),
    }


def _strip_account_user(u: dict) -> dict:
    return {
        "user_id": u.get("userId"),
        "user_name": u.get("userName"),
        "email": u.get("email"),
        "user_status": u.get("userStatus"),
        "user_type": u.get("userType"),
        "is_admin": u.get("isAdmin"),
        "permission_profile_name": u.get("permissionProfileName"),
        "created_date_time": u.get("createdDateTime"),
    }


def _scrub_user(data: dict) -> dict:
    # password, activationAccessCode and forgottenPasswordInfo are login secrets.
    return scrub.drop(data, _USER_SECRET_FIELDS)


def _id(params: dict, name: str) -> str:
    return _seg(_required(params, name))


def _decode_base64(params: dict, name: str) -> bytes:
    try:
        return base64.b64decode(_required(params, name), validate=True)
    except (binascii.Error, ValueError) as e:
        raise ExecutionError(BAD_REQUEST, f"{name} is not valid base64") from e


def _required_body(params: dict, mapping, what: str) -> dict:
    body = _body(params, mapping)
    if not body:
        raise ExecutionError(BAD_REQUEST, f"no {what} fields supplied")
    return body


def _deleted(params: dict, *names: str) -> dict:
    return {"deleted": True, **{n: params.get(n) for n in names}}


def _ids_body(key: str, id_key: str, ids) -> dict:
    return {key: [{id_key: str(i)} for i in ids]}


_WORKFLOW_FIELDS = (
    ("workflow_steps", "workflowSteps"),
    ("workflow_status", "workflowStatus"),
    ("current_workflow_step_id", "currentWorkflowStepId"),
    ("scheduled_sending", "scheduledSending"),
    ("resume_date", "resumeDate"),
)

_SCHEDULE_FIELDS = (
    ("rules", "rules"),
    ("resume_date", "resumeDate"),
    ("status", "status"),
    ("bulk_list_id", "bulkListId"),
)

_STEP_FIELDS = (
    ("action", "action"),
    ("trigger_on_item", "triggerOnItem"),
    ("item_id", "itemId"),
    ("status", "status"),
    ("delayed_routing", "delayedRouting"),
    ("recipient_routing", "recipientRouting"),
)

_DELAY_FIELDS = (
    ("rules", "rules"),
    ("resume_date", "resumeDate"),
    ("status", "status"),
)


def _shape_share(s: dict) -> dict:
    agent = s.get("agentUser") or {}
    return {
        "share_id": s.get("shareId"),
        "envelope_id": s.get("envelopeId"),
        "permission": s.get("permission"),
        "subject": s.get("subject"),
        "agent_user_id": agent.get("userId"),
        "agent_name": agent.get("name"),
        "agent_email": agent.get("email"),
        "created_timestamp": s.get("createdTimestamp"),
        "modified_timestamp": s.get("modifiedTimestamp"),
    }


def _transfer_rule_body(params: dict) -> dict:
    body = _body(params, (("event_type", "eventType"),))
    for src, dst in (
        ("enabled", "enabled"),
        ("carbon_copy_original_owner", "carbonCopyOriginalOwner"),
    ):
        if params.get(src) is not None:
            body[dst] = _flag(params[src])
    if params.get("to_user_id"):
        body["toUser"] = {"userId": str(params["to_user_id"])}
    if params.get("to_folder_id"):
        body["toFolder"] = {"folderId": str(params["to_folder_id"])}
    return body


def _shape_transfer_rules(data: dict) -> dict:
    return {
        "envelope_transfer_rules": data.get("envelopeTransferRules") or [],
        "result_set_size": data.get("resultSetSize"),
        "total_set_size": data.get("totalSetSize"),
    }


_USER_FIELDS = (
    ("user_name", "userName"),
    ("first_name", "firstName"),
    ("middle_name", "middleName"),
    ("last_name", "lastName"),
    ("suffix_name", "suffixName"),
    ("title", "title"),
    ("job_title", "jobTitle"),
    ("company", "company"),
    ("email", "email"),
    ("permission_profile_id", "permissionProfileId"),
    ("user_settings", "userSettings"),
)


def _shape_brands(data: dict) -> dict:
    return {
        "brands": [
            {
                "brand_id": b.get("brandId"),
                "brand_name": b.get("brandName"),
                "brand_company": b.get("brandCompany"),
                "is_sending_default": b.get("isSendingDefault"),
                "is_signing_default": b.get("isSigningDefault"),
            }
            for b in data.get("brands") or []
        ],
        "sender_brand_id_default": data.get("senderBrandIdDefault"),
        "recipient_brand_id_default": data.get("recipientBrandIdDefault"),
    }


def _brand_body(params: dict) -> dict:
    body = _body(
        params,
        (
            ("brand_name", "brandName"),
            ("brand_company", "brandCompany"),
            ("brand_languages", "brandLanguages"),
            ("default_brand_language", "defaultBrandLanguage"),
            ("colors", "colors"),
            ("links", "links"),
            ("email_content", "emailContent"),
            ("landing_pages", "landingPages"),
        ),
    )
    for src, dst in (
        ("is_sending_default", "isSendingDefault"),
        ("is_signing_default", "isSigningDefault"),
        ("is_overriding_company_name", "isOverridingCompanyName"),
    ):
        if params.get(src) is not None:
            body[dst] = bool(params[src])
    return body


def _powerform_body(params: dict) -> dict:
    body = _body(
        params,
        (
            ("name", "name"),
            ("email_subject", "emailSubject"),
            ("email_body", "emailBody"),
            ("signing_mode", "signingMode"),
            ("instructions", "instructions"),
            ("sender_name", "senderName"),
            ("sender_user_id", "senderUserId"),
            ("recipients", "recipients"),
            ("limit_use_interval_units", "limitUseIntervalUnits"),
        ),
    )
    for src, dst in (
        ("uses_remaining", "usesRemaining"),
        ("limit_use_interval", "limitUseInterval"),
    ):
        if params.get(src) is not None:
            body[dst] = str(params[src])
    for src, dst in (
        ("is_active", "isActive"),
        ("max_use_enabled", "maxUseEnabled"),
        ("limit_use_interval_enabled", "limitUseIntervalEnabled"),
    ):
        if params.get(src) is not None:
            body[dst] = _flag(params[src])
    return body


_WATERMARK_FIELDS = (
    ("watermark_text", "watermarkText"),
    ("display_angle", "displayAngle"),
    ("font", "font"),
    ("font_color", "fontColor"),
    ("font_size", "fontSize"),
    ("transparency", "transparency"),
    ("enabled", "enabled"),
)


_CONNECT_SECRET_FIELDS = ("password", "salesforceAuthcode")
_BILLING_INSTRUMENT_FIELDS = (
    "creditCardInformation",
    "directDebitProcessorInformation",
    "paymentProcessorInformation",
)
_HMAC_SECRET_FIELDS = ("secret", "secretKey", "hmacSecret", "hmacKey", "key")
_AUTH_HEADER_LINE = re.compile(
    r"(?im)^(\s*(?:(?:proxy-)?authorization|x-docusign-authentication"
    r"|x-docusign-signature-\d+)\s*:\s*).*$"
)
_LOG_SECRET_FIELDS = (
    "password",
    "apiPassword",
    "clientSecret",
    "apiKey",
    "secret",
    "secretKey",
    "hmacSecret",
    "hmacKey",
    "key",
    "salesforceAuthcode",
    "accessToken",
    "access_token",
    "refreshToken",
    "refresh_token",
    "url",
)
_LOG_FIELD_NAMES = "|".join(_LOG_SECRET_FIELDS)
_LOG_JSON_SECRET = re.compile(
    rf'(?i)("(?:{_LOG_FIELD_NAMES})"\s*:\s*)"(?:[^"\\]|\\.)*"'
)
_LOG_XML_SECRET = re.compile(
    rf"(?i)(<(?:\w+:)?({_LOG_FIELD_NAMES})>)[^<]*(</(?:\w+:)?\2>)"
)


def _scrub_connect_config(config: Any) -> Any:
    # password and salesforceAuthcode authenticate DocuSign to the listener.
    cleaned = scrub.drop(config, _CONNECT_SECRET_FIELDS)
    if isinstance(cleaned, dict) and isinstance(
        cleaned.get("oAuthConfiguration"), dict
    ):
        # clientSecret is the listener's OAuth client secret.
        cleaned["oAuthConfiguration"] = scrub.drop(
            cleaned["oAuthConfiguration"], ("clientSecret",)
        )
    return cleaned


def _shape_connect_configs(data: dict) -> dict:
    return {
        "configurations": [
            _scrub_connect_config(c) for c in data.get("configurations") or []
        ],
        "total_records": data.get("totalRecords"),
    }


def _drop_deep(payload: Any, keys) -> Any:
    if isinstance(payload, dict):
        return {k: _drop_deep(v, keys) for k, v in payload.items() if k not in keys}
    if isinstance(payload, list):
        return [_drop_deep(v, keys) for v in payload]
    return payload


def _redact_log(text: str) -> str:
    text = _AUTH_HEADER_LINE.sub(lambda m: f"{m.group(1)}[redacted]", text)
    text = _LOG_JSON_SECRET.sub(lambda m: f'{m.group(1)}"[redacted]"', text)
    return _LOG_XML_SECRET.sub(lambda m: f"{m.group(1)}[redacted]{m.group(3)}", text)


def _redact_connect_log(entry: Any) -> Any:
    if isinstance(entry, dict) and isinstance(entry.get("connectDebugLog"), str):
        # connectDebugLog can echo the listener's Authorization header.
        return {
            **entry,
            "connectDebugLog": _redact_log(entry["connectDebugLog"]),
        }
    return entry
