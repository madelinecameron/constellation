"""Twilio provider adapter for the REST API.

Capability map: see docs/twilio.md for the full table. Core resources live on
``https://api.twilio.com/2010-04-01/Accounts/{sid}``; every other product
(Verify, Messaging, Conversations, TaskRouter, Sync, Studio, and so on) lives
on its own ``*.twilio.com`` host, pinned by a module-level base URL.

Notes:
    - Auth: HTTP Basic with ``account_sid`` / ``auth_token``. The credentials
      dict supplies both. API-key + secret style auth is also supported via
      ``api_key_sid`` / ``api_key_secret``.
    - POST bodies are form-urlencoded (Twilio rejects JSON) except for the
      handful of newer endpoints that take JSON.
    - WhatsApp uses the same Messages endpoint with ``whatsapp:+E164`` formatting.
    - List capabilities return ``next_page_token``; pass it back as
      ``page_token`` to read the next page.
"""

import json
import re
from typing import Any
from urllib.parse import parse_qs, quote, urlsplit

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.twilio.com/2010-04-01"
LOOKUPS_BASE = "https://lookups.twilio.com/v2"
VERIFY_BASE = "https://verify.twilio.com/v2"
MESSAGING_BASE = "https://messaging.twilio.com/v1"
PRICING_V1_BASE = "https://pricing.twilio.com/v1"
PRICING_V2_BASE = "https://pricing.twilio.com/v2"
MONITOR_BASE = "https://monitor.twilio.com/v1"
ACCOUNTS_V1_BASE = "https://accounts.twilio.com/v1"
BULKEXPORTS_V1_BASE = "https://bulkexports.twilio.com/v1"
CONTENT_V1_BASE = "https://content.twilio.com/v1"
CONTENT_V2_BASE = "https://content.twilio.com/v2"
CONVERSATIONS_V1_BASE = "https://conversations.twilio.com/v1"
CONVERSATIONS_V2_BASE = "https://conversations.twilio.com/v2"
EVENTS_V1_BASE = "https://events.twilio.com/v1"
FLEX_V1_BASE = "https://flex-api.twilio.com/v1"
FLEX_V2_BASE = "https://flex-api.twilio.com/v2"
IAM_V1_BASE = "https://iam.twilio.com/v1"
INSIGHTS_V1_BASE = "https://insights.twilio.com/v1"
INSIGHTS_V2_BASE = "https://insights.twilio.com/v2"
INSIGHTS_V3_BASE = "https://insights.twilio.com/v3"
INTELLIGENCE_V2_BASE = "https://intelligence.twilio.com/v2"
INTELLIGENCE_V3_BASE = "https://intelligence.twilio.com/v3"
KNOWLEDGE_V2_BASE = "https://knowledge.twilio.com/v2"
MARKETPLACE_V1_BASE = "https://marketplace.twilio.com/v1"
MEMORY_V1_BASE = "https://memory.twilio.com/v1"
MESSAGING_V2_BASE = "https://messaging.twilio.com/v2"
MESSAGING_V3_BASE = "https://messaging.twilio.com/v3"
MONITOR_V2_BASE = "https://monitor.twilio.com/v2"
NUMBERS_V1_BASE = "https://numbers.twilio.com/v1"
NUMBERS_V2_BASE = "https://numbers.twilio.com/v2"
NUMBERS_V3_BASE = "https://numbers.twilio.com/v3"
PROXY_V1_BASE = "https://proxy.twilio.com/v1"
ROUTES_V2_BASE = "https://routes.twilio.com/v2"
ROUTES_V3_BASE = "https://routes.twilio.com/v3"
SERVERLESS_V1_BASE = "https://serverless.twilio.com/v1"
STUDIO_V2_BASE = "https://studio.twilio.com/v2"
SUPERSIM_V1_BASE = "https://supersim.twilio.com/v1"
SYNC_V1_BASE = "https://sync.twilio.com/v1"
TASKROUTER_V1_BASE = "https://taskrouter.twilio.com/v1"
TRUNKING_V1_BASE = "https://trunking.twilio.com/v1"
TRUSTHUB_V1_BASE = "https://trusthub.twilio.com/v1"
VIDEO_V1_BASE = "https://video.twilio.com/v1"
VOICE_V1_BASE = "https://voice.twilio.com/v1"
VOICE_V2_BASE = "https://voice.twilio.com/v2"
VOICE_V3_BASE = "https://voice.twilio.com/v3"
WIRELESS_V1_BASE = "https://wireless.twilio.com/v1"

_SID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_COUNTRY_RE = re.compile(r"^[A-Za-z]{2}$")

_FORM_HEADERS = {"Content-Type": "application/x-www-form-urlencoded"}

_PHONE_NUMBER_TYPES = {
    "local": "/Local",
    "mobile": "/Mobile",
    "toll_free": "/TollFree",
}

_AVAILABLE_NUMBER_TYPES = {
    "local": "Local",
    "mobile": "Mobile",
    "toll_free": "TollFree",
    "national": "National",
    "shared_cost": "SharedCost",
    "voip": "Voip",
    "machine_to_machine": "MachineToMachine",
}

_AVAILABLE_NUMBER_FILTERS = {
    "area_code": "AreaCode",
    "contains": "Contains",
    "sms_enabled": "SmsEnabled",
    "mms_enabled": "MmsEnabled",
    "voice_enabled": "VoiceEnabled",
    "fax_enabled": "FaxEnabled",
    "exclude_all_address_required": "ExcludeAllAddressRequired",
    "exclude_local_address_required": "ExcludeLocalAddressRequired",
    "exclude_foreign_address_required": "ExcludeForeignAddressRequired",
    "beta": "Beta",
    "near_number": "NearNumber",
    "near_lat_long": "NearLatLong",
    "distance": "Distance",
    "in_postal_code": "InPostalCode",
    "in_region": "InRegion",
    "in_rate_center": "InRateCenter",
    "in_lata": "InLata",
    "in_locality": "InLocality",
}


class TwilioAdapter:
    def __init__(self):
        self._http_factory = lambda base_url, session=None: HTTPClient(
            base_url=base_url, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "twilio.get_account", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "twilio.send_sms": self._send_sms,
            "twilio.send_whatsapp": self._send_whatsapp,
            "twilio.list_messages": self._list_messages,
            "twilio.get_message": self._get_message,
            "twilio.list_phone_numbers": self._list_phone_numbers,
            "twilio.lookup_number": self._lookup_number,
            "twilio.make_call": self._make_call,
            "twilio.list_calls": self._list_calls,
            "twilio.get_call": self._get_call,
            "twilio.list_usage_records": self._list_usage_records,
            "twilio.get_account": self._get_account,
            "twilio.list_accounts": self._list_accounts,
            "twilio.create_subaccount": self._create_subaccount,
            "twilio.update_account": self._update_account,
            "twilio.search_available_phone_numbers": self._search_available_phone_numbers,
            "twilio.update_message": self._update_message,
            "twilio.send_content_message": self._send_content_message,
            "twilio.get_balance": self._get_balance,
            "twilio.list_addresses": self._list_addresses,
            "twilio.get_address": self._get_address,
            "twilio.create_address": self._create_address,
            "twilio.update_address": self._update_address,
            "twilio.delete_address": self._delete_address,
            "twilio.list_address_phone_numbers": self._list_address_phone_numbers,
            "twilio.list_applications": self._list_applications,
            "twilio.get_application": self._get_application,
            "twilio.create_application": self._create_application,
            "twilio.update_application": self._update_application,
            "twilio.delete_application": self._delete_application,
            "twilio.list_authorized_connect_apps": self._list_authorized_connect_apps,
            "twilio.get_authorized_connect_app": self._get_authorized_connect_app,
            "twilio.list_connect_apps": self._list_connect_apps,
            "twilio.get_connect_app": self._get_connect_app,
            "twilio.update_connect_app": self._update_connect_app,
            "twilio.delete_connect_app": self._delete_connect_app,
            "twilio.list_available_number_countries": self._list_available_number_countries,
            "twilio.get_available_number_country": self._get_available_number_country,
            "twilio.get_phone_number": self._get_phone_number,
            "twilio.purchase_phone_number": self._purchase_phone_number,
            "twilio.update_phone_number": self._update_phone_number,
            "twilio.release_phone_number": self._release_phone_number,
            "twilio.list_phone_number_add_ons": self._list_phone_number_add_ons,
            "twilio.get_phone_number_add_on": self._get_phone_number_add_on,
            "twilio.assign_phone_number_add_on": self._assign_phone_number_add_on,
            "twilio.remove_phone_number_add_on": self._remove_phone_number_add_on,
            "twilio.list_phone_number_add_on_extensions": self._list_phone_number_add_on_extensions,
            "twilio.get_phone_number_add_on_extension": self._get_phone_number_add_on_extension,
            "twilio.list_short_codes": self._list_short_codes,
            "twilio.get_short_code": self._get_short_code,
            "twilio.update_short_code": self._update_short_code,
            "twilio.list_outgoing_caller_ids": self._list_outgoing_caller_ids,
            "twilio.get_outgoing_caller_id": self._get_outgoing_caller_id,
            "twilio.update_outgoing_caller_id": self._update_outgoing_caller_id,
            "twilio.delete_outgoing_caller_id": self._delete_outgoing_caller_id,
            "twilio.create_caller_id_validation": self._create_caller_id_validation,
            "twilio.delete_message": self._delete_message,
            "twilio.create_message_feedback": self._create_message_feedback,
            "twilio.list_message_media": self._list_message_media,
            "twilio.get_message_media": self._get_message_media,
            "twilio.delete_message_media": self._delete_message_media,
            "twilio.update_call": self._update_call,
            "twilio.delete_call": self._delete_call,
            "twilio.list_call_events": self._list_call_events,
            "twilio.list_call_notifications": self._list_call_notifications,
            "twilio.get_call_notification": self._get_call_notification,
            "twilio.list_call_recordings": self._list_call_recordings,
            "twilio.start_call_recording": self._start_call_recording,
            "twilio.get_call_recording": self._get_call_recording,
            "twilio.update_call_recording": self._update_call_recording,
            "twilio.delete_call_recording": self._delete_call_recording,
            "twilio.start_call_payment": self._start_call_payment,
            "twilio.update_call_payment": self._update_call_payment,
            "twilio.start_call_transcription": self._start_call_transcription,
            "twilio.stop_call_transcription": self._stop_call_transcription,
            "twilio.start_call_siprec": self._start_call_siprec,
            "twilio.stop_call_siprec": self._stop_call_siprec,
            "twilio.start_call_stream": self._start_call_stream,
            "twilio.stop_call_stream": self._stop_call_stream,
            "twilio.send_call_user_message": self._send_call_user_message,
            "twilio.create_call_message_subscription": self._create_call_message_subscription,
            "twilio.delete_call_message_subscription": self._delete_call_message_subscription,
            "twilio.list_conferences": self._list_conferences,
            "twilio.get_conference": self._get_conference,
            "twilio.update_conference": self._update_conference,
            "twilio.list_conference_recordings": self._list_conference_recordings,
            "twilio.get_conference_recording": self._get_conference_recording,
            "twilio.update_conference_recording": self._update_conference_recording,
            "twilio.delete_conference_recording": self._delete_conference_recording,
            "twilio.list_conference_participants": self._list_conference_participants,
            "twilio.get_conference_participant": self._get_conference_participant,
            "twilio.add_conference_participant": self._add_conference_participant,
            "twilio.update_conference_participant": self._update_conference_participant,
            "twilio.remove_conference_participant": self._remove_conference_participant,
            "twilio.list_queues": self._list_queues,
            "twilio.get_queue": self._get_queue,
            "twilio.create_queue": self._create_queue,
            "twilio.update_queue": self._update_queue,
            "twilio.delete_queue": self._delete_queue,
            "twilio.list_queue_members": self._list_queue_members,
            "twilio.get_queue_member": self._get_queue_member,
            "twilio.dequeue_queue_member": self._dequeue_queue_member,
            "twilio.list_recordings": self._list_recordings,
            "twilio.get_recording": self._get_recording,
            "twilio.delete_recording": self._delete_recording,
            "twilio.list_recording_add_on_results": self._list_recording_add_on_results,
            "twilio.get_recording_add_on_result": self._get_recording_add_on_result,
            "twilio.delete_recording_add_on_result": self._delete_recording_add_on_result,
            "twilio.list_recording_add_on_payloads": self._list_recording_add_on_payloads,
            "twilio.get_recording_add_on_payload": self._get_recording_add_on_payload,
            "twilio.delete_recording_add_on_payload": self._delete_recording_add_on_payload,
            "twilio.get_recording_add_on_payload_data": self._get_recording_add_on_payload_data,
            "twilio.list_recording_transcriptions": self._list_recording_transcriptions,
            "twilio.get_recording_transcription": self._get_recording_transcription,
            "twilio.delete_recording_transcription": self._delete_recording_transcription,
            "twilio.list_transcriptions": self._list_transcriptions,
            "twilio.get_transcription": self._get_transcription,
            "twilio.delete_transcription": self._delete_transcription,
            "twilio.list_notifications": self._list_notifications,
            "twilio.get_notification": self._get_notification,
            "twilio.list_api_keys": self._list_api_keys,
            "twilio.get_api_key": self._get_api_key,
            "twilio.update_api_key": self._update_api_key,
            "twilio.delete_api_key": self._delete_api_key,
            "twilio.list_signing_keys": self._list_signing_keys,
            "twilio.get_signing_key": self._get_signing_key,
            "twilio.update_signing_key": self._update_signing_key,
            "twilio.delete_signing_key": self._delete_signing_key,
            "twilio.list_usage_triggers": self._list_usage_triggers,
            "twilio.get_usage_trigger": self._get_usage_trigger,
            "twilio.create_usage_trigger": self._create_usage_trigger,
            "twilio.update_usage_trigger": self._update_usage_trigger,
            "twilio.delete_usage_trigger": self._delete_usage_trigger,
            "twilio.list_sip_domains": self._list_sip_domains,
            "twilio.get_sip_domain": self._get_sip_domain,
            "twilio.create_sip_domain": self._create_sip_domain,
            "twilio.update_sip_domain": self._update_sip_domain,
            "twilio.delete_sip_domain": self._delete_sip_domain,
            "twilio.list_sip_credential_lists": self._list_sip_credential_lists,
            "twilio.get_sip_credential_list": self._get_sip_credential_list,
            "twilio.create_sip_credential_list": self._create_sip_credential_list,
            "twilio.update_sip_credential_list": self._update_sip_credential_list,
            "twilio.delete_sip_credential_list": self._delete_sip_credential_list,
            "twilio.list_sip_credentials": self._list_sip_credentials,
            "twilio.get_sip_credential": self._get_sip_credential,
            "twilio.create_sip_credential": self._create_sip_credential,
            "twilio.update_sip_credential": self._update_sip_credential,
            "twilio.delete_sip_credential": self._delete_sip_credential,
            "twilio.list_sip_ip_access_control_lists": self._list_sip_ip_access_control_lists,
            "twilio.get_sip_ip_access_control_list": self._get_sip_ip_access_control_list,
            "twilio.create_sip_ip_access_control_list": self._create_sip_ip_access_control_list,
            "twilio.update_sip_ip_access_control_list": self._update_sip_ip_access_control_list,
            "twilio.delete_sip_ip_access_control_list": self._delete_sip_ip_access_control_list,
            "twilio.list_sip_ip_addresses": self._list_sip_ip_addresses,
            "twilio.get_sip_ip_address": self._get_sip_ip_address,
            "twilio.create_sip_ip_address": self._create_sip_ip_address,
            "twilio.update_sip_ip_address": self._update_sip_ip_address,
            "twilio.delete_sip_ip_address": self._delete_sip_ip_address,
            "twilio.list_sip_domain_credential_list_mappings": self._list_sip_domain_credential_list_mappings,
            "twilio.get_sip_domain_credential_list_mapping": self._get_sip_domain_credential_list_mapping,
            "twilio.create_sip_domain_credential_list_mapping": self._create_sip_domain_credential_list_mapping,
            "twilio.delete_sip_domain_credential_list_mapping": self._delete_sip_domain_credential_list_mapping,
            "twilio.list_sip_domain_ip_acl_mappings": self._list_sip_domain_ip_acl_mappings,
            "twilio.get_sip_domain_ip_acl_mapping": self._get_sip_domain_ip_acl_mapping,
            "twilio.create_sip_domain_ip_acl_mapping": self._create_sip_domain_ip_acl_mapping,
            "twilio.delete_sip_domain_ip_acl_mapping": self._delete_sip_domain_ip_acl_mapping,
            "twilio.list_sip_call_auth_credential_list_mappings": self._list_sip_call_auth_credential_list_mappings,
            "twilio.get_sip_call_auth_credential_list_mapping": self._get_sip_call_auth_credential_list_mapping,
            "twilio.create_sip_call_auth_credential_list_mapping": self._create_sip_call_auth_credential_list_mapping,
            "twilio.delete_sip_call_auth_credential_list_mapping": self._delete_sip_call_auth_credential_list_mapping,
            "twilio.list_sip_call_auth_ip_acl_mappings": self._list_sip_call_auth_ip_acl_mappings,
            "twilio.get_sip_call_auth_ip_acl_mapping": self._get_sip_call_auth_ip_acl_mapping,
            "twilio.create_sip_call_auth_ip_acl_mapping": self._create_sip_call_auth_ip_acl_mapping,
            "twilio.delete_sip_call_auth_ip_acl_mapping": self._delete_sip_call_auth_ip_acl_mapping,
            "twilio.list_sip_registration_auth_credential_list_mappings": self._list_sip_registration_auth_credential_list_mappings,
            "twilio.get_sip_registration_auth_credential_list_mapping": self._get_sip_registration_auth_credential_list_mapping,
            "twilio.create_sip_registration_auth_credential_list_mapping": self._create_sip_registration_auth_credential_list_mapping,
            "twilio.delete_sip_registration_auth_credential_list_mapping": self._delete_sip_registration_auth_credential_list_mapping,
            "twilio.list_verify_services": self._list_verify_services,
            "twilio.get_verify_service": self._get_verify_service,
            "twilio.create_verify_service": self._create_verify_service,
            "twilio.update_verify_service": self._update_verify_service,
            "twilio.delete_verify_service": self._delete_verify_service,
            "twilio.start_verification": self._start_verification,
            "twilio.get_verification": self._get_verification,
            "twilio.update_verification": self._update_verification,
            "twilio.check_verification": self._check_verification,
            "twilio.list_verification_attempts": self._list_verification_attempts,
            "twilio.get_verification_attempt": self._get_verification_attempt,
            "twilio.get_verification_attempts_summary": self._get_verification_attempts_summary,
            "twilio.list_verification_templates": self._list_verification_templates,
            "twilio.get_verify_form": self._get_verify_form,
            "twilio.list_verify_messaging_configurations": self._list_verify_messaging_configurations,
            "twilio.get_verify_messaging_configuration": self._get_verify_messaging_configuration,
            "twilio.create_verify_messaging_configuration": self._create_verify_messaging_configuration,
            "twilio.update_verify_messaging_configuration": self._update_verify_messaging_configuration,
            "twilio.delete_verify_messaging_configuration": self._delete_verify_messaging_configuration,
            "twilio.list_verify_rate_limits": self._list_verify_rate_limits,
            "twilio.get_verify_rate_limit": self._get_verify_rate_limit,
            "twilio.create_verify_rate_limit": self._create_verify_rate_limit,
            "twilio.update_verify_rate_limit": self._update_verify_rate_limit,
            "twilio.delete_verify_rate_limit": self._delete_verify_rate_limit,
            "twilio.list_verify_rate_limit_buckets": self._list_verify_rate_limit_buckets,
            "twilio.get_verify_rate_limit_bucket": self._get_verify_rate_limit_bucket,
            "twilio.create_verify_rate_limit_bucket": self._create_verify_rate_limit_bucket,
            "twilio.update_verify_rate_limit_bucket": self._update_verify_rate_limit_bucket,
            "twilio.delete_verify_rate_limit_bucket": self._delete_verify_rate_limit_bucket,
            "twilio.list_verify_entities": self._list_verify_entities,
            "twilio.get_verify_entity": self._get_verify_entity,
            "twilio.create_verify_entity": self._create_verify_entity,
            "twilio.delete_verify_entity": self._delete_verify_entity,
            "twilio.list_verify_factors": self._list_verify_factors,
            "twilio.get_verify_factor": self._get_verify_factor,
            "twilio.create_verify_factor": self._create_verify_factor,
            "twilio.update_verify_factor": self._update_verify_factor,
            "twilio.delete_verify_factor": self._delete_verify_factor,
            "twilio.list_verify_challenges": self._list_verify_challenges,
            "twilio.get_verify_challenge": self._get_verify_challenge,
            "twilio.create_verify_challenge": self._create_verify_challenge,
            "twilio.update_verify_challenge": self._update_verify_challenge,
            "twilio.create_verify_challenge_notification": self._create_verify_challenge_notification,
            "twilio.list_verify_webhooks": self._list_verify_webhooks,
            "twilio.get_verify_webhook": self._get_verify_webhook,
            "twilio.create_verify_webhook": self._create_verify_webhook,
            "twilio.update_verify_webhook": self._update_verify_webhook,
            "twilio.delete_verify_webhook": self._delete_verify_webhook,
            "twilio.add_verify_safelist_number": self._add_verify_safelist_number,
            "twilio.get_verify_safelist_number": self._get_verify_safelist_number,
            "twilio.remove_verify_safelist_number": self._remove_verify_safelist_number,
            "twilio.create_verify_passkey_factor": self._create_verify_passkey_factor,
            "twilio.verify_verify_passkey_factor": self._verify_verify_passkey_factor,
            "twilio.create_verify_passkey_challenge": self._create_verify_passkey_challenge,
            "twilio.approve_verify_passkey_challenge": self._approve_verify_passkey_challenge,
            "twilio.list_messaging_services": self._list_messaging_services,
            "twilio.get_messaging_service": self._get_messaging_service,
            "twilio.create_messaging_service": self._create_messaging_service,
            "twilio.update_messaging_service": self._update_messaging_service,
            "twilio.delete_messaging_service": self._delete_messaging_service,
            "twilio.list_messaging_service_phone_numbers": self._list_messaging_service_phone_numbers,
            "twilio.get_messaging_service_phone_number": self._get_messaging_service_phone_number,
            "twilio.add_messaging_service_phone_number": self._add_messaging_service_phone_number,
            "twilio.remove_messaging_service_phone_number": self._remove_messaging_service_phone_number,
            "twilio.list_messaging_service_short_codes": self._list_messaging_service_short_codes,
            "twilio.get_messaging_service_short_code": self._get_messaging_service_short_code,
            "twilio.add_messaging_service_short_code": self._add_messaging_service_short_code,
            "twilio.remove_messaging_service_short_code": self._remove_messaging_service_short_code,
            "twilio.list_messaging_service_alpha_senders": self._list_messaging_service_alpha_senders,
            "twilio.get_messaging_service_alpha_sender": self._get_messaging_service_alpha_sender,
            "twilio.add_messaging_service_alpha_sender": self._add_messaging_service_alpha_sender,
            "twilio.remove_messaging_service_alpha_sender": self._remove_messaging_service_alpha_sender,
            "twilio.list_messaging_service_destination_alpha_senders": self._list_messaging_service_destination_alpha_senders,
            "twilio.get_messaging_service_destination_alpha_sender": self._get_messaging_service_destination_alpha_sender,
            "twilio.add_messaging_service_destination_alpha_sender": self._add_messaging_service_destination_alpha_sender,
            "twilio.remove_messaging_service_destination_alpha_sender": self._remove_messaging_service_destination_alpha_sender,
            "twilio.list_messaging_service_channel_senders": self._list_messaging_service_channel_senders,
            "twilio.get_messaging_service_channel_sender": self._get_messaging_service_channel_sender,
            "twilio.add_messaging_service_channel_sender": self._add_messaging_service_channel_sender,
            "twilio.remove_messaging_service_channel_sender": self._remove_messaging_service_channel_sender,
            "twilio.list_messaging_usecases": self._list_messaging_usecases,
            "twilio.list_us_a2p_campaigns": self._list_us_a2p_campaigns,
            "twilio.get_us_a2p_campaign": self._get_us_a2p_campaign,
            "twilio.create_us_a2p_campaign": self._create_us_a2p_campaign,
            "twilio.update_us_a2p_campaign": self._update_us_a2p_campaign,
            "twilio.delete_us_a2p_campaign": self._delete_us_a2p_campaign,
            "twilio.list_us_a2p_campaign_usecases": self._list_us_a2p_campaign_usecases,
            "twilio.create_preregistered_us_a2p_campaign": self._create_preregistered_us_a2p_campaign,
            "twilio.list_brand_registrations": self._list_brand_registrations,
            "twilio.get_brand_registration": self._get_brand_registration,
            "twilio.create_brand_registration": self._create_brand_registration,
            "twilio.update_brand_registration": self._update_brand_registration,
            "twilio.create_brand_registration_otp": self._create_brand_registration_otp,
            "twilio.list_brand_vettings": self._list_brand_vettings,
            "twilio.get_brand_vetting": self._get_brand_vetting,
            "twilio.create_brand_vetting": self._create_brand_vetting,
            "twilio.list_tollfree_verifications": self._list_tollfree_verifications,
            "twilio.get_tollfree_verification": self._get_tollfree_verification,
            "twilio.create_tollfree_verification": self._create_tollfree_verification,
            "twilio.update_tollfree_verification": self._update_tollfree_verification,
            "twilio.delete_tollfree_verification": self._delete_tollfree_verification,
            "twilio.get_messaging_deactivations": self._get_messaging_deactivations,
            "twilio.get_link_shortening_domain_config": self._get_link_shortening_domain_config,
            "twilio.update_link_shortening_domain_config": self._update_link_shortening_domain_config,
            "twilio.get_messaging_service_domain_config": self._get_messaging_service_domain_config,
            "twilio.validate_link_shortening_domain_dns": self._validate_link_shortening_domain_dns,
            "twilio.get_link_shortening_domain_cert": self._get_link_shortening_domain_cert,
            "twilio.update_link_shortening_domain_cert": self._update_link_shortening_domain_cert,
            "twilio.delete_link_shortening_domain_cert": self._delete_link_shortening_domain_cert,
            "twilio.request_link_shortening_managed_cert": self._request_link_shortening_managed_cert,
            "twilio.add_link_shortening_messaging_service": self._add_link_shortening_messaging_service,
            "twilio.remove_link_shortening_messaging_service": self._remove_link_shortening_messaging_service,
            "twilio.get_messaging_service_link_shortening_domain": self._get_messaging_service_link_shortening_domain,
            "twilio.bulk_lookup_numbers": self._bulk_lookup_numbers,
            "twilio.get_lookup_rate_limits": self._get_lookup_rate_limits,
            "twilio.get_lookup_field_rate_limit": self._get_lookup_field_rate_limit,
            "twilio.update_lookup_field_rate_limit": self._update_lookup_field_rate_limit,
            "twilio.delete_lookup_field_rate_limit": self._delete_lookup_field_rate_limit,
            "twilio.get_lookup_override": self._get_lookup_override,
            "twilio.create_lookup_override": self._create_lookup_override,
            "twilio.update_lookup_override": self._update_lookup_override,
            "twilio.delete_lookup_override": self._delete_lookup_override,
            "twilio.list_messaging_pricing_countries": self._list_messaging_pricing_countries,
            "twilio.get_messaging_pricing": self._get_messaging_pricing,
            "twilio.list_phone_number_pricing_countries": self._list_phone_number_pricing_countries,
            "twilio.get_phone_number_pricing": self._get_phone_number_pricing,
            "twilio.list_voice_pricing_countries": self._list_voice_pricing_countries,
            "twilio.get_voice_pricing": self._get_voice_pricing,
            "twilio.get_voice_number_pricing": self._get_voice_number_pricing,
            "twilio.list_trunking_pricing_countries": self._list_trunking_pricing_countries,
            "twilio.get_trunking_pricing": self._get_trunking_pricing,
            "twilio.get_trunking_number_pricing": self._get_trunking_number_pricing,
            "twilio.list_alerts": self._list_alerts,
            "twilio.get_alert": self._get_alert,
            "twilio.list_monitor_events": self._list_monitor_events,
            "twilio.get_monitor_event": self._get_monitor_event,
            "twilio.create_accounts_bulk_consents": self._create_accounts_bulk_consents,
            "twilio.create_accounts_bulk_contacts": self._create_accounts_bulk_contacts,
            "twilio.list_accounts_credential_aws": self._list_accounts_credential_aws,
            "twilio.create_accounts_credential_aws": self._create_accounts_credential_aws,
            "twilio.get_accounts_credential_aws": self._get_accounts_credential_aws,
            "twilio.update_accounts_credential_aws": self._update_accounts_credential_aws,
            "twilio.delete_accounts_credential_aws": self._delete_accounts_credential_aws,
            "twilio.list_accounts_credential_public_keys": self._list_accounts_credential_public_keys,
            "twilio.create_accounts_credential_public_key": self._create_accounts_credential_public_key,
            "twilio.get_accounts_credential_public_key": self._get_accounts_credential_public_key,
            "twilio.update_accounts_credential_public_key": self._update_accounts_credential_public_key,
            "twilio.delete_accounts_credential_public_key": self._delete_accounts_credential_public_key,
            "twilio.get_accounts_messaging_geopermissions": self._get_accounts_messaging_geopermissions,
            "twilio.update_accounts_messaging_geopermissions": self._update_accounts_messaging_geopermissions,
            "twilio.get_accounts_safelist": self._get_accounts_safelist,
            "twilio.create_accounts_safelist": self._create_accounts_safelist,
            "twilio.delete_accounts_safelist": self._delete_accounts_safelist,
            "twilio.get_bulk_export_day": self._get_bulk_export_day,
            "twilio.list_bulk_export_days": self._list_bulk_export_days,
            "twilio.get_bulk_export": self._get_bulk_export,
            "twilio.get_bulk_export_configuration": self._get_bulk_export_configuration,
            "twilio.update_bulk_export_configuration": self._update_bulk_export_configuration,
            "twilio.list_bulk_export_custom_jobs": self._list_bulk_export_custom_jobs,
            "twilio.create_bulk_export_custom_job": self._create_bulk_export_custom_job,
            "twilio.get_bulk_export_job": self._get_bulk_export_job,
            "twilio.delete_bulk_export_job": self._delete_bulk_export_job,
            "twilio.create_content_approval_request": self._create_content_approval_request,
            "twilio.get_content_approvals": self._get_content_approvals,
            "twilio.get_content": self._get_content,
            "twilio.update_content": self._update_content,
            "twilio.delete_content": self._delete_content,
            "twilio.create_content": self._create_content,
            "twilio.list_legacy_contents": self._list_legacy_contents,
            "twilio.list_contents": self._list_contents,
            "twilio.list_content_and_approvals": self._list_content_and_approvals,
            "twilio.get_conversations_configuration": self._get_conversations_configuration,
            "twilio.update_conversations_configuration": self._update_conversations_configuration,
            "twilio.list_conversations_configuration_addresses": self._list_conversations_configuration_addresses,
            "twilio.create_conversations_configuration_address": self._create_conversations_configuration_address,
            "twilio.get_conversations_configuration_address": self._get_conversations_configuration_address,
            "twilio.update_conversations_configuration_address": self._update_conversations_configuration_address,
            "twilio.delete_conversations_configuration_address": self._delete_conversations_configuration_address,
            "twilio.get_conversations_configuration_webhook": self._get_conversations_configuration_webhook,
            "twilio.update_conversations_configuration_webhook": self._update_conversations_configuration_webhook,
            "twilio.list_conversations": self._list_conversations,
            "twilio.create_conversation": self._create_conversation,
            "twilio.get_conversation": self._get_conversation,
            "twilio.update_conversation": self._update_conversation,
            "twilio.delete_conversation": self._delete_conversation,
            "twilio.list_conversation_messages": self._list_conversation_messages,
            "twilio.create_conversation_message": self._create_conversation_message,
            "twilio.get_conversation_message": self._get_conversation_message,
            "twilio.update_conversation_message": self._update_conversation_message,
            "twilio.delete_conversation_message": self._delete_conversation_message,
            "twilio.get_conversation_message_receipt": self._get_conversation_message_receipt,
            "twilio.list_conversation_message_receipts": self._list_conversation_message_receipts,
            "twilio.list_conversation_participants": self._list_conversation_participants,
            "twilio.create_conversation_participant": self._create_conversation_participant,
            "twilio.get_conversation_participant": self._get_conversation_participant,
            "twilio.update_conversation_participant": self._update_conversation_participant,
            "twilio.delete_conversation_participant": self._delete_conversation_participant,
            "twilio.list_conversation_scoped_webhooks": self._list_conversation_scoped_webhooks,
            "twilio.create_conversation_scoped_webhook": self._create_conversation_scoped_webhook,
            "twilio.get_conversation_scoped_webhook": self._get_conversation_scoped_webhook,
            "twilio.update_conversation_scoped_webhook": self._update_conversation_scoped_webhook,
            "twilio.delete_conversation_scoped_webhook": self._delete_conversation_scoped_webhook,
            "twilio.create_conversation_with_participants": self._create_conversation_with_participants,
            "twilio.list_conversations_credentials": self._list_conversations_credentials,
            "twilio.create_conversations_credential": self._create_conversations_credential,
            "twilio.get_conversations_credential": self._get_conversations_credential,
            "twilio.update_conversations_credential": self._update_conversations_credential,
            "twilio.delete_conversations_credential": self._delete_conversations_credential,
            "twilio.list_conversations_participant_conversations": self._list_conversations_participant_conversations,
            "twilio.list_conversations_roles": self._list_conversations_roles,
            "twilio.create_conversations_role": self._create_conversations_role,
            "twilio.get_conversations_role": self._get_conversations_role,
            "twilio.update_conversations_role": self._update_conversations_role,
            "twilio.delete_conversations_role": self._delete_conversations_role,
            "twilio.list_conversations_services": self._list_conversations_services,
            "twilio.create_conversations_service": self._create_conversations_service,
            "twilio.get_conversations_service": self._get_conversations_service,
            "twilio.delete_conversations_service": self._delete_conversations_service,
            "twilio.get_conversations_service_binding": self._get_conversations_service_binding,
            "twilio.delete_conversations_service_binding": self._delete_conversations_service_binding,
            "twilio.list_conversations_service_bindings": self._list_conversations_service_bindings,
            "twilio.get_conversations_service_configuration": self._get_conversations_service_configuration,
            "twilio.update_conversations_service_configuration": self._update_conversations_service_configuration,
            "twilio.list_conversations_service_conversations": self._list_conversations_service_conversations,
            "twilio.create_conversations_service_conversation": self._create_conversations_service_conversation,
            "twilio.get_conversations_service_conversation": self._get_conversations_service_conversation,
            "twilio.update_conversations_service_conversation": self._update_conversations_service_conversation,
            "twilio.delete_conversations_service_conversation": self._delete_conversations_service_conversation,
            "twilio.list_conversations_service_conversation_messages": self._list_conversations_service_conversation_messages,
            "twilio.create_conversations_service_conversation_message": self._create_conversations_service_conversation_message,
            "twilio.get_conversations_service_conversation_message": self._get_conversations_service_conversation_message,
            "twilio.update_conversations_service_conversation_message": self._update_conversations_service_conversation_message,
            "twilio.delete_conversations_service_conversation_message": self._delete_conversations_service_conversation_message,
            "twilio.get_conversations_service_conversation_message_receipt": self._get_conversations_service_conversation_message_receipt,
            "twilio.list_conversations_service_conversation_message_receipts": self._list_conversations_service_conversation_message_receipts,
            "twilio.list_conversations_service_conversation_participants": self._list_conversations_service_conversation_participants,
            "twilio.create_conversations_service_conversation_participant": self._create_conversations_service_conversation_participant,
            "twilio.get_conversations_service_conversation_participant": self._get_conversations_service_conversation_participant,
            "twilio.update_conversations_service_conversation_participant": self._update_conversations_service_conversation_participant,
            "twilio.delete_conversations_service_conversation_participant": self._delete_conversations_service_conversation_participant,
            "twilio.list_conversations_service_conversation_scoped_webhooks": self._list_conversations_service_conversation_scoped_webhooks,
            "twilio.create_conversations_service_conversation_scoped_webhook": self._create_conversations_service_conversation_scoped_webhook,
            "twilio.get_conversations_service_conversation_scoped_webhook": self._get_conversations_service_conversation_scoped_webhook,
            "twilio.update_conversations_service_conversation_scoped_webhook": self._update_conversations_service_conversation_scoped_webhook,
            "twilio.delete_conversations_service_conversation_scoped_webhook": self._delete_conversations_service_conversation_scoped_webhook,
            "twilio.create_conversations_service_conversation_with_participants": self._create_conversations_service_conversation_with_participants,
            "twilio.get_conversations_service_notification": self._get_conversations_service_notification,
            "twilio.update_conversations_service_notification": self._update_conversations_service_notification,
            "twilio.list_conversations_service_participant_conversations": self._list_conversations_service_participant_conversations,
            "twilio.list_conversations_service_roles": self._list_conversations_service_roles,
            "twilio.create_conversations_service_role": self._create_conversations_service_role,
            "twilio.get_conversations_service_role": self._get_conversations_service_role,
            "twilio.update_conversations_service_role": self._update_conversations_service_role,
            "twilio.delete_conversations_service_role": self._delete_conversations_service_role,
            "twilio.list_conversations_service_users": self._list_conversations_service_users,
            "twilio.create_conversations_service_user": self._create_conversations_service_user,
            "twilio.get_conversations_service_user": self._get_conversations_service_user,
            "twilio.update_conversations_service_user": self._update_conversations_service_user,
            "twilio.delete_conversations_service_user": self._delete_conversations_service_user,
            "twilio.get_conversations_service_user_conversation": self._get_conversations_service_user_conversation,
            "twilio.update_conversations_service_user_conversation": self._update_conversations_service_user_conversation,
            "twilio.delete_conversations_service_user_conversation": self._delete_conversations_service_user_conversation,
            "twilio.list_conversations_service_user_conversations": self._list_conversations_service_user_conversations,
            "twilio.get_conversations_service_webhook_configuration": self._get_conversations_service_webhook_configuration,
            "twilio.update_conversations_service_webhook_configuration": self._update_conversations_service_webhook_configuration,
            "twilio.list_conversations_users": self._list_conversations_users,
            "twilio.create_conversations_user": self._create_conversations_user,
            "twilio.get_conversations_user": self._get_conversations_user,
            "twilio.update_conversations_user": self._update_conversations_user,
            "twilio.delete_conversations_user": self._delete_conversations_user,
            "twilio.get_conversations_user_conversation": self._get_conversations_user_conversation,
            "twilio.update_conversations_user_conversation": self._update_conversations_user_conversation,
            "twilio.delete_conversations_user_conversation": self._delete_conversations_user_conversation,
            "twilio.list_conversations_user_conversations": self._list_conversations_user_conversations,
            "twilio.list_event_types": self._list_event_types,
            "twilio.get_event_type": self._get_event_type,
            "twilio.get_events_schema": self._get_events_schema,
            "twilio.list_events_schema_versions": self._list_events_schema_versions,
            "twilio.get_events_schema_version": self._get_events_schema_version,
            "twilio.get_events_sink": self._get_events_sink,
            "twilio.update_events_sink": self._update_events_sink,
            "twilio.delete_events_sink": self._delete_events_sink,
            "twilio.list_events_sinks": self._list_events_sinks,
            "twilio.create_events_sink": self._create_events_sink,
            "twilio.create_events_sink_test": self._create_events_sink_test,
            "twilio.create_events_sink_validate": self._create_events_sink_validate,
            "twilio.list_events_subscribed_events": self._list_events_subscribed_events,
            "twilio.create_events_subscribed_event": self._create_events_subscribed_event,
            "twilio.get_events_subscribed_event": self._get_events_subscribed_event,
            "twilio.update_events_subscribed_event": self._update_events_subscribed_event,
            "twilio.delete_events_subscribed_event": self._delete_events_subscribed_event,
            "twilio.list_events_subscriptions": self._list_events_subscriptions,
            "twilio.create_events_subscription": self._create_events_subscription,
            "twilio.get_events_subscription": self._get_events_subscription,
            "twilio.update_events_subscription": self._update_events_subscription,
            "twilio.delete_events_subscription": self._delete_events_subscription,
            "twilio.list_flex_channels": self._list_flex_channels,
            "twilio.create_flex_channel": self._create_flex_channel,
            "twilio.get_flex_channel": self._get_flex_channel,
            "twilio.delete_flex_channel": self._delete_flex_channel,
            "twilio.get_flex_configuration": self._get_flex_configuration,
            "twilio.update_flex_configuration": self._update_flex_configuration,
            "twilio.list_flex_configured_plugins": self._list_flex_configured_plugins,
            "twilio.get_flex_configured_plugin": self._get_flex_configured_plugin,
            "twilio.list_flex_flows": self._list_flex_flows,
            "twilio.create_flex_flow": self._create_flex_flow,
            "twilio.get_flex_flow": self._get_flex_flow,
            "twilio.update_flex_flow": self._update_flex_flow,
            "twilio.delete_flex_flow": self._delete_flex_flow,
            "twilio.list_flex_insights_assessments": self._list_flex_insights_assessments,
            "twilio.create_flex_insights_assessments": self._create_flex_insights_assessments,
            "twilio.update_flex_insights_assessments": self._update_flex_insights_assessments,
            "twilio.list_flex_insights_assessments_comments": self._list_flex_insights_assessments_comments,
            "twilio.create_flex_insights_assessments_comment": self._create_flex_insights_assessments_comment,
            "twilio.list_flex_insights_conversations": self._list_flex_insights_conversations,
            "twilio.list_flex_insights_questionnaires": self._list_flex_insights_questionnaires,
            "twilio.create_flex_insights_questionnaires": self._create_flex_insights_questionnaires,
            "twilio.get_flex_insights_questionnaires": self._get_flex_insights_questionnaires,
            "twilio.update_flex_insights_questionnaires": self._update_flex_insights_questionnaires,
            "twilio.delete_flex_insights_questionnaires": self._delete_flex_insights_questionnaires,
            "twilio.list_flex_insights_questionnaires_categories": self._list_flex_insights_questionnaires_categories,
            "twilio.create_flex_insights_questionnaires_category": self._create_flex_insights_questionnaires_category,
            "twilio.update_flex_insights_questionnaires_category": self._update_flex_insights_questionnaires_category,
            "twilio.delete_flex_insights_questionnaires_category": self._delete_flex_insights_questionnaires_category,
            "twilio.list_flex_insights_questionnaires_questions": self._list_flex_insights_questionnaires_questions,
            "twilio.create_flex_insights_questionnaires_question": self._create_flex_insights_questionnaires_question,
            "twilio.update_flex_insights_questionnaires_question": self._update_flex_insights_questionnaires_question,
            "twilio.delete_flex_insights_questionnaires_question": self._delete_flex_insights_questionnaires_question,
            "twilio.list_flex_insights_segments": self._list_flex_insights_segments,
            "twilio.create_flex_insights_session": self._create_flex_insights_session,
            "twilio.get_flex_insights_settings_answersets": self._get_flex_insights_settings_answersets,
            "twilio.get_flex_insights_settings_comment": self._get_flex_insights_settings_comment,
            "twilio.get_flex_insights_user_roles": self._get_flex_insights_user_roles,
            "twilio.get_flex_interaction": self._get_flex_interaction,
            "twilio.update_flex_interaction": self._update_flex_interaction,
            "twilio.create_flex_interaction": self._create_flex_interaction,
            "twilio.get_flex_interaction_channel": self._get_flex_interaction_channel,
            "twilio.update_flex_interaction_channel": self._update_flex_interaction_channel,
            "twilio.list_flex_interaction_channels": self._list_flex_interaction_channels,
            "twilio.list_flex_interaction_channel_invites": self._list_flex_interaction_channel_invites,
            "twilio.create_flex_interaction_channel_invite": self._create_flex_interaction_channel_invite,
            "twilio.list_flex_interaction_channel_participants": self._list_flex_interaction_channel_participants,
            "twilio.create_flex_interaction_channel_participant": self._create_flex_interaction_channel_participant,
            "twilio.update_flex_interaction_channel_participant": self._update_flex_interaction_channel_participant,
            "twilio.create_flex_interaction_transfer": self._create_flex_interaction_transfer,
            "twilio.get_flex_interaction_transfer": self._get_flex_interaction_transfer,
            "twilio.update_flex_interaction_transfer": self._update_flex_interaction_transfer,
            "twilio.list_flex_plugins": self._list_flex_plugins,
            "twilio.create_flex_plugin": self._create_flex_plugin,
            "twilio.get_flex_plugin": self._get_flex_plugin,
            "twilio.update_flex_plugin": self._update_flex_plugin,
            "twilio.update_flex_plugin_archive": self._update_flex_plugin_archive,
            "twilio.list_flex_plugin_configurations": self._list_flex_plugin_configurations,
            "twilio.create_flex_plugin_configuration": self._create_flex_plugin_configuration,
            "twilio.get_flex_plugin_configuration": self._get_flex_plugin_configuration,
            "twilio.update_flex_plugin_configuration_archive": self._update_flex_plugin_configuration_archive,
            "twilio.list_flex_plugin_releases": self._list_flex_plugin_releases,
            "twilio.create_flex_plugin_release": self._create_flex_plugin_release,
            "twilio.get_flex_plugin_release": self._get_flex_plugin_release,
            "twilio.list_flex_plugin_versions": self._list_flex_plugin_versions,
            "twilio.create_flex_plugin_version": self._create_flex_plugin_version,
            "twilio.get_flex_plugin_version": self._get_flex_plugin_version,
            "twilio.update_flex_plugin_version_archive": self._update_flex_plugin_version_archive,
            "twilio.get_flex_provisioning_status": self._get_flex_provisioning_status,
            "twilio.list_flex_web_channels": self._list_flex_web_channels,
            "twilio.create_flex_web_channel": self._create_flex_web_channel,
            "twilio.get_flex_web_channel": self._get_flex_web_channel,
            "twilio.update_flex_web_channel": self._update_flex_web_channel,
            "twilio.delete_flex_web_channel": self._delete_flex_web_channel,
            "twilio.get_flex_user": self._get_flex_user,
            "twilio.update_flex_user": self._update_flex_user,
            "twilio.create_flex_webchat": self._create_flex_webchat,
            "twilio.list_iam_keys": self._list_iam_keys,
            "twilio.get_iam_key": self._get_iam_key,
            "twilio.update_iam_key": self._update_iam_key,
            "twilio.delete_iam_key": self._delete_iam_key,
            "twilio.list_iam_role_permissions": self._list_iam_role_permissions,
            "twilio.update_iam_oauth_app": self._update_iam_oauth_app,
            "twilio.delete_iam_oauth_app": self._delete_iam_oauth_app,
            "twilio.get_insights_account_settings": self._get_insights_account_settings,
            "twilio.update_insights_account_settings": self._update_insights_account_settings,
            "twilio.get_insights_annotation": self._get_insights_annotation,
            "twilio.update_insights_annotation": self._update_insights_annotation,
            "twilio.get_insights_call": self._get_insights_call,
            "twilio.list_insights_call_summaries": self._list_insights_call_summaries,
            "twilio.get_insights_conference": self._get_insights_conference,
            "twilio.list_insights_conferences": self._list_insights_conferences,
            "twilio.get_insights_conference_participant": self._get_insights_conference_participant,
            "twilio.list_insights_conference_participants": self._list_insights_conference_participants,
            "twilio.list_insights_events": self._list_insights_events,
            "twilio.list_insights_metrics": self._list_insights_metrics,
            "twilio.get_insights_summary": self._get_insights_summary,
            "twilio.get_insights_video_participant_summary": self._get_insights_video_participant_summary,
            "twilio.list_insights_video_participant_summaries": self._list_insights_video_participant_summaries,
            "twilio.get_insights_video_room_summary": self._get_insights_video_room_summary,
            "twilio.list_insights_video_room_summaries": self._list_insights_video_room_summaries,
            "twilio.create_insights_account_report": self._create_insights_account_report,
            "twilio.get_insights_account_report": self._get_insights_account_report,
            "twilio.create_insights_inbound_phone_numbers_report": self._create_insights_inbound_phone_numbers_report,
            "twilio.list_insights_inbound_phone_numbers_reports": self._list_insights_inbound_phone_numbers_reports,
            "twilio.create_insights_outbound_phone_numbers_report": self._create_insights_outbound_phone_numbers_report,
            "twilio.list_insights_outbound_phone_numbers_reports": self._list_insights_outbound_phone_numbers_reports,
            "twilio.list_intelligence_custom_operators": self._list_intelligence_custom_operators,
            "twilio.create_intelligence_custom_operator": self._create_intelligence_custom_operator,
            "twilio.get_intelligence_custom_operator": self._get_intelligence_custom_operator,
            "twilio.update_intelligence_custom_operator": self._update_intelligence_custom_operator,
            "twilio.delete_intelligence_custom_operator": self._delete_intelligence_custom_operator,
            "twilio.get_intelligence_encrypted_operator_results": self._get_intelligence_encrypted_operator_results,
            "twilio.get_intelligence_encrypted_sentences": self._get_intelligence_encrypted_sentences,
            "twilio.get_intelligence_media": self._get_intelligence_media,
            "twilio.get_intelligence_operator": self._get_intelligence_operator,
            "twilio.list_intelligence_operators": self._list_intelligence_operators,
            "twilio.create_intelligence_operator_attachment": self._create_intelligence_operator_attachment,
            "twilio.delete_intelligence_operator_attachment": self._delete_intelligence_operator_attachment,
            "twilio.get_intelligence_operator_attachments": self._get_intelligence_operator_attachments,
            "twilio.list_intelligence_operator_results": self._list_intelligence_operator_results,
            "twilio.get_intelligence_operator_result": self._get_intelligence_operator_result,
            "twilio.list_intelligence_operator_types": self._list_intelligence_operator_types,
            "twilio.get_intelligence_operator_type": self._get_intelligence_operator_type,
            "twilio.get_intelligence_prebuilt_operator": self._get_intelligence_prebuilt_operator,
            "twilio.list_intelligence_prebuilt_operators": self._list_intelligence_prebuilt_operators,
            "twilio.list_intelligence_sentences": self._list_intelligence_sentences,
            "twilio.list_intelligence_services": self._list_intelligence_services,
            "twilio.create_intelligence_service": self._create_intelligence_service,
            "twilio.get_intelligence_service": self._get_intelligence_service,
            "twilio.update_intelligence_service": self._update_intelligence_service,
            "twilio.delete_intelligence_service": self._delete_intelligence_service,
            "twilio.list_intelligence_transcripts": self._list_intelligence_transcripts,
            "twilio.create_intelligence_transcript": self._create_intelligence_transcript,
            "twilio.get_intelligence_transcript": self._get_intelligence_transcript,
            "twilio.delete_intelligence_transcript": self._delete_intelligence_transcript,
            "twilio.list_marketplace_available_add_ons": self._list_marketplace_available_add_ons,
            "twilio.get_marketplace_available_add_on": self._get_marketplace_available_add_on,
            "twilio.list_marketplace_available_add_on_extensions": self._list_marketplace_available_add_on_extensions,
            "twilio.get_marketplace_available_add_on_extension": self._get_marketplace_available_add_on_extension,
            "twilio.list_marketplace_installed_add_ons": self._list_marketplace_installed_add_ons,
            "twilio.create_marketplace_installed_add_on": self._create_marketplace_installed_add_on,
            "twilio.get_marketplace_installed_add_on": self._get_marketplace_installed_add_on,
            "twilio.update_marketplace_installed_add_on": self._update_marketplace_installed_add_on,
            "twilio.delete_marketplace_installed_add_on": self._delete_marketplace_installed_add_on,
            "twilio.list_marketplace_installed_add_on_extensions": self._list_marketplace_installed_add_on_extensions,
            "twilio.get_marketplace_installed_add_on_extension": self._get_marketplace_installed_add_on_extension,
            "twilio.update_marketplace_installed_add_on_extension": self._update_marketplace_installed_add_on_extension,
            "twilio.create_messaging_typing_indicator": self._create_messaging_typing_indicator,
            "twilio.list_messaging_senders": self._list_messaging_senders,
            "twilio.create_messaging_sender": self._create_messaging_sender,
            "twilio.get_messaging_sender": self._get_messaging_sender,
            "twilio.update_messaging_sender": self._update_messaging_sender,
            "twilio.delete_messaging_sender": self._delete_messaging_sender,
            "twilio.create_messaging_v3_typing_indicator": self._create_messaging_v3_typing_indicator,
            "twilio.list_monitor_alarms": self._list_monitor_alarms,
            "twilio.create_monitor_alarm": self._create_monitor_alarm,
            "twilio.get_monitor_alarm": self._get_monitor_alarm,
            "twilio.update_monitor_alarm": self._update_monitor_alarm,
            "twilio.delete_monitor_alarm": self._delete_monitor_alarm,
            "twilio.update_monitor_alarm_status": self._update_monitor_alarm_status,
            "twilio.create_numbers_bulk_eligibility": self._create_numbers_bulk_eligibility,
            "twilio.get_numbers_bulk_eligibility": self._get_numbers_bulk_eligibility,
            "twilio.create_numbers_eligibility": self._create_numbers_eligibility,
            "twilio.create_numbers_porting_port_in": self._create_numbers_porting_port_in,
            "twilio.get_numbers_porting_port_in": self._get_numbers_porting_port_in,
            "twilio.delete_numbers_porting_port_in": self._delete_numbers_porting_port_in,
            "twilio.list_numbers_port_in_requests": self._list_numbers_port_in_requests,
            "twilio.get_numbers_porting_port_in_phone_number": self._get_numbers_porting_port_in_phone_number,
            "twilio.delete_numbers_porting_port_in_phone_number": self._delete_numbers_porting_port_in_phone_number,
            "twilio.get_numbers_porting_portability": self._get_numbers_porting_portability,
            "twilio.get_numbers_porting_webhook_configuration": self._get_numbers_porting_webhook_configuration,
            "twilio.create_numbers_porting_webhook_configuration": self._create_numbers_porting_webhook_configuration,
            "twilio.delete_numbers_porting_webhook_configuration": self._delete_numbers_porting_webhook_configuration,
            "twilio.list_numbers_signing_request_configurations": self._list_numbers_signing_request_configurations,
            "twilio.create_numbers_signing_request_configuration": self._create_numbers_signing_request_configuration,
            "twilio.create_numbers_sender_id_registration": self._create_numbers_sender_id_registration,
            "twilio.create_numbers_caller_id_sms_verification": self._create_numbers_caller_id_sms_verification,
            "twilio.check_numbers_caller_id_sms_verification": self._check_numbers_caller_id_sms_verification,
            "twilio.create_numbers_caller_id_voice_verification": self._create_numbers_caller_id_voice_verification,
            "twilio.get_numbers_authorization_document": self._get_numbers_authorization_document,
            "twilio.delete_numbers_authorization_document": self._delete_numbers_authorization_document,
            "twilio.list_numbers_authorization_documents": self._list_numbers_authorization_documents,
            "twilio.create_numbers_authorization_document": self._create_numbers_authorization_document,
            "twilio.get_numbers_bulk_hosted_number_order": self._get_numbers_bulk_hosted_number_order,
            "twilio.create_numbers_bulk_hosted_number_order": self._create_numbers_bulk_hosted_number_order,
            "twilio.list_numbers_bundles": self._list_numbers_bundles,
            "twilio.create_numbers_bundle": self._create_numbers_bundle,
            "twilio.get_numbers_bundle": self._get_numbers_bundle,
            "twilio.update_numbers_bundle": self._update_numbers_bundle,
            "twilio.delete_numbers_bundle": self._delete_numbers_bundle,
            "twilio.create_numbers_bundle_clone": self._create_numbers_bundle_clone,
            "twilio.list_numbers_bundle_copies": self._list_numbers_bundle_copies,
            "twilio.create_numbers_bundle_copy": self._create_numbers_bundle_copy,
            "twilio.list_numbers_dependent_hosted_number_orders": self._list_numbers_dependent_hosted_number_orders,
            "twilio.list_numbers_end_users": self._list_numbers_end_users,
            "twilio.create_numbers_end_user": self._create_numbers_end_user,
            "twilio.get_numbers_end_user": self._get_numbers_end_user,
            "twilio.update_numbers_end_user": self._update_numbers_end_user,
            "twilio.delete_numbers_end_user": self._delete_numbers_end_user,
            "twilio.list_numbers_end_user_types": self._list_numbers_end_user_types,
            "twilio.get_numbers_end_user_type": self._get_numbers_end_user_type,
            "twilio.list_numbers_evaluations": self._list_numbers_evaluations,
            "twilio.create_numbers_evaluation": self._create_numbers_evaluation,
            "twilio.get_numbers_evaluation": self._get_numbers_evaluation,
            "twilio.get_numbers_hosted_number_order": self._get_numbers_hosted_number_order,
            "twilio.update_numbers_hosted_number_order": self._update_numbers_hosted_number_order,
            "twilio.delete_numbers_hosted_number_order": self._delete_numbers_hosted_number_order,
            "twilio.list_numbers_hosted_number_orders": self._list_numbers_hosted_number_orders,
            "twilio.create_numbers_hosted_number_order": self._create_numbers_hosted_number_order,
            "twilio.list_numbers_item_assignments": self._list_numbers_item_assignments,
            "twilio.create_numbers_item_assignment": self._create_numbers_item_assignment,
            "twilio.get_numbers_item_assignment": self._get_numbers_item_assignment,
            "twilio.delete_numbers_item_assignment": self._delete_numbers_item_assignment,
            "twilio.list_numbers_regulations": self._list_numbers_regulations,
            "twilio.get_numbers_regulation": self._get_numbers_regulation,
            "twilio.create_numbers_replace_items": self._create_numbers_replace_items,
            "twilio.list_numbers_supporting_documents": self._list_numbers_supporting_documents,
            "twilio.create_numbers_supporting_document": self._create_numbers_supporting_document,
            "twilio.get_numbers_supporting_document": self._get_numbers_supporting_document,
            "twilio.update_numbers_supporting_document": self._update_numbers_supporting_document,
            "twilio.delete_numbers_supporting_document": self._delete_numbers_supporting_document,
            "twilio.list_numbers_supporting_document_types": self._list_numbers_supporting_document_types,
            "twilio.get_numbers_supporting_document_type": self._get_numbers_supporting_document_type,
            "twilio.list_numbers_short_code_applications": self._list_numbers_short_code_applications,
            "twilio.create_numbers_short_code_application": self._create_numbers_short_code_application,
            "twilio.get_numbers_short_code_application": self._get_numbers_short_code_application,
            "twilio.create_numbers_v3_hosted_number_order": self._create_numbers_v3_hosted_number_order,
            "twilio.get_proxy_interaction": self._get_proxy_interaction,
            "twilio.delete_proxy_interaction": self._delete_proxy_interaction,
            "twilio.list_proxy_interactions": self._list_proxy_interactions,
            "twilio.list_proxy_message_interactions": self._list_proxy_message_interactions,
            "twilio.create_proxy_message_interaction": self._create_proxy_message_interaction,
            "twilio.get_proxy_message_interaction": self._get_proxy_message_interaction,
            "twilio.get_proxy_participant": self._get_proxy_participant,
            "twilio.delete_proxy_participant": self._delete_proxy_participant,
            "twilio.list_proxy_participants": self._list_proxy_participants,
            "twilio.create_proxy_participant": self._create_proxy_participant,
            "twilio.list_proxy_phone_numbers": self._list_proxy_phone_numbers,
            "twilio.create_proxy_phone_number": self._create_proxy_phone_number,
            "twilio.get_proxy_phone_number": self._get_proxy_phone_number,
            "twilio.update_proxy_phone_number": self._update_proxy_phone_number,
            "twilio.delete_proxy_phone_number": self._delete_proxy_phone_number,
            "twilio.get_proxy_service": self._get_proxy_service,
            "twilio.update_proxy_service": self._update_proxy_service,
            "twilio.delete_proxy_service": self._delete_proxy_service,
            "twilio.list_proxy_services": self._list_proxy_services,
            "twilio.create_proxy_service": self._create_proxy_service,
            "twilio.get_proxy_session": self._get_proxy_session,
            "twilio.update_proxy_session": self._update_proxy_session,
            "twilio.delete_proxy_session": self._delete_proxy_session,
            "twilio.list_proxy_sessions": self._list_proxy_sessions,
            "twilio.create_proxy_session": self._create_proxy_session,
            "twilio.get_routes_sip_domain": self._get_routes_sip_domain,
            "twilio.update_routes_sip_domain": self._update_routes_sip_domain,
            "twilio.get_routes_trunk": self._get_routes_trunk,
            "twilio.update_routes_trunk": self._update_routes_trunk,
            "twilio.get_routes_phone_number": self._get_routes_phone_number,
            "twilio.update_routes_phone_number": self._update_routes_phone_number,
            "twilio.get_routes_short_code": self._get_routes_short_code,
            "twilio.update_routes_short_code": self._update_routes_short_code,
            "twilio.list_serverless_assets": self._list_serverless_assets,
            "twilio.create_serverless_asset": self._create_serverless_asset,
            "twilio.get_serverless_asset": self._get_serverless_asset,
            "twilio.update_serverless_asset": self._update_serverless_asset,
            "twilio.delete_serverless_asset": self._delete_serverless_asset,
            "twilio.list_serverless_asset_versions": self._list_serverless_asset_versions,
            "twilio.get_serverless_asset_version": self._get_serverless_asset_version,
            "twilio.list_serverless_builds": self._list_serverless_builds,
            "twilio.create_serverless_build": self._create_serverless_build,
            "twilio.get_serverless_build": self._get_serverless_build,
            "twilio.delete_serverless_build": self._delete_serverless_build,
            "twilio.get_serverless_build_status": self._get_serverless_build_status,
            "twilio.list_serverless_deployments": self._list_serverless_deployments,
            "twilio.create_serverless_deployment": self._create_serverless_deployment,
            "twilio.get_serverless_deployment": self._get_serverless_deployment,
            "twilio.list_serverless_environments": self._list_serverless_environments,
            "twilio.create_serverless_environment": self._create_serverless_environment,
            "twilio.get_serverless_environment": self._get_serverless_environment,
            "twilio.delete_serverless_environment": self._delete_serverless_environment,
            "twilio.list_serverless_functions": self._list_serverless_functions,
            "twilio.create_serverless_function": self._create_serverless_function,
            "twilio.get_serverless_function": self._get_serverless_function,
            "twilio.update_serverless_function": self._update_serverless_function,
            "twilio.delete_serverless_function": self._delete_serverless_function,
            "twilio.list_serverless_function_versions": self._list_serverless_function_versions,
            "twilio.get_serverless_function_version": self._get_serverless_function_version,
            "twilio.get_serverless_function_version_content": self._get_serverless_function_version_content,
            "twilio.list_serverless_logs": self._list_serverless_logs,
            "twilio.get_serverless_log": self._get_serverless_log,
            "twilio.list_serverless_services": self._list_serverless_services,
            "twilio.create_serverless_service": self._create_serverless_service,
            "twilio.get_serverless_service": self._get_serverless_service,
            "twilio.update_serverless_service": self._update_serverless_service,
            "twilio.delete_serverless_service": self._delete_serverless_service,
            "twilio.list_serverless_variables": self._list_serverless_variables,
            "twilio.create_serverless_variable": self._create_serverless_variable,
            "twilio.get_serverless_variable": self._get_serverless_variable,
            "twilio.update_serverless_variable": self._update_serverless_variable,
            "twilio.delete_serverless_variable": self._delete_serverless_variable,
            "twilio.list_studio_executions": self._list_studio_executions,
            "twilio.create_studio_execution": self._create_studio_execution,
            "twilio.get_studio_execution": self._get_studio_execution,
            "twilio.update_studio_execution": self._update_studio_execution,
            "twilio.delete_studio_execution": self._delete_studio_execution,
            "twilio.get_studio_execution_context": self._get_studio_execution_context,
            "twilio.list_studio_execution_steps": self._list_studio_execution_steps,
            "twilio.get_studio_execution_step": self._get_studio_execution_step,
            "twilio.get_studio_execution_step_context": self._get_studio_execution_step_context,
            "twilio.list_studio_flows": self._list_studio_flows,
            "twilio.create_studio_flow": self._create_studio_flow,
            "twilio.get_studio_flow": self._get_studio_flow,
            "twilio.update_studio_flow": self._update_studio_flow,
            "twilio.delete_studio_flow": self._delete_studio_flow,
            "twilio.list_studio_flow_revisions": self._list_studio_flow_revisions,
            "twilio.get_studio_flow_revision": self._get_studio_flow_revision,
            "twilio.validate_studio_flow": self._validate_studio_flow,
            "twilio.get_studio_test_user": self._get_studio_test_user,
            "twilio.update_studio_test_user": self._update_studio_test_user,
            "twilio.list_supersim_billing_periods": self._list_supersim_billing_periods,
            "twilio.list_supersim_esim_profiles": self._list_supersim_esim_profiles,
            "twilio.create_supersim_esim_profile": self._create_supersim_esim_profile,
            "twilio.get_supersim_esim_profile": self._get_supersim_esim_profile,
            "twilio.list_supersim_fleets": self._list_supersim_fleets,
            "twilio.create_supersim_fleet": self._create_supersim_fleet,
            "twilio.get_supersim_fleet": self._get_supersim_fleet,
            "twilio.update_supersim_fleet": self._update_supersim_fleet,
            "twilio.list_supersim_ip_commands": self._list_supersim_ip_commands,
            "twilio.create_supersim_ip_command": self._create_supersim_ip_command,
            "twilio.get_supersim_ip_command": self._get_supersim_ip_command,
            "twilio.get_supersim_network": self._get_supersim_network,
            "twilio.list_supersim_networks": self._list_supersim_networks,
            "twilio.list_supersim_network_access_profiles": self._list_supersim_network_access_profiles,
            "twilio.create_supersim_network_access_profile": self._create_supersim_network_access_profile,
            "twilio.get_supersim_network_access_profile": self._get_supersim_network_access_profile,
            "twilio.update_supersim_network_access_profile": self._update_supersim_network_access_profile,
            "twilio.list_supersim_network_access_profile_networks": self._list_supersim_network_access_profile_networks,
            "twilio.create_supersim_network_access_profile_network": self._create_supersim_network_access_profile_network,
            "twilio.get_supersim_network_access_profile_network": self._get_supersim_network_access_profile_network,
            "twilio.delete_supersim_network_access_profile_network": self._delete_supersim_network_access_profile_network,
            "twilio.list_supersim_settings_updates": self._list_supersim_settings_updates,
            "twilio.list_supersim_sims": self._list_supersim_sims,
            "twilio.create_supersim_sim": self._create_supersim_sim,
            "twilio.get_supersim_sim": self._get_supersim_sim,
            "twilio.update_supersim_sim": self._update_supersim_sim,
            "twilio.list_supersim_sim_ip_addresses": self._list_supersim_sim_ip_addresses,
            "twilio.list_supersim_sms_commands": self._list_supersim_sms_commands,
            "twilio.create_supersim_sms_command": self._create_supersim_sms_command,
            "twilio.get_supersim_sms_command": self._get_supersim_sms_command,
            "twilio.list_supersim_usage_records": self._list_supersim_usage_records,
            "twilio.get_sync_document": self._get_sync_document,
            "twilio.update_sync_document": self._update_sync_document,
            "twilio.delete_sync_document": self._delete_sync_document,
            "twilio.list_sync_documents": self._list_sync_documents,
            "twilio.create_sync_document": self._create_sync_document,
            "twilio.get_sync_document_permission": self._get_sync_document_permission,
            "twilio.update_sync_document_permission": self._update_sync_document_permission,
            "twilio.delete_sync_document_permission": self._delete_sync_document_permission,
            "twilio.list_sync_document_permissions": self._list_sync_document_permissions,
            "twilio.get_sync_service": self._get_sync_service,
            "twilio.update_sync_service": self._update_sync_service,
            "twilio.delete_sync_service": self._delete_sync_service,
            "twilio.list_sync_services": self._list_sync_services,
            "twilio.create_sync_service": self._create_sync_service,
            "twilio.create_sync_stream_message": self._create_sync_stream_message,
            "twilio.get_sync_list": self._get_sync_list,
            "twilio.update_sync_list": self._update_sync_list,
            "twilio.delete_sync_list": self._delete_sync_list,
            "twilio.list_sync_lists": self._list_sync_lists,
            "twilio.create_sync_list": self._create_sync_list,
            "twilio.get_sync_list_item": self._get_sync_list_item,
            "twilio.update_sync_list_item": self._update_sync_list_item,
            "twilio.delete_sync_list_item": self._delete_sync_list_item,
            "twilio.list_sync_list_items": self._list_sync_list_items,
            "twilio.create_sync_list_item": self._create_sync_list_item,
            "twilio.get_sync_list_permission": self._get_sync_list_permission,
            "twilio.update_sync_list_permission": self._update_sync_list_permission,
            "twilio.delete_sync_list_permission": self._delete_sync_list_permission,
            "twilio.list_sync_list_permissions": self._list_sync_list_permissions,
            "twilio.get_sync_map": self._get_sync_map,
            "twilio.update_sync_map": self._update_sync_map,
            "twilio.delete_sync_map": self._delete_sync_map,
            "twilio.list_sync_maps": self._list_sync_maps,
            "twilio.create_sync_map": self._create_sync_map,
            "twilio.get_sync_map_item": self._get_sync_map_item,
            "twilio.update_sync_map_item": self._update_sync_map_item,
            "twilio.delete_sync_map_item": self._delete_sync_map_item,
            "twilio.list_sync_map_items": self._list_sync_map_items,
            "twilio.create_sync_map_item": self._create_sync_map_item,
            "twilio.get_sync_map_permission": self._get_sync_map_permission,
            "twilio.update_sync_map_permission": self._update_sync_map_permission,
            "twilio.delete_sync_map_permission": self._delete_sync_map_permission,
            "twilio.list_sync_map_permissions": self._list_sync_map_permissions,
            "twilio.get_sync_stream": self._get_sync_stream,
            "twilio.update_sync_stream": self._update_sync_stream,
            "twilio.delete_sync_stream": self._delete_sync_stream,
            "twilio.list_sync_streams": self._list_sync_streams,
            "twilio.create_sync_stream": self._create_sync_stream,
            "twilio.get_taskrouter_activity": self._get_taskrouter_activity,
            "twilio.update_taskrouter_activity": self._update_taskrouter_activity,
            "twilio.delete_taskrouter_activity": self._delete_taskrouter_activity,
            "twilio.list_taskrouter_activities": self._list_taskrouter_activities,
            "twilio.create_taskrouter_activity": self._create_taskrouter_activity,
            "twilio.get_taskrouter_event": self._get_taskrouter_event,
            "twilio.list_taskrouter_events": self._list_taskrouter_events,
            "twilio.get_taskrouter_task": self._get_taskrouter_task,
            "twilio.update_taskrouter_task": self._update_taskrouter_task,
            "twilio.delete_taskrouter_task": self._delete_taskrouter_task,
            "twilio.list_taskrouter_tasks": self._list_taskrouter_tasks,
            "twilio.create_taskrouter_task": self._create_taskrouter_task,
            "twilio.get_taskrouter_task_channel": self._get_taskrouter_task_channel,
            "twilio.update_taskrouter_task_channel": self._update_taskrouter_task_channel,
            "twilio.delete_taskrouter_task_channel": self._delete_taskrouter_task_channel,
            "twilio.list_taskrouter_task_channels": self._list_taskrouter_task_channels,
            "twilio.create_taskrouter_task_channel": self._create_taskrouter_task_channel,
            "twilio.get_taskrouter_task_queue": self._get_taskrouter_task_queue,
            "twilio.update_taskrouter_task_queue": self._update_taskrouter_task_queue,
            "twilio.delete_taskrouter_task_queue": self._delete_taskrouter_task_queue,
            "twilio.list_taskrouter_task_queues": self._list_taskrouter_task_queues,
            "twilio.create_taskrouter_task_queue": self._create_taskrouter_task_queue,
            "twilio.create_taskrouter_task_queue_bulk_real_time_statistics": self._create_taskrouter_task_queue_bulk_real_time_statistics,
            "twilio.get_taskrouter_task_queue_cumulative_statistics": self._get_taskrouter_task_queue_cumulative_statistics,
            "twilio.get_taskrouter_task_queue_real_time_statistics": self._get_taskrouter_task_queue_real_time_statistics,
            "twilio.get_taskrouter_task_queue_statistics": self._get_taskrouter_task_queue_statistics,
            "twilio.list_taskrouter_task_queues_statistics": self._list_taskrouter_task_queues_statistics,
            "twilio.list_taskrouter_task_reservations": self._list_taskrouter_task_reservations,
            "twilio.get_taskrouter_task_reservation": self._get_taskrouter_task_reservation,
            "twilio.update_taskrouter_task_reservation": self._update_taskrouter_task_reservation,
            "twilio.list_taskrouter_workers": self._list_taskrouter_workers,
            "twilio.create_taskrouter_worker": self._create_taskrouter_worker,
            "twilio.get_taskrouter_worker": self._get_taskrouter_worker,
            "twilio.update_taskrouter_worker": self._update_taskrouter_worker,
            "twilio.delete_taskrouter_worker": self._delete_taskrouter_worker,
            "twilio.list_taskrouter_worker_channels": self._list_taskrouter_worker_channels,
            "twilio.get_taskrouter_worker_channel": self._get_taskrouter_worker_channel,
            "twilio.update_taskrouter_worker_channel": self._update_taskrouter_worker_channel,
            "twilio.get_taskrouter_worker_instance_statistics": self._get_taskrouter_worker_instance_statistics,
            "twilio.list_taskrouter_worker_reservations": self._list_taskrouter_worker_reservations,
            "twilio.get_taskrouter_worker_reservation": self._get_taskrouter_worker_reservation,
            "twilio.update_taskrouter_worker_reservation": self._update_taskrouter_worker_reservation,
            "twilio.get_taskrouter_worker_statistics": self._get_taskrouter_worker_statistics,
            "twilio.get_taskrouter_workers_cumulative_statistics": self._get_taskrouter_workers_cumulative_statistics,
            "twilio.get_taskrouter_workers_real_time_statistics": self._get_taskrouter_workers_real_time_statistics,
            "twilio.get_taskrouter_workflow": self._get_taskrouter_workflow,
            "twilio.update_taskrouter_workflow": self._update_taskrouter_workflow,
            "twilio.delete_taskrouter_workflow": self._delete_taskrouter_workflow,
            "twilio.list_taskrouter_workflows": self._list_taskrouter_workflows,
            "twilio.create_taskrouter_workflow": self._create_taskrouter_workflow,
            "twilio.get_taskrouter_workflow_cumulative_statistics": self._get_taskrouter_workflow_cumulative_statistics,
            "twilio.get_taskrouter_workflow_real_time_statistics": self._get_taskrouter_workflow_real_time_statistics,
            "twilio.get_taskrouter_workflow_statistics": self._get_taskrouter_workflow_statistics,
            "twilio.get_taskrouter_workspace": self._get_taskrouter_workspace,
            "twilio.update_taskrouter_workspace": self._update_taskrouter_workspace,
            "twilio.delete_taskrouter_workspace": self._delete_taskrouter_workspace,
            "twilio.list_taskrouter_workspaces": self._list_taskrouter_workspaces,
            "twilio.create_taskrouter_workspace": self._create_taskrouter_workspace,
            "twilio.get_taskrouter_workspace_cumulative_statistics": self._get_taskrouter_workspace_cumulative_statistics,
            "twilio.get_taskrouter_workspace_real_time_statistics": self._get_taskrouter_workspace_real_time_statistics,
            "twilio.get_taskrouter_workspace_statistics": self._get_taskrouter_workspace_statistics,
            "twilio.get_trunking_credential_list": self._get_trunking_credential_list,
            "twilio.delete_trunking_credential_list": self._delete_trunking_credential_list,
            "twilio.list_trunking_credential_lists": self._list_trunking_credential_lists,
            "twilio.create_trunking_credential_list": self._create_trunking_credential_list,
            "twilio.get_trunking_ip_access_control_list": self._get_trunking_ip_access_control_list,
            "twilio.delete_trunking_ip_access_control_list": self._delete_trunking_ip_access_control_list,
            "twilio.list_trunking_ip_access_control_lists": self._list_trunking_ip_access_control_lists,
            "twilio.create_trunking_ip_access_control_list": self._create_trunking_ip_access_control_list,
            "twilio.get_trunking_origination_url": self._get_trunking_origination_url,
            "twilio.update_trunking_origination_url": self._update_trunking_origination_url,
            "twilio.delete_trunking_origination_url": self._delete_trunking_origination_url,
            "twilio.list_trunking_origination_urls": self._list_trunking_origination_urls,
            "twilio.create_trunking_origination_url": self._create_trunking_origination_url,
            "twilio.get_trunking_phone_number": self._get_trunking_phone_number,
            "twilio.delete_trunking_phone_number": self._delete_trunking_phone_number,
            "twilio.list_trunking_phone_numbers": self._list_trunking_phone_numbers,
            "twilio.create_trunking_phone_number": self._create_trunking_phone_number,
            "twilio.get_trunking_recording": self._get_trunking_recording,
            "twilio.update_trunking_recording": self._update_trunking_recording,
            "twilio.get_trunking_trunk": self._get_trunking_trunk,
            "twilio.update_trunking_trunk": self._update_trunking_trunk,
            "twilio.delete_trunking_trunk": self._delete_trunking_trunk,
            "twilio.list_trunking_trunks": self._list_trunking_trunks,
            "twilio.create_trunking_trunk": self._create_trunking_trunk,
            "twilio.create_trusthub_a2p_brand_registration": self._create_trusthub_a2p_brand_registration,
            "twilio.create_trusthub_a2p_campaign_registration": self._create_trusthub_a2p_campaign_registration,
            "twilio.create_trusthub_compliance_inquiry": self._create_trusthub_compliance_inquiry,
            "twilio.update_trusthub_compliance_inquiry": self._update_trusthub_compliance_inquiry,
            "twilio.create_trusthub_compliance_registration": self._create_trusthub_compliance_registration,
            "twilio.update_trusthub_compliance_registration": self._update_trusthub_compliance_registration,
            "twilio.create_trusthub_compliance_tollfree_inquiry": self._create_trusthub_compliance_tollfree_inquiry,
            "twilio.list_trusthub_customer_profiles": self._list_trusthub_customer_profiles,
            "twilio.create_trusthub_customer_profile": self._create_trusthub_customer_profile,
            "twilio.get_trusthub_customer_profile": self._get_trusthub_customer_profile,
            "twilio.update_trusthub_customer_profile": self._update_trusthub_customer_profile,
            "twilio.delete_trusthub_customer_profile": self._delete_trusthub_customer_profile,
            "twilio.list_trusthub_customer_profile_channel_endpoint_assignments": self._list_trusthub_customer_profile_channel_endpoint_assignments,
            "twilio.create_trusthub_customer_profile_channel_endpoint_assignment": self._create_trusthub_customer_profile_channel_endpoint_assignment,
            "twilio.get_trusthub_customer_profile_channel_endpoint_assignment": self._get_trusthub_customer_profile_channel_endpoint_assignment,
            "twilio.delete_trusthub_customer_profile_channel_endpoint_assignment": self._delete_trusthub_customer_profile_channel_endpoint_assignment,
            "twilio.list_trusthub_customer_profile_entity_assignments": self._list_trusthub_customer_profile_entity_assignments,
            "twilio.create_trusthub_customer_profile_entity_assignment": self._create_trusthub_customer_profile_entity_assignment,
            "twilio.get_trusthub_customer_profile_entity_assignment": self._get_trusthub_customer_profile_entity_assignment,
            "twilio.delete_trusthub_customer_profile_entity_assignment": self._delete_trusthub_customer_profile_entity_assignment,
            "twilio.list_trusthub_customer_profile_evaluations": self._list_trusthub_customer_profile_evaluations,
            "twilio.create_trusthub_customer_profile_evaluation": self._create_trusthub_customer_profile_evaluation,
            "twilio.get_trusthub_customer_profile_evaluation": self._get_trusthub_customer_profile_evaluation,
            "twilio.get_trusthub_customer_profile_provisional_copy": self._get_trusthub_customer_profile_provisional_copy,
            "twilio.create_trusthub_customer_profile_provisional_copy": self._create_trusthub_customer_profile_provisional_copy,
            "twilio.list_trusthub_end_users": self._list_trusthub_end_users,
            "twilio.create_trusthub_end_user": self._create_trusthub_end_user,
            "twilio.get_trusthub_end_user": self._get_trusthub_end_user,
            "twilio.update_trusthub_end_user": self._update_trusthub_end_user,
            "twilio.delete_trusthub_end_user": self._delete_trusthub_end_user,
            "twilio.list_trusthub_end_user_types": self._list_trusthub_end_user_types,
            "twilio.get_trusthub_end_user_type": self._get_trusthub_end_user_type,
            "twilio.list_trusthub_policies": self._list_trusthub_policies,
            "twilio.get_trusthub_policy": self._get_trusthub_policy,
            "twilio.list_trusthub_supporting_documents": self._list_trusthub_supporting_documents,
            "twilio.create_trusthub_supporting_document": self._create_trusthub_supporting_document,
            "twilio.get_trusthub_supporting_document": self._get_trusthub_supporting_document,
            "twilio.update_trusthub_supporting_document": self._update_trusthub_supporting_document,
            "twilio.delete_trusthub_supporting_document": self._delete_trusthub_supporting_document,
            "twilio.list_trusthub_supporting_document_types": self._list_trusthub_supporting_document_types,
            "twilio.get_trusthub_supporting_document_type": self._get_trusthub_supporting_document_type,
            "twilio.list_trusthub_trust_products": self._list_trusthub_trust_products,
            "twilio.create_trusthub_trust_product": self._create_trusthub_trust_product,
            "twilio.get_trusthub_trust_product": self._get_trusthub_trust_product,
            "twilio.update_trusthub_trust_product": self._update_trusthub_trust_product,
            "twilio.delete_trusthub_trust_product": self._delete_trusthub_trust_product,
            "twilio.list_trusthub_trust_product_channel_endpoint_assignments": self._list_trusthub_trust_product_channel_endpoint_assignments,
            "twilio.create_trusthub_trust_product_channel_endpoint_assignment": self._create_trusthub_trust_product_channel_endpoint_assignment,
            "twilio.get_trusthub_trust_product_channel_endpoint_assignment": self._get_trusthub_trust_product_channel_endpoint_assignment,
            "twilio.delete_trusthub_trust_product_channel_endpoint_assignment": self._delete_trusthub_trust_product_channel_endpoint_assignment,
            "twilio.list_trusthub_trust_product_entity_assignments": self._list_trusthub_trust_product_entity_assignments,
            "twilio.create_trusthub_trust_product_entity_assignment": self._create_trusthub_trust_product_entity_assignment,
            "twilio.get_trusthub_trust_product_entity_assignment": self._get_trusthub_trust_product_entity_assignment,
            "twilio.delete_trusthub_trust_product_entity_assignment": self._delete_trusthub_trust_product_entity_assignment,
            "twilio.list_trusthub_trust_product_evaluations": self._list_trusthub_trust_product_evaluations,
            "twilio.create_trusthub_trust_product_evaluation": self._create_trusthub_trust_product_evaluation,
            "twilio.get_trusthub_trust_product_evaluation": self._get_trusthub_trust_product_evaluation,
            "twilio.get_trusthub_trust_product_provisional_copy": self._get_trusthub_trust_product_provisional_copy,
            "twilio.create_trusthub_trust_product_provisional_copy": self._create_trusthub_trust_product_provisional_copy,
            "twilio.get_video_composition": self._get_video_composition,
            "twilio.delete_video_composition": self._delete_video_composition,
            "twilio.list_video_compositions": self._list_video_compositions,
            "twilio.create_video_composition": self._create_video_composition,
            "twilio.get_video_composition_hook": self._get_video_composition_hook,
            "twilio.update_video_composition_hook": self._update_video_composition_hook,
            "twilio.delete_video_composition_hook": self._delete_video_composition_hook,
            "twilio.list_video_composition_hooks": self._list_video_composition_hooks,
            "twilio.create_video_composition_hook": self._create_video_composition_hook,
            "twilio.get_video_composition_settings": self._get_video_composition_settings,
            "twilio.create_video_composition_settings": self._create_video_composition_settings,
            "twilio.get_video_recording": self._get_video_recording,
            "twilio.delete_video_recording": self._delete_video_recording,
            "twilio.list_video_recordings": self._list_video_recordings,
            "twilio.get_video_recording_settings": self._get_video_recording_settings,
            "twilio.create_video_recording_settings": self._create_video_recording_settings,
            "twilio.get_video_room": self._get_video_room,
            "twilio.update_video_room": self._update_video_room,
            "twilio.list_video_rooms": self._list_video_rooms,
            "twilio.create_video_room": self._create_video_room,
            "twilio.get_video_room_participant": self._get_video_room_participant,
            "twilio.update_video_room_participant": self._update_video_room_participant,
            "twilio.list_video_room_participants": self._list_video_room_participants,
            "twilio.update_video_room_participant_anonymize": self._update_video_room_participant_anonymize,
            "twilio.get_video_room_participant_published_track": self._get_video_room_participant_published_track,
            "twilio.list_video_room_participant_published_tracks": self._list_video_room_participant_published_tracks,
            "twilio.get_video_room_participant_subscribe_rule": self._get_video_room_participant_subscribe_rule,
            "twilio.update_video_room_participant_subscribe_rule": self._update_video_room_participant_subscribe_rule,
            "twilio.get_video_room_participant_subscribed_track": self._get_video_room_participant_subscribed_track,
            "twilio.list_video_room_participant_subscribed_tracks": self._list_video_room_participant_subscribed_tracks,
            "twilio.get_video_room_recording": self._get_video_room_recording,
            "twilio.delete_video_room_recording": self._delete_video_room_recording,
            "twilio.list_video_room_recordings": self._list_video_room_recordings,
            "twilio.get_video_room_recording_rule": self._get_video_room_recording_rule,
            "twilio.update_video_room_recording_rule": self._update_video_room_recording_rule,
            "twilio.get_video_room_transcriptions": self._get_video_room_transcriptions,
            "twilio.update_video_room_transcriptions": self._update_video_room_transcriptions,
            "twilio.list_video_room_transcriptions": self._list_video_room_transcriptions,
            "twilio.create_video_room_transcriptions": self._create_video_room_transcriptions,
            "twilio.delete_voice_archived_call": self._delete_voice_archived_call,
            "twilio.list_voice_byoc_trunks": self._list_voice_byoc_trunks,
            "twilio.create_voice_byoc_trunk": self._create_voice_byoc_trunk,
            "twilio.get_voice_byoc_trunk": self._get_voice_byoc_trunk,
            "twilio.update_voice_byoc_trunk": self._update_voice_byoc_trunk,
            "twilio.delete_voice_byoc_trunk": self._delete_voice_byoc_trunk,
            "twilio.list_voice_connection_policies": self._list_voice_connection_policies,
            "twilio.create_voice_connection_policy": self._create_voice_connection_policy,
            "twilio.get_voice_connection_policy": self._get_voice_connection_policy,
            "twilio.update_voice_connection_policy": self._update_voice_connection_policy,
            "twilio.delete_voice_connection_policy": self._delete_voice_connection_policy,
            "twilio.list_voice_connection_policy_targets": self._list_voice_connection_policy_targets,
            "twilio.create_voice_connection_policy_target": self._create_voice_connection_policy_target,
            "twilio.get_voice_connection_policy_target": self._get_voice_connection_policy_target,
            "twilio.update_voice_connection_policy_target": self._update_voice_connection_policy_target,
            "twilio.delete_voice_connection_policy_target": self._delete_voice_connection_policy_target,
            "twilio.get_voice_dialing_permissions_country": self._get_voice_dialing_permissions_country,
            "twilio.list_voice_dialing_permissions_countries": self._list_voice_dialing_permissions_countries,
            "twilio.create_voice_dialing_permissions_country_bulk_update": self._create_voice_dialing_permissions_country_bulk_update,
            "twilio.list_voice_dialing_permissions_hrs_prefixes": self._list_voice_dialing_permissions_hrs_prefixes,
            "twilio.get_voice_dialing_permissions_settings": self._get_voice_dialing_permissions_settings,
            "twilio.update_voice_dialing_permissions_settings": self._update_voice_dialing_permissions_settings,
            "twilio.list_voice_ip_records": self._list_voice_ip_records,
            "twilio.create_voice_ip_record": self._create_voice_ip_record,
            "twilio.get_voice_ip_record": self._get_voice_ip_record,
            "twilio.update_voice_ip_record": self._update_voice_ip_record,
            "twilio.delete_voice_ip_record": self._delete_voice_ip_record,
            "twilio.list_voice_source_ip_mappings": self._list_voice_source_ip_mappings,
            "twilio.create_voice_source_ip_mapping": self._create_voice_source_ip_mapping,
            "twilio.get_voice_source_ip_mapping": self._get_voice_source_ip_mapping,
            "twilio.update_voice_source_ip_mapping": self._update_voice_source_ip_mapping,
            "twilio.delete_voice_source_ip_mapping": self._delete_voice_source_ip_mapping,
            "twilio.create_voice_recording_configuration": self._create_voice_recording_configuration,
            "twilio.get_voice_recording_configuration": self._get_voice_recording_configuration,
            "twilio.update_voice_recording_configuration": self._update_voice_recording_configuration,
            "twilio.delete_voice_recording_configuration": self._delete_voice_recording_configuration,
            "twilio.create_voice_transcription_configuration": self._create_voice_transcription_configuration,
            "twilio.get_voice_transcription_configuration": self._get_voice_transcription_configuration,
            "twilio.update_voice_transcription_configuration": self._update_voice_transcription_configuration,
            "twilio.delete_voice_transcription_configuration": self._delete_voice_transcription_configuration,
            "twilio.get_voice_configuration": self._get_voice_configuration,
            "twilio.update_voice_configuration": self._update_voice_configuration,
            "twilio.delete_voice_configuration": self._delete_voice_configuration,
            "twilio.create_voice_configuration": self._create_voice_configuration,
            "twilio.get_voice_default_configuration": self._get_voice_default_configuration,
            "twilio.set_voice_default_configuration": self._set_voice_default_configuration,
            "twilio.get_voice_account_default_configuration": self._get_voice_account_default_configuration,
            "twilio.create_voice_account_default_configuration": self._create_voice_account_default_configuration,
            "twilio.update_voice_account_default_configuration": self._update_voice_account_default_configuration,
            "twilio.delete_voice_account_default_configuration": self._delete_voice_account_default_configuration,
            "twilio.get_voice_account_default_recording_configuration": self._get_voice_account_default_recording_configuration,
            "twilio.create_voice_account_default_recording_configuration": self._create_voice_account_default_recording_configuration,
            "twilio.update_voice_account_default_recording_configuration": self._update_voice_account_default_recording_configuration,
            "twilio.delete_voice_account_default_recording_configuration": self._delete_voice_account_default_recording_configuration,
            "twilio.get_voice_v3_transcription": self._get_voice_v3_transcription,
            "twilio.list_voice_v3_transcriptions": self._list_voice_v3_transcriptions,
            "twilio.create_voice_v3_transcription": self._create_voice_v3_transcription,
            "twilio.list_wireless_account_usage_records": self._list_wireless_account_usage_records,
            "twilio.get_wireless_command": self._get_wireless_command,
            "twilio.delete_wireless_command": self._delete_wireless_command,
            "twilio.list_wireless_commands": self._list_wireless_commands,
            "twilio.create_wireless_command": self._create_wireless_command,
            "twilio.list_wireless_data_sessions": self._list_wireless_data_sessions,
            "twilio.list_wireless_rate_plans": self._list_wireless_rate_plans,
            "twilio.create_wireless_rate_plan": self._create_wireless_rate_plan,
            "twilio.get_wireless_rate_plan": self._get_wireless_rate_plan,
            "twilio.update_wireless_rate_plan": self._update_wireless_rate_plan,
            "twilio.delete_wireless_rate_plan": self._delete_wireless_rate_plan,
            "twilio.get_wireless_sim": self._get_wireless_sim,
            "twilio.update_wireless_sim": self._update_wireless_sim,
            "twilio.delete_wireless_sim": self._delete_wireless_sim,
            "twilio.list_wireless_sims": self._list_wireless_sims,
            "twilio.list_wireless_usage_records": self._list_wireless_usage_records,
            "twilio.list_orchestrator_configurations": self._list_orchestrator_configurations,
            "twilio.create_orchestrator_configuration": self._create_orchestrator_configuration,
            "twilio.get_orchestrator_configuration": self._get_orchestrator_configuration,
            "twilio.update_orchestrator_configuration": self._update_orchestrator_configuration,
            "twilio.patch_orchestrator_configuration": self._patch_orchestrator_configuration,
            "twilio.delete_orchestrator_configuration": self._delete_orchestrator_configuration,
            "twilio.list_orchestrator_conversations": self._list_orchestrator_conversations,
            "twilio.create_orchestrator_conversation": self._create_orchestrator_conversation,
            "twilio.get_orchestrator_conversation": self._get_orchestrator_conversation,
            "twilio.update_orchestrator_conversation": self._update_orchestrator_conversation,
            "twilio.patch_orchestrator_conversation": self._patch_orchestrator_conversation,
            "twilio.delete_orchestrator_conversation": self._delete_orchestrator_conversation,
            "twilio.create_orchestrator_conversation_action": self._create_orchestrator_conversation_action,
            "twilio.get_orchestrator_conversation_action": self._get_orchestrator_conversation_action,
            "twilio.list_orchestrator_participants": self._list_orchestrator_participants,
            "twilio.create_orchestrator_participant": self._create_orchestrator_participant,
            "twilio.get_orchestrator_participant": self._get_orchestrator_participant,
            "twilio.update_orchestrator_participant": self._update_orchestrator_participant,
            "twilio.list_orchestrator_communications": self._list_orchestrator_communications,
            "twilio.create_orchestrator_communication": self._create_orchestrator_communication,
            "twilio.get_orchestrator_communication": self._get_orchestrator_communication,
            "twilio.get_orchestrator_operation": self._get_orchestrator_operation,
            "twilio.list_intelligence_v3_configurations": self._list_intelligence_v3_configurations,
            "twilio.create_intelligence_v3_configuration": self._create_intelligence_v3_configuration,
            "twilio.get_intelligence_v3_configuration": self._get_intelligence_v3_configuration,
            "twilio.update_intelligence_v3_configuration": self._update_intelligence_v3_configuration,
            "twilio.delete_intelligence_v3_configuration": self._delete_intelligence_v3_configuration,
            "twilio.list_intelligence_v3_operators": self._list_intelligence_v3_operators,
            "twilio.create_intelligence_v3_operator": self._create_intelligence_v3_operator,
            "twilio.get_intelligence_v3_operator": self._get_intelligence_v3_operator,
            "twilio.update_intelligence_v3_operator": self._update_intelligence_v3_operator,
            "twilio.delete_intelligence_v3_operator": self._delete_intelligence_v3_operator,
            "twilio.list_intelligence_v3_operator_versions": self._list_intelligence_v3_operator_versions,
            "twilio.get_intelligence_v3_operator_version": self._get_intelligence_v3_operator_version,
            "twilio.list_intelligence_v3_operator_results": self._list_intelligence_v3_operator_results,
            "twilio.get_intelligence_v3_operator_result": self._get_intelligence_v3_operator_result,
            "twilio.delete_intelligence_v3_operator_result": self._delete_intelligence_v3_operator_result,
            "twilio.list_intelligence_v3_conversations": self._list_intelligence_v3_conversations,
            "twilio.get_intelligence_v3_conversation": self._get_intelligence_v3_conversation,
            "twilio.create_intelligence_v3_rule_execution": self._create_intelligence_v3_rule_execution,
            "twilio.get_insights_query_results": self._get_insights_query_results,
            "twilio.create_insights_query_results": self._create_insights_query_results,
            "twilio.get_insights_metadata": self._get_insights_metadata,
            "twilio.list_insights_query_jobs": self._list_insights_query_jobs,
            "twilio.create_insights_query_job": self._create_insights_query_job,
            "twilio.get_insights_query_job_status": self._get_insights_query_job_status,
            "twilio.get_insights_query_job_results": self._get_insights_query_job_results,
            "twilio.list_insights_custom_field_mappings": self._list_insights_custom_field_mappings,
            "twilio.create_insights_custom_field_mapping": self._create_insights_custom_field_mapping,
            "twilio.get_insights_custom_field_mapping": self._get_insights_custom_field_mapping,
            "twilio.patch_insights_custom_field_mapping": self._patch_insights_custom_field_mapping,
            "twilio.get_insights_custom_field_mapping_capacity": self._get_insights_custom_field_mapping_capacity,
            "twilio.list_knowledge_sources": self._list_knowledge_sources,
            "twilio.create_knowledge_source": self._create_knowledge_source,
            "twilio.search_knowledge_base": self._search_knowledge_base,
            "twilio.get_knowledge_source": self._get_knowledge_source,
            "twilio.update_knowledge_source": self._update_knowledge_source,
            "twilio.delete_knowledge_source": self._delete_knowledge_source,
            "twilio.list_knowledge_chunks": self._list_knowledge_chunks,
            "twilio.list_knowledge_bases": self._list_knowledge_bases,
            "twilio.create_knowledge_base": self._create_knowledge_base,
            "twilio.get_knowledge_base": self._get_knowledge_base,
            "twilio.update_knowledge_base": self._update_knowledge_base,
            "twilio.delete_knowledge_base": self._delete_knowledge_base,
            "twilio.get_knowledge_operation": self._get_knowledge_operation,
            "twilio.get_memory_profile": self._get_memory_profile,
            "twilio.patch_memory_profile_traits": self._patch_memory_profile_traits,
            "twilio.delete_memory_profile": self._delete_memory_profile,
            "twilio.lookup_memory_profiles": self._lookup_memory_profiles,
            "twilio.list_memory_profile_identifiers": self._list_memory_profile_identifiers,
            "twilio.create_memory_profile_identifier": self._create_memory_profile_identifier,
            "twilio.get_memory_profile_identifier": self._get_memory_profile_identifier,
            "twilio.patch_memory_profile_identifier": self._patch_memory_profile_identifier,
            "twilio.delete_memory_profile_identifier": self._delete_memory_profile_identifier,
            "twilio.recall_memory_profile": self._recall_memory_profile,
            "twilio.list_memory_profile_observations": self._list_memory_profile_observations,
            "twilio.create_memory_profile_observation": self._create_memory_profile_observation,
            "twilio.get_memory_profile_observation": self._get_memory_profile_observation,
            "twilio.patch_memory_profile_observation": self._patch_memory_profile_observation,
            "twilio.delete_memory_profile_observation": self._delete_memory_profile_observation,
            "twilio.list_memory_observation_revisions": self._list_memory_observation_revisions,
            "twilio.list_memory_profile_conversation_summaries": self._list_memory_profile_conversation_summaries,
            "twilio.create_memory_profile_conversation_summary": self._create_memory_profile_conversation_summary,
            "twilio.list_memory_profiles": self._list_memory_profiles,
            "twilio.create_memory_profile": self._create_memory_profile,
            "twilio.upsert_memory_profiles": self._upsert_memory_profiles,
            "twilio.list_memory_profile_traits": self._list_memory_profile_traits,
            "twilio.list_memory_stores": self._list_memory_stores,
            "twilio.create_memory_store": self._create_memory_store,
            "twilio.get_memory_store": self._get_memory_store,
            "twilio.patch_memory_store": self._patch_memory_store,
            "twilio.delete_memory_store": self._delete_memory_store,
            "twilio.get_memory_identity_resolution_settings": self._get_memory_identity_resolution_settings,
            "twilio.update_memory_identity_resolution_settings": self._update_memory_identity_resolution_settings,
            "twilio.list_memory_trait_groups": self._list_memory_trait_groups,
            "twilio.create_memory_trait_group": self._create_memory_trait_group,
            "twilio.get_memory_trait_group": self._get_memory_trait_group,
            "twilio.patch_memory_trait_group": self._patch_memory_trait_group,
            "twilio.delete_memory_trait_group": self._delete_memory_trait_group,
            "twilio.list_memory_data_mappings": self._list_memory_data_mappings,
            "twilio.create_memory_data_mapping": self._create_memory_data_mapping,
            "twilio.get_memory_data_mapping": self._get_memory_data_mapping,
            "twilio.patch_memory_data_mapping": self._patch_memory_data_mapping,
            "twilio.delete_memory_data_mapping": self._delete_memory_data_mapping,
            "twilio.get_memory_profile_conversation_summary": self._get_memory_profile_conversation_summary,
            "twilio.patch_memory_profile_conversation_summary": self._patch_memory_profile_conversation_summary,
            "twilio.delete_memory_profile_conversation_summary": self._delete_memory_profile_conversation_summary,
            "twilio.list_memory_profile_imports": self._list_memory_profile_imports,
            "twilio.create_memory_profile_import": self._create_memory_profile_import,
            "twilio.get_memory_profile_import": self._get_memory_profile_import,
            "twilio.get_memory_operation": self._get_memory_operation,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def _http(
        self, credentials: dict, *, base: str = API_BASE
    ) -> tuple[HTTPClient, tuple[str, str]]:
        sid = credentials.get("account_sid")
        if not sid:
            raise ExecutionError(BAD_REQUEST, "missing account_sid in credentials")
        # Two auth modes:
        #   - account_sid + auth_token (basic with sid as user)
        #   - api_key_sid + api_key_secret (basic with key sid as user, on behalf of account_sid)
        auth_user = credentials.get("api_key_sid") or sid
        auth_pass = credentials.get("api_key_secret") or credentials.get("auth_token")
        if not auth_pass:
            raise ExecutionError(BAD_REQUEST, "missing auth_token or api_key_secret")
        http = self._http_factory(base)
        return http, (auth_user, auth_pass)

    def _request(
        self,
        credentials: dict,
        method: str,
        path: str,
        *,
        base: str = API_BASE,
        query: dict | None = None,
        form: dict | None = None,
        body: dict | None = None,
        headers: dict | None = None,
        redirect: bool = False,
    ) -> dict:
        http, auth = self._http(credentials, base=base)
        kwargs: dict[str, Any] = {"auth": auth}
        if query is not None:
            kwargs["params"] = query
        if form is not None:
            kwargs["data"] = form
            kwargs["headers"] = dict(_FORM_HEADERS)
        if body is not None:
            kwargs["json"] = body
        if headers:
            kwargs["headers"] = {**kwargs.get("headers", {}), **headers}
        if redirect:
            # These endpoints answer 307 with a JSON body naming a temporary file URL.
            kwargs["allow_redirects"] = False
            kwargs["extra_ok_statuses"] = (307,)
        resp = http.request(method, path, **kwargs)
        if not resp.content:
            return {}
        return resp.json()

    # -- Messaging ------------------------------------------------------------

    def _send_sms(self, params: dict, credentials: dict) -> dict:
        return self._send_message(params, credentials, channel="sms")

    def _send_whatsapp(self, params: dict, credentials: dict) -> dict:
        return self._send_message(params, credentials, channel="whatsapp")

    def _send_message(self, params: dict, credentials: dict, *, channel: str) -> dict:
        to = _required(params, "to")
        body = _required(params, "body")
        form = self._sender_form(params, to, channel=channel)
        form["Body"] = body
        if params.get("media_urls"):
            form["MediaUrl"] = list(params["media_urls"])
        if params.get("application_sid"):
            form["ApplicationSid"] = params["application_sid"]
        if params.get("max_price") is not None:
            form["MaxPrice"] = str(params["max_price"])
        if params.get("provide_feedback") is not None:
            form["ProvideFeedback"] = "true" if params["provide_feedback"] else "false"
        if params.get("validity_period") is not None:
            form["ValidityPeriod"] = str(params["validity_period"])
        form.update(_fields(params, _SCHEDULE_FIELDS))

        http, auth = self._http(credentials)
        sid = _account_sid(credentials)
        resp = http.post(
            f"/Accounts/{sid}/Messages.json",
            data=form,
            auth=auth,
            headers=dict(_FORM_HEADERS),
        ).json()
        return {"message": _strip_message(resp)}

    def _sender_form(self, params: dict, to: str, *, channel: str) -> dict[str, Any]:
        # Sender: From or MessagingServiceSid (mutually exclusive).
        from_ = params.get("from")
        messaging_service_sid = params.get("messaging_service_sid")
        if not from_ and not messaging_service_sid:
            raise ExecutionError(
                BAD_REQUEST, "send requires either from or messaging_service_sid"
            )
        if channel == "whatsapp":
            to = _wa(to)
            if from_:
                from_ = _wa(from_)
        form: dict[str, Any] = {"To": to}
        if from_:
            form["From"] = from_
        if messaging_service_sid:
            form["MessagingServiceSid"] = messaging_service_sid
        if params.get("status_callback"):
            form["StatusCallback"] = params["status_callback"]
        return form

    def _send_content_message(self, params: dict, credentials: dict) -> dict:
        to = _required(params, "to")
        content_sid = _required(params, "content_sid")
        channel = params.get("channel", "sms")
        form = self._sender_form(params, to, channel=channel)
        form["ContentSid"] = content_sid
        variables = params.get("content_variables")
        if variables:
            form["ContentVariables"] = (
                variables if isinstance(variables, str) else json.dumps(variables)
            )
        form.update(_fields(params, _SCHEDULE_FIELDS))
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Messages.json",
            form=form,
        )
        return {"message": _strip_message(resp)}

    def _update_message(self, params: dict, credentials: dict) -> dict:
        message_sid = _sid(params, "message_sid")
        form: dict[str, Any] = {}
        if params.get("redact"):
            form["Body"] = ""
        if params.get("status"):
            form["Status"] = params["status"]
        _require_any(form, "update_message")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Messages/{message_sid}.json",
            form=form,
        )
        return {"message": _strip_message(resp)}

    def _list_messages(self, params: dict, credentials: dict) -> dict:
        http, auth = self._http(credentials)
        sid = _account_sid(credentials)
        query: dict[str, str] = {
            "PageSize": str(_clamp(params.get("page_size", 50), 1, 1000)),
        }
        if params.get("to"):
            query["To"] = params["to"]
        if params.get("from"):
            query["From"] = params["from"]
        if params.get("date_sent"):
            query["DateSent"] = params["date_sent"]
        if params.get("date_sent_after"):
            query["DateSent>"] = params["date_sent_after"]
        if params.get("date_sent_before"):
            query["DateSent<"] = params["date_sent_before"]
        if params.get("page_token"):
            query["PageToken"] = _page_token(params["page_token"])

        resp = http.get_json(f"/Accounts/{sid}/Messages.json", params=query, auth=auth)
        return {
            "messages": [_strip_message(m) for m in resp.get("messages", [])],
            "next_page_uri": resp.get("next_page_uri"),
            "next_page_token": _next_token(resp.get("next_page_uri")),
            "page": resp.get("page"),
        }

    def _get_message(self, params: dict, credentials: dict) -> dict:
        message_sid = _sid(params, "message_sid")
        http, auth = self._http(credentials)
        account_sid = _account_sid(credentials)
        resp = http.get_json(
            f"/Accounts/{account_sid}/Messages/{message_sid}.json", auth=auth
        )
        return {"message": _strip_message(resp)}

    # -- Account --------------------------------------------------------------

    def _get_account(self, params: dict, credentials: dict) -> dict:
        sid = (
            _sid(params, "account_sid")
            if params.get("account_sid")
            else _account_sid(credentials)
        )
        resp = self._request(credentials, "GET", f"/Accounts/{sid}.json")
        return {"account": _account(resp)}

    def _list_accounts(self, params: dict, credentials: dict) -> dict:
        query = _fields(params, {"friendly_name": "FriendlyName", "status": "Status"})
        resp = self._request(
            credentials, "GET", "/Accounts.json", query=_page_query(params, query)
        )
        return {
            "accounts": [_account(a) for a in resp.get("accounts") or []],
            "next_page_token": _next_token(resp.get("next_page_uri")),
        }

    def _create_subaccount(self, params: dict, credentials: dict) -> dict:
        form = _fields(params, {"friendly_name": "FriendlyName"})
        resp = self._request(credentials, "POST", "/Accounts.json", form=form)
        return {"account": _account(resp)}

    def _update_account(self, params: dict, credentials: dict) -> dict:
        sid = _sid(params, "account_sid")
        form = _fields(params, {"friendly_name": "FriendlyName", "status": "Status"})
        _require_any(form, "update_account")
        resp = self._request(credentials, "POST", f"/Accounts/{sid}.json", form=form)
        return {"account": _account(resp)}

    # -- Phone numbers --------------------------------------------------------

    def _list_phone_numbers(self, params: dict, credentials: dict) -> dict:
        http, auth = self._http(credentials)
        sid = _account_sid(credentials)
        query: dict[str, str] = {}
        if params.get("phone_number"):
            query["PhoneNumber"] = params["phone_number"]
        if params.get("friendly_name"):
            query["FriendlyName"] = params["friendly_name"]
        if params.get("page_size"):
            query["PageSize"] = str(_clamp(params["page_size"], 1, 1000))
        query.update(_fields(params, {"beta": "Beta", "origin": "Origin"}))
        if params.get("page_token"):
            query["PageToken"] = _page_token(params["page_token"])
        suffix = ""
        if params.get("number_type"):
            suffix = _PHONE_NUMBER_TYPES.get(params["number_type"], "")
            if not suffix:
                raise ExecutionError(BAD_REQUEST, "unknown number_type")
        resp = http.get_json(
            f"/Accounts/{sid}/IncomingPhoneNumbers{suffix}.json",
            params=query,
            auth=auth,
        )
        return {
            "phone_numbers": [
                {
                    "sid": n.get("sid"),
                    "phone_number": n.get("phone_number"),
                    "friendly_name": n.get("friendly_name"),
                    "capabilities": n.get("capabilities"),
                    "status": n.get("status"),
                    "voice_url": n.get("voice_url"),
                    "sms_url": n.get("sms_url"),
                }
                for n in resp.get("incoming_phone_numbers", [])
            ],
            "next_page_token": _next_token(resp.get("next_page_uri")),
        }

    def _search_available_phone_numbers(self, params: dict, credentials: dict) -> dict:
        country = str(_required(params, "country_code")).strip().upper()
        if not _COUNTRY_RE.match(country):
            raise ExecutionError(BAD_REQUEST, "country_code must be a 2-letter code")
        number_type = params.get("number_type", "local")
        segment = _AVAILABLE_NUMBER_TYPES.get(number_type)
        if not segment:
            raise ExecutionError(BAD_REQUEST, "unknown number_type")
        query = _fields(params, _AVAILABLE_NUMBER_FILTERS)
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/AvailablePhoneNumbers/"
            f"{country}/{segment}.json",
            query=_page_query(params, query),
        )
        return _page_result(resp, "available_phone_numbers", "available_phone_numbers")

    def _lookup_number(self, params: dict, credentials: dict) -> dict:
        number = _segment(params, "phone_number")
        http, auth = self._http(credentials, base=LOOKUPS_BASE)
        query: dict[str, str] = {}
        if params.get("fields"):
            query["Fields"] = ",".join(params["fields"])
        resp = http.get_json(f"/PhoneNumbers/{number}", params=query, auth=auth)
        return {
            "phone_number": resp.get("phone_number"),
            "national_format": resp.get("national_format"),
            "country_code": resp.get("country_code"),
            "caller_name": resp.get("caller_name"),
            "line_type_intelligence": resp.get("line_type_intelligence"),
            "carrier": resp.get("carrier"),
            "valid": resp.get("valid"),
            "validation_errors": resp.get("validation_errors"),
        }

    # -- Calls ----------------------------------------------------------------

    def _make_call(self, params: dict, credentials: dict) -> dict:
        to = _required(params, "to")
        from_ = _required(params, "from")
        url = params.get("url")
        twiml = params.get("twiml")
        application_sid = params.get("application_sid")
        if not (url or twiml or application_sid):
            raise ExecutionError(
                BAD_REQUEST,
                "make_call requires one of: url, twiml, application_sid",
            )

        form: dict[str, Any] = {"To": to, "From": from_}
        if url:
            form["Url"] = url
        if twiml:
            form["Twiml"] = twiml
        if application_sid:
            form["ApplicationSid"] = application_sid
        if params.get("method"):
            form["Method"] = params["method"]
        if params.get("status_callback"):
            form["StatusCallback"] = params["status_callback"]
        if params.get("status_callback_event"):
            form["StatusCallbackEvent"] = list(params["status_callback_event"])
        if params.get("record") is not None:
            form["Record"] = "true" if params["record"] else "false"
        if params.get("timeout") is not None:
            form["Timeout"] = str(params["timeout"])
        if params.get("machine_detection"):
            form["MachineDetection"] = params["machine_detection"]

        http, auth = self._http(credentials)
        sid = _account_sid(credentials)
        resp = http.post(
            f"/Accounts/{sid}/Calls.json",
            data=form,
            auth=auth,
            headers=dict(_FORM_HEADERS),
        ).json()
        return {"call": _strip_call(resp)}

    def _list_calls(self, params: dict, credentials: dict) -> dict:
        http, auth = self._http(credentials)
        sid = _account_sid(credentials)
        query: dict[str, str] = {
            "PageSize": str(_clamp(params.get("page_size", 50), 1, 1000)),
        }
        if params.get("to"):
            query["To"] = params["to"]
        if params.get("from"):
            query["From"] = params["from"]
        if params.get("status"):
            query["Status"] = params["status"]
        if params.get("start_time"):
            query["StartTime"] = params["start_time"]
        if params.get("start_time_after"):
            query["StartTime>"] = params["start_time_after"]
        if params.get("start_time_before"):
            query["StartTime<"] = params["start_time_before"]
        if params.get("end_time"):
            query["EndTime"] = params["end_time"]
        if params.get("page_token"):
            query["PageToken"] = _page_token(params["page_token"])

        resp = http.get_json(f"/Accounts/{sid}/Calls.json", params=query, auth=auth)
        return {
            "calls": [_strip_call(c) for c in resp.get("calls", [])],
            "next_page_uri": resp.get("next_page_uri"),
            "next_page_token": _next_token(resp.get("next_page_uri")),
            "page": resp.get("page"),
        }

    def _get_call(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        http, auth = self._http(credentials)
        sid = _account_sid(credentials)
        resp = http.get_json(f"/Accounts/{sid}/Calls/{call_sid}.json", auth=auth)
        return {"call": _strip_call(resp)}

    # -- Usage ----------------------------------------------------------------

    def _list_usage_records(self, params: dict, credentials: dict) -> dict:
        http, auth = self._http(credentials)
        sid = _account_sid(credentials)
        granularity = params.get("granularity")
        suffix = {
            "daily": "/Daily",
            "monthly": "/Monthly",
            "yearly": "/Yearly",
            "all_time": "/AllTime",
            "today": "/Today",
            "yesterday": "/Yesterday",
            "this_month": "/ThisMonth",
            "last_month": "/LastMonth",
        }.get(granularity, "")
        query: dict[str, str] = {
            "PageSize": str(_clamp(params.get("page_size", 50), 1, 1000)),
        }
        if params.get("category"):
            query["Category"] = params["category"]
        if params.get("start_date"):
            query["StartDate"] = params["start_date"]
        if params.get("end_date"):
            query["EndDate"] = params["end_date"]
        if params.get("include_subaccounts") is not None:
            query["IncludeSubaccounts"] = _form_value(params["include_subaccounts"])
        if params.get("page_token"):
            query["PageToken"] = _page_token(params["page_token"])

        resp = http.get_json(
            f"/Accounts/{sid}/Usage/Records{suffix}.json", params=query, auth=auth
        )
        return {
            "usage_records": [_strip_usage(u) for u in resp.get("usage_records", [])],
            "next_page_uri": resp.get("next_page_uri"),
            "next_page_token": _next_token(resp.get("next_page_uri")),
            "page": resp.get("page"),
        }

    # -- Generated resource handlers ------------------------------------------

    def _get_balance(self, params: dict, credentials: dict) -> dict:
        resp = self._request(
            credentials, "GET", f"/Accounts/{_account_sid(credentials)}/Balance.json"
        )
        return {"balance": _clean(resp)}

    def _list_addresses(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "customer_name": "CustomerName",
                    "friendly_name": "FriendlyName",
                    "emergency_enabled": "EmergencyEnabled",
                    "iso_country": "IsoCountry",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Addresses.json",
            query=query,
        )
        return _page_result(resp, "addresses", "addresses")

    def _get_address(self, params: dict, credentials: dict) -> dict:
        address_sid = _sid(params, "address_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Addresses/{address_sid}.json",
        )
        return {"address": _clean(resp)}

    def _create_address(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "customer_name": "CustomerName",
                "street": "Street",
                "city": "City",
                "region": "Region",
                "postal_code": "PostalCode",
                "iso_country": "IsoCountry",
                "friendly_name": "FriendlyName",
                "emergency_enabled": "EmergencyEnabled",
                "auto_correct_address": "AutoCorrectAddress",
                "street_secondary": "StreetSecondary",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Addresses.json",
            form=form,
        )
        return {"address": _clean(resp)}

    def _update_address(self, params: dict, credentials: dict) -> dict:
        address_sid = _sid(params, "address_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "customer_name": "CustomerName",
                "street": "Street",
                "city": "City",
                "region": "Region",
                "postal_code": "PostalCode",
                "emergency_enabled": "EmergencyEnabled",
                "auto_correct_address": "AutoCorrectAddress",
                "street_secondary": "StreetSecondary",
            },
        )
        _require_any(form, "update_address")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Addresses/{address_sid}.json",
            form=form,
        )
        return {"address": _clean(resp)}

    def _delete_address(self, params: dict, credentials: dict) -> dict:
        address_sid = _sid(params, "address_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Addresses/{address_sid}.json",
        )
        return {"deleted": True}

    def _list_address_phone_numbers(self, params: dict, credentials: dict) -> dict:
        address_sid = _sid(params, "address_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Addresses/{address_sid}/DependentPhoneNumbers.json",
            query=query,
        )
        return _page_result(resp, "dependent_phone_numbers", "address_phone_numbers")

    def _list_applications(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, _fields(params, {"friendly_name": "FriendlyName"}))
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Applications.json",
            query=query,
        )
        return _page_result(resp, "applications", "applications")

    def _get_application(self, params: dict, credentials: dict) -> dict:
        application_sid = _sid(params, "application_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Applications/{application_sid}.json",
        )
        return {"application": _clean(resp)}

    def _create_application(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "api_version": "ApiVersion",
                "voice_url": "VoiceUrl",
                "voice_method": "VoiceMethod",
                "voice_fallback_url": "VoiceFallbackUrl",
                "voice_fallback_method": "VoiceFallbackMethod",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
                "voice_caller_id_lookup": "VoiceCallerIdLookup",
                "sms_url": "SmsUrl",
                "sms_method": "SmsMethod",
                "sms_fallback_url": "SmsFallbackUrl",
                "sms_fallback_method": "SmsFallbackMethod",
                "sms_status_callback": "SmsStatusCallback",
                "message_status_callback": "MessageStatusCallback",
                "friendly_name": "FriendlyName",
                "public_application_connect_enabled": "PublicApplicationConnectEnabled",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Applications.json",
            form=form,
        )
        return {"application": _clean(resp)}

    def _update_application(self, params: dict, credentials: dict) -> dict:
        application_sid = _sid(params, "application_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "api_version": "ApiVersion",
                "voice_url": "VoiceUrl",
                "voice_method": "VoiceMethod",
                "voice_fallback_url": "VoiceFallbackUrl",
                "voice_fallback_method": "VoiceFallbackMethod",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
                "voice_caller_id_lookup": "VoiceCallerIdLookup",
                "sms_url": "SmsUrl",
                "sms_method": "SmsMethod",
                "sms_fallback_url": "SmsFallbackUrl",
                "sms_fallback_method": "SmsFallbackMethod",
                "sms_status_callback": "SmsStatusCallback",
                "message_status_callback": "MessageStatusCallback",
                "public_application_connect_enabled": "PublicApplicationConnectEnabled",
            },
        )
        _require_any(form, "update_application")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Applications/{application_sid}.json",
            form=form,
        )
        return {"application": _clean(resp)}

    def _delete_application(self, params: dict, credentials: dict) -> dict:
        application_sid = _sid(params, "application_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Applications/{application_sid}.json",
        )
        return {"deleted": True}

    def _list_authorized_connect_apps(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/AuthorizedConnectApps.json",
            query=query,
        )
        return _page_result(resp, "authorized_connect_apps", "authorized_connect_apps")

    def _get_authorized_connect_app(self, params: dict, credentials: dict) -> dict:
        connect_app_sid = _sid(params, "connect_app_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/AuthorizedConnectApps/{connect_app_sid}.json",
        )
        return {"authorized_connect_app": _clean(resp)}

    def _list_connect_apps(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/ConnectApps.json",
            query=query,
        )
        return _page_result(resp, "connect_apps", "connect_apps")

    def _get_connect_app(self, params: dict, credentials: dict) -> dict:
        connect_app_sid = _sid(params, "connect_app_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/ConnectApps/{connect_app_sid}.json",
        )
        return {"connect_app": _clean(resp)}

    def _update_connect_app(self, params: dict, credentials: dict) -> dict:
        connect_app_sid = _sid(params, "connect_app_sid")
        form = _fields(
            params,
            {
                "authorize_redirect_url": "AuthorizeRedirectUrl",
                "company_name": "CompanyName",
                "deauthorize_callback_method": "DeauthorizeCallbackMethod",
                "deauthorize_callback_url": "DeauthorizeCallbackUrl",
                "description": "Description",
                "friendly_name": "FriendlyName",
                "homepage_url": "HomepageUrl",
                "permissions": "Permissions",
            },
        )
        _require_any(form, "update_connect_app")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/ConnectApps/{connect_app_sid}.json",
            form=form,
        )
        return {"connect_app": _clean(resp)}

    def _delete_connect_app(self, params: dict, credentials: dict) -> dict:
        connect_app_sid = _sid(params, "connect_app_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/ConnectApps/{connect_app_sid}.json",
        )
        return {"deleted": True}

    def _list_available_number_countries(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/AvailablePhoneNumbers.json",
            query=query,
        )
        return _page_result(resp, "countries", "available_number_countries")

    def _get_available_number_country(self, params: dict, credentials: dict) -> dict:
        country_code = _segment(params, "country_code")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/AvailablePhoneNumbers/{country_code}.json",
        )
        return {"available_number_country": _clean(resp)}

    def _get_phone_number(self, params: dict, credentials: dict) -> dict:
        phone_number_sid = _sid(params, "phone_number_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/IncomingPhoneNumbers/{phone_number_sid}.json",
        )
        return {"phone_number": _clean(resp)}

    def _purchase_phone_number(self, params: dict, credentials: dict) -> dict:
        _require_one(params, ["phone_number", "area_code"])
        form = _fields(
            params,
            {
                "api_version": "ApiVersion",
                "friendly_name": "FriendlyName",
                "sms_application_sid": "SmsApplicationSid",
                "sms_fallback_method": "SmsFallbackMethod",
                "sms_fallback_url": "SmsFallbackUrl",
                "sms_method": "SmsMethod",
                "sms_url": "SmsUrl",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
                "voice_application_sid": "VoiceApplicationSid",
                "voice_caller_id_lookup": "VoiceCallerIdLookup",
                "voice_fallback_method": "VoiceFallbackMethod",
                "voice_fallback_url": "VoiceFallbackUrl",
                "voice_method": "VoiceMethod",
                "voice_url": "VoiceUrl",
                "emergency_status": "EmergencyStatus",
                "emergency_address_sid": "EmergencyAddressSid",
                "trunk_sid": "TrunkSid",
                "identity_sid": "IdentitySid",
                "address_sid": "AddressSid",
                "voice_receive_mode": "VoiceReceiveMode",
                "bundle_sid": "BundleSid",
                "phone_number": "PhoneNumber",
                "area_code": "AreaCode",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/IncomingPhoneNumbers.json",
            form=form,
        )
        return {"phone_number": _clean(resp)}

    def _update_phone_number(self, params: dict, credentials: dict) -> dict:
        phone_number_sid = _sid(params, "phone_number_sid")
        form = _fields(
            params,
            {
                "account_sid": "AccountSid",
                "api_version": "ApiVersion",
                "friendly_name": "FriendlyName",
                "sms_application_sid": "SmsApplicationSid",
                "sms_fallback_method": "SmsFallbackMethod",
                "sms_fallback_url": "SmsFallbackUrl",
                "sms_method": "SmsMethod",
                "sms_url": "SmsUrl",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
                "voice_application_sid": "VoiceApplicationSid",
                "voice_caller_id_lookup": "VoiceCallerIdLookup",
                "voice_fallback_method": "VoiceFallbackMethod",
                "voice_fallback_url": "VoiceFallbackUrl",
                "voice_method": "VoiceMethod",
                "voice_url": "VoiceUrl",
                "emergency_status": "EmergencyStatus",
                "emergency_address_sid": "EmergencyAddressSid",
                "trunk_sid": "TrunkSid",
                "voice_receive_mode": "VoiceReceiveMode",
                "identity_sid": "IdentitySid",
                "address_sid": "AddressSid",
                "bundle_sid": "BundleSid",
            },
        )
        _require_any(form, "update_phone_number")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/IncomingPhoneNumbers/{phone_number_sid}.json",
            form=form,
        )
        return {"phone_number": _clean(resp)}

    def _release_phone_number(self, params: dict, credentials: dict) -> dict:
        phone_number_sid = _sid(params, "phone_number_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/IncomingPhoneNumbers/{phone_number_sid}.json",
        )
        return {"deleted": True}

    def _list_phone_number_add_ons(self, params: dict, credentials: dict) -> dict:
        phone_number_sid = _sid(params, "phone_number_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/IncomingPhoneNumbers/{phone_number_sid}/AssignedAddOns.json",
            query=query,
        )
        return _page_result(resp, "assigned_add_ons", "phone_number_add_ons")

    def _get_phone_number_add_on(self, params: dict, credentials: dict) -> dict:
        phone_number_sid = _sid(params, "phone_number_sid")
        assigned_add_on_sid = _sid(params, "assigned_add_on_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/IncomingPhoneNumbers/{phone_number_sid}/AssignedAddOns/{assigned_add_on_sid}.json",
        )
        return {"phone_number_add_on": _clean(resp)}

    def _assign_phone_number_add_on(self, params: dict, credentials: dict) -> dict:
        phone_number_sid = _sid(params, "phone_number_sid")
        form = _fields(params, {"installed_add_on_sid": "InstalledAddOnSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/IncomingPhoneNumbers/{phone_number_sid}/AssignedAddOns.json",
            form=form,
        )
        return {"phone_number_add_on": _clean(resp)}

    def _remove_phone_number_add_on(self, params: dict, credentials: dict) -> dict:
        phone_number_sid = _sid(params, "phone_number_sid")
        assigned_add_on_sid = _sid(params, "assigned_add_on_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/IncomingPhoneNumbers/{phone_number_sid}/AssignedAddOns/{assigned_add_on_sid}.json",
        )
        return {"deleted": True}

    def _list_phone_number_add_on_extensions(
        self, params: dict, credentials: dict
    ) -> dict:
        phone_number_sid = _sid(params, "phone_number_sid")
        assigned_add_on_sid = _sid(params, "assigned_add_on_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/IncomingPhoneNumbers/{phone_number_sid}/AssignedAddOns/{assigned_add_on_sid}/Extensions.json",
            query=query,
        )
        return _page_result(resp, "extensions", "phone_number_add_on_extensions")

    def _get_phone_number_add_on_extension(
        self, params: dict, credentials: dict
    ) -> dict:
        phone_number_sid = _sid(params, "phone_number_sid")
        assigned_add_on_sid = _sid(params, "assigned_add_on_sid")
        extension_sid = _sid(params, "extension_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/IncomingPhoneNumbers/{phone_number_sid}/AssignedAddOns/{assigned_add_on_sid}/Extensions/{extension_sid}.json",
        )
        return {"phone_number_add_on_extension": _clean(resp)}

    def _list_short_codes(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params, {"friendly_name": "FriendlyName", "short_code": "ShortCode"}
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SMS/ShortCodes.json",
            query=query,
        )
        return _page_result(resp, "short_codes", "short_codes")

    def _get_short_code(self, params: dict, credentials: dict) -> dict:
        short_code_sid = _sid(params, "short_code_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SMS/ShortCodes/{short_code_sid}.json",
        )
        return {"short_code": _clean(resp)}

    def _update_short_code(self, params: dict, credentials: dict) -> dict:
        short_code_sid = _sid(params, "short_code_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "api_version": "ApiVersion",
                "sms_url": "SmsUrl",
                "sms_method": "SmsMethod",
                "sms_fallback_url": "SmsFallbackUrl",
                "sms_fallback_method": "SmsFallbackMethod",
            },
        )
        _require_any(form, "update_short_code")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SMS/ShortCodes/{short_code_sid}.json",
            form=form,
        )
        return {"short_code": _clean(resp)}

    def _list_outgoing_caller_ids(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params, {"phone_number": "PhoneNumber", "friendly_name": "FriendlyName"}
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/OutgoingCallerIds.json",
            query=query,
        )
        return _page_result(resp, "outgoing_caller_ids", "outgoing_caller_ids")

    def _get_outgoing_caller_id(self, params: dict, credentials: dict) -> dict:
        outgoing_caller_id_sid = _sid(params, "outgoing_caller_id_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/OutgoingCallerIds/{outgoing_caller_id_sid}.json",
        )
        return {"outgoing_caller_id": _clean(resp)}

    def _update_outgoing_caller_id(self, params: dict, credentials: dict) -> dict:
        outgoing_caller_id_sid = _sid(params, "outgoing_caller_id_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        _require_any(form, "update_outgoing_caller_id")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/OutgoingCallerIds/{outgoing_caller_id_sid}.json",
            form=form,
        )
        return {"outgoing_caller_id": _clean(resp)}

    def _delete_outgoing_caller_id(self, params: dict, credentials: dict) -> dict:
        outgoing_caller_id_sid = _sid(params, "outgoing_caller_id_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/OutgoingCallerIds/{outgoing_caller_id_sid}.json",
        )
        return {"deleted": True}

    def _create_caller_id_validation(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "phone_number": "PhoneNumber",
                "friendly_name": "FriendlyName",
                "call_delay": "CallDelay",
                "extension": "Extension",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/OutgoingCallerIds.json",
            form=form,
        )
        return {"validation_request": _clean(resp)}

    def _delete_message(self, params: dict, credentials: dict) -> dict:
        message_sid = _sid(params, "message_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Messages/{message_sid}.json",
        )
        return {"deleted": True}

    def _create_message_feedback(self, params: dict, credentials: dict) -> dict:
        message_sid = _sid(params, "message_sid")
        form = _fields(params, {"outcome": "Outcome"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Messages/{message_sid}/Feedback.json",
            form=form,
        )
        return {"feedback": _clean(resp)}

    def _list_message_media(self, params: dict, credentials: dict) -> dict:
        message_sid = _sid(params, "message_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "date_created": "DateCreated",
                    "date_created_before": "DateCreated<",
                    "date_created_after": "DateCreated>",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Messages/{message_sid}/Media.json",
            query=query,
        )
        return _page_result(resp, "media_list", "message_media")

    def _get_message_media(self, params: dict, credentials: dict) -> dict:
        message_sid = _sid(params, "message_sid")
        media_sid = _sid(params, "media_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Messages/{message_sid}/Media/{media_sid}.json",
        )
        return {"message_media": _clean(resp)}

    def _delete_message_media(self, params: dict, credentials: dict) -> dict:
        message_sid = _sid(params, "message_sid")
        media_sid = _sid(params, "media_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Messages/{message_sid}/Media/{media_sid}.json",
        )
        return {"deleted": True}

    def _update_call(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        form = _fields(
            params,
            {
                "url": "Url",
                "method": "Method",
                "status": "Status",
                "fallback_url": "FallbackUrl",
                "fallback_method": "FallbackMethod",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
                "twiml": "Twiml",
                "time_limit": "TimeLimit",
            },
        )
        _require_any(form, "update_call")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}.json",
            form=form,
        )
        return {"call": _clean(resp)}

    def _delete_call(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}.json",
        )
        return {"deleted": True}

    def _list_call_events(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Events.json",
            query=query,
        )
        return _page_result(resp, "events", "call_events")

    def _list_call_notifications(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "log": "Log",
                    "message_date": "MessageDate",
                    "message_date_before": "MessageDate<",
                    "message_date_after": "MessageDate>",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Notifications.json",
            query=query,
        )
        return _page_result(resp, "notifications", "call_notifications")

    def _get_call_notification(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        notification_sid = _sid(params, "notification_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Notifications/{notification_sid}.json",
        )
        return {"call_notification": _clean(resp)}

    def _list_call_recordings(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "date_created": "DateCreated",
                    "date_created_before": "DateCreated<",
                    "date_created_after": "DateCreated>",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Recordings.json",
            query=query,
        )
        return _page_result(resp, "recordings", "call_recordings")

    def _start_call_recording(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        form = _fields(
            params,
            {
                "recording_status_callback_event": "RecordingStatusCallbackEvent",
                "recording_status_callback": "RecordingStatusCallback",
                "recording_status_callback_method": "RecordingStatusCallbackMethod",
                "trim": "Trim",
                "recording_channels": "RecordingChannels",
                "recording_track": "RecordingTrack",
                "recording_configuration_id": "RecordingConfigurationId",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Recordings.json",
            form=form,
        )
        return {"call_recording": _clean(resp)}

    def _get_call_recording(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        recording_sid = _sid(params, "recording_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Recordings/{recording_sid}.json",
        )
        return {"call_recording": _clean(resp)}

    def _update_call_recording(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        recording_sid = _sid(params, "recording_sid")
        form = _fields(params, {"status": "Status", "pause_behavior": "PauseBehavior"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Recordings/{recording_sid}.json",
            form=form,
        )
        return {"call_recording": _clean(resp)}

    def _delete_call_recording(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        recording_sid = _sid(params, "recording_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Recordings/{recording_sid}.json",
        )
        return {"deleted": True}

    def _start_call_payment(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        form = _fields(
            params,
            {
                "idempotency_key": "IdempotencyKey",
                "status_callback": "StatusCallback",
                "bank_account_type": "BankAccountType",
                "charge_amount": "ChargeAmount",
                "currency": "Currency",
                "description": "Description",
                "input": "Input",
                "min_postal_code_length": "MinPostalCodeLength",
                "parameter": "Parameter",
                "payment_connector": "PaymentConnector",
                "payment_method": "PaymentMethod",
                "postal_code": "PostalCode",
                "security_code": "SecurityCode",
                "timeout": "Timeout",
                "token_type": "TokenType",
                "valid_card_types": "ValidCardTypes",
                "require_matching_inputs": "RequireMatchingInputs",
                "confirmation": "Confirmation",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Payments.json",
            form=form,
        )
        return {"payment": _clean(resp)}

    def _update_call_payment(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        payment_sid = _sid(params, "payment_sid")
        form = _fields(
            params,
            {
                "idempotency_key": "IdempotencyKey",
                "status_callback": "StatusCallback",
                "capture": "Capture",
                "status": "Status",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Payments/{payment_sid}.json",
            form=form,
        )
        return {"payment": _clean(resp)}

    def _start_call_transcription(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        form = _fields(
            params,
            {
                "name": "Name",
                "track": "Track",
                "status_callback_url": "StatusCallbackUrl",
                "status_callback_method": "StatusCallbackMethod",
                "inbound_track_label": "InboundTrackLabel",
                "outbound_track_label": "OutboundTrackLabel",
                "partial_results": "PartialResults",
                "language_code": "LanguageCode",
                "transcription_engine": "TranscriptionEngine",
                "profanity_filter": "ProfanityFilter",
                "speech_model": "SpeechModel",
                "hints": "Hints",
                "enable_automatic_punctuation": "EnableAutomaticPunctuation",
                "intelligence_service": "IntelligenceService",
                "conversation_configuration": "ConversationConfiguration",
                "conversation_id": "ConversationId",
                "transcription_configuration_id": "TranscriptionConfigurationId",
                "enable_provider_data": "EnableProviderData",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Transcriptions.json",
            form=form,
        )
        return {"transcription": _clean(resp)}

    def _stop_call_transcription(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        transcription_sid = _sid(params, "transcription_sid")
        form = _fields(params, {"status": "Status"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Transcriptions/{transcription_sid}.json",
            form=form,
        )
        return {"transcription": _clean(resp)}

    def _start_call_siprec(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        form = _fields(
            params,
            {
                "name": "Name",
                "connector_name": "ConnectorName",
                "track": "Track",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
            },
        )
        form.update(_numbered_parameters(params, "parameters"))
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Siprec.json",
            form=form,
        )
        return {"call_siprec": _clean(resp)}

    def _stop_call_siprec(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        siprec_sid = _sid(params, "siprec_sid")
        form = _fields(params, {"status": "Status"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Siprec/{siprec_sid}.json",
            form=form,
        )
        return {"call_siprec": _clean(resp)}

    def _start_call_stream(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        form = _fields(
            params,
            {
                "url": "Url",
                "name": "Name",
                "track": "Track",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
            },
        )
        form.update(_numbered_parameters(params, "parameters"))
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Streams.json",
            form=form,
        )
        return {"call_stream": _clean(resp)}

    def _stop_call_stream(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        stream_sid = _sid(params, "stream_sid")
        form = _fields(params, {"status": "Status"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/Streams/{stream_sid}.json",
            form=form,
        )
        return {"call_stream": _clean(resp)}

    def _send_call_user_message(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        form = _fields(
            params, {"content": "Content", "idempotency_key": "IdempotencyKey"}
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/UserDefinedMessages.json",
            form=form,
        )
        return {"call_user_message": _clean(resp)}

    def _create_call_message_subscription(
        self, params: dict, credentials: dict
    ) -> dict:
        call_sid = _sid(params, "call_sid")
        form = _fields(
            params,
            {
                "callback": "Callback",
                "idempotency_key": "IdempotencyKey",
                "method": "Method",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/UserDefinedMessageSubscriptions.json",
            form=form,
        )
        return {"call_message_subscription": _clean(resp)}

    def _delete_call_message_subscription(
        self, params: dict, credentials: dict
    ) -> dict:
        call_sid = _sid(params, "call_sid")
        user_defined_message_subscription_sid = _sid(
            params, "user_defined_message_subscription_sid"
        )
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Calls/{call_sid}/UserDefinedMessageSubscriptions/{user_defined_message_subscription_sid}.json",
        )
        return {"deleted": True}

    def _list_conferences(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "date_created": "DateCreated",
                    "date_created_before": "DateCreated<",
                    "date_created_after": "DateCreated>",
                    "date_updated": "DateUpdated",
                    "date_updated_before": "DateUpdated<",
                    "date_updated_after": "DateUpdated>",
                    "friendly_name": "FriendlyName",
                    "status": "Status",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Conferences.json",
            query=query,
        )
        return _page_result(resp, "conferences", "conferences")

    def _get_conference(self, params: dict, credentials: dict) -> dict:
        conference_sid = _sid(params, "conference_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Conferences/{conference_sid}.json",
        )
        return {"conference": _clean(resp)}

    def _update_conference(self, params: dict, credentials: dict) -> dict:
        conference_sid = _sid(params, "conference_sid")
        form = _fields(
            params,
            {
                "status": "Status",
                "announce_url": "AnnounceUrl",
                "announce_method": "AnnounceMethod",
            },
        )
        _require_any(form, "update_conference")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Conferences/{conference_sid}.json",
            form=form,
        )
        return {"conference": _clean(resp)}

    def _list_conference_recordings(self, params: dict, credentials: dict) -> dict:
        conference_sid = _sid(params, "conference_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "date_created": "DateCreated",
                    "date_created_before": "DateCreated<",
                    "date_created_after": "DateCreated>",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Conferences/{conference_sid}/Recordings.json",
            query=query,
        )
        return _page_result(resp, "recordings", "conference_recordings")

    def _get_conference_recording(self, params: dict, credentials: dict) -> dict:
        conference_sid = _sid(params, "conference_sid")
        recording_sid = _sid(params, "recording_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Conferences/{conference_sid}/Recordings/{recording_sid}.json",
        )
        return {"conference_recording": _clean(resp)}

    def _update_conference_recording(self, params: dict, credentials: dict) -> dict:
        conference_sid = _sid(params, "conference_sid")
        recording_sid = _sid(params, "recording_sid")
        form = _fields(params, {"status": "Status", "pause_behavior": "PauseBehavior"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Conferences/{conference_sid}/Recordings/{recording_sid}.json",
            form=form,
        )
        return {"conference_recording": _clean(resp)}

    def _delete_conference_recording(self, params: dict, credentials: dict) -> dict:
        conference_sid = _sid(params, "conference_sid")
        recording_sid = _sid(params, "recording_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Conferences/{conference_sid}/Recordings/{recording_sid}.json",
        )
        return {"deleted": True}

    def _list_conference_participants(self, params: dict, credentials: dict) -> dict:
        conference_sid = _sid(params, "conference_sid")
        query = _page_query(
            params,
            _fields(params, {"muted": "Muted", "hold": "Hold", "coaching": "Coaching"}),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Conferences/{conference_sid}/Participants.json",
            query=query,
        )
        return _page_result(resp, "participants", "conference_participants")

    def _get_conference_participant(self, params: dict, credentials: dict) -> dict:
        conference_sid = _sid(params, "conference_sid")
        call_sid = _sid(params, "call_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Conferences/{conference_sid}/Participants/{call_sid}.json",
        )
        return {"conference_participant": _clean(resp)}

    def _add_conference_participant(self, params: dict, credentials: dict) -> dict:
        conference_sid = _sid(params, "conference_sid")
        form = _fields(
            params,
            {
                "from": "From",
                "to": "To",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
                "status_callback_event": "StatusCallbackEvent",
                "label": "Label",
                "timeout": "Timeout",
                "record": "Record",
                "muted": "Muted",
                "beep": "Beep",
                "start_conference_on_enter": "StartConferenceOnEnter",
                "end_conference_on_exit": "EndConferenceOnExit",
                "wait_url": "WaitUrl",
                "wait_method": "WaitMethod",
                "early_media": "EarlyMedia",
                "max_participants": "MaxParticipants",
                "conference_record": "ConferenceRecord",
                "conference_trim": "ConferenceTrim",
                "conference_status_callback": "ConferenceStatusCallback",
                "conference_status_callback_method": "ConferenceStatusCallbackMethod",
                "conference_status_callback_event": "ConferenceStatusCallbackEvent",
                "recording_channels": "RecordingChannels",
                "recording_status_callback": "RecordingStatusCallback",
                "recording_status_callback_method": "RecordingStatusCallbackMethod",
                "sip_auth_username": "SipAuthUsername",
                "sip_auth_password": "SipAuthPassword",
                "region": "Region",
                "conference_recording_status_callback": "ConferenceRecordingStatusCallback",
                "conference_recording_status_callback_method": "ConferenceRecordingStatusCallbackMethod",
                "recording_status_callback_event": "RecordingStatusCallbackEvent",
                "conference_recording_status_callback_event": "ConferenceRecordingStatusCallbackEvent",
                "coaching": "Coaching",
                "call_sid_to_coach": "CallSidToCoach",
                "jitter_buffer_size": "JitterBufferSize",
                "byoc": "Byoc",
                "caller_id": "CallerId",
                "call_reason": "CallReason",
                "recording_track": "RecordingTrack",
                "recording_configuration_id": "RecordingConfigurationId",
                "time_limit": "TimeLimit",
                "machine_detection": "MachineDetection",
                "machine_detection_timeout": "MachineDetectionTimeout",
                "machine_detection_speech_threshold": "MachineDetectionSpeechThreshold",
                "machine_detection_speech_end_threshold": "MachineDetectionSpeechEndThreshold",
                "machine_detection_silence_timeout": "MachineDetectionSilenceTimeout",
                "amd_status_callback": "AmdStatusCallback",
                "amd_status_callback_method": "AmdStatusCallbackMethod",
                "trim": "Trim",
                "call_token": "CallToken",
                "passports": "Passports",
                "client_notification_url": "ClientNotificationUrl",
                "caller_display_name": "CallerDisplayName",
                "emergency_caller_position": "EmergencyCallerPosition",
                "emergency_caller_location": "EmergencyCallerLocation",
                "emergency_name": "EmergencyName",
                "emergency_address": "EmergencyAddress",
                "emergency_zip_code": "EmergencyZipCode",
                "emergency_city": "EmergencyCity",
                "emergency_state": "EmergencyState",
                "emergency_country": "EmergencyCountry",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Conferences/{conference_sid}/Participants.json",
            form=form,
        )
        return {"conference_participant": _clean(resp)}

    def _update_conference_participant(self, params: dict, credentials: dict) -> dict:
        conference_sid = _sid(params, "conference_sid")
        call_sid = _sid(params, "call_sid")
        form = _fields(
            params,
            {
                "muted": "Muted",
                "hold": "Hold",
                "hold_url": "HoldUrl",
                "hold_method": "HoldMethod",
                "announce_url": "AnnounceUrl",
                "announce_method": "AnnounceMethod",
                "wait_url": "WaitUrl",
                "wait_method": "WaitMethod",
                "beep_on_exit": "BeepOnExit",
                "end_conference_on_exit": "EndConferenceOnExit",
                "coaching": "Coaching",
                "call_sid_to_coach": "CallSidToCoach",
            },
        )
        _require_any(form, "update_conference_participant")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Conferences/{conference_sid}/Participants/{call_sid}.json",
            form=form,
        )
        return {"conference_participant": _clean(resp)}

    def _remove_conference_participant(self, params: dict, credentials: dict) -> dict:
        conference_sid = _sid(params, "conference_sid")
        call_sid = _sid(params, "call_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Conferences/{conference_sid}/Participants/{call_sid}.json",
        )
        return {"deleted": True}

    def _list_queues(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Queues.json",
            query=query,
        )
        return _page_result(resp, "queues", "queues")

    def _get_queue(self, params: dict, credentials: dict) -> dict:
        queue_sid = _sid(params, "queue_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Queues/{queue_sid}.json",
        )
        return {"queue": _clean(resp)}

    def _create_queue(self, params: dict, credentials: dict) -> dict:
        form = _fields(params, {"friendly_name": "FriendlyName", "max_size": "MaxSize"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Queues.json",
            form=form,
        )
        return {"queue": _clean(resp)}

    def _update_queue(self, params: dict, credentials: dict) -> dict:
        queue_sid = _sid(params, "queue_sid")
        form = _fields(params, {"friendly_name": "FriendlyName", "max_size": "MaxSize"})
        _require_any(form, "update_queue")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Queues/{queue_sid}.json",
            form=form,
        )
        return {"queue": _clean(resp)}

    def _delete_queue(self, params: dict, credentials: dict) -> dict:
        queue_sid = _sid(params, "queue_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Queues/{queue_sid}.json",
        )
        return {"deleted": True}

    def _list_queue_members(self, params: dict, credentials: dict) -> dict:
        queue_sid = _sid(params, "queue_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Queues/{queue_sid}/Members.json",
            query=query,
        )
        return _page_result(resp, "queue_members", "queue_members")

    def _get_queue_member(self, params: dict, credentials: dict) -> dict:
        queue_sid = _sid(params, "queue_sid")
        call_sid = _segment(params, "call_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Queues/{queue_sid}/Members/{call_sid}.json",
        )
        return {"queue_member": _clean(resp)}

    def _dequeue_queue_member(self, params: dict, credentials: dict) -> dict:
        queue_sid = _sid(params, "queue_sid")
        call_sid = _segment(params, "call_sid")
        form = _fields(params, {"url": "Url", "method": "Method"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Queues/{queue_sid}/Members/{call_sid}.json",
            form=form,
        )
        return {"queue_member": _clean(resp)}

    def _list_recordings(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "date_created": "DateCreated",
                    "date_created_before": "DateCreated<",
                    "date_created_after": "DateCreated>",
                    "call_sid": "CallSid",
                    "conference_sid": "ConferenceSid",
                    "include_soft_deleted": "IncludeSoftDeleted",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Recordings.json",
            query=query,
        )
        return _page_result(resp, "recordings", "recordings")

    def _get_recording(self, params: dict, credentials: dict) -> dict:
        recording_sid = _sid(params, "recording_sid")
        query = _fields(params, {"include_soft_deleted": "IncludeSoftDeleted"})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Recordings/{recording_sid}.json",
            query=query,
        )
        return {"recording": _clean(resp)}

    def _delete_recording(self, params: dict, credentials: dict) -> dict:
        recording_sid = _sid(params, "recording_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Recordings/{recording_sid}.json",
        )
        return {"deleted": True}

    def _list_recording_add_on_results(self, params: dict, credentials: dict) -> dict:
        recording_sid = _sid(params, "recording_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Recordings/{recording_sid}/AddOnResults.json",
            query=query,
        )
        return _page_result(resp, "add_on_results", "recording_add_on_results")

    def _get_recording_add_on_result(self, params: dict, credentials: dict) -> dict:
        recording_sid = _sid(params, "recording_sid")
        add_on_result_sid = _sid(params, "add_on_result_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Recordings/{recording_sid}/AddOnResults/{add_on_result_sid}.json",
        )
        return {"recording_add_on_result": _clean(resp)}

    def _delete_recording_add_on_result(self, params: dict, credentials: dict) -> dict:
        recording_sid = _sid(params, "recording_sid")
        add_on_result_sid = _sid(params, "add_on_result_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Recordings/{recording_sid}/AddOnResults/{add_on_result_sid}.json",
        )
        return {"deleted": True}

    def _list_recording_add_on_payloads(self, params: dict, credentials: dict) -> dict:
        recording_sid = _sid(params, "recording_sid")
        add_on_result_sid = _sid(params, "add_on_result_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Recordings/{recording_sid}/AddOnResults/{add_on_result_sid}/Payloads.json",
            query=query,
        )
        return _page_result(resp, "payloads", "recording_add_on_payloads")

    def _get_recording_add_on_payload(self, params: dict, credentials: dict) -> dict:
        recording_sid = _sid(params, "recording_sid")
        add_on_result_sid = _sid(params, "add_on_result_sid")
        payload_sid = _sid(params, "payload_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Recordings/{recording_sid}/AddOnResults/{add_on_result_sid}/Payloads/{payload_sid}.json",
        )
        return {"recording_add_on_payload": _clean(resp)}

    def _delete_recording_add_on_payload(self, params: dict, credentials: dict) -> dict:
        recording_sid = _sid(params, "recording_sid")
        add_on_result_sid = _sid(params, "add_on_result_sid")
        payload_sid = _sid(params, "payload_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Recordings/{recording_sid}/AddOnResults/{add_on_result_sid}/Payloads/{payload_sid}.json",
        )
        return {"deleted": True}

    def _get_recording_add_on_payload_data(
        self, params: dict, credentials: dict
    ) -> dict:
        recording_sid = _sid(params, "recording_sid")
        add_on_result_sid = _sid(params, "add_on_result_sid")
        payload_sid = _sid(params, "payload_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Recordings/{recording_sid}/AddOnResults/{add_on_result_sid}/Payloads/{payload_sid}/Data.json",
            redirect=True,
        )
        return {"data": _clean(resp)}

    def _list_recording_transcriptions(self, params: dict, credentials: dict) -> dict:
        recording_sid = _sid(params, "recording_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Recordings/{recording_sid}/Transcriptions.json",
            query=query,
        )
        return _page_result(resp, "transcriptions", "recording_transcriptions")

    def _get_recording_transcription(self, params: dict, credentials: dict) -> dict:
        recording_sid = _sid(params, "recording_sid")
        transcription_sid = _sid(params, "transcription_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Recordings/{recording_sid}/Transcriptions/{transcription_sid}.json",
        )
        return {"recording_transcription": _clean(resp)}

    def _delete_recording_transcription(self, params: dict, credentials: dict) -> dict:
        recording_sid = _sid(params, "recording_sid")
        transcription_sid = _sid(params, "transcription_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Recordings/{recording_sid}/Transcriptions/{transcription_sid}.json",
        )
        return {"deleted": True}

    def _list_transcriptions(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Transcriptions.json",
            query=query,
        )
        return _page_result(resp, "transcriptions", "transcriptions")

    def _get_transcription(self, params: dict, credentials: dict) -> dict:
        transcription_sid = _sid(params, "transcription_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Transcriptions/{transcription_sid}.json",
        )
        return {"transcription": _clean(resp)}

    def _delete_transcription(self, params: dict, credentials: dict) -> dict:
        transcription_sid = _sid(params, "transcription_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Transcriptions/{transcription_sid}.json",
        )
        return {"deleted": True}

    def _list_notifications(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "log": "Log",
                    "message_date": "MessageDate",
                    "message_date_before": "MessageDate<",
                    "message_date_after": "MessageDate>",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Notifications.json",
            query=query,
        )
        return _page_result(resp, "notifications", "notifications")

    def _get_notification(self, params: dict, credentials: dict) -> dict:
        notification_sid = _sid(params, "notification_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Notifications/{notification_sid}.json",
        )
        return {"notification": _clean(resp)}

    def _list_api_keys(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Keys.json",
            query=query,
        )
        return _page_result(resp, "keys", "api_keys")

    def _get_api_key(self, params: dict, credentials: dict) -> dict:
        key_sid = _sid(params, "key_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Keys/{key_sid}.json",
        )
        return {"api_key": _clean(resp)}

    def _update_api_key(self, params: dict, credentials: dict) -> dict:
        key_sid = _sid(params, "key_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        _require_any(form, "update_api_key")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Keys/{key_sid}.json",
            form=form,
        )
        return {"api_key": _clean(resp)}

    def _delete_api_key(self, params: dict, credentials: dict) -> dict:
        key_sid = _sid(params, "key_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Keys/{key_sid}.json",
        )
        return {"deleted": True}

    def _list_signing_keys(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SigningKeys.json",
            query=query,
        )
        return _page_result(resp, "signing_keys", "signing_keys")

    def _get_signing_key(self, params: dict, credentials: dict) -> dict:
        signing_key_sid = _sid(params, "signing_key_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SigningKeys/{signing_key_sid}.json",
        )
        return {"signing_key": _clean(resp)}

    def _update_signing_key(self, params: dict, credentials: dict) -> dict:
        signing_key_sid = _sid(params, "signing_key_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        _require_any(form, "update_signing_key")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SigningKeys/{signing_key_sid}.json",
            form=form,
        )
        return {"signing_key": _clean(resp)}

    def _delete_signing_key(self, params: dict, credentials: dict) -> dict:
        signing_key_sid = _sid(params, "signing_key_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/SigningKeys/{signing_key_sid}.json",
        )
        return {"deleted": True}

    def _list_usage_triggers(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "recurring": "Recurring",
                    "trigger_by": "TriggerBy",
                    "usage_category": "UsageCategory",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Usage/Triggers.json",
            query=query,
        )
        return _page_result(resp, "usage_triggers", "usage_triggers")

    def _get_usage_trigger(self, params: dict, credentials: dict) -> dict:
        usage_trigger_sid = _sid(params, "usage_trigger_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/Usage/Triggers/{usage_trigger_sid}.json",
        )
        return {"usage_trigger": _clean(resp)}

    def _create_usage_trigger(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "callback_url": "CallbackUrl",
                "trigger_value": "TriggerValue",
                "usage_category": "UsageCategory",
                "callback_method": "CallbackMethod",
                "friendly_name": "FriendlyName",
                "recurring": "Recurring",
                "trigger_by": "TriggerBy",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Usage/Triggers.json",
            form=form,
        )
        return {"usage_trigger": _clean(resp)}

    def _update_usage_trigger(self, params: dict, credentials: dict) -> dict:
        usage_trigger_sid = _sid(params, "usage_trigger_sid")
        form = _fields(
            params,
            {
                "callback_method": "CallbackMethod",
                "callback_url": "CallbackUrl",
                "friendly_name": "FriendlyName",
            },
        )
        _require_any(form, "update_usage_trigger")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/Usage/Triggers/{usage_trigger_sid}.json",
            form=form,
        )
        return {"usage_trigger": _clean(resp)}

    def _delete_usage_trigger(self, params: dict, credentials: dict) -> dict:
        usage_trigger_sid = _sid(params, "usage_trigger_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/Usage/Triggers/{usage_trigger_sid}.json",
        )
        return {"deleted": True}

    def _list_sip_domains(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains.json",
            query=query,
        )
        return _page_result(resp, "domains", "sip_domains")

    def _get_sip_domain(self, params: dict, credentials: dict) -> dict:
        domain_sid = _sid(params, "domain_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}.json",
        )
        return {"sip_domain": _clean(resp)}

    def _create_sip_domain(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "domain_name": "DomainName",
                "friendly_name": "FriendlyName",
                "voice_url": "VoiceUrl",
                "voice_method": "VoiceMethod",
                "voice_fallback_url": "VoiceFallbackUrl",
                "voice_fallback_method": "VoiceFallbackMethod",
                "voice_status_callback_url": "VoiceStatusCallbackUrl",
                "voice_status_callback_method": "VoiceStatusCallbackMethod",
                "sip_registration": "SipRegistration",
                "emergency_calling_enabled": "EmergencyCallingEnabled",
                "secure": "Secure",
                "byoc_trunk_sid": "ByocTrunkSid",
                "emergency_caller_sid": "EmergencyCallerSid",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains.json",
            form=form,
        )
        return {"sip_domain": _clean(resp)}

    def _update_sip_domain(self, params: dict, credentials: dict) -> dict:
        domain_sid = _sid(params, "domain_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "voice_fallback_method": "VoiceFallbackMethod",
                "voice_fallback_url": "VoiceFallbackUrl",
                "voice_method": "VoiceMethod",
                "voice_status_callback_method": "VoiceStatusCallbackMethod",
                "voice_status_callback_url": "VoiceStatusCallbackUrl",
                "voice_url": "VoiceUrl",
                "sip_registration": "SipRegistration",
                "domain_name": "DomainName",
                "emergency_calling_enabled": "EmergencyCallingEnabled",
                "secure": "Secure",
                "byoc_trunk_sid": "ByocTrunkSid",
                "emergency_caller_sid": "EmergencyCallerSid",
            },
        )
        _require_any(form, "update_sip_domain")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}.json",
            form=form,
        )
        return {"sip_domain": _clean(resp)}

    def _delete_sip_domain(self, params: dict, credentials: dict) -> dict:
        domain_sid = _sid(params, "domain_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}.json",
        )
        return {"deleted": True}

    def _list_sip_credential_lists(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/CredentialLists.json",
            query=query,
        )
        return _page_result(resp, "credential_lists", "sip_credential_lists")

    def _get_sip_credential_list(self, params: dict, credentials: dict) -> dict:
        credential_list_sid = _sid(params, "credential_list_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/CredentialLists/{credential_list_sid}.json",
        )
        return {"sip_credential_list": _clean(resp)}

    def _create_sip_credential_list(self, params: dict, credentials: dict) -> dict:
        form = _fields(params, {"friendly_name": "FriendlyName"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/CredentialLists.json",
            form=form,
        )
        return {"sip_credential_list": _clean(resp)}

    def _update_sip_credential_list(self, params: dict, credentials: dict) -> dict:
        credential_list_sid = _sid(params, "credential_list_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/CredentialLists/{credential_list_sid}.json",
            form=form,
        )
        return {"sip_credential_list": _clean(resp)}

    def _delete_sip_credential_list(self, params: dict, credentials: dict) -> dict:
        credential_list_sid = _sid(params, "credential_list_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/SIP/CredentialLists/{credential_list_sid}.json",
        )
        return {"deleted": True}

    def _list_sip_credentials(self, params: dict, credentials: dict) -> dict:
        credential_list_sid = _sid(params, "credential_list_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/CredentialLists/{credential_list_sid}/Credentials.json",
            query=query,
        )
        return _page_result(resp, "credentials", "sip_credentials")

    def _get_sip_credential(self, params: dict, credentials: dict) -> dict:
        credential_list_sid = _sid(params, "credential_list_sid")
        credential_sid = _sid(params, "credential_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/CredentialLists/{credential_list_sid}/Credentials/{credential_sid}.json",
        )
        return {"sip_credential": _clean(resp)}

    def _create_sip_credential(self, params: dict, credentials: dict) -> dict:
        credential_list_sid = _sid(params, "credential_list_sid")
        form = _fields(params, {"username": "Username", "password": "Password"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/CredentialLists/{credential_list_sid}/Credentials.json",
            form=form,
        )
        return {"sip_credential": _clean(resp)}

    def _update_sip_credential(self, params: dict, credentials: dict) -> dict:
        credential_list_sid = _sid(params, "credential_list_sid")
        credential_sid = _sid(params, "credential_sid")
        form = _fields(params, {"password": "Password"})
        _require_any(form, "update_sip_credential")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/CredentialLists/{credential_list_sid}/Credentials/{credential_sid}.json",
            form=form,
        )
        return {"sip_credential": _clean(resp)}

    def _delete_sip_credential(self, params: dict, credentials: dict) -> dict:
        credential_list_sid = _sid(params, "credential_list_sid")
        credential_sid = _sid(params, "credential_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/SIP/CredentialLists/{credential_list_sid}/Credentials/{credential_sid}.json",
        )
        return {"deleted": True}

    def _list_sip_ip_access_control_lists(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/IpAccessControlLists.json",
            query=query,
        )
        return _page_result(
            resp, "ip_access_control_lists", "sip_ip_access_control_lists"
        )

    def _get_sip_ip_access_control_list(self, params: dict, credentials: dict) -> dict:
        ip_access_control_list_sid = _sid(params, "ip_access_control_list_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/IpAccessControlLists/{ip_access_control_list_sid}.json",
        )
        return {"sip_ip_access_control_list": _clean(resp)}

    def _create_sip_ip_access_control_list(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(params, {"friendly_name": "FriendlyName"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/IpAccessControlLists.json",
            form=form,
        )
        return {"sip_ip_access_control_list": _clean(resp)}

    def _update_sip_ip_access_control_list(
        self, params: dict, credentials: dict
    ) -> dict:
        ip_access_control_list_sid = _sid(params, "ip_access_control_list_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/IpAccessControlLists/{ip_access_control_list_sid}.json",
            form=form,
        )
        return {"sip_ip_access_control_list": _clean(resp)}

    def _delete_sip_ip_access_control_list(
        self, params: dict, credentials: dict
    ) -> dict:
        ip_access_control_list_sid = _sid(params, "ip_access_control_list_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/SIP/IpAccessControlLists/{ip_access_control_list_sid}.json",
        )
        return {"deleted": True}

    def _list_sip_ip_addresses(self, params: dict, credentials: dict) -> dict:
        ip_access_control_list_sid = _sid(params, "ip_access_control_list_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/IpAccessControlLists/{ip_access_control_list_sid}/IpAddresses.json",
            query=query,
        )
        return _page_result(resp, "ip_addresses", "sip_ip_addresses")

    def _get_sip_ip_address(self, params: dict, credentials: dict) -> dict:
        ip_access_control_list_sid = _sid(params, "ip_access_control_list_sid")
        ip_address_sid = _sid(params, "ip_address_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/IpAccessControlLists/{ip_access_control_list_sid}/IpAddresses/{ip_address_sid}.json",
        )
        return {"sip_ip_address": _clean(resp)}

    def _create_sip_ip_address(self, params: dict, credentials: dict) -> dict:
        ip_access_control_list_sid = _sid(params, "ip_access_control_list_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "ip_address": "IpAddress",
                "cidr_prefix_length": "CidrPrefixLength",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/IpAccessControlLists/{ip_access_control_list_sid}/IpAddresses.json",
            form=form,
        )
        return {"sip_ip_address": _clean(resp)}

    def _update_sip_ip_address(self, params: dict, credentials: dict) -> dict:
        ip_access_control_list_sid = _sid(params, "ip_access_control_list_sid")
        ip_address_sid = _sid(params, "ip_address_sid")
        form = _fields(
            params,
            {
                "ip_address": "IpAddress",
                "friendly_name": "FriendlyName",
                "cidr_prefix_length": "CidrPrefixLength",
            },
        )
        _require_any(form, "update_sip_ip_address")
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/IpAccessControlLists/{ip_access_control_list_sid}/IpAddresses/{ip_address_sid}.json",
            form=form,
        )
        return {"sip_ip_address": _clean(resp)}

    def _delete_sip_ip_address(self, params: dict, credentials: dict) -> dict:
        ip_access_control_list_sid = _sid(params, "ip_access_control_list_sid")
        ip_address_sid = _sid(params, "ip_address_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/SIP/IpAccessControlLists/{ip_access_control_list_sid}/IpAddresses/{ip_address_sid}.json",
        )
        return {"deleted": True}

    def _list_sip_domain_credential_list_mappings(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/CredentialListMappings.json",
            query=query,
        )
        return _page_result(
            resp, "credential_list_mappings", "sip_domain_credential_list_mappings"
        )

    def _get_sip_domain_credential_list_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        mapping_sid = _sid(params, "mapping_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/CredentialListMappings/{mapping_sid}.json",
        )
        return {"sip_domain_credential_list_mapping": _clean(resp)}

    def _create_sip_domain_credential_list_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        form = _fields(params, {"credential_list_sid": "CredentialListSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/CredentialListMappings.json",
            form=form,
        )
        return {"sip_domain_credential_list_mapping": _clean(resp)}

    def _delete_sip_domain_credential_list_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        mapping_sid = _sid(params, "mapping_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/CredentialListMappings/{mapping_sid}.json",
        )
        return {"deleted": True}

    def _list_sip_domain_ip_acl_mappings(self, params: dict, credentials: dict) -> dict:
        domain_sid = _sid(params, "domain_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/IpAccessControlListMappings.json",
            query=query,
        )
        return _page_result(
            resp, "ip_access_control_list_mappings", "sip_domain_ip_acl_mappings"
        )

    def _get_sip_domain_ip_acl_mapping(self, params: dict, credentials: dict) -> dict:
        domain_sid = _sid(params, "domain_sid")
        mapping_sid = _sid(params, "mapping_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/IpAccessControlListMappings/{mapping_sid}.json",
        )
        return {"sip_domain_ip_acl_mapping": _clean(resp)}

    def _create_sip_domain_ip_acl_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        form = _fields(params, {"ip_access_control_list_sid": "IpAccessControlListSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/IpAccessControlListMappings.json",
            form=form,
        )
        return {"sip_domain_ip_acl_mapping": _clean(resp)}

    def _delete_sip_domain_ip_acl_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        mapping_sid = _sid(params, "mapping_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/IpAccessControlListMappings/{mapping_sid}.json",
        )
        return {"deleted": True}

    def _list_sip_call_auth_credential_list_mappings(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/Auth/Calls/CredentialListMappings.json",
            query=query,
        )
        return _page_result(resp, "contents", "sip_call_auth_credential_list_mappings")

    def _get_sip_call_auth_credential_list_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        mapping_sid = _sid(params, "mapping_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/Auth/Calls/CredentialListMappings/{mapping_sid}.json",
        )
        return {"sip_call_auth_credential_list_mapping": _clean(resp)}

    def _create_sip_call_auth_credential_list_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        form = _fields(params, {"credential_list_sid": "CredentialListSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/Auth/Calls/CredentialListMappings.json",
            form=form,
        )
        return {"sip_call_auth_credential_list_mapping": _clean(resp)}

    def _delete_sip_call_auth_credential_list_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        mapping_sid = _sid(params, "mapping_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/Auth/Calls/CredentialListMappings/{mapping_sid}.json",
        )
        return {"deleted": True}

    def _list_sip_call_auth_ip_acl_mappings(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/Auth/Calls/IpAccessControlListMappings.json",
            query=query,
        )
        return _page_result(resp, "contents", "sip_call_auth_ip_acl_mappings")

    def _get_sip_call_auth_ip_acl_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        mapping_sid = _sid(params, "mapping_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/Auth/Calls/IpAccessControlListMappings/{mapping_sid}.json",
        )
        return {"sip_call_auth_ip_acl_mapping": _clean(resp)}

    def _create_sip_call_auth_ip_acl_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        form = _fields(params, {"ip_access_control_list_sid": "IpAccessControlListSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/Auth/Calls/IpAccessControlListMappings.json",
            form=form,
        )
        return {"sip_call_auth_ip_acl_mapping": _clean(resp)}

    def _delete_sip_call_auth_ip_acl_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        mapping_sid = _sid(params, "mapping_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/Auth/Calls/IpAccessControlListMappings/{mapping_sid}.json",
        )
        return {"deleted": True}

    def _list_sip_registration_auth_credential_list_mappings(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/Auth/Registrations/CredentialListMappings.json",
            query=query,
        )
        return _page_result(
            resp, "contents", "sip_registration_auth_credential_list_mappings"
        )

    def _get_sip_registration_auth_credential_list_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        mapping_sid = _sid(params, "mapping_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/Auth/Registrations/CredentialListMappings/{mapping_sid}.json",
        )
        return {"sip_registration_auth_credential_list_mapping": _clean(resp)}

    def _create_sip_registration_auth_credential_list_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        form = _fields(params, {"credential_list_sid": "CredentialListSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/Auth/Registrations/CredentialListMappings.json",
            form=form,
        )
        return {"sip_registration_auth_credential_list_mapping": _clean(resp)}

    def _delete_sip_registration_auth_credential_list_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        mapping_sid = _sid(params, "mapping_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Accounts/{_account_sid(credentials)}/SIP/Domains/{domain_sid}/Auth/Registrations/CredentialListMappings/{mapping_sid}.json",
        )
        return {"deleted": True}

    def _list_verify_services(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/Services", base=VERIFY_BASE, query=query
        )
        return _page_result(resp, "services", "verify_services")

    def _get_verify_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        resp = self._request(
            credentials, "GET", f"/Services/{service_sid}", base=VERIFY_BASE
        )
        return {"verify_service": _clean(resp)}

    def _create_verify_service(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "code_length": "CodeLength",
                "lookup_enabled": "LookupEnabled",
                "skip_sms_to_landlines": "SkipSmsToLandlines",
                "dtmf_input_required": "DtmfInputRequired",
                "tts_name": "TtsName",
                "psd2_enabled": "Psd2Enabled",
                "do_not_share_warning_enabled": "DoNotShareWarningEnabled",
                "custom_code_enabled": "CustomCodeEnabled",
                "push_include_date": "Push.IncludeDate",
                "push_apn_credential_sid": "Push.ApnCredentialSid",
                "push_fcm_credential_sid": "Push.FcmCredentialSid",
                "totp_issuer": "Totp.Issuer",
                "totp_time_step": "Totp.TimeStep",
                "totp_code_length": "Totp.CodeLength",
                "totp_skew": "Totp.Skew",
                "default_template_sid": "DefaultTemplateSid",
                "whatsapp_msg_service_sid": "Whatsapp.MsgServiceSid",
                "whatsapp_from": "Whatsapp.From",
                "passkeys_relying_party_id": "Passkeys.RelyingParty.Id",
                "passkeys_relying_party_name": "Passkeys.RelyingParty.Name",
                "passkeys_relying_party_origins": "Passkeys.RelyingParty.Origins",
                "passkeys_authenticator_attachment": "Passkeys.AuthenticatorAttachment",
                "passkeys_discoverable_credentials": "Passkeys.DiscoverableCredentials",
                "passkeys_user_verification": "Passkeys.UserVerification",
                "verify_event_subscription_enabled": "VerifyEventSubscriptionEnabled",
            },
        )
        resp = self._request(
            credentials, "POST", "/Services", base=VERIFY_BASE, form=form
        )
        return {"verify_service": _clean(resp)}

    def _update_verify_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "code_length": "CodeLength",
                "lookup_enabled": "LookupEnabled",
                "skip_sms_to_landlines": "SkipSmsToLandlines",
                "dtmf_input_required": "DtmfInputRequired",
                "tts_name": "TtsName",
                "psd2_enabled": "Psd2Enabled",
                "do_not_share_warning_enabled": "DoNotShareWarningEnabled",
                "custom_code_enabled": "CustomCodeEnabled",
                "push_include_date": "Push.IncludeDate",
                "push_apn_credential_sid": "Push.ApnCredentialSid",
                "push_fcm_credential_sid": "Push.FcmCredentialSid",
                "totp_issuer": "Totp.Issuer",
                "totp_time_step": "Totp.TimeStep",
                "totp_code_length": "Totp.CodeLength",
                "totp_skew": "Totp.Skew",
                "default_template_sid": "DefaultTemplateSid",
                "whatsapp_msg_service_sid": "Whatsapp.MsgServiceSid",
                "whatsapp_from": "Whatsapp.From",
                "passkeys_relying_party_id": "Passkeys.RelyingParty.Id",
                "passkeys_relying_party_name": "Passkeys.RelyingParty.Name",
                "passkeys_relying_party_origins": "Passkeys.RelyingParty.Origins",
                "passkeys_authenticator_attachment": "Passkeys.AuthenticatorAttachment",
                "passkeys_discoverable_credentials": "Passkeys.DiscoverableCredentials",
                "passkeys_user_verification": "Passkeys.UserVerification",
                "verify_event_subscription_enabled": "VerifyEventSubscriptionEnabled",
            },
        )
        _require_any(form, "update_verify_service")
        resp = self._request(
            credentials, "POST", f"/Services/{service_sid}", base=VERIFY_BASE, form=form
        )
        return {"verify_service": _clean(resp)}

    def _delete_verify_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        self._request(
            credentials, "DELETE", f"/Services/{service_sid}", base=VERIFY_BASE
        )
        return {"deleted": True}

    def _start_verification(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {
                "to": "To",
                "channel": "Channel",
                "custom_friendly_name": "CustomFriendlyName",
                "send_digits": "SendDigits",
                "locale": "Locale",
                "custom_code": "CustomCode",
                "amount": "Amount",
                "payee": "Payee",
                "rate_limits": "RateLimits",
                "channel_configuration": "ChannelConfiguration",
                "app_hash": "AppHash",
                "template_sid": "TemplateSid",
                "template_custom_substitutions": "TemplateCustomSubstitutions",
                "templates": "Templates",
                "device_ip": "DeviceIp",
                "enable_sna_client_token": "EnableSnaClientToken",
                "risk_check": "RiskCheck",
                "tags": "Tags",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Verifications",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verification": _clean(resp)}

    def _get_verification(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        verification_sid = _sid(params, "verification_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Verifications/{verification_sid}",
            base=VERIFY_BASE,
        )
        return {"verification": _clean(resp)}

    def _update_verification(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        verification_sid = _sid(params, "verification_sid")
        form = _fields(params, {"status": "Status"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Verifications/{verification_sid}",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verification": _clean(resp)}

    def _check_verification(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        _require_one(params, ["to", "verification_sid"])
        form = _fields(
            params,
            {
                "code": "Code",
                "to": "To",
                "verification_sid": "VerificationSid",
                "amount": "Amount",
                "payee": "Payee",
                "sna_client_token": "SnaClientToken",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/VerificationCheck",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verification_check": _clean(resp)}

    def _list_verification_attempts(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "date_created_after": "DateCreatedAfter",
                    "date_created_before": "DateCreatedBefore",
                    "channel_data_to": "ChannelData.To",
                    "country": "Country",
                    "channel": "Channel",
                    "verify_service_sid": "VerifyServiceSid",
                    "verification_sid": "VerificationSid",
                    "status": "Status",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/Attempts", base=VERIFY_BASE, query=query
        )
        return _page_result(resp, "attempts", "verification_attempts")

    def _get_verification_attempt(self, params: dict, credentials: dict) -> dict:
        attempt_sid = _sid(params, "attempt_sid")
        resp = self._request(
            credentials, "GET", f"/Attempts/{attempt_sid}", base=VERIFY_BASE
        )
        return {"verification_attempt": _clean(resp)}

    def _get_verification_attempts_summary(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _fields(
            params,
            {
                "verify_service_sid": "VerifyServiceSid",
                "date_created_after": "DateCreatedAfter",
                "date_created_before": "DateCreatedBefore",
                "country": "Country",
                "channel": "Channel",
                "destination_prefix": "DestinationPrefix",
            },
        )
        resp = self._request(
            credentials, "GET", "/Attempts/Summary", base=VERIFY_BASE, query=query
        )
        return {"summary": _clean(resp)}

    def _list_verification_templates(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, _fields(params, {"friendly_name": "FriendlyName"}))
        resp = self._request(
            credentials, "GET", "/Templates", base=VERIFY_BASE, query=query
        )
        return _page_result(resp, "templates", "verification_templates")

    def _get_verify_form(self, params: dict, credentials: dict) -> dict:
        form_type = _segment(params, "form_type")
        resp = self._request(
            credentials, "GET", f"/Forms/{form_type}", base=VERIFY_BASE
        )
        return {"form": _clean(resp)}

    def _list_verify_messaging_configurations(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/MessagingConfigurations",
            base=VERIFY_BASE,
            query=query,
        )
        return _page_result(
            resp, "messaging_configurations", "verify_messaging_configurations"
        )

    def _get_verify_messaging_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        country = _segment(params, "country")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/MessagingConfigurations/{country}",
            base=VERIFY_BASE,
        )
        return {"verify_messaging_configuration": _clean(resp)}

    def _create_verify_messaging_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {"country": "Country", "messaging_service_sid": "MessagingServiceSid"},
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/MessagingConfigurations",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verify_messaging_configuration": _clean(resp)}

    def _update_verify_messaging_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        country = _segment(params, "country")
        form = _fields(params, {"messaging_service_sid": "MessagingServiceSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/MessagingConfigurations/{country}",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verify_messaging_configuration": _clean(resp)}

    def _delete_verify_messaging_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        country = _segment(params, "country")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/MessagingConfigurations/{country}",
            base=VERIFY_BASE,
        )
        return {"deleted": True}

    def _list_verify_rate_limits(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/RateLimits",
            base=VERIFY_BASE,
            query=query,
        )
        return _page_result(resp, "rate_limits", "verify_rate_limits")

    def _get_verify_rate_limit(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        rate_limit_sid = _sid(params, "rate_limit_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/RateLimits/{rate_limit_sid}",
            base=VERIFY_BASE,
        )
        return {"verify_rate_limit": _clean(resp)}

    def _create_verify_rate_limit(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params, {"unique_name": "UniqueName", "description": "Description"}
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/RateLimits",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verify_rate_limit": _clean(resp)}

    def _update_verify_rate_limit(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        rate_limit_sid = _sid(params, "rate_limit_sid")
        form = _fields(params, {"description": "Description"})
        _require_any(form, "update_verify_rate_limit")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/RateLimits/{rate_limit_sid}",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verify_rate_limit": _clean(resp)}

    def _delete_verify_rate_limit(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        rate_limit_sid = _sid(params, "rate_limit_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/RateLimits/{rate_limit_sid}",
            base=VERIFY_BASE,
        )
        return {"deleted": True}

    def _list_verify_rate_limit_buckets(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        rate_limit_sid = _sid(params, "rate_limit_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/RateLimits/{rate_limit_sid}/Buckets",
            base=VERIFY_BASE,
            query=query,
        )
        return _page_result(resp, "buckets", "verify_rate_limit_buckets")

    def _get_verify_rate_limit_bucket(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        rate_limit_sid = _sid(params, "rate_limit_sid")
        bucket_sid = _sid(params, "bucket_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/RateLimits/{rate_limit_sid}/Buckets/{bucket_sid}",
            base=VERIFY_BASE,
        )
        return {"verify_rate_limit_bucket": _clean(resp)}

    def _create_verify_rate_limit_bucket(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        rate_limit_sid = _sid(params, "rate_limit_sid")
        form = _fields(params, {"max": "Max", "interval": "Interval"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/RateLimits/{rate_limit_sid}/Buckets",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verify_rate_limit_bucket": _clean(resp)}

    def _update_verify_rate_limit_bucket(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        rate_limit_sid = _sid(params, "rate_limit_sid")
        bucket_sid = _sid(params, "bucket_sid")
        form = _fields(params, {"max": "Max", "interval": "Interval"})
        _require_any(form, "update_verify_rate_limit_bucket")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/RateLimits/{rate_limit_sid}/Buckets/{bucket_sid}",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verify_rate_limit_bucket": _clean(resp)}

    def _delete_verify_rate_limit_bucket(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        rate_limit_sid = _sid(params, "rate_limit_sid")
        bucket_sid = _sid(params, "bucket_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/RateLimits/{rate_limit_sid}/Buckets/{bucket_sid}",
            base=VERIFY_BASE,
        )
        return {"deleted": True}

    def _list_verify_entities(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Entities",
            base=VERIFY_BASE,
            query=query,
        )
        return _page_result(resp, "entities", "verify_entities")

    def _get_verify_entity(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        identity = _segment(params, "identity")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Entities/{identity}",
            base=VERIFY_BASE,
        )
        return {"verify_entity": _clean(resp)}

    def _create_verify_entity(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(params, {"identity": "Identity"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Entities",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verify_entity": _clean(resp)}

    def _delete_verify_entity(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        identity = _segment(params, "identity")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Entities/{identity}",
            base=VERIFY_BASE,
        )
        return {"deleted": True}

    def _list_verify_factors(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        identity = _segment(params, "identity")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Entities/{identity}/Factors",
            base=VERIFY_BASE,
            query=query,
        )
        return _page_result(resp, "factors", "verify_factors")

    def _get_verify_factor(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        identity = _segment(params, "identity")
        factor_sid = _sid(params, "factor_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Entities/{identity}/Factors/{factor_sid}",
            base=VERIFY_BASE,
        )
        return {"verify_factor": _clean(resp)}

    def _create_verify_factor(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        identity = _segment(params, "identity")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "factor_type": "FactorType",
                "binding_alg": "Binding.Alg",
                "binding_public_key": "Binding.PublicKey",
                "config_app_id": "Config.AppId",
                "config_notification_platform": "Config.NotificationPlatform",
                "config_notification_token": "Config.NotificationToken",
                "config_sdk_version": "Config.SdkVersion",
                "binding_secret": "Binding.Secret",
                "config_time_step": "Config.TimeStep",
                "config_skew": "Config.Skew",
                "config_code_length": "Config.CodeLength",
                "config_alg": "Config.Alg",
                "metadata": "Metadata",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Entities/{identity}/Factors",
            base=VERIFY_BASE,
            form=form,
        )
        # binding: TOTP seed and provisioning URI for the new factor
        return {"factor": _clean(scrub.drop(resp, ["binding"]))}

    def _update_verify_factor(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        identity = _segment(params, "identity")
        factor_sid = _sid(params, "factor_sid")
        form = _fields(
            params,
            {
                "auth_payload": "AuthPayload",
                "friendly_name": "FriendlyName",
                "config_notification_token": "Config.NotificationToken",
                "config_sdk_version": "Config.SdkVersion",
                "config_time_step": "Config.TimeStep",
                "config_skew": "Config.Skew",
                "config_code_length": "Config.CodeLength",
                "config_alg": "Config.Alg",
                "config_notification_platform": "Config.NotificationPlatform",
            },
        )
        _require_any(form, "update_verify_factor")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Entities/{identity}/Factors/{factor_sid}",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verify_factor": _clean(resp)}

    def _delete_verify_factor(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        identity = _segment(params, "identity")
        factor_sid = _sid(params, "factor_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Entities/{identity}/Factors/{factor_sid}",
            base=VERIFY_BASE,
        )
        return {"deleted": True}

    def _list_verify_challenges(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        identity = _segment(params, "identity")
        query = _page_query(
            params,
            _fields(
                params,
                {"factor_sid": "FactorSid", "status": "Status", "order": "Order"},
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Entities/{identity}/Challenges",
            base=VERIFY_BASE,
            query=query,
        )
        return _page_result(resp, "challenges", "verify_challenges")

    def _get_verify_challenge(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        identity = _segment(params, "identity")
        challenge_sid = _sid(params, "challenge_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Entities/{identity}/Challenges/{challenge_sid}",
            base=VERIFY_BASE,
        )
        return {"verify_challenge": _clean(resp)}

    def _create_verify_challenge(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        identity = _segment(params, "identity")
        form = _fields(
            params,
            {
                "factor_sid": "FactorSid",
                "expiration_date": "ExpirationDate",
                "details_message": "Details.Message",
                "details_fields": "Details.Fields",
                "hidden_details": "HiddenDetails",
                "auth_payload": "AuthPayload",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Entities/{identity}/Challenges",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verify_challenge": _clean(resp)}

    def _update_verify_challenge(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        identity = _segment(params, "identity")
        challenge_sid = _sid(params, "challenge_sid")
        form = _fields(params, {"auth_payload": "AuthPayload", "metadata": "Metadata"})
        _require_any(form, "update_verify_challenge")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Entities/{identity}/Challenges/{challenge_sid}",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verify_challenge": _clean(resp)}

    def _create_verify_challenge_notification(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        identity = _segment(params, "identity")
        challenge_sid = _sid(params, "challenge_sid")
        form = _fields(params, {"ttl": "Ttl"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Entities/{identity}/Challenges/{challenge_sid}/Notifications",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verify_challenge_notification": _clean(resp)}

    def _list_verify_webhooks(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Webhooks",
            base=VERIFY_BASE,
            query=query,
        )
        return _page_result(resp, "webhooks", "verify_webhooks")

    def _get_verify_webhook(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        webhook_sid = _sid(params, "webhook_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Webhooks/{webhook_sid}",
            base=VERIFY_BASE,
        )
        return {"verify_webhook": _clean(resp)}

    def _create_verify_webhook(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "event_types": "EventTypes",
                "webhook_url": "WebhookUrl",
                "status": "Status",
                "version": "Version",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Webhooks",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verify_webhook": _clean(resp)}

    def _update_verify_webhook(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        webhook_sid = _sid(params, "webhook_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "event_types": "EventTypes",
                "webhook_url": "WebhookUrl",
                "status": "Status",
                "version": "Version",
            },
        )
        _require_any(form, "update_verify_webhook")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Webhooks/{webhook_sid}",
            base=VERIFY_BASE,
            form=form,
        )
        return {"verify_webhook": _clean(resp)}

    def _delete_verify_webhook(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        webhook_sid = _sid(params, "webhook_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Webhooks/{webhook_sid}",
            base=VERIFY_BASE,
        )
        return {"deleted": True}

    def _add_verify_safelist_number(self, params: dict, credentials: dict) -> dict:
        form = _fields(params, {"phone_number": "PhoneNumber"})
        resp = self._request(
            credentials, "POST", "/SafeList/Numbers", base=VERIFY_BASE, form=form
        )
        return {"safelist": _clean(resp)}

    def _get_verify_safelist_number(self, params: dict, credentials: dict) -> dict:
        phone_number = _segment(params, "phone_number")
        resp = self._request(
            credentials, "GET", f"/SafeList/Numbers/{phone_number}", base=VERIFY_BASE
        )
        return {"safelist": _clean(resp)}

    def _remove_verify_safelist_number(self, params: dict, credentials: dict) -> dict:
        phone_number = _segment(params, "phone_number")
        self._request(
            credentials, "DELETE", f"/SafeList/Numbers/{phone_number}", base=VERIFY_BASE
        )
        return {"deleted": True}

    def _create_verify_passkey_factor(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        body = _json_fields(
            params,
            {
                "friendly_name": "friendly_name",
                "identity": "identity",
                "config": "config",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Passkeys/Factors",
            base=VERIFY_BASE,
            body=body,
        )
        return {"factor": _clean(resp)}

    def _verify_verify_passkey_factor(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        body = _json_fields(
            params,
            {
                "id": "id",
                "raw_id": "rawId",
                "authenticator_attachment": "authenticatorAttachment",
                "type": "type",
                "response": "response",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Passkeys/VerifyFactor",
            base=VERIFY_BASE,
            body=body,
        )
        return {"factor": _clean(resp)}

    def _create_verify_passkey_challenge(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        body = _json_fields(
            params, {"identity": "identity", "factor_sid": "factor_sid"}
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Passkeys/Challenges",
            base=VERIFY_BASE,
            body=body,
        )
        return {"challenge": _clean(resp)}

    def _approve_verify_passkey_challenge(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        body = _json_fields(
            params,
            {
                "id": "id",
                "raw_id": "rawId",
                "authenticator_attachment": "authenticatorAttachment",
                "type": "type",
                "response": "response",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Passkeys/ApproveChallenge",
            base=VERIFY_BASE,
            body=body,
        )
        return {"challenge": _clean(resp)}

    def _list_messaging_services(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/Services", base=MESSAGING_BASE, query=query
        )
        return _page_result(resp, "services", "messaging_services")

    def _get_messaging_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        resp = self._request(
            credentials, "GET", f"/Services/{service_sid}", base=MESSAGING_BASE
        )
        return {"messaging_service": _clean(resp)}

    def _create_messaging_service(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "inbound_request_url": "InboundRequestUrl",
                "inbound_method": "InboundMethod",
                "fallback_url": "FallbackUrl",
                "fallback_method": "FallbackMethod",
                "status_callback": "StatusCallback",
                "sticky_sender": "StickySender",
                "mms_converter": "MmsConverter",
                "smart_encoding": "SmartEncoding",
                "area_code_geomatch": "AreaCodeGeomatch",
                "validity_period": "ValidityPeriod",
                "usecase": "Usecase",
                "use_inbound_webhook_on_number": "UseInboundWebhookOnNumber",
            },
        )
        resp = self._request(
            credentials, "POST", "/Services", base=MESSAGING_BASE, form=form
        )
        return {"messaging_service": _clean(resp)}

    def _update_messaging_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "inbound_request_url": "InboundRequestUrl",
                "inbound_method": "InboundMethod",
                "fallback_url": "FallbackUrl",
                "fallback_method": "FallbackMethod",
                "status_callback": "StatusCallback",
                "sticky_sender": "StickySender",
                "mms_converter": "MmsConverter",
                "smart_encoding": "SmartEncoding",
                "area_code_geomatch": "AreaCodeGeomatch",
                "validity_period": "ValidityPeriod",
                "usecase": "Usecase",
                "use_inbound_webhook_on_number": "UseInboundWebhookOnNumber",
            },
        )
        _require_any(form, "update_messaging_service")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"messaging_service": _clean(resp)}

    def _delete_messaging_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        self._request(
            credentials, "DELETE", f"/Services/{service_sid}", base=MESSAGING_BASE
        )
        return {"deleted": True}

    def _list_messaging_service_phone_numbers(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/PhoneNumbers",
            base=MESSAGING_BASE,
            query=query,
        )
        return _page_result(resp, "phone_numbers", "messaging_service_phone_numbers")

    def _get_messaging_service_phone_number(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        phone_number_sid = _sid(params, "phone_number_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/PhoneNumbers/{phone_number_sid}",
            base=MESSAGING_BASE,
        )
        return {"messaging_service_phone_number": _clean(resp)}

    def _add_messaging_service_phone_number(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(params, {"phone_number_sid": "PhoneNumberSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/PhoneNumbers",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"messaging_service_phone_number": _clean(resp)}

    def _remove_messaging_service_phone_number(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        phone_number_sid = _sid(params, "phone_number_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/PhoneNumbers/{phone_number_sid}",
            base=MESSAGING_BASE,
        )
        return {"deleted": True}

    def _list_messaging_service_short_codes(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/ShortCodes",
            base=MESSAGING_BASE,
            query=query,
        )
        return _page_result(resp, "short_codes", "messaging_service_short_codes")

    def _get_messaging_service_short_code(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        short_code_sid = _sid(params, "short_code_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/ShortCodes/{short_code_sid}",
            base=MESSAGING_BASE,
        )
        return {"messaging_service_short_code": _clean(resp)}

    def _add_messaging_service_short_code(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(params, {"short_code_sid": "ShortCodeSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/ShortCodes",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"messaging_service_short_code": _clean(resp)}

    def _remove_messaging_service_short_code(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        short_code_sid = _sid(params, "short_code_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/ShortCodes/{short_code_sid}",
            base=MESSAGING_BASE,
        )
        return {"deleted": True}

    def _list_messaging_service_alpha_senders(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/AlphaSenders",
            base=MESSAGING_BASE,
            query=query,
        )
        return _page_result(resp, "alpha_senders", "messaging_service_alpha_senders")

    def _get_messaging_service_alpha_sender(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        alpha_sender_sid = _sid(params, "alpha_sender_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/AlphaSenders/{alpha_sender_sid}",
            base=MESSAGING_BASE,
        )
        return {"messaging_service_alpha_sender": _clean(resp)}

    def _add_messaging_service_alpha_sender(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(params, {"alpha_sender": "AlphaSender"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/AlphaSenders",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"messaging_service_alpha_sender": _clean(resp)}

    def _remove_messaging_service_alpha_sender(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        alpha_sender_sid = _sid(params, "alpha_sender_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/AlphaSenders/{alpha_sender_sid}",
            base=MESSAGING_BASE,
        )
        return {"deleted": True}

    def _list_messaging_service_destination_alpha_senders(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(
            params, _fields(params, {"iso_country_code": "IsoCountryCode"})
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/DestinationAlphaSenders",
            base=MESSAGING_BASE,
            query=query,
        )
        return _page_result(
            resp, "alpha_senders", "messaging_service_destination_alpha_senders"
        )

    def _get_messaging_service_destination_alpha_sender(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        destination_alpha_sender_sid = _sid(params, "destination_alpha_sender_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/DestinationAlphaSenders/{destination_alpha_sender_sid}",
            base=MESSAGING_BASE,
        )
        return {"messaging_service_destination_alpha_sender": _clean(resp)}

    def _add_messaging_service_destination_alpha_sender(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {"alpha_sender": "AlphaSender", "iso_country_code": "IsoCountryCode"},
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/DestinationAlphaSenders",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"messaging_service_destination_alpha_sender": _clean(resp)}

    def _remove_messaging_service_destination_alpha_sender(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        destination_alpha_sender_sid = _sid(params, "destination_alpha_sender_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/DestinationAlphaSenders/{destination_alpha_sender_sid}",
            base=MESSAGING_BASE,
        )
        return {"deleted": True}

    def _list_messaging_service_channel_senders(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/ChannelSenders",
            base=MESSAGING_BASE,
            query=query,
        )
        return _page_result(resp, "senders", "messaging_service_channel_senders")

    def _get_messaging_service_channel_sender(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        channel_sender_sid = _sid(params, "channel_sender_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/ChannelSenders/{channel_sender_sid}",
            base=MESSAGING_BASE,
        )
        return {"messaging_service_channel_sender": _clean(resp)}

    def _add_messaging_service_channel_sender(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(params, {"sid": "Sid"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/ChannelSenders",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"messaging_service_channel_sender": _clean(resp)}

    def _remove_messaging_service_channel_sender(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        channel_sender_sid = _sid(params, "channel_sender_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/ChannelSenders/{channel_sender_sid}",
            base=MESSAGING_BASE,
        )
        return {"deleted": True}

    def _list_messaging_usecases(self, params: dict, credentials: dict) -> dict:
        resp = self._request(
            credentials, "GET", "/Services/Usecases", base=MESSAGING_BASE
        )
        return {"usecases": _clean(resp)}

    def _list_us_a2p_campaigns(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Compliance/Usa2p",
            base=MESSAGING_BASE,
            query=query,
        )
        return _page_result(resp, "compliance", "us_a2p_campaigns")

    def _get_us_a2p_campaign(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        campaign_sid = _sid(params, "campaign_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Compliance/Usa2p/{campaign_sid}",
            base=MESSAGING_BASE,
        )
        return {"us_a2p_campaign": _clean(resp)}

    def _create_us_a2p_campaign(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {
                "brand_registration_sid": "BrandRegistrationSid",
                "description": "Description",
                "message_flow": "MessageFlow",
                "message_samples": "MessageSamples",
                "us_app_to_person_usecase": "UsAppToPersonUsecase",
                "has_embedded_links": "HasEmbeddedLinks",
                "has_embedded_phone": "HasEmbeddedPhone",
                "opt_in_message": "OptInMessage",
                "opt_out_message": "OptOutMessage",
                "help_message": "HelpMessage",
                "opt_in_keywords": "OptInKeywords",
                "opt_out_keywords": "OptOutKeywords",
                "help_keywords": "HelpKeywords",
                "subscriber_opt_in": "SubscriberOptIn",
                "age_gated": "AgeGated",
                "direct_lending": "DirectLending",
                "privacy_policy_url": "PrivacyPolicyUrl",
                "terms_and_conditions_url": "TermsAndConditionsUrl",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Compliance/Usa2p",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"us_a2p_campaign": _clean(resp)}

    def _update_us_a2p_campaign(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        campaign_sid = _sid(params, "campaign_sid")
        form = _fields(
            params,
            {
                "has_embedded_links": "HasEmbeddedLinks",
                "has_embedded_phone": "HasEmbeddedPhone",
                "message_samples": "MessageSamples",
                "message_flow": "MessageFlow",
                "description": "Description",
                "age_gated": "AgeGated",
                "direct_lending": "DirectLending",
                "privacy_policy_url": "PrivacyPolicyUrl",
                "terms_and_conditions_url": "TermsAndConditionsUrl",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Compliance/Usa2p/{campaign_sid}",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"us_a2p_campaign": _clean(resp)}

    def _delete_us_a2p_campaign(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        campaign_sid = _sid(params, "campaign_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Compliance/Usa2p/{campaign_sid}",
            base=MESSAGING_BASE,
        )
        return {"deleted": True}

    def _list_us_a2p_campaign_usecases(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _fields(params, {"brand_registration_sid": "BrandRegistrationSid"})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Compliance/Usa2p/Usecases",
            base=MESSAGING_BASE,
            query=query,
        )
        return {"usecases": _clean(resp)}

    def _create_preregistered_us_a2p_campaign(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "campaign_id": "CampaignId",
                "messaging_service_sid": "MessagingServiceSid",
                "cnp_migration": "CnpMigration",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/Services/PreregisteredUsa2p",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"campaign": _clean(resp)}

    def _list_brand_registrations(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/a2p/BrandRegistrations",
            base=MESSAGING_BASE,
            query=query,
        )
        return _page_result(resp, "data", "brand_registrations")

    def _get_brand_registration(self, params: dict, credentials: dict) -> dict:
        brand_registration_sid = _sid(params, "brand_registration_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/a2p/BrandRegistrations/{brand_registration_sid}",
            base=MESSAGING_BASE,
        )
        return {"brand_registration": _clean(resp)}

    def _create_brand_registration(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "customer_profile_bundle_sid": "CustomerProfileBundleSid",
                "a2_p_profile_bundle_sid": "A2PProfileBundleSid",
                "brand_type": "BrandType",
                "mock": "Mock",
                "skip_automatic_sec_vet": "SkipAutomaticSecVet",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/a2p/BrandRegistrations",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"brand_registration": _clean(resp)}

    def _update_brand_registration(self, params: dict, credentials: dict) -> dict:
        brand_registration_sid = _sid(params, "brand_registration_sid")
        resp = self._request(
            credentials,
            "POST",
            f"/a2p/BrandRegistrations/{brand_registration_sid}",
            base=MESSAGING_BASE,
            form={},
        )
        return {"brand_registration": _clean(resp)}

    def _create_brand_registration_otp(self, params: dict, credentials: dict) -> dict:
        brand_registration_sid = _sid(params, "brand_registration_sid")
        resp = self._request(
            credentials,
            "POST",
            f"/a2p/BrandRegistrations/{brand_registration_sid}/SmsOtp",
            base=MESSAGING_BASE,
            form={},
        )
        return {"brand_registration_otp": _clean(resp)}

    def _list_brand_vettings(self, params: dict, credentials: dict) -> dict:
        brand_registration_sid = _sid(params, "brand_registration_sid")
        query = _page_query(
            params, _fields(params, {"vetting_provider": "VettingProvider"})
        )
        resp = self._request(
            credentials,
            "GET",
            f"/a2p/BrandRegistrations/{brand_registration_sid}/Vettings",
            base=MESSAGING_BASE,
            query=query,
        )
        return _page_result(resp, "data", "brand_vettings")

    def _get_brand_vetting(self, params: dict, credentials: dict) -> dict:
        brand_registration_sid = _sid(params, "brand_registration_sid")
        brand_vetting_sid = _sid(params, "brand_vetting_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/a2p/BrandRegistrations/{brand_registration_sid}/Vettings/{brand_vetting_sid}",
            base=MESSAGING_BASE,
        )
        return {"brand_vetting": _clean(resp)}

    def _create_brand_vetting(self, params: dict, credentials: dict) -> dict:
        brand_registration_sid = _sid(params, "brand_registration_sid")
        form = _fields(
            params, {"vetting_provider": "VettingProvider", "vetting_id": "VettingId"}
        )
        resp = self._request(
            credentials,
            "POST",
            f"/a2p/BrandRegistrations/{brand_registration_sid}/Vettings",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"brand_vetting": _clean(resp)}

    def _list_tollfree_verifications(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "tollfree_phone_number_sid": "TollfreePhoneNumberSid",
                    "status": "Status",
                    "external_reference_id": "ExternalReferenceId",
                    "include_sub_accounts": "IncludeSubAccounts",
                    "trust_product_sid": "TrustProductSid",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            "/Tollfree/Verifications",
            base=MESSAGING_BASE,
            query=query,
        )
        return _page_result(resp, "verifications", "tollfree_verifications")

    def _get_tollfree_verification(self, params: dict, credentials: dict) -> dict:
        tollfree_verification_sid = _sid(params, "tollfree_verification_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Tollfree/Verifications/{tollfree_verification_sid}",
            base=MESSAGING_BASE,
        )
        return {"tollfree_verification": _clean(resp)}

    def _create_tollfree_verification(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "business_name": "BusinessName",
                "business_website": "BusinessWebsite",
                "notification_email": "NotificationEmail",
                "use_case_categories": "UseCaseCategories",
                "use_case_summary": "UseCaseSummary",
                "production_message_sample": "ProductionMessageSample",
                "opt_in_image_urls": "OptInImageUrls",
                "opt_in_type": "OptInType",
                "message_volume": "MessageVolume",
                "tollfree_phone_number_sid": "TollfreePhoneNumberSid",
                "customer_profile_sid": "CustomerProfileSid",
                "business_street_address": "BusinessStreetAddress",
                "business_street_address2": "BusinessStreetAddress2",
                "business_city": "BusinessCity",
                "business_state_province_region": "BusinessStateProvinceRegion",
                "business_postal_code": "BusinessPostalCode",
                "business_country": "BusinessCountry",
                "additional_information": "AdditionalInformation",
                "business_contact_first_name": "BusinessContactFirstName",
                "business_contact_last_name": "BusinessContactLastName",
                "business_contact_email": "BusinessContactEmail",
                "business_contact_phone": "BusinessContactPhone",
                "external_reference_id": "ExternalReferenceId",
                "business_registration_number": "BusinessRegistrationNumber",
                "business_registration_authority": "BusinessRegistrationAuthority",
                "business_registration_country": "BusinessRegistrationCountry",
                "business_type": "BusinessType",
                "business_registration_phone_number": "BusinessRegistrationPhoneNumber",
                "doing_business_as": "DoingBusinessAs",
                "opt_in_confirmation_message": "OptInConfirmationMessage",
                "help_message_sample": "HelpMessageSample",
                "privacy_policy_url": "PrivacyPolicyUrl",
                "terms_and_conditions_url": "TermsAndConditionsUrl",
                "age_gated_content": "AgeGatedContent",
                "opt_in_keywords": "OptInKeywords",
                "vetting_provider": "VettingProvider",
                "vetting_id": "VettingId",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/Tollfree/Verifications",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"tollfree_verification": _clean(resp)}

    def _update_tollfree_verification(self, params: dict, credentials: dict) -> dict:
        tollfree_verification_sid = _sid(params, "tollfree_verification_sid")
        form = _fields(
            params,
            {
                "business_name": "BusinessName",
                "business_website": "BusinessWebsite",
                "notification_email": "NotificationEmail",
                "use_case_categories": "UseCaseCategories",
                "use_case_summary": "UseCaseSummary",
                "production_message_sample": "ProductionMessageSample",
                "opt_in_image_urls": "OptInImageUrls",
                "opt_in_type": "OptInType",
                "message_volume": "MessageVolume",
                "business_street_address": "BusinessStreetAddress",
                "business_street_address2": "BusinessStreetAddress2",
                "business_city": "BusinessCity",
                "business_state_province_region": "BusinessStateProvinceRegion",
                "business_postal_code": "BusinessPostalCode",
                "business_country": "BusinessCountry",
                "additional_information": "AdditionalInformation",
                "business_contact_first_name": "BusinessContactFirstName",
                "business_contact_last_name": "BusinessContactLastName",
                "business_contact_email": "BusinessContactEmail",
                "business_contact_phone": "BusinessContactPhone",
                "edit_reason": "EditReason",
                "business_registration_number": "BusinessRegistrationNumber",
                "business_registration_authority": "BusinessRegistrationAuthority",
                "business_registration_country": "BusinessRegistrationCountry",
                "business_type": "BusinessType",
                "business_registration_phone_number": "BusinessRegistrationPhoneNumber",
                "doing_business_as": "DoingBusinessAs",
                "opt_in_confirmation_message": "OptInConfirmationMessage",
                "help_message_sample": "HelpMessageSample",
                "privacy_policy_url": "PrivacyPolicyUrl",
                "terms_and_conditions_url": "TermsAndConditionsUrl",
                "age_gated_content": "AgeGatedContent",
                "opt_in_keywords": "OptInKeywords",
                "vetting_provider": "VettingProvider",
                "vetting_id": "VettingId",
            },
        )
        _require_any(form, "update_tollfree_verification")
        resp = self._request(
            credentials,
            "POST",
            f"/Tollfree/Verifications/{tollfree_verification_sid}",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"tollfree_verification": _clean(resp)}

    def _delete_tollfree_verification(self, params: dict, credentials: dict) -> dict:
        tollfree_verification_sid = _sid(params, "tollfree_verification_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Tollfree/Verifications/{tollfree_verification_sid}",
            base=MESSAGING_BASE,
        )
        return {"deleted": True}

    def _get_messaging_deactivations(self, params: dict, credentials: dict) -> dict:
        query = _fields(params, {"date": "Date"})
        resp = self._request(
            credentials,
            "GET",
            "/Deactivations",
            base=MESSAGING_BASE,
            query=query,
            redirect=True,
        )
        return {"deactivation": _clean(resp)}

    def _get_link_shortening_domain_config(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/LinkShortening/Domains/{domain_sid}/Config",
            base=MESSAGING_BASE,
        )
        return {"domain_config": _clean(resp)}

    def _update_link_shortening_domain_config(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        form = _fields(
            params,
            {
                "fallback_url": "FallbackUrl",
                "callback_url": "CallbackUrl",
                "continue_on_failure": "ContinueOnFailure",
                "disable_https": "DisableHttps",
            },
        )
        _require_any(form, "update_link_shortening_domain_config")
        resp = self._request(
            credentials,
            "POST",
            f"/LinkShortening/Domains/{domain_sid}/Config",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"domain_config": _clean(resp)}

    def _get_messaging_service_domain_config(
        self, params: dict, credentials: dict
    ) -> dict:
        messaging_service_sid = _sid(params, "messaging_service_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/LinkShortening/MessagingService/{messaging_service_sid}/DomainConfig",
            base=MESSAGING_BASE,
        )
        return {"domain_config": _clean(resp)}

    def _validate_link_shortening_domain_dns(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/LinkShortening/Domains/{domain_sid}/ValidateDns",
            base=MESSAGING_BASE,
        )
        return {"dns_validation": _clean(resp)}

    def _get_link_shortening_domain_cert(self, params: dict, credentials: dict) -> dict:
        domain_sid = _sid(params, "domain_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/LinkShortening/Domains/{domain_sid}/Certificate",
            base=MESSAGING_BASE,
        )
        return {"certificate": _clean(resp)}

    def _update_link_shortening_domain_cert(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        form = _fields(params, {"tls_cert": "TlsCert"})
        resp = self._request(
            credentials,
            "POST",
            f"/LinkShortening/Domains/{domain_sid}/Certificate",
            base=MESSAGING_BASE,
            form=form,
        )
        return {"certificate": _clean(resp)}

    def _delete_link_shortening_domain_cert(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        self._request(
            credentials,
            "DELETE",
            f"/LinkShortening/Domains/{domain_sid}/Certificate",
            base=MESSAGING_BASE,
        )
        return {"deleted": True}

    def _request_link_shortening_managed_cert(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        resp = self._request(
            credentials,
            "POST",
            f"/LinkShortening/Domains/{domain_sid}/RequestManagedCert",
            base=MESSAGING_BASE,
            form={},
        )
        return {"certificate": _clean(resp)}

    def _add_link_shortening_messaging_service(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        messaging_service_sid = _sid(params, "messaging_service_sid")
        resp = self._request(
            credentials,
            "POST",
            f"/LinkShortening/Domains/{domain_sid}/MessagingServices/{messaging_service_sid}",
            base=MESSAGING_BASE,
            form={},
        )
        return {"association": _clean(resp)}

    def _remove_link_shortening_messaging_service(
        self, params: dict, credentials: dict
    ) -> dict:
        domain_sid = _sid(params, "domain_sid")
        messaging_service_sid = _sid(params, "messaging_service_sid")
        self._request(
            credentials,
            "DELETE",
            f"/LinkShortening/Domains/{domain_sid}/MessagingServices/{messaging_service_sid}",
            base=MESSAGING_BASE,
        )
        return {"deleted": True}

    def _get_messaging_service_link_shortening_domain(
        self, params: dict, credentials: dict
    ) -> dict:
        messaging_service_sid = _sid(params, "messaging_service_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/LinkShortening/MessagingServices/{messaging_service_sid}/Domain",
            base=MESSAGING_BASE,
        )
        return {"association": _clean(resp)}

    def _bulk_lookup_numbers(self, params: dict, credentials: dict) -> dict:
        body = _json_fields(params, {"phone_numbers": "phone_numbers"})
        resp = self._request(
            credentials, "POST", "/batch/query", base=LOOKUPS_BASE, body=body
        )
        return {"results": _clean(resp)}

    def _get_lookup_rate_limits(self, params: dict, credentials: dict) -> dict:
        query = _fields(params, {"fields": "Fields"})
        resp = self._request(
            credentials, "GET", "/RateLimits", base=LOOKUPS_BASE, query=query
        )
        return {"rate_limits": _clean(resp)}

    def _get_lookup_field_rate_limit(self, params: dict, credentials: dict) -> dict:
        field = _segment(params, "field")
        bucket = _segment(params, "bucket")
        resp = self._request(
            credentials,
            "GET",
            f"/RateLimits/Fields/{field}/Bucket/{bucket}",
            base=LOOKUPS_BASE,
        )
        return {"rate_limit": _clean(resp)}

    def _update_lookup_field_rate_limit(self, params: dict, credentials: dict) -> dict:
        field = _segment(params, "field")
        bucket = _segment(params, "bucket")
        body = _json_fields(params, {"limit": "limit", "ttl": "ttl"})
        _require_any(body, "update_lookup_field_rate_limit")
        resp = self._request(
            credentials,
            "PUT",
            f"/RateLimits/Fields/{field}/Bucket/{bucket}",
            base=LOOKUPS_BASE,
            body=body,
        )
        return {"rate_limit": _clean(resp)}

    def _delete_lookup_field_rate_limit(self, params: dict, credentials: dict) -> dict:
        field = _segment(params, "field")
        bucket = _segment(params, "bucket")
        self._request(
            credentials,
            "DELETE",
            f"/RateLimits/Fields/{field}/Bucket/{bucket}",
            base=LOOKUPS_BASE,
        )
        return {"deleted": True}

    def _get_lookup_override(self, params: dict, credentials: dict) -> dict:
        phone_number = _segment(params, "phone_number")
        field = _segment(params, "field")
        resp = self._request(
            credentials,
            "GET",
            f"/PhoneNumbers/{phone_number}/Overrides/{field}",
            base=LOOKUPS_BASE,
        )
        return {"override": _clean(resp)}

    def _create_lookup_override(self, params: dict, credentials: dict) -> dict:
        phone_number = _segment(params, "phone_number")
        field = _segment(params, "field")
        body = _json_fields(params, {"line_type": "line_type", "reason": "reason"})
        resp = self._request(
            credentials,
            "POST",
            f"/PhoneNumbers/{phone_number}/Overrides/{field}",
            base=LOOKUPS_BASE,
            body=body,
        )
        return {"override": _clean(resp)}

    def _update_lookup_override(self, params: dict, credentials: dict) -> dict:
        phone_number = _segment(params, "phone_number")
        field = _segment(params, "field")
        body = _json_fields(params, {"line_type": "line_type", "reason": "reason"})
        _require_any(body, "update_lookup_override")
        resp = self._request(
            credentials,
            "PUT",
            f"/PhoneNumbers/{phone_number}/Overrides/{field}",
            base=LOOKUPS_BASE,
            body=body,
        )
        return {"override": _clean(resp)}

    def _delete_lookup_override(self, params: dict, credentials: dict) -> dict:
        phone_number = _segment(params, "phone_number")
        field = _segment(params, "field")
        self._request(
            credentials,
            "DELETE",
            f"/PhoneNumbers/{phone_number}/Overrides/{field}",
            base=LOOKUPS_BASE,
        )
        return {"deleted": True}

    def _list_messaging_pricing_countries(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/Messaging/Countries",
            base=PRICING_V1_BASE,
            query=query,
        )
        return _page_result(resp, "countries", "messaging_pricing_countries")

    def _get_messaging_pricing(self, params: dict, credentials: dict) -> dict:
        iso_country = _segment(params, "iso_country")
        resp = self._request(
            credentials,
            "GET",
            f"/Messaging/Countries/{iso_country}",
            base=PRICING_V1_BASE,
        )
        return {"pricing": _clean(resp)}

    def _list_phone_number_pricing_countries(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/PhoneNumbers/Countries",
            base=PRICING_V1_BASE,
            query=query,
        )
        return _page_result(resp, "countries", "phone_number_pricing_countries")

    def _get_phone_number_pricing(self, params: dict, credentials: dict) -> dict:
        iso_country = _segment(params, "iso_country")
        resp = self._request(
            credentials,
            "GET",
            f"/PhoneNumbers/Countries/{iso_country}",
            base=PRICING_V1_BASE,
        )
        return {"pricing": _clean(resp)}

    def _list_voice_pricing_countries(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/Voice/Countries", base=PRICING_V2_BASE, query=query
        )
        return _page_result(resp, "countries", "voice_pricing_countries")

    def _get_voice_pricing(self, params: dict, credentials: dict) -> dict:
        iso_country = _segment(params, "iso_country")
        resp = self._request(
            credentials, "GET", f"/Voice/Countries/{iso_country}", base=PRICING_V2_BASE
        )
        return {"pricing": _clean(resp)}

    def _get_voice_number_pricing(self, params: dict, credentials: dict) -> dict:
        destination_number = _segment(params, "destination_number")
        query = _fields(params, {"origination_number": "OriginationNumber"})
        resp = self._request(
            credentials,
            "GET",
            f"/Voice/Numbers/{destination_number}",
            base=PRICING_V2_BASE,
            query=query,
        )
        return {"pricing": _clean(resp)}

    def _list_trunking_pricing_countries(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/Trunking/Countries", base=PRICING_V2_BASE, query=query
        )
        return _page_result(resp, "countries", "trunking_pricing_countries")

    def _get_trunking_pricing(self, params: dict, credentials: dict) -> dict:
        iso_country = _segment(params, "iso_country")
        resp = self._request(
            credentials,
            "GET",
            f"/Trunking/Countries/{iso_country}",
            base=PRICING_V2_BASE,
        )
        return {"pricing": _clean(resp)}

    def _get_trunking_number_pricing(self, params: dict, credentials: dict) -> dict:
        destination_number = _segment(params, "destination_number")
        query = _fields(params, {"origination_number": "OriginationNumber"})
        resp = self._request(
            credentials,
            "GET",
            f"/Trunking/Numbers/{destination_number}",
            base=PRICING_V2_BASE,
            query=query,
        )
        return {"pricing": _clean(resp)}

    def _list_alerts(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "log_level": "LogLevel",
                    "start_date": "StartDate",
                    "end_date": "EndDate",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/Alerts", base=MONITOR_BASE, query=query
        )
        return _page_result(resp, "alerts", "alerts")

    def _get_alert(self, params: dict, credentials: dict) -> dict:
        alert_sid = _sid(params, "alert_sid")
        resp = self._request(
            credentials, "GET", f"/Alerts/{alert_sid}", base=MONITOR_BASE
        )
        return {"alert": _clean(resp)}

    def _list_monitor_events(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "actor_sid": "ActorSid",
                    "event_type": "EventType",
                    "resource_sid": "ResourceSid",
                    "source_ip_address": "SourceIpAddress",
                    "start_date": "StartDate",
                    "end_date": "EndDate",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/Events", base=MONITOR_BASE, query=query
        )
        return _page_result(resp, "events", "monitor_events")

    def _get_monitor_event(self, params: dict, credentials: dict) -> dict:
        event_sid = _sid(params, "event_sid")
        resp = self._request(
            credentials, "GET", f"/Events/{event_sid}", base=MONITOR_BASE
        )
        return {"monitor_event": _clean(resp)}

    def _create_accounts_bulk_consents(self, params: dict, credentials: dict) -> dict:
        form = _fields(params, {"items": "Items"})
        resp = self._request(
            credentials, "POST", "/Consents/Bulk", base=ACCOUNTS_V1_BASE, form=form
        )
        return {"accounts_bulk_consents": _clean(resp)}

    def _create_accounts_bulk_contacts(self, params: dict, credentials: dict) -> dict:
        form = _fields(params, {"items": "Items"})
        resp = self._request(
            credentials, "POST", "/Contacts/Bulk", base=ACCOUNTS_V1_BASE, form=form
        )
        return {"accounts_bulk_contacts": _clean(resp)}

    def _list_accounts_credential_aws(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/Credentials/AWS", base=ACCOUNTS_V1_BASE, query=query
        )
        return _page_result(resp, "credentials", "accounts_credential_aws")

    def _create_accounts_credential_aws(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "credentials": "Credentials",
                "friendly_name": "FriendlyName",
                "account_sid": "AccountSid",
            },
        )
        resp = self._request(
            credentials, "POST", "/Credentials/AWS", base=ACCOUNTS_V1_BASE, form=form
        )
        return {"accounts_credential_aws": _clean(resp)}

    def _get_accounts_credential_aws(self, params: dict, credentials: dict) -> dict:
        aws_sid = _sid(params, "aws_sid")
        resp = self._request(
            credentials, "GET", f"/Credentials/AWS/{aws_sid}", base=ACCOUNTS_V1_BASE
        )
        return {"accounts_credential_aws": _clean(resp)}

    def _update_accounts_credential_aws(self, params: dict, credentials: dict) -> dict:
        aws_sid = _sid(params, "aws_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        _require_any(form, "update_accounts_credential_aws")
        resp = self._request(
            credentials,
            "POST",
            f"/Credentials/AWS/{aws_sid}",
            base=ACCOUNTS_V1_BASE,
            form=form,
        )
        return {"accounts_credential_aws": _clean(resp)}

    def _delete_accounts_credential_aws(self, params: dict, credentials: dict) -> dict:
        aws_sid = _sid(params, "aws_sid")
        self._request(
            credentials, "DELETE", f"/Credentials/AWS/{aws_sid}", base=ACCOUNTS_V1_BASE
        )
        return {"deleted": True}

    def _list_accounts_credential_public_keys(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/Credentials/PublicKeys",
            base=ACCOUNTS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "credentials", "accounts_credential_public_keys")

    def _create_accounts_credential_public_key(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "public_key": "PublicKey",
                "friendly_name": "FriendlyName",
                "account_sid": "AccountSid",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/Credentials/PublicKeys",
            base=ACCOUNTS_V1_BASE,
            form=form,
        )
        return {"accounts_credential_public_key": _clean(resp)}

    def _get_accounts_credential_public_key(
        self, params: dict, credentials: dict
    ) -> dict:
        public_key_sid = _sid(params, "public_key_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Credentials/PublicKeys/{public_key_sid}",
            base=ACCOUNTS_V1_BASE,
        )
        return {"accounts_credential_public_key": _clean(resp)}

    def _update_accounts_credential_public_key(
        self, params: dict, credentials: dict
    ) -> dict:
        public_key_sid = _sid(params, "public_key_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        _require_any(form, "update_accounts_credential_public_key")
        resp = self._request(
            credentials,
            "POST",
            f"/Credentials/PublicKeys/{public_key_sid}",
            base=ACCOUNTS_V1_BASE,
            form=form,
        )
        return {"accounts_credential_public_key": _clean(resp)}

    def _delete_accounts_credential_public_key(
        self, params: dict, credentials: dict
    ) -> dict:
        public_key_sid = _sid(params, "public_key_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Credentials/PublicKeys/{public_key_sid}",
            base=ACCOUNTS_V1_BASE,
        )
        return {"deleted": True}

    def _get_accounts_messaging_geopermissions(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _fields(params, {"country_code": "CountryCode"})
        resp = self._request(
            credentials,
            "GET",
            "/Messaging/GeoPermissions",
            base=ACCOUNTS_V1_BASE,
            query=query,
        )
        return {"accounts_messaging_geopermissions": _clean(resp)}

    def _update_accounts_messaging_geopermissions(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(params, {"permissions": "Permissions"})
        resp = self._request(
            credentials,
            "PATCH",
            "/Messaging/GeoPermissions",
            base=ACCOUNTS_V1_BASE,
            form=form,
        )
        return {"accounts_messaging_geopermissions": _clean(resp)}

    def _get_accounts_safelist(self, params: dict, credentials: dict) -> dict:
        query = _fields(params, {"phone_number": "PhoneNumber"})
        resp = self._request(
            credentials, "GET", "/SafeList/Numbers", base=ACCOUNTS_V1_BASE, query=query
        )
        return {"accounts_safelist": _clean(resp)}

    def _create_accounts_safelist(self, params: dict, credentials: dict) -> dict:
        form = _fields(params, {"phone_number": "PhoneNumber"})
        resp = self._request(
            credentials, "POST", "/SafeList/Numbers", base=ACCOUNTS_V1_BASE, form=form
        )
        return {"accounts_safelist": _clean(resp)}

    def _delete_accounts_safelist(self, params: dict, credentials: dict) -> dict:
        query = _fields(params, {"phone_number": "PhoneNumber"})
        self._request(
            credentials,
            "DELETE",
            "/SafeList/Numbers",
            base=ACCOUNTS_V1_BASE,
            query=query,
        )
        return {"deleted": True}

    def _get_bulk_export_day(self, params: dict, credentials: dict) -> dict:
        resource_type = _segment(params, "resource_type")
        day = _segment(params, "day")
        resp = self._request(
            credentials,
            "GET",
            f"/Exports/{resource_type}/Days/{day}",
            base=BULKEXPORTS_V1_BASE,
            redirect=True,
        )
        return {"day": _clean(resp)}

    def _list_bulk_export_days(self, params: dict, credentials: dict) -> dict:
        resource_type = _segment(params, "resource_type")
        query = _page_query(params, {}, 400)
        resp = self._request(
            credentials,
            "GET",
            f"/Exports/{resource_type}/Days",
            base=BULKEXPORTS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "days", "bulk_export_days")

    def _get_bulk_export(self, params: dict, credentials: dict) -> dict:
        resource_type = _segment(params, "resource_type")
        resp = self._request(
            credentials, "GET", f"/Exports/{resource_type}", base=BULKEXPORTS_V1_BASE
        )
        return {"bulk_export": _clean(resp)}

    def _get_bulk_export_configuration(self, params: dict, credentials: dict) -> dict:
        resource_type = _segment(params, "resource_type")
        resp = self._request(
            credentials,
            "GET",
            f"/Exports/{resource_type}/Configuration",
            base=BULKEXPORTS_V1_BASE,
        )
        return {"bulk_export_configuration": _clean(resp)}

    def _update_bulk_export_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        resource_type = _segment(params, "resource_type")
        form = _fields(
            params,
            {
                "enabled": "Enabled",
                "webhook_url": "WebhookUrl",
                "webhook_method": "WebhookMethod",
            },
        )
        _require_any(form, "update_bulk_export_configuration")
        resp = self._request(
            credentials,
            "POST",
            f"/Exports/{resource_type}/Configuration",
            base=BULKEXPORTS_V1_BASE,
            form=form,
        )
        return {"bulk_export_configuration": _clean(resp)}

    def _list_bulk_export_custom_jobs(self, params: dict, credentials: dict) -> dict:
        resource_type = _segment(params, "resource_type")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Exports/{resource_type}/Jobs",
            base=BULKEXPORTS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "jobs", "bulk_export_custom_jobs")

    def _create_bulk_export_custom_job(self, params: dict, credentials: dict) -> dict:
        resource_type = _segment(params, "resource_type")
        form = _fields(
            params,
            {
                "start_day": "StartDay",
                "end_day": "EndDay",
                "friendly_name": "FriendlyName",
                "webhook_url": "WebhookUrl",
                "webhook_method": "WebhookMethod",
                "email": "Email",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Exports/{resource_type}/Jobs",
            base=BULKEXPORTS_V1_BASE,
            form=form,
        )
        return {"bulk_export_custom_job": _clean(resp)}

    def _get_bulk_export_job(self, params: dict, credentials: dict) -> dict:
        job_sid = _sid(params, "job_sid")
        resp = self._request(
            credentials, "GET", f"/Exports/Jobs/{job_sid}", base=BULKEXPORTS_V1_BASE
        )
        return {"bulk_export_job": _clean(resp)}

    def _delete_bulk_export_job(self, params: dict, credentials: dict) -> dict:
        job_sid = _sid(params, "job_sid")
        self._request(
            credentials, "DELETE", f"/Exports/Jobs/{job_sid}", base=BULKEXPORTS_V1_BASE
        )
        return {"deleted": True}

    def _create_content_approval_request(self, params: dict, credentials: dict) -> dict:
        content_sid = _sid(params, "content_sid")
        body = _json_fields(
            params,
            {
                "name": "name",
                "category": "category",
                "send_ttl_seconds": "send_ttl_seconds",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Content/{content_sid}/ApprovalRequests/whatsapp",
            base=CONTENT_V1_BASE,
            body=body,
        )
        return {"content_approval_request": _clean(resp)}

    def _get_content_approvals(self, params: dict, credentials: dict) -> dict:
        content_sid = _sid(params, "content_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Content/{content_sid}/ApprovalRequests",
            base=CONTENT_V1_BASE,
        )
        return {"content_approvals": _clean(resp)}

    def _get_content(self, params: dict, credentials: dict) -> dict:
        content_sid = _sid(params, "content_sid")
        resp = self._request(
            credentials, "GET", f"/Content/{content_sid}", base=CONTENT_V1_BASE
        )
        return {"content": _clean(resp)}

    def _update_content(self, params: dict, credentials: dict) -> dict:
        content_sid = _sid(params, "content_sid")
        body = _json_fields(
            params,
            {
                "friendly_name": "friendly_name",
                "variables": "variables",
                "language": "language",
                "types": "types",
            },
        )
        resp = self._request(
            credentials,
            "PUT",
            f"/Content/{content_sid}",
            base=CONTENT_V1_BASE,
            body=body,
        )
        return {"content": _clean(resp)}

    def _delete_content(self, params: dict, credentials: dict) -> dict:
        content_sid = _sid(params, "content_sid")
        self._request(
            credentials, "DELETE", f"/Content/{content_sid}", base=CONTENT_V1_BASE
        )
        return {"deleted": True}

    def _create_content(self, params: dict, credentials: dict) -> dict:
        body = _json_fields(
            params,
            {
                "friendly_name": "friendly_name",
                "variables": "variables",
                "language": "language",
                "types": "types",
            },
        )
        resp = self._request(
            credentials, "POST", "/Content", base=CONTENT_V1_BASE, body=body
        )
        return {"content": _clean(resp)}

    def _list_legacy_contents(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/LegacyContent", base=CONTENT_V1_BASE, query=query
        )
        return _page_result(resp, "contents", "legacy_contents")

    def _list_contents(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "sort_by_date": "SortByDate",
                    "sort_by_content_name": "SortByContentName",
                    "date_created_after": "DateCreatedAfter",
                    "date_created_before": "DateCreatedBefore",
                    "content_name": "ContentName",
                    "content": "Content",
                    "language": "Language",
                    "content_type": "ContentType",
                    "channel_eligibility": "ChannelEligibility",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/Content", base=CONTENT_V2_BASE, query=query
        )
        return _page_result(resp, "contents", "contents")

    def _list_content_and_approvals(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "sort_by_date": "SortByDate",
                    "sort_by_content_name": "SortByContentName",
                    "date_created_after": "DateCreatedAfter",
                    "date_created_before": "DateCreatedBefore",
                    "content_name": "ContentName",
                    "content": "Content",
                    "language": "Language",
                    "content_type": "ContentType",
                    "channel_eligibility": "ChannelEligibility",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            "/ContentAndApprovals",
            base=CONTENT_V2_BASE,
            query=query,
        )
        return _page_result(resp, "contents", "content_and_approvals")

    def _get_conversations_configuration(self, params: dict, credentials: dict) -> dict:
        resp = self._request(
            credentials, "GET", "/Configuration", base=CONVERSATIONS_V1_BASE
        )
        return {"conversations_configuration": _clean(resp)}

    def _update_conversations_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "default_chat_service_sid": "DefaultChatServiceSid",
                "default_messaging_service_sid": "DefaultMessagingServiceSid",
                "default_inactive_timer": "DefaultInactiveTimer",
                "default_closed_timer": "DefaultClosedTimer",
            },
        )
        _require_any(form, "update_conversations_configuration")
        resp = self._request(
            credentials, "POST", "/Configuration", base=CONVERSATIONS_V1_BASE, form=form
        )
        return {"conversations_configuration": _clean(resp)}

    def _list_conversations_configuration_addresses(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, _fields(params, {"type": "Type"}), 50)
        resp = self._request(
            credentials,
            "GET",
            "/Configuration/Addresses",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "address_configurations", "conversations_configuration_addresses"
        )

    def _create_conversations_configuration_address(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "type": "Type",
                "address": "Address",
                "friendly_name": "FriendlyName",
                "auto_creation_enabled": "AutoCreation.Enabled",
                "auto_creation_type": "AutoCreation.Type",
                "auto_creation_conversation_service_sid": "AutoCreation.ConversationServiceSid",
                "auto_creation_webhook_url": "AutoCreation.WebhookUrl",
                "auto_creation_webhook_method": "AutoCreation.WebhookMethod",
                "auto_creation_webhook_filters": "AutoCreation.WebhookFilters",
                "auto_creation_studio_flow_sid": "AutoCreation.StudioFlowSid",
                "auto_creation_studio_retry_count": "AutoCreation.StudioRetryCount",
                "address_country": "AddressCountry",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/Configuration/Addresses",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversations_configuration_address": _clean(resp)}

    def _get_conversations_configuration_address(
        self, params: dict, credentials: dict
    ) -> dict:
        address_sid = _sid(params, "address_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Configuration/Addresses/{address_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_configuration_address": _clean(resp)}

    def _update_conversations_configuration_address(
        self, params: dict, credentials: dict
    ) -> dict:
        address_sid = _sid(params, "address_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "auto_creation_enabled": "AutoCreation.Enabled",
                "auto_creation_type": "AutoCreation.Type",
                "auto_creation_conversation_service_sid": "AutoCreation.ConversationServiceSid",
                "auto_creation_webhook_url": "AutoCreation.WebhookUrl",
                "auto_creation_webhook_method": "AutoCreation.WebhookMethod",
                "auto_creation_webhook_filters": "AutoCreation.WebhookFilters",
                "auto_creation_studio_flow_sid": "AutoCreation.StudioFlowSid",
                "auto_creation_studio_retry_count": "AutoCreation.StudioRetryCount",
            },
        )
        _require_any(form, "update_conversations_configuration_address")
        resp = self._request(
            credentials,
            "POST",
            f"/Configuration/Addresses/{address_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversations_configuration_address": _clean(resp)}

    def _delete_conversations_configuration_address(
        self, params: dict, credentials: dict
    ) -> dict:
        address_sid = _sid(params, "address_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Configuration/Addresses/{address_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"deleted": True}

    def _get_conversations_configuration_webhook(
        self, params: dict, credentials: dict
    ) -> dict:
        resp = self._request(
            credentials, "GET", "/Configuration/Webhooks", base=CONVERSATIONS_V1_BASE
        )
        return {"conversations_configuration_webhook": _clean(resp)}

    def _update_conversations_configuration_webhook(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "method": "Method",
                "filters": "Filters",
                "pre_webhook_url": "PreWebhookUrl",
                "post_webhook_url": "PostWebhookUrl",
                "target": "Target",
            },
        )
        _require_any(form, "update_conversations_configuration_webhook")
        resp = self._request(
            credentials,
            "POST",
            "/Configuration/Webhooks",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversations_configuration_webhook": _clean(resp)}

    def _list_conversations(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {"start_date": "StartDate", "end_date": "EndDate", "state": "State"},
            ),
            100,
        )
        resp = self._request(
            credentials,
            "GET",
            "/Conversations",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "conversations", "conversations")

    def _create_conversation(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "unique_name": "UniqueName",
                "date_created": "DateCreated",
                "date_updated": "DateUpdated",
                "messaging_service_sid": "MessagingServiceSid",
                "attributes": "Attributes",
                "state": "State",
                "timers_inactive": "Timers.Inactive",
                "timers_closed": "Timers.Closed",
                "bindings_email_address": "Bindings.Email.Address",
                "bindings_email_name": "Bindings.Email.Name",
            },
        )
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            "/Conversations",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversation": _clean(resp)}

    def _get_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversation": _clean(resp)}

    def _update_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "date_created": "DateCreated",
                "date_updated": "DateUpdated",
                "attributes": "Attributes",
                "messaging_service_sid": "MessagingServiceSid",
                "state": "State",
                "timers_inactive": "Timers.Inactive",
                "timers_closed": "Timers.Closed",
                "unique_name": "UniqueName",
                "bindings_email_address": "Bindings.Email.Address",
                "bindings_email_name": "Bindings.Email.Name",
            },
        )
        _require_any(form, "update_conversation")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Conversations/{conversation_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversation": _clean(resp)}

    def _delete_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        self._request(
            credentials,
            "DELETE",
            f"/Conversations/{conversation_sid}",
            base=CONVERSATIONS_V1_BASE,
            headers=headers,
        )
        return {"deleted": True}

    def _list_conversation_messages(self, params: dict, credentials: dict) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        query = _page_query(params, _fields(params, {"order": "Order"}), 100)
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_sid}/Messages",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "messages", "conversation_messages")

    def _create_conversation_message(self, params: dict, credentials: dict) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        form = _fields(
            params,
            {
                "author": "Author",
                "body": "Body",
                "date_created": "DateCreated",
                "date_updated": "DateUpdated",
                "attributes": "Attributes",
                "media_sid": "MediaSid",
                "content_sid": "ContentSid",
                "content_variables": "ContentVariables",
                "subject": "Subject",
            },
        )
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Conversations/{conversation_sid}/Messages",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversation_message": _clean(resp)}

    def _get_conversation_message(self, params: dict, credentials: dict) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        message_sid = _sid(params, "message_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_sid}/Messages/{message_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversation_message": _clean(resp)}

    def _update_conversation_message(self, params: dict, credentials: dict) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        message_sid = _sid(params, "message_sid")
        form = _fields(
            params,
            {
                "author": "Author",
                "body": "Body",
                "date_created": "DateCreated",
                "date_updated": "DateUpdated",
                "attributes": "Attributes",
                "subject": "Subject",
            },
        )
        _require_any(form, "update_conversation_message")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Conversations/{conversation_sid}/Messages/{message_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversation_message": _clean(resp)}

    def _delete_conversation_message(self, params: dict, credentials: dict) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        message_sid = _sid(params, "message_sid")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        self._request(
            credentials,
            "DELETE",
            f"/Conversations/{conversation_sid}/Messages/{message_sid}",
            base=CONVERSATIONS_V1_BASE,
            headers=headers,
        )
        return {"deleted": True}

    def _get_conversation_message_receipt(
        self, params: dict, credentials: dict
    ) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        message_sid = _sid(params, "message_sid")
        receipt_sid = _sid(params, "receipt_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_sid}/Messages/{message_sid}/Receipts/{receipt_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversation_message_receipt": _clean(resp)}

    def _list_conversation_message_receipts(
        self, params: dict, credentials: dict
    ) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        message_sid = _sid(params, "message_sid")
        query = _page_query(params, {}, 50)
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_sid}/Messages/{message_sid}/Receipts",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "delivery_receipts", "conversation_message_receipts")

    def _list_conversation_participants(self, params: dict, credentials: dict) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        query = _page_query(params, {}, 100)
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_sid}/Participants",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "participants", "conversation_participants")

    def _create_conversation_participant(self, params: dict, credentials: dict) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        form = _fields(
            params,
            {
                "identity": "Identity",
                "messaging_binding_address": "MessagingBinding.Address",
                "messaging_binding_proxy_address": "MessagingBinding.ProxyAddress",
                "date_created": "DateCreated",
                "date_updated": "DateUpdated",
                "attributes": "Attributes",
                "messaging_binding_projected_address": "MessagingBinding.ProjectedAddress",
                "role_sid": "RoleSid",
            },
        )
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Conversations/{conversation_sid}/Participants",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversation_participant": _clean(resp)}

    def _get_conversation_participant(self, params: dict, credentials: dict) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        participant_sid = _sid(params, "participant_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_sid}/Participants/{participant_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversation_participant": _clean(resp)}

    def _update_conversation_participant(self, params: dict, credentials: dict) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        participant_sid = _sid(params, "participant_sid")
        form = _fields(
            params,
            {
                "date_created": "DateCreated",
                "date_updated": "DateUpdated",
                "attributes": "Attributes",
                "role_sid": "RoleSid",
                "messaging_binding_proxy_address": "MessagingBinding.ProxyAddress",
                "messaging_binding_projected_address": "MessagingBinding.ProjectedAddress",
                "identity": "Identity",
                "last_read_message_index": "LastReadMessageIndex",
                "last_read_timestamp": "LastReadTimestamp",
            },
        )
        _require_any(form, "update_conversation_participant")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Conversations/{conversation_sid}/Participants/{participant_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversation_participant": _clean(resp)}

    def _delete_conversation_participant(self, params: dict, credentials: dict) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        participant_sid = _sid(params, "participant_sid")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        self._request(
            credentials,
            "DELETE",
            f"/Conversations/{conversation_sid}/Participants/{participant_sid}",
            base=CONVERSATIONS_V1_BASE,
            headers=headers,
        )
        return {"deleted": True}

    def _list_conversation_scoped_webhooks(
        self, params: dict, credentials: dict
    ) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        query = _page_query(params, {}, 5)
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_sid}/Webhooks",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "webhooks", "conversation_scoped_webhooks")

    def _create_conversation_scoped_webhook(
        self, params: dict, credentials: dict
    ) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        form = _fields(
            params,
            {
                "target": "Target",
                "configuration_url": "Configuration.Url",
                "configuration_method": "Configuration.Method",
                "configuration_filters": "Configuration.Filters",
                "configuration_triggers": "Configuration.Triggers",
                "configuration_flow_sid": "Configuration.FlowSid",
                "configuration_replay_after": "Configuration.ReplayAfter",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Conversations/{conversation_sid}/Webhooks",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversation_scoped_webhook": _clean(resp)}

    def _get_conversation_scoped_webhook(self, params: dict, credentials: dict) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        webhook_sid = _sid(params, "webhook_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_sid}/Webhooks/{webhook_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversation_scoped_webhook": _clean(resp)}

    def _update_conversation_scoped_webhook(
        self, params: dict, credentials: dict
    ) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        webhook_sid = _sid(params, "webhook_sid")
        form = _fields(
            params,
            {
                "configuration_url": "Configuration.Url",
                "configuration_method": "Configuration.Method",
                "configuration_filters": "Configuration.Filters",
                "configuration_triggers": "Configuration.Triggers",
                "configuration_flow_sid": "Configuration.FlowSid",
            },
        )
        _require_any(form, "update_conversation_scoped_webhook")
        resp = self._request(
            credentials,
            "POST",
            f"/Conversations/{conversation_sid}/Webhooks/{webhook_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversation_scoped_webhook": _clean(resp)}

    def _delete_conversation_scoped_webhook(
        self, params: dict, credentials: dict
    ) -> dict:
        conversation_sid = _sid(params, "conversation_sid")
        webhook_sid = _sid(params, "webhook_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Conversations/{conversation_sid}/Webhooks/{webhook_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"deleted": True}

    def _create_conversation_with_participants(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "unique_name": "UniqueName",
                "date_created": "DateCreated",
                "date_updated": "DateUpdated",
                "messaging_service_sid": "MessagingServiceSid",
                "attributes": "Attributes",
                "state": "State",
                "timers_inactive": "Timers.Inactive",
                "timers_closed": "Timers.Closed",
                "bindings_email_address": "Bindings.Email.Address",
                "bindings_email_name": "Bindings.Email.Name",
                "participant": "Participant",
            },
        )
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            "/ConversationWithParticipants",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversation_with_participants": _clean(resp)}

    def _list_conversations_credentials(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {}, 100)
        resp = self._request(
            credentials, "GET", "/Credentials", base=CONVERSATIONS_V1_BASE, query=query
        )
        return _page_result(resp, "credentials", "conversations_credentials")

    def _create_conversations_credential(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "type": "Type",
                "friendly_name": "FriendlyName",
                "certificate": "Certificate",
                "private_key": "PrivateKey",
                "sandbox": "Sandbox",
                "api_key": "ApiKey",
                "secret": "Secret",
            },
        )
        resp = self._request(
            credentials, "POST", "/Credentials", base=CONVERSATIONS_V1_BASE, form=form
        )
        return {"conversations_credential": _clean(resp)}

    def _get_conversations_credential(self, params: dict, credentials: dict) -> dict:
        credential_sid = _sid(params, "credential_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Credentials/{credential_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_credential": _clean(resp)}

    def _update_conversations_credential(self, params: dict, credentials: dict) -> dict:
        credential_sid = _sid(params, "credential_sid")
        form = _fields(
            params,
            {
                "type": "Type",
                "friendly_name": "FriendlyName",
                "certificate": "Certificate",
                "private_key": "PrivateKey",
                "sandbox": "Sandbox",
                "api_key": "ApiKey",
                "secret": "Secret",
            },
        )
        _require_any(form, "update_conversations_credential")
        resp = self._request(
            credentials,
            "POST",
            f"/Credentials/{credential_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversations_credential": _clean(resp)}

    def _delete_conversations_credential(self, params: dict, credentials: dict) -> dict:
        credential_sid = _sid(params, "credential_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Credentials/{credential_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"deleted": True}

    def _list_conversations_participant_conversations(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(
            params, _fields(params, {"identity": "Identity", "address": "Address"}), 50
        )
        resp = self._request(
            credentials,
            "GET",
            "/ParticipantConversations",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "conversations", "conversations_participant_conversations"
        )

    def _list_conversations_roles(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {}, 50)
        resp = self._request(
            credentials, "GET", "/Roles", base=CONVERSATIONS_V1_BASE, query=query
        )
        return _page_result(resp, "roles", "conversations_roles")

    def _create_conversations_role(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "type": "Type",
                "permission": "Permission",
            },
        )
        resp = self._request(
            credentials, "POST", "/Roles", base=CONVERSATIONS_V1_BASE, form=form
        )
        return {"conversations_role": _clean(resp)}

    def _get_conversations_role(self, params: dict, credentials: dict) -> dict:
        role_sid = _sid(params, "role_sid")
        resp = self._request(
            credentials, "GET", f"/Roles/{role_sid}", base=CONVERSATIONS_V1_BASE
        )
        return {"conversations_role": _clean(resp)}

    def _update_conversations_role(self, params: dict, credentials: dict) -> dict:
        role_sid = _sid(params, "role_sid")
        form = _fields(params, {"permission": "Permission"})
        resp = self._request(
            credentials,
            "POST",
            f"/Roles/{role_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversations_role": _clean(resp)}

    def _delete_conversations_role(self, params: dict, credentials: dict) -> dict:
        role_sid = _sid(params, "role_sid")
        self._request(
            credentials, "DELETE", f"/Roles/{role_sid}", base=CONVERSATIONS_V1_BASE
        )
        return {"deleted": True}

    def _list_conversations_services(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {}, 100)
        resp = self._request(
            credentials, "GET", "/Services", base=CONVERSATIONS_V1_BASE, query=query
        )
        return _page_result(resp, "services", "conversations_services")

    def _create_conversations_service(self, params: dict, credentials: dict) -> dict:
        form = _fields(params, {"friendly_name": "FriendlyName"})
        resp = self._request(
            credentials, "POST", "/Services", base=CONVERSATIONS_V1_BASE, form=form
        )
        return {"conversations_service": _clean(resp)}

    def _get_conversations_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        resp = self._request(
            credentials, "GET", f"/Services/{service_sid}", base=CONVERSATIONS_V1_BASE
        )
        return {"conversations_service": _clean(resp)}

    def _delete_conversations_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"deleted": True}

    def _get_conversations_service_binding(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        binding_sid = _sid(params, "binding_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Bindings/{binding_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_service_binding": _clean(resp)}

    def _delete_conversations_service_binding(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        binding_sid = _sid(params, "binding_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{chat_service_sid}/Bindings/{binding_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"deleted": True}

    def _list_conversations_service_bindings(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        query = _page_query(
            params,
            _fields(params, {"binding_type": "BindingType", "identity": "Identity"}),
            100,
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Bindings",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "bindings", "conversations_service_bindings")

    def _get_conversations_service_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Configuration",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_service_configuration": _clean(resp)}

    def _update_conversations_service_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        form = _fields(
            params,
            {
                "default_conversation_creator_role_sid": "DefaultConversationCreatorRoleSid",
                "default_conversation_role_sid": "DefaultConversationRoleSid",
                "default_chat_service_role_sid": "DefaultChatServiceRoleSid",
                "reachability_enabled": "ReachabilityEnabled",
            },
        )
        _require_any(form, "update_conversations_service_configuration")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Configuration",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversations_service_configuration": _clean(resp)}

    def _list_conversations_service_conversations(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {"start_date": "StartDate", "end_date": "EndDate", "state": "State"},
            ),
            100,
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Conversations",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "conversations", "conversations_service_conversations"
        )

    def _create_conversations_service_conversation(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "unique_name": "UniqueName",
                "attributes": "Attributes",
                "messaging_service_sid": "MessagingServiceSid",
                "date_created": "DateCreated",
                "date_updated": "DateUpdated",
                "state": "State",
                "timers_inactive": "Timers.Inactive",
                "timers_closed": "Timers.Closed",
                "bindings_email_address": "Bindings.Email.Address",
                "bindings_email_name": "Bindings.Email.Name",
            },
        )
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Conversations",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversations_service_conversation": _clean(resp)}

    def _get_conversations_service_conversation(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_service_conversation": _clean(resp)}

    def _update_conversations_service_conversation(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "date_created": "DateCreated",
                "date_updated": "DateUpdated",
                "attributes": "Attributes",
                "messaging_service_sid": "MessagingServiceSid",
                "state": "State",
                "timers_inactive": "Timers.Inactive",
                "timers_closed": "Timers.Closed",
                "unique_name": "UniqueName",
                "bindings_email_address": "Bindings.Email.Address",
                "bindings_email_name": "Bindings.Email.Name",
            },
        )
        _require_any(form, "update_conversations_service_conversation")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversations_service_conversation": _clean(resp)}

    def _delete_conversations_service_conversation(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        self._request(
            credentials,
            "DELETE",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}",
            base=CONVERSATIONS_V1_BASE,
            headers=headers,
        )
        return {"deleted": True}

    def _list_conversations_service_conversation_messages(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        query = _page_query(params, _fields(params, {"order": "Order"}), 100)
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Messages",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "messages", "conversations_service_conversation_messages"
        )

    def _create_conversations_service_conversation_message(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        form = _fields(
            params,
            {
                "author": "Author",
                "body": "Body",
                "date_created": "DateCreated",
                "date_updated": "DateUpdated",
                "attributes": "Attributes",
                "media_sid": "MediaSid",
                "content_sid": "ContentSid",
                "content_variables": "ContentVariables",
                "subject": "Subject",
            },
        )
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Messages",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversations_service_conversation_message": _clean(resp)}

    def _get_conversations_service_conversation_message(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        message_sid = _sid(params, "message_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Messages/{message_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_service_conversation_message": _clean(resp)}

    def _update_conversations_service_conversation_message(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        message_sid = _sid(params, "message_sid")
        form = _fields(
            params,
            {
                "author": "Author",
                "body": "Body",
                "date_created": "DateCreated",
                "date_updated": "DateUpdated",
                "attributes": "Attributes",
                "subject": "Subject",
            },
        )
        _require_any(form, "update_conversations_service_conversation_message")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Messages/{message_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversations_service_conversation_message": _clean(resp)}

    def _delete_conversations_service_conversation_message(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        message_sid = _sid(params, "message_sid")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        self._request(
            credentials,
            "DELETE",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Messages/{message_sid}",
            base=CONVERSATIONS_V1_BASE,
            headers=headers,
        )
        return {"deleted": True}

    def _get_conversations_service_conversation_message_receipt(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        message_sid = _sid(params, "message_sid")
        receipt_sid = _sid(params, "receipt_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Messages/{message_sid}/Receipts/{receipt_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_service_conversation_message_receipt": _clean(resp)}

    def _list_conversations_service_conversation_message_receipts(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        message_sid = _sid(params, "message_sid")
        query = _page_query(params, {}, 50)
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Messages/{message_sid}/Receipts",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(
            resp,
            "delivery_receipts",
            "conversations_service_conversation_message_receipts",
        )

    def _list_conversations_service_conversation_participants(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        query = _page_query(params, {}, 100)
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Participants",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "participants", "conversations_service_conversation_participants"
        )

    def _create_conversations_service_conversation_participant(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        form = _fields(
            params,
            {
                "identity": "Identity",
                "messaging_binding_address": "MessagingBinding.Address",
                "messaging_binding_proxy_address": "MessagingBinding.ProxyAddress",
                "date_created": "DateCreated",
                "date_updated": "DateUpdated",
                "attributes": "Attributes",
                "messaging_binding_projected_address": "MessagingBinding.ProjectedAddress",
                "role_sid": "RoleSid",
            },
        )
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Participants",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversations_service_conversation_participant": _clean(resp)}

    def _get_conversations_service_conversation_participant(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        participant_sid = _sid(params, "participant_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Participants/{participant_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_service_conversation_participant": _clean(resp)}

    def _update_conversations_service_conversation_participant(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        participant_sid = _sid(params, "participant_sid")
        form = _fields(
            params,
            {
                "date_created": "DateCreated",
                "date_updated": "DateUpdated",
                "identity": "Identity",
                "attributes": "Attributes",
                "role_sid": "RoleSid",
                "messaging_binding_proxy_address": "MessagingBinding.ProxyAddress",
                "messaging_binding_projected_address": "MessagingBinding.ProjectedAddress",
                "last_read_message_index": "LastReadMessageIndex",
                "last_read_timestamp": "LastReadTimestamp",
            },
        )
        _require_any(form, "update_conversations_service_conversation_participant")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Participants/{participant_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversations_service_conversation_participant": _clean(resp)}

    def _delete_conversations_service_conversation_participant(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        participant_sid = _sid(params, "participant_sid")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        self._request(
            credentials,
            "DELETE",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Participants/{participant_sid}",
            base=CONVERSATIONS_V1_BASE,
            headers=headers,
        )
        return {"deleted": True}

    def _list_conversations_service_conversation_scoped_webhooks(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        query = _page_query(params, {}, 5)
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Webhooks",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "webhooks", "conversations_service_conversation_scoped_webhooks"
        )

    def _create_conversations_service_conversation_scoped_webhook(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        form = _fields(
            params,
            {
                "target": "Target",
                "configuration_url": "Configuration.Url",
                "configuration_method": "Configuration.Method",
                "configuration_filters": "Configuration.Filters",
                "configuration_triggers": "Configuration.Triggers",
                "configuration_flow_sid": "Configuration.FlowSid",
                "configuration_replay_after": "Configuration.ReplayAfter",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Webhooks",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversations_service_conversation_scoped_webhook": _clean(resp)}

    def _get_conversations_service_conversation_scoped_webhook(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        webhook_sid = _sid(params, "webhook_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Webhooks/{webhook_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_service_conversation_scoped_webhook": _clean(resp)}

    def _update_conversations_service_conversation_scoped_webhook(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        webhook_sid = _sid(params, "webhook_sid")
        form = _fields(
            params,
            {
                "configuration_url": "Configuration.Url",
                "configuration_method": "Configuration.Method",
                "configuration_filters": "Configuration.Filters",
                "configuration_triggers": "Configuration.Triggers",
                "configuration_flow_sid": "Configuration.FlowSid",
            },
        )
        _require_any(form, "update_conversations_service_conversation_scoped_webhook")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Webhooks/{webhook_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversations_service_conversation_scoped_webhook": _clean(resp)}

    def _delete_conversations_service_conversation_scoped_webhook(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        conversation_sid = _sid(params, "conversation_sid")
        webhook_sid = _sid(params, "webhook_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{chat_service_sid}/Conversations/{conversation_sid}/Webhooks/{webhook_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"deleted": True}

    def _create_conversations_service_conversation_with_participants(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "unique_name": "UniqueName",
                "date_created": "DateCreated",
                "date_updated": "DateUpdated",
                "messaging_service_sid": "MessagingServiceSid",
                "attributes": "Attributes",
                "state": "State",
                "timers_inactive": "Timers.Inactive",
                "timers_closed": "Timers.Closed",
                "bindings_email_address": "Bindings.Email.Address",
                "bindings_email_name": "Bindings.Email.Name",
                "participant": "Participant",
            },
        )
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/ConversationWithParticipants",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversations_service_conversation_with_participants": _clean(resp)}

    def _get_conversations_service_notification(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Configuration/Notifications",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_service_notification": _clean(resp)}

    def _update_conversations_service_notification(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        form = _fields(
            params,
            {
                "log_enabled": "LogEnabled",
                "new_message_enabled": "NewMessage.Enabled",
                "new_message_template": "NewMessage.Template",
                "new_message_sound": "NewMessage.Sound",
                "new_message_badge_count_enabled": "NewMessage.BadgeCountEnabled",
                "added_to_conversation_enabled": "AddedToConversation.Enabled",
                "added_to_conversation_template": "AddedToConversation.Template",
                "added_to_conversation_sound": "AddedToConversation.Sound",
                "removed_from_conversation_enabled": "RemovedFromConversation.Enabled",
                "removed_from_conversation_template": "RemovedFromConversation.Template",
                "removed_from_conversation_sound": "RemovedFromConversation.Sound",
                "new_message_with_media_enabled": "NewMessage.WithMedia.Enabled",
                "new_message_with_media_template": "NewMessage.WithMedia.Template",
            },
        )
        _require_any(form, "update_conversations_service_notification")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Configuration/Notifications",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversations_service_notification": _clean(resp)}

    def _list_conversations_service_participant_conversations(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        query = _page_query(
            params, _fields(params, {"identity": "Identity", "address": "Address"}), 50
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/ParticipantConversations",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "conversations", "conversations_service_participant_conversations"
        )

    def _list_conversations_service_roles(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        query = _page_query(params, {}, 50)
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Roles",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "roles", "conversations_service_roles")

    def _create_conversations_service_role(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "type": "Type",
                "permission": "Permission",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Roles",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversations_service_role": _clean(resp)}

    def _get_conversations_service_role(self, params: dict, credentials: dict) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        role_sid = _sid(params, "role_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Roles/{role_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_service_role": _clean(resp)}

    def _update_conversations_service_role(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        role_sid = _sid(params, "role_sid")
        form = _fields(params, {"permission": "Permission"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Roles/{role_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversations_service_role": _clean(resp)}

    def _delete_conversations_service_role(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        role_sid = _sid(params, "role_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{chat_service_sid}/Roles/{role_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"deleted": True}

    def _list_conversations_service_users(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        query = _page_query(params, {}, 50)
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Users",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "users", "conversations_service_users")

    def _create_conversations_service_user(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        form = _fields(
            params,
            {
                "identity": "Identity",
                "friendly_name": "FriendlyName",
                "attributes": "Attributes",
                "role_sid": "RoleSid",
            },
        )
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Users",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversations_service_user": _clean(resp)}

    def _get_conversations_service_user(self, params: dict, credentials: dict) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        user_sid = _sid(params, "user_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Users/{user_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_service_user": _clean(resp)}

    def _update_conversations_service_user(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        user_sid = _sid(params, "user_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "attributes": "Attributes",
                "role_sid": "RoleSid",
            },
        )
        _require_any(form, "update_conversations_service_user")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Users/{user_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversations_service_user": _clean(resp)}

    def _delete_conversations_service_user(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        user_sid = _sid(params, "user_sid")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        self._request(
            credentials,
            "DELETE",
            f"/Services/{chat_service_sid}/Users/{user_sid}",
            base=CONVERSATIONS_V1_BASE,
            headers=headers,
        )
        return {"deleted": True}

    def _get_conversations_service_user_conversation(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        user_sid = _sid(params, "user_sid")
        conversation_sid = _sid(params, "conversation_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Users/{user_sid}/Conversations/{conversation_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_service_user_conversation": _clean(resp)}

    def _update_conversations_service_user_conversation(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        user_sid = _sid(params, "user_sid")
        conversation_sid = _sid(params, "conversation_sid")
        form = _fields(
            params,
            {
                "notification_level": "NotificationLevel",
                "last_read_timestamp": "LastReadTimestamp",
                "last_read_message_index": "LastReadMessageIndex",
            },
        )
        _require_any(form, "update_conversations_service_user_conversation")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Users/{user_sid}/Conversations/{conversation_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversations_service_user_conversation": _clean(resp)}

    def _delete_conversations_service_user_conversation(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        user_sid = _sid(params, "user_sid")
        conversation_sid = _sid(params, "conversation_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{chat_service_sid}/Users/{user_sid}/Conversations/{conversation_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"deleted": True}

    def _list_conversations_service_user_conversations(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        user_sid = _sid(params, "user_sid")
        query = _page_query(params, {}, 50)
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Users/{user_sid}/Conversations",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "conversations", "conversations_service_user_conversations"
        )

    def _get_conversations_service_webhook_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{chat_service_sid}/Configuration/Webhooks",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_service_webhook_configuration": _clean(resp)}

    def _update_conversations_service_webhook_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        chat_service_sid = _sid(params, "chat_service_sid")
        form = _fields(
            params,
            {
                "pre_webhook_url": "PreWebhookUrl",
                "post_webhook_url": "PostWebhookUrl",
                "filters": "Filters",
                "method": "Method",
            },
        )
        _require_any(form, "update_conversations_service_webhook_configuration")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{chat_service_sid}/Configuration/Webhooks",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversations_service_webhook_configuration": _clean(resp)}

    def _list_conversations_users(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {}, 50)
        resp = self._request(
            credentials, "GET", "/Users", base=CONVERSATIONS_V1_BASE, query=query
        )
        return _page_result(resp, "users", "conversations_users")

    def _create_conversations_user(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "identity": "Identity",
                "friendly_name": "FriendlyName",
                "attributes": "Attributes",
                "role_sid": "RoleSid",
            },
        )
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            "/Users",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversations_user": _clean(resp)}

    def _get_conversations_user(self, params: dict, credentials: dict) -> dict:
        user_sid = _sid(params, "user_sid")
        resp = self._request(
            credentials, "GET", f"/Users/{user_sid}", base=CONVERSATIONS_V1_BASE
        )
        return {"conversations_user": _clean(resp)}

    def _update_conversations_user(self, params: dict, credentials: dict) -> dict:
        user_sid = _sid(params, "user_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "attributes": "Attributes",
                "role_sid": "RoleSid",
            },
        )
        _require_any(form, "update_conversations_user")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/Users/{user_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"conversations_user": _clean(resp)}

    def _delete_conversations_user(self, params: dict, credentials: dict) -> dict:
        user_sid = _sid(params, "user_sid")
        headers = _fields(params, {"webhook_enabled": "X-Twilio-Webhook-Enabled"})
        self._request(
            credentials,
            "DELETE",
            f"/Users/{user_sid}",
            base=CONVERSATIONS_V1_BASE,
            headers=headers,
        )
        return {"deleted": True}

    def _get_conversations_user_conversation(
        self, params: dict, credentials: dict
    ) -> dict:
        user_sid = _sid(params, "user_sid")
        conversation_sid = _sid(params, "conversation_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Users/{user_sid}/Conversations/{conversation_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"conversations_user_conversation": _clean(resp)}

    def _update_conversations_user_conversation(
        self, params: dict, credentials: dict
    ) -> dict:
        user_sid = _sid(params, "user_sid")
        conversation_sid = _sid(params, "conversation_sid")
        form = _fields(
            params,
            {
                "notification_level": "NotificationLevel",
                "last_read_timestamp": "LastReadTimestamp",
                "last_read_message_index": "LastReadMessageIndex",
            },
        )
        _require_any(form, "update_conversations_user_conversation")
        resp = self._request(
            credentials,
            "POST",
            f"/Users/{user_sid}/Conversations/{conversation_sid}",
            base=CONVERSATIONS_V1_BASE,
            form=form,
        )
        return {"conversations_user_conversation": _clean(resp)}

    def _delete_conversations_user_conversation(
        self, params: dict, credentials: dict
    ) -> dict:
        user_sid = _sid(params, "user_sid")
        conversation_sid = _sid(params, "conversation_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Users/{user_sid}/Conversations/{conversation_sid}",
            base=CONVERSATIONS_V1_BASE,
        )
        return {"deleted": True}

    def _list_conversations_user_conversations(
        self, params: dict, credentials: dict
    ) -> dict:
        user_sid = _sid(params, "user_sid")
        query = _page_query(params, {}, 50)
        resp = self._request(
            credentials,
            "GET",
            f"/Users/{user_sid}/Conversations",
            base=CONVERSATIONS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "conversations", "conversations_user_conversations")

    def _list_event_types(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, _fields(params, {"schema_id": "SchemaId"}))
        resp = self._request(
            credentials, "GET", "/Types", base=EVENTS_V1_BASE, query=query
        )
        return _page_result(resp, "types", "event_types")

    def _get_event_type(self, params: dict, credentials: dict) -> dict:
        type = _segment(params, "type")
        resp = self._request(credentials, "GET", f"/Types/{type}", base=EVENTS_V1_BASE)
        return {"event_type": _clean(resp)}

    def _get_events_schema(self, params: dict, credentials: dict) -> dict:
        id = _segment(params, "id")
        resp = self._request(credentials, "GET", f"/Schemas/{id}", base=EVENTS_V1_BASE)
        return {"events_schema": _clean(resp)}

    def _list_events_schema_versions(self, params: dict, credentials: dict) -> dict:
        id = _segment(params, "id")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Schemas/{id}/Versions",
            base=EVENTS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "schema_versions", "events_schema_versions")

    def _get_events_schema_version(self, params: dict, credentials: dict) -> dict:
        id = _segment(params, "id")
        schema_version = _segment(params, "schema_version")
        resp = self._request(
            credentials,
            "GET",
            f"/Schemas/{id}/Versions/{schema_version}",
            base=EVENTS_V1_BASE,
        )
        return {"events_schema_version": _clean(resp)}

    def _get_events_sink(self, params: dict, credentials: dict) -> dict:
        sink_sid = _sid(params, "sink_sid")
        resp = self._request(
            credentials, "GET", f"/Sinks/{sink_sid}", base=EVENTS_V1_BASE
        )
        return {"events_sink": _clean(resp)}

    def _update_events_sink(self, params: dict, credentials: dict) -> dict:
        sink_sid = _sid(params, "sink_sid")
        form = _fields(params, {"description": "Description"})
        resp = self._request(
            credentials, "POST", f"/Sinks/{sink_sid}", base=EVENTS_V1_BASE, form=form
        )
        return {"events_sink": _clean(resp)}

    def _delete_events_sink(self, params: dict, credentials: dict) -> dict:
        sink_sid = _sid(params, "sink_sid")
        self._request(credentials, "DELETE", f"/Sinks/{sink_sid}", base=EVENTS_V1_BASE)
        return {"deleted": True}

    def _list_events_sinks(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params, _fields(params, {"in_use": "InUse", "status": "Status"})
        )
        resp = self._request(
            credentials, "GET", "/Sinks", base=EVENTS_V1_BASE, query=query
        )
        return _page_result(resp, "sinks", "events_sinks")

    def _create_events_sink(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "description": "Description",
                "sink_configuration": "SinkConfiguration",
                "sink_type": "SinkType",
            },
        )
        resp = self._request(
            credentials, "POST", "/Sinks", base=EVENTS_V1_BASE, form=form
        )
        return {"events_sink": _clean(resp)}

    def _create_events_sink_test(self, params: dict, credentials: dict) -> dict:
        sink_sid = _sid(params, "sink_sid")
        resp = self._request(
            credentials, "POST", f"/Sinks/{sink_sid}/Test", base=EVENTS_V1_BASE, form={}
        )
        return {"events_sink_test": _clean(resp)}

    def _create_events_sink_validate(self, params: dict, credentials: dict) -> dict:
        sink_sid = _sid(params, "sink_sid")
        form = _fields(params, {"test_id": "TestId"})
        resp = self._request(
            credentials,
            "POST",
            f"/Sinks/{sink_sid}/Validate",
            base=EVENTS_V1_BASE,
            form=form,
        )
        return {"events_sink_validate": _clean(resp)}

    def _list_events_subscribed_events(self, params: dict, credentials: dict) -> dict:
        subscription_sid = _sid(params, "subscription_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Subscriptions/{subscription_sid}/SubscribedEvents",
            base=EVENTS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "types", "events_subscribed_events")

    def _create_events_subscribed_event(self, params: dict, credentials: dict) -> dict:
        subscription_sid = _sid(params, "subscription_sid")
        form = _fields(params, {"type": "Type", "schema_version": "SchemaVersion"})
        resp = self._request(
            credentials,
            "POST",
            f"/Subscriptions/{subscription_sid}/SubscribedEvents",
            base=EVENTS_V1_BASE,
            form=form,
        )
        return {"events_subscribed_event": _clean(resp)}

    def _get_events_subscribed_event(self, params: dict, credentials: dict) -> dict:
        subscription_sid = _sid(params, "subscription_sid")
        type = _segment(params, "type")
        resp = self._request(
            credentials,
            "GET",
            f"/Subscriptions/{subscription_sid}/SubscribedEvents/{type}",
            base=EVENTS_V1_BASE,
        )
        return {"events_subscribed_event": _clean(resp)}

    def _update_events_subscribed_event(self, params: dict, credentials: dict) -> dict:
        subscription_sid = _sid(params, "subscription_sid")
        type = _segment(params, "type")
        form = _fields(params, {"schema_version": "SchemaVersion"})
        _require_any(form, "update_events_subscribed_event")
        resp = self._request(
            credentials,
            "POST",
            f"/Subscriptions/{subscription_sid}/SubscribedEvents/{type}",
            base=EVENTS_V1_BASE,
            form=form,
        )
        return {"events_subscribed_event": _clean(resp)}

    def _delete_events_subscribed_event(self, params: dict, credentials: dict) -> dict:
        subscription_sid = _sid(params, "subscription_sid")
        type = _segment(params, "type")
        self._request(
            credentials,
            "DELETE",
            f"/Subscriptions/{subscription_sid}/SubscribedEvents/{type}",
            base=EVENTS_V1_BASE,
        )
        return {"deleted": True}

    def _list_events_subscriptions(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, _fields(params, {"sink_sid": "SinkSid"}))
        resp = self._request(
            credentials, "GET", "/Subscriptions", base=EVENTS_V1_BASE, query=query
        )
        return _page_result(resp, "subscriptions", "events_subscriptions")

    def _create_events_subscription(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {"description": "Description", "sink_sid": "SinkSid", "types": "Types"},
        )
        resp = self._request(
            credentials, "POST", "/Subscriptions", base=EVENTS_V1_BASE, form=form
        )
        return {"events_subscription": _clean(resp)}

    def _get_events_subscription(self, params: dict, credentials: dict) -> dict:
        subscription_sid = _sid(params, "subscription_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Subscriptions/{subscription_sid}",
            base=EVENTS_V1_BASE,
        )
        return {"events_subscription": _clean(resp)}

    def _update_events_subscription(self, params: dict, credentials: dict) -> dict:
        subscription_sid = _sid(params, "subscription_sid")
        form = _fields(params, {"description": "Description"})
        _require_any(form, "update_events_subscription")
        resp = self._request(
            credentials,
            "POST",
            f"/Subscriptions/{subscription_sid}",
            base=EVENTS_V1_BASE,
            form=form,
        )
        return {"events_subscription": _clean(resp)}

    def _delete_events_subscription(self, params: dict, credentials: dict) -> dict:
        subscription_sid = _sid(params, "subscription_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Subscriptions/{subscription_sid}",
            base=EVENTS_V1_BASE,
        )
        return {"deleted": True}

    def _list_flex_channels(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/Channels", base=FLEX_V1_BASE, query=query
        )
        return _page_result(resp, "flex_chat_channels", "flex_channels")

    def _create_flex_channel(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "flex_flow_sid": "FlexFlowSid",
                "identity": "Identity",
                "chat_user_friendly_name": "ChatUserFriendlyName",
                "chat_friendly_name": "ChatFriendlyName",
                "target": "Target",
                "chat_unique_name": "ChatUniqueName",
                "pre_engagement_data": "PreEngagementData",
                "task_sid": "TaskSid",
                "task_attributes": "TaskAttributes",
                "long_lived": "LongLived",
            },
        )
        resp = self._request(
            credentials, "POST", "/Channels", base=FLEX_V1_BASE, form=form
        )
        return {"flex_channel": _clean(resp)}

    def _get_flex_channel(self, params: dict, credentials: dict) -> dict:
        channel_sid = _sid(params, "channel_sid")
        resp = self._request(
            credentials, "GET", f"/Channels/{channel_sid}", base=FLEX_V1_BASE
        )
        return {"flex_channel": _clean(resp)}

    def _delete_flex_channel(self, params: dict, credentials: dict) -> dict:
        channel_sid = _sid(params, "channel_sid")
        self._request(
            credentials, "DELETE", f"/Channels/{channel_sid}", base=FLEX_V1_BASE
        )
        return {"deleted": True}

    def _get_flex_configuration(self, params: dict, credentials: dict) -> dict:
        query = _fields(params, {"ui_version": "UiVersion"})
        resp = self._request(
            credentials, "GET", "/Configuration", base=FLEX_V1_BASE, query=query
        )
        return {"flex_configuration": _clean(resp)}

    def _update_flex_configuration(self, params: dict, credentials: dict) -> dict:
        body = _json_object(params, "body")
        resp = self._request(
            credentials, "POST", "/Configuration", base=FLEX_V1_BASE, body=body
        )
        return {"flex_configuration": _clean(resp)}

    def _list_flex_configured_plugins(self, params: dict, credentials: dict) -> dict:
        configuration_sid = _sid(params, "configuration_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/PluginService/Configurations/{configuration_sid}/Plugins",
            base=FLEX_V1_BASE,
            query=query,
        )
        return _page_result(resp, "plugins", "flex_configured_plugins")

    def _get_flex_configured_plugin(self, params: dict, credentials: dict) -> dict:
        configuration_sid = _sid(params, "configuration_sid")
        plugin_sid = _sid(params, "plugin_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/PluginService/Configurations/{configuration_sid}/Plugins/{plugin_sid}",
            base=FLEX_V1_BASE,
        )
        return {"flex_configured_plugin": _clean(resp)}

    def _list_flex_flows(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, _fields(params, {"friendly_name": "FriendlyName"}))
        resp = self._request(
            credentials, "GET", "/FlexFlows", base=FLEX_V1_BASE, query=query
        )
        return _page_result(resp, "flex_flows", "flex_flows")

    def _create_flex_flow(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "chat_service_sid": "ChatServiceSid",
                "channel_type": "ChannelType",
                "contact_identity": "ContactIdentity",
                "enabled": "Enabled",
                "integration_type": "IntegrationType",
                "integration_flow_sid": "Integration.FlowSid",
                "integration_url": "Integration.Url",
                "integration_workspace_sid": "Integration.WorkspaceSid",
                "integration_workflow_sid": "Integration.WorkflowSid",
                "integration_channel": "Integration.Channel",
                "integration_timeout": "Integration.Timeout",
                "integration_priority": "Integration.Priority",
                "integration_creation_on_message": "Integration.CreationOnMessage",
                "long_lived": "LongLived",
                "janitor_enabled": "JanitorEnabled",
                "integration_retry_count": "Integration.RetryCount",
            },
        )
        resp = self._request(
            credentials, "POST", "/FlexFlows", base=FLEX_V1_BASE, form=form
        )
        return {"flex_flow": _clean(resp)}

    def _get_flex_flow(self, params: dict, credentials: dict) -> dict:
        flex_flow_sid = _sid(params, "flex_flow_sid")
        resp = self._request(
            credentials, "GET", f"/FlexFlows/{flex_flow_sid}", base=FLEX_V1_BASE
        )
        return {"flex_flow": _clean(resp)}

    def _update_flex_flow(self, params: dict, credentials: dict) -> dict:
        flex_flow_sid = _sid(params, "flex_flow_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "chat_service_sid": "ChatServiceSid",
                "channel_type": "ChannelType",
                "contact_identity": "ContactIdentity",
                "enabled": "Enabled",
                "integration_type": "IntegrationType",
                "integration_flow_sid": "Integration.FlowSid",
                "integration_url": "Integration.Url",
                "integration_workspace_sid": "Integration.WorkspaceSid",
                "integration_workflow_sid": "Integration.WorkflowSid",
                "integration_channel": "Integration.Channel",
                "integration_timeout": "Integration.Timeout",
                "integration_priority": "Integration.Priority",
                "integration_creation_on_message": "Integration.CreationOnMessage",
                "long_lived": "LongLived",
                "janitor_enabled": "JanitorEnabled",
                "integration_retry_count": "Integration.RetryCount",
            },
        )
        _require_any(form, "update_flex_flow")
        resp = self._request(
            credentials,
            "POST",
            f"/FlexFlows/{flex_flow_sid}",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_flow": _clean(resp)}

    def _delete_flex_flow(self, params: dict, credentials: dict) -> dict:
        flex_flow_sid = _sid(params, "flex_flow_sid")
        self._request(
            credentials, "DELETE", f"/FlexFlows/{flex_flow_sid}", base=FLEX_V1_BASE
        )
        return {"deleted": True}

    def _list_flex_insights_assessments(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, _fields(params, {"segment_id": "SegmentId"}))
        resp = self._request(
            credentials,
            "GET",
            "/Insights/QualityManagement/Assessments",
            base=FLEX_V1_BASE,
            query=query,
        )
        return _page_result(resp, "assessments", "flex_insights_assessments")

    def _create_flex_insights_assessments(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "category_sid": "CategorySid",
                "category_name": "CategoryName",
                "segment_id": "SegmentId",
                "agent_id": "AgentId",
                "offset": "Offset",
                "metric_id": "MetricId",
                "metric_name": "MetricName",
                "answer_text": "AnswerText",
                "answer_id": "AnswerId",
                "questionnaire_sid": "QuestionnaireSid",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/Insights/QualityManagement/Assessments",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_insights_assessments": _clean(resp)}

    def _update_flex_insights_assessments(
        self, params: dict, credentials: dict
    ) -> dict:
        assessment_sid = _sid(params, "assessment_sid")
        form = _fields(
            params,
            {"offset": "Offset", "answer_text": "AnswerText", "answer_id": "AnswerId"},
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Insights/QualityManagement/Assessments/{assessment_sid}",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_insights_assessments": _clean(resp)}

    def _list_flex_insights_assessments_comments(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(
            params, _fields(params, {"segment_id": "SegmentId", "agent_id": "AgentId"})
        )
        resp = self._request(
            credentials,
            "GET",
            "/Insights/QualityManagement/Assessments/Comments",
            base=FLEX_V1_BASE,
            query=query,
        )
        return _page_result(resp, "comments", "flex_insights_assessments_comments")

    def _create_flex_insights_assessments_comment(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "category_id": "CategoryId",
                "category_name": "CategoryName",
                "comment": "Comment",
                "segment_id": "SegmentId",
                "agent_id": "AgentId",
                "offset": "Offset",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/Insights/QualityManagement/Assessments/Comments",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_insights_assessments_comment": _clean(resp)}

    def _list_flex_insights_conversations(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, _fields(params, {"segment_id": "SegmentId"}))
        resp = self._request(
            credentials,
            "GET",
            "/Insights/Conversations",
            base=FLEX_V1_BASE,
            query=query,
        )
        return _page_result(resp, "conversations", "flex_insights_conversations")

    def _list_flex_insights_questionnaires(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(
            params, _fields(params, {"include_inactive": "IncludeInactive"})
        )
        resp = self._request(
            credentials,
            "GET",
            "/Insights/QualityManagement/Questionnaires",
            base=FLEX_V1_BASE,
            query=query,
        )
        return _page_result(resp, "questionnaires", "flex_insights_questionnaires")

    def _create_flex_insights_questionnaires(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "name": "Name",
                "description": "Description",
                "active": "Active",
                "question_sids": "QuestionSids",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/Insights/QualityManagement/Questionnaires",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_insights_questionnaires": _clean(resp)}

    def _get_flex_insights_questionnaires(
        self, params: dict, credentials: dict
    ) -> dict:
        questionnaire_sid = _sid(params, "questionnaire_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Insights/QualityManagement/Questionnaires/{questionnaire_sid}",
            base=FLEX_V1_BASE,
        )
        return {"flex_insights_questionnaires": _clean(resp)}

    def _update_flex_insights_questionnaires(
        self, params: dict, credentials: dict
    ) -> dict:
        questionnaire_sid = _sid(params, "questionnaire_sid")
        form = _fields(
            params,
            {
                "active": "Active",
                "name": "Name",
                "description": "Description",
                "question_sids": "QuestionSids",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Insights/QualityManagement/Questionnaires/{questionnaire_sid}",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_insights_questionnaires": _clean(resp)}

    def _delete_flex_insights_questionnaires(
        self, params: dict, credentials: dict
    ) -> dict:
        questionnaire_sid = _sid(params, "questionnaire_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Insights/QualityManagement/Questionnaires/{questionnaire_sid}",
            base=FLEX_V1_BASE,
        )
        return {"deleted": True}

    def _list_flex_insights_questionnaires_categories(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/Insights/QualityManagement/Categories",
            base=FLEX_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "categories", "flex_insights_questionnaires_categories"
        )

    def _create_flex_insights_questionnaires_category(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(params, {"name": "Name"})
        resp = self._request(
            credentials,
            "POST",
            "/Insights/QualityManagement/Categories",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_insights_questionnaires_category": _clean(resp)}

    def _update_flex_insights_questionnaires_category(
        self, params: dict, credentials: dict
    ) -> dict:
        category_sid = _sid(params, "category_sid")
        form = _fields(params, {"name": "Name"})
        resp = self._request(
            credentials,
            "POST",
            f"/Insights/QualityManagement/Categories/{category_sid}",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_insights_questionnaires_category": _clean(resp)}

    def _delete_flex_insights_questionnaires_category(
        self, params: dict, credentials: dict
    ) -> dict:
        category_sid = _sid(params, "category_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Insights/QualityManagement/Categories/{category_sid}",
            base=FLEX_V1_BASE,
        )
        return {"deleted": True}

    def _list_flex_insights_questionnaires_questions(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, _fields(params, {"category_sid": "CategorySid"}))
        resp = self._request(
            credentials,
            "GET",
            "/Insights/QualityManagement/Questions",
            base=FLEX_V1_BASE,
            query=query,
        )
        return _page_result(resp, "questions", "flex_insights_questionnaires_questions")

    def _create_flex_insights_questionnaires_question(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "category_sid": "CategorySid",
                "question": "Question",
                "answer_set_id": "AnswerSetId",
                "allow_na": "AllowNa",
                "description": "Description",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/Insights/QualityManagement/Questions",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_insights_questionnaires_question": _clean(resp)}

    def _update_flex_insights_questionnaires_question(
        self, params: dict, credentials: dict
    ) -> dict:
        question_sid = _sid(params, "question_sid")
        form = _fields(
            params,
            {
                "allow_na": "AllowNa",
                "category_sid": "CategorySid",
                "question": "Question",
                "description": "Description",
                "answer_set_id": "AnswerSetId",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Insights/QualityManagement/Questions/{question_sid}",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_insights_questionnaires_question": _clean(resp)}

    def _delete_flex_insights_questionnaires_question(
        self, params: dict, credentials: dict
    ) -> dict:
        question_sid = _sid(params, "question_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Insights/QualityManagement/Questions/{question_sid}",
            base=FLEX_V1_BASE,
        )
        return {"deleted": True}

    def _list_flex_insights_segments(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params, {"segment_id": "SegmentId", "reservation_id": "ReservationId"}
            ),
        )
        resp = self._request(
            credentials, "GET", "/Insights/Segments", base=FLEX_V1_BASE, query=query
        )
        return _page_result(resp, "segments", "flex_insights_segments")

    def _create_flex_insights_session(self, params: dict, credentials: dict) -> dict:
        resp = self._request(
            credentials, "POST", "/Insights/Session", base=FLEX_V1_BASE, form={}
        )
        return {"flex_insights_session": _clean(resp)}

    def _get_flex_insights_settings_answersets(
        self, params: dict, credentials: dict
    ) -> dict:
        resp = self._request(
            credentials,
            "GET",
            "/Insights/QualityManagement/Settings/AnswerSets",
            base=FLEX_V1_BASE,
        )
        return {"flex_insights_settings_answersets": _clean(resp)}

    def _get_flex_insights_settings_comment(
        self, params: dict, credentials: dict
    ) -> dict:
        resp = self._request(
            credentials,
            "GET",
            "/Insights/QualityManagement/Settings/CommentTags",
            base=FLEX_V1_BASE,
        )
        return {"flex_insights_settings_comment": _clean(resp)}

    def _get_flex_insights_user_roles(self, params: dict, credentials: dict) -> dict:
        resp = self._request(
            credentials, "GET", "/Insights/UserRoles", base=FLEX_V1_BASE
        )
        return {"flex_insights_user_roles": _clean(resp)}

    def _get_flex_interaction(self, params: dict, credentials: dict) -> dict:
        interaction_sid = _sid(params, "interaction_sid")
        resp = self._request(
            credentials, "GET", f"/Interactions/{interaction_sid}", base=FLEX_V1_BASE
        )
        return {"flex_interaction": _clean(resp)}

    def _update_flex_interaction(self, params: dict, credentials: dict) -> dict:
        interaction_sid = _sid(params, "interaction_sid")
        form = _fields(params, {"webhook_ttid": "WebhookTtid"})
        _require_any(form, "update_flex_interaction")
        resp = self._request(
            credentials,
            "POST",
            f"/Interactions/{interaction_sid}",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_interaction": _clean(resp)}

    def _create_flex_interaction(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "channel": "Channel",
                "routing": "Routing",
                "interaction_context_sid": "InteractionContextSid",
                "webhook_ttid": "WebhookTtid",
            },
        )
        resp = self._request(
            credentials, "POST", "/Interactions", base=FLEX_V1_BASE, form=form
        )
        return {"flex_interaction": _clean(resp)}

    def _get_flex_interaction_channel(self, params: dict, credentials: dict) -> dict:
        interaction_sid = _sid(params, "interaction_sid")
        channel_sid = _sid(params, "channel_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Interactions/{interaction_sid}/Channels/{channel_sid}",
            base=FLEX_V1_BASE,
        )
        return {"flex_interaction_channel": _clean(resp)}

    def _update_flex_interaction_channel(self, params: dict, credentials: dict) -> dict:
        interaction_sid = _sid(params, "interaction_sid")
        channel_sid = _sid(params, "channel_sid")
        form = _fields(params, {"status": "Status", "routing": "Routing"})
        resp = self._request(
            credentials,
            "POST",
            f"/Interactions/{interaction_sid}/Channels/{channel_sid}",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_interaction_channel": _clean(resp)}

    def _list_flex_interaction_channels(self, params: dict, credentials: dict) -> dict:
        interaction_sid = _sid(params, "interaction_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Interactions/{interaction_sid}/Channels",
            base=FLEX_V1_BASE,
            query=query,
        )
        return _page_result(resp, "channels", "flex_interaction_channels")

    def _list_flex_interaction_channel_invites(
        self, params: dict, credentials: dict
    ) -> dict:
        interaction_sid = _sid(params, "interaction_sid")
        channel_sid = _sid(params, "channel_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Interactions/{interaction_sid}/Channels/{channel_sid}/Invites",
            base=FLEX_V1_BASE,
            query=query,
        )
        return _page_result(resp, "invites", "flex_interaction_channel_invites")

    def _create_flex_interaction_channel_invite(
        self, params: dict, credentials: dict
    ) -> dict:
        interaction_sid = _sid(params, "interaction_sid")
        channel_sid = _sid(params, "channel_sid")
        form = _fields(params, {"routing": "Routing"})
        resp = self._request(
            credentials,
            "POST",
            f"/Interactions/{interaction_sid}/Channels/{channel_sid}/Invites",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_interaction_channel_invite": _clean(resp)}

    def _list_flex_interaction_channel_participants(
        self, params: dict, credentials: dict
    ) -> dict:
        interaction_sid = _sid(params, "interaction_sid")
        channel_sid = _sid(params, "channel_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Interactions/{interaction_sid}/Channels/{channel_sid}/Participants",
            base=FLEX_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "participants", "flex_interaction_channel_participants"
        )

    def _create_flex_interaction_channel_participant(
        self, params: dict, credentials: dict
    ) -> dict:
        interaction_sid = _sid(params, "interaction_sid")
        channel_sid = _sid(params, "channel_sid")
        form = _fields(
            params,
            {
                "type": "Type",
                "media_properties": "MediaProperties",
                "routing_properties": "RoutingProperties",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Interactions/{interaction_sid}/Channels/{channel_sid}/Participants",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_interaction_channel_participant": _clean(resp)}

    def _update_flex_interaction_channel_participant(
        self, params: dict, credentials: dict
    ) -> dict:
        interaction_sid = _sid(params, "interaction_sid")
        channel_sid = _sid(params, "channel_sid")
        participant_sid = _sid(params, "participant_sid")
        form = _fields(params, {"status": "Status"})
        resp = self._request(
            credentials,
            "POST",
            f"/Interactions/{interaction_sid}/Channels/{channel_sid}/Participants/{participant_sid}",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_interaction_channel_participant": _clean(resp)}

    def _create_flex_interaction_transfer(
        self, params: dict, credentials: dict
    ) -> dict:
        interaction_sid = _sid(params, "interaction_sid")
        channel_sid = _sid(params, "channel_sid")
        body = _json_object(params, "body")
        resp = self._request(
            credentials,
            "POST",
            f"/Interactions/{interaction_sid}/Channels/{channel_sid}/Transfers",
            base=FLEX_V1_BASE,
            body=body,
        )
        return {"flex_interaction_transfer": _clean(resp)}

    def _get_flex_interaction_transfer(self, params: dict, credentials: dict) -> dict:
        interaction_sid = _sid(params, "interaction_sid")
        channel_sid = _sid(params, "channel_sid")
        transfer_sid = _sid(params, "transfer_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Interactions/{interaction_sid}/Channels/{channel_sid}/Transfers/{transfer_sid}",
            base=FLEX_V1_BASE,
        )
        return {"flex_interaction_transfer": _clean(resp)}

    def _update_flex_interaction_transfer(
        self, params: dict, credentials: dict
    ) -> dict:
        interaction_sid = _sid(params, "interaction_sid")
        channel_sid = _sid(params, "channel_sid")
        transfer_sid = _sid(params, "transfer_sid")
        body = _json_object(params, "body")
        resp = self._request(
            credentials,
            "POST",
            f"/Interactions/{interaction_sid}/Channels/{channel_sid}/Transfers/{transfer_sid}",
            base=FLEX_V1_BASE,
            body=body,
        )
        return {"flex_interaction_transfer": _clean(resp)}

    def _list_flex_plugins(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/PluginService/Plugins", base=FLEX_V1_BASE, query=query
        )
        return _page_result(resp, "plugins", "flex_plugins")

    def _create_flex_plugin(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "unique_name": "UniqueName",
                "friendly_name": "FriendlyName",
                "description": "Description",
            },
        )
        resp = self._request(
            credentials, "POST", "/PluginService/Plugins", base=FLEX_V1_BASE, form=form
        )
        return {"flex_plugin": _clean(resp)}

    def _get_flex_plugin(self, params: dict, credentials: dict) -> dict:
        plugin_sid = _sid(params, "plugin_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/PluginService/Plugins/{plugin_sid}",
            base=FLEX_V1_BASE,
        )
        return {"flex_plugin": _clean(resp)}

    def _update_flex_plugin(self, params: dict, credentials: dict) -> dict:
        plugin_sid = _sid(params, "plugin_sid")
        form = _fields(
            params, {"friendly_name": "FriendlyName", "description": "Description"}
        )
        _require_any(form, "update_flex_plugin")
        resp = self._request(
            credentials,
            "POST",
            f"/PluginService/Plugins/{plugin_sid}",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_plugin": _clean(resp)}

    def _update_flex_plugin_archive(self, params: dict, credentials: dict) -> dict:
        plugin_sid = _sid(params, "plugin_sid")
        resp = self._request(
            credentials,
            "POST",
            f"/PluginService/Plugins/{plugin_sid}/Archive",
            base=FLEX_V1_BASE,
            form={},
        )
        return {"flex_plugin_archive": _clean(resp)}

    def _list_flex_plugin_configurations(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/PluginService/Configurations",
            base=FLEX_V1_BASE,
            query=query,
        )
        return _page_result(resp, "configurations", "flex_plugin_configurations")

    def _create_flex_plugin_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params, {"name": "Name", "plugins": "Plugins", "description": "Description"}
        )
        resp = self._request(
            credentials,
            "POST",
            "/PluginService/Configurations",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_plugin_configuration": _clean(resp)}

    def _get_flex_plugin_configuration(self, params: dict, credentials: dict) -> dict:
        configuration_sid = _sid(params, "configuration_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/PluginService/Configurations/{configuration_sid}",
            base=FLEX_V1_BASE,
        )
        return {"flex_plugin_configuration": _clean(resp)}

    def _update_flex_plugin_configuration_archive(
        self, params: dict, credentials: dict
    ) -> dict:
        configuration_sid = _sid(params, "configuration_sid")
        resp = self._request(
            credentials,
            "POST",
            f"/PluginService/Configurations/{configuration_sid}/Archive",
            base=FLEX_V1_BASE,
            form={},
        )
        return {"flex_plugin_configuration_archive": _clean(resp)}

    def _list_flex_plugin_releases(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/PluginService/Releases",
            base=FLEX_V1_BASE,
            query=query,
        )
        return _page_result(resp, "releases", "flex_plugin_releases")

    def _create_flex_plugin_release(self, params: dict, credentials: dict) -> dict:
        form = _fields(params, {"configuration_id": "ConfigurationId"})
        resp = self._request(
            credentials, "POST", "/PluginService/Releases", base=FLEX_V1_BASE, form=form
        )
        return {"flex_plugin_release": _clean(resp)}

    def _get_flex_plugin_release(self, params: dict, credentials: dict) -> dict:
        release_sid = _sid(params, "release_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/PluginService/Releases/{release_sid}",
            base=FLEX_V1_BASE,
        )
        return {"flex_plugin_release": _clean(resp)}

    def _list_flex_plugin_versions(self, params: dict, credentials: dict) -> dict:
        plugin_sid = _sid(params, "plugin_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/PluginService/Plugins/{plugin_sid}/Versions",
            base=FLEX_V1_BASE,
            query=query,
        )
        return _page_result(resp, "plugin_versions", "flex_plugin_versions")

    def _create_flex_plugin_version(self, params: dict, credentials: dict) -> dict:
        plugin_sid = _sid(params, "plugin_sid")
        form = _fields(
            params,
            {
                "version": "Version",
                "plugin_url": "PluginUrl",
                "changelog": "Changelog",
                "private": "Private",
                "cli_version": "CliVersion",
                "validate_status": "ValidateStatus",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/PluginService/Plugins/{plugin_sid}/Versions",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_plugin_version": _clean(resp)}

    def _get_flex_plugin_version(self, params: dict, credentials: dict) -> dict:
        plugin_sid = _sid(params, "plugin_sid")
        version_sid = _sid(params, "version_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/PluginService/Plugins/{plugin_sid}/Versions/{version_sid}",
            base=FLEX_V1_BASE,
        )
        return {"flex_plugin_version": _clean(resp)}

    def _update_flex_plugin_version_archive(
        self, params: dict, credentials: dict
    ) -> dict:
        plugin_sid = _sid(params, "plugin_sid")
        version_sid = _sid(params, "version_sid")
        resp = self._request(
            credentials,
            "POST",
            f"/PluginService/Plugins/{plugin_sid}/Versions/{version_sid}/Archive",
            base=FLEX_V1_BASE,
            form={},
        )
        return {"flex_plugin_version_archive": _clean(resp)}

    def _get_flex_provisioning_status(self, params: dict, credentials: dict) -> dict:
        resp = self._request(
            credentials, "GET", "/account/provision/status", base=FLEX_V1_BASE
        )
        return {"flex_provisioning_status": _clean(resp)}

    def _list_flex_web_channels(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/WebChannels", base=FLEX_V1_BASE, query=query
        )
        return _page_result(resp, "flex_chat_channels", "flex_web_channels")

    def _create_flex_web_channel(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "flex_flow_sid": "FlexFlowSid",
                "identity": "Identity",
                "customer_friendly_name": "CustomerFriendlyName",
                "chat_friendly_name": "ChatFriendlyName",
                "chat_unique_name": "ChatUniqueName",
                "pre_engagement_data": "PreEngagementData",
            },
        )
        resp = self._request(
            credentials, "POST", "/WebChannels", base=FLEX_V1_BASE, form=form
        )
        return {"flex_web_channel": _clean(resp)}

    def _get_flex_web_channel(self, params: dict, credentials: dict) -> dict:
        web_channel_sid = _sid(params, "web_channel_sid")
        resp = self._request(
            credentials, "GET", f"/WebChannels/{web_channel_sid}", base=FLEX_V1_BASE
        )
        return {"flex_web_channel": _clean(resp)}

    def _update_flex_web_channel(self, params: dict, credentials: dict) -> dict:
        web_channel_sid = _sid(params, "web_channel_sid")
        form = _fields(
            params,
            {"chat_status": "ChatStatus", "post_engagement_data": "PostEngagementData"},
        )
        _require_any(form, "update_flex_web_channel")
        resp = self._request(
            credentials,
            "POST",
            f"/WebChannels/{web_channel_sid}",
            base=FLEX_V1_BASE,
            form=form,
        )
        return {"flex_web_channel": _clean(resp)}

    def _delete_flex_web_channel(self, params: dict, credentials: dict) -> dict:
        web_channel_sid = _sid(params, "web_channel_sid")
        self._request(
            credentials, "DELETE", f"/WebChannels/{web_channel_sid}", base=FLEX_V1_BASE
        )
        return {"deleted": True}

    def _get_flex_user(self, params: dict, credentials: dict) -> dict:
        instance_sid = _sid(params, "instance_sid")
        flex_user_sid = _sid(params, "flex_user_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Instances/{instance_sid}/Users/{flex_user_sid}",
            base=FLEX_V2_BASE,
        )
        return {"flex_user": _clean(resp)}

    def _update_flex_user(self, params: dict, credentials: dict) -> dict:
        instance_sid = _sid(params, "instance_sid")
        flex_user_sid = _sid(params, "flex_user_sid")
        form = _fields(
            params, {"email": "Email", "user_sid": "UserSid", "locale": "Locale"}
        )
        _require_any(form, "update_flex_user")
        resp = self._request(
            credentials,
            "POST",
            f"/Instances/{instance_sid}/Users/{flex_user_sid}",
            base=FLEX_V2_BASE,
            form=form,
        )
        return {"flex_user": _clean(resp)}

    def _create_flex_webchat(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "address_sid": "AddressSid",
                "chat_friendly_name": "ChatFriendlyName",
                "customer_friendly_name": "CustomerFriendlyName",
                "pre_engagement_data": "PreEngagementData",
                "identity": "Identity",
            },
        )
        resp = self._request(
            credentials, "POST", "/WebChats", base=FLEX_V2_BASE, form=form
        )
        return {"flex_webchat": _clean(resp)}

    def _list_iam_keys(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, _fields(params, {"account_sid": "AccountSid"}))
        resp = self._request(credentials, "GET", "/Keys", base=IAM_V1_BASE, query=query)
        return _page_result(resp, "keys", "iam_keys")

    def _get_iam_key(self, params: dict, credentials: dict) -> dict:
        key_sid = _sid(params, "key_sid")
        resp = self._request(credentials, "GET", f"/Keys/{key_sid}", base=IAM_V1_BASE)
        return {"iam_key": _clean(resp)}

    def _update_iam_key(self, params: dict, credentials: dict) -> dict:
        key_sid = _sid(params, "key_sid")
        form = _fields(params, {"friendly_name": "FriendlyName", "policy": "Policy"})
        _require_any(form, "update_iam_key")
        resp = self._request(
            credentials, "POST", f"/Keys/{key_sid}", base=IAM_V1_BASE, form=form
        )
        return {"iam_key": _clean(resp)}

    def _delete_iam_key(self, params: dict, credentials: dict) -> dict:
        key_sid = _sid(params, "key_sid")
        self._request(credentials, "DELETE", f"/Keys/{key_sid}", base=IAM_V1_BASE)
        return {"deleted": True}

    def _list_iam_role_permissions(self, params: dict, credentials: dict) -> dict:
        role_sid = _sid(params, "role_sid")
        query = _page_query(params, {}, 100)
        resp = self._request(
            credentials,
            "GET",
            f"/Roles/{role_sid}/Permissions",
            base=IAM_V1_BASE,
            query=query,
        )
        return _page_result(resp, "permissions", "iam_role_permissions")

    def _update_iam_oauth_app(self, params: dict, credentials: dict) -> dict:
        o_auth_app_sid = _sid(params, "o_auth_app_sid")
        body = _json_fields(
            params,
            {
                "type": "type",
                "friendly_name": "friendly_name",
                "description": "description",
                "policy": "policy",
                "access_token_ttl": "access_token_ttl",
            },
        )
        _require_any(body, "update_iam_oauth_app")
        resp = self._request(
            credentials,
            "PUT",
            f"/Account/OAuthApps/{o_auth_app_sid}",
            base=IAM_V1_BASE,
            body=body,
        )
        # secret: OAuth client secret
        return {"iam_oauth_app": _clean(scrub.drop(resp, ["secret"]))}

    def _delete_iam_oauth_app(self, params: dict, credentials: dict) -> dict:
        o_auth_app_sid = _sid(params, "o_auth_app_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Account/OAuthApps/{o_auth_app_sid}",
            base=IAM_V1_BASE,
        )
        return {"deleted": True}

    def _get_insights_account_settings(self, params: dict, credentials: dict) -> dict:
        query = _fields(params, {"subaccount_sid": "SubaccountSid"})
        resp = self._request(
            credentials, "GET", "/Voice/Settings", base=INSIGHTS_V1_BASE, query=query
        )
        return {"insights_account_settings": _clean(resp)}

    def _update_insights_account_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "advanced_features": "AdvancedFeatures",
                "voice_trace": "VoiceTrace",
                "subaccount_sid": "SubaccountSid",
            },
        )
        _require_any(form, "update_insights_account_settings")
        resp = self._request(
            credentials, "POST", "/Voice/Settings", base=INSIGHTS_V1_BASE, form=form
        )
        return {"insights_account_settings": _clean(resp)}

    def _get_insights_annotation(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        resp = self._request(
            credentials, "GET", f"/Voice/{call_sid}/Annotation", base=INSIGHTS_V1_BASE
        )
        return {"insights_annotation": _clean(resp)}

    def _update_insights_annotation(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        form = _fields(
            params,
            {
                "answered_by": "AnsweredBy",
                "connectivity_issue": "ConnectivityIssue",
                "quality_issues": "QualityIssues",
                "spam": "Spam",
                "call_score": "CallScore",
                "comment": "Comment",
                "incident": "Incident",
            },
        )
        _require_any(form, "update_insights_annotation")
        resp = self._request(
            credentials,
            "POST",
            f"/Voice/{call_sid}/Annotation",
            base=INSIGHTS_V1_BASE,
            form=form,
        )
        return {"insights_annotation": _clean(resp)}

    def _get_insights_call(self, params: dict, credentials: dict) -> dict:
        voice_sid = _sid(params, "voice_sid")
        resp = self._request(
            credentials, "GET", f"/Voice/{voice_sid}", base=INSIGHTS_V1_BASE
        )
        return {"insights_call": _clean(resp)}

    def _list_insights_call_summaries(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "from": "From",
                    "to": "To",
                    "from_carrier": "FromCarrier",
                    "to_carrier": "ToCarrier",
                    "from_country_code": "FromCountryCode",
                    "to_country_code": "ToCountryCode",
                    "verified_caller": "VerifiedCaller",
                    "has_tag": "HasTag",
                    "start_time": "StartTime",
                    "end_time": "EndTime",
                    "call_type": "CallType",
                    "call_state": "CallState",
                    "direction": "Direction",
                    "processing_state": "ProcessingState",
                    "sort_by": "SortBy",
                    "subaccount": "Subaccount",
                    "abnormal_session": "AbnormalSession",
                    "answered_by": "AnsweredBy",
                    "answered_by_annotation": "AnsweredByAnnotation",
                    "connectivity_issue_annotation": "ConnectivityIssueAnnotation",
                    "quality_issue_annotation": "QualityIssueAnnotation",
                    "spam_annotation": "SpamAnnotation",
                    "call_score_annotation": "CallScoreAnnotation",
                    "branded_enabled": "BrandedEnabled",
                    "voice_integrity_enabled": "VoiceIntegrityEnabled",
                    "branded_bundle_sid": "BrandedBundleSid",
                    "branded_logo": "BrandedLogo",
                    "branded_type": "BrandedType",
                    "branded_use_case": "BrandedUseCase",
                    "branded_call_reason": "BrandedCallReason",
                    "voice_integrity_bundle_sid": "VoiceIntegrityBundleSid",
                    "voice_integrity_use_case": "VoiceIntegrityUseCase",
                    "business_profile_identity": "BusinessProfileIdentity",
                    "business_profile_industry": "BusinessProfileIndustry",
                    "business_profile_bundle_sid": "BusinessProfileBundleSid",
                    "business_profile_type": "BusinessProfileType",
                },
            ),
            25,
        )
        resp = self._request(
            credentials, "GET", "/Voice/Summaries", base=INSIGHTS_V1_BASE, query=query
        )
        return _page_result(resp, "call_summaries", "insights_call_summaries")

    def _get_insights_conference(self, params: dict, credentials: dict) -> dict:
        conference_sid = _sid(params, "conference_sid")
        resp = self._request(
            credentials, "GET", f"/Conferences/{conference_sid}", base=INSIGHTS_V1_BASE
        )
        return {"insights_conference": _clean(resp)}

    def _list_insights_conferences(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "conference_sid": "ConferenceSid",
                    "friendly_name": "FriendlyName",
                    "status": "Status",
                    "created_after": "CreatedAfter",
                    "created_before": "CreatedBefore",
                    "mixer_region": "MixerRegion",
                    "tags": "Tags",
                    "subaccount": "Subaccount",
                    "detected_issues": "DetectedIssues",
                    "end_reason": "EndReason",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/Conferences", base=INSIGHTS_V1_BASE, query=query
        )
        return _page_result(resp, "conferences", "insights_conferences")

    def _get_insights_conference_participant(
        self, params: dict, credentials: dict
    ) -> dict:
        conference_sid = _sid(params, "conference_sid")
        participant_sid = _sid(params, "participant_sid")
        query = _fields(params, {"events": "Events", "metrics": "Metrics"})
        resp = self._request(
            credentials,
            "GET",
            f"/Conferences/{conference_sid}/Participants/{participant_sid}",
            base=INSIGHTS_V1_BASE,
            query=query,
        )
        return {"insights_conference_participant": _clean(resp)}

    def _list_insights_conference_participants(
        self, params: dict, credentials: dict
    ) -> dict:
        conference_sid = _sid(params, "conference_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "participant_sid": "ParticipantSid",
                    "label": "Label",
                    "events": "Events",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Conferences/{conference_sid}/Participants",
            base=INSIGHTS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "participants", "insights_conference_participants")

    def _list_insights_events(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        query = _page_query(params, _fields(params, {"edge": "Edge"}))
        resp = self._request(
            credentials,
            "GET",
            f"/Voice/{call_sid}/Events",
            base=INSIGHTS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "events", "insights_events")

    def _list_insights_metrics(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        query = _page_query(
            params, _fields(params, {"edge": "Edge", "direction": "Direction"})
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Voice/{call_sid}/Metrics",
            base=INSIGHTS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "metrics", "insights_metrics")

    def _get_insights_summary(self, params: dict, credentials: dict) -> dict:
        call_sid = _sid(params, "call_sid")
        query = _fields(params, {"processing_state": "ProcessingState"})
        resp = self._request(
            credentials,
            "GET",
            f"/Voice/{call_sid}/Summary",
            base=INSIGHTS_V1_BASE,
            query=query,
        )
        return {"insights_summary": _clean(resp)}

    def _get_insights_video_participant_summary(
        self, params: dict, credentials: dict
    ) -> dict:
        room_sid = _sid(params, "room_sid")
        participant_sid = _sid(params, "participant_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Video/Rooms/{room_sid}/Participants/{participant_sid}",
            base=INSIGHTS_V1_BASE,
        )
        return {"insights_video_participant_summary": _clean(resp)}

    def _list_insights_video_participant_summaries(
        self, params: dict, credentials: dict
    ) -> dict:
        room_sid = _sid(params, "room_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Video/Rooms/{room_sid}/Participants",
            base=INSIGHTS_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "participants", "insights_video_participant_summaries"
        )

    def _get_insights_video_room_summary(self, params: dict, credentials: dict) -> dict:
        room_sid = _sid(params, "room_sid")
        resp = self._request(
            credentials, "GET", f"/Video/Rooms/{room_sid}", base=INSIGHTS_V1_BASE
        )
        return {"insights_video_room_summary": _clean(resp)}

    def _list_insights_video_room_summaries(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "room_type": "RoomType",
                    "codec": "Codec",
                    "room_name": "RoomName",
                    "created_after": "CreatedAfter",
                    "created_before": "CreatedBefore",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/Video/Rooms", base=INSIGHTS_V1_BASE, query=query
        )
        return _page_result(resp, "rooms", "insights_video_room_summaries")

    def _create_insights_account_report(self, params: dict, credentials: dict) -> dict:
        body = _json_fields(params, {"time_range": "time_range", "filters": "filters"})
        resp = self._request(
            credentials, "POST", "/Voice/Reports", base=INSIGHTS_V2_BASE, body=body
        )
        return {"insights_account_report": _clean(resp)}

    def _get_insights_account_report(self, params: dict, credentials: dict) -> dict:
        report_id = _sid(params, "report_id")
        resp = self._request(
            credentials, "GET", f"/Voice/Reports/{report_id}", base=INSIGHTS_V2_BASE
        )
        return {"insights_account_report": _clean(resp)}

    def _create_insights_inbound_phone_numbers_report(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params, {"time_range": "time_range", "filters": "filters", "size": "size"}
        )
        resp = self._request(
            credentials,
            "POST",
            "/Voice/Reports/PhoneNumbers/Inbound",
            base=INSIGHTS_V2_BASE,
            body=body,
        )
        return {"insights_inbound_phone_numbers_report": _clean(resp)}

    def _list_insights_inbound_phone_numbers_reports(
        self, params: dict, credentials: dict
    ) -> dict:
        report_id = _sid(params, "report_id")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Voice/Reports/PhoneNumbers/Inbound/{report_id}",
            base=INSIGHTS_V2_BASE,
            query=query,
        )
        return _page_result(resp, "reports", "insights_inbound_phone_numbers_reports")

    def _create_insights_outbound_phone_numbers_report(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params, {"time_range": "time_range", "filters": "filters", "size": "size"}
        )
        resp = self._request(
            credentials,
            "POST",
            "/Voice/Reports/PhoneNumbers/Outbound",
            base=INSIGHTS_V2_BASE,
            body=body,
        )
        return {"insights_outbound_phone_numbers_report": _clean(resp)}

    def _list_insights_outbound_phone_numbers_reports(
        self, params: dict, credentials: dict
    ) -> dict:
        report_id = _sid(params, "report_id")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Voice/Reports/PhoneNumbers/Outbound/{report_id}",
            base=INSIGHTS_V2_BASE,
            query=query,
        )
        return _page_result(resp, "reports", "insights_outbound_phone_numbers_reports")

    def _list_intelligence_custom_operators(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {"availability": "Availability", "language_code": "LanguageCode"},
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            "/Operators/Custom",
            base=INTELLIGENCE_V2_BASE,
            query=query,
        )
        return _page_result(resp, "operators", "intelligence_custom_operators")

    def _create_intelligence_custom_operator(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "operator_type": "OperatorType",
                "config": "Config",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/Operators/Custom",
            base=INTELLIGENCE_V2_BASE,
            form=form,
        )
        return {"intelligence_custom_operator": _clean(resp)}

    def _get_intelligence_custom_operator(
        self, params: dict, credentials: dict
    ) -> dict:
        custom_sid = _sid(params, "custom_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Operators/Custom/{custom_sid}",
            base=INTELLIGENCE_V2_BASE,
        )
        return {"intelligence_custom_operator": _clean(resp)}

    def _update_intelligence_custom_operator(
        self, params: dict, credentials: dict
    ) -> dict:
        custom_sid = _sid(params, "custom_sid")
        form = _fields(params, {"friendly_name": "FriendlyName", "config": "Config"})
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "POST",
            f"/Operators/Custom/{custom_sid}",
            base=INTELLIGENCE_V2_BASE,
            form=form,
            headers=headers,
        )
        return {"intelligence_custom_operator": _clean(resp)}

    def _delete_intelligence_custom_operator(
        self, params: dict, credentials: dict
    ) -> dict:
        custom_sid = _sid(params, "custom_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Operators/Custom/{custom_sid}",
            base=INTELLIGENCE_V2_BASE,
        )
        return {"deleted": True}

    def _get_intelligence_encrypted_operator_results(
        self, params: dict, credentials: dict
    ) -> dict:
        transcript_sid = _sid(params, "transcript_sid")
        query = _fields(params, {"redacted": "Redacted"})
        resp = self._request(
            credentials,
            "GET",
            f"/Transcripts/{transcript_sid}/OperatorResults/Encrypted",
            base=INTELLIGENCE_V2_BASE,
            query=query,
        )
        return {"intelligence_encrypted_operator_results": _clean(resp)}

    def _get_intelligence_encrypted_sentences(
        self, params: dict, credentials: dict
    ) -> dict:
        transcript_sid = _sid(params, "transcript_sid")
        query = _fields(params, {"redacted": "Redacted"})
        resp = self._request(
            credentials,
            "GET",
            f"/Transcripts/{transcript_sid}/Sentences/Encrypted",
            base=INTELLIGENCE_V2_BASE,
            query=query,
        )
        return {"intelligence_encrypted_sentences": _clean(resp)}

    def _get_intelligence_media(self, params: dict, credentials: dict) -> dict:
        transcript_sid = _sid(params, "transcript_sid")
        query = _fields(params, {"redacted": "Redacted"})
        resp = self._request(
            credentials,
            "GET",
            f"/Transcripts/{transcript_sid}/Media",
            base=INTELLIGENCE_V2_BASE,
            query=query,
        )
        return {"intelligence_media": _clean(resp)}

    def _get_intelligence_operator(self, params: dict, credentials: dict) -> dict:
        operator_sid = _sid(params, "operator_sid")
        resp = self._request(
            credentials, "GET", f"/Operators/{operator_sid}", base=INTELLIGENCE_V2_BASE
        )
        return {"intelligence_operator": _clean(resp)}

    def _list_intelligence_operators(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {"availability": "Availability", "language_code": "LanguageCode"},
            ),
        )
        resp = self._request(
            credentials, "GET", "/Operators", base=INTELLIGENCE_V2_BASE, query=query
        )
        return _page_result(resp, "operators", "intelligence_operators")

    def _create_intelligence_operator_attachment(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        operator_sid = _sid(params, "operator_sid")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Operators/{operator_sid}",
            base=INTELLIGENCE_V2_BASE,
            form={},
        )
        return {"intelligence_operator_attachment": _clean(resp)}

    def _delete_intelligence_operator_attachment(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        operator_sid = _sid(params, "operator_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Operators/{operator_sid}",
            base=INTELLIGENCE_V2_BASE,
        )
        return {"deleted": True}

    def _get_intelligence_operator_attachments(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Operators",
            base=INTELLIGENCE_V2_BASE,
        )
        return {"intelligence_operator_attachments": _clean(resp)}

    def _list_intelligence_operator_results(
        self, params: dict, credentials: dict
    ) -> dict:
        transcript_sid = _sid(params, "transcript_sid")
        query = _page_query(params, _fields(params, {"redacted": "Redacted"}))
        resp = self._request(
            credentials,
            "GET",
            f"/Transcripts/{transcript_sid}/OperatorResults",
            base=INTELLIGENCE_V2_BASE,
            query=query,
        )
        return _page_result(resp, "operator_results", "intelligence_operator_results")

    def _get_intelligence_operator_result(
        self, params: dict, credentials: dict
    ) -> dict:
        transcript_sid = _sid(params, "transcript_sid")
        operator_sid = _sid(params, "operator_sid")
        query = _fields(params, {"redacted": "Redacted"})
        resp = self._request(
            credentials,
            "GET",
            f"/Transcripts/{transcript_sid}/OperatorResults/{operator_sid}",
            base=INTELLIGENCE_V2_BASE,
            query=query,
        )
        return {"intelligence_operator_result": _clean(resp)}

    def _list_intelligence_operator_types(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, _fields(params, {"language_code": "LanguageCode"}))
        resp = self._request(
            credentials, "GET", "/OperatorTypes", base=INTELLIGENCE_V2_BASE, query=query
        )
        return _page_result(resp, "operator_types", "intelligence_operator_types")

    def _get_intelligence_operator_type(self, params: dict, credentials: dict) -> dict:
        operator_type_sid = _sid(params, "operator_type_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/OperatorTypes/{operator_type_sid}",
            base=INTELLIGENCE_V2_BASE,
        )
        return {"intelligence_operator_type": _clean(resp)}

    def _get_intelligence_prebuilt_operator(
        self, params: dict, credentials: dict
    ) -> dict:
        pre_built_sid = _sid(params, "pre_built_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Operators/PreBuilt/{pre_built_sid}",
            base=INTELLIGENCE_V2_BASE,
        )
        return {"intelligence_prebuilt_operator": _clean(resp)}

    def _list_intelligence_prebuilt_operators(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {"availability": "Availability", "language_code": "LanguageCode"},
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            "/Operators/PreBuilt",
            base=INTELLIGENCE_V2_BASE,
            query=query,
        )
        return _page_result(resp, "operators", "intelligence_prebuilt_operators")

    def _list_intelligence_sentences(self, params: dict, credentials: dict) -> dict:
        transcript_sid = _sid(params, "transcript_sid")
        query = _page_query(
            params,
            _fields(
                params, {"redacted": "Redacted", "word_timestamps": "WordTimestamps"}
            ),
            5000,
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Transcripts/{transcript_sid}/Sentences",
            base=INTELLIGENCE_V2_BASE,
            query=query,
        )
        return _page_result(resp, "sentences", "intelligence_sentences")

    def _list_intelligence_services(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/Services", base=INTELLIGENCE_V2_BASE, query=query
        )
        return _page_result(resp, "services", "intelligence_services")

    def _create_intelligence_service(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "unique_name": "UniqueName",
                "auto_transcribe": "AutoTranscribe",
                "data_logging": "DataLogging",
                "friendly_name": "FriendlyName",
                "language_code": "LanguageCode",
                "auto_redaction": "AutoRedaction",
                "media_redaction": "MediaRedaction",
                "webhook_url": "WebhookUrl",
                "webhook_http_method": "WebhookHttpMethod",
                "encryption_credential_sid": "EncryptionCredentialSid",
            },
        )
        resp = self._request(
            credentials, "POST", "/Services", base=INTELLIGENCE_V2_BASE, form=form
        )
        return {"intelligence_service": _clean(resp)}

    def _get_intelligence_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        resp = self._request(
            credentials, "GET", f"/Services/{service_sid}", base=INTELLIGENCE_V2_BASE
        )
        return {"intelligence_service": _clean(resp)}

    def _update_intelligence_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {
                "auto_transcribe": "AutoTranscribe",
                "data_logging": "DataLogging",
                "friendly_name": "FriendlyName",
                "unique_name": "UniqueName",
                "auto_redaction": "AutoRedaction",
                "media_redaction": "MediaRedaction",
                "webhook_url": "WebhookUrl",
                "webhook_http_method": "WebhookHttpMethod",
                "encryption_credential_sid": "EncryptionCredentialSid",
            },
        )
        _require_any(form, "update_intelligence_service")
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}",
            base=INTELLIGENCE_V2_BASE,
            form=form,
            headers=headers,
        )
        return {"intelligence_service": _clean(resp)}

    def _delete_intelligence_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        self._request(
            credentials, "DELETE", f"/Services/{service_sid}", base=INTELLIGENCE_V2_BASE
        )
        return {"deleted": True}

    def _list_intelligence_transcripts(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "service_sid": "ServiceSid",
                    "before_start_time": "BeforeStartTime",
                    "after_start_time": "AfterStartTime",
                    "before_date_created": "BeforeDateCreated",
                    "after_date_created": "AfterDateCreated",
                    "status": "Status",
                    "language_code": "LanguageCode",
                    "source_sid": "SourceSid",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/Transcripts", base=INTELLIGENCE_V2_BASE, query=query
        )
        return _page_result(resp, "transcripts", "intelligence_transcripts")

    def _create_intelligence_transcript(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "service_sid": "ServiceSid",
                "channel": "Channel",
                "customer_key": "CustomerKey",
                "media_start_time": "MediaStartTime",
            },
        )
        resp = self._request(
            credentials, "POST", "/Transcripts", base=INTELLIGENCE_V2_BASE, form=form
        )
        return {"intelligence_transcript": _clean(resp)}

    def _get_intelligence_transcript(self, params: dict, credentials: dict) -> dict:
        transcript_sid = _sid(params, "transcript_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Transcripts/{transcript_sid}",
            base=INTELLIGENCE_V2_BASE,
        )
        return {"intelligence_transcript": _clean(resp)}

    def _delete_intelligence_transcript(self, params: dict, credentials: dict) -> dict:
        transcript_sid = _sid(params, "transcript_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Transcripts/{transcript_sid}",
            base=INTELLIGENCE_V2_BASE,
        )
        return {"deleted": True}

    def _list_marketplace_available_add_ons(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/AvailableAddOns",
            base=MARKETPLACE_V1_BASE,
            query=query,
        )
        return _page_result(resp, "available_add_ons", "marketplace_available_add_ons")

    def _get_marketplace_available_add_on(
        self, params: dict, credentials: dict
    ) -> dict:
        available_add_on_sid = _sid(params, "available_add_on_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/AvailableAddOns/{available_add_on_sid}",
            base=MARKETPLACE_V1_BASE,
        )
        return {"marketplace_available_add_on": _clean(resp)}

    def _list_marketplace_available_add_on_extensions(
        self, params: dict, credentials: dict
    ) -> dict:
        available_add_on_sid = _sid(params, "available_add_on_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/AvailableAddOns/{available_add_on_sid}/Extensions",
            base=MARKETPLACE_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "extensions", "marketplace_available_add_on_extensions"
        )

    def _get_marketplace_available_add_on_extension(
        self, params: dict, credentials: dict
    ) -> dict:
        available_add_on_sid = _sid(params, "available_add_on_sid")
        extension_sid = _sid(params, "extension_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/AvailableAddOns/{available_add_on_sid}/Extensions/{extension_sid}",
            base=MARKETPLACE_V1_BASE,
        )
        return {"marketplace_available_add_on_extension": _clean(resp)}

    def _list_marketplace_installed_add_ons(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/InstalledAddOns",
            base=MARKETPLACE_V1_BASE,
            query=query,
        )
        return _page_result(resp, "installed_add_ons", "marketplace_installed_add_ons")

    def _create_marketplace_installed_add_on(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "available_add_on_sid": "AvailableAddOnSid",
                "accept_terms_of_service": "AcceptTermsOfService",
                "configuration": "Configuration",
                "unique_name": "UniqueName",
            },
        )
        resp = self._request(
            credentials, "POST", "/InstalledAddOns", base=MARKETPLACE_V1_BASE, form=form
        )
        return {"marketplace_installed_add_on": _clean(resp)}

    def _get_marketplace_installed_add_on(
        self, params: dict, credentials: dict
    ) -> dict:
        installed_add_on_sid = _sid(params, "installed_add_on_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/InstalledAddOns/{installed_add_on_sid}",
            base=MARKETPLACE_V1_BASE,
        )
        return {"marketplace_installed_add_on": _clean(resp)}

    def _update_marketplace_installed_add_on(
        self, params: dict, credentials: dict
    ) -> dict:
        installed_add_on_sid = _sid(params, "installed_add_on_sid")
        form = _fields(
            params, {"configuration": "Configuration", "unique_name": "UniqueName"}
        )
        _require_any(form, "update_marketplace_installed_add_on")
        resp = self._request(
            credentials,
            "POST",
            f"/InstalledAddOns/{installed_add_on_sid}",
            base=MARKETPLACE_V1_BASE,
            form=form,
        )
        return {"marketplace_installed_add_on": _clean(resp)}

    def _delete_marketplace_installed_add_on(
        self, params: dict, credentials: dict
    ) -> dict:
        installed_add_on_sid = _sid(params, "installed_add_on_sid")
        self._request(
            credentials,
            "DELETE",
            f"/InstalledAddOns/{installed_add_on_sid}",
            base=MARKETPLACE_V1_BASE,
        )
        return {"deleted": True}

    def _list_marketplace_installed_add_on_extensions(
        self, params: dict, credentials: dict
    ) -> dict:
        installed_add_on_sid = _sid(params, "installed_add_on_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/InstalledAddOns/{installed_add_on_sid}/Extensions",
            base=MARKETPLACE_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "extensions", "marketplace_installed_add_on_extensions"
        )

    def _get_marketplace_installed_add_on_extension(
        self, params: dict, credentials: dict
    ) -> dict:
        installed_add_on_sid = _sid(params, "installed_add_on_sid")
        extension_sid = _sid(params, "extension_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/InstalledAddOns/{installed_add_on_sid}/Extensions/{extension_sid}",
            base=MARKETPLACE_V1_BASE,
        )
        return {"marketplace_installed_add_on_extension": _clean(resp)}

    def _update_marketplace_installed_add_on_extension(
        self, params: dict, credentials: dict
    ) -> dict:
        installed_add_on_sid = _sid(params, "installed_add_on_sid")
        extension_sid = _sid(params, "extension_sid")
        form = _fields(params, {"enabled": "Enabled"})
        resp = self._request(
            credentials,
            "POST",
            f"/InstalledAddOns/{installed_add_on_sid}/Extensions/{extension_sid}",
            base=MARKETPLACE_V1_BASE,
            form=form,
        )
        return {"marketplace_installed_add_on_extension": _clean(resp)}

    def _create_messaging_typing_indicator(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(params, {"channel": "channel", "message_id": "messageId"})
        resp = self._request(
            credentials,
            "POST",
            "/Indicators/Typing.json",
            base=MESSAGING_V2_BASE,
            form=form,
        )
        return {"messaging_typing_indicator": _clean(resp)}

    def _list_messaging_senders(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, _fields(params, {"channel": "Channel"}))
        resp = self._request(
            credentials, "GET", "/Channels/Senders", base=MESSAGING_V2_BASE, query=query
        )
        return _page_result(resp, "senders", "messaging_senders")

    def _create_messaging_sender(self, params: dict, credentials: dict) -> dict:
        body = _json_fields(
            params,
            {
                "sender_id": "sender_id",
                "friendly_name": "friendly_name",
                "configuration": "configuration",
                "webhook": "webhook",
                "profile": "profile",
            },
        )
        resp = self._request(
            credentials, "POST", "/Channels/Senders", base=MESSAGING_V2_BASE, body=body
        )
        return {"messaging_sender": _clean(resp)}

    def _get_messaging_sender(self, params: dict, credentials: dict) -> dict:
        sender_sid = _sid(params, "sender_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Channels/Senders/{sender_sid}",
            base=MESSAGING_V2_BASE,
        )
        return {"messaging_sender": _clean(resp)}

    def _update_messaging_sender(self, params: dict, credentials: dict) -> dict:
        sender_sid = _sid(params, "sender_sid")
        body = _json_fields(
            params,
            {
                "friendly_name": "friendly_name",
                "configuration": "configuration",
                "webhook": "webhook",
                "profile": "profile",
            },
        )
        _require_any(body, "update_messaging_sender")
        resp = self._request(
            credentials,
            "POST",
            f"/Channels/Senders/{sender_sid}",
            base=MESSAGING_V2_BASE,
            body=body,
        )
        return {"messaging_sender": _clean(resp)}

    def _delete_messaging_sender(self, params: dict, credentials: dict) -> dict:
        sender_sid = _sid(params, "sender_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Channels/Senders/{sender_sid}",
            base=MESSAGING_V2_BASE,
        )
        return {"deleted": True}

    def _create_messaging_v3_typing_indicator(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_object(params, "body")
        resp = self._request(
            credentials,
            "POST",
            "/Indicators/Typing.json",
            base=MESSAGING_V3_BASE,
            body=body,
        )
        return {"messaging_v3_typing_indicator": _clean(resp)}

    def _list_monitor_alarms(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, _fields(params, {"sort_order": "SortOrder"}))
        resp = self._request(
            credentials, "GET", "/Alarms", base=MONITOR_V2_BASE, query=query
        )
        return _page_result(resp, "alarms", "monitor_alarms")

    def _create_monitor_alarm(self, params: dict, credentials: dict) -> dict:
        body = _json_fields(
            params,
            {
                "friendly_name": "friendlyName",
                "query_type": "queryType",
                "query": "query",
                "trigger_value": "triggerValue",
                "time_window": "timeWindow",
                "email": "email",
                "webhook": "webhook",
                "console_indicator": "consoleIndicator",
                "description": "description",
                "enabled": "enabled",
            },
        )
        resp = self._request(
            credentials, "POST", "/Alarms", base=MONITOR_V2_BASE, body=body
        )
        return {"monitor_alarm": _clean(resp)}

    def _get_monitor_alarm(self, params: dict, credentials: dict) -> dict:
        alarm_sid = _sid(params, "alarm_sid")
        resp = self._request(
            credentials, "GET", f"/Alarms/{alarm_sid}", base=MONITOR_V2_BASE
        )
        return {"monitor_alarm": _clean(resp)}

    def _update_monitor_alarm(self, params: dict, credentials: dict) -> dict:
        alarm_sid = _sid(params, "alarm_sid")
        body = _json_fields(
            params,
            {
                "friendly_name": "friendlyName",
                "query_type": "queryType",
                "query": "query",
                "trigger_value": "triggerValue",
                "time_window": "timeWindow",
                "email": "email",
                "webhook": "webhook",
                "console_indicator": "consoleIndicator",
                "description": "description",
                "enabled": "enabled",
            },
        )
        resp = self._request(
            credentials, "PUT", f"/Alarms/{alarm_sid}", base=MONITOR_V2_BASE, body=body
        )
        return {"monitor_alarm": _clean(resp)}

    def _delete_monitor_alarm(self, params: dict, credentials: dict) -> dict:
        alarm_sid = _sid(params, "alarm_sid")
        self._request(
            credentials, "DELETE", f"/Alarms/{alarm_sid}", base=MONITOR_V2_BASE
        )
        return {"deleted": True}

    def _update_monitor_alarm_status(self, params: dict, credentials: dict) -> dict:
        alarm_sid = _sid(params, "alarm_sid")
        body = _json_fields(params, {"enabled": "enabled"})
        resp = self._request(
            credentials,
            "PUT",
            f"/Alarms/{alarm_sid}/status",
            base=MONITOR_V2_BASE,
            body=body,
        )
        return {"monitor_alarm_status": _clean(resp)}

    def _create_numbers_bulk_eligibility(self, params: dict, credentials: dict) -> dict:
        body = _json_object(params, "body")
        resp = self._request(
            credentials,
            "POST",
            "/HostedNumber/Eligibility/Bulk",
            base=NUMBERS_V1_BASE,
            body=body,
        )
        return {"numbers_bulk_eligibility": _clean(resp)}

    def _get_numbers_bulk_eligibility(self, params: dict, credentials: dict) -> dict:
        request_id = _sid(params, "request_id")
        resp = self._request(
            credentials,
            "GET",
            f"/HostedNumber/Eligibility/Bulk/{request_id}",
            base=NUMBERS_V1_BASE,
        )
        return {"numbers_bulk_eligibility": _clean(resp)}

    def _create_numbers_eligibility(self, params: dict, credentials: dict) -> dict:
        body = _json_object(params, "body")
        resp = self._request(
            credentials,
            "POST",
            "/HostedNumber/Eligibility",
            base=NUMBERS_V1_BASE,
            body=body,
        )
        return {"numbers_eligibility": _clean(resp)}

    def _create_numbers_porting_port_in(self, params: dict, credentials: dict) -> dict:
        body = _json_fields(
            params,
            {
                "account_sid": "account_sid",
                "documents": "documents",
                "phone_numbers": "phone_numbers",
                "losing_carrier_information": "losing_carrier_information",
                "notification_emails": "notification_emails",
                "target_port_in_date": "target_port_in_date",
                "target_port_in_time_range_start": "target_port_in_time_range_start",
                "target_port_in_time_range_end": "target_port_in_time_range_end",
                "bundle_sid": "bundle_sid",
                "portability_advance_carrier": "portability_advance_carrier",
                "auto_cancel_approval_numbers": "auto_cancel_approval_numbers",
            },
        )
        resp = self._request(
            credentials, "POST", "/Porting/PortIn", base=NUMBERS_V1_BASE, body=body
        )
        return {"numbers_porting_port_in": _clean(resp)}

    def _get_numbers_porting_port_in(self, params: dict, credentials: dict) -> dict:
        port_in_request_sid = _sid(params, "port_in_request_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Porting/PortIn/{port_in_request_sid}",
            base=NUMBERS_V1_BASE,
        )
        return {"numbers_porting_port_in": _clean(resp)}

    def _delete_numbers_porting_port_in(self, params: dict, credentials: dict) -> dict:
        port_in_request_sid = _sid(params, "port_in_request_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Porting/PortIn/{port_in_request_sid}",
            base=NUMBERS_V1_BASE,
        )
        return {"deleted": True}

    def _list_numbers_port_in_requests(self, params: dict, credentials: dict) -> dict:
        query = _token_query(
            params,
            _fields(
                params,
                {
                    "port_in_request_sid": "PortInRequestSid",
                    "port_in_request_status": "PortInRequestStatus",
                    "created_before": "CreatedBefore",
                    "created_after": "CreatedAfter",
                },
            ),
            100,
        )
        resp = self._request(
            credentials,
            "GET",
            "/Porting/PortIn/PortInRequests",
            base=NUMBERS_V1_BASE,
            query=query,
        )
        return _token_result(resp, "port_in_requests", "numbers_port_in_requests")

    def _get_numbers_porting_port_in_phone_number(
        self, params: dict, credentials: dict
    ) -> dict:
        port_in_request_sid = _sid(params, "port_in_request_sid")
        phone_number_sid = _sid(params, "phone_number_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Porting/PortIn/{port_in_request_sid}/PhoneNumber/{phone_number_sid}",
            base=NUMBERS_V1_BASE,
        )
        return {"numbers_porting_port_in_phone_number": _clean(resp)}

    def _delete_numbers_porting_port_in_phone_number(
        self, params: dict, credentials: dict
    ) -> dict:
        port_in_request_sid = _sid(params, "port_in_request_sid")
        phone_number_sid = _sid(params, "phone_number_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Porting/PortIn/{port_in_request_sid}/PhoneNumber/{phone_number_sid}",
            base=NUMBERS_V1_BASE,
        )
        return {"deleted": True}

    def _get_numbers_porting_portability(self, params: dict, credentials: dict) -> dict:
        phone_number = _segment(params, "phone_number")
        query = _fields(
            params,
            {"target_account_sid": "TargetAccountSid", "address_sid": "AddressSid"},
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Porting/Portability/PhoneNumber/{phone_number}",
            base=NUMBERS_V1_BASE,
            query=query,
        )
        return {"numbers_porting_portability": _clean(resp)}

    def _get_numbers_porting_webhook_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        resp = self._request(
            credentials, "GET", "/Porting/Configuration/Webhook", base=NUMBERS_V1_BASE
        )
        return {"numbers_porting_webhook_configuration": _clean(resp)}

    def _create_numbers_porting_webhook_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_object(params, "body")
        resp = self._request(
            credentials,
            "POST",
            "/Porting/Configuration/Webhook",
            base=NUMBERS_V1_BASE,
            body=body,
        )
        return {"numbers_porting_webhook_configuration": _clean(resp)}

    def _delete_numbers_porting_webhook_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        webhook_type = _segment(params, "webhook_type")
        self._request(
            credentials,
            "DELETE",
            f"/Porting/Configuration/Webhook/{webhook_type}",
            base=NUMBERS_V1_BASE,
        )
        return {"deleted": True}

    def _list_numbers_signing_request_configurations(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(
            params, _fields(params, {"country": "Country", "product": "Product"})
        )
        resp = self._request(
            credentials,
            "GET",
            "/SigningRequest/Configuration",
            base=NUMBERS_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "configurations", "numbers_signing_request_configurations"
        )

    def _create_numbers_signing_request_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_object(params, "body")
        resp = self._request(
            credentials,
            "POST",
            "/SigningRequest/Configuration",
            base=NUMBERS_V1_BASE,
            body=body,
        )
        return {"numbers_signing_request_configuration": _clean(resp)}

    def _create_numbers_sender_id_registration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params,
            {
                "regulation_id": "regulationId",
                "regulation_version": "regulationVersion",
                "friendly_name": "friendlyName",
                "status_notification_email": "statusNotificationEmail",
                "status_callback_url": "statusCallbackUrl",
                "comments": "comments",
                "theme_set_id": "themeSetId",
                "data": "data",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/SenderIdRegistrations",
            base=NUMBERS_V1_BASE,
            body=body,
        )
        # sessionToken: short-lived embedded-form session token
        return {
            "numbers_sender_id_registration": _clean(scrub.drop(resp, ["sessionToken"]))
        }

    def _create_numbers_caller_id_sms_verification(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params, {"to": "to", "locale": "locale", "friendly_name": "friendly_name"}
        )
        resp = self._request(
            credentials,
            "POST",
            "/CallerIds/SmsVerifications",
            base=NUMBERS_V1_BASE,
            body=body,
        )
        return {"numbers_caller_id_sms_verification": _clean(resp)}

    def _check_numbers_caller_id_sms_verification(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params,
            {
                "to": "to",
                "verification_code": "verification_code",
                "friendly_name": "friendly_name",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/CallerIds/SmsVerificationChecks",
            base=NUMBERS_V1_BASE,
            body=body,
        )
        return {"numbers_caller_id_sms_verification": _clean(resp)}

    def _create_numbers_caller_id_voice_verification(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params,
            {
                "phone_number": "phone_number",
                "friendly_name": "friendly_name",
                "custom_code": "custom_code",
                "call_delay": "call_delay",
                "status_callback": "status_callback",
                "status_callback_method": "status_callback_method",
                "extension": "extension",
                "custom_success_message": "custom_success_message",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/CallerIds/VoiceVerifications",
            base=NUMBERS_V1_BASE,
            body=body,
        )
        return {"numbers_caller_id_voice_verification": _clean(resp)}

    def _get_numbers_authorization_document(
        self, params: dict, credentials: dict
    ) -> dict:
        authorization_document_sid = _sid(params, "authorization_document_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/HostedNumber/AuthorizationDocuments/{authorization_document_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"numbers_authorization_document": _clean(resp)}

    def _delete_numbers_authorization_document(
        self, params: dict, credentials: dict
    ) -> dict:
        authorization_document_sid = _sid(params, "authorization_document_sid")
        self._request(
            credentials,
            "DELETE",
            f"/HostedNumber/AuthorizationDocuments/{authorization_document_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"deleted": True}

    def _list_numbers_authorization_documents(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(
            params, _fields(params, {"email": "Email", "status": "Status"})
        )
        resp = self._request(
            credentials,
            "GET",
            "/HostedNumber/AuthorizationDocuments",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return _page_result(resp, "items", "numbers_authorization_documents")

    def _create_numbers_authorization_document(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "address_sid": "AddressSid",
                "email": "Email",
                "contact_phone_number": "ContactPhoneNumber",
                "hosted_number_order_sids": "HostedNumberOrderSids",
                "contact_title": "ContactTitle",
                "cc_emails": "CcEmails",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/HostedNumber/AuthorizationDocuments",
            base=NUMBERS_V2_BASE,
            form=form,
        )
        return {"numbers_authorization_document": _clean(resp)}

    def _get_numbers_bulk_hosted_number_order(
        self, params: dict, credentials: dict
    ) -> dict:
        bulk_hosting_sid = _sid(params, "bulk_hosting_sid")
        query = _fields(params, {"order_status": "OrderStatus"})
        resp = self._request(
            credentials,
            "GET",
            f"/HostedNumber/Orders/Bulk/{bulk_hosting_sid}",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return {"numbers_bulk_hosted_number_order": _clean(resp)}

    def _create_numbers_bulk_hosted_number_order(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_object(params, "body")
        resp = self._request(
            credentials,
            "POST",
            "/HostedNumber/Orders/Bulk",
            base=NUMBERS_V2_BASE,
            body=body,
        )
        return {"numbers_bulk_hosted_number_order": _clean(resp)}

    def _list_numbers_bundles(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "status": "Status",
                    "bundle_sids": "BundleSids",
                    "friendly_name": "FriendlyName",
                    "regulation_sid": "RegulationSid",
                    "iso_country": "IsoCountry",
                    "number_type": "NumberType",
                    "end_user_type": "EndUserType",
                    "has_valid_until_date": "HasValidUntilDate",
                    "sort_by": "SortBy",
                    "sort_direction": "SortDirection",
                    "valid_until_date": "ValidUntilDate",
                    "valid_until_date_before": "ValidUntilDate<",
                    "valid_until_date_after": "ValidUntilDate>",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            "/RegulatoryCompliance/Bundles",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return _page_result(resp, "results", "numbers_bundles")

    def _create_numbers_bundle(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "email": "Email",
                "status_callback": "StatusCallback",
                "regulation_sid": "RegulationSid",
                "iso_country": "IsoCountry",
                "end_user_type": "EndUserType",
                "number_type": "NumberType",
                "is_test": "IsTest",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/RegulatoryCompliance/Bundles",
            base=NUMBERS_V2_BASE,
            form=form,
        )
        return {"numbers_bundle": _clean(resp)}

    def _get_numbers_bundle(self, params: dict, credentials: dict) -> dict:
        bundle_sid = _sid(params, "bundle_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/RegulatoryCompliance/Bundles/{bundle_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"numbers_bundle": _clean(resp)}

    def _update_numbers_bundle(self, params: dict, credentials: dict) -> dict:
        bundle_sid = _sid(params, "bundle_sid")
        form = _fields(
            params,
            {
                "status": "Status",
                "status_callback": "StatusCallback",
                "friendly_name": "FriendlyName",
                "email": "Email",
            },
        )
        _require_any(form, "update_numbers_bundle")
        resp = self._request(
            credentials,
            "POST",
            f"/RegulatoryCompliance/Bundles/{bundle_sid}",
            base=NUMBERS_V2_BASE,
            form=form,
        )
        return {"numbers_bundle": _clean(resp)}

    def _delete_numbers_bundle(self, params: dict, credentials: dict) -> dict:
        bundle_sid = _sid(params, "bundle_sid")
        self._request(
            credentials,
            "DELETE",
            f"/RegulatoryCompliance/Bundles/{bundle_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"deleted": True}

    def _create_numbers_bundle_clone(self, params: dict, credentials: dict) -> dict:
        bundle_sid = _sid(params, "bundle_sid")
        form = _fields(
            params,
            {
                "target_account_sid": "TargetAccountSid",
                "move_to_draft": "MoveToDraft",
                "friendly_name": "FriendlyName",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/RegulatoryCompliance/Bundles/{bundle_sid}/Clones",
            base=NUMBERS_V2_BASE,
            form=form,
        )
        return {"numbers_bundle_clone": _clean(resp)}

    def _list_numbers_bundle_copies(self, params: dict, credentials: dict) -> dict:
        bundle_sid = _sid(params, "bundle_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/RegulatoryCompliance/Bundles/{bundle_sid}/Copies",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return _page_result(resp, "results", "numbers_bundle_copies")

    def _create_numbers_bundle_copy(self, params: dict, credentials: dict) -> dict:
        bundle_sid = _sid(params, "bundle_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        resp = self._request(
            credentials,
            "POST",
            f"/RegulatoryCompliance/Bundles/{bundle_sid}/Copies",
            base=NUMBERS_V2_BASE,
            form=form,
        )
        return {"numbers_bundle_copy": _clean(resp)}

    def _list_numbers_dependent_hosted_number_orders(
        self, params: dict, credentials: dict
    ) -> dict:
        signing_document_sid = _sid(params, "signing_document_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "status": "Status",
                    "phone_number": "PhoneNumber",
                    "incoming_phone_number_sid": "IncomingPhoneNumberSid",
                    "friendly_name": "FriendlyName",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/HostedNumber/AuthorizationDocuments/{signing_document_sid}/DependentHostedNumberOrders",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return _page_result(resp, "items", "numbers_dependent_hosted_number_orders")

    def _list_numbers_end_users(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/RegulatoryCompliance/EndUsers",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return _page_result(resp, "results", "numbers_end_users")

    def _create_numbers_end_user(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "type": "Type",
                "attributes": "Attributes",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/RegulatoryCompliance/EndUsers",
            base=NUMBERS_V2_BASE,
            form=form,
        )
        return {"numbers_end_user": _clean(resp)}

    def _get_numbers_end_user(self, params: dict, credentials: dict) -> dict:
        end_user_sid = _sid(params, "end_user_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/RegulatoryCompliance/EndUsers/{end_user_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"numbers_end_user": _clean(resp)}

    def _update_numbers_end_user(self, params: dict, credentials: dict) -> dict:
        end_user_sid = _sid(params, "end_user_sid")
        form = _fields(
            params, {"friendly_name": "FriendlyName", "attributes": "Attributes"}
        )
        _require_any(form, "update_numbers_end_user")
        resp = self._request(
            credentials,
            "POST",
            f"/RegulatoryCompliance/EndUsers/{end_user_sid}",
            base=NUMBERS_V2_BASE,
            form=form,
        )
        return {"numbers_end_user": _clean(resp)}

    def _delete_numbers_end_user(self, params: dict, credentials: dict) -> dict:
        end_user_sid = _sid(params, "end_user_sid")
        self._request(
            credentials,
            "DELETE",
            f"/RegulatoryCompliance/EndUsers/{end_user_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"deleted": True}

    def _list_numbers_end_user_types(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/RegulatoryCompliance/EndUserTypes",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return _page_result(resp, "end_user_types", "numbers_end_user_types")

    def _get_numbers_end_user_type(self, params: dict, credentials: dict) -> dict:
        end_user_type_sid = _sid(params, "end_user_type_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/RegulatoryCompliance/EndUserTypes/{end_user_type_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"numbers_end_user_type": _clean(resp)}

    def _list_numbers_evaluations(self, params: dict, credentials: dict) -> dict:
        bundle_sid = _sid(params, "bundle_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/RegulatoryCompliance/Bundles/{bundle_sid}/Evaluations",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return _page_result(resp, "results", "numbers_evaluations")

    def _create_numbers_evaluation(self, params: dict, credentials: dict) -> dict:
        bundle_sid = _sid(params, "bundle_sid")
        resp = self._request(
            credentials,
            "POST",
            f"/RegulatoryCompliance/Bundles/{bundle_sid}/Evaluations",
            base=NUMBERS_V2_BASE,
            form={},
        )
        return {"numbers_evaluation": _clean(resp)}

    def _get_numbers_evaluation(self, params: dict, credentials: dict) -> dict:
        bundle_sid = _sid(params, "bundle_sid")
        evaluation_sid = _sid(params, "evaluation_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/RegulatoryCompliance/Bundles/{bundle_sid}/Evaluations/{evaluation_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"numbers_evaluation": _clean(resp)}

    def _get_numbers_hosted_number_order(self, params: dict, credentials: dict) -> dict:
        order_sid = _sid(params, "order_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/HostedNumber/Orders/{order_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"numbers_hosted_number_order": _clean(resp)}

    def _update_numbers_hosted_number_order(
        self, params: dict, credentials: dict
    ) -> dict:
        order_sid = _sid(params, "order_sid")
        form = _fields(
            params,
            {
                "status": "Status",
                "verification_call_delay": "VerificationCallDelay",
                "verification_call_extension": "VerificationCallExtension",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/HostedNumber/Orders/{order_sid}",
            base=NUMBERS_V2_BASE,
            form=form,
        )
        return {"numbers_hosted_number_order": _clean(resp)}

    def _delete_numbers_hosted_number_order(
        self, params: dict, credentials: dict
    ) -> dict:
        order_sid = _sid(params, "order_sid")
        self._request(
            credentials,
            "DELETE",
            f"/HostedNumber/Orders/{order_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"deleted": True}

    def _list_numbers_hosted_number_orders(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "status": "Status",
                    "sms_capability": "SmsCapability",
                    "phone_number": "PhoneNumber",
                    "incoming_phone_number_sid": "IncomingPhoneNumberSid",
                    "friendly_name": "FriendlyName",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            "/HostedNumber/Orders",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return _page_result(resp, "items", "numbers_hosted_number_orders")

    def _create_numbers_hosted_number_order(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "phone_number": "PhoneNumber",
                "contact_phone_number": "ContactPhoneNumber",
                "address_sid": "AddressSid",
                "email": "Email",
                "account_sid": "AccountSid",
                "friendly_name": "FriendlyName",
                "cc_emails": "CcEmails",
                "sms_url": "SmsUrl",
                "sms_method": "SmsMethod",
                "sms_fallback_url": "SmsFallbackUrl",
                "sms_capability": "SmsCapability",
                "sms_fallback_method": "SmsFallbackMethod",
                "status_callback_url": "StatusCallbackUrl",
                "status_callback_method": "StatusCallbackMethod",
                "sms_application_sid": "SmsApplicationSid",
                "contact_title": "ContactTitle",
            },
        )
        resp = self._request(
            credentials, "POST", "/HostedNumber/Orders", base=NUMBERS_V2_BASE, form=form
        )
        return {"numbers_hosted_number_order": _clean(resp)}

    def _list_numbers_item_assignments(self, params: dict, credentials: dict) -> dict:
        bundle_sid = _sid(params, "bundle_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/RegulatoryCompliance/Bundles/{bundle_sid}/ItemAssignments",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return _page_result(resp, "results", "numbers_item_assignments")

    def _create_numbers_item_assignment(self, params: dict, credentials: dict) -> dict:
        bundle_sid = _sid(params, "bundle_sid")
        form = _fields(params, {"object_sid": "ObjectSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/RegulatoryCompliance/Bundles/{bundle_sid}/ItemAssignments",
            base=NUMBERS_V2_BASE,
            form=form,
        )
        return {"numbers_item_assignment": _clean(resp)}

    def _get_numbers_item_assignment(self, params: dict, credentials: dict) -> dict:
        bundle_sid = _sid(params, "bundle_sid")
        item_assignment_sid = _sid(params, "item_assignment_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/RegulatoryCompliance/Bundles/{bundle_sid}/ItemAssignments/{item_assignment_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"numbers_item_assignment": _clean(resp)}

    def _delete_numbers_item_assignment(self, params: dict, credentials: dict) -> dict:
        bundle_sid = _sid(params, "bundle_sid")
        item_assignment_sid = _sid(params, "item_assignment_sid")
        self._request(
            credentials,
            "DELETE",
            f"/RegulatoryCompliance/Bundles/{bundle_sid}/ItemAssignments/{item_assignment_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"deleted": True}

    def _list_numbers_regulations(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "end_user_type": "EndUserType",
                    "iso_country": "IsoCountry",
                    "number_type": "NumberType",
                    "include_constraints": "IncludeConstraints",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            "/RegulatoryCompliance/Regulations",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return _page_result(resp, "results", "numbers_regulations")

    def _get_numbers_regulation(self, params: dict, credentials: dict) -> dict:
        regulation_sid = _sid(params, "regulation_sid")
        query = _fields(params, {"include_constraints": "IncludeConstraints"})
        resp = self._request(
            credentials,
            "GET",
            f"/RegulatoryCompliance/Regulations/{regulation_sid}",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return {"numbers_regulation": _clean(resp)}

    def _create_numbers_replace_items(self, params: dict, credentials: dict) -> dict:
        bundle_sid = _sid(params, "bundle_sid")
        form = _fields(params, {"from_bundle_sid": "FromBundleSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/RegulatoryCompliance/Bundles/{bundle_sid}/ReplaceItems",
            base=NUMBERS_V2_BASE,
            form=form,
        )
        return {"numbers_replace_items": _clean(resp)}

    def _list_numbers_supporting_documents(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/RegulatoryCompliance/SupportingDocuments",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return _page_result(resp, "results", "numbers_supporting_documents")

    def _create_numbers_supporting_document(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "type": "Type",
                "attributes": "Attributes",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/RegulatoryCompliance/SupportingDocuments",
            base=NUMBERS_V2_BASE,
            form=form,
        )
        return {"numbers_supporting_document": _clean(resp)}

    def _get_numbers_supporting_document(self, params: dict, credentials: dict) -> dict:
        supporting_document_sid = _sid(params, "supporting_document_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/RegulatoryCompliance/SupportingDocuments/{supporting_document_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"numbers_supporting_document": _clean(resp)}

    def _update_numbers_supporting_document(
        self, params: dict, credentials: dict
    ) -> dict:
        supporting_document_sid = _sid(params, "supporting_document_sid")
        form = _fields(
            params, {"friendly_name": "FriendlyName", "attributes": "Attributes"}
        )
        _require_any(form, "update_numbers_supporting_document")
        resp = self._request(
            credentials,
            "POST",
            f"/RegulatoryCompliance/SupportingDocuments/{supporting_document_sid}",
            base=NUMBERS_V2_BASE,
            form=form,
        )
        return {"numbers_supporting_document": _clean(resp)}

    def _delete_numbers_supporting_document(
        self, params: dict, credentials: dict
    ) -> dict:
        supporting_document_sid = _sid(params, "supporting_document_sid")
        self._request(
            credentials,
            "DELETE",
            f"/RegulatoryCompliance/SupportingDocuments/{supporting_document_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"deleted": True}

    def _list_numbers_supporting_document_types(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/RegulatoryCompliance/SupportingDocumentTypes",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return _page_result(
            resp, "supporting_document_types", "numbers_supporting_document_types"
        )

    def _get_numbers_supporting_document_type(
        self, params: dict, credentials: dict
    ) -> dict:
        supporting_document_type_sid = _sid(params, "supporting_document_type_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/RegulatoryCompliance/SupportingDocumentTypes/{supporting_document_type_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"numbers_supporting_document_type": _clean(resp)}

    def _list_numbers_short_code_applications(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_number_query(
            params,
            _fields(
                params,
                {
                    "account_sid": "AccountSid",
                    "iso_country": "IsoCountry",
                    "status": "Status",
                    "friendly_name": "FriendlyName",
                    "sid": "Sid",
                },
            ),
            50,
        )
        resp = self._request(
            credentials,
            "GET",
            "/ShortCodes/Applications",
            base=NUMBERS_V2_BASE,
            query=query,
        )
        return _page_number_result(resp, "results", "numbers_short_code_applications")

    def _create_numbers_short_code_application(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params,
            {
                "friendly_name": "friendly_name",
                "iso_country": "iso_country",
                "business_information": "business_information",
                "setup": "setup",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/ShortCodes/Applications",
            base=NUMBERS_V2_BASE,
            body=body,
        )
        return {"numbers_short_code_application": _clean(resp)}

    def _get_numbers_short_code_application(
        self, params: dict, credentials: dict
    ) -> dict:
        application_sid = _sid(params, "application_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/ShortCodes/Applications/{application_sid}",
            base=NUMBERS_V2_BASE,
        )
        return {"numbers_short_code_application": _clean(resp)}

    def _create_numbers_v3_hosted_number_order(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "phone_number": "phoneNumber",
                "sms_capability": "smsCapability",
                "account_sid": "accountSid",
                "friendly_name": "friendlyName",
                "unique_name": "uniqueName",
                "cc_emails": "ccEmails",
                "sms_url": "smsUrl",
                "sms_method": "smsMethod",
                "sms_fallback_url": "smsFallbackUrl",
                "sms_fallback_method": "smsFallbackMethod",
                "status_callback_url": "statusCallbackUrl",
                "status_callback_method": "statusCallbackMethod",
                "sms_application_sid": "smsApplicationSid",
                "address_sid": "addressSid",
                "email": "email",
                "verification_type": "verificationType",
                "verification_document_sid": "verificationDocumentSid",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/HostedNumbers/HostedNumberOrders",
            base=NUMBERS_V3_BASE,
            form=form,
        )
        return {"numbers_v3_hosted_number_order": _clean(resp)}

    def _get_proxy_interaction(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        session_sid = _sid(params, "session_sid")
        interaction_sid = _sid(params, "interaction_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Sessions/{session_sid}/Interactions/{interaction_sid}",
            base=PROXY_V1_BASE,
        )
        return {"proxy_interaction": _clean(resp)}

    def _delete_proxy_interaction(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        session_sid = _sid(params, "session_sid")
        interaction_sid = _sid(params, "interaction_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Sessions/{session_sid}/Interactions/{interaction_sid}",
            base=PROXY_V1_BASE,
        )
        return {"deleted": True}

    def _list_proxy_interactions(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        session_sid = _sid(params, "session_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Sessions/{session_sid}/Interactions",
            base=PROXY_V1_BASE,
            query=query,
        )
        return _page_result(resp, "interactions", "proxy_interactions")

    def _list_proxy_message_interactions(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        session_sid = _sid(params, "session_sid")
        participant_sid = _sid(params, "participant_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Sessions/{session_sid}/Participants/{participant_sid}/MessageInteractions",
            base=PROXY_V1_BASE,
            query=query,
        )
        return _page_result(resp, "interactions", "proxy_message_interactions")

    def _create_proxy_message_interaction(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        session_sid = _sid(params, "session_sid")
        participant_sid = _sid(params, "participant_sid")
        form = _fields(params, {"body": "Body"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Sessions/{session_sid}/Participants/{participant_sid}/MessageInteractions",
            base=PROXY_V1_BASE,
            form=form,
        )
        return {"proxy_message_interaction": _clean(resp)}

    def _get_proxy_message_interaction(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        session_sid = _sid(params, "session_sid")
        participant_sid = _sid(params, "participant_sid")
        message_interaction_sid = _sid(params, "message_interaction_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Sessions/{session_sid}/Participants/{participant_sid}/MessageInteractions/{message_interaction_sid}",
            base=PROXY_V1_BASE,
        )
        return {"proxy_message_interaction": _clean(resp)}

    def _get_proxy_participant(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        session_sid = _sid(params, "session_sid")
        participant_sid = _sid(params, "participant_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Sessions/{session_sid}/Participants/{participant_sid}",
            base=PROXY_V1_BASE,
        )
        return {"proxy_participant": _clean(resp)}

    def _delete_proxy_participant(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        session_sid = _sid(params, "session_sid")
        participant_sid = _sid(params, "participant_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Sessions/{session_sid}/Participants/{participant_sid}",
            base=PROXY_V1_BASE,
        )
        return {"deleted": True}

    def _list_proxy_participants(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        session_sid = _sid(params, "session_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Sessions/{session_sid}/Participants",
            base=PROXY_V1_BASE,
            query=query,
        )
        return _page_result(resp, "participants", "proxy_participants")

    def _create_proxy_participant(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        session_sid = _sid(params, "session_sid")
        form = _fields(
            params,
            {
                "identifier": "Identifier",
                "friendly_name": "FriendlyName",
                "proxy_identifier": "ProxyIdentifier",
                "proxy_identifier_sid": "ProxyIdentifierSid",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Sessions/{session_sid}/Participants",
            base=PROXY_V1_BASE,
            form=form,
        )
        return {"proxy_participant": _clean(resp)}

    def _list_proxy_phone_numbers(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/PhoneNumbers",
            base=PROXY_V1_BASE,
            query=query,
        )
        return _page_result(resp, "phone_numbers", "proxy_phone_numbers")

    def _create_proxy_phone_number(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {"sid": "Sid", "phone_number": "PhoneNumber", "is_reserved": "IsReserved"},
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/PhoneNumbers",
            base=PROXY_V1_BASE,
            form=form,
        )
        return {"proxy_phone_number": _clean(resp)}

    def _get_proxy_phone_number(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        phone_number_sid = _sid(params, "phone_number_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/PhoneNumbers/{phone_number_sid}",
            base=PROXY_V1_BASE,
        )
        return {"proxy_phone_number": _clean(resp)}

    def _update_proxy_phone_number(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        phone_number_sid = _sid(params, "phone_number_sid")
        form = _fields(params, {"is_reserved": "IsReserved"})
        _require_any(form, "update_proxy_phone_number")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/PhoneNumbers/{phone_number_sid}",
            base=PROXY_V1_BASE,
            form=form,
        )
        return {"proxy_phone_number": _clean(resp)}

    def _delete_proxy_phone_number(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        phone_number_sid = _sid(params, "phone_number_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/PhoneNumbers/{phone_number_sid}",
            base=PROXY_V1_BASE,
        )
        return {"deleted": True}

    def _get_proxy_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        resp = self._request(
            credentials, "GET", f"/Services/{service_sid}", base=PROXY_V1_BASE
        )
        return {"proxy_service": _clean(resp)}

    def _update_proxy_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {
                "unique_name": "UniqueName",
                "default_ttl": "DefaultTtl",
                "callback_url": "CallbackUrl",
                "geo_match_level": "GeoMatchLevel",
                "number_selection_behavior": "NumberSelectionBehavior",
                "intercept_callback_url": "InterceptCallbackUrl",
                "out_of_session_callback_url": "OutOfSessionCallbackUrl",
                "chat_instance_sid": "ChatInstanceSid",
            },
        )
        _require_any(form, "update_proxy_service")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}",
            base=PROXY_V1_BASE,
            form=form,
        )
        return {"proxy_service": _clean(resp)}

    def _delete_proxy_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        self._request(
            credentials, "DELETE", f"/Services/{service_sid}", base=PROXY_V1_BASE
        )
        return {"deleted": True}

    def _list_proxy_services(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/Services", base=PROXY_V1_BASE, query=query
        )
        return _page_result(resp, "services", "proxy_services")

    def _create_proxy_service(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "unique_name": "UniqueName",
                "default_ttl": "DefaultTtl",
                "callback_url": "CallbackUrl",
                "geo_match_level": "GeoMatchLevel",
                "number_selection_behavior": "NumberSelectionBehavior",
                "intercept_callback_url": "InterceptCallbackUrl",
                "out_of_session_callback_url": "OutOfSessionCallbackUrl",
                "chat_instance_sid": "ChatInstanceSid",
            },
        )
        resp = self._request(
            credentials, "POST", "/Services", base=PROXY_V1_BASE, form=form
        )
        return {"proxy_service": _clean(resp)}

    def _get_proxy_session(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        session_sid = _sid(params, "session_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Sessions/{session_sid}",
            base=PROXY_V1_BASE,
        )
        return {"proxy_session": _clean(resp)}

    def _update_proxy_session(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        session_sid = _sid(params, "session_sid")
        form = _fields(
            params, {"date_expiry": "DateExpiry", "ttl": "Ttl", "status": "Status"}
        )
        _require_any(form, "update_proxy_session")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Sessions/{session_sid}",
            base=PROXY_V1_BASE,
            form=form,
        )
        return {"proxy_session": _clean(resp)}

    def _delete_proxy_session(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        session_sid = _sid(params, "session_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Sessions/{session_sid}",
            base=PROXY_V1_BASE,
        )
        return {"deleted": True}

    def _list_proxy_sessions(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Sessions",
            base=PROXY_V1_BASE,
            query=query,
        )
        return _page_result(resp, "sessions", "proxy_sessions")

    def _create_proxy_session(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {
                "unique_name": "UniqueName",
                "date_expiry": "DateExpiry",
                "ttl": "Ttl",
                "mode": "Mode",
                "status": "Status",
                "participants": "Participants",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Sessions",
            base=PROXY_V1_BASE,
            form=form,
        )
        return {"proxy_session": _clean(resp)}

    def _get_routes_sip_domain(self, params: dict, credentials: dict) -> dict:
        sip_domain = _segment(params, "sip_domain")
        resp = self._request(
            credentials, "GET", f"/SipDomains/{sip_domain}", base=ROUTES_V2_BASE
        )
        return {"routes_sip_domain": _clean(resp)}

    def _update_routes_sip_domain(self, params: dict, credentials: dict) -> dict:
        sip_domain = _segment(params, "sip_domain")
        form = _fields(
            params, {"voice_region": "VoiceRegion", "friendly_name": "FriendlyName"}
        )
        _require_any(form, "update_routes_sip_domain")
        resp = self._request(
            credentials,
            "POST",
            f"/SipDomains/{sip_domain}",
            base=ROUTES_V2_BASE,
            form=form,
        )
        return {"routes_sip_domain": _clean(resp)}

    def _get_routes_trunk(self, params: dict, credentials: dict) -> dict:
        sip_trunk_domain = _segment(params, "sip_trunk_domain")
        resp = self._request(
            credentials, "GET", f"/Trunks/{sip_trunk_domain}", base=ROUTES_V2_BASE
        )
        return {"routes_trunk": _clean(resp)}

    def _update_routes_trunk(self, params: dict, credentials: dict) -> dict:
        sip_trunk_domain = _segment(params, "sip_trunk_domain")
        form = _fields(
            params, {"voice_region": "VoiceRegion", "friendly_name": "FriendlyName"}
        )
        _require_any(form, "update_routes_trunk")
        resp = self._request(
            credentials,
            "POST",
            f"/Trunks/{sip_trunk_domain}",
            base=ROUTES_V2_BASE,
            form=form,
        )
        return {"routes_trunk": _clean(resp)}

    def _get_routes_phone_number(self, params: dict, credentials: dict) -> dict:
        phone_number = _segment(params, "phone_number")
        resp = self._request(
            credentials, "GET", f"/PhoneNumbers/{phone_number}", base=ROUTES_V3_BASE
        )
        return {"routes_phone_number": _clean(resp)}

    def _update_routes_phone_number(self, params: dict, credentials: dict) -> dict:
        phone_number = _segment(params, "phone_number")
        form = _fields(
            params,
            {
                "voice_region": "voiceRegion",
                "messaging_region": "messagingRegion",
                "friendly_name": "friendlyName",
            },
        )
        _require_any(form, "update_routes_phone_number")
        resp = self._request(
            credentials,
            "POST",
            f"/PhoneNumbers/{phone_number}",
            base=ROUTES_V3_BASE,
            form=form,
        )
        return {"routes_phone_number": _clean(resp)}

    def _get_routes_short_code(self, params: dict, credentials: dict) -> dict:
        iso_country_code = _segment(params, "iso_country_code")
        short_code = _segment(params, "short_code")
        resp = self._request(
            credentials,
            "GET",
            f"/ShortCodes/{iso_country_code}/{short_code}",
            base=ROUTES_V3_BASE,
        )
        return {"routes_short_code": _clean(resp)}

    def _update_routes_short_code(self, params: dict, credentials: dict) -> dict:
        iso_country_code = _segment(params, "iso_country_code")
        short_code = _segment(params, "short_code")
        form = _fields(
            params,
            {"messaging_region": "messagingRegion", "friendly_name": "friendlyName"},
        )
        _require_any(form, "update_routes_short_code")
        resp = self._request(
            credentials,
            "POST",
            f"/ShortCodes/{iso_country_code}/{short_code}",
            base=ROUTES_V3_BASE,
            form=form,
        )
        return {"routes_short_code": _clean(resp)}

    def _list_serverless_assets(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Assets",
            base=SERVERLESS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "assets", "serverless_assets")

    def _create_serverless_asset(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Assets",
            base=SERVERLESS_V1_BASE,
            form=form,
        )
        return {"serverless_asset": _clean(resp)}

    def _get_serverless_asset(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        asset_sid = _sid(params, "asset_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Assets/{asset_sid}",
            base=SERVERLESS_V1_BASE,
        )
        return {"serverless_asset": _clean(resp)}

    def _update_serverless_asset(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        asset_sid = _sid(params, "asset_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Assets/{asset_sid}",
            base=SERVERLESS_V1_BASE,
            form=form,
        )
        return {"serverless_asset": _clean(resp)}

    def _delete_serverless_asset(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        asset_sid = _sid(params, "asset_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Assets/{asset_sid}",
            base=SERVERLESS_V1_BASE,
        )
        return {"deleted": True}

    def _list_serverless_asset_versions(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        asset_sid = _sid(params, "asset_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Assets/{asset_sid}/Versions",
            base=SERVERLESS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "asset_versions", "serverless_asset_versions")

    def _get_serverless_asset_version(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        asset_sid = _sid(params, "asset_sid")
        version_sid = _sid(params, "version_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Assets/{asset_sid}/Versions/{version_sid}",
            base=SERVERLESS_V1_BASE,
        )
        return {"serverless_asset_version": _clean(resp)}

    def _list_serverless_builds(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Builds",
            base=SERVERLESS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "builds", "serverless_builds")

    def _create_serverless_build(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {
                "asset_versions": "AssetVersions",
                "function_versions": "FunctionVersions",
                "dependencies": "Dependencies",
                "runtime": "Runtime",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Builds",
            base=SERVERLESS_V1_BASE,
            form=form,
        )
        return {"serverless_build": _clean(resp)}

    def _get_serverless_build(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        build_sid = _sid(params, "build_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Builds/{build_sid}",
            base=SERVERLESS_V1_BASE,
        )
        return {"serverless_build": _clean(resp)}

    def _delete_serverless_build(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        build_sid = _sid(params, "build_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Builds/{build_sid}",
            base=SERVERLESS_V1_BASE,
        )
        return {"deleted": True}

    def _get_serverless_build_status(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        build_sid = _sid(params, "build_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Builds/{build_sid}/Status",
            base=SERVERLESS_V1_BASE,
        )
        return {"serverless_build_status": _clean(resp)}

    def _list_serverless_deployments(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        environment_sid = _sid(params, "environment_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Environments/{environment_sid}/Deployments",
            base=SERVERLESS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "deployments", "serverless_deployments")

    def _create_serverless_deployment(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        environment_sid = _sid(params, "environment_sid")
        form = _fields(params, {"build_sid": "BuildSid", "is_plugin": "IsPlugin"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Environments/{environment_sid}/Deployments",
            base=SERVERLESS_V1_BASE,
            form=form,
        )
        return {"serverless_deployment": _clean(resp)}

    def _get_serverless_deployment(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        environment_sid = _sid(params, "environment_sid")
        deployment_sid = _sid(params, "deployment_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Environments/{environment_sid}/Deployments/{deployment_sid}",
            base=SERVERLESS_V1_BASE,
        )
        return {"serverless_deployment": _clean(resp)}

    def _list_serverless_environments(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Environments",
            base=SERVERLESS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "environments", "serverless_environments")

    def _create_serverless_environment(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params, {"unique_name": "UniqueName", "domain_suffix": "DomainSuffix"}
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Environments",
            base=SERVERLESS_V1_BASE,
            form=form,
        )
        return {"serverless_environment": _clean(resp)}

    def _get_serverless_environment(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        environment_sid = _sid(params, "environment_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Environments/{environment_sid}",
            base=SERVERLESS_V1_BASE,
        )
        return {"serverless_environment": _clean(resp)}

    def _delete_serverless_environment(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        environment_sid = _sid(params, "environment_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Environments/{environment_sid}",
            base=SERVERLESS_V1_BASE,
        )
        return {"deleted": True}

    def _list_serverless_functions(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Functions",
            base=SERVERLESS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "functions", "serverless_functions")

    def _create_serverless_function(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Functions",
            base=SERVERLESS_V1_BASE,
            form=form,
        )
        return {"serverless_function": _clean(resp)}

    def _get_serverless_function(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        function_sid = _sid(params, "function_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Functions/{function_sid}",
            base=SERVERLESS_V1_BASE,
        )
        return {"serverless_function": _clean(resp)}

    def _update_serverless_function(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        function_sid = _sid(params, "function_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Functions/{function_sid}",
            base=SERVERLESS_V1_BASE,
            form=form,
        )
        return {"serverless_function": _clean(resp)}

    def _delete_serverless_function(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        function_sid = _sid(params, "function_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Functions/{function_sid}",
            base=SERVERLESS_V1_BASE,
        )
        return {"deleted": True}

    def _list_serverless_function_versions(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        function_sid = _sid(params, "function_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Functions/{function_sid}/Versions",
            base=SERVERLESS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "function_versions", "serverless_function_versions")

    def _get_serverless_function_version(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        function_sid = _sid(params, "function_sid")
        version_sid = _sid(params, "version_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Functions/{function_sid}/Versions/{version_sid}",
            base=SERVERLESS_V1_BASE,
        )
        return {"serverless_function_version": _clean(resp)}

    def _get_serverless_function_version_content(
        self, params: dict, credentials: dict
    ) -> dict:
        service_sid = _sid(params, "service_sid")
        function_sid = _sid(params, "function_sid")
        version_sid = _sid(params, "version_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Functions/{function_sid}/Versions/{version_sid}/Content",
            base=SERVERLESS_V1_BASE,
        )
        return {"serverless_function_version_content": _clean(resp)}

    def _list_serverless_logs(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        environment_sid = _sid(params, "environment_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "function_sid": "FunctionSid",
                    "start_date": "StartDate",
                    "end_date": "EndDate",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Environments/{environment_sid}/Logs",
            base=SERVERLESS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "logs", "serverless_logs")

    def _get_serverless_log(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        environment_sid = _sid(params, "environment_sid")
        log_sid = _sid(params, "log_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Environments/{environment_sid}/Logs/{log_sid}",
            base=SERVERLESS_V1_BASE,
        )
        return {"serverless_log": _clean(resp)}

    def _list_serverless_services(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/Services", base=SERVERLESS_V1_BASE, query=query
        )
        return _page_result(resp, "services", "serverless_services")

    def _create_serverless_service(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "unique_name": "UniqueName",
                "friendly_name": "FriendlyName",
                "include_credentials": "IncludeCredentials",
                "ui_editable": "UiEditable",
            },
        )
        resp = self._request(
            credentials, "POST", "/Services", base=SERVERLESS_V1_BASE, form=form
        )
        return {"serverless_service": _clean(resp)}

    def _get_serverless_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        resp = self._request(
            credentials, "GET", f"/Services/{service_sid}", base=SERVERLESS_V1_BASE
        )
        return {"serverless_service": _clean(resp)}

    def _update_serverless_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {
                "include_credentials": "IncludeCredentials",
                "friendly_name": "FriendlyName",
                "ui_editable": "UiEditable",
            },
        )
        _require_any(form, "update_serverless_service")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}",
            base=SERVERLESS_V1_BASE,
            form=form,
        )
        return {"serverless_service": _clean(resp)}

    def _delete_serverless_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        self._request(
            credentials, "DELETE", f"/Services/{service_sid}", base=SERVERLESS_V1_BASE
        )
        return {"deleted": True}

    def _list_serverless_variables(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        environment_sid = _sid(params, "environment_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Environments/{environment_sid}/Variables",
            base=SERVERLESS_V1_BASE,
            query=query,
        )
        result = _page_result(resp, "variables", "serverless_variables")
        # value: environment variable value, often an API secret
        result["serverless_variables"] = [
            scrub.drop(i, ["value"]) for i in result["serverless_variables"]
        ]
        return result

    def _create_serverless_variable(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        environment_sid = _sid(params, "environment_sid")
        form = _fields(params, {"key": "Key", "value": "Value"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Environments/{environment_sid}/Variables",
            base=SERVERLESS_V1_BASE,
            form=form,
        )
        # value: environment variable value, often an API secret
        return {"serverless_variable": _clean(scrub.drop(resp, ["value"]))}

    def _get_serverless_variable(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        environment_sid = _sid(params, "environment_sid")
        variable_sid = _sid(params, "variable_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Environments/{environment_sid}/Variables/{variable_sid}",
            base=SERVERLESS_V1_BASE,
        )
        # value: environment variable value, often an API secret
        return {"serverless_variable": _clean(scrub.drop(resp, ["value"]))}

    def _update_serverless_variable(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        environment_sid = _sid(params, "environment_sid")
        variable_sid = _sid(params, "variable_sid")
        form = _fields(params, {"key": "Key", "value": "Value"})
        _require_any(form, "update_serverless_variable")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Environments/{environment_sid}/Variables/{variable_sid}",
            base=SERVERLESS_V1_BASE,
            form=form,
        )
        # value: environment variable value, often an API secret
        return {"serverless_variable": _clean(scrub.drop(resp, ["value"]))}

    def _delete_serverless_variable(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        environment_sid = _sid(params, "environment_sid")
        variable_sid = _sid(params, "variable_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Environments/{environment_sid}/Variables/{variable_sid}",
            base=SERVERLESS_V1_BASE,
        )
        return {"deleted": True}

    def _list_studio_executions(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "status": "status",
                    "date_created_from": "DateCreatedFrom",
                    "date_created_to": "DateCreatedTo",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Flows/{flow_sid}/Executions",
            base=STUDIO_V2_BASE,
            query=query,
        )
        return _page_result(resp, "executions", "studio_executions")

    def _create_studio_execution(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        form = _fields(params, {"to": "To", "from": "From", "parameters": "Parameters"})
        resp = self._request(
            credentials,
            "POST",
            f"/Flows/{flow_sid}/Executions",
            base=STUDIO_V2_BASE,
            form=form,
        )
        return {"studio_execution": _clean(resp)}

    def _get_studio_execution(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        execution_sid = _sid(params, "execution_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Flows/{flow_sid}/Executions/{execution_sid}",
            base=STUDIO_V2_BASE,
        )
        return {"studio_execution": _clean(resp)}

    def _update_studio_execution(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        execution_sid = _sid(params, "execution_sid")
        form = _fields(params, {"status": "Status"})
        resp = self._request(
            credentials,
            "POST",
            f"/Flows/{flow_sid}/Executions/{execution_sid}",
            base=STUDIO_V2_BASE,
            form=form,
        )
        return {"studio_execution": _clean(resp)}

    def _delete_studio_execution(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        execution_sid = _sid(params, "execution_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Flows/{flow_sid}/Executions/{execution_sid}",
            base=STUDIO_V2_BASE,
        )
        return {"deleted": True}

    def _get_studio_execution_context(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        execution_sid = _sid(params, "execution_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Flows/{flow_sid}/Executions/{execution_sid}/Context",
            base=STUDIO_V2_BASE,
        )
        return {"studio_execution_context": _clean(resp)}

    def _list_studio_execution_steps(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        execution_sid = _sid(params, "execution_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Flows/{flow_sid}/Executions/{execution_sid}/Steps",
            base=STUDIO_V2_BASE,
            query=query,
        )
        return _page_result(resp, "steps", "studio_execution_steps")

    def _get_studio_execution_step(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        execution_sid = _sid(params, "execution_sid")
        step_sid = _sid(params, "step_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Flows/{flow_sid}/Executions/{execution_sid}/Steps/{step_sid}",
            base=STUDIO_V2_BASE,
        )
        return {"studio_execution_step": _clean(resp)}

    def _get_studio_execution_step_context(
        self, params: dict, credentials: dict
    ) -> dict:
        flow_sid = _sid(params, "flow_sid")
        execution_sid = _sid(params, "execution_sid")
        step_sid = _sid(params, "step_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Flows/{flow_sid}/Executions/{execution_sid}/Steps/{step_sid}/Context",
            base=STUDIO_V2_BASE,
        )
        return {"studio_execution_step_context": _clean(resp)}

    def _list_studio_flows(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/Flows", base=STUDIO_V2_BASE, query=query
        )
        return _page_result(resp, "flows", "studio_flows")

    def _create_studio_flow(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "status": "Status",
                "definition": "Definition",
                "commit_message": "CommitMessage",
                "author_sid": "AuthorSid",
            },
        )
        resp = self._request(
            credentials, "POST", "/Flows", base=STUDIO_V2_BASE, form=form
        )
        return {"studio_flow": _clean(resp)}

    def _get_studio_flow(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        resp = self._request(
            credentials, "GET", f"/Flows/{flow_sid}", base=STUDIO_V2_BASE
        )
        return {"studio_flow": _clean(resp)}

    def _update_studio_flow(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        form = _fields(
            params,
            {
                "status": "Status",
                "friendly_name": "FriendlyName",
                "definition": "Definition",
                "commit_message": "CommitMessage",
                "author_sid": "AuthorSid",
            },
        )
        resp = self._request(
            credentials, "POST", f"/Flows/{flow_sid}", base=STUDIO_V2_BASE, form=form
        )
        return {"studio_flow": _clean(resp)}

    def _delete_studio_flow(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        self._request(credentials, "DELETE", f"/Flows/{flow_sid}", base=STUDIO_V2_BASE)
        return {"deleted": True}

    def _list_studio_flow_revisions(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Flows/{flow_sid}/Revisions",
            base=STUDIO_V2_BASE,
            query=query,
        )
        return _page_result(resp, "revisions", "studio_flow_revisions")

    def _get_studio_flow_revision(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        revision = _segment(params, "revision")
        resp = self._request(
            credentials,
            "GET",
            f"/Flows/{flow_sid}/Revisions/{revision}",
            base=STUDIO_V2_BASE,
        )
        return {"studio_flow_revision": _clean(resp)}

    def _validate_studio_flow(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "status": "Status",
                "definition": "Definition",
                "commit_message": "CommitMessage",
            },
        )
        resp = self._request(
            credentials, "POST", "/Flows/Validate", base=STUDIO_V2_BASE, form=form
        )
        return {"flow_validation": _clean(resp)}

    def _get_studio_test_user(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        resp = self._request(
            credentials, "GET", f"/Flows/{flow_sid}/TestUsers", base=STUDIO_V2_BASE
        )
        return {"studio_test_user": _clean(resp)}

    def _update_studio_test_user(self, params: dict, credentials: dict) -> dict:
        flow_sid = _sid(params, "flow_sid")
        form = _fields(params, {"test_users": "TestUsers"})
        resp = self._request(
            credentials,
            "POST",
            f"/Flows/{flow_sid}/TestUsers",
            base=STUDIO_V2_BASE,
            form=form,
        )
        return {"studio_test_user": _clean(resp)}

    def _list_supersim_billing_periods(self, params: dict, credentials: dict) -> dict:
        sim_sid = _sid(params, "sim_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Sims/{sim_sid}/BillingPeriods",
            base=SUPERSIM_V1_BASE,
            query=query,
        )
        return _page_result(resp, "billing_periods", "supersim_billing_periods")

    def _list_supersim_esim_profiles(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(params, {"eid": "Eid", "sim_sid": "SimSid", "status": "Status"}),
        )
        resp = self._request(
            credentials, "GET", "/ESimProfiles", base=SUPERSIM_V1_BASE, query=query
        )
        return _page_result(resp, "esim_profiles", "supersim_esim_profiles")

    def _create_supersim_esim_profile(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "callback_url": "CallbackUrl",
                "callback_method": "CallbackMethod",
                "generate_matching_id": "GenerateMatchingId",
                "eid": "Eid",
            },
        )
        resp = self._request(
            credentials, "POST", "/ESimProfiles", base=SUPERSIM_V1_BASE, form=form
        )
        return {"supersim_esim_profile": _clean(resp)}

    def _get_supersim_esim_profile(self, params: dict, credentials: dict) -> dict:
        e_sim_profile_sid = _sid(params, "e_sim_profile_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/ESimProfiles/{e_sim_profile_sid}",
            base=SUPERSIM_V1_BASE,
        )
        return {"supersim_esim_profile": _clean(resp)}

    def _list_supersim_fleets(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params, _fields(params, {"network_access_profile": "NetworkAccessProfile"})
        )
        resp = self._request(
            credentials, "GET", "/Fleets", base=SUPERSIM_V1_BASE, query=query
        )
        return _page_result(resp, "fleets", "supersim_fleets")

    def _create_supersim_fleet(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "network_access_profile": "NetworkAccessProfile",
                "unique_name": "UniqueName",
                "data_enabled": "DataEnabled",
                "data_limit": "DataLimit",
                "ip_commands_url": "IpCommandsUrl",
                "ip_commands_method": "IpCommandsMethod",
                "sms_commands_enabled": "SmsCommandsEnabled",
                "sms_commands_url": "SmsCommandsUrl",
                "sms_commands_method": "SmsCommandsMethod",
            },
        )
        resp = self._request(
            credentials, "POST", "/Fleets", base=SUPERSIM_V1_BASE, form=form
        )
        return {"supersim_fleet": _clean(resp)}

    def _get_supersim_fleet(self, params: dict, credentials: dict) -> dict:
        fleet_sid = _sid(params, "fleet_sid")
        resp = self._request(
            credentials, "GET", f"/Fleets/{fleet_sid}", base=SUPERSIM_V1_BASE
        )
        return {"supersim_fleet": _clean(resp)}

    def _update_supersim_fleet(self, params: dict, credentials: dict) -> dict:
        fleet_sid = _sid(params, "fleet_sid")
        form = _fields(
            params,
            {
                "unique_name": "UniqueName",
                "network_access_profile": "NetworkAccessProfile",
                "ip_commands_url": "IpCommandsUrl",
                "ip_commands_method": "IpCommandsMethod",
                "sms_commands_url": "SmsCommandsUrl",
                "sms_commands_method": "SmsCommandsMethod",
                "data_limit": "DataLimit",
            },
        )
        _require_any(form, "update_supersim_fleet")
        resp = self._request(
            credentials,
            "POST",
            f"/Fleets/{fleet_sid}",
            base=SUPERSIM_V1_BASE,
            form=form,
        )
        return {"supersim_fleet": _clean(resp)}

    def _list_supersim_ip_commands(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "sim": "Sim",
                    "sim_iccid": "SimIccid",
                    "status": "Status",
                    "direction": "Direction",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/IpCommands", base=SUPERSIM_V1_BASE, query=query
        )
        return _page_result(resp, "ip_commands", "supersim_ip_commands")

    def _create_supersim_ip_command(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "sim": "Sim",
                "payload": "Payload",
                "device_port": "DevicePort",
                "payload_type": "PayloadType",
                "callback_url": "CallbackUrl",
                "callback_method": "CallbackMethod",
            },
        )
        resp = self._request(
            credentials, "POST", "/IpCommands", base=SUPERSIM_V1_BASE, form=form
        )
        return {"supersim_ip_command": _clean(resp)}

    def _get_supersim_ip_command(self, params: dict, credentials: dict) -> dict:
        ip_command_sid = _sid(params, "ip_command_sid")
        resp = self._request(
            credentials, "GET", f"/IpCommands/{ip_command_sid}", base=SUPERSIM_V1_BASE
        )
        return {"supersim_ip_command": _clean(resp)}

    def _get_supersim_network(self, params: dict, credentials: dict) -> dict:
        network_sid = _sid(params, "network_sid")
        resp = self._request(
            credentials, "GET", f"/Networks/{network_sid}", base=SUPERSIM_V1_BASE
        )
        return {"supersim_network": _clean(resp)}

    def _list_supersim_networks(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(params, {"iso_country": "IsoCountry", "mcc": "Mcc", "mnc": "Mnc"}),
        )
        resp = self._request(
            credentials, "GET", "/Networks", base=SUPERSIM_V1_BASE, query=query
        )
        return _page_result(resp, "networks", "supersim_networks")

    def _list_supersim_network_access_profiles(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/NetworkAccessProfiles",
            base=SUPERSIM_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "network_access_profiles", "supersim_network_access_profiles"
        )

    def _create_supersim_network_access_profile(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(params, {"unique_name": "UniqueName", "networks": "Networks"})
        resp = self._request(
            credentials,
            "POST",
            "/NetworkAccessProfiles",
            base=SUPERSIM_V1_BASE,
            form=form,
        )
        return {"supersim_network_access_profile": _clean(resp)}

    def _get_supersim_network_access_profile(
        self, params: dict, credentials: dict
    ) -> dict:
        network_access_profile_sid = _sid(params, "network_access_profile_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/NetworkAccessProfiles/{network_access_profile_sid}",
            base=SUPERSIM_V1_BASE,
        )
        return {"supersim_network_access_profile": _clean(resp)}

    def _update_supersim_network_access_profile(
        self, params: dict, credentials: dict
    ) -> dict:
        network_access_profile_sid = _sid(params, "network_access_profile_sid")
        form = _fields(params, {"unique_name": "UniqueName"})
        _require_any(form, "update_supersim_network_access_profile")
        resp = self._request(
            credentials,
            "POST",
            f"/NetworkAccessProfiles/{network_access_profile_sid}",
            base=SUPERSIM_V1_BASE,
            form=form,
        )
        return {"supersim_network_access_profile": _clean(resp)}

    def _list_supersim_network_access_profile_networks(
        self, params: dict, credentials: dict
    ) -> dict:
        network_access_profile_sid = _sid(params, "network_access_profile_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/NetworkAccessProfiles/{network_access_profile_sid}/Networks",
            base=SUPERSIM_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "networks", "supersim_network_access_profile_networks"
        )

    def _create_supersim_network_access_profile_network(
        self, params: dict, credentials: dict
    ) -> dict:
        network_access_profile_sid = _sid(params, "network_access_profile_sid")
        form = _fields(params, {"network": "Network"})
        resp = self._request(
            credentials,
            "POST",
            f"/NetworkAccessProfiles/{network_access_profile_sid}/Networks",
            base=SUPERSIM_V1_BASE,
            form=form,
        )
        return {"supersim_network_access_profile_network": _clean(resp)}

    def _get_supersim_network_access_profile_network(
        self, params: dict, credentials: dict
    ) -> dict:
        network_access_profile_sid = _sid(params, "network_access_profile_sid")
        network_sid = _sid(params, "network_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/NetworkAccessProfiles/{network_access_profile_sid}/Networks/{network_sid}",
            base=SUPERSIM_V1_BASE,
        )
        return {"supersim_network_access_profile_network": _clean(resp)}

    def _delete_supersim_network_access_profile_network(
        self, params: dict, credentials: dict
    ) -> dict:
        network_access_profile_sid = _sid(params, "network_access_profile_sid")
        network_sid = _sid(params, "network_sid")
        self._request(
            credentials,
            "DELETE",
            f"/NetworkAccessProfiles/{network_access_profile_sid}/Networks/{network_sid}",
            base=SUPERSIM_V1_BASE,
        )
        return {"deleted": True}

    def _list_supersim_settings_updates(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, _fields(params, {"sim": "Sim", "status": "Status"}))
        resp = self._request(
            credentials, "GET", "/SettingsUpdates", base=SUPERSIM_V1_BASE, query=query
        )
        return _page_result(resp, "settings_updates", "supersim_settings_updates")

    def _list_supersim_sims(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(params, {"status": "Status", "fleet": "Fleet", "iccid": "Iccid"}),
        )
        resp = self._request(
            credentials, "GET", "/Sims", base=SUPERSIM_V1_BASE, query=query
        )
        return _page_result(resp, "sims", "supersim_sims")

    def _create_supersim_sim(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params, {"iccid": "Iccid", "registration_code": "RegistrationCode"}
        )
        resp = self._request(
            credentials, "POST", "/Sims", base=SUPERSIM_V1_BASE, form=form
        )
        return {"supersim_sim": _clean(resp)}

    def _get_supersim_sim(self, params: dict, credentials: dict) -> dict:
        sim_sid = _sid(params, "sim_sid")
        resp = self._request(
            credentials, "GET", f"/Sims/{sim_sid}", base=SUPERSIM_V1_BASE
        )
        return {"supersim_sim": _clean(resp)}

    def _update_supersim_sim(self, params: dict, credentials: dict) -> dict:
        sim_sid = _sid(params, "sim_sid")
        form = _fields(
            params,
            {
                "unique_name": "UniqueName",
                "status": "Status",
                "fleet": "Fleet",
                "callback_url": "CallbackUrl",
                "callback_method": "CallbackMethod",
                "account_sid": "AccountSid",
            },
        )
        _require_any(form, "update_supersim_sim")
        resp = self._request(
            credentials, "POST", f"/Sims/{sim_sid}", base=SUPERSIM_V1_BASE, form=form
        )
        return {"supersim_sim": _clean(resp)}

    def _list_supersim_sim_ip_addresses(self, params: dict, credentials: dict) -> dict:
        sim_sid = _sid(params, "sim_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Sims/{sim_sid}/IpAddresses",
            base=SUPERSIM_V1_BASE,
            query=query,
        )
        return _page_result(resp, "ip_addresses", "supersim_sim_ip_addresses")

    def _list_supersim_sms_commands(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params, {"sim": "Sim", "status": "Status", "direction": "Direction"}
            ),
        )
        resp = self._request(
            credentials, "GET", "/SmsCommands", base=SUPERSIM_V1_BASE, query=query
        )
        return _page_result(resp, "sms_commands", "supersim_sms_commands")

    def _create_supersim_sms_command(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "sim": "Sim",
                "payload": "Payload",
                "callback_method": "CallbackMethod",
                "callback_url": "CallbackUrl",
            },
        )
        resp = self._request(
            credentials, "POST", "/SmsCommands", base=SUPERSIM_V1_BASE, form=form
        )
        return {"supersim_sms_command": _clean(resp)}

    def _get_supersim_sms_command(self, params: dict, credentials: dict) -> dict:
        sms_command_sid = _sid(params, "sms_command_sid")
        resp = self._request(
            credentials, "GET", f"/SmsCommands/{sms_command_sid}", base=SUPERSIM_V1_BASE
        )
        return {"supersim_sms_command": _clean(resp)}

    def _list_supersim_usage_records(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "sim": "Sim",
                    "fleet": "Fleet",
                    "network": "Network",
                    "iso_country": "IsoCountry",
                    "group": "Group",
                    "granularity": "Granularity",
                    "start_time": "StartTime",
                    "end_time": "EndTime",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/UsageRecords", base=SUPERSIM_V1_BASE, query=query
        )
        return _page_result(resp, "usage_records", "supersim_usage_records")

    def _get_sync_document(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        document_sid = _sid(params, "document_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Documents/{document_sid}",
            base=SYNC_V1_BASE,
        )
        return {"sync_document": _clean(resp)}

    def _update_sync_document(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        document_sid = _sid(params, "document_sid")
        form = _fields(params, {"data": "Data", "ttl": "Ttl"})
        _require_any(form, "update_sync_document")
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Documents/{document_sid}",
            base=SYNC_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"sync_document": _clean(resp)}

    def _delete_sync_document(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        document_sid = _sid(params, "document_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Documents/{document_sid}",
            base=SYNC_V1_BASE,
        )
        return {"deleted": True}

    def _list_sync_documents(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {}, 100)
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Documents",
            base=SYNC_V1_BASE,
            query=query,
        )
        return _page_result(resp, "documents", "sync_documents")

    def _create_sync_document(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params, {"unique_name": "UniqueName", "data": "Data", "ttl": "Ttl"}
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Documents",
            base=SYNC_V1_BASE,
            form=form,
        )
        return {"sync_document": _clean(resp)}

    def _get_sync_document_permission(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        document_sid = _sid(params, "document_sid")
        identity = _segment(params, "identity")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Documents/{document_sid}/Permissions/{identity}",
            base=SYNC_V1_BASE,
        )
        return {"sync_document_permission": _clean(resp)}

    def _update_sync_document_permission(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        document_sid = _sid(params, "document_sid")
        identity = _segment(params, "identity")
        form = _fields(params, {"read": "Read", "write": "Write", "manage": "Manage"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Documents/{document_sid}/Permissions/{identity}",
            base=SYNC_V1_BASE,
            form=form,
        )
        return {"sync_document_permission": _clean(resp)}

    def _delete_sync_document_permission(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        document_sid = _sid(params, "document_sid")
        identity = _segment(params, "identity")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Documents/{document_sid}/Permissions/{identity}",
            base=SYNC_V1_BASE,
        )
        return {"deleted": True}

    def _list_sync_document_permissions(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        document_sid = _sid(params, "document_sid")
        query = _page_query(params, {}, 100)
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Documents/{document_sid}/Permissions",
            base=SYNC_V1_BASE,
            query=query,
        )
        return _page_result(resp, "permissions", "sync_document_permissions")

    def _get_sync_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        resp = self._request(
            credentials, "GET", f"/Services/{service_sid}", base=SYNC_V1_BASE
        )
        return {"sync_service": _clean(resp)}

    def _update_sync_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {
                "webhook_url": "WebhookUrl",
                "friendly_name": "FriendlyName",
                "reachability_webhooks_enabled": "ReachabilityWebhooksEnabled",
                "acl_enabled": "AclEnabled",
                "reachability_debouncing_enabled": "ReachabilityDebouncingEnabled",
                "reachability_debouncing_window": "ReachabilityDebouncingWindow",
                "webhooks_from_rest_enabled": "WebhooksFromRestEnabled",
            },
        )
        _require_any(form, "update_sync_service")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}",
            base=SYNC_V1_BASE,
            form=form,
        )
        return {"sync_service": _clean(resp)}

    def _delete_sync_service(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        self._request(
            credentials, "DELETE", f"/Services/{service_sid}", base=SYNC_V1_BASE
        )
        return {"deleted": True}

    def _list_sync_services(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {}, 100)
        resp = self._request(
            credentials, "GET", "/Services", base=SYNC_V1_BASE, query=query
        )
        return _page_result(resp, "services", "sync_services")

    def _create_sync_service(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "webhook_url": "WebhookUrl",
                "reachability_webhooks_enabled": "ReachabilityWebhooksEnabled",
                "acl_enabled": "AclEnabled",
                "reachability_debouncing_enabled": "ReachabilityDebouncingEnabled",
                "reachability_debouncing_window": "ReachabilityDebouncingWindow",
                "webhooks_from_rest_enabled": "WebhooksFromRestEnabled",
            },
        )
        resp = self._request(
            credentials, "POST", "/Services", base=SYNC_V1_BASE, form=form
        )
        return {"sync_service": _clean(resp)}

    def _create_sync_stream_message(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        stream_sid = _sid(params, "stream_sid")
        form = _fields(params, {"data": "Data"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Streams/{stream_sid}/Messages",
            base=SYNC_V1_BASE,
            form=form,
        )
        return {"sync_stream_message": _clean(resp)}

    def _get_sync_list(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        list_sid = _sid(params, "list_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Lists/{list_sid}",
            base=SYNC_V1_BASE,
        )
        return {"sync_list": _clean(resp)}

    def _update_sync_list(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        list_sid = _sid(params, "list_sid")
        form = _fields(params, {"ttl": "Ttl", "collection_ttl": "CollectionTtl"})
        _require_any(form, "update_sync_list")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Lists/{list_sid}",
            base=SYNC_V1_BASE,
            form=form,
        )
        return {"sync_list": _clean(resp)}

    def _delete_sync_list(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        list_sid = _sid(params, "list_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Lists/{list_sid}",
            base=SYNC_V1_BASE,
        )
        return {"deleted": True}

    def _list_sync_lists(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {}, 100)
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Lists",
            base=SYNC_V1_BASE,
            query=query,
        )
        return _page_result(resp, "lists", "sync_lists")

    def _create_sync_list(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {
                "unique_name": "UniqueName",
                "ttl": "Ttl",
                "collection_ttl": "CollectionTtl",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Lists",
            base=SYNC_V1_BASE,
            form=form,
        )
        return {"sync_list": _clean(resp)}

    def _get_sync_list_item(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        list_sid = _sid(params, "list_sid")
        index = _segment(params, "index")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Lists/{list_sid}/Items/{index}",
            base=SYNC_V1_BASE,
        )
        return {"sync_list_item": _clean(resp)}

    def _update_sync_list_item(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        list_sid = _sid(params, "list_sid")
        index = _segment(params, "index")
        form = _fields(
            params,
            {
                "data": "Data",
                "ttl": "Ttl",
                "item_ttl": "ItemTtl",
                "collection_ttl": "CollectionTtl",
            },
        )
        _require_any(form, "update_sync_list_item")
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Lists/{list_sid}/Items/{index}",
            base=SYNC_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"sync_list_item": _clean(resp)}

    def _delete_sync_list_item(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        list_sid = _sid(params, "list_sid")
        index = _segment(params, "index")
        headers = _fields(params, {"if_match": "If-Match"})
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Lists/{list_sid}/Items/{index}",
            base=SYNC_V1_BASE,
            headers=headers,
        )
        return {"deleted": True}

    def _list_sync_list_items(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        list_sid = _sid(params, "list_sid")
        query = _page_query(
            params,
            _fields(params, {"order": "Order", "from": "From", "bounds": "Bounds"}),
            100,
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Lists/{list_sid}/Items",
            base=SYNC_V1_BASE,
            query=query,
        )
        return _page_result(resp, "items", "sync_list_items")

    def _create_sync_list_item(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        list_sid = _sid(params, "list_sid")
        form = _fields(
            params,
            {
                "data": "Data",
                "ttl": "Ttl",
                "item_ttl": "ItemTtl",
                "collection_ttl": "CollectionTtl",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Lists/{list_sid}/Items",
            base=SYNC_V1_BASE,
            form=form,
        )
        return {"sync_list_item": _clean(resp)}

    def _get_sync_list_permission(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        list_sid = _sid(params, "list_sid")
        identity = _segment(params, "identity")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Lists/{list_sid}/Permissions/{identity}",
            base=SYNC_V1_BASE,
        )
        return {"sync_list_permission": _clean(resp)}

    def _update_sync_list_permission(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        list_sid = _sid(params, "list_sid")
        identity = _segment(params, "identity")
        form = _fields(params, {"read": "Read", "write": "Write", "manage": "Manage"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Lists/{list_sid}/Permissions/{identity}",
            base=SYNC_V1_BASE,
            form=form,
        )
        return {"sync_list_permission": _clean(resp)}

    def _delete_sync_list_permission(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        list_sid = _sid(params, "list_sid")
        identity = _segment(params, "identity")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Lists/{list_sid}/Permissions/{identity}",
            base=SYNC_V1_BASE,
        )
        return {"deleted": True}

    def _list_sync_list_permissions(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        list_sid = _sid(params, "list_sid")
        query = _page_query(params, {}, 100)
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Lists/{list_sid}/Permissions",
            base=SYNC_V1_BASE,
            query=query,
        )
        return _page_result(resp, "permissions", "sync_list_permissions")

    def _get_sync_map(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        map_sid = _sid(params, "map_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Maps/{map_sid}",
            base=SYNC_V1_BASE,
        )
        return {"sync_map": _clean(resp)}

    def _update_sync_map(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        map_sid = _sid(params, "map_sid")
        form = _fields(params, {"ttl": "Ttl", "collection_ttl": "CollectionTtl"})
        _require_any(form, "update_sync_map")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Maps/{map_sid}",
            base=SYNC_V1_BASE,
            form=form,
        )
        return {"sync_map": _clean(resp)}

    def _delete_sync_map(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        map_sid = _sid(params, "map_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Maps/{map_sid}",
            base=SYNC_V1_BASE,
        )
        return {"deleted": True}

    def _list_sync_maps(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {}, 100)
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Maps",
            base=SYNC_V1_BASE,
            query=query,
        )
        return _page_result(resp, "maps", "sync_maps")

    def _create_sync_map(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(
            params,
            {
                "unique_name": "UniqueName",
                "ttl": "Ttl",
                "collection_ttl": "CollectionTtl",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Maps",
            base=SYNC_V1_BASE,
            form=form,
        )
        return {"sync_map": _clean(resp)}

    def _get_sync_map_item(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        map_sid = _sid(params, "map_sid")
        key = _segment(params, "key")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Maps/{map_sid}/Items/{key}",
            base=SYNC_V1_BASE,
        )
        return {"sync_map_item": _clean(resp)}

    def _update_sync_map_item(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        map_sid = _sid(params, "map_sid")
        key = _segment(params, "key")
        form = _fields(
            params,
            {
                "data": "Data",
                "ttl": "Ttl",
                "item_ttl": "ItemTtl",
                "collection_ttl": "CollectionTtl",
            },
        )
        _require_any(form, "update_sync_map_item")
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Maps/{map_sid}/Items/{key}",
            base=SYNC_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"sync_map_item": _clean(resp)}

    def _delete_sync_map_item(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        map_sid = _sid(params, "map_sid")
        key = _segment(params, "key")
        headers = _fields(params, {"if_match": "If-Match"})
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Maps/{map_sid}/Items/{key}",
            base=SYNC_V1_BASE,
            headers=headers,
        )
        return {"deleted": True}

    def _list_sync_map_items(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        map_sid = _sid(params, "map_sid")
        query = _page_query(
            params,
            _fields(params, {"order": "Order", "from": "From", "bounds": "Bounds"}),
            100,
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Maps/{map_sid}/Items",
            base=SYNC_V1_BASE,
            query=query,
        )
        return _page_result(resp, "items", "sync_map_items")

    def _create_sync_map_item(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        map_sid = _sid(params, "map_sid")
        form = _fields(
            params,
            {
                "key": "Key",
                "data": "Data",
                "ttl": "Ttl",
                "item_ttl": "ItemTtl",
                "collection_ttl": "CollectionTtl",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Maps/{map_sid}/Items",
            base=SYNC_V1_BASE,
            form=form,
        )
        return {"sync_map_item": _clean(resp)}

    def _get_sync_map_permission(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        map_sid = _sid(params, "map_sid")
        identity = _segment(params, "identity")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Maps/{map_sid}/Permissions/{identity}",
            base=SYNC_V1_BASE,
        )
        return {"sync_map_permission": _clean(resp)}

    def _update_sync_map_permission(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        map_sid = _sid(params, "map_sid")
        identity = _segment(params, "identity")
        form = _fields(params, {"read": "Read", "write": "Write", "manage": "Manage"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Maps/{map_sid}/Permissions/{identity}",
            base=SYNC_V1_BASE,
            form=form,
        )
        return {"sync_map_permission": _clean(resp)}

    def _delete_sync_map_permission(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        map_sid = _sid(params, "map_sid")
        identity = _segment(params, "identity")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Maps/{map_sid}/Permissions/{identity}",
            base=SYNC_V1_BASE,
        )
        return {"deleted": True}

    def _list_sync_map_permissions(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        map_sid = _sid(params, "map_sid")
        query = _page_query(params, {}, 100)
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Maps/{map_sid}/Permissions",
            base=SYNC_V1_BASE,
            query=query,
        )
        return _page_result(resp, "permissions", "sync_map_permissions")

    def _get_sync_stream(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        stream_sid = _sid(params, "stream_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Streams/{stream_sid}",
            base=SYNC_V1_BASE,
        )
        return {"sync_stream": _clean(resp)}

    def _update_sync_stream(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        stream_sid = _sid(params, "stream_sid")
        form = _fields(params, {"ttl": "Ttl"})
        _require_any(form, "update_sync_stream")
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Streams/{stream_sid}",
            base=SYNC_V1_BASE,
            form=form,
        )
        return {"sync_stream": _clean(resp)}

    def _delete_sync_stream(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        stream_sid = _sid(params, "stream_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Services/{service_sid}/Streams/{stream_sid}",
            base=SYNC_V1_BASE,
        )
        return {"deleted": True}

    def _list_sync_streams(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        query = _page_query(params, {}, 100)
        resp = self._request(
            credentials,
            "GET",
            f"/Services/{service_sid}/Streams",
            base=SYNC_V1_BASE,
            query=query,
        )
        return _page_result(resp, "streams", "sync_streams")

    def _create_sync_stream(self, params: dict, credentials: dict) -> dict:
        service_sid = _sid(params, "service_sid")
        form = _fields(params, {"unique_name": "UniqueName", "ttl": "Ttl"})
        resp = self._request(
            credentials,
            "POST",
            f"/Services/{service_sid}/Streams",
            base=SYNC_V1_BASE,
            form=form,
        )
        return {"sync_stream": _clean(resp)}

    def _get_taskrouter_activity(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        activity_sid = _sid(params, "activity_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Activities/{activity_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"taskrouter_activity": _clean(resp)}

    def _update_taskrouter_activity(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        activity_sid = _sid(params, "activity_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        _require_any(form, "update_taskrouter_activity")
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/Activities/{activity_sid}",
            base=TASKROUTER_V1_BASE,
            form=form,
        )
        return {"taskrouter_activity": _clean(resp)}

    def _delete_taskrouter_activity(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        activity_sid = _sid(params, "activity_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Workspaces/{workspace_sid}/Activities/{activity_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"deleted": True}

    def _list_taskrouter_activities(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        query = _page_query(
            params,
            _fields(
                params, {"friendly_name": "FriendlyName", "available": "Available"}
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Activities",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return _page_result(resp, "activities", "taskrouter_activities")

    def _create_taskrouter_activity(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        form = _fields(
            params, {"friendly_name": "FriendlyName", "available": "Available"}
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/Activities",
            base=TASKROUTER_V1_BASE,
            form=form,
        )
        return {"taskrouter_activity": _clean(resp)}

    def _get_taskrouter_event(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        event_sid = _sid(params, "event_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Events/{event_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"taskrouter_event": _clean(resp)}

    def _list_taskrouter_events(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "end_date": "EndDate",
                    "event_type": "EventType",
                    "minutes": "Minutes",
                    "reservation_sid": "ReservationSid",
                    "start_date": "StartDate",
                    "task_queue_sid": "TaskQueueSid",
                    "task_sid": "TaskSid",
                    "worker_sid": "WorkerSid",
                    "workflow_sid": "WorkflowSid",
                    "task_channel": "TaskChannel",
                    "sid": "Sid",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Events",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return _page_result(resp, "events", "taskrouter_events")

    def _get_taskrouter_task(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_sid = _sid(params, "task_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Tasks/{task_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"taskrouter_task": _clean(resp)}

    def _update_taskrouter_task(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_sid = _sid(params, "task_sid")
        form = _fields(
            params,
            {
                "attributes": "Attributes",
                "assignment_status": "AssignmentStatus",
                "reason": "Reason",
                "priority": "Priority",
                "task_channel": "TaskChannel",
                "virtual_start_time": "VirtualStartTime",
            },
        )
        _require_any(form, "update_taskrouter_task")
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/Tasks/{task_sid}",
            base=TASKROUTER_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"taskrouter_task": _clean(resp)}

    def _delete_taskrouter_task(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_sid = _sid(params, "task_sid")
        headers = _fields(params, {"if_match": "If-Match"})
        self._request(
            credentials,
            "DELETE",
            f"/Workspaces/{workspace_sid}/Tasks/{task_sid}",
            base=TASKROUTER_V1_BASE,
            headers=headers,
        )
        return {"deleted": True}

    def _list_taskrouter_tasks(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "priority": "Priority",
                    "assignment_status": "AssignmentStatus",
                    "workflow_sid": "WorkflowSid",
                    "workflow_name": "WorkflowName",
                    "task_queue_sid": "TaskQueueSid",
                    "task_queue_name": "TaskQueueName",
                    "evaluate_task_attributes": "EvaluateTaskAttributes",
                    "routing_target": "RoutingTarget",
                    "ordering": "Ordering",
                    "has_addons": "HasAddons",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Tasks",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return _page_result(resp, "tasks", "taskrouter_tasks")

    def _create_taskrouter_task(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        form = _fields(
            params,
            {
                "timeout": "Timeout",
                "priority": "Priority",
                "task_channel": "TaskChannel",
                "workflow_sid": "WorkflowSid",
                "attributes": "Attributes",
                "virtual_start_time": "VirtualStartTime",
                "routing_target": "RoutingTarget",
                "ignore_capacity": "IgnoreCapacity",
                "task_queue_sid": "TaskQueueSid",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/Tasks",
            base=TASKROUTER_V1_BASE,
            form=form,
        )
        return {"taskrouter_task": _clean(resp)}

    def _get_taskrouter_task_channel(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_channel_sid = _sid(params, "task_channel_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/TaskChannels/{task_channel_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"taskrouter_task_channel": _clean(resp)}

    def _update_taskrouter_task_channel(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_channel_sid = _sid(params, "task_channel_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "channel_optimized_routing": "ChannelOptimizedRouting",
            },
        )
        _require_any(form, "update_taskrouter_task_channel")
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/TaskChannels/{task_channel_sid}",
            base=TASKROUTER_V1_BASE,
            form=form,
        )
        return {"taskrouter_task_channel": _clean(resp)}

    def _delete_taskrouter_task_channel(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_channel_sid = _sid(params, "task_channel_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Workspaces/{workspace_sid}/TaskChannels/{task_channel_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"deleted": True}

    def _list_taskrouter_task_channels(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/TaskChannels",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return _page_result(resp, "channels", "taskrouter_task_channels")

    def _create_taskrouter_task_channel(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "unique_name": "UniqueName",
                "channel_optimized_routing": "ChannelOptimizedRouting",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/TaskChannels",
            base=TASKROUTER_V1_BASE,
            form=form,
        )
        return {"taskrouter_task_channel": _clean(resp)}

    def _get_taskrouter_task_queue(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_queue_sid = _sid(params, "task_queue_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/TaskQueues/{task_queue_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"taskrouter_task_queue": _clean(resp)}

    def _update_taskrouter_task_queue(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_queue_sid = _sid(params, "task_queue_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "target_workers": "TargetWorkers",
                "reservation_activity_sid": "ReservationActivitySid",
                "assignment_activity_sid": "AssignmentActivitySid",
                "max_reserved_workers": "MaxReservedWorkers",
                "task_order": "TaskOrder",
            },
        )
        _require_any(form, "update_taskrouter_task_queue")
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/TaskQueues/{task_queue_sid}",
            base=TASKROUTER_V1_BASE,
            form=form,
        )
        return {"taskrouter_task_queue": _clean(resp)}

    def _delete_taskrouter_task_queue(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_queue_sid = _sid(params, "task_queue_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Workspaces/{workspace_sid}/TaskQueues/{task_queue_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"deleted": True}

    def _list_taskrouter_task_queues(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "friendly_name": "FriendlyName",
                    "evaluate_worker_attributes": "EvaluateWorkerAttributes",
                    "worker_sid": "WorkerSid",
                    "ordering": "Ordering",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/TaskQueues",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return _page_result(resp, "task_queues", "taskrouter_task_queues")

    def _create_taskrouter_task_queue(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "target_workers": "TargetWorkers",
                "max_reserved_workers": "MaxReservedWorkers",
                "task_order": "TaskOrder",
                "reservation_activity_sid": "ReservationActivitySid",
                "assignment_activity_sid": "AssignmentActivitySid",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/TaskQueues",
            base=TASKROUTER_V1_BASE,
            form=form,
        )
        return {"taskrouter_task_queue": _clean(resp)}

    def _create_taskrouter_task_queue_bulk_real_time_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        body = _json_object(params, "body")
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/TaskQueues/RealTimeStatistics",
            base=TASKROUTER_V1_BASE,
            body=body,
        )
        return {"taskrouter_task_queue_bulk_real_time_statistics": _clean(resp)}

    def _get_taskrouter_task_queue_cumulative_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_queue_sid = _sid(params, "task_queue_sid")
        query = _fields(
            params,
            {
                "end_date": "EndDate",
                "minutes": "Minutes",
                "start_date": "StartDate",
                "task_channel": "TaskChannel",
                "split_by_wait_time": "SplitByWaitTime",
            },
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/TaskQueues/{task_queue_sid}/CumulativeStatistics",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return {"taskrouter_task_queue_cumulative_statistics": _clean(resp)}

    def _get_taskrouter_task_queue_real_time_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_queue_sid = _sid(params, "task_queue_sid")
        query = _fields(params, {"task_channel": "TaskChannel"})
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/TaskQueues/{task_queue_sid}/RealTimeStatistics",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return {"taskrouter_task_queue_real_time_statistics": _clean(resp)}

    def _get_taskrouter_task_queue_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_queue_sid = _sid(params, "task_queue_sid")
        query = _fields(
            params,
            {
                "end_date": "EndDate",
                "minutes": "Minutes",
                "start_date": "StartDate",
                "task_channel": "TaskChannel",
                "split_by_wait_time": "SplitByWaitTime",
            },
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/TaskQueues/{task_queue_sid}/Statistics",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return {"taskrouter_task_queue_statistics": _clean(resp)}

    def _list_taskrouter_task_queues_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "end_date": "EndDate",
                    "friendly_name": "FriendlyName",
                    "minutes": "Minutes",
                    "start_date": "StartDate",
                    "task_channel": "TaskChannel",
                    "split_by_wait_time": "SplitByWaitTime",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/TaskQueues/Statistics",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "task_queues_statistics", "taskrouter_task_queues_statistics"
        )

    def _list_taskrouter_task_reservations(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_sid = _sid(params, "task_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {"reservation_status": "ReservationStatus", "worker_sid": "WorkerSid"},
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Tasks/{task_sid}/Reservations",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return _page_result(resp, "reservations", "taskrouter_task_reservations")

    def _get_taskrouter_task_reservation(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_sid = _sid(params, "task_sid")
        reservation_sid = _sid(params, "reservation_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Tasks/{task_sid}/Reservations/{reservation_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"taskrouter_task_reservation": _clean(resp)}

    def _update_taskrouter_task_reservation(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        task_sid = _sid(params, "task_sid")
        reservation_sid = _sid(params, "reservation_sid")
        form = _fields(
            params,
            {
                "reservation_status": "ReservationStatus",
                "worker_activity_sid": "WorkerActivitySid",
                "instruction": "Instruction",
                "dequeue_post_work_activity_sid": "DequeuePostWorkActivitySid",
                "dequeue_from": "DequeueFrom",
                "dequeue_record": "DequeueRecord",
                "dequeue_timeout": "DequeueTimeout",
                "dequeue_to": "DequeueTo",
                "dequeue_status_callback_url": "DequeueStatusCallbackUrl",
                "call_from": "CallFrom",
                "call_record": "CallRecord",
                "call_timeout": "CallTimeout",
                "call_to": "CallTo",
                "call_url": "CallUrl",
                "call_status_callback_url": "CallStatusCallbackUrl",
                "call_accept": "CallAccept",
                "redirect_call_sid": "RedirectCallSid",
                "redirect_accept": "RedirectAccept",
                "redirect_url": "RedirectUrl",
                "to": "To",
                "from": "From",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
                "status_callback_event": "StatusCallbackEvent",
                "timeout": "Timeout",
                "record": "Record",
                "muted": "Muted",
                "beep": "Beep",
                "start_conference_on_enter": "StartConferenceOnEnter",
                "end_conference_on_exit": "EndConferenceOnExit",
                "wait_url": "WaitUrl",
                "wait_method": "WaitMethod",
                "early_media": "EarlyMedia",
                "max_participants": "MaxParticipants",
                "conference_status_callback": "ConferenceStatusCallback",
                "conference_status_callback_method": "ConferenceStatusCallbackMethod",
                "conference_status_callback_event": "ConferenceStatusCallbackEvent",
                "conference_record": "ConferenceRecord",
                "conference_trim": "ConferenceTrim",
                "recording_channels": "RecordingChannels",
                "recording_status_callback": "RecordingStatusCallback",
                "recording_status_callback_method": "RecordingStatusCallbackMethod",
                "conference_recording_status_callback": "ConferenceRecordingStatusCallback",
                "conference_recording_status_callback_method": "ConferenceRecordingStatusCallbackMethod",
                "region": "Region",
                "sip_auth_username": "SipAuthUsername",
                "sip_auth_password": "SipAuthPassword",
                "dequeue_status_callback_event": "DequeueStatusCallbackEvent",
                "post_work_activity_sid": "PostWorkActivitySid",
                "supervisor_mode": "SupervisorMode",
                "supervisor": "Supervisor",
                "end_conference_on_customer_exit": "EndConferenceOnCustomerExit",
                "beep_on_customer_entrance": "BeepOnCustomerEntrance",
                "jitter_buffer_size": "JitterBufferSize",
            },
        )
        _require_any(form, "update_taskrouter_task_reservation")
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/Tasks/{task_sid}/Reservations/{reservation_sid}",
            base=TASKROUTER_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"taskrouter_task_reservation": _clean(resp)}

    def _list_taskrouter_workers(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "activity_name": "ActivityName",
                    "activity_sid": "ActivitySid",
                    "available": "Available",
                    "friendly_name": "FriendlyName",
                    "target_workers_expression": "TargetWorkersExpression",
                    "task_queue_name": "TaskQueueName",
                    "task_queue_sid": "TaskQueueSid",
                    "ordering": "Ordering",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workers",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return _page_result(resp, "workers", "taskrouter_workers")

    def _create_taskrouter_worker(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "activity_sid": "ActivitySid",
                "attributes": "Attributes",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/Workers",
            base=TASKROUTER_V1_BASE,
            form=form,
        )
        return {"taskrouter_worker": _clean(resp)}

    def _get_taskrouter_worker(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        worker_sid = _sid(params, "worker_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workers/{worker_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"taskrouter_worker": _clean(resp)}

    def _update_taskrouter_worker(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        worker_sid = _sid(params, "worker_sid")
        form = _fields(
            params,
            {
                "activity_sid": "ActivitySid",
                "attributes": "Attributes",
                "friendly_name": "FriendlyName",
                "reject_pending_reservations": "RejectPendingReservations",
            },
        )
        _require_any(form, "update_taskrouter_worker")
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/Workers/{worker_sid}",
            base=TASKROUTER_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"taskrouter_worker": _clean(resp)}

    def _delete_taskrouter_worker(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        worker_sid = _sid(params, "worker_sid")
        headers = _fields(params, {"if_match": "If-Match"})
        self._request(
            credentials,
            "DELETE",
            f"/Workspaces/{workspace_sid}/Workers/{worker_sid}",
            base=TASKROUTER_V1_BASE,
            headers=headers,
        )
        return {"deleted": True}

    def _list_taskrouter_worker_channels(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        worker_sid = _sid(params, "worker_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workers/{worker_sid}/Channels",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return _page_result(resp, "channels", "taskrouter_worker_channels")

    def _get_taskrouter_worker_channel(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        worker_sid = _sid(params, "worker_sid")
        channel_sid = _sid(params, "channel_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workers/{worker_sid}/Channels/{channel_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"taskrouter_worker_channel": _clean(resp)}

    def _update_taskrouter_worker_channel(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        worker_sid = _sid(params, "worker_sid")
        channel_sid = _sid(params, "channel_sid")
        form = _fields(params, {"capacity": "Capacity", "available": "Available"})
        _require_any(form, "update_taskrouter_worker_channel")
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/Workers/{worker_sid}/Channels/{channel_sid}",
            base=TASKROUTER_V1_BASE,
            form=form,
        )
        return {"taskrouter_worker_channel": _clean(resp)}

    def _get_taskrouter_worker_instance_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        worker_sid = _sid(params, "worker_sid")
        query = _fields(
            params,
            {
                "minutes": "Minutes",
                "start_date": "StartDate",
                "end_date": "EndDate",
                "task_channel": "TaskChannel",
            },
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workers/{worker_sid}/Statistics",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return {"taskrouter_worker_instance_statistics": _clean(resp)}

    def _list_taskrouter_worker_reservations(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        worker_sid = _sid(params, "worker_sid")
        query = _page_query(
            params, _fields(params, {"reservation_status": "ReservationStatus"})
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workers/{worker_sid}/Reservations",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return _page_result(resp, "reservations", "taskrouter_worker_reservations")

    def _get_taskrouter_worker_reservation(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        worker_sid = _sid(params, "worker_sid")
        reservation_sid = _sid(params, "reservation_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workers/{worker_sid}/Reservations/{reservation_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"taskrouter_worker_reservation": _clean(resp)}

    def _update_taskrouter_worker_reservation(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        worker_sid = _sid(params, "worker_sid")
        reservation_sid = _sid(params, "reservation_sid")
        form = _fields(
            params,
            {
                "reservation_status": "ReservationStatus",
                "worker_activity_sid": "WorkerActivitySid",
                "instruction": "Instruction",
                "dequeue_post_work_activity_sid": "DequeuePostWorkActivitySid",
                "dequeue_from": "DequeueFrom",
                "dequeue_record": "DequeueRecord",
                "dequeue_timeout": "DequeueTimeout",
                "dequeue_to": "DequeueTo",
                "dequeue_status_callback_url": "DequeueStatusCallbackUrl",
                "call_from": "CallFrom",
                "call_record": "CallRecord",
                "call_timeout": "CallTimeout",
                "call_to": "CallTo",
                "call_url": "CallUrl",
                "call_status_callback_url": "CallStatusCallbackUrl",
                "call_accept": "CallAccept",
                "redirect_call_sid": "RedirectCallSid",
                "redirect_accept": "RedirectAccept",
                "redirect_url": "RedirectUrl",
                "to": "To",
                "from": "From",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
                "status_callback_event": "StatusCallbackEvent",
                "timeout": "Timeout",
                "record": "Record",
                "muted": "Muted",
                "beep": "Beep",
                "start_conference_on_enter": "StartConferenceOnEnter",
                "end_conference_on_exit": "EndConferenceOnExit",
                "wait_url": "WaitUrl",
                "wait_method": "WaitMethod",
                "early_media": "EarlyMedia",
                "max_participants": "MaxParticipants",
                "conference_status_callback": "ConferenceStatusCallback",
                "conference_status_callback_method": "ConferenceStatusCallbackMethod",
                "conference_status_callback_event": "ConferenceStatusCallbackEvent",
                "conference_record": "ConferenceRecord",
                "conference_trim": "ConferenceTrim",
                "recording_channels": "RecordingChannels",
                "recording_status_callback": "RecordingStatusCallback",
                "recording_status_callback_method": "RecordingStatusCallbackMethod",
                "conference_recording_status_callback": "ConferenceRecordingStatusCallback",
                "conference_recording_status_callback_method": "ConferenceRecordingStatusCallbackMethod",
                "region": "Region",
                "sip_auth_username": "SipAuthUsername",
                "sip_auth_password": "SipAuthPassword",
                "dequeue_status_callback_event": "DequeueStatusCallbackEvent",
                "post_work_activity_sid": "PostWorkActivitySid",
                "end_conference_on_customer_exit": "EndConferenceOnCustomerExit",
                "beep_on_customer_entrance": "BeepOnCustomerEntrance",
                "jitter_buffer_size": "JitterBufferSize",
            },
        )
        _require_any(form, "update_taskrouter_worker_reservation")
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/Workers/{worker_sid}/Reservations/{reservation_sid}",
            base=TASKROUTER_V1_BASE,
            form=form,
            headers=headers,
        )
        return {"taskrouter_worker_reservation": _clean(resp)}

    def _get_taskrouter_worker_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        query = _fields(
            params,
            {
                "minutes": "Minutes",
                "start_date": "StartDate",
                "end_date": "EndDate",
                "task_queue_sid": "TaskQueueSid",
                "task_queue_name": "TaskQueueName",
                "friendly_name": "FriendlyName",
                "task_channel": "TaskChannel",
            },
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workers/Statistics",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return {"taskrouter_worker_statistics": _clean(resp)}

    def _get_taskrouter_workers_cumulative_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        query = _fields(
            params,
            {
                "end_date": "EndDate",
                "minutes": "Minutes",
                "start_date": "StartDate",
                "task_channel": "TaskChannel",
            },
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workers/CumulativeStatistics",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return {"taskrouter_workers_cumulative_statistics": _clean(resp)}

    def _get_taskrouter_workers_real_time_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        query = _fields(params, {"task_channel": "TaskChannel"})
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workers/RealTimeStatistics",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return {"taskrouter_workers_real_time_statistics": _clean(resp)}

    def _get_taskrouter_workflow(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        workflow_sid = _sid(params, "workflow_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workflows/{workflow_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"taskrouter_workflow": _clean(resp)}

    def _update_taskrouter_workflow(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        workflow_sid = _sid(params, "workflow_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "assignment_callback_url": "AssignmentCallbackUrl",
                "fallback_assignment_callback_url": "FallbackAssignmentCallbackUrl",
                "configuration": "Configuration",
                "task_reservation_timeout": "TaskReservationTimeout",
                "re_evaluate_tasks": "ReEvaluateTasks",
            },
        )
        _require_any(form, "update_taskrouter_workflow")
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/Workflows/{workflow_sid}",
            base=TASKROUTER_V1_BASE,
            form=form,
        )
        return {"taskrouter_workflow": _clean(resp)}

    def _delete_taskrouter_workflow(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        workflow_sid = _sid(params, "workflow_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Workspaces/{workspace_sid}/Workflows/{workflow_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"deleted": True}

    def _list_taskrouter_workflows(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        query = _page_query(params, _fields(params, {"friendly_name": "FriendlyName"}))
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workflows",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return _page_result(resp, "workflows", "taskrouter_workflows")

    def _create_taskrouter_workflow(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "configuration": "Configuration",
                "assignment_callback_url": "AssignmentCallbackUrl",
                "fallback_assignment_callback_url": "FallbackAssignmentCallbackUrl",
                "task_reservation_timeout": "TaskReservationTimeout",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}/Workflows",
            base=TASKROUTER_V1_BASE,
            form=form,
        )
        return {"taskrouter_workflow": _clean(resp)}

    def _get_taskrouter_workflow_cumulative_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        workflow_sid = _sid(params, "workflow_sid")
        query = _fields(
            params,
            {
                "end_date": "EndDate",
                "minutes": "Minutes",
                "start_date": "StartDate",
                "task_channel": "TaskChannel",
                "split_by_wait_time": "SplitByWaitTime",
            },
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workflows/{workflow_sid}/CumulativeStatistics",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return {"taskrouter_workflow_cumulative_statistics": _clean(resp)}

    def _get_taskrouter_workflow_real_time_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        workflow_sid = _sid(params, "workflow_sid")
        query = _fields(params, {"task_channel": "TaskChannel"})
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workflows/{workflow_sid}/RealTimeStatistics",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return {"taskrouter_workflow_real_time_statistics": _clean(resp)}

    def _get_taskrouter_workflow_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        workflow_sid = _sid(params, "workflow_sid")
        query = _fields(
            params,
            {
                "minutes": "Minutes",
                "start_date": "StartDate",
                "end_date": "EndDate",
                "task_channel": "TaskChannel",
                "split_by_wait_time": "SplitByWaitTime",
            },
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Workflows/{workflow_sid}/Statistics",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return {"taskrouter_workflow_statistics": _clean(resp)}

    def _get_taskrouter_workspace(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        resp = self._request(
            credentials, "GET", f"/Workspaces/{workspace_sid}", base=TASKROUTER_V1_BASE
        )
        return {"taskrouter_workspace": _clean(resp)}

    def _update_taskrouter_workspace(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        form = _fields(
            params,
            {
                "default_activity_sid": "DefaultActivitySid",
                "event_callback_url": "EventCallbackUrl",
                "events_filter": "EventsFilter",
                "friendly_name": "FriendlyName",
                "multi_task_enabled": "MultiTaskEnabled",
                "timeout_activity_sid": "TimeoutActivitySid",
                "prioritize_queue_order": "PrioritizeQueueOrder",
            },
        )
        _require_any(form, "update_taskrouter_workspace")
        resp = self._request(
            credentials,
            "POST",
            f"/Workspaces/{workspace_sid}",
            base=TASKROUTER_V1_BASE,
            form=form,
        )
        return {"taskrouter_workspace": _clean(resp)}

    def _delete_taskrouter_workspace(self, params: dict, credentials: dict) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Workspaces/{workspace_sid}",
            base=TASKROUTER_V1_BASE,
        )
        return {"deleted": True}

    def _list_taskrouter_workspaces(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, _fields(params, {"friendly_name": "FriendlyName"}))
        resp = self._request(
            credentials, "GET", "/Workspaces", base=TASKROUTER_V1_BASE, query=query
        )
        return _page_result(resp, "workspaces", "taskrouter_workspaces")

    def _create_taskrouter_workspace(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "event_callback_url": "EventCallbackUrl",
                "events_filter": "EventsFilter",
                "multi_task_enabled": "MultiTaskEnabled",
                "template": "Template",
                "prioritize_queue_order": "PrioritizeQueueOrder",
            },
        )
        resp = self._request(
            credentials, "POST", "/Workspaces", base=TASKROUTER_V1_BASE, form=form
        )
        return {"taskrouter_workspace": _clean(resp)}

    def _get_taskrouter_workspace_cumulative_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        query = _fields(
            params,
            {
                "end_date": "EndDate",
                "minutes": "Minutes",
                "start_date": "StartDate",
                "task_channel": "TaskChannel",
                "split_by_wait_time": "SplitByWaitTime",
            },
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/CumulativeStatistics",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return {"taskrouter_workspace_cumulative_statistics": _clean(resp)}

    def _get_taskrouter_workspace_real_time_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        query = _fields(params, {"task_channel": "TaskChannel"})
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/RealTimeStatistics",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return {"taskrouter_workspace_real_time_statistics": _clean(resp)}

    def _get_taskrouter_workspace_statistics(
        self, params: dict, credentials: dict
    ) -> dict:
        workspace_sid = _sid(params, "workspace_sid")
        query = _fields(
            params,
            {
                "minutes": "Minutes",
                "start_date": "StartDate",
                "end_date": "EndDate",
                "task_channel": "TaskChannel",
                "split_by_wait_time": "SplitByWaitTime",
            },
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Workspaces/{workspace_sid}/Statistics",
            base=TASKROUTER_V1_BASE,
            query=query,
        )
        return {"taskrouter_workspace_statistics": _clean(resp)}

    def _get_trunking_credential_list(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        credential_list_sid = _sid(params, "credential_list_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Trunks/{trunk_sid}/CredentialLists/{credential_list_sid}",
            base=TRUNKING_V1_BASE,
        )
        return {"trunking_credential_list": _clean(resp)}

    def _delete_trunking_credential_list(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        credential_list_sid = _sid(params, "credential_list_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Trunks/{trunk_sid}/CredentialLists/{credential_list_sid}",
            base=TRUNKING_V1_BASE,
        )
        return {"deleted": True}

    def _list_trunking_credential_lists(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Trunks/{trunk_sid}/CredentialLists",
            base=TRUNKING_V1_BASE,
            query=query,
        )
        return _page_result(resp, "credential_lists", "trunking_credential_lists")

    def _create_trunking_credential_list(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        form = _fields(params, {"credential_list_sid": "CredentialListSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/Trunks/{trunk_sid}/CredentialLists",
            base=TRUNKING_V1_BASE,
            form=form,
        )
        return {"trunking_credential_list": _clean(resp)}

    def _get_trunking_ip_access_control_list(
        self, params: dict, credentials: dict
    ) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        ip_access_control_list_sid = _sid(params, "ip_access_control_list_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Trunks/{trunk_sid}/IpAccessControlLists/{ip_access_control_list_sid}",
            base=TRUNKING_V1_BASE,
        )
        return {"trunking_ip_access_control_list": _clean(resp)}

    def _delete_trunking_ip_access_control_list(
        self, params: dict, credentials: dict
    ) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        ip_access_control_list_sid = _sid(params, "ip_access_control_list_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Trunks/{trunk_sid}/IpAccessControlLists/{ip_access_control_list_sid}",
            base=TRUNKING_V1_BASE,
        )
        return {"deleted": True}

    def _list_trunking_ip_access_control_lists(
        self, params: dict, credentials: dict
    ) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Trunks/{trunk_sid}/IpAccessControlLists",
            base=TRUNKING_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "ip_access_control_lists", "trunking_ip_access_control_lists"
        )

    def _create_trunking_ip_access_control_list(
        self, params: dict, credentials: dict
    ) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        form = _fields(params, {"ip_access_control_list_sid": "IpAccessControlListSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/Trunks/{trunk_sid}/IpAccessControlLists",
            base=TRUNKING_V1_BASE,
            form=form,
        )
        return {"trunking_ip_access_control_list": _clean(resp)}

    def _get_trunking_origination_url(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        origination_url_sid = _sid(params, "origination_url_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Trunks/{trunk_sid}/OriginationUrls/{origination_url_sid}",
            base=TRUNKING_V1_BASE,
        )
        return {"trunking_origination_url": _clean(resp)}

    def _update_trunking_origination_url(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        origination_url_sid = _sid(params, "origination_url_sid")
        form = _fields(
            params,
            {
                "weight": "Weight",
                "priority": "Priority",
                "enabled": "Enabled",
                "friendly_name": "FriendlyName",
                "sip_url": "SipUrl",
            },
        )
        _require_any(form, "update_trunking_origination_url")
        resp = self._request(
            credentials,
            "POST",
            f"/Trunks/{trunk_sid}/OriginationUrls/{origination_url_sid}",
            base=TRUNKING_V1_BASE,
            form=form,
        )
        return {"trunking_origination_url": _clean(resp)}

    def _delete_trunking_origination_url(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        origination_url_sid = _sid(params, "origination_url_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Trunks/{trunk_sid}/OriginationUrls/{origination_url_sid}",
            base=TRUNKING_V1_BASE,
        )
        return {"deleted": True}

    def _list_trunking_origination_urls(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Trunks/{trunk_sid}/OriginationUrls",
            base=TRUNKING_V1_BASE,
            query=query,
        )
        return _page_result(resp, "origination_urls", "trunking_origination_urls")

    def _create_trunking_origination_url(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        form = _fields(
            params,
            {
                "weight": "Weight",
                "priority": "Priority",
                "enabled": "Enabled",
                "friendly_name": "FriendlyName",
                "sip_url": "SipUrl",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Trunks/{trunk_sid}/OriginationUrls",
            base=TRUNKING_V1_BASE,
            form=form,
        )
        return {"trunking_origination_url": _clean(resp)}

    def _get_trunking_phone_number(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        phone_number_sid = _sid(params, "phone_number_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Trunks/{trunk_sid}/PhoneNumbers/{phone_number_sid}",
            base=TRUNKING_V1_BASE,
        )
        return {"trunking_phone_number": _clean(resp)}

    def _delete_trunking_phone_number(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        phone_number_sid = _sid(params, "phone_number_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Trunks/{trunk_sid}/PhoneNumbers/{phone_number_sid}",
            base=TRUNKING_V1_BASE,
        )
        return {"deleted": True}

    def _list_trunking_phone_numbers(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Trunks/{trunk_sid}/PhoneNumbers",
            base=TRUNKING_V1_BASE,
            query=query,
        )
        return _page_result(resp, "phone_numbers", "trunking_phone_numbers")

    def _create_trunking_phone_number(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        form = _fields(params, {"phone_number_sid": "PhoneNumberSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/Trunks/{trunk_sid}/PhoneNumbers",
            base=TRUNKING_V1_BASE,
            form=form,
        )
        return {"trunking_phone_number": _clean(resp)}

    def _get_trunking_recording(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        resp = self._request(
            credentials, "GET", f"/Trunks/{trunk_sid}/Recording", base=TRUNKING_V1_BASE
        )
        return {"trunking_recording": _clean(resp)}

    def _update_trunking_recording(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        form = _fields(params, {"mode": "Mode", "trim": "Trim"})
        _require_any(form, "update_trunking_recording")
        resp = self._request(
            credentials,
            "POST",
            f"/Trunks/{trunk_sid}/Recording",
            base=TRUNKING_V1_BASE,
            form=form,
        )
        return {"trunking_recording": _clean(resp)}

    def _get_trunking_trunk(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        resp = self._request(
            credentials, "GET", f"/Trunks/{trunk_sid}", base=TRUNKING_V1_BASE
        )
        return {"trunking_trunk": _clean(resp)}

    def _update_trunking_trunk(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "domain_name": "DomainName",
                "disaster_recovery_url": "DisasterRecoveryUrl",
                "disaster_recovery_method": "DisasterRecoveryMethod",
                "transfer_mode": "TransferMode",
                "secure": "Secure",
                "cnam_lookup_enabled": "CnamLookupEnabled",
                "transfer_caller_id": "TransferCallerId",
            },
        )
        _require_any(form, "update_trunking_trunk")
        resp = self._request(
            credentials,
            "POST",
            f"/Trunks/{trunk_sid}",
            base=TRUNKING_V1_BASE,
            form=form,
        )
        return {"trunking_trunk": _clean(resp)}

    def _delete_trunking_trunk(self, params: dict, credentials: dict) -> dict:
        trunk_sid = _sid(params, "trunk_sid")
        self._request(
            credentials, "DELETE", f"/Trunks/{trunk_sid}", base=TRUNKING_V1_BASE
        )
        return {"deleted": True}

    def _list_trunking_trunks(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/Trunks", base=TRUNKING_V1_BASE, query=query
        )
        return _page_result(resp, "trunks", "trunking_trunks")

    def _create_trunking_trunk(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "domain_name": "DomainName",
                "disaster_recovery_url": "DisasterRecoveryUrl",
                "disaster_recovery_method": "DisasterRecoveryMethod",
                "transfer_mode": "TransferMode",
                "secure": "Secure",
                "cnam_lookup_enabled": "CnamLookupEnabled",
                "transfer_caller_id": "TransferCallerId",
            },
        )
        resp = self._request(
            credentials, "POST", "/Trunks", base=TRUNKING_V1_BASE, form=form
        )
        return {"trunking_trunk": _clean(resp)}

    def _create_trusthub_a2p_brand_registration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params,
            {
                "brand_type": "brandType",
                "theme_set_id": "themeSetId",
                "friendly_name": "friendlyName",
                "notification_email": "notificationEmail",
                "business_name": "businessName",
                "business_registration_authority": "businessRegistrationAuthority",
                "business_registration_number": "businessRegistrationNumber",
                "business_industry": "businessIndustry",
                "business_website": "businessWebsite",
                "business_type": "businessType",
                "business_stock_symbol": "businessStockSymbol",
                "business_stock_exchange": "businessStockExchange",
                "business_tax_exempt_status": "businessTaxExemptStatus",
                "brand_external_vetting_token": "brandExternalVettingToken",
                "business_street_address": "businessStreetAddress",
                "business_street_address2": "businessStreetAddress2",
                "business_city": "businessCity",
                "business_state_province_region": "businessStateProvinceRegion",
                "business_postal_code": "businessPostalCode",
                "business_country": "businessCountry",
                "business_contact_first_name": "businessContactFirstName",
                "business_contact_last_name": "businessContactLastName",
                "business_contact_email": "businessContactEmail",
                "business_contact_phone": "businessContactPhone",
                "authorized_contact_verification_email": "authorizedContactVerificationEmail",
                "authorized_contact_mobile_phone_number_e164": "authorizedContactMobilePhoneNumberE164",
                "is_test": "isTest",
                "skip_automatic_sec_vet": "skipAutomaticSecVet",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/A2PBrandRegistrations",
            base=TRUSTHUB_V1_BASE,
            body=body,
        )
        # sessionToken: short-lived embedded-form session token
        return {
            "trusthub_a2p_brand_registration": _clean(
                scrub.drop(resp, ["sessionToken"])
            )
        }

    def _create_trusthub_a2p_campaign_registration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params,
            {
                "a2p_brand_registration_sid": "a2pBrandRegistrationSid",
                "messaging_service_sid": "messagingServiceSid",
                "theme_set_id": "themeSetId",
                "use_case_categories": "useCaseCategories",
                "use_case_description": "useCaseDescription",
                "use_case_sample_message1": "useCaseSampleMessage1",
                "use_case_sample_message2": "useCaseSampleMessage2",
                "use_case_sample_message3": "useCaseSampleMessage3",
                "use_case_sample_message4": "useCaseSampleMessage4",
                "use_case_sample_message5": "useCaseSampleMessage5",
                "use_case_opt_in_types": "useCaseOptInTypes",
                "use_case_opt_in_description": "useCaseOptInDescription",
                "has_embedded_links": "hasEmbeddedLinks",
                "has_embedded_phone": "hasEmbeddedPhone",
                "embedded_url_sample": "embeddedUrlSample",
                "direct_lending": "directLending",
                "age_gated": "ageGated",
                "privacy_policy_url": "privacyPolicyUrl",
                "terms_and_conditions_url": "termsAndConditionsUrl",
                "opt_in_keywords": "optInKeywords",
                "opt_in_message_sample": "optInMessageSample",
                "opt_out_keywords": "optOutKeywords",
                "opt_out_message_sample": "optOutMessageSample",
                "help_keywords": "helpKeywords",
                "help_message_sample": "helpMessageSample",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/A2PCampaignRegistrations",
            base=TRUSTHUB_V1_BASE,
            body=body,
        )
        # sessionToken: short-lived embedded-form session token
        return {
            "trusthub_a2p_campaign_registration": _clean(
                scrub.drop(resp, ["sessionToken"])
            )
        }

    def _create_trusthub_compliance_inquiry(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "notification_email": "NotificationEmail",
                "theme_set_id": "ThemeSetId",
                "primary_profile_sid": "PrimaryProfileSid",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/ComplianceInquiries/Customers/Initialize",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        # inquiry_session_token: short-lived embedded-form session token
        return {
            "trusthub_compliance_inquiry": _clean(
                scrub.drop(resp, ["inquiry_session_token"])
            )
        }

    def _update_trusthub_compliance_inquiry(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_id = _sid(params, "customer_id")
        form = _fields(
            params,
            {"primary_profile_sid": "PrimaryProfileSid", "theme_set_id": "ThemeSetId"},
        )
        resp = self._request(
            credentials,
            "POST",
            f"/ComplianceInquiries/Customers/{customer_id}/Initialize",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        # inquiry_session_token: short-lived embedded-form session token
        return {
            "trusthub_compliance_inquiry": _clean(
                scrub.drop(resp, ["inquiry_session_token"])
            )
        }

    def _create_trusthub_compliance_registration(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "end_user_type": "EndUserType",
                "phone_number_type": "PhoneNumberType",
                "business_identity_type": "BusinessIdentityType",
                "business_registration_authority": "BusinessRegistrationAuthority",
                "business_legal_name": "BusinessLegalName",
                "notification_email": "NotificationEmail",
                "accepted_notification_receipt": "AcceptedNotificationReceipt",
                "business_registration_number": "BusinessRegistrationNumber",
                "business_website_url": "BusinessWebsiteUrl",
                "friendly_name": "FriendlyName",
                "authorized_representative1_first_name": "AuthorizedRepresentative1FirstName",
                "authorized_representative1_last_name": "AuthorizedRepresentative1LastName",
                "authorized_representative1_phone": "AuthorizedRepresentative1Phone",
                "authorized_representative1_email": "AuthorizedRepresentative1Email",
                "authorized_representative1_date_of_birth": "AuthorizedRepresentative1DateOfBirth",
                "address_street": "AddressStreet",
                "address_street_secondary": "AddressStreetSecondary",
                "address_city": "AddressCity",
                "address_subdivision": "AddressSubdivision",
                "address_postal_code": "AddressPostalCode",
                "address_country_code": "AddressCountryCode",
                "emergency_address_street": "EmergencyAddressStreet",
                "emergency_address_street_secondary": "EmergencyAddressStreetSecondary",
                "emergency_address_city": "EmergencyAddressCity",
                "emergency_address_subdivision": "EmergencyAddressSubdivision",
                "emergency_address_postal_code": "EmergencyAddressPostalCode",
                "emergency_address_country_code": "EmergencyAddressCountryCode",
                "use_address_as_emergency_address": "UseAddressAsEmergencyAddress",
                "file_name": "FileName",
                "file": "File",
                "first_name": "FirstName",
                "last_name": "LastName",
                "date_of_birth": "DateOfBirth",
                "individual_email": "IndividualEmail",
                "individual_phone": "IndividualPhone",
                "is_isv_embed": "IsIsvEmbed",
                "isv_registering_for_self_or_tenant": "IsvRegisteringForSelfOrTenant",
                "status_callback_url": "StatusCallbackUrl",
                "theme_set_id": "ThemeSetId",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/ComplianceInquiries/Registration/RegulatoryCompliance/GB/Initialize",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        # inquiry_session_token: short-lived embedded-form session token
        return {
            "trusthub_compliance_registration": _clean(
                scrub.drop(resp, ["inquiry_session_token"])
            )
        }

    def _update_trusthub_compliance_registration(
        self, params: dict, credentials: dict
    ) -> dict:
        registration_id = _sid(params, "registration_id")
        form = _fields(
            params, {"is_isv_embed": "IsIsvEmbed", "theme_set_id": "ThemeSetId"}
        )
        _require_any(form, "update_trusthub_compliance_registration")
        resp = self._request(
            credentials,
            "POST",
            f"/ComplianceInquiries/Registration/{registration_id}/RegulatoryCompliance/GB/Initialize",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        # inquiry_session_token: short-lived embedded-form session token
        return {
            "trusthub_compliance_registration": _clean(
                scrub.drop(resp, ["inquiry_session_token"])
            )
        }

    def _create_trusthub_compliance_tollfree_inquiry(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "tollfree_phone_number": "TollfreePhoneNumber",
                "notification_email": "NotificationEmail",
                "customer_profile_sid": "CustomerProfileSid",
                "business_name": "BusinessName",
                "business_website": "BusinessWebsite",
                "use_case_categories": "UseCaseCategories",
                "use_case_summary": "UseCaseSummary",
                "production_message_sample": "ProductionMessageSample",
                "opt_in_image_urls": "OptInImageUrls",
                "opt_in_type": "OptInType",
                "message_volume": "MessageVolume",
                "business_street_address": "BusinessStreetAddress",
                "business_street_address2": "BusinessStreetAddress2",
                "business_city": "BusinessCity",
                "business_state_province_region": "BusinessStateProvinceRegion",
                "business_postal_code": "BusinessPostalCode",
                "business_country": "BusinessCountry",
                "additional_information": "AdditionalInformation",
                "business_contact_first_name": "BusinessContactFirstName",
                "business_contact_last_name": "BusinessContactLastName",
                "business_contact_email": "BusinessContactEmail",
                "business_contact_phone": "BusinessContactPhone",
                "theme_set_id": "ThemeSetId",
                "skip_messaging_use_case": "SkipMessagingUseCase",
                "business_registration_number": "BusinessRegistrationNumber",
                "business_registration_authority": "BusinessRegistrationAuthority",
                "business_registration_country": "BusinessRegistrationCountry",
                "business_type": "BusinessType",
                "doing_business_as": "DoingBusinessAs",
                "opt_in_confirmation_message": "OptInConfirmationMessage",
                "help_message_sample": "HelpMessageSample",
                "privacy_policy_url": "PrivacyPolicyUrl",
                "terms_and_conditions_url": "TermsAndConditionsUrl",
                "age_gated_content": "AgeGatedContent",
                "external_reference_id": "ExternalReferenceId",
                "opt_in_keywords": "OptInKeywords",
                "vetting_id": "VettingId",
                "vetting_provider": "VettingProvider",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/ComplianceInquiries/Tollfree/Initialize",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        # inquiry_session_token: short-lived embedded-form session token
        return {
            "trusthub_compliance_tollfree_inquiry": _clean(
                scrub.drop(resp, ["inquiry_session_token"])
            )
        }

    def _list_trusthub_customer_profiles(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "status": "Status",
                    "friendly_name": "FriendlyName",
                    "policy_sid": "PolicySid",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/CustomerProfiles", base=TRUSTHUB_V1_BASE, query=query
        )
        return _page_result(resp, "results", "trusthub_customer_profiles")

    def _create_trusthub_customer_profile(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "email": "Email",
                "policy_sid": "PolicySid",
                "status_callback": "StatusCallback",
            },
        )
        resp = self._request(
            credentials, "POST", "/CustomerProfiles", base=TRUSTHUB_V1_BASE, form=form
        )
        return {"trusthub_customer_profile": _clean(resp)}

    def _get_trusthub_customer_profile(self, params: dict, credentials: dict) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/CustomerProfiles/{customer_profile_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"trusthub_customer_profile": _clean(resp)}

    def _update_trusthub_customer_profile(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        form = _fields(
            params,
            {
                "status": "Status",
                "status_callback": "StatusCallback",
                "friendly_name": "FriendlyName",
                "email": "Email",
            },
        )
        _require_any(form, "update_trusthub_customer_profile")
        resp = self._request(
            credentials,
            "POST",
            f"/CustomerProfiles/{customer_profile_sid}",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        return {"trusthub_customer_profile": _clean(resp)}

    def _delete_trusthub_customer_profile(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        self._request(
            credentials,
            "DELETE",
            f"/CustomerProfiles/{customer_profile_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"deleted": True}

    def _list_trusthub_customer_profile_channel_endpoint_assignments(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "channel_endpoint_sid": "ChannelEndpointSid",
                    "channel_endpoint_sids": "ChannelEndpointSids",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/CustomerProfiles/{customer_profile_sid}/ChannelEndpointAssignments",
            base=TRUSTHUB_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "results", "trusthub_customer_profile_channel_endpoint_assignments"
        )

    def _create_trusthub_customer_profile_channel_endpoint_assignment(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        form = _fields(
            params,
            {
                "channel_endpoint_type": "ChannelEndpointType",
                "channel_endpoint_sid": "ChannelEndpointSid",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/CustomerProfiles/{customer_profile_sid}/ChannelEndpointAssignments",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        return {"trusthub_customer_profile_channel_endpoint_assignment": _clean(resp)}

    def _get_trusthub_customer_profile_channel_endpoint_assignment(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        channel_endpoint_assignment_sid = _sid(
            params, "channel_endpoint_assignment_sid"
        )
        resp = self._request(
            credentials,
            "GET",
            f"/CustomerProfiles/{customer_profile_sid}/ChannelEndpointAssignments/{channel_endpoint_assignment_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"trusthub_customer_profile_channel_endpoint_assignment": _clean(resp)}

    def _delete_trusthub_customer_profile_channel_endpoint_assignment(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        channel_endpoint_assignment_sid = _sid(
            params, "channel_endpoint_assignment_sid"
        )
        self._request(
            credentials,
            "DELETE",
            f"/CustomerProfiles/{customer_profile_sid}/ChannelEndpointAssignments/{channel_endpoint_assignment_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"deleted": True}

    def _list_trusthub_customer_profile_entity_assignments(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        query = _page_query(params, _fields(params, {"object_type": "ObjectType"}))
        resp = self._request(
            credentials,
            "GET",
            f"/CustomerProfiles/{customer_profile_sid}/EntityAssignments",
            base=TRUSTHUB_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "results", "trusthub_customer_profile_entity_assignments"
        )

    def _create_trusthub_customer_profile_entity_assignment(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        form = _fields(params, {"object_sid": "ObjectSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/CustomerProfiles/{customer_profile_sid}/EntityAssignments",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        return {"trusthub_customer_profile_entity_assignment": _clean(resp)}

    def _get_trusthub_customer_profile_entity_assignment(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        entity_assignment_sid = _sid(params, "entity_assignment_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/CustomerProfiles/{customer_profile_sid}/EntityAssignments/{entity_assignment_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"trusthub_customer_profile_entity_assignment": _clean(resp)}

    def _delete_trusthub_customer_profile_entity_assignment(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        entity_assignment_sid = _sid(params, "entity_assignment_sid")
        self._request(
            credentials,
            "DELETE",
            f"/CustomerProfiles/{customer_profile_sid}/EntityAssignments/{entity_assignment_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"deleted": True}

    def _list_trusthub_customer_profile_evaluations(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/CustomerProfiles/{customer_profile_sid}/Evaluations",
            base=TRUSTHUB_V1_BASE,
            query=query,
        )
        return _page_result(resp, "results", "trusthub_customer_profile_evaluations")

    def _create_trusthub_customer_profile_evaluation(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        form = _fields(params, {"policy_sid": "PolicySid"})
        resp = self._request(
            credentials,
            "POST",
            f"/CustomerProfiles/{customer_profile_sid}/Evaluations",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        return {"trusthub_customer_profile_evaluation": _clean(resp)}

    def _get_trusthub_customer_profile_evaluation(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        evaluation_sid = _sid(params, "evaluation_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/CustomerProfiles/{customer_profile_sid}/Evaluations/{evaluation_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"trusthub_customer_profile_evaluation": _clean(resp)}

    def _get_trusthub_customer_profile_provisional_copy(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/CustomerProfiles/{customer_profile_sid}/ProvisionalCopy",
            base=TRUSTHUB_V1_BASE,
        )
        return {"trusthub_customer_profile_provisional_copy": _clean(resp)}

    def _create_trusthub_customer_profile_provisional_copy(
        self, params: dict, credentials: dict
    ) -> dict:
        customer_profile_sid = _sid(params, "customer_profile_sid")
        resp = self._request(
            credentials,
            "POST",
            f"/CustomerProfiles/{customer_profile_sid}/ProvisionalCopy",
            base=TRUSTHUB_V1_BASE,
            form={},
        )
        return {"trusthub_customer_profile_provisional_copy": _clean(resp)}

    def _list_trusthub_end_users(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/EndUsers", base=TRUSTHUB_V1_BASE, query=query
        )
        return _page_result(resp, "results", "trusthub_end_users")

    def _create_trusthub_end_user(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "type": "Type",
                "attributes": "Attributes",
            },
        )
        resp = self._request(
            credentials, "POST", "/EndUsers", base=TRUSTHUB_V1_BASE, form=form
        )
        return {"trusthub_end_user": _clean(resp)}

    def _get_trusthub_end_user(self, params: dict, credentials: dict) -> dict:
        end_user_sid = _sid(params, "end_user_sid")
        resp = self._request(
            credentials, "GET", f"/EndUsers/{end_user_sid}", base=TRUSTHUB_V1_BASE
        )
        return {"trusthub_end_user": _clean(resp)}

    def _update_trusthub_end_user(self, params: dict, credentials: dict) -> dict:
        end_user_sid = _sid(params, "end_user_sid")
        form = _fields(
            params, {"friendly_name": "FriendlyName", "attributes": "Attributes"}
        )
        _require_any(form, "update_trusthub_end_user")
        resp = self._request(
            credentials,
            "POST",
            f"/EndUsers/{end_user_sid}",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        return {"trusthub_end_user": _clean(resp)}

    def _delete_trusthub_end_user(self, params: dict, credentials: dict) -> dict:
        end_user_sid = _sid(params, "end_user_sid")
        self._request(
            credentials, "DELETE", f"/EndUsers/{end_user_sid}", base=TRUSTHUB_V1_BASE
        )
        return {"deleted": True}

    def _list_trusthub_end_user_types(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/EndUserTypes", base=TRUSTHUB_V1_BASE, query=query
        )
        return _page_result(resp, "end_user_types", "trusthub_end_user_types")

    def _get_trusthub_end_user_type(self, params: dict, credentials: dict) -> dict:
        end_user_type_sid = _sid(params, "end_user_type_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/EndUserTypes/{end_user_type_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"trusthub_end_user_type": _clean(resp)}

    def _list_trusthub_policies(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/Policies", base=TRUSTHUB_V1_BASE, query=query
        )
        return _page_result(resp, "results", "trusthub_policies")

    def _get_trusthub_policy(self, params: dict, credentials: dict) -> dict:
        policy_sid = _sid(params, "policy_sid")
        resp = self._request(
            credentials, "GET", f"/Policies/{policy_sid}", base=TRUSTHUB_V1_BASE
        )
        return {"trusthub_policy": _clean(resp)}

    def _list_trusthub_supporting_documents(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/SupportingDocuments",
            base=TRUSTHUB_V1_BASE,
            query=query,
        )
        return _page_result(resp, "results", "trusthub_supporting_documents")

    def _create_trusthub_supporting_document(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "type": "Type",
                "attributes": "Attributes",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/SupportingDocuments",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        return {"trusthub_supporting_document": _clean(resp)}

    def _get_trusthub_supporting_document(
        self, params: dict, credentials: dict
    ) -> dict:
        supporting_document_sid = _sid(params, "supporting_document_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/SupportingDocuments/{supporting_document_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"trusthub_supporting_document": _clean(resp)}

    def _update_trusthub_supporting_document(
        self, params: dict, credentials: dict
    ) -> dict:
        supporting_document_sid = _sid(params, "supporting_document_sid")
        form = _fields(
            params, {"friendly_name": "FriendlyName", "attributes": "Attributes"}
        )
        _require_any(form, "update_trusthub_supporting_document")
        resp = self._request(
            credentials,
            "POST",
            f"/SupportingDocuments/{supporting_document_sid}",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        return {"trusthub_supporting_document": _clean(resp)}

    def _delete_trusthub_supporting_document(
        self, params: dict, credentials: dict
    ) -> dict:
        supporting_document_sid = _sid(params, "supporting_document_sid")
        self._request(
            credentials,
            "DELETE",
            f"/SupportingDocuments/{supporting_document_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"deleted": True}

    def _list_trusthub_supporting_document_types(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            "/SupportingDocumentTypes",
            base=TRUSTHUB_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "supporting_document_types", "trusthub_supporting_document_types"
        )

    def _get_trusthub_supporting_document_type(
        self, params: dict, credentials: dict
    ) -> dict:
        supporting_document_type_sid = _sid(params, "supporting_document_type_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/SupportingDocumentTypes/{supporting_document_type_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"trusthub_supporting_document_type": _clean(resp)}

    def _list_trusthub_trust_products(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "status": "Status",
                    "friendly_name": "FriendlyName",
                    "policy_sid": "PolicySid",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/TrustProducts", base=TRUSTHUB_V1_BASE, query=query
        )
        return _page_result(resp, "results", "trusthub_trust_products")

    def _create_trusthub_trust_product(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "email": "Email",
                "policy_sid": "PolicySid",
                "status_callback": "StatusCallback",
            },
        )
        resp = self._request(
            credentials, "POST", "/TrustProducts", base=TRUSTHUB_V1_BASE, form=form
        )
        return {"trusthub_trust_product": _clean(resp)}

    def _get_trusthub_trust_product(self, params: dict, credentials: dict) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/TrustProducts/{trust_product_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"trusthub_trust_product": _clean(resp)}

    def _update_trusthub_trust_product(self, params: dict, credentials: dict) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        form = _fields(
            params,
            {
                "status": "Status",
                "status_callback": "StatusCallback",
                "friendly_name": "FriendlyName",
                "email": "Email",
            },
        )
        _require_any(form, "update_trusthub_trust_product")
        resp = self._request(
            credentials,
            "POST",
            f"/TrustProducts/{trust_product_sid}",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        return {"trusthub_trust_product": _clean(resp)}

    def _delete_trusthub_trust_product(self, params: dict, credentials: dict) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        self._request(
            credentials,
            "DELETE",
            f"/TrustProducts/{trust_product_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"deleted": True}

    def _list_trusthub_trust_product_channel_endpoint_assignments(
        self, params: dict, credentials: dict
    ) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "channel_endpoint_sid": "ChannelEndpointSid",
                    "channel_endpoint_sids": "ChannelEndpointSids",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/TrustProducts/{trust_product_sid}/ChannelEndpointAssignments",
            base=TRUSTHUB_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "results", "trusthub_trust_product_channel_endpoint_assignments"
        )

    def _create_trusthub_trust_product_channel_endpoint_assignment(
        self, params: dict, credentials: dict
    ) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        form = _fields(
            params,
            {
                "channel_endpoint_type": "ChannelEndpointType",
                "channel_endpoint_sid": "ChannelEndpointSid",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/TrustProducts/{trust_product_sid}/ChannelEndpointAssignments",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        return {"trusthub_trust_product_channel_endpoint_assignment": _clean(resp)}

    def _get_trusthub_trust_product_channel_endpoint_assignment(
        self, params: dict, credentials: dict
    ) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        channel_endpoint_assignment_sid = _sid(
            params, "channel_endpoint_assignment_sid"
        )
        resp = self._request(
            credentials,
            "GET",
            f"/TrustProducts/{trust_product_sid}/ChannelEndpointAssignments/{channel_endpoint_assignment_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"trusthub_trust_product_channel_endpoint_assignment": _clean(resp)}

    def _delete_trusthub_trust_product_channel_endpoint_assignment(
        self, params: dict, credentials: dict
    ) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        channel_endpoint_assignment_sid = _sid(
            params, "channel_endpoint_assignment_sid"
        )
        self._request(
            credentials,
            "DELETE",
            f"/TrustProducts/{trust_product_sid}/ChannelEndpointAssignments/{channel_endpoint_assignment_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"deleted": True}

    def _list_trusthub_trust_product_entity_assignments(
        self, params: dict, credentials: dict
    ) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        query = _page_query(params, _fields(params, {"object_type": "ObjectType"}))
        resp = self._request(
            credentials,
            "GET",
            f"/TrustProducts/{trust_product_sid}/EntityAssignments",
            base=TRUSTHUB_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "results", "trusthub_trust_product_entity_assignments"
        )

    def _create_trusthub_trust_product_entity_assignment(
        self, params: dict, credentials: dict
    ) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        form = _fields(params, {"object_sid": "ObjectSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/TrustProducts/{trust_product_sid}/EntityAssignments",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        return {"trusthub_trust_product_entity_assignment": _clean(resp)}

    def _get_trusthub_trust_product_entity_assignment(
        self, params: dict, credentials: dict
    ) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        entity_assignment_sid = _sid(params, "entity_assignment_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/TrustProducts/{trust_product_sid}/EntityAssignments/{entity_assignment_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"trusthub_trust_product_entity_assignment": _clean(resp)}

    def _delete_trusthub_trust_product_entity_assignment(
        self, params: dict, credentials: dict
    ) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        entity_assignment_sid = _sid(params, "entity_assignment_sid")
        self._request(
            credentials,
            "DELETE",
            f"/TrustProducts/{trust_product_sid}/EntityAssignments/{entity_assignment_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"deleted": True}

    def _list_trusthub_trust_product_evaluations(
        self, params: dict, credentials: dict
    ) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/TrustProducts/{trust_product_sid}/Evaluations",
            base=TRUSTHUB_V1_BASE,
            query=query,
        )
        return _page_result(resp, "results", "trusthub_trust_product_evaluations")

    def _create_trusthub_trust_product_evaluation(
        self, params: dict, credentials: dict
    ) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        form = _fields(params, {"policy_sid": "PolicySid"})
        resp = self._request(
            credentials,
            "POST",
            f"/TrustProducts/{trust_product_sid}/Evaluations",
            base=TRUSTHUB_V1_BASE,
            form=form,
        )
        return {"trusthub_trust_product_evaluation": _clean(resp)}

    def _get_trusthub_trust_product_evaluation(
        self, params: dict, credentials: dict
    ) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        evaluation_sid = _sid(params, "evaluation_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/TrustProducts/{trust_product_sid}/Evaluations/{evaluation_sid}",
            base=TRUSTHUB_V1_BASE,
        )
        return {"trusthub_trust_product_evaluation": _clean(resp)}

    def _get_trusthub_trust_product_provisional_copy(
        self, params: dict, credentials: dict
    ) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/TrustProducts/{trust_product_sid}/ProvisionalCopy",
            base=TRUSTHUB_V1_BASE,
        )
        return {"trusthub_trust_product_provisional_copy": _clean(resp)}

    def _create_trusthub_trust_product_provisional_copy(
        self, params: dict, credentials: dict
    ) -> dict:
        trust_product_sid = _sid(params, "trust_product_sid")
        resp = self._request(
            credentials,
            "POST",
            f"/TrustProducts/{trust_product_sid}/ProvisionalCopy",
            base=TRUSTHUB_V1_BASE,
            form={},
        )
        return {"trusthub_trust_product_provisional_copy": _clean(resp)}

    def _get_video_composition(self, params: dict, credentials: dict) -> dict:
        composition_sid = _sid(params, "composition_sid")
        resp = self._request(
            credentials, "GET", f"/Compositions/{composition_sid}", base=VIDEO_V1_BASE
        )
        return {"video_composition": _clean(resp)}

    def _delete_video_composition(self, params: dict, credentials: dict) -> dict:
        composition_sid = _sid(params, "composition_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Compositions/{composition_sid}",
            base=VIDEO_V1_BASE,
        )
        return {"deleted": True}

    def _list_video_compositions(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "status": "Status",
                    "date_created_after": "DateCreatedAfter",
                    "date_created_before": "DateCreatedBefore",
                    "room_sid": "RoomSid",
                },
            ),
            100,
        )
        resp = self._request(
            credentials, "GET", "/Compositions", base=VIDEO_V1_BASE, query=query
        )
        return _page_result(resp, "compositions", "video_compositions")

    def _create_video_composition(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "room_sid": "RoomSid",
                "video_layout": "VideoLayout",
                "audio_sources": "AudioSources",
                "audio_sources_excluded": "AudioSourcesExcluded",
                "resolution": "Resolution",
                "format": "Format",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
                "trim": "Trim",
            },
        )
        resp = self._request(
            credentials, "POST", "/Compositions", base=VIDEO_V1_BASE, form=form
        )
        return {"video_composition": _clean(resp)}

    def _get_video_composition_hook(self, params: dict, credentials: dict) -> dict:
        composition_hook_sid = _sid(params, "composition_hook_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/CompositionHooks/{composition_hook_sid}",
            base=VIDEO_V1_BASE,
        )
        return {"video_composition_hook": _clean(resp)}

    def _update_video_composition_hook(self, params: dict, credentials: dict) -> dict:
        composition_hook_sid = _sid(params, "composition_hook_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "enabled": "Enabled",
                "video_layout": "VideoLayout",
                "audio_sources": "AudioSources",
                "audio_sources_excluded": "AudioSourcesExcluded",
                "trim": "Trim",
                "format": "Format",
                "resolution": "Resolution",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/CompositionHooks/{composition_hook_sid}",
            base=VIDEO_V1_BASE,
            form=form,
        )
        return {"video_composition_hook": _clean(resp)}

    def _delete_video_composition_hook(self, params: dict, credentials: dict) -> dict:
        composition_hook_sid = _sid(params, "composition_hook_sid")
        self._request(
            credentials,
            "DELETE",
            f"/CompositionHooks/{composition_hook_sid}",
            base=VIDEO_V1_BASE,
        )
        return {"deleted": True}

    def _list_video_composition_hooks(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "enabled": "Enabled",
                    "date_created_after": "DateCreatedAfter",
                    "date_created_before": "DateCreatedBefore",
                    "friendly_name": "FriendlyName",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/CompositionHooks", base=VIDEO_V1_BASE, query=query
        )
        return _page_result(resp, "composition_hooks", "video_composition_hooks")

    def _create_video_composition_hook(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "enabled": "Enabled",
                "video_layout": "VideoLayout",
                "audio_sources": "AudioSources",
                "audio_sources_excluded": "AudioSourcesExcluded",
                "resolution": "Resolution",
                "format": "Format",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
                "trim": "Trim",
            },
        )
        resp = self._request(
            credentials, "POST", "/CompositionHooks", base=VIDEO_V1_BASE, form=form
        )
        return {"video_composition_hook": _clean(resp)}

    def _get_video_composition_settings(self, params: dict, credentials: dict) -> dict:
        resp = self._request(
            credentials, "GET", "/CompositionSettings/Default", base=VIDEO_V1_BASE
        )
        return {"video_composition_settings": _clean(resp)}

    def _create_video_composition_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "aws_credentials_sid": "AwsCredentialsSid",
                "encryption_key_sid": "EncryptionKeySid",
                "aws_s3_url": "AwsS3Url",
                "aws_storage_enabled": "AwsStorageEnabled",
                "encryption_enabled": "EncryptionEnabled",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/CompositionSettings/Default",
            base=VIDEO_V1_BASE,
            form=form,
        )
        return {"video_composition_settings": _clean(resp)}

    def _get_video_recording(self, params: dict, credentials: dict) -> dict:
        recording_sid = _sid(params, "recording_sid")
        resp = self._request(
            credentials, "GET", f"/Recordings/{recording_sid}", base=VIDEO_V1_BASE
        )
        return {"video_recording": _clean(resp)}

    def _delete_video_recording(self, params: dict, credentials: dict) -> dict:
        recording_sid = _sid(params, "recording_sid")
        self._request(
            credentials, "DELETE", f"/Recordings/{recording_sid}", base=VIDEO_V1_BASE
        )
        return {"deleted": True}

    def _list_video_recordings(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "status": "Status",
                    "source_sid": "SourceSid",
                    "grouping_sid": "GroupingSid",
                    "date_created_after": "DateCreatedAfter",
                    "date_created_before": "DateCreatedBefore",
                    "media_type": "MediaType",
                },
            ),
            100,
        )
        resp = self._request(
            credentials, "GET", "/Recordings", base=VIDEO_V1_BASE, query=query
        )
        return _page_result(resp, "recordings", "video_recordings")

    def _get_video_recording_settings(self, params: dict, credentials: dict) -> dict:
        resp = self._request(
            credentials, "GET", "/RecordingSettings/Default", base=VIDEO_V1_BASE
        )
        return {"video_recording_settings": _clean(resp)}

    def _create_video_recording_settings(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "aws_credentials_sid": "AwsCredentialsSid",
                "encryption_key_sid": "EncryptionKeySid",
                "aws_s3_url": "AwsS3Url",
                "aws_storage_enabled": "AwsStorageEnabled",
                "encryption_enabled": "EncryptionEnabled",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/RecordingSettings/Default",
            base=VIDEO_V1_BASE,
            form=form,
        )
        return {"video_recording_settings": _clean(resp)}

    def _get_video_room(self, params: dict, credentials: dict) -> dict:
        room_sid = _sid(params, "room_sid")
        resp = self._request(
            credentials, "GET", f"/Rooms/{room_sid}", base=VIDEO_V1_BASE
        )
        return {"video_room": _clean(resp)}

    def _update_video_room(self, params: dict, credentials: dict) -> dict:
        room_sid = _sid(params, "room_sid")
        form = _fields(params, {"status": "Status"})
        resp = self._request(
            credentials, "POST", f"/Rooms/{room_sid}", base=VIDEO_V1_BASE, form=form
        )
        return {"video_room": _clean(resp)}

    def _list_video_rooms(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "status": "Status",
                    "unique_name": "UniqueName",
                    "date_created_after": "DateCreatedAfter",
                    "date_created_before": "DateCreatedBefore",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/Rooms", base=VIDEO_V1_BASE, query=query
        )
        return _page_result(resp, "rooms", "video_rooms")

    def _create_video_room(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "enable_turn": "EnableTurn",
                "type": "Type",
                "unique_name": "UniqueName",
                "status_callback": "StatusCallback",
                "status_callback_method": "StatusCallbackMethod",
                "max_participants": "MaxParticipants",
                "record_participants_on_connect": "RecordParticipantsOnConnect",
                "transcribe_participants_on_connect": "TranscribeParticipantsOnConnect",
                "video_codecs": "VideoCodecs",
                "media_region": "MediaRegion",
                "recording_rules": "RecordingRules",
                "transcriptions_configuration": "TranscriptionsConfiguration",
                "audio_only": "AudioOnly",
                "max_participant_duration": "MaxParticipantDuration",
                "empty_room_timeout": "EmptyRoomTimeout",
                "unused_room_timeout": "UnusedRoomTimeout",
                "large_room": "LargeRoom",
            },
        )
        resp = self._request(
            credentials, "POST", "/Rooms", base=VIDEO_V1_BASE, form=form
        )
        return {"video_room": _clean(resp)}

    def _get_video_room_participant(self, params: dict, credentials: dict) -> dict:
        room_sid = _sid(params, "room_sid")
        participant_sid = _sid(params, "participant_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Rooms/{room_sid}/Participants/{participant_sid}",
            base=VIDEO_V1_BASE,
        )
        return {"video_room_participant": _clean(resp)}

    def _update_video_room_participant(self, params: dict, credentials: dict) -> dict:
        room_sid = _sid(params, "room_sid")
        participant_sid = _sid(params, "participant_sid")
        form = _fields(params, {"status": "Status"})
        _require_any(form, "update_video_room_participant")
        resp = self._request(
            credentials,
            "POST",
            f"/Rooms/{room_sid}/Participants/{participant_sid}",
            base=VIDEO_V1_BASE,
            form=form,
        )
        return {"video_room_participant": _clean(resp)}

    def _list_video_room_participants(self, params: dict, credentials: dict) -> dict:
        room_sid = _sid(params, "room_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "status": "Status",
                    "identity": "Identity",
                    "date_created_after": "DateCreatedAfter",
                    "date_created_before": "DateCreatedBefore",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Rooms/{room_sid}/Participants",
            base=VIDEO_V1_BASE,
            query=query,
        )
        return _page_result(resp, "participants", "video_room_participants")

    def _update_video_room_participant_anonymize(
        self, params: dict, credentials: dict
    ) -> dict:
        room_sid = _sid(params, "room_sid")
        participant_sid = _sid(params, "participant_sid")
        resp = self._request(
            credentials,
            "POST",
            f"/Rooms/{room_sid}/Participants/{participant_sid}/Anonymize",
            base=VIDEO_V1_BASE,
            form={},
        )
        return {"video_room_participant_anonymize": _clean(resp)}

    def _get_video_room_participant_published_track(
        self, params: dict, credentials: dict
    ) -> dict:
        room_sid = _sid(params, "room_sid")
        participant_sid = _sid(params, "participant_sid")
        published_track_sid = _sid(params, "published_track_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Rooms/{room_sid}/Participants/{participant_sid}/PublishedTracks/{published_track_sid}",
            base=VIDEO_V1_BASE,
        )
        return {"video_room_participant_published_track": _clean(resp)}

    def _list_video_room_participant_published_tracks(
        self, params: dict, credentials: dict
    ) -> dict:
        room_sid = _sid(params, "room_sid")
        participant_sid = _sid(params, "participant_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Rooms/{room_sid}/Participants/{participant_sid}/PublishedTracks",
            base=VIDEO_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "published_tracks", "video_room_participant_published_tracks"
        )

    def _get_video_room_participant_subscribe_rule(
        self, params: dict, credentials: dict
    ) -> dict:
        room_sid = _sid(params, "room_sid")
        participant_sid = _sid(params, "participant_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Rooms/{room_sid}/Participants/{participant_sid}/SubscribeRules",
            base=VIDEO_V1_BASE,
        )
        return {"video_room_participant_subscribe_rule": _clean(resp)}

    def _update_video_room_participant_subscribe_rule(
        self, params: dict, credentials: dict
    ) -> dict:
        room_sid = _sid(params, "room_sid")
        participant_sid = _sid(params, "participant_sid")
        form = _fields(params, {"rules": "Rules"})
        _require_any(form, "update_video_room_participant_subscribe_rule")
        resp = self._request(
            credentials,
            "POST",
            f"/Rooms/{room_sid}/Participants/{participant_sid}/SubscribeRules",
            base=VIDEO_V1_BASE,
            form=form,
        )
        return {"video_room_participant_subscribe_rule": _clean(resp)}

    def _get_video_room_participant_subscribed_track(
        self, params: dict, credentials: dict
    ) -> dict:
        room_sid = _sid(params, "room_sid")
        participant_sid = _sid(params, "participant_sid")
        subscribed_track_sid = _sid(params, "subscribed_track_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Rooms/{room_sid}/Participants/{participant_sid}/SubscribedTracks/{subscribed_track_sid}",
            base=VIDEO_V1_BASE,
        )
        return {"video_room_participant_subscribed_track": _clean(resp)}

    def _list_video_room_participant_subscribed_tracks(
        self, params: dict, credentials: dict
    ) -> dict:
        room_sid = _sid(params, "room_sid")
        participant_sid = _sid(params, "participant_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Rooms/{room_sid}/Participants/{participant_sid}/SubscribedTracks",
            base=VIDEO_V1_BASE,
            query=query,
        )
        return _page_result(
            resp, "subscribed_tracks", "video_room_participant_subscribed_tracks"
        )

    def _get_video_room_recording(self, params: dict, credentials: dict) -> dict:
        room_sid = _sid(params, "room_sid")
        recording_sid = _sid(params, "recording_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/Rooms/{room_sid}/Recordings/{recording_sid}",
            base=VIDEO_V1_BASE,
        )
        return {"video_room_recording": _clean(resp)}

    def _delete_video_room_recording(self, params: dict, credentials: dict) -> dict:
        room_sid = _sid(params, "room_sid")
        recording_sid = _sid(params, "recording_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Rooms/{room_sid}/Recordings/{recording_sid}",
            base=VIDEO_V1_BASE,
        )
        return {"deleted": True}

    def _list_video_room_recordings(self, params: dict, credentials: dict) -> dict:
        room_sid = _sid(params, "room_sid")
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "status": "Status",
                    "source_sid": "SourceSid",
                    "date_created_after": "DateCreatedAfter",
                    "date_created_before": "DateCreatedBefore",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Rooms/{room_sid}/Recordings",
            base=VIDEO_V1_BASE,
            query=query,
        )
        return _page_result(resp, "recordings", "video_room_recordings")

    def _get_video_room_recording_rule(self, params: dict, credentials: dict) -> dict:
        room_sid = _sid(params, "room_sid")
        resp = self._request(
            credentials, "GET", f"/Rooms/{room_sid}/RecordingRules", base=VIDEO_V1_BASE
        )
        return {"video_room_recording_rule": _clean(resp)}

    def _update_video_room_recording_rule(
        self, params: dict, credentials: dict
    ) -> dict:
        room_sid = _sid(params, "room_sid")
        form = _fields(params, {"rules": "Rules"})
        _require_any(form, "update_video_room_recording_rule")
        resp = self._request(
            credentials,
            "POST",
            f"/Rooms/{room_sid}/RecordingRules",
            base=VIDEO_V1_BASE,
            form=form,
        )
        return {"video_room_recording_rule": _clean(resp)}

    def _get_video_room_transcriptions(self, params: dict, credentials: dict) -> dict:
        room_sid = _sid(params, "room_sid")
        ttid = _segment(params, "ttid")
        resp = self._request(
            credentials,
            "GET",
            f"/Rooms/{room_sid}/Transcriptions/{ttid}",
            base=VIDEO_V1_BASE,
        )
        return {"video_room_transcriptions": _clean(resp)}

    def _update_video_room_transcriptions(
        self, params: dict, credentials: dict
    ) -> dict:
        room_sid = _sid(params, "room_sid")
        ttid = _segment(params, "ttid")
        form = _fields(params, {"status": "Status", "configuration": "Configuration"})
        _require_any(form, "update_video_room_transcriptions")
        resp = self._request(
            credentials,
            "POST",
            f"/Rooms/{room_sid}/Transcriptions/{ttid}",
            base=VIDEO_V1_BASE,
            form=form,
        )
        return {"video_room_transcriptions": _clean(resp)}

    def _list_video_room_transcriptions(self, params: dict, credentials: dict) -> dict:
        room_sid = _sid(params, "room_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Rooms/{room_sid}/Transcriptions",
            base=VIDEO_V1_BASE,
            query=query,
        )
        return _page_result(resp, "transcriptions", "video_room_transcriptions")

    def _create_video_room_transcriptions(
        self, params: dict, credentials: dict
    ) -> dict:
        room_sid = _sid(params, "room_sid")
        form = _fields(params, {"configuration": "Configuration"})
        resp = self._request(
            credentials,
            "POST",
            f"/Rooms/{room_sid}/Transcriptions",
            base=VIDEO_V1_BASE,
            form=form,
        )
        return {"video_room_transcriptions": _clean(resp)}

    def _delete_voice_archived_call(self, params: dict, credentials: dict) -> dict:
        date = _segment(params, "date")
        call_sid = _sid(params, "call_sid")
        self._request(
            credentials,
            "DELETE",
            f"/Archives/{date}/Calls/{call_sid}",
            base=VOICE_V1_BASE,
        )
        return {"deleted": True}

    def _list_voice_byoc_trunks(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/ByocTrunks", base=VOICE_V1_BASE, query=query
        )
        return _page_result(resp, "byoc_trunks", "voice_byoc_trunks")

    def _create_voice_byoc_trunk(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "voice_url": "VoiceUrl",
                "voice_method": "VoiceMethod",
                "voice_fallback_url": "VoiceFallbackUrl",
                "voice_fallback_method": "VoiceFallbackMethod",
                "status_callback_url": "StatusCallbackUrl",
                "status_callback_method": "StatusCallbackMethod",
                "cnam_lookup_enabled": "CnamLookupEnabled",
                "connection_policy_sid": "ConnectionPolicySid",
                "from_domain_sid": "FromDomainSid",
            },
        )
        resp = self._request(
            credentials, "POST", "/ByocTrunks", base=VOICE_V1_BASE, form=form
        )
        return {"voice_byoc_trunk": _clean(resp)}

    def _get_voice_byoc_trunk(self, params: dict, credentials: dict) -> dict:
        byoc_trunk_sid = _sid(params, "byoc_trunk_sid")
        resp = self._request(
            credentials, "GET", f"/ByocTrunks/{byoc_trunk_sid}", base=VOICE_V1_BASE
        )
        return {"voice_byoc_trunk": _clean(resp)}

    def _update_voice_byoc_trunk(self, params: dict, credentials: dict) -> dict:
        byoc_trunk_sid = _sid(params, "byoc_trunk_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "voice_url": "VoiceUrl",
                "voice_method": "VoiceMethod",
                "voice_fallback_url": "VoiceFallbackUrl",
                "voice_fallback_method": "VoiceFallbackMethod",
                "status_callback_url": "StatusCallbackUrl",
                "status_callback_method": "StatusCallbackMethod",
                "cnam_lookup_enabled": "CnamLookupEnabled",
                "connection_policy_sid": "ConnectionPolicySid",
                "from_domain_sid": "FromDomainSid",
            },
        )
        _require_any(form, "update_voice_byoc_trunk")
        resp = self._request(
            credentials,
            "POST",
            f"/ByocTrunks/{byoc_trunk_sid}",
            base=VOICE_V1_BASE,
            form=form,
        )
        return {"voice_byoc_trunk": _clean(resp)}

    def _delete_voice_byoc_trunk(self, params: dict, credentials: dict) -> dict:
        byoc_trunk_sid = _sid(params, "byoc_trunk_sid")
        self._request(
            credentials, "DELETE", f"/ByocTrunks/{byoc_trunk_sid}", base=VOICE_V1_BASE
        )
        return {"deleted": True}

    def _list_voice_connection_policies(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/ConnectionPolicies", base=VOICE_V1_BASE, query=query
        )
        return _page_result(resp, "connection_policies", "voice_connection_policies")

    def _create_voice_connection_policy(self, params: dict, credentials: dict) -> dict:
        form = _fields(params, {"friendly_name": "FriendlyName"})
        resp = self._request(
            credentials, "POST", "/ConnectionPolicies", base=VOICE_V1_BASE, form=form
        )
        return {"voice_connection_policy": _clean(resp)}

    def _get_voice_connection_policy(self, params: dict, credentials: dict) -> dict:
        connection_policy_sid = _sid(params, "connection_policy_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/ConnectionPolicies/{connection_policy_sid}",
            base=VOICE_V1_BASE,
        )
        return {"voice_connection_policy": _clean(resp)}

    def _update_voice_connection_policy(self, params: dict, credentials: dict) -> dict:
        connection_policy_sid = _sid(params, "connection_policy_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        _require_any(form, "update_voice_connection_policy")
        resp = self._request(
            credentials,
            "POST",
            f"/ConnectionPolicies/{connection_policy_sid}",
            base=VOICE_V1_BASE,
            form=form,
        )
        return {"voice_connection_policy": _clean(resp)}

    def _delete_voice_connection_policy(self, params: dict, credentials: dict) -> dict:
        connection_policy_sid = _sid(params, "connection_policy_sid")
        self._request(
            credentials,
            "DELETE",
            f"/ConnectionPolicies/{connection_policy_sid}",
            base=VOICE_V1_BASE,
        )
        return {"deleted": True}

    def _list_voice_connection_policy_targets(
        self, params: dict, credentials: dict
    ) -> dict:
        connection_policy_sid = _sid(params, "connection_policy_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/ConnectionPolicies/{connection_policy_sid}/Targets",
            base=VOICE_V1_BASE,
            query=query,
        )
        return _page_result(resp, "targets", "voice_connection_policy_targets")

    def _create_voice_connection_policy_target(
        self, params: dict, credentials: dict
    ) -> dict:
        connection_policy_sid = _sid(params, "connection_policy_sid")
        form = _fields(
            params,
            {
                "target": "Target",
                "friendly_name": "FriendlyName",
                "priority": "Priority",
                "weight": "Weight",
                "enabled": "Enabled",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/ConnectionPolicies/{connection_policy_sid}/Targets",
            base=VOICE_V1_BASE,
            form=form,
        )
        return {"voice_connection_policy_target": _clean(resp)}

    def _get_voice_connection_policy_target(
        self, params: dict, credentials: dict
    ) -> dict:
        connection_policy_sid = _sid(params, "connection_policy_sid")
        target_sid = _sid(params, "target_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/ConnectionPolicies/{connection_policy_sid}/Targets/{target_sid}",
            base=VOICE_V1_BASE,
        )
        return {"voice_connection_policy_target": _clean(resp)}

    def _update_voice_connection_policy_target(
        self, params: dict, credentials: dict
    ) -> dict:
        connection_policy_sid = _sid(params, "connection_policy_sid")
        target_sid = _sid(params, "target_sid")
        form = _fields(
            params,
            {
                "friendly_name": "FriendlyName",
                "target": "Target",
                "priority": "Priority",
                "weight": "Weight",
                "enabled": "Enabled",
            },
        )
        _require_any(form, "update_voice_connection_policy_target")
        resp = self._request(
            credentials,
            "POST",
            f"/ConnectionPolicies/{connection_policy_sid}/Targets/{target_sid}",
            base=VOICE_V1_BASE,
            form=form,
        )
        return {"voice_connection_policy_target": _clean(resp)}

    def _delete_voice_connection_policy_target(
        self, params: dict, credentials: dict
    ) -> dict:
        connection_policy_sid = _sid(params, "connection_policy_sid")
        target_sid = _sid(params, "target_sid")
        self._request(
            credentials,
            "DELETE",
            f"/ConnectionPolicies/{connection_policy_sid}/Targets/{target_sid}",
            base=VOICE_V1_BASE,
        )
        return {"deleted": True}

    def _get_voice_dialing_permissions_country(
        self, params: dict, credentials: dict
    ) -> dict:
        iso_code = _segment(params, "iso_code")
        resp = self._request(
            credentials,
            "GET",
            f"/DialingPermissions/Countries/{iso_code}",
            base=VOICE_V1_BASE,
        )
        return {"voice_dialing_permissions_country": _clean(resp)}

    def _list_voice_dialing_permissions_countries(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "iso_code": "IsoCode",
                    "continent": "Continent",
                    "country_code": "CountryCode",
                    "low_risk_numbers_enabled": "LowRiskNumbersEnabled",
                    "high_risk_special_numbers_enabled": "HighRiskSpecialNumbersEnabled",
                    "high_risk_tollfraud_numbers_enabled": "HighRiskTollfraudNumbersEnabled",
                },
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            "/DialingPermissions/Countries",
            base=VOICE_V1_BASE,
            query=query,
        )
        return _page_result(resp, "content", "voice_dialing_permissions_countries")

    def _create_voice_dialing_permissions_country_bulk_update(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(params, {"update_request": "UpdateRequest"})
        resp = self._request(
            credentials,
            "POST",
            "/DialingPermissions/BulkCountryUpdates",
            base=VOICE_V1_BASE,
            form=form,
        )
        return {"voice_dialing_permissions_country_bulk_update": _clean(resp)}

    def _list_voice_dialing_permissions_hrs_prefixes(
        self, params: dict, credentials: dict
    ) -> dict:
        iso_code = _segment(params, "iso_code")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/DialingPermissions/Countries/{iso_code}/HighRiskSpecialPrefixes",
            base=VOICE_V1_BASE,
            query=query,
        )
        return _page_result(resp, "content", "voice_dialing_permissions_hrs_prefixes")

    def _get_voice_dialing_permissions_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        resp = self._request(credentials, "GET", "/Settings", base=VOICE_V1_BASE)
        return {"voice_dialing_permissions_settings": _clean(resp)}

    def _update_voice_dialing_permissions_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        form = _fields(
            params, {"dialing_permissions_inheritance": "DialingPermissionsInheritance"}
        )
        _require_any(form, "update_voice_dialing_permissions_settings")
        resp = self._request(
            credentials, "POST", "/Settings", base=VOICE_V1_BASE, form=form
        )
        return {"voice_dialing_permissions_settings": _clean(resp)}

    def _list_voice_ip_records(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/IpRecords", base=VOICE_V1_BASE, query=query
        )
        return _page_result(resp, "ip_records", "voice_ip_records")

    def _create_voice_ip_record(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "ip_address": "IpAddress",
                "friendly_name": "FriendlyName",
                "cidr_prefix_length": "CidrPrefixLength",
            },
        )
        resp = self._request(
            credentials, "POST", "/IpRecords", base=VOICE_V1_BASE, form=form
        )
        return {"voice_ip_record": _clean(resp)}

    def _get_voice_ip_record(self, params: dict, credentials: dict) -> dict:
        ip_record_sid = _sid(params, "ip_record_sid")
        resp = self._request(
            credentials, "GET", f"/IpRecords/{ip_record_sid}", base=VOICE_V1_BASE
        )
        return {"voice_ip_record": _clean(resp)}

    def _update_voice_ip_record(self, params: dict, credentials: dict) -> dict:
        ip_record_sid = _sid(params, "ip_record_sid")
        form = _fields(params, {"friendly_name": "FriendlyName"})
        _require_any(form, "update_voice_ip_record")
        resp = self._request(
            credentials,
            "POST",
            f"/IpRecords/{ip_record_sid}",
            base=VOICE_V1_BASE,
            form=form,
        )
        return {"voice_ip_record": _clean(resp)}

    def _delete_voice_ip_record(self, params: dict, credentials: dict) -> dict:
        ip_record_sid = _sid(params, "ip_record_sid")
        self._request(
            credentials, "DELETE", f"/IpRecords/{ip_record_sid}", base=VOICE_V1_BASE
        )
        return {"deleted": True}

    def _list_voice_source_ip_mappings(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/SourceIpMappings", base=VOICE_V1_BASE, query=query
        )
        return _page_result(resp, "source_ip_mappings", "voice_source_ip_mappings")

    def _create_voice_source_ip_mapping(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params, {"ip_record_sid": "IpRecordSid", "sip_domain_sid": "SipDomainSid"}
        )
        resp = self._request(
            credentials, "POST", "/SourceIpMappings", base=VOICE_V1_BASE, form=form
        )
        return {"voice_source_ip_mapping": _clean(resp)}

    def _get_voice_source_ip_mapping(self, params: dict, credentials: dict) -> dict:
        source_ip_mapping_sid = _sid(params, "source_ip_mapping_sid")
        resp = self._request(
            credentials,
            "GET",
            f"/SourceIpMappings/{source_ip_mapping_sid}",
            base=VOICE_V1_BASE,
        )
        return {"voice_source_ip_mapping": _clean(resp)}

    def _update_voice_source_ip_mapping(self, params: dict, credentials: dict) -> dict:
        source_ip_mapping_sid = _sid(params, "source_ip_mapping_sid")
        form = _fields(params, {"sip_domain_sid": "SipDomainSid"})
        resp = self._request(
            credentials,
            "POST",
            f"/SourceIpMappings/{source_ip_mapping_sid}",
            base=VOICE_V1_BASE,
            form=form,
        )
        return {"voice_source_ip_mapping": _clean(resp)}

    def _delete_voice_source_ip_mapping(self, params: dict, credentials: dict) -> dict:
        source_ip_mapping_sid = _sid(params, "source_ip_mapping_sid")
        self._request(
            credentials,
            "DELETE",
            f"/SourceIpMappings/{source_ip_mapping_sid}",
            base=VOICE_V1_BASE,
        )
        return {"deleted": True}

    def _create_voice_recording_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params,
            {
                "unique_name": "unique_name",
                "description": "description",
                "configuration": "configuration",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/Configurations/Recording",
            base=VOICE_V2_BASE,
            body=body,
        )
        return {"voice_recording_configuration": _clean(resp)}

    def _get_voice_recording_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        id_or_unique_name = _segment(params, "id_or_unique_name")
        resp = self._request(
            credentials,
            "GET",
            f"/Configurations/Recording/{id_or_unique_name}",
            base=VOICE_V2_BASE,
        )
        return {"voice_recording_configuration": _clean(resp)}

    def _update_voice_recording_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        id_or_unique_name = _segment(params, "id_or_unique_name")
        body = _json_fields(
            params,
            {
                "unique_name": "unique_name",
                "description": "description",
                "configuration": "configuration",
            },
        )
        resp = self._request(
            credentials,
            "PUT",
            f"/Configurations/Recording/{id_or_unique_name}",
            base=VOICE_V2_BASE,
            body=body,
        )
        return {"voice_recording_configuration": _clean(resp)}

    def _delete_voice_recording_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        id_or_unique_name = _segment(params, "id_or_unique_name")
        self._request(
            credentials,
            "DELETE",
            f"/Configurations/Recording/{id_or_unique_name}",
            base=VOICE_V2_BASE,
        )
        return {"deleted": True}

    def _create_voice_transcription_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params,
            {
                "unique_name": "unique_name",
                "description": "description",
                "configuration": "configuration",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/Configurations/Transcription",
            base=VOICE_V2_BASE,
            body=body,
        )
        return {"voice_transcription_configuration": _clean(resp)}

    def _get_voice_transcription_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        id_or_unique_name = _segment(params, "id_or_unique_name")
        resp = self._request(
            credentials,
            "GET",
            f"/Configurations/Transcription/{id_or_unique_name}",
            base=VOICE_V2_BASE,
        )
        return {"voice_transcription_configuration": _clean(resp)}

    def _update_voice_transcription_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        id_or_unique_name = _segment(params, "id_or_unique_name")
        body = _json_fields(
            params,
            {
                "unique_name": "unique_name",
                "description": "description",
                "configuration": "configuration",
            },
        )
        resp = self._request(
            credentials,
            "PUT",
            f"/Configurations/Transcription/{id_or_unique_name}",
            base=VOICE_V2_BASE,
            body=body,
        )
        return {"voice_transcription_configuration": _clean(resp)}

    def _delete_voice_transcription_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        id_or_unique_name = _segment(params, "id_or_unique_name")
        self._request(
            credentials,
            "DELETE",
            f"/Configurations/Transcription/{id_or_unique_name}",
            base=VOICE_V2_BASE,
        )
        return {"deleted": True}

    def _get_voice_configuration(self, params: dict, credentials: dict) -> dict:
        type = _segment(params, "type")
        id_or_unique_name = _segment(params, "id_or_unique_name")
        resp = self._request(
            credentials,
            "GET",
            f"/Configurations/{type}/{id_or_unique_name}",
            base=VOICE_V2_BASE,
        )
        return {"voice_configuration": _clean(resp)}

    def _update_voice_configuration(self, params: dict, credentials: dict) -> dict:
        type = _segment(params, "type")
        id_or_unique_name = _segment(params, "id_or_unique_name")
        body = _json_fields(
            params,
            {
                "unique_name": "unique_name",
                "description": "description",
                "configuration": "configuration",
            },
        )
        _require_any(body, "update_voice_configuration")
        resp = self._request(
            credentials,
            "PUT",
            f"/Configurations/{type}/{id_or_unique_name}",
            base=VOICE_V2_BASE,
            body=body,
        )
        return {"voice_configuration": _clean(resp)}

    def _delete_voice_configuration(self, params: dict, credentials: dict) -> dict:
        type = _segment(params, "type")
        id_or_unique_name = _segment(params, "id_or_unique_name")
        self._request(
            credentials,
            "DELETE",
            f"/Configurations/{type}/{id_or_unique_name}",
            base=VOICE_V2_BASE,
        )
        return {"deleted": True}

    def _create_voice_configuration(self, params: dict, credentials: dict) -> dict:
        type = _segment(params, "type")
        body = _json_fields(
            params,
            {
                "unique_name": "unique_name",
                "description": "description",
                "configuration": "configuration",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Configurations/{type}",
            base=VOICE_V2_BASE,
            body=body,
        )
        return {"voice_configuration": _clean(resp)}

    def _get_voice_default_configuration(self, params: dict, credentials: dict) -> dict:
        type = _segment(params, "type")
        resp = self._request(
            credentials, "GET", f"/Configurations/{type}/Default", base=VOICE_V2_BASE
        )
        return {"voice_default_configuration": _clean(resp)}

    def _set_voice_default_configuration(self, params: dict, credentials: dict) -> dict:
        type = _segment(params, "type")
        body = _json_fields(params, {"configuration_id": "configuration_id"})
        resp = self._request(
            credentials,
            "POST",
            f"/Configurations/{type}/Default",
            base=VOICE_V2_BASE,
            body=body,
        )
        return {"voice_default_configuration": _clean(resp)}

    def _get_voice_account_default_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        type = _segment(params, "type")
        resp = self._request(
            credentials,
            "GET",
            f"/AccountDefaultConfiguration/{type}",
            base=VOICE_V2_BASE,
        )
        return {"voice_account_default_configuration": _clean(resp)}

    def _create_voice_account_default_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        type = _segment(params, "type")
        body = _json_fields(
            params, {"description": "description", "configuration": "configuration"}
        )
        resp = self._request(
            credentials,
            "POST",
            f"/AccountDefaultConfiguration/{type}",
            base=VOICE_V2_BASE,
            body=body,
        )
        return {"voice_account_default_configuration": _clean(resp)}

    def _update_voice_account_default_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        type = _segment(params, "type")
        body = _json_fields(
            params, {"description": "description", "configuration": "configuration"}
        )
        _require_any(body, "update_voice_account_default_configuration")
        resp = self._request(
            credentials,
            "PUT",
            f"/AccountDefaultConfiguration/{type}",
            base=VOICE_V2_BASE,
            body=body,
        )
        return {"voice_account_default_configuration": _clean(resp)}

    def _delete_voice_account_default_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        type = _segment(params, "type")
        self._request(
            credentials,
            "DELETE",
            f"/AccountDefaultConfiguration/{type}",
            base=VOICE_V2_BASE,
        )
        return {"deleted": True}

    def _get_voice_account_default_recording_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        resp = self._request(
            credentials,
            "GET",
            "/AccountDefaultConfiguration/Recording",
            base=VOICE_V2_BASE,
        )
        return {"voice_account_default_recording_configuration": _clean(resp)}

    def _create_voice_account_default_recording_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params, {"description": "description", "configuration": "configuration"}
        )
        resp = self._request(
            credentials,
            "POST",
            "/AccountDefaultConfiguration/Recording",
            base=VOICE_V2_BASE,
            body=body,
        )
        return {"voice_account_default_recording_configuration": _clean(resp)}

    def _update_voice_account_default_recording_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params, {"description": "description", "configuration": "configuration"}
        )
        resp = self._request(
            credentials,
            "PUT",
            "/AccountDefaultConfiguration/Recording",
            base=VOICE_V2_BASE,
            body=body,
        )
        return {"voice_account_default_recording_configuration": _clean(resp)}

    def _delete_voice_account_default_recording_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        self._request(
            credentials,
            "DELETE",
            "/AccountDefaultConfiguration/Recording",
            base=VOICE_V2_BASE,
        )
        return {"deleted": True}

    def _get_voice_v3_transcription(self, params: dict, credentials: dict) -> dict:
        transcription_id = _sid(params, "transcription_id")
        resp = self._request(
            credentials,
            "GET",
            f"/Transcriptions/{transcription_id}",
            base=VOICE_V3_BASE,
        )
        return {"voice_v3_transcription": _clean(resp)}

    def _list_voice_v3_transcriptions(self, params: dict, credentials: dict) -> dict:
        query = _cursor_query(
            params,
            _fields(
                params,
                {
                    "created_after": "createdAfter",
                    "created_before": "createdBefore",
                    "language_code": "languageCode",
                    "source_id": "sourceId",
                    "status": "status",
                },
            ),
            100,
        )
        resp = self._request(
            credentials, "GET", "/Transcriptions", base=VOICE_V3_BASE, query=query
        )
        return _cursor_result(resp, "transcriptions", "voice_v3_transcriptions")

    def _create_voice_v3_transcription(self, params: dict, credentials: dict) -> dict:
        body = _json_object(params, "body")
        headers = _fields(params, {"idempotency_key": "Idempotency-Key"})
        resp = self._request(
            credentials,
            "POST",
            "/Transcriptions",
            base=VOICE_V3_BASE,
            body=body,
            headers=headers,
        )
        return {"voice_v3_transcription": _clean(resp)}

    def _list_wireless_account_usage_records(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _page_query(
            params,
            _fields(
                params, {"end": "End", "start": "Start", "granularity": "Granularity"}
            ),
        )
        resp = self._request(
            credentials, "GET", "/UsageRecords", base=WIRELESS_V1_BASE, query=query
        )
        return _page_result(resp, "usage_records", "wireless_account_usage_records")

    def _get_wireless_command(self, params: dict, credentials: dict) -> dict:
        command_sid = _sid(params, "command_sid")
        resp = self._request(
            credentials, "GET", f"/Commands/{command_sid}", base=WIRELESS_V1_BASE
        )
        return {"wireless_command": _clean(resp)}

    def _delete_wireless_command(self, params: dict, credentials: dict) -> dict:
        command_sid = _sid(params, "command_sid")
        self._request(
            credentials, "DELETE", f"/Commands/{command_sid}", base=WIRELESS_V1_BASE
        )
        return {"deleted": True}

    def _list_wireless_commands(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "sim": "Sim",
                    "status": "Status",
                    "direction": "Direction",
                    "transport": "Transport",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/Commands", base=WIRELESS_V1_BASE, query=query
        )
        return _page_result(resp, "commands", "wireless_commands")

    def _create_wireless_command(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "command": "Command",
                "sim": "Sim",
                "callback_method": "CallbackMethod",
                "callback_url": "CallbackUrl",
                "command_mode": "CommandMode",
                "include_sid": "IncludeSid",
                "delivery_receipt_requested": "DeliveryReceiptRequested",
            },
        )
        resp = self._request(
            credentials, "POST", "/Commands", base=WIRELESS_V1_BASE, form=form
        )
        return {"wireless_command": _clean(resp)}

    def _list_wireless_data_sessions(self, params: dict, credentials: dict) -> dict:
        sim_sid = _sid(params, "sim_sid")
        query = _page_query(params, {})
        resp = self._request(
            credentials,
            "GET",
            f"/Sims/{sim_sid}/DataSessions",
            base=WIRELESS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "data_sessions", "wireless_data_sessions")

    def _list_wireless_rate_plans(self, params: dict, credentials: dict) -> dict:
        query = _page_query(params, {})
        resp = self._request(
            credentials, "GET", "/RatePlans", base=WIRELESS_V1_BASE, query=query
        )
        return _page_result(resp, "rate_plans", "wireless_rate_plans")

    def _create_wireless_rate_plan(self, params: dict, credentials: dict) -> dict:
        form = _fields(
            params,
            {
                "unique_name": "UniqueName",
                "friendly_name": "FriendlyName",
                "data_enabled": "DataEnabled",
                "data_limit": "DataLimit",
                "data_metering": "DataMetering",
                "messaging_enabled": "MessagingEnabled",
                "voice_enabled": "VoiceEnabled",
                "national_roaming_enabled": "NationalRoamingEnabled",
                "international_roaming": "InternationalRoaming",
                "national_roaming_data_limit": "NationalRoamingDataLimit",
                "international_roaming_data_limit": "InternationalRoamingDataLimit",
                "data_limit_strategy": "DataLimitStrategy",
            },
        )
        resp = self._request(
            credentials, "POST", "/RatePlans", base=WIRELESS_V1_BASE, form=form
        )
        return {"wireless_rate_plan": _clean(resp)}

    def _get_wireless_rate_plan(self, params: dict, credentials: dict) -> dict:
        rate_plan_sid = _sid(params, "rate_plan_sid")
        resp = self._request(
            credentials, "GET", f"/RatePlans/{rate_plan_sid}", base=WIRELESS_V1_BASE
        )
        return {"wireless_rate_plan": _clean(resp)}

    def _update_wireless_rate_plan(self, params: dict, credentials: dict) -> dict:
        rate_plan_sid = _sid(params, "rate_plan_sid")
        form = _fields(
            params, {"unique_name": "UniqueName", "friendly_name": "FriendlyName"}
        )
        _require_any(form, "update_wireless_rate_plan")
        resp = self._request(
            credentials,
            "POST",
            f"/RatePlans/{rate_plan_sid}",
            base=WIRELESS_V1_BASE,
            form=form,
        )
        return {"wireless_rate_plan": _clean(resp)}

    def _delete_wireless_rate_plan(self, params: dict, credentials: dict) -> dict:
        rate_plan_sid = _sid(params, "rate_plan_sid")
        self._request(
            credentials, "DELETE", f"/RatePlans/{rate_plan_sid}", base=WIRELESS_V1_BASE
        )
        return {"deleted": True}

    def _get_wireless_sim(self, params: dict, credentials: dict) -> dict:
        sim_sid = _sid(params, "sim_sid")
        resp = self._request(
            credentials, "GET", f"/Sims/{sim_sid}", base=WIRELESS_V1_BASE
        )
        return {"wireless_sim": _clean(resp)}

    def _update_wireless_sim(self, params: dict, credentials: dict) -> dict:
        sim_sid = _sid(params, "sim_sid")
        form = _fields(
            params,
            {
                "unique_name": "UniqueName",
                "callback_method": "CallbackMethod",
                "callback_url": "CallbackUrl",
                "friendly_name": "FriendlyName",
                "rate_plan": "RatePlan",
                "status": "Status",
                "commands_callback_method": "CommandsCallbackMethod",
                "commands_callback_url": "CommandsCallbackUrl",
                "sms_fallback_method": "SmsFallbackMethod",
                "sms_fallback_url": "SmsFallbackUrl",
                "sms_method": "SmsMethod",
                "sms_url": "SmsUrl",
                "voice_fallback_method": "VoiceFallbackMethod",
                "voice_fallback_url": "VoiceFallbackUrl",
                "voice_method": "VoiceMethod",
                "voice_url": "VoiceUrl",
                "reset_status": "ResetStatus",
                "account_sid": "AccountSid",
            },
        )
        _require_any(form, "update_wireless_sim")
        resp = self._request(
            credentials, "POST", f"/Sims/{sim_sid}", base=WIRELESS_V1_BASE, form=form
        )
        return {"wireless_sim": _clean(resp)}

    def _delete_wireless_sim(self, params: dict, credentials: dict) -> dict:
        sim_sid = _sid(params, "sim_sid")
        self._request(credentials, "DELETE", f"/Sims/{sim_sid}", base=WIRELESS_V1_BASE)
        return {"deleted": True}

    def _list_wireless_sims(self, params: dict, credentials: dict) -> dict:
        query = _page_query(
            params,
            _fields(
                params,
                {
                    "status": "Status",
                    "iccid": "Iccid",
                    "rate_plan": "RatePlan",
                    "e_id": "EId",
                    "sim_registration_code": "SimRegistrationCode",
                },
            ),
        )
        resp = self._request(
            credentials, "GET", "/Sims", base=WIRELESS_V1_BASE, query=query
        )
        return _page_result(resp, "sims", "wireless_sims")

    def _list_wireless_usage_records(self, params: dict, credentials: dict) -> dict:
        sim_sid = _sid(params, "sim_sid")
        query = _page_query(
            params,
            _fields(
                params, {"end": "End", "start": "Start", "granularity": "Granularity"}
            ),
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Sims/{sim_sid}/UsageRecords",
            base=WIRELESS_V1_BASE,
            query=query,
        )
        return _page_result(resp, "usage_records", "wireless_usage_records")

    def _list_orchestrator_configurations(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _cursor_query(
            params, _fields(params, {"memory_store_id": "memoryStoreId"}), 1000
        )
        resp = self._request(
            credentials,
            "GET",
            "/ControlPlane/Configurations",
            base=CONVERSATIONS_V2_BASE,
            query=query,
        )
        return _cursor_result(resp, "configurations", "orchestrator_configurations")

    def _create_orchestrator_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params,
            {
                "display_name": "displayName",
                "description": "description",
                "conversation_grouping_type": "conversationGroupingType",
                "memory_store_id": "memoryStoreId",
                "channel_settings": "channelSettings",
                "status_callbacks": "statusCallbacks",
                "intelligence_configuration_ids": "intelligenceConfigurationIds",
                "memory_extraction_enabled": "memoryExtractionEnabled",
                "conversations_v1_bridge": "conversationsV1Bridge",
            },
        )
        headers = _fields(params, {"idempotency_key": "Idempotency-Key"})
        resp = self._request(
            credentials,
            "POST",
            "/ControlPlane/Configurations",
            base=CONVERSATIONS_V2_BASE,
            body=body,
            headers=headers,
        )
        return {"orchestrator_configuration": _clean(resp)}

    def _get_orchestrator_configuration(self, params: dict, credentials: dict) -> dict:
        configuration_id = _sid(params, "configuration_id")
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/Configurations/{configuration_id}",
            base=CONVERSATIONS_V2_BASE,
        )
        return {"orchestrator_configuration": _clean(resp)}

    def _update_orchestrator_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        configuration_id = _sid(params, "configuration_id")
        body = _json_fields(
            params,
            {
                "display_name": "displayName",
                "description": "description",
                "conversation_grouping_type": "conversationGroupingType",
                "memory_store_id": "memoryStoreId",
                "channel_settings": "channelSettings",
                "status_callbacks": "statusCallbacks",
                "intelligence_configuration_ids": "intelligenceConfigurationIds",
                "memory_extraction_enabled": "memoryExtractionEnabled",
                "conversations_v1_bridge": "conversationsV1Bridge",
            },
        )
        headers = _fields(params, {"idempotency_key": "Idempotency-Key"})
        resp = self._request(
            credentials,
            "PUT",
            f"/ControlPlane/Configurations/{configuration_id}",
            base=CONVERSATIONS_V2_BASE,
            body=body,
            headers=headers,
        )
        return {"orchestrator_configuration": _clean(resp)}

    def _patch_orchestrator_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        configuration_id = _sid(params, "configuration_id")
        body = _json_fields(
            params,
            {
                "display_name": "displayName",
                "description": "description",
                "conversation_grouping_type": "conversationGroupingType",
                "memory_store_id": "memoryStoreId",
                "channel_settings": "channelSettings",
                "status_callbacks": "statusCallbacks",
                "intelligence_configuration_ids": "intelligenceConfigurationIds",
                "memory_extraction_enabled": "memoryExtractionEnabled",
                "conversations_v1_bridge": "conversationsV1Bridge",
            },
        )
        headers = _fields(params, {"idempotency_key": "Idempotency-Key"})
        resp = self._request(
            credentials,
            "PATCH",
            f"/ControlPlane/Configurations/{configuration_id}",
            base=CONVERSATIONS_V2_BASE,
            body=body,
            headers=headers,
        )
        return {"orchestrator_configuration": _clean(resp)}

    def _delete_orchestrator_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        configuration_id = _sid(params, "configuration_id")
        headers = _fields(params, {"idempotency_key": "Idempotency-Key"})
        self._request(
            credentials,
            "DELETE",
            f"/ControlPlane/Configurations/{configuration_id}",
            base=CONVERSATIONS_V2_BASE,
            headers=headers,
        )
        return {"deleted": True}

    def _list_orchestrator_conversations(self, params: dict, credentials: dict) -> dict:
        query = _cursor_query(
            params,
            _fields(params, {"status": "status", "channel_id": "channelId"}),
            1000,
        )
        resp = self._request(
            credentials,
            "GET",
            "/Conversations",
            base=CONVERSATIONS_V2_BASE,
            query=query,
        )
        return _cursor_result(resp, "conversations", "orchestrator_conversations")

    def _create_orchestrator_conversation(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params,
            {
                "configuration_id": "configurationId",
                "name": "name",
                "configuration": "configuration",
                "participants": "participants",
                "metadata": "metadata",
            },
        )
        resp = self._request(
            credentials, "POST", "/Conversations", base=CONVERSATIONS_V2_BASE, body=body
        )
        return {"orchestrator_conversation": _clean(resp)}

    def _get_orchestrator_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = _sid(params, "conversation_id")
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_id}",
            base=CONVERSATIONS_V2_BASE,
        )
        return {"orchestrator_conversation": _clean(resp)}

    def _update_orchestrator_conversation(
        self, params: dict, credentials: dict
    ) -> dict:
        conversation_id = _sid(params, "conversation_id")
        body = _json_fields(
            params, {"name": "name", "status": "status", "metadata": "metadata"}
        )
        resp = self._request(
            credentials,
            "PUT",
            f"/Conversations/{conversation_id}",
            base=CONVERSATIONS_V2_BASE,
            body=body,
        )
        return {"orchestrator_conversation": _clean(resp)}

    def _patch_orchestrator_conversation(self, params: dict, credentials: dict) -> dict:
        conversation_id = _sid(params, "conversation_id")
        body = _json_fields(
            params,
            {
                "name": "name",
                "status": "status",
                "configuration": "configuration",
                "metadata": "metadata",
            },
        )
        resp = self._request(
            credentials,
            "PATCH",
            f"/Conversations/{conversation_id}",
            base=CONVERSATIONS_V2_BASE,
            body=body,
        )
        return {"orchestrator_conversation": _clean(resp)}

    def _delete_orchestrator_conversation(
        self, params: dict, credentials: dict
    ) -> dict:
        conversation_id = _sid(params, "conversation_id")
        headers = _fields(params, {"idempotency_key": "Idempotency-Key"})
        self._request(
            credentials,
            "DELETE",
            f"/Conversations/{conversation_id}",
            base=CONVERSATIONS_V2_BASE,
            headers=headers,
        )
        return {"deleted": True}

    def _create_orchestrator_conversation_action(
        self, params: dict, credentials: dict
    ) -> dict:
        conversation_id = _sid(params, "conversation_id")
        body = _json_object(params, "body")
        resp = self._request(
            credentials,
            "POST",
            f"/Conversations/{conversation_id}/Actions",
            base=CONVERSATIONS_V2_BASE,
            body=body,
        )
        return {"orchestrator_conversation_action": _clean(resp)}

    def _get_orchestrator_conversation_action(
        self, params: dict, credentials: dict
    ) -> dict:
        conversation_id = _sid(params, "conversation_id")
        action_id = _sid(params, "action_id")
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_id}/Actions/{action_id}",
            base=CONVERSATIONS_V2_BASE,
        )
        return {"orchestrator_conversation_action": _clean(resp)}

    def _list_orchestrator_participants(self, params: dict, credentials: dict) -> dict:
        conversation_id = _sid(params, "conversation_id")
        query = _cursor_query(params, {}, 1000)
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_id}/Participants",
            base=CONVERSATIONS_V2_BASE,
            query=query,
        )
        return _cursor_result(resp, "participants", "orchestrator_participants")

    def _create_orchestrator_participant(self, params: dict, credentials: dict) -> dict:
        conversation_id = _sid(params, "conversation_id")
        body = _json_fields(
            params,
            {
                "name": "name",
                "type": "type",
                "profile_id": "profileId",
                "addresses": "addresses",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Conversations/{conversation_id}/Participants",
            base=CONVERSATIONS_V2_BASE,
            body=body,
        )
        return {"orchestrator_participant": _clean(resp)}

    def _get_orchestrator_participant(self, params: dict, credentials: dict) -> dict:
        conversation_id = _sid(params, "conversation_id")
        participant_id = _sid(params, "participant_id")
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_id}/Participants/{participant_id}",
            base=CONVERSATIONS_V2_BASE,
        )
        return {"orchestrator_participant": _clean(resp)}

    def _update_orchestrator_participant(self, params: dict, credentials: dict) -> dict:
        conversation_id = _sid(params, "conversation_id")
        participant_id = _sid(params, "participant_id")
        body = _json_fields(
            params,
            {
                "name": "name",
                "type": "type",
                "profile_id": "profileId",
                "addresses": "addresses",
            },
        )
        _require_any(body, "update_orchestrator_participant")
        resp = self._request(
            credentials,
            "PUT",
            f"/Conversations/{conversation_id}/Participants/{participant_id}",
            base=CONVERSATIONS_V2_BASE,
            body=body,
        )
        return {"orchestrator_participant": _clean(resp)}

    def _list_orchestrator_communications(
        self, params: dict, credentials: dict
    ) -> dict:
        conversation_id = _sid(params, "conversation_id")
        query = _cursor_query(
            params, _fields(params, {"channel_id": "channelId"}), 1000
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_id}/Communications",
            base=CONVERSATIONS_V2_BASE,
            query=query,
        )
        return _cursor_result(resp, "communications", "orchestrator_communications")

    def _create_orchestrator_communication(
        self, params: dict, credentials: dict
    ) -> dict:
        conversation_id = _sid(params, "conversation_id")
        body = _json_fields(
            params,
            {
                "author": "author",
                "content": "content",
                "channel_id": "channelId",
                "resource_id": "resourceId",
                "recipients": "recipients",
                "occurred_at": "occurredAt",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Conversations/{conversation_id}/Communications",
            base=CONVERSATIONS_V2_BASE,
            body=body,
        )
        return {"orchestrator_communication": _clean(resp)}

    def _get_orchestrator_communication(self, params: dict, credentials: dict) -> dict:
        conversation_id = _sid(params, "conversation_id")
        communication_id = _sid(params, "communication_id")
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_id}/Communications/{communication_id}",
            base=CONVERSATIONS_V2_BASE,
        )
        return {"orchestrator_communication": _clean(resp)}

    def _get_orchestrator_operation(self, params: dict, credentials: dict) -> dict:
        operation_id = _sid(params, "operation_id")
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/Operations/{operation_id}",
            base=CONVERSATIONS_V2_BASE,
        )
        return {"orchestrator_operation": _clean(resp)}

    def _list_intelligence_v3_configurations(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _cursor_query(params, {}, 1000)
        resp = self._request(
            credentials,
            "GET",
            "/ControlPlane/Configurations",
            base=INTELLIGENCE_V3_BASE,
            query=query,
        )
        return _cursor_result(resp, "items", "intelligence_v3_configurations")

    def _create_intelligence_v3_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params,
            {
                "display_name": "displayName",
                "description": "description",
                "rules": "rules",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/ControlPlane/Configurations",
            base=INTELLIGENCE_V3_BASE,
            body=body,
        )
        return {"intelligence_v3_configuration": _clean(resp)}

    def _get_intelligence_v3_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        configuration_id = _sid(params, "configuration_id")
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/Configurations/{configuration_id}",
            base=INTELLIGENCE_V3_BASE,
        )
        return {"intelligence_v3_configuration": _clean(resp)}

    def _update_intelligence_v3_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        configuration_id = _sid(params, "configuration_id")
        body = _json_fields(
            params,
            {
                "display_name": "displayName",
                "description": "description",
                "rules": "rules",
            },
        )
        resp = self._request(
            credentials,
            "PUT",
            f"/ControlPlane/Configurations/{configuration_id}",
            base=INTELLIGENCE_V3_BASE,
            body=body,
        )
        return {"intelligence_v3_configuration": _clean(resp)}

    def _delete_intelligence_v3_configuration(
        self, params: dict, credentials: dict
    ) -> dict:
        configuration_id = _sid(params, "configuration_id")
        self._request(
            credentials,
            "DELETE",
            f"/ControlPlane/Configurations/{configuration_id}",
            base=INTELLIGENCE_V3_BASE,
        )
        return {"deleted": True}

    def _list_intelligence_v3_operators(self, params: dict, credentials: dict) -> dict:
        query = _cursor_query(params, {}, 1000)
        resp = self._request(
            credentials,
            "GET",
            "/ControlPlane/Operators",
            base=INTELLIGENCE_V3_BASE,
            query=query,
        )
        return _cursor_result(resp, "items", "intelligence_v3_operators")

    def _create_intelligence_v3_operator(self, params: dict, credentials: dict) -> dict:
        body = _json_fields(
            params,
            {
                "id": "id",
                "display_name": "displayName",
                "description": "description",
                "version": "version",
                "author": "author",
                "prompt": "prompt",
                "output_format": "outputFormat",
                "output_schema": "outputSchema",
                "training_examples": "trainingExamples",
                "context": "context",
                "parameters": "parameters",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/ControlPlane/Operators",
            base=INTELLIGENCE_V3_BASE,
            body=body,
        )
        return {"intelligence_v3_operator": _clean(resp)}

    def _get_intelligence_v3_operator(self, params: dict, credentials: dict) -> dict:
        operator_id = _sid(params, "operator_id")
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/Operators/{operator_id}",
            base=INTELLIGENCE_V3_BASE,
        )
        return {"intelligence_v3_operator": _clean(resp)}

    def _update_intelligence_v3_operator(self, params: dict, credentials: dict) -> dict:
        operator_id = _sid(params, "operator_id")
        body = _json_fields(
            params,
            {
                "id": "id",
                "display_name": "displayName",
                "description": "description",
                "version": "version",
                "author": "author",
                "prompt": "prompt",
                "output_format": "outputFormat",
                "output_schema": "outputSchema",
                "training_examples": "trainingExamples",
                "context": "context",
                "parameters": "parameters",
            },
        )
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "PUT",
            f"/ControlPlane/Operators/{operator_id}",
            base=INTELLIGENCE_V3_BASE,
            body=body,
            headers=headers,
        )
        return {"intelligence_v3_operator": _clean(resp)}

    def _delete_intelligence_v3_operator(self, params: dict, credentials: dict) -> dict:
        operator_id = _sid(params, "operator_id")
        self._request(
            credentials,
            "DELETE",
            f"/ControlPlane/Operators/{operator_id}",
            base=INTELLIGENCE_V3_BASE,
        )
        return {"deleted": True}

    def _list_intelligence_v3_operator_versions(
        self, params: dict, credentials: dict
    ) -> dict:
        operator_id = _sid(params, "operator_id")
        query = _cursor_query(params, {}, 1000)
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/Operators/{operator_id}/Versions",
            base=INTELLIGENCE_V3_BASE,
            query=query,
        )
        return _cursor_result(resp, "items", "intelligence_v3_operator_versions")

    def _get_intelligence_v3_operator_version(
        self, params: dict, credentials: dict
    ) -> dict:
        operator_id = _sid(params, "operator_id")
        version = _segment(params, "version")
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/Operators/{operator_id}/Versions/{version}",
            base=INTELLIGENCE_V3_BASE,
        )
        return {"intelligence_v3_operator_version": _clean(resp)}

    def _list_intelligence_v3_operator_results(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _cursor_query(
            params,
            _fields(
                params,
                {
                    "conversation_id": "conversationId",
                    "intelligence_configuration_id": "intelligenceConfigurationId",
                    "operator_id": "operatorId",
                },
            ),
            1000,
        )
        resp = self._request(
            credentials,
            "GET",
            "/OperatorResults",
            base=INTELLIGENCE_V3_BASE,
            query=query,
        )
        return _cursor_result(resp, "items", "intelligence_v3_operator_results")

    def _get_intelligence_v3_operator_result(
        self, params: dict, credentials: dict
    ) -> dict:
        operator_result_id = _sid(params, "operator_result_id")
        resp = self._request(
            credentials,
            "GET",
            f"/OperatorResults/{operator_result_id}",
            base=INTELLIGENCE_V3_BASE,
        )
        return {"intelligence_v3_operator_result": _clean(resp)}

    def _delete_intelligence_v3_operator_result(
        self, params: dict, credentials: dict
    ) -> dict:
        operator_result_id = _sid(params, "operator_result_id")
        self._request(
            credentials,
            "DELETE",
            f"/OperatorResults/{operator_result_id}",
            base=INTELLIGENCE_V3_BASE,
        )
        return {"deleted": True}

    def _list_intelligence_v3_conversations(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _cursor_query(
            params,
            _fields(
                params,
                {
                    "created_at_before": "createdAtBefore",
                    "created_at_after": "createdAtAfter",
                    "status": "status",
                    "channel_id": "channelId",
                    "channels": "channels",
                    "conversation_configuration_id": "conversationConfigurationId",
                    "intelligence_configuration_ids": "intelligenceConfigurationIds",
                    "operator_ids": "operatorIds",
                },
            ),
            1000,
        )
        resp = self._request(
            credentials, "GET", "/Conversations", base=INTELLIGENCE_V3_BASE, query=query
        )
        return _cursor_result(resp, "items", "intelligence_v3_conversations")

    def _get_intelligence_v3_conversation(
        self, params: dict, credentials: dict
    ) -> dict:
        conversation_id = _sid(params, "conversation_id")
        resp = self._request(
            credentials,
            "GET",
            f"/Conversations/{conversation_id}",
            base=INTELLIGENCE_V3_BASE,
        )
        return {"intelligence_v3_conversation": _clean(resp)}

    def _create_intelligence_v3_rule_execution(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params,
            {
                "intelligence_configuration_id": "intelligenceConfigurationId",
                "rule_id": "ruleId",
                "conversation_id": "conversationId",
                "rule": "rule",
            },
        )
        resp = self._request(
            credentials, "POST", "/RuleExecutions", base=INTELLIGENCE_V3_BASE, body=body
        )
        return {"intelligence_v3_rule_execution": _clean(resp)}

    def _get_insights_query_results(self, params: dict, credentials: dict) -> dict:
        query = _fields(params, {"page_token": "pageToken"})
        resp = self._request(
            credentials,
            "GET",
            "/InsightsDomains/Conversations/Query",
            base=INSIGHTS_V3_BASE,
            query=query,
        )
        return {"insights_query_results": _clean(resp)}

    def _create_insights_query_results(self, params: dict, credentials: dict) -> dict:
        query = _fields(params, {"page_size": "pageSize"})
        body = _json_fields(params, {"domain": "domain", "query": "query"})
        resp = self._request(
            credentials,
            "POST",
            "/InsightsDomains/Conversations/Query",
            base=INSIGHTS_V3_BASE,
            query=query,
            body=body,
        )
        return {"insights_query_results": _clean(resp)}

    def _get_insights_metadata(self, params: dict, credentials: dict) -> dict:
        resp = self._request(
            credentials,
            "GET",
            "/InsightsDomains/Conversations/Metadata",
            base=INSIGHTS_V3_BASE,
        )
        return {"insights_metadata": _clean(resp)}

    def _list_insights_query_jobs(self, params: dict, credentials: dict) -> dict:
        query = _cursor_query(params, _fields(params, {"status": "status"}), 1000)
        resp = self._request(
            credentials,
            "GET",
            "/InsightsDomains/Conversations/QueryJobs",
            base=INSIGHTS_V3_BASE,
            query=query,
        )
        return _cursor_result(resp, "items", "insights_query_jobs")

    def _create_insights_query_job(self, params: dict, credentials: dict) -> dict:
        body = _json_fields(params, {"domain": "domain", "query": "query"})
        headers = _fields(params, {"idempotency_key": "Idempotency-Key"})
        resp = self._request(
            credentials,
            "POST",
            "/InsightsDomains/Conversations/QueryJobs",
            base=INSIGHTS_V3_BASE,
            body=body,
            headers=headers,
        )
        return {"insights_query_job": _clean(resp)}

    def _get_insights_query_job_status(self, params: dict, credentials: dict) -> dict:
        operation_id = _sid(params, "operation_id")
        resp = self._request(
            credentials,
            "GET",
            f"/InsightsDomains/Conversations/QueryJobs/{operation_id}",
            base=INSIGHTS_V3_BASE,
        )
        return {"insights_query_job_status": _clean(resp)}

    def _get_insights_query_job_results(self, params: dict, credentials: dict) -> dict:
        operation_id = _sid(params, "operation_id")
        query = _fields(params, {"page_size": "pageSize", "page_token": "pageToken"})
        resp = self._request(
            credentials,
            "GET",
            f"/InsightsDomains/Conversations/QueryJobs/{operation_id}/Results",
            base=INSIGHTS_V3_BASE,
            query=query,
        )
        return {"insights_query_job_results": _clean(resp)}

    def _list_insights_custom_field_mappings(
        self, params: dict, credentials: dict
    ) -> dict:
        query = _cursor_query(params, {}, 1000)
        resp = self._request(
            credentials,
            "GET",
            "/ControlPlane/ConversationInsights/CustomFieldMappings",
            base=INSIGHTS_V3_BASE,
            query=query,
        )
        return _cursor_result(resp, "items", "insights_custom_field_mappings")

    def _create_insights_custom_field_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        body = _json_fields(
            params,
            {
                "category": "category",
                "name": "name",
                "description": "description",
                "entity_metadata": "entityMetadata",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            "/ControlPlane/ConversationInsights/CustomFieldMappings",
            base=INSIGHTS_V3_BASE,
            body=body,
        )
        return {"insights_custom_field_mapping": _clean(resp)}

    def _get_insights_custom_field_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        mapping_id = _sid(params, "mapping_id")
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/ConversationInsights/CustomFieldMappings/{mapping_id}",
            base=INSIGHTS_V3_BASE,
        )
        return {"insights_custom_field_mapping": _clean(resp)}

    def _patch_insights_custom_field_mapping(
        self, params: dict, credentials: dict
    ) -> dict:
        mapping_id = _sid(params, "mapping_id")
        body = _json_fields(params, {"entity_metadata": "entityMetadata"})
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "PATCH",
            f"/ControlPlane/ConversationInsights/CustomFieldMappings/{mapping_id}",
            base=INSIGHTS_V3_BASE,
            body=body,
            headers=headers,
        )
        return {"insights_custom_field_mapping": _clean(resp)}

    def _get_insights_custom_field_mapping_capacity(
        self, params: dict, credentials: dict
    ) -> dict:
        resp = self._request(
            credentials,
            "GET",
            "/ControlPlane/ConversationInsights/CustomFieldMappingsCapacity",
            base=INSIGHTS_V3_BASE,
        )
        return {"insights_custom_field_mapping_capacity": _clean(resp)}

    def _list_knowledge_sources(self, params: dict, credentials: dict) -> dict:
        kb_id = _sid(params, "kb_id")
        query = _cursor_query(params, _fields(params, {"page": "page"}), 1000)
        resp = self._request(
            credentials,
            "GET",
            f"/KnowledgeBases/{kb_id}/Knowledge",
            base=KNOWLEDGE_V2_BASE,
            query=query,
        )
        return _cursor_result(resp, "knowledge", "knowledge_sources")

    def _create_knowledge_source(self, params: dict, credentials: dict) -> dict:
        kb_id = _sid(params, "kb_id")
        body = _json_fields(
            params, {"name": "name", "description": "description", "source": "source"}
        )
        resp = self._request(
            credentials,
            "POST",
            f"/KnowledgeBases/{kb_id}/Knowledge",
            base=KNOWLEDGE_V2_BASE,
            body=body,
        )
        return {"knowledge_source": _clean(resp)}

    def _search_knowledge_base(self, params: dict, credentials: dict) -> dict:
        kb_id = _sid(params, "kb_id")
        body = _json_fields(
            params, {"query": "query", "top": "top", "knowledge_ids": "knowledgeIds"}
        )
        resp = self._request(
            credentials,
            "POST",
            f"/KnowledgeBases/{kb_id}/Search",
            base=KNOWLEDGE_V2_BASE,
            body=body,
        )
        return {"results": _clean(resp)}

    def _get_knowledge_source(self, params: dict, credentials: dict) -> dict:
        kb_id = _sid(params, "kb_id")
        knowledge_id = _sid(params, "knowledge_id")
        resp = self._request(
            credentials,
            "GET",
            f"/KnowledgeBases/{kb_id}/Knowledge/{knowledge_id}",
            base=KNOWLEDGE_V2_BASE,
        )
        return {"knowledge_source": _clean(resp)}

    def _update_knowledge_source(self, params: dict, credentials: dict) -> dict:
        kb_id = _sid(params, "kb_id")
        knowledge_id = _sid(params, "knowledge_id")
        query = _fields(params, {"refresh": "refresh"})
        body = _json_fields(
            params, {"name": "name", "description": "description", "source": "source"}
        )
        resp = self._request(
            credentials,
            "PATCH",
            f"/KnowledgeBases/{kb_id}/Knowledge/{knowledge_id}",
            base=KNOWLEDGE_V2_BASE,
            query=query,
            body=body,
        )
        return {"knowledge_source": _clean(resp)}

    def _delete_knowledge_source(self, params: dict, credentials: dict) -> dict:
        kb_id = _sid(params, "kb_id")
        knowledge_id = _sid(params, "knowledge_id")
        self._request(
            credentials,
            "DELETE",
            f"/KnowledgeBases/{kb_id}/Knowledge/{knowledge_id}",
            base=KNOWLEDGE_V2_BASE,
        )
        return {"deleted": True}

    def _list_knowledge_chunks(self, params: dict, credentials: dict) -> dict:
        kb_id = _sid(params, "kb_id")
        knowledge_id = _sid(params, "knowledge_id")
        query = _cursor_query(params, {}, 1000)
        resp = self._request(
            credentials,
            "GET",
            f"/KnowledgeBases/{kb_id}/Knowledge/{knowledge_id}/Chunks",
            base=KNOWLEDGE_V2_BASE,
            query=query,
        )
        return _cursor_result(resp, "chunks", "knowledge_chunks")

    def _list_knowledge_bases(self, params: dict, credentials: dict) -> dict:
        query = _cursor_query(params, _fields(params, {"order_by": "orderBy"}), 100)
        resp = self._request(
            credentials,
            "GET",
            "/ControlPlane/KnowledgeBases",
            base=KNOWLEDGE_V2_BASE,
            query=query,
        )
        return _cursor_result(resp, "knowledgeBases", "knowledge_bases")

    def _create_knowledge_base(self, params: dict, credentials: dict) -> dict:
        body = _json_fields(
            params, {"display_name": "displayName", "description": "description"}
        )
        resp = self._request(
            credentials,
            "POST",
            "/ControlPlane/KnowledgeBases",
            base=KNOWLEDGE_V2_BASE,
            body=body,
        )
        return {"knowledge_base": _clean(resp)}

    def _get_knowledge_base(self, params: dict, credentials: dict) -> dict:
        kb_id = _sid(params, "kb_id")
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/KnowledgeBases/{kb_id}",
            base=KNOWLEDGE_V2_BASE,
        )
        return {"knowledge_base": _clean(resp)}

    def _update_knowledge_base(self, params: dict, credentials: dict) -> dict:
        kb_id = _sid(params, "kb_id")
        body = _json_fields(
            params, {"display_name": "displayName", "description": "description"}
        )
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "PATCH",
            f"/ControlPlane/KnowledgeBases/{kb_id}",
            base=KNOWLEDGE_V2_BASE,
            body=body,
            headers=headers,
        )
        return {"knowledge_base": _clean(resp)}

    def _delete_knowledge_base(self, params: dict, credentials: dict) -> dict:
        kb_id = _sid(params, "kb_id")
        self._request(
            credentials,
            "DELETE",
            f"/ControlPlane/KnowledgeBases/{kb_id}",
            base=KNOWLEDGE_V2_BASE,
        )
        return {"deleted": True}

    def _get_knowledge_operation(self, params: dict, credentials: dict) -> dict:
        operation_id = _sid(params, "operation_id")
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/Operations/{operation_id}",
            base=KNOWLEDGE_V2_BASE,
        )
        return {"knowledge_operation": _clean(resp)}

    def _get_memory_profile(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        query = _fields(params, {"trait_groups": "traitGroups"})
        resp = self._request(
            credentials,
            "GET",
            f"/Stores/{store_id}/Profiles/{profile_id}",
            base=MEMORY_V1_BASE,
            query=query,
        )
        return {"memory_profile": _clean(resp)}

    def _patch_memory_profile_traits(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        body = _json_fields(params, {"traits": "traits"})
        resp = self._request(
            credentials,
            "PATCH",
            f"/Stores/{store_id}/Profiles/{profile_id}",
            base=MEMORY_V1_BASE,
            body=body,
        )
        return {"memory_profile_traits": _clean(resp)}

    def _delete_memory_profile(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        self._request(
            credentials,
            "DELETE",
            f"/Stores/{store_id}/Profiles/{profile_id}",
            base=MEMORY_V1_BASE,
        )
        return {"deleted": True}

    def _lookup_memory_profiles(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        body = _json_fields(params, {"id_type": "idType", "value": "value"})
        resp = self._request(
            credentials,
            "POST",
            f"/Stores/{store_id}/Profiles/Lookup",
            base=MEMORY_V1_BASE,
            body=body,
        )
        return {"profiles": _clean(resp)}

    def _list_memory_profile_identifiers(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        resp = self._request(
            credentials,
            "GET",
            f"/Stores/{store_id}/Profiles/{profile_id}/Identifiers",
            base=MEMORY_V1_BASE,
        )
        return _list_result(resp, "identifiers", "memory_profile_identifiers")

    def _create_memory_profile_identifier(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        body = _json_fields(params, {"id_type": "idType", "value": "value"})
        resp = self._request(
            credentials,
            "POST",
            f"/Stores/{store_id}/Profiles/{profile_id}/Identifiers",
            base=MEMORY_V1_BASE,
            body=body,
        )
        return {"memory_profile_identifier": _clean(resp)}

    def _get_memory_profile_identifier(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        identifier_type = _segment(params, "identifier_type")
        resp = self._request(
            credentials,
            "GET",
            f"/Stores/{store_id}/Profiles/{profile_id}/Identifiers/{identifier_type}",
            base=MEMORY_V1_BASE,
        )
        return {"memory_profile_identifier": _clean(resp)}

    def _patch_memory_profile_identifier(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        identifier_type = _segment(params, "identifier_type")
        body = _json_fields(
            params,
            {"id_type": "idType", "old_value": "oldValue", "new_value": "newValue"},
        )
        resp = self._request(
            credentials,
            "PATCH",
            f"/Stores/{store_id}/Profiles/{profile_id}/Identifiers/{identifier_type}",
            base=MEMORY_V1_BASE,
            body=body,
        )
        return {"memory_profile_identifier": _clean(resp)}

    def _delete_memory_profile_identifier(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        identifier_type = _segment(params, "identifier_type")
        query = _fields(params, {"remove_all": "removeAll"})
        self._request(
            credentials,
            "DELETE",
            f"/Stores/{store_id}/Profiles/{profile_id}/Identifiers/{identifier_type}",
            base=MEMORY_V1_BASE,
            query=query,
        )
        return {"deleted": True}

    def _recall_memory_profile(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        body = _json_fields(
            params,
            {
                "conversation_id": "conversationId",
                "query": "query",
                "begin_date": "beginDate",
                "end_date": "endDate",
                "communications_limit": "communicationsLimit",
                "observations_limit": "observationsLimit",
                "summaries_limit": "summariesLimit",
                "relevance_threshold": "relevanceThreshold",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Stores/{store_id}/Profiles/{profile_id}/Recall",
            base=MEMORY_V1_BASE,
            body=body,
        )
        return {"memory": _clean(resp)}

    def _list_memory_profile_observations(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        query = _cursor_query(
            params,
            _fields(
                params,
                {
                    "order_by": "orderBy",
                    "source": "source",
                    "created_after": "createdAfter",
                    "created_before": "createdBefore",
                    "conversation_id": "conversationId",
                },
            ),
            1000,
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Stores/{store_id}/Profiles/{profile_id}/Observations",
            base=MEMORY_V1_BASE,
            query=query,
        )
        return _cursor_result(resp, "observations", "memory_profile_observations")

    def _create_memory_profile_observation(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        body = _json_fields(params, {"observations": "observations"})
        resp = self._request(
            credentials,
            "POST",
            f"/Stores/{store_id}/Profiles/{profile_id}/Observations",
            base=MEMORY_V1_BASE,
            body=body,
        )
        return {"memory_profile_observation": _clean(resp)}

    def _get_memory_profile_observation(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        observation_id = _sid(params, "observation_id")
        resp = self._request(
            credentials,
            "GET",
            f"/Stores/{store_id}/Profiles/{profile_id}/Observations/{observation_id}",
            base=MEMORY_V1_BASE,
        )
        return {"memory_profile_observation": _clean(resp)}

    def _patch_memory_profile_observation(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        observation_id = _sid(params, "observation_id")
        body = _json_fields(
            params,
            {
                "content": "content",
                "occurred_at": "occurredAt",
                "source": "source",
                "conversation_ids": "conversationIds",
            },
        )
        resp = self._request(
            credentials,
            "PATCH",
            f"/Stores/{store_id}/Profiles/{profile_id}/Observations/{observation_id}",
            base=MEMORY_V1_BASE,
            body=body,
        )
        return {"memory_profile_observation": _clean(resp)}

    def _delete_memory_profile_observation(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        observation_id = _sid(params, "observation_id")
        self._request(
            credentials,
            "DELETE",
            f"/Stores/{store_id}/Profiles/{profile_id}/Observations/{observation_id}",
            base=MEMORY_V1_BASE,
        )
        return {"deleted": True}

    def _list_memory_observation_revisions(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        observation_id = _sid(params, "observation_id")
        query = _cursor_query(params, {}, 1000)
        resp = self._request(
            credentials,
            "GET",
            f"/Stores/{store_id}/Profiles/{profile_id}/Observations/{observation_id}/Revisions",
            base=MEMORY_V1_BASE,
            query=query,
        )
        return _cursor_result(resp, "revisions", "memory_observation_revisions")

    def _list_memory_profile_conversation_summaries(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        query = _cursor_query(
            params, _fields(params, {"conversation_id": "conversationId"}), 1000
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Stores/{store_id}/Profiles/{profile_id}/ConversationSummaries",
            base=MEMORY_V1_BASE,
            query=query,
        )
        return _cursor_result(
            resp, "summaries", "memory_profile_conversation_summaries"
        )

    def _create_memory_profile_conversation_summary(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        body = _json_fields(params, {"summaries": "summaries"})
        resp = self._request(
            credentials,
            "POST",
            f"/Stores/{store_id}/Profiles/{profile_id}/ConversationSummaries",
            base=MEMORY_V1_BASE,
            body=body,
        )
        return {"memory_profile_conversation_summary": _clean(resp)}

    def _list_memory_profiles(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        query = _cursor_query(params, _fields(params, {"order_by": "orderBy"}), 1000)
        resp = self._request(
            credentials,
            "GET",
            f"/Stores/{store_id}/Profiles",
            base=MEMORY_V1_BASE,
            query=query,
        )
        return _cursor_result(resp, "profiles", "memory_profiles")

    def _create_memory_profile(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        body = _json_fields(params, {"traits": "traits"})
        resp = self._request(
            credentials,
            "POST",
            f"/Stores/{store_id}/Profiles",
            base=MEMORY_V1_BASE,
            body=body,
        )
        return {"memory_profile": _clean(resp)}

    def _upsert_memory_profiles(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        body = _json_fields(params, {"profiles": "profiles"})
        _require_any(body, "upsert_memory_profiles")
        resp = self._request(
            credentials,
            "PUT",
            f"/Stores/{store_id}/Profiles/Bulk",
            base=MEMORY_V1_BASE,
            body=body,
        )
        return {"operation": _clean(resp)}

    def _list_memory_profile_traits(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        query = _cursor_query(
            params,
            _fields(params, {"order_by": "orderBy", "trait_groups": "traitGroups"}),
            1000,
        )
        resp = self._request(
            credentials,
            "GET",
            f"/Stores/{store_id}/Profiles/{profile_id}/Traits",
            base=MEMORY_V1_BASE,
            query=query,
        )
        return _cursor_result(resp, "traits", "memory_profile_traits")

    def _list_memory_stores(self, params: dict, credentials: dict) -> dict:
        query = _cursor_query(params, _fields(params, {"order_by": "orderBy"}), 100)
        resp = self._request(
            credentials, "GET", "/ControlPlane/Stores", base=MEMORY_V1_BASE, query=query
        )
        return _cursor_result(resp, "stores", "memory_stores")

    def _create_memory_store(self, params: dict, credentials: dict) -> dict:
        body = _json_fields(
            params, {"display_name": "displayName", "description": "description"}
        )
        resp = self._request(
            credentials, "POST", "/ControlPlane/Stores", base=MEMORY_V1_BASE, body=body
        )
        return {"memory_store": _clean(resp)}

    def _get_memory_store(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        resp = self._request(
            credentials, "GET", f"/ControlPlane/Stores/{store_id}", base=MEMORY_V1_BASE
        )
        return {"memory_store": _clean(resp)}

    def _patch_memory_store(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        body = _json_fields(
            params, {"display_name": "displayName", "description": "description"}
        )
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "PATCH",
            f"/ControlPlane/Stores/{store_id}",
            base=MEMORY_V1_BASE,
            body=body,
            headers=headers,
        )
        return {"memory_store": _clean(resp)}

    def _delete_memory_store(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        self._request(
            credentials,
            "DELETE",
            f"/ControlPlane/Stores/{store_id}",
            base=MEMORY_V1_BASE,
        )
        return {"deleted": True}

    def _get_memory_identity_resolution_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = _sid(params, "store_id")
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/Stores/{store_id}/IdentityResolutionSettings",
            base=MEMORY_V1_BASE,
        )
        return {"memory_identity_resolution_settings": _clean(resp)}

    def _update_memory_identity_resolution_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = _sid(params, "store_id")
        body = _json_fields(
            params,
            {
                "identifier_configs": "identifierConfigs",
                "matching_rules": "matchingRules",
            },
        )
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "PUT",
            f"/ControlPlane/Stores/{store_id}/IdentityResolutionSettings",
            base=MEMORY_V1_BASE,
            body=body,
            headers=headers,
        )
        return {"memory_identity_resolution_settings": _clean(resp)}

    def _list_memory_trait_groups(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        query = _cursor_query(
            params,
            _fields(params, {"include_traits": "includeTraits", "order_by": "orderBy"}),
            100,
        )
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/Stores/{store_id}/TraitGroups",
            base=MEMORY_V1_BASE,
            query=query,
        )
        return _cursor_result(resp, "traitGroups", "memory_trait_groups")

    def _create_memory_trait_group(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        body = _json_fields(
            params,
            {
                "display_name": "displayName",
                "description": "description",
                "traits": "traits",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/ControlPlane/Stores/{store_id}/TraitGroups",
            base=MEMORY_V1_BASE,
            body=body,
        )
        return {"memory_trait_group": _clean(resp)}

    def _get_memory_trait_group(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        trait_group_name = _segment(params, "trait_group_name")
        query = _fields(
            params,
            {
                "include_traits": "includeTraits",
                "page_size": "pageSize",
                "page_token": "pageToken",
                "order_by": "orderBy",
            },
        )
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/Stores/{store_id}/TraitGroups/{trait_group_name}",
            base=MEMORY_V1_BASE,
            query=query,
        )
        return {"memory_trait_group": _clean(resp)}

    def _patch_memory_trait_group(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        trait_group_name = _segment(params, "trait_group_name")
        body = _json_fields(params, {"description": "description", "traits": "traits"})
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "PATCH",
            f"/ControlPlane/Stores/{store_id}/TraitGroups/{trait_group_name}",
            base=MEMORY_V1_BASE,
            body=body,
            headers=headers,
        )
        return {"memory_trait_group": _clean(resp)}

    def _delete_memory_trait_group(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        trait_group_name = _segment(params, "trait_group_name")
        self._request(
            credentials,
            "DELETE",
            f"/ControlPlane/Stores/{store_id}/TraitGroups/{trait_group_name}",
            base=MEMORY_V1_BASE,
        )
        return {"deleted": True}

    def _list_memory_data_mappings(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        query = _cursor_query(
            params, _fields(params, {"order_by": "orderBy", "type": "type"}), 100
        )
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/Stores/{store_id}/DataMappings",
            base=MEMORY_V1_BASE,
            query=query,
        )
        return _cursor_result(resp, "dataMappings", "memory_data_mappings")

    def _create_memory_data_mapping(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        body = _json_fields(
            params,
            {
                "display_name": "displayName",
                "description": "description",
                "is_enabled": "isEnabled",
                "mapping_to": "mappingTo",
                "mapping_from": "mappingFrom",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/ControlPlane/Stores/{store_id}/DataMappings",
            base=MEMORY_V1_BASE,
            body=body,
        )
        return {"memory_data_mapping": _clean(resp)}

    def _get_memory_data_mapping(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        data_mapping_id = _sid(params, "data_mapping_id")
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/Stores/{store_id}/DataMappings/{data_mapping_id}",
            base=MEMORY_V1_BASE,
        )
        return {"memory_data_mapping": _clean(resp)}

    def _patch_memory_data_mapping(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        data_mapping_id = _sid(params, "data_mapping_id")
        body = _json_fields(
            params,
            {
                "display_name": "displayName",
                "description": "description",
                "is_enabled": "isEnabled",
                "mapping_to": "mappingTo",
            },
        )
        headers = _fields(params, {"if_match": "If-Match"})
        resp = self._request(
            credentials,
            "PATCH",
            f"/ControlPlane/Stores/{store_id}/DataMappings/{data_mapping_id}",
            base=MEMORY_V1_BASE,
            body=body,
            headers=headers,
        )
        return {"memory_data_mapping": _clean(resp)}

    def _delete_memory_data_mapping(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        data_mapping_id = _sid(params, "data_mapping_id")
        self._request(
            credentials,
            "DELETE",
            f"/ControlPlane/Stores/{store_id}/DataMappings/{data_mapping_id}",
            base=MEMORY_V1_BASE,
        )
        return {"deleted": True}

    def _get_memory_profile_conversation_summary(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        summary_id = _sid(params, "summary_id")
        resp = self._request(
            credentials,
            "GET",
            f"/Stores/{store_id}/Profiles/{profile_id}/ConversationSummaries/{summary_id}",
            base=MEMORY_V1_BASE,
        )
        return {"memory_profile_conversation_summary": _clean(resp)}

    def _patch_memory_profile_conversation_summary(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        summary_id = _sid(params, "summary_id")
        body = _json_fields(
            params,
            {
                "source": "source",
                "content": "content",
                "occurred_at": "occurredAt",
                "conversation_id": "conversationId",
            },
        )
        resp = self._request(
            credentials,
            "PATCH",
            f"/Stores/{store_id}/Profiles/{profile_id}/ConversationSummaries/{summary_id}",
            base=MEMORY_V1_BASE,
            body=body,
        )
        return {"memory_profile_conversation_summary": _clean(resp)}

    def _delete_memory_profile_conversation_summary(
        self, params: dict, credentials: dict
    ) -> dict:
        store_id = _sid(params, "store_id")
        profile_id = _sid(params, "profile_id")
        summary_id = _sid(params, "summary_id")
        self._request(
            credentials,
            "DELETE",
            f"/Stores/{store_id}/Profiles/{profile_id}/ConversationSummaries/{summary_id}",
            base=MEMORY_V1_BASE,
        )
        return {"deleted": True}

    def _list_memory_profile_imports(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        query = _cursor_query(params, _fields(params, {"order_by": "orderBy"}), 1000)
        resp = self._request(
            credentials,
            "GET",
            f"/Stores/{store_id}/Profiles/Imports",
            base=MEMORY_V1_BASE,
            query=query,
        )
        return _cursor_result(resp, "imports", "memory_profile_imports")

    def _create_memory_profile_import(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        body = _json_fields(
            params,
            {
                "filename": "filename",
                "file_size": "fileSize",
                "column_mappings": "columnMappings",
            },
        )
        resp = self._request(
            credentials,
            "POST",
            f"/Stores/{store_id}/Profiles/Imports",
            base=MEMORY_V1_BASE,
            body=body,
        )
        return {"memory_profile_import": _clean(resp)}

    def _get_memory_profile_import(self, params: dict, credentials: dict) -> dict:
        store_id = _sid(params, "store_id")
        import_id = _sid(params, "import_id")
        resp = self._request(
            credentials,
            "GET",
            f"/Stores/{store_id}/Profiles/Imports/{import_id}",
            base=MEMORY_V1_BASE,
        )
        return {"memory_profile_import": _clean(resp)}

    def _get_memory_operation(self, params: dict, credentials: dict) -> dict:
        operation_id = _sid(params, "operation_id")
        resp = self._request(
            credentials,
            "GET",
            f"/ControlPlane/Operations/{operation_id}",
            base=MEMORY_V1_BASE,
        )
        return {"memory_operation": _clean(resp)}


# ---- Module helpers ---------------------------------------------------------

_SCHEDULE_FIELDS = {
    "send_at": "SendAt",
    "schedule_type": "ScheduleType",
    "shorten_urls": "ShortenUrls",
}


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _sid(params: dict, name: str) -> str:
    """Return a Twilio SID or resource name that is safe to put in a URL path."""
    value = str(_required(params, name)).strip()
    if not _SID_RE.match(value):
        raise ExecutionError(BAD_REQUEST, f"{name} has an invalid format")
    return value


def _segment(params: dict, name: str) -> str:
    """Return a free-text path segment (identity, phone number), URL-escaped."""
    value = str(_required(params, name)).strip()
    if value in (".", ".."):
        raise ExecutionError(BAD_REQUEST, f"{name} has an invalid format")
    return quote(value, safe="+")


def _account_sid(credentials: dict) -> str:
    sid = str(credentials.get("account_sid") or "").strip()
    if not sid:
        raise ExecutionError(BAD_REQUEST, "missing account_sid in credentials")
    if not _SID_RE.match(sid):
        raise ExecutionError(BAD_REQUEST, "account_sid has an invalid format")
    return sid


def _form_value(value: Any) -> Any:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return [_form_value(v) for v in value]
    if isinstance(value, dict):
        return json.dumps(value)
    return str(value)


def _fields(params: dict, mapping: dict[str, str]) -> dict[str, Any]:
    """Map snake_case params onto Twilio's form or query keys."""
    out: dict[str, Any] = {}
    for name, key in mapping.items():
        value = params.get(name)
        if value is None or value == "" or value == []:
            continue
        out[key] = _form_value(value)
    return out


def _json_fields(params: dict, mapping: dict[str, str]) -> dict[str, Any]:
    return {
        key: params[name]
        for name, key in mapping.items()
        if params.get(name) is not None
    }


def _json_object(params: dict, name: str) -> dict:
    value = _required(params, name)
    if not isinstance(value, dict):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an object")
    return value


def _numbered_parameters(params: dict, name: str) -> dict[str, str]:
    value = params.get(name)
    if not value:
        return {}
    if not isinstance(value, dict) or len(value) > 99:
        raise ExecutionError(BAD_REQUEST, f"{name} must be an object of up to 99 pairs")
    out: dict[str, str] = {}
    for i, (key, val) in enumerate(value.items(), start=1):
        out[f"Parameter{i}.Name"] = str(key)
        out[f"Parameter{i}.Value"] = str(val)
    return out


def _require_any(fields: dict, action: str) -> None:
    if not fields:
        raise ExecutionError(
            BAD_REQUEST, f"{action} needs at least one field to change"
        )


def _require_one(params: dict, names: list[str]) -> None:
    if not any(params.get(n) not in (None, "") for n in names):
        raise ExecutionError(BAD_REQUEST, f"provide one of: {', '.join(names)}")


def _clean(resource: Any) -> Any:
    return scrub.drop(resource, ["subresource_uris", "links"])


def _account(resource: dict) -> dict:
    # auth_token: the account's primary credential, echoed by the Accounts resource
    return _clean(scrub.drop(resource, ["auth_token"]))


def _page_token(token: Any) -> str:
    """Accept a bare PageToken or a full next-page URL and return the token."""
    text = str(token)
    if "PageToken=" in text:
        return _next_token(text) or text
    return text


def _page_query(params: dict, query: dict, limit: int = 1000) -> dict:
    out = dict(query)
    out["PageSize"] = str(_clamp(params.get("page_size", min(50, limit)), 1, limit))
    if params.get("page_token"):
        out["PageToken"] = _page_token(params["page_token"])
    return out


def _next_token(url: str | None) -> str | None:
    if not url:
        return None
    values = parse_qs(urlsplit(url).query).get("PageToken")
    return values[0] if values else None


def _cursor_query(params: dict, query: dict, limit: int) -> dict:
    """Page query for the newer APIs that take camelCase pageSize/pageToken."""
    out = dict(query)
    size = params.get("page_size", min(50, limit))
    out["pageSize"] = str(_clamp(size, 1, limit))
    if params.get("page_token"):
        out["pageToken"] = str(params["page_token"])
    return out


def _cursor_result(resp: dict, key: str, out: str) -> dict:
    meta = resp.get("meta") or {}
    return {
        out: [_clean(item) for item in resp.get(key) or []],
        "next_page_token": meta.get("nextToken"),
    }


def _token_query(params: dict, query: dict, limit: int) -> dict:
    """Page query for the APIs that take Size/Token and return meta.next_token."""
    out = dict(query)
    out["Size"] = str(_clamp(params.get("page_size", min(50, limit)), 1, limit))
    if params.get("page_token"):
        out["Token"] = str(params["page_token"])
    return out


def _token_result(resp: dict, key: str, out: str) -> dict:
    meta = resp.get("meta") or {}
    return {
        out: [_clean(item) for item in resp.get(key) or []],
        "next_page_token": meta.get("next_token"),
    }


def _page_number_query(params: dict, query: dict, limit: int) -> dict:
    """Page query for the APIs that take a Page number and return has_next."""
    out = dict(query)
    out["PageSize"] = str(_clamp(params.get("page_size", min(50, limit)), 1, limit))
    if params.get("page") is not None:
        out["Page"] = str(max(0, int(params["page"])))
    return out


def _page_number_result(resp: dict, key: str, out: str) -> dict:
    return {
        out: [_clean(item) for item in resp.get(key) or []],
        "has_next": resp.get("has_next"),
        "current_page": resp.get("current_page"),
    }


def _list_result(resp: dict, key: str, out: str) -> dict:
    return {out: [_clean(item) for item in resp.get(key) or []]}


def _page_result(resp: dict, key: str, out: str) -> dict:
    meta = resp.get("meta") or {}
    next_url = resp.get("next_page_uri") or meta.get("next_page_url")
    return {
        out: [_clean(item) for item in resp.get(key) or []],
        "next_page_token": _next_token(next_url),
    }


def _clamp(value, low: int, high: int) -> int:
    n = int(value) if value is not None else low
    return max(low, min(n, high))


def _wa(addr: str) -> str:
    """Ensure a phone number has the whatsapp: prefix."""
    return addr if addr.startswith("whatsapp:") else f"whatsapp:{addr}"


def _strip_call(c: dict) -> dict:
    return {
        "sid": c.get("sid"),
        "account_sid": c.get("account_sid"),
        "to": c.get("to"),
        "from": c.get("from"),
        "status": c.get("status"),
        "direction": c.get("direction"),
        "duration": c.get("duration"),
        "price": c.get("price"),
        "price_unit": c.get("price_unit"),
        "start_time": c.get("start_time"),
        "end_time": c.get("end_time"),
        "date_created": c.get("date_created"),
        "date_updated": c.get("date_updated"),
        "answered_by": c.get("answered_by"),
        "forwarded_from": c.get("forwarded_from"),
        "caller_name": c.get("caller_name"),
        "uri": c.get("uri"),
    }


def _strip_usage(u: dict) -> dict:
    return {
        "category": u.get("category"),
        "description": u.get("description"),
        "count": u.get("count"),
        "count_unit": u.get("count_unit"),
        "usage": u.get("usage"),
        "usage_unit": u.get("usage_unit"),
        "price": u.get("price"),
        "price_unit": u.get("price_unit"),
        "start_date": u.get("start_date"),
        "end_date": u.get("end_date"),
        "uri": u.get("uri"),
    }


def _strip_message(m: dict) -> dict:
    return {
        "sid": m.get("sid"),
        "account_sid": m.get("account_sid"),
        "from": m.get("from"),
        "to": m.get("to"),
        "body": m.get("body"),
        "status": m.get("status"),
        "direction": m.get("direction"),
        "num_segments": m.get("num_segments"),
        "num_media": m.get("num_media"),
        "price": m.get("price"),
        "price_unit": m.get("price_unit"),
        "error_code": m.get("error_code"),
        "error_message": m.get("error_message"),
        "date_created": m.get("date_created"),
        "date_sent": m.get("date_sent"),
        "date_updated": m.get("date_updated"),
        "messaging_service_sid": m.get("messaging_service_sid"),
        "uri": m.get("uri"),
    }
