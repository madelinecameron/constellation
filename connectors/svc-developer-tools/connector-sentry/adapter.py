"""Sentry adapter — pure business logic for the Sentry REST API (v0).

Auth: ``Authorization: Bearer <auth_token>``. Credentials shape:
``{"auth_token": "<token>", "organization_slug": "<slug>"}``.

Provider docs: https://docs.sentry.io/api/

Pagination: Sentry uses cursor-based pagination via the RFC 5988 ``Link``
header. The adapter parses the ``rel="next"`` cursor and surfaces it as
``next_cursor`` so callers can paginate without parsing headers.
"""

import re
from typing import Optional
from urllib.parse import parse_qs, quote, urlparse

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    probe_verify,
    scrub,
)

BASE_URL = "https://sentry.io/api/0"

_ORGANIZATION_UPDATE_FIELDS = (
    "name",
    "slug",
    "defaultRole",
    "openMembership",
    "eventsMemberAdmin",
    "alertsMemberWrite",
    "attachmentsRole",
    "debugFilesRole",
    "require2FA",
    "allowSharedIssues",
    "enhancedPrivacy",
    "scrapeJavaScript",
    "storeCrashReports",
    "allowJoinRequests",
    "dataScrubber",
    "dataScrubberDefaults",
    "sensitiveFields",
    "safeFields",
    "scrubIPAddresses",
    "isEarlyAdopter",
    "hideAiFeatures",
    "cancelDeletion",
)

_PROJECT_UPDATE_FIELDS = (
    "name",
    "slug",
    "platform",
    "isBookmarked",
    "subjectPrefix",
    "subjectTemplate",
    "resolveAge",
    "highlightTags",
    "highlightContext",
    "defaultEnvironment",
    "verifySSL",
    "dataScrubber",
    "dataScrubberDefaults",
    "sensitiveFields",
    "safeFields",
    "scrubIPAddresses",
    "scrapeJavaScript",
    "allowedDomains",
    "storeCrashReports",
    "fingerprintingRules",
    "groupingEnhancements",
    "enableAutoReleaseCreation",
    "digestsMinDelay",
    "digestsMaxDelay",
    "autofixAutomationTuning",
    "seerScannerAutomation",
)

_DASHBOARD_FIELDS = (
    "title",
    "widgets",
    "projects",
    "environment",
    "period",
    "start",
    "end",
    "filters",
    "utc",
)

_SAVED_QUERY_FIELDS = (
    "name",
    "queryDataset",
    "fields",
    "query",
    "orderby",
    "projects",
    "environment",
    "range",
    "start",
    "end",
    "yAxis",
    "display",
    "topEvents",
    "interval",
)

_CODE_MAPPING_FIELDS = (
    "project_id",
    "repository_id",
    "stack_root",
    "source_root",
    "default_branch",
)

_DETECTOR_FIELDS = (
    "name",
    "type",
    "data_sources",
    "config",
    "condition_group",
    "workflow_ids",
    "owner",
    "description",
    "enabled",
)

_WORKFLOW_FIELDS = (
    "name",
    "enabled",
    "detector_ids",
    "config",
    "environment",
    "triggers",
    "action_filters",
    "owner",
)

_NOTIFICATION_ACTION_FIELDS = (
    "trigger_type",
    "service_type",
    "integration_id",
    "target_identifier",
    "target_display",
    "projects",
)

_SYMBOL_SOURCE_FIELDS = (
    "type",
    "name",
    "layout",
    "filters",
    "url",
    "username",
    "password",
    "bucket",
    "region",
    "access_key",
    "secret_key",
    "prefix",
    "client_email",
    "private_key",
    "account",
    "container",
    "tenant_id",
    "client_id",
    "client_secret",
)

_SYMBOL_SOURCE_SECRETS = ("password", "secret_key", "private_key", "client_secret")

_FORWARDER_FIELDS = (
    "provider",
    "config",
    "is_enabled",
    "enroll_new_projects",
    "project_ids",
)

_FORWARDER_SECRETS = ("write_key", "secret_key", "token")
_INTEGRATION_SECRETS = ("configData", "configOrganization")
_SENTRY_APP_SECRETS = ("clientSecret", "webhookHeaders")

_SENTRY_APP_FIELDS = (
    "name",
    "scopes",
    "author",
    "events",
    "webhookUrl",
    "redirectUrl",
    "isAlertable",
    "overview",
    "verifyInstall",
    "allowedOrigins",
    "schema",
    "webhookHeaders",
)

_ISSUE_MUTATION_EXTRA_FIELDS = (
    "statusDetails",
    "substatus",
    "priority",
    "hasSeen",
    "inbox",
    "ignoreDuration",
    "ignoreCount",
    "ignoreWindow",
    "ignoreUserCount",
    "ignoreUserWindow",
)


def _seg(value) -> str:
    """Percent-encode one URL path segment and reject empty or dot segments."""
    text = "" if value is None else str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _pick(params: dict, *names: str) -> dict:
    return {n: params[n] for n in names if params.get(n) is not None}


def _page_size(params: dict, name: str = "per_page", default: int = 25) -> int:
    return max(1, min(int(params.get(name) or default), 100))


def _issue_summary(issue: dict) -> dict:
    return {
        "id": issue.get("id"),
        "shortId": issue.get("shortId"),
        "title": issue.get("title"),
        "culprit": issue.get("culprit"),
        "level": issue.get("level"),
        "status": issue.get("status"),
        "count": issue.get("count"),
        "userCount": issue.get("userCount"),
        "firstSeen": issue.get("firstSeen"),
        "lastSeen": issue.get("lastSeen"),
        "permalink": issue.get("permalink"),
        "project": (issue.get("project") or {}).get("slug"),
    }


def _scrub_forwarder(forwarder):
    # Destination credentials (Segment ``write_key``, SQS ``secret_key``, Splunk
    # ``token``) sit in ``config`` and in each project's ``overrides`` and
    # ``effectiveConfig``.
    if not isinstance(forwarder, dict):
        return forwarder
    cleaned = dict(forwarder)
    if isinstance(cleaned.get("config"), dict):
        cleaned["config"] = scrub.drop(cleaned["config"], _FORWARDER_SECRETS)
    if isinstance(cleaned.get("projectConfigs"), list):
        cleaned["projectConfigs"] = [
            _scrub_forwarder_project(pc) for pc in cleaned["projectConfigs"]
        ]
    return cleaned


def _scrub_forwarder_project(project_config):
    if not isinstance(project_config, dict):
        return project_config
    return {
        **project_config,
        **{
            field: scrub.drop(project_config[field], _FORWARDER_SECRETS)
            for field in ("overrides", "effectiveConfig")
            if isinstance(project_config.get(field), dict)
        },
    }


def _scrub_project_key(key):
    # Client key payloads carry the secret DSN half (``secret``, ``dsn.secret``).
    if not isinstance(key, dict):
        return key
    cleaned = scrub.drop(key, ["secret"])
    if isinstance(cleaned.get("dsn"), dict):
        cleaned["dsn"] = scrub.drop(cleaned["dsn"], ["secret"])
    return cleaned


class SentryAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url or BASE_URL
        self.http = HTTPClient(base_url=self.base_url, session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "sentry.get_organization", credentials, params={"detailed": "0"}
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "sentry.list_projects": self._list_projects,
            "sentry.list_teams": self._list_teams,
            "sentry.list_organization_members": self._list_organization_members,
            "sentry.list_issues": self._list_issues,
            "sentry.get_issue": self._get_issue,
            "sentry.list_issue_events": self._list_issue_events,
            "sentry.get_event": self._get_event,
            "sentry.update_issue": self._update_issue,
            "sentry.delete_issue": self._delete_issue,
            "sentry.add_issue_comment": self._add_issue_comment,
            "sentry.list_releases": self._list_releases,
            "sentry.get_release": self._get_release,
            "sentry.list_alert_rules": self._list_alert_rules,
            "sentry.list_environments": self._list_environments,
            "sentry.search_events": self._search_events,
            "sentry.list_release_deploys": self._list_release_deploys,
            "sentry.list_monitors": self._list_monitors,
            "sentry.list_dashboards": self._list_dashboards,
            "sentry.list_organizations": self._list_organizations,
            "sentry.get_organization": self._get_organization,
            "sentry.update_organization": self._update_organization,
            "sentry.resolve_short_id": self._resolve_short_id,
            "sentry.resolve_event_id": self._resolve_event_id,
            "sentry.get_organization_stats": self._get_organization_stats,
            "sentry.get_organization_stats_summary": (
                self._get_organization_stats_summary
            ),
            "sentry.list_repositories": self._list_repositories,
            "sentry.list_repository_commits": self._list_repository_commits,
            "sentry.list_organization_project_keys": (
                self._list_organization_project_keys
            ),
            "sentry.list_organization_environments": (
                self._list_organization_environments
            ),
            "sentry.list_relay_usage": self._list_relay_usage,
            "sentry.get_organization_member": self._get_organization_member,
            "sentry.add_organization_member": self._add_organization_member,
            "sentry.update_organization_member": self._update_organization_member,
            "sentry.delete_organization_member": self._delete_organization_member,
            "sentry.add_member_to_team": self._add_member_to_team,
            "sentry.update_member_team_role": self._update_member_team_role,
            "sentry.remove_member_from_team": self._remove_member_from_team,
            "sentry.get_team": self._get_team,
            "sentry.create_team": self._create_team,
            "sentry.update_team": self._update_team,
            "sentry.delete_team": self._delete_team,
            "sentry.list_team_members": self._list_team_members,
            "sentry.list_team_projects": self._list_team_projects,
            "sentry.list_user_teams": self._list_user_teams,
            "sentry.get_project": self._get_project,
            "sentry.create_project": self._create_project,
            "sentry.update_project": self._update_project,
            "sentry.delete_project": self._delete_project,
            "sentry.list_project_keys": self._list_project_keys,
            "sentry.get_project_key": self._get_project_key,
            "sentry.create_project_key": self._create_project_key,
            "sentry.update_project_key": self._update_project_key,
            "sentry.delete_project_key": self._delete_project_key,
            "sentry.list_project_members": self._list_project_members,
            "sentry.list_project_users": self._list_project_users,
            "sentry.list_project_teams": self._list_project_teams,
            "sentry.add_project_team": self._add_project_team,
            "sentry.remove_project_team": self._remove_project_team,
            "sentry.list_service_hooks": self._list_service_hooks,
            "sentry.get_service_hook": self._get_service_hook,
            "sentry.create_service_hook": self._create_service_hook,
            "sentry.update_service_hook": self._update_service_hook,
            "sentry.delete_service_hook": self._delete_service_hook,
            "sentry.list_project_filters": self._list_project_filters,
            "sentry.update_project_filter": self._update_project_filter,
            "sentry.get_project_ownership": self._get_project_ownership,
            "sentry.update_project_ownership": self._update_project_ownership,
            "sentry.get_project_environment": self._get_project_environment,
            "sentry.update_project_environment": self._update_project_environment,
            "sentry.list_user_feedback": self._list_user_feedback,
            "sentry.list_project_tag_values": self._list_project_tag_values,
            "sentry.list_project_debug_files": self._list_project_debug_files,
            "sentry.list_project_repositories": self._list_project_repositories,
            "sentry.list_project_releases": self._list_project_releases,
            "sentry.get_project_stats": self._get_project_stats,
            "sentry.list_organization_issues": self._list_organization_issues,
            "sentry.bulk_update_issues": self._bulk_update_issues,
            "sentry.bulk_delete_issues": self._bulk_delete_issues,
            "sentry.get_issue_event": self._get_issue_event,
            "sentry.list_issue_hashes": self._list_issue_hashes,
            "sentry.get_issue_tag": self._get_issue_tag,
            "sentry.list_issue_tag_values": self._list_issue_tag_values,
            "sentry.list_issue_external_issues": self._list_issue_external_issues,
            "sentry.get_issue_autofix": self._get_issue_autofix,
            "sentry.start_issue_autofix": self._start_issue_autofix,
            "sentry.list_project_events": self._list_project_events,
            "sentry.list_event_attachments": self._list_event_attachments,
            "sentry.get_event_attachment": self._get_event_attachment,
            "sentry.get_event_source_map_debug": self._get_event_source_map_debug,
            "sentry.create_release": self._create_release,
            "sentry.update_release": self._update_release,
            "sentry.delete_release": self._delete_release,
            "sentry.create_release_deploy": self._create_release_deploy,
            "sentry.list_release_commits": self._list_release_commits,
            "sentry.list_release_commit_files": self._list_release_commit_files,
            "sentry.list_release_files": self._list_release_files,
            "sentry.get_release_file": self._get_release_file,
            "sentry.update_release_file": self._update_release_file,
            "sentry.delete_release_file": self._delete_release_file,
            "sentry.list_release_threshold_statuses": (
                self._list_release_threshold_statuses
            ),
            "sentry.get_sessions": self._get_sessions,
            "sentry.get_release_setup_completion": self._get_release_setup_completion,
            "sentry.get_monitor": self._get_monitor,
            "sentry.create_monitor": self._create_monitor,
            "sentry.update_monitor": self._update_monitor,
            "sentry.delete_monitor": self._delete_monitor,
            "sentry.list_monitor_checkins": self._list_monitor_checkins,
            "sentry.get_dashboard": self._get_dashboard,
            "sentry.create_dashboard": self._create_dashboard,
            "sentry.update_dashboard": self._update_dashboard,
            "sentry.delete_dashboard": self._delete_dashboard,
            "sentry.list_saved_queries": self._list_saved_queries,
            "sentry.get_saved_query": self._get_saved_query,
            "sentry.create_saved_query": self._create_saved_query,
            "sentry.update_saved_query": self._update_saved_query,
            "sentry.delete_saved_query": self._delete_saved_query,
            "sentry.list_organization_tags": self._list_organization_tags,
            "sentry.get_trace": self._get_trace,
            "sentry.get_trace_meta": self._get_trace_meta,
            "sentry.get_events_timeseries": self._get_events_timeseries,
            "sentry.list_trace_item_attributes": self._list_trace_item_attributes,
            "sentry.list_replays": self._list_replays,
            "sentry.get_replay": self._get_replay,
            "sentry.get_replay_count": self._get_replay_count,
            "sentry.list_replay_selectors": self._list_replay_selectors,
            "sentry.list_replay_clicks": self._list_replay_clicks,
            "sentry.list_replay_viewers": self._list_replay_viewers,
            "sentry.delete_replay": self._delete_replay,
            "sentry.list_replay_deletion_jobs": self._list_replay_deletion_jobs,
            "sentry.get_replay_deletion_job": self._get_replay_deletion_job,
            "sentry.create_replay_deletion_job": self._create_replay_deletion_job,
            "sentry.list_integrations": self._list_integrations,
            "sentry.get_integration": self._get_integration,
            "sentry.delete_integration": self._delete_integration,
            "sentry.list_integration_repositories": (
                self._list_integration_repositories
            ),
            "sentry.list_integration_channels": self._list_integration_channels,
            "sentry.validate_integration_channel": self._validate_integration_channel,
            "sentry.list_integration_providers": self._list_integration_providers,
            "sentry.list_sentry_apps": self._list_sentry_apps,
            "sentry.list_sentry_app_installations": (
                self._list_sentry_app_installations
            ),
            "sentry.list_sentry_app_components": self._list_sentry_app_components,
            "sentry.list_code_mappings": self._list_code_mappings,
            "sentry.create_code_mapping": self._create_code_mapping,
            "sentry.update_code_mapping": self._update_code_mapping,
            "sentry.delete_code_mapping": self._delete_code_mapping,
            "sentry.list_codeowners_associations": self._list_codeowners_associations,
            "sentry.create_external_user": self._create_external_user,
            "sentry.update_external_user": self._update_external_user,
            "sentry.delete_external_user": self._delete_external_user,
            "sentry.create_external_team": self._create_external_team,
            "sentry.update_external_team": self._update_external_team,
            "sentry.delete_external_team": self._delete_external_team,
            "sentry.link_project_repository": self._link_project_repository,
            "sentry.get_stacktrace_link": self._get_stacktrace_link,
            "sentry.list_issue_integrations": self._list_issue_integrations,
            "sentry.get_issue_integration_config": self._get_issue_integration_config,
            "sentry.create_external_issue": self._create_external_issue,
            "sentry.link_external_issue": self._link_external_issue,
            "sentry.unlink_external_issue": self._unlink_external_issue,
            "sentry.list_detectors": self._list_detectors,
            "sentry.get_detector": self._get_detector,
            "sentry.create_detector": self._create_detector,
            "sentry.update_detector": self._update_detector,
            "sentry.delete_detector": self._delete_detector,
            "sentry.bulk_update_detectors": self._bulk_update_detectors,
            "sentry.bulk_delete_detectors": self._bulk_delete_detectors,
            "sentry.list_workflows": self._list_workflows,
            "sentry.get_workflow": self._get_workflow,
            "sentry.create_workflow": self._create_workflow,
            "sentry.update_workflow": self._update_workflow,
            "sentry.delete_workflow": self._delete_workflow,
            "sentry.bulk_update_workflows": self._bulk_update_workflows,
            "sentry.bulk_delete_workflows": self._bulk_delete_workflows,
            "sentry.list_notification_actions": self._list_notification_actions,
            "sentry.get_notification_action": self._get_notification_action,
            "sentry.create_notification_action": self._create_notification_action,
            "sentry.update_notification_action": self._update_notification_action,
            "sentry.delete_notification_action": self._delete_notification_action,
            "sentry.enable_spike_protection": self._enable_spike_protection,
            "sentry.disable_spike_protection": self._disable_spike_protection,
            "sentry.list_flag_logs": self._list_flag_logs,
            "sentry.get_flag_log": self._get_flag_log,
            "sentry.list_project_codeowners": self._list_project_codeowners,
            "sentry.get_project_codeowners": self._get_project_codeowners,
            "sentry.create_project_codeowners": self._create_project_codeowners,
            "sentry.update_project_codeowners": self._update_project_codeowners,
            "sentry.delete_project_codeowners": self._delete_project_codeowners,
            "sentry.list_custom_inbound_filters": self._list_custom_inbound_filters,
            "sentry.get_custom_inbound_filter": self._get_custom_inbound_filter,
            "sentry.create_custom_inbound_filter": self._create_custom_inbound_filter,
            "sentry.update_custom_inbound_filter": self._update_custom_inbound_filter,
            "sentry.delete_custom_inbound_filter": self._delete_custom_inbound_filter,
            "sentry.list_symbol_sources": self._list_symbol_sources,
            "sentry.create_symbol_source": self._create_symbol_source,
            "sentry.update_symbol_source": self._update_symbol_source,
            "sentry.delete_symbol_source": self._delete_symbol_source,
            "sentry.bulk_update_project_environments": (
                self._bulk_update_project_environments
            ),
            "sentry.bulk_upsert_code_mappings": self._bulk_upsert_code_mappings,
            "sentry.list_code_mapping_prefixes": self._list_code_mapping_prefixes,
            "sentry.list_issue_views": self._list_issue_views,
            "sentry.create_issue_view": self._create_issue_view,
            "sentry.star_service_span": self._star_service_span,
            "sentry.unstar_service_span": self._unstar_service_span,
            "sentry.get_dropped_events": self._get_dropped_events,
            "sentry.list_trace_metrics": self._list_trace_metrics,
            "sentry.get_trace_item_stats": self._get_trace_item_stats,
            "sentry.list_ai_conversations": self._list_ai_conversations,
            "sentry.get_ai_conversation": self._get_ai_conversation,
            "sentry.get_profiling_flamegraph": self._get_profiling_flamegraph,
            "sentry.get_profiling_chunks": self._get_profiling_chunks,
            "sentry.get_profile": self._get_profile,
            "sentry.list_seer_models": self._list_seer_models,
            "sentry.list_data_forwarders": self._list_data_forwarders,
            "sentry.create_data_forwarder": self._create_data_forwarder,
            "sentry.update_data_forwarder": self._update_data_forwarder,
            "sentry.delete_data_forwarder": self._delete_data_forwarder,
            "sentry.get_sentry_app": self._get_sentry_app,
            "sentry.update_sentry_app": self._update_sentry_app,
            "sentry.delete_sentry_app": self._delete_sentry_app,
            "sentry.update_repository_settings": self._update_repository_settings,
            "sentry.delete_issue_external_issue": self._delete_issue_external_issue,
            "sentry.get_build_install_details": self._get_build_install_details,
            "sentry.get_build_size_analysis": self._get_build_size_analysis,
            "sentry.get_latest_installable_build": self._get_latest_installable_build,
            "sentry.get_size_status_check_rules": self._get_size_status_check_rules,
            "sentry.skip_size_status_check": self._skip_size_status_check,
            "sentry.get_snapshot": self._get_snapshot,
            "sentry.get_latest_base_snapshot": self._get_latest_base_snapshot,
            "sentry.delete_snapshot": self._delete_snapshot,
            "sentry.get_snapshot_status_check_rules": (
                self._get_snapshot_status_check_rules
            ),
            "sentry.skip_snapshot_status_check": self._skip_snapshot_status_check,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # -- HTTP plumbing ------------------------------------------------------

    def _creds(self, credentials: dict) -> tuple[str, str]:
        token = credentials.get("auth_token")
        org = credentials.get("organization_slug")
        if not token:
            raise ExecutionError(INVALID_TOKEN, "auth_token is required")
        if not org:
            raise ExecutionError(BAD_REQUEST, "organization_slug is required")
        return token, org

    def _request(
        self,
        method: str,
        path: str,
        credentials: dict,
        return_response: bool = False,
        **kwargs,
    ):
        token, _ = self._creds(credentials)
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            **(kwargs.pop("headers", None) or {}),
        }
        resp = self.http.request(method, path, headers=headers, **kwargs)

        if return_response:
            return resp
        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    def _require(self, params: dict, *fields: str):
        for field in fields:
            if params.get(field) in (None, ""):
                raise ExecutionError(BAD_REQUEST, f"{field} is required")

    def _org_path(self, credentials: dict) -> str:
        _, org = self._creds(credentials)
        return f"/organizations/{_seg(org)}"

    def _project_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "project_slug")
        _, org = self._creds(credentials)
        return f"/projects/{_seg(org)}/{_seg(params['project_slug'])}"

    def _team_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "team_slug")
        _, org = self._creds(credentials)
        return f"/teams/{_seg(org)}/{_seg(params['team_slug'])}"

    def _list(
        self,
        path: str,
        params: dict,
        credentials: dict,
        key: str,
        query: Optional[dict] = None,
    ) -> dict:
        query = dict(query or {})
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        items, cursor = self._paginated_get(path, credentials, query)
        return {key: items, "next_cursor": cursor}

    @staticmethod
    def _parse_next_cursor(link_header: Optional[str]) -> Optional[str]:
        """Extract the ``cursor`` query param from the rel=next Link header.

        Sentry's Link header includes a ``results="true|false"`` attribute on
        each rel; when ``results="false"`` there are no more pages.
        """
        if not link_header:
            return None
        for part in link_header.split(","):
            part = part.strip()
            m = re.match(r"<([^>]+)>;\s*(.+)", part)
            if not m:
                continue
            url, attrs_raw = m.group(1), m.group(2)
            attrs = {}
            for attr in attrs_raw.split(";"):
                attr = attr.strip()
                if "=" in attr:
                    k, v = attr.split("=", 1)
                    attrs[k.strip()] = v.strip().strip('"')
            if attrs.get("rel") != "next":
                continue
            if attrs.get("results") == "false":
                return None
            qs = parse_qs(urlparse(url).query)
            cursor = qs.get("cursor", [None])[0]
            return cursor
        return None

    def _paginated_get(
        self, path: str, credentials: dict, query: Optional[dict] = None
    ) -> tuple[list, Optional[str]]:
        resp = self._request(
            "GET", path, credentials, return_response=True, params=query or None
        )
        data = resp.json() if resp.content else []
        if not isinstance(data, list):
            data = []
        cursor = self._parse_next_cursor(resp.headers.get("Link"))
        return data, cursor

    # -- Projects / Teams / Members -----------------------------------------

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        _, org = self._creds(credentials)
        query = {}
        if params.get("query"):
            query["query"] = params["query"]
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        items, cursor = self._paginated_get(
            f"/organizations/{_seg(org)}/projects/", credentials, query
        )
        return {
            "projects": [
                {
                    "id": p.get("id"),
                    "slug": p.get("slug"),
                    "name": p.get("name"),
                    "platform": p.get("platform"),
                    "status": p.get("status"),
                    "dateCreated": p.get("dateCreated"),
                }
                for p in items
            ],
            "next_cursor": cursor,
        }

    def _list_teams(self, params: dict, credentials: dict) -> dict:
        _, org = self._creds(credentials)
        query = {}
        if params.get("query"):
            query["query"] = params["query"]
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        items, cursor = self._paginated_get(
            f"/organizations/{_seg(org)}/teams/", credentials, query
        )
        return {
            "teams": [
                {
                    "id": t.get("id"),
                    "slug": t.get("slug"),
                    "name": t.get("name"),
                    "memberCount": t.get("memberCount"),
                }
                for t in items
            ],
            "next_cursor": cursor,
        }

    def _list_organization_members(self, params: dict, credentials: dict) -> dict:
        _, org = self._creds(credentials)
        query = {}
        if params.get("query"):
            query["query"] = params["query"]
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        items, cursor = self._paginated_get(
            f"/organizations/{_seg(org)}/members/", credentials, query
        )
        return {
            "members": [
                {
                    "id": m.get("id"),
                    "email": m.get("email"),
                    "name": m.get("name"),
                    "role": m.get("role") or m.get("orgRole"),
                    "user": (m.get("user") or {}).get("username"),
                }
                for m in items
            ],
            "next_cursor": cursor,
        }

    # -- Issues -------------------------------------------------------------

    def _list_issues(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug")
        _, org = self._creds(credentials)

        query = {
            "query": params.get("query") or "is:unresolved",
            "statsPeriod": params.get("statsPeriod") or "24h",
            "sort": params.get("sort") or "date",
            "limit": min(int(params.get("limit") or 25), 100),
        }
        if params.get("cursor"):
            query["cursor"] = params["cursor"]

        items, cursor = self._paginated_get(
            f"/projects/{_seg(org)}/{_seg(params['project_slug'])}/issues/",
            credentials,
            query,
        )
        return {
            "issues": [_issue_summary(i) for i in items],
            "next_cursor": cursor,
        }

    def _get_issue(self, params: dict, credentials: dict) -> dict:
        self._require(params, "issue_id")
        _, org = self._creds(credentials)
        data = self._request(
            "GET",
            f"/organizations/{_seg(org)}/issues/{_seg(params['issue_id'])}/",
            credentials,
        )
        return {"issue": data or {}}

    def _list_issue_events(self, params: dict, credentials: dict) -> dict:
        self._require(params, "issue_id")
        _, org = self._creds(credentials)

        query = {
            "limit": min(int(params.get("limit") or 25), 100),
        }
        if params.get("full"):
            query["full"] = "true"
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        query.update(
            _pick(params, "query", "environment", "statsPeriod", "start", "end")
        )

        items, cursor = self._paginated_get(
            f"/organizations/{_seg(org)}/issues/{_seg(params['issue_id'])}/events/",
            credentials,
            query,
        )
        return {"events": items, "next_cursor": cursor}

    def _get_event(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug", "event_id")
        data = self._request(
            "GET",
            f"{self._project_path(params, credentials)}/events/"
            f"{_seg(params['event_id'])}/",
            credentials,
        )
        return {"event": data or {}}

    def _update_issue(self, params: dict, credentials: dict) -> dict:
        self._require(params, "issue_id")
        _, org = self._creds(credentials)

        body = {}
        for field in (
            "status",
            "assignedTo",
            "isBookmarked",
            "isSubscribed",
            "isPublic",
            *_ISSUE_MUTATION_EXTRA_FIELDS,
        ):
            if field in params and params[field] is not None:
                body[field] = params[field]
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )

        data = self._request(
            "PUT",
            f"/organizations/{_seg(org)}/issues/{_seg(params['issue_id'])}/",
            credentials,
            json=body,
        )
        return {"issue": data or {}}

    def _delete_issue(self, params: dict, credentials: dict) -> dict:
        self._require(params, "issue_id")
        _, org = self._creds(credentials)
        self._request(
            "DELETE",
            f"/organizations/{_seg(org)}/issues/{_seg(params['issue_id'])}/",
            credentials,
        )
        return {"deleted": True, "issue_id": params["issue_id"]}

    def _add_issue_comment(self, params: dict, credentials: dict) -> dict:
        self._require(params, "issue_id", "text")
        _, org = self._creds(credentials)
        data = self._request(
            "POST",
            f"/organizations/{_seg(org)}/issues/{_seg(params['issue_id'])}/comments/",
            credentials,
            json={"text": params["text"]},
        )
        return {"comment": data or {}}

    # -- Releases -----------------------------------------------------------

    def _list_releases(self, params: dict, credentials: dict) -> dict:
        _, org = self._creds(credentials)
        query = {
            "sort": params.get("sort") or "date",
            "per_page": min(int(params.get("limit") or 25), 100),
        }
        if params.get("project"):
            query["project"] = params["project"]
        if params.get("query"):
            query["query"] = params["query"]
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        if params.get("environment"):
            query["environment"] = params["environment"]

        items, cursor = self._paginated_get(
            f"/organizations/{_seg(org)}/releases/", credentials, query
        )
        return {
            "releases": [
                {
                    "version": r.get("version"),
                    "shortVersion": r.get("shortVersion"),
                    "ref": r.get("ref"),
                    "url": r.get("url"),
                    "dateCreated": r.get("dateCreated"),
                    "dateReleased": r.get("dateReleased"),
                    "projects": [
                        {"slug": p.get("slug"), "name": p.get("name")}
                        for p in (r.get("projects") or [])
                    ],
                    "lastEvent": r.get("lastEvent"),
                }
                for r in items
            ],
            "next_cursor": cursor,
        }

    def _get_release(self, params: dict, credentials: dict) -> dict:
        self._require(params, "version")
        _, org = self._creds(credentials)
        query = _pick(params, "project", "summaryStatsPeriod", "healthStatsPeriod")
        for flag in ("health", "adoptionStages"):
            if params.get(flag):
                query[flag] = "1"
        data = self._request(
            "GET",
            f"/organizations/{_seg(org)}/releases/{_seg(params['version'])}/",
            credentials,
            params=query or None,
        )
        return {"release": data or {}}

    # -- Project metadata ---------------------------------------------------

    def _list_alert_rules(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug")
        _, org = self._creds(credentials)
        items, cursor = self._paginated_get(
            f"/projects/{_seg(org)}/{_seg(params['project_slug'])}/rules/", credentials
        )
        # Issue-alert rules can carry action configs whose options include
        # provider integration tokens (Slack/PagerDuty webhook secrets in
        # legacy installs, etc.). Drop the raw action payloads — the rule
        # name and trigger conditions are the actionable signal for an
        # agent; the wire credentials are not. See specs/connector-response-scrubbing.md.
        rules = [scrub.drop(r or {}, ["actions"]) for r in items]
        return {"rules": rules, "next_cursor": cursor}

    def _list_environments(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug")
        _, org = self._creds(credentials)
        items, cursor = self._paginated_get(
            f"/projects/{_seg(org)}/{_seg(params['project_slug'])}/environments/",
            credentials,
            _pick(params, "visibility"),
        )
        return {
            "environments": [
                {
                    "id": e.get("id"),
                    "name": e.get("name"),
                    "isHidden": e.get("isHidden"),
                }
                for e in items
            ],
            "next_cursor": cursor,
        }

    # -- Discover -----------------------------------------------------------

    def _search_events(self, params: dict, credentials: dict) -> dict:
        _, org = self._creds(credentials)
        query: dict = {
            "statsPeriod": params.get("statsPeriod") or "24h",
            "per_page": min(int(params.get("per_page") or 50), 100),
        }
        if params.get("query"):
            query["query"] = params["query"]
        if params.get("sort"):
            query["sort"] = params["sort"]
        if params.get("field"):
            query["field"] = params["field"]
        if params.get("project"):
            query["project"] = params["project"]
        query.update(_pick(params, "dataset", "environment", "start", "end", "cursor"))

        resp = self._request(
            "GET",
            f"/organizations/{_seg(org)}/events/",
            credentials,
            return_response=True,
            params=query,
        )
        data = resp.json() if resp.content else {}
        if not isinstance(data, dict):
            data = {}
        return {
            "data": data.get("data") or [],
            "meta": data.get("meta") or {},
            "next_cursor": self._parse_next_cursor(resp.headers.get("Link")),
        }

    # -- Release deploys / monitors / dashboards ----------------------------

    def _list_release_deploys(self, params: dict, credentials: dict) -> dict:
        self._require(params, "version")
        _, org = self._creds(credentials)
        items, cursor = self._paginated_get(
            f"/organizations/{_seg(org)}/releases/{_seg(params['version'])}/deploys/",
            credentials,
        )
        return {
            "deploys": [
                {
                    "id": d.get("id"),
                    "environment": d.get("environment"),
                    "name": d.get("name"),
                    "url": d.get("url"),
                    "dateStarted": d.get("dateStarted"),
                    "dateFinished": d.get("dateFinished"),
                }
                for d in items
            ],
            "next_cursor": cursor,
        }

    def _list_monitors(self, params: dict, credentials: dict) -> dict:
        _, org = self._creds(credentials)
        query = {}
        if params.get("project"):
            query["project"] = params["project"]
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        query.update(_pick(params, "environment", "owner"))
        items, cursor = self._paginated_get(
            f"/organizations/{_seg(org)}/monitors/", credentials, query
        )
        return {
            "monitors": [
                {
                    "id": m.get("id"),
                    "slug": m.get("slug"),
                    "name": m.get("name"),
                    "status": m.get("status"),
                    "type": m.get("type"),
                    "schedule": m.get("config", {}).get("schedule")
                    if m.get("config")
                    else m.get("schedule"),
                }
                for m in items
            ],
            "next_cursor": cursor,
        }

    def _list_dashboards(self, params: dict, credentials: dict) -> dict:
        _, org = self._creds(credentials)
        query = {}
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        query.update(_pick(params, "query", "sort"))
        if params.get("per_page"):
            query["per_page"] = _page_size(params)
        items, cursor = self._paginated_get(
            f"/organizations/{_seg(org)}/dashboards/", credentials, query
        )
        return {
            "dashboards": [
                {
                    "id": d.get("id"),
                    "title": d.get("title"),
                    "dateCreated": d.get("dateCreated"),
                    "createdBy": (d.get("createdBy") or {}).get("email"),
                }
                for d in items
            ],
            "next_cursor": cursor,
        }

    # -- Organizations ------------------------------------------------------

    def _list_organizations(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "query")
        if params.get("owner") is not None:
            query["owner"] = "1" if params["owner"] else "0"
        return self._list(
            "/organizations/", params, credentials, "organizations", query
        )

    def _get_organization(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/",
            credentials,
            params=_pick(params, "detailed") or None,
        )
        return {"organization": data or {}}

    def _update_organization(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, *_ORGANIZATION_UPDATE_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT", f"{self._org_path(credentials)}/", credentials, json=body
        )
        return {"organization": data or {}}

    def _resolve_short_id(self, params: dict, credentials: dict) -> dict:
        self._require(params, "short_id")
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/shortids/{_seg(params['short_id'])}/",
            credentials,
        )
        return {"resolved": data or {}}

    def _resolve_event_id(self, params: dict, credentials: dict) -> dict:
        self._require(params, "event_id")
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/eventids/{_seg(params['event_id'])}/",
            credentials,
        )
        return {"resolved": data or {}}

    def _get_organization_stats(self, params: dict, credentials: dict) -> dict:
        query = {
            "field": params.get("field") or "sum(quantity)",
            "groupBy": params.get("groupBy") or ["outcome"],
        }
        if not params.get("start") and not params.get("statsPeriod"):
            query["statsPeriod"] = "24h"
        query.update(
            _pick(
                params,
                "statsPeriod",
                "interval",
                "start",
                "end",
                "project",
                "category",
                "outcome",
                "reason",
            )
        )
        data = self._request(
            "GET", f"{self._org_path(credentials)}/stats_v2/", credentials, params=query
        )
        return {"stats": data or {}}

    def _get_organization_stats_summary(self, params: dict, credentials: dict) -> dict:
        query = {"field": params.get("field") or "sum(quantity)"}
        if not params.get("start") and not params.get("statsPeriod"):
            query["statsPeriod"] = "24h"
        query.update(
            _pick(
                params,
                "statsPeriod",
                "interval",
                "start",
                "end",
                "project",
                "category",
                "outcome",
                "reason",
            )
        )
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/stats-summary/",
            credentials,
            params=query,
        )
        return {"summary": data or {}}

    def _list_repositories(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "query", "status", "integration_id")
        query["per_page"] = _page_size(params)
        return self._list(
            f"{self._org_path(credentials)}/repos/",
            params,
            credentials,
            "repositories",
            query,
        )

    def _list_repository_commits(self, params: dict, credentials: dict) -> dict:
        self._require(params, "repo_id")
        return self._list(
            f"{self._org_path(credentials)}/repos/{_seg(params['repo_id'])}/commits/",
            params,
            credentials,
            "commits",
        )

    def _list_organization_project_keys(self, params: dict, credentials: dict) -> dict:
        result = self._list(
            f"{self._org_path(credentials)}/project-keys/",
            params,
            credentials,
            "keys",
            _pick(params, "team", "status"),
        )
        result["keys"] = [_scrub_project_key(k) for k in result["keys"]]
        return result

    def _list_organization_environments(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._org_path(credentials)}/environments/",
            params,
            credentials,
            "environments",
            _pick(params, "visibility"),
        )

    def _list_relay_usage(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._org_path(credentials)}/relay_usage/", params, credentials, "relays"
        )

    # -- Organization members -----------------------------------------------

    def _member_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "member_id")
        return f"{self._org_path(credentials)}/members/{_seg(params['member_id'])}"

    def _get_organization_member(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"{self._member_path(params, credentials)}/", credentials
        )
        return {"member": data or {}}

    def _add_organization_member(self, params: dict, credentials: dict) -> dict:
        self._require(params, "email")
        body = _pick(params, "email", "orgRole", "teamRoles", "sendInvite", "reinvite")
        data = self._request(
            "POST", f"{self._org_path(credentials)}/members/", credentials, json=body
        )
        return {"member": data or {}}

    def _update_organization_member(self, params: dict, credentials: dict) -> dict:
        path = self._member_path(params, credentials)
        body = _pick(params, "orgRole", "teamRoles")
        if not body:
            raise ExecutionError(BAD_REQUEST, "orgRole or teamRoles is required")
        data = self._request("PUT", f"{path}/", credentials, json=body)
        return {"member": data or {}}

    def _delete_organization_member(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE", f"{self._member_path(params, credentials)}/", credentials
        )
        return {"deleted": True, "member_id": params["member_id"]}

    def _member_team_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "team_slug")
        member = self._member_path(params, credentials)
        return f"{member}/teams/{_seg(params['team_slug'])}/"

    def _add_member_to_team(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST", self._member_team_path(params, credentials), credentials
        )
        return {"team": data or {}}

    def _update_member_team_role(self, params: dict, credentials: dict) -> dict:
        self._require(params, "teamRole")
        data = self._request(
            "PUT",
            self._member_team_path(params, credentials),
            credentials,
            json={"teamRole": params["teamRole"]},
        )
        return {"team": data or {}}

    def _remove_member_from_team(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE", self._member_team_path(params, credentials), credentials
        )
        return {
            "removed": True,
            "member_id": params["member_id"],
            "team_slug": params["team_slug"],
        }

    # -- Teams --------------------------------------------------------------

    def _get_team(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._team_path(params, credentials)}/",
            credentials,
            params=_pick(params, "expand", "collapse") or None,
        )
        return {"team": data or {}}

    def _create_team(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, "slug", "name")
        if not body:
            raise ExecutionError(BAD_REQUEST, "slug or name is required")
        data = self._request(
            "POST", f"{self._org_path(credentials)}/teams/", credentials, json=body
        )
        return {"team": data or {}}

    def _update_team(self, params: dict, credentials: dict) -> dict:
        path = self._team_path(params, credentials)
        self._require(params, "slug")
        data = self._request(
            "PUT", f"{path}/", credentials, json=_pick(params, "slug", "name")
        )
        return {"team": data or {}}

    def _delete_team(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", f"{self._team_path(params, credentials)}/", credentials)
        return {"deleted": True, "team_slug": params["team_slug"]}

    def _list_team_members(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._team_path(params, credentials)}/members/",
            params,
            credentials,
            "members",
        )

    def _list_team_projects(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._team_path(params, credentials)}/projects/",
            params,
            credentials,
            "projects",
        )

    def _list_user_teams(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._org_path(credentials)}/user-teams/", params, credentials, "teams"
        )

    # -- Projects -----------------------------------------------------------

    def _get_project(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"{self._project_path(params, credentials)}/", credentials
        )
        # ``securityToken`` signs security reports; ``plugins`` options hold creds.
        return {"project": scrub.drop(data or {}, ["securityToken", "plugins"])}

    def _create_project(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        if params.get("team_slug"):
            path = f"{self._team_path(params, credentials)}/projects/"
        else:
            path = f"{self._org_path(credentials)}/projects/"
        body = _pick(params, "name", "slug", "platform", "default_rules")
        data = self._request("POST", path, credentials, json=body)
        # ``securityToken`` signs security reports; ``plugins`` options hold creds.
        return {"project": scrub.drop(data or {}, ["securityToken", "plugins"])}

    def _update_project(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        body = _pick(params, *_PROJECT_UPDATE_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", f"{path}/", credentials, json=body)
        # ``securityToken`` signs security reports; ``plugins`` options hold creds.
        return {"project": scrub.drop(data or {}, ["securityToken", "plugins"])}

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE", f"{self._project_path(params, credentials)}/", credentials
        )
        return {"deleted": True, "project_slug": params["project_slug"]}

    def _project_key_path(self, params: dict, credentials: dict) -> str:
        path = self._project_path(params, credentials)
        self._require(params, "key_id")
        return f"{path}/keys/{_seg(params['key_id'])}/"

    def _list_project_keys(self, params: dict, credentials: dict) -> dict:
        result = self._list(
            f"{self._project_path(params, credentials)}/keys/",
            params,
            credentials,
            "keys",
            _pick(params, "status"),
        )
        result["keys"] = [_scrub_project_key(k) for k in result["keys"]]
        return result

    def _get_project_key(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", self._project_key_path(params, credentials), credentials
        )
        return {"key": _scrub_project_key(data or {})}

    def _create_project_key(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        body = _pick(params, "name", "rateLimit", "useCase")
        data = self._request("POST", f"{path}/keys/", credentials, json=body)
        return {"key": _scrub_project_key(data or {})}

    def _update_project_key(self, params: dict, credentials: dict) -> dict:
        path = self._project_key_path(params, credentials)
        body = _pick(
            params,
            "name",
            "isActive",
            "rateLimit",
            "browserSdkVersion",
            "dynamicSdkLoaderOptions",
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", path, credentials, json=body)
        return {"key": _scrub_project_key(data or {})}

    def _delete_project_key(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE", self._project_key_path(params, credentials), credentials
        )
        return {"deleted": True, "key_id": params["key_id"]}

    def _list_project_members(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._project_path(params, credentials)}/members/",
            params,
            credentials,
            "members",
        )

    def _list_project_users(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._project_path(params, credentials)}/users/",
            params,
            credentials,
            "users",
            _pick(params, "query"),
        )

    def _list_project_teams(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._project_path(params, credentials)}/teams/",
            params,
            credentials,
            "teams",
        )

    def _project_team_path(self, params: dict, credentials: dict) -> str:
        path = self._project_path(params, credentials)
        self._require(params, "team_slug")
        return f"{path}/teams/{_seg(params['team_slug'])}/"

    def _add_project_team(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST", self._project_team_path(params, credentials), credentials
        )
        # ``securityToken`` signs security reports; ``plugins`` options hold creds.
        return {"project": scrub.drop(data or {}, ["securityToken", "plugins"])}

    def _remove_project_team(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "DELETE", self._project_team_path(params, credentials), credentials
        )
        # ``securityToken`` signs security reports; ``plugins`` options hold creds.
        return {"project": scrub.drop(data or {}, ["securityToken", "plugins"])}

    def _hook_path(self, params: dict, credentials: dict) -> str:
        path = self._project_path(params, credentials)
        self._require(params, "hook_id")
        return f"{path}/hooks/{_seg(params['hook_id'])}/"

    def _list_service_hooks(self, params: dict, credentials: dict) -> dict:
        result = self._list(
            f"{self._project_path(params, credentials)}/hooks/",
            params,
            credentials,
            "hooks",
        )
        # Service hooks echo their HMAC signing ``secret``.
        result["hooks"] = [scrub.drop(h, ["secret"]) for h in result["hooks"]]
        return result

    def _get_service_hook(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", self._hook_path(params, credentials), credentials)
        # Service hooks echo their HMAC signing ``secret``.
        return {"hook": scrub.drop(data or {}, ["secret"])}

    def _create_service_hook(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        self._require(params, "url", "events")
        data = self._request(
            "POST",
            f"{path}/hooks/",
            credentials,
            json=_pick(params, "url", "events"),
        )
        # Service hooks echo their HMAC signing ``secret``.
        return {"hook": scrub.drop(data or {}, ["secret"])}

    def _update_service_hook(self, params: dict, credentials: dict) -> dict:
        path = self._hook_path(params, credentials)
        self._require(params, "url", "events")
        data = self._request(
            "PUT", path, credentials, json=_pick(params, "url", "events")
        )
        # Service hooks echo their HMAC signing ``secret``.
        return {"hook": scrub.drop(data or {}, ["secret"])}

    def _delete_service_hook(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._hook_path(params, credentials), credentials)
        return {"deleted": True, "hook_id": params["hook_id"]}

    def _list_project_filters(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"{self._project_path(params, credentials)}/filters/", credentials
        )
        return {"filters": data if isinstance(data, list) else []}

    def _update_project_filter(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        self._require(params, "filter_id")
        body = _pick(params, "active", "subfilters")
        if not body:
            raise ExecutionError(BAD_REQUEST, "active or subfilters is required")
        self._request(
            "PUT",
            f"{path}/filters/{_seg(params['filter_id'])}/",
            credentials,
            json=body,
        )
        return {"updated": True, "filter_id": params["filter_id"], **body}

    def _get_project_ownership(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"{self._project_path(params, credentials)}/ownership/", credentials
        )
        return {"ownership": data or {}}

    def _update_project_ownership(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        body = _pick(
            params, "raw", "fallthrough", "autoAssignment", "codeownersAutoSync"
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", f"{path}/ownership/", credentials, json=body)
        return {"ownership": data or {}}

    def _project_environment_path(self, params: dict, credentials: dict) -> str:
        path = self._project_path(params, credentials)
        self._require(params, "environment")
        return f"{path}/environments/{_seg(params['environment'])}/"

    def _get_project_environment(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", self._project_environment_path(params, credentials), credentials
        )
        return {"environment": data or {}}

    def _update_project_environment(self, params: dict, credentials: dict) -> dict:
        path = self._project_environment_path(params, credentials)
        if not isinstance(params.get("isHidden"), bool):
            raise ExecutionError(BAD_REQUEST, "isHidden is required")
        data = self._request(
            "PUT", path, credentials, json={"isHidden": params["isHidden"]}
        )
        return {"environment": data or {}}

    def _list_user_feedback(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._project_path(params, credentials)}/user-feedback/",
            params,
            credentials,
            "feedback",
        )

    def _list_project_tag_values(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        self._require(params, "key")
        return self._list(
            f"{path}/tags/{_seg(params['key'])}/values/", params, credentials, "values"
        )

    def _list_project_debug_files(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._project_path(params, credentials)}/files/dsyms/",
            params,
            credentials,
            "debug_files",
            _pick(params, "query", "debug_id", "code_id"),
        )

    def _list_project_repositories(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("includeMappingCount"):
            query["includeMappingCount"] = "1"
        return self._list(
            f"{self._project_path(params, credentials)}/repo/",
            params,
            credentials,
            "repositories",
            query,
        )

    def _list_project_releases(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "query", "environment")
        query["per_page"] = _page_size(params)
        return self._list(
            f"{self._project_path(params, credentials)}/releases/",
            params,
            credentials,
            "releases",
            query,
        )

    def _get_project_stats(self, params: dict, credentials: dict) -> dict:
        query = {"stat": params.get("stat") or "received"}
        query.update(_pick(params, "since", "until", "resolution"))
        data = self._request(
            "GET",
            f"{self._project_path(params, credentials)}/stats/",
            credentials,
            params=query,
        )
        return {"stats": data if isinstance(data, list) else []}

    # -- Issues and events (extended) ---------------------------------------

    def _issue_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "issue_id")
        return f"{self._org_path(credentials)}/issues/{_seg(params['issue_id'])}"

    def _list_organization_issues(self, params: dict, credentials: dict) -> dict:
        query = {
            "query": params.get("query") or "is:unresolved",
            "sort": params.get("sort") or "date",
            "limit": _page_size(params, "limit"),
        }
        query.update(
            _pick(params, "project", "environment", "statsPeriod", "start", "end")
        )
        if params.get("shortIdLookup"):
            query["shortIdLookup"] = "1"
        result = self._list(
            f"{self._org_path(credentials)}/issues/",
            params,
            credentials,
            "issues",
            query,
        )
        result["issues"] = [_issue_summary(i) for i in result["issues"]]
        return result

    def _bulk_update_issues(self, params: dict, credentials: dict) -> dict:
        ids = self._id_list(params, "issue_ids")
        body = _pick(
            params,
            "status",
            "assignedTo",
            "isBookmarked",
            "isSubscribed",
            "isPublic",
            "merge",
            *_ISSUE_MUTATION_EXTRA_FIELDS,
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request(
            "PUT",
            f"{self._org_path(credentials)}/issues/",
            credentials,
            params={"id": ids},
            json=body,
        )
        return {"result": data or {}, "issue_ids": ids}

    def _bulk_delete_issues(self, params: dict, credentials: dict) -> dict:
        ids = self._id_list(params, "issue_ids")
        self._request(
            "DELETE",
            f"{self._org_path(credentials)}/issues/",
            credentials,
            params={"id": ids},
        )
        return {"deleted": True, "issue_ids": ids}

    def _get_issue_event(self, params: dict, credentials: dict) -> dict:
        path = self._issue_path(params, credentials)
        event_id = params.get("event_id") or "latest"
        data = self._request(
            "GET",
            f"{path}/events/{_seg(event_id)}/",
            credentials,
            params=_pick(params, "environment") or None,
        )
        return {"event": data or {}}

    def _list_issue_hashes(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("full") is not None:
            query["full"] = "true" if params["full"] else "false"
        return self._list(
            f"{self._issue_path(params, credentials)}/hashes/",
            params,
            credentials,
            "hashes",
            query,
        )

    def _issue_tag_path(self, params: dict, credentials: dict) -> str:
        path = self._issue_path(params, credentials)
        self._require(params, "key")
        return f"{path}/tags/{_seg(params['key'])}/"

    def _get_issue_tag(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            self._issue_tag_path(params, credentials),
            credentials,
            params=_pick(params, "environment") or None,
        )
        return {"tag": data or {}}

    def _list_issue_tag_values(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._issue_tag_path(params, credentials)}values/",
            params,
            credentials,
            "values",
            _pick(params, "sort", "environment"),
        )

    def _list_issue_external_issues(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._issue_path(params, credentials)}/external-issues/",
            params,
            credentials,
            "external_issues",
        )

    def _get_issue_autofix(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"{self._issue_path(params, credentials)}/autofix/", credentials
        )
        return {"autofix": data or {}}

    def _start_issue_autofix(self, params: dict, credentials: dict) -> dict:
        path = self._issue_path(params, credentials)
        body = {"stopping_point": params.get("stopping_point") or "root_cause"}
        body.update(_pick(params, "user_context", "repo_name"))
        data = self._request("POST", f"{path}/autofix/", credentials, json=body)
        return {"autofix": data or {}}

    def _list_project_events(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "statsPeriod", "start", "end")
        for flag in ("full", "sample"):
            if params.get(flag):
                query[flag] = "true"
        return self._list(
            f"{self._project_path(params, credentials)}/events/",
            params,
            credentials,
            "events",
            query,
        )

    def _event_path(self, params: dict, credentials: dict) -> str:
        path = self._project_path(params, credentials)
        self._require(params, "event_id")
        return f"{path}/events/{_seg(params['event_id'])}"

    def _list_event_attachments(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._event_path(params, credentials)}/attachments/",
            params,
            credentials,
            "attachments",
            _pick(params, "query"),
        )

    def _get_event_attachment(self, params: dict, credentials: dict) -> dict:
        path = self._event_path(params, credentials)
        self._require(params, "attachment_id")
        data = self._request(
            "GET",
            f"{path}/attachments/{_seg(params['attachment_id'])}/",
            credentials,
        )
        return {"attachment": data or {}}

    def _get_event_source_map_debug(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._event_path(params, credentials)}/source-map-debug/",
            credentials,
        )
        return {"debug": data or {}}

    # -- Releases (extended) ------------------------------------------------

    def _release_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "version")
        return f"{self._org_path(credentials)}/releases/{_seg(params['version'])}"

    def _release_scoped_path(self, params: dict, credentials: dict) -> str:
        if params.get("project_slug"):
            path = self._project_path(params, credentials)
            self._require(params, "version")
            return f"{path}/releases/{_seg(params['version'])}"
        return self._release_path(params, credentials)

    def _release_file_path(self, params: dict, credentials: dict) -> str:
        path = self._release_scoped_path(params, credentials)
        self._require(params, "file_id")
        return f"{path}/files/{_seg(params['file_id'])}/"

    def _create_release(self, params: dict, credentials: dict) -> dict:
        self._require(params, "version")
        if not params.get("projects"):
            raise ExecutionError(BAD_REQUEST, "projects is required")
        body = _pick(
            params,
            "version",
            "projects",
            "ref",
            "url",
            "dateReleased",
            "commits",
            "refs",
            "status",
        )
        data = self._request(
            "POST", f"{self._org_path(credentials)}/releases/", credentials, json=body
        )
        return {"release": data or {}}

    def _update_release(self, params: dict, credentials: dict) -> dict:
        path = self._release_path(params, credentials)
        body = _pick(params, "ref", "url", "dateReleased", "commits", "refs", "status")
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", f"{path}/", credentials, json=body)
        return {"release": data or {}}

    def _delete_release(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE", f"{self._release_path(params, credentials)}/", credentials
        )
        return {"deleted": True, "version": params["version"]}

    def _create_release_deploy(self, params: dict, credentials: dict) -> dict:
        path = self._release_path(params, credentials)
        self._require(params, "environment")
        body = _pick(
            params,
            "environment",
            "name",
            "url",
            "dateStarted",
            "dateFinished",
            "projects",
        )
        data = self._request("POST", f"{path}/deploys/", credentials, json=body)
        return {"deploy": data or {}}

    def _list_release_commits(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._release_scoped_path(params, credentials)}/commits/",
            params,
            credentials,
            "commits",
        )

    def _list_release_commit_files(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._release_path(params, credentials)}/commitfiles/",
            params,
            credentials,
            "files",
        )

    def _list_release_files(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._release_scoped_path(params, credentials)}/files/",
            params,
            credentials,
            "files",
            _pick(params, "query", "checksum"),
        )

    def _get_release_file(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", self._release_file_path(params, credentials), credentials
        )
        return {"file": data or {}}

    def _update_release_file(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug")
        path = self._release_file_path(params, credentials)
        self._require(params, "name")
        data = self._request("PUT", path, credentials, json={"name": params["name"]})
        return {"file": data or {}}

    def _delete_release_file(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug")
        self._request(
            "DELETE", self._release_file_path(params, credentials), credentials
        )
        return {"deleted": True, "file_id": params["file_id"]}

    def _list_release_threshold_statuses(self, params: dict, credentials: dict) -> dict:
        self._require(params, "start", "end")
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/release-threshold-statuses/",
            credentials,
            params=_pick(
                params, "start", "end", "environment", "projectSlug", "release"
            ),
        )
        return {"statuses": data or {}}

    def _get_sessions(self, params: dict, credentials: dict) -> dict:
        if not params.get("field"):
            raise ExecutionError(BAD_REQUEST, "field is required")
        query = _pick(
            params,
            "field",
            "groupBy",
            "statsPeriod",
            "interval",
            "start",
            "end",
            "project",
            "environment",
            "query",
            "orderBy",
        )
        if not params.get("start") and not params.get("statsPeriod"):
            query["statsPeriod"] = "24h"
        if params.get("per_page"):
            query["per_page"] = _page_size(params)
        for flag in ("includeTotals", "includeSeries"):
            if params.get(flag) is not None:
                query[flag] = 1 if params[flag] else 0
        data = self._request(
            "GET", f"{self._org_path(credentials)}/sessions/", credentials, params=query
        )
        return {"sessions": data or {}}

    def _get_release_setup_completion(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._project_path(params, credentials)}/releases/completion/",
            credentials,
        )
        return {"steps": data if isinstance(data, list) else []}

    # -- Cron monitors (extended) -------------------------------------------

    def _monitor_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "monitor_slug")
        return f"{self._org_path(credentials)}/monitors/{_seg(params['monitor_slug'])}/"

    def _monitor_body(self, params: dict) -> dict:
        self._require(params, "project", "name", "config")
        return _pick(
            params, "project", "name", "config", "slug", "status", "owner", "is_muted"
        )

    def _get_monitor(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            self._monitor_path(params, credentials),
            credentials,
            params=_pick(params, "environment") or None,
        )
        return {"monitor": data or {}}

    def _create_monitor(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST",
            f"{self._org_path(credentials)}/monitors/",
            credentials,
            json=self._monitor_body(params),
        )
        return {"monitor": data or {}}

    def _update_monitor(self, params: dict, credentials: dict) -> dict:
        path = self._monitor_path(params, credentials)
        data = self._request("PUT", path, credentials, json=self._monitor_body(params))
        return {"monitor": data or {}}

    def _delete_monitor(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE",
            self._monitor_path(params, credentials),
            credentials,
            params=_pick(params, "environment") or None,
        )
        return {"deleted": True, "monitor_slug": params["monitor_slug"]}

    def _list_monitor_checkins(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._monitor_path(params, credentials)}checkins/",
            params,
            credentials,
            "checkins",
        )

    # -- Dashboards (extended) ----------------------------------------------

    def _dashboard_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "dashboard_id")
        return (
            f"{self._org_path(credentials)}/dashboards/{_seg(params['dashboard_id'])}/"
        )

    def _get_dashboard(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", self._dashboard_path(params, credentials), credentials
        )
        return {"dashboard": data or {}}

    def _create_dashboard(self, params: dict, credentials: dict) -> dict:
        self._require(params, "title")
        data = self._request(
            "POST",
            f"{self._org_path(credentials)}/dashboards/",
            credentials,
            json=_pick(params, *_DASHBOARD_FIELDS),
        )
        return {"dashboard": data or {}}

    def _update_dashboard(self, params: dict, credentials: dict) -> dict:
        path = self._dashboard_path(params, credentials)
        body = _pick(params, *_DASHBOARD_FIELDS)
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._request("PUT", path, credentials, json=body)
        return {"dashboard": data or {}}

    def _delete_dashboard(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._dashboard_path(params, credentials), credentials)
        return {"deleted": True, "dashboard_id": params["dashboard_id"]}

    # -- Discover saved queries / Explore -----------------------------------

    def _saved_query_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "query_id")
        org = self._org_path(credentials)
        return f"{org}/discover/saved/{_seg(params['query_id'])}/"

    def _list_saved_queries(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "query", "sortBy")
        query["per_page"] = _page_size(params)
        return self._list(
            f"{self._org_path(credentials)}/discover/saved/",
            params,
            credentials,
            "saved_queries",
            query,
        )

    def _get_saved_query(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", self._saved_query_path(params, credentials), credentials
        )
        return {"saved_query": data or {}}

    def _create_saved_query(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        data = self._request(
            "POST",
            f"{self._org_path(credentials)}/discover/saved/",
            credentials,
            json=_pick(params, *_SAVED_QUERY_FIELDS),
        )
        return {"saved_query": data or {}}

    def _update_saved_query(self, params: dict, credentials: dict) -> dict:
        path = self._saved_query_path(params, credentials)
        self._require(params, "name")
        data = self._request(
            "PUT", path, credentials, json=_pick(params, *_SAVED_QUERY_FIELDS)
        )
        return {"saved_query": data or {}}

    def _delete_saved_query(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE", self._saved_query_path(params, credentials), credentials
        )
        return {"deleted": True, "query_id": params["query_id"]}

    def _list_organization_tags(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/tags/",
            credentials,
            params=_pick(
                params,
                "project",
                "environment",
                "statsPeriod",
                "start",
                "end",
                "dataset",
            )
            or None,
        )
        return {"tags": data if isinstance(data, list) else []}

    def _trace_path(self, params: dict, credentials: dict, kind: str) -> str:
        self._require(params, "trace_id")
        return f"{self._org_path(credentials)}/{kind}/{_seg(params['trace_id'])}/"

    def _get_trace(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "statsPeriod", "start", "end", "errorId")
        if not params.get("start") and not params.get("statsPeriod"):
            query["statsPeriod"] = "14d"
        data = self._request(
            "GET",
            self._trace_path(params, credentials, "trace"),
            credentials,
            params=query,
        )
        return {"trace": data if data is not None else []}

    def _get_trace_meta(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "statsPeriod", "start", "end")
        if not params.get("start") and not params.get("statsPeriod"):
            query["statsPeriod"] = "14d"
        data = self._request(
            "GET",
            self._trace_path(params, credentials, "trace-meta"),
            credentials,
            params=query,
        )
        return {"meta": data or {}}

    def _get_events_timeseries(self, params: dict, credentials: dict) -> dict:
        self._require(params, "dataset")
        query = _pick(
            params,
            "dataset",
            "yAxis",
            "query",
            "project",
            "environment",
            "statsPeriod",
            "start",
            "end",
            "interval",
            "groupBy",
            "topEvents",
            "sort",
        )
        if not params.get("start") and not params.get("statsPeriod"):
            query["statsPeriod"] = "24h"
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/events-timeseries/",
            credentials,
            params=query,
        )
        return {"timeseries": data or {}}

    def _list_trace_item_attributes(self, params: dict, credentials: dict) -> dict:
        self._require(params, "dataset")
        return self._list(
            f"{self._org_path(credentials)}/trace-items/attributes/",
            params,
            credentials,
            "attributes",
            _pick(
                params,
                "dataset",
                "attributeType",
                "substringMatch",
                "query",
                "project",
                "environment",
                "statsPeriod",
            ),
        )

    # -- Session replays ----------------------------------------------------

    def _list_enveloped(
        self,
        path: str,
        params: dict,
        credentials: dict,
        key: str,
        query: Optional[dict] = None,
    ) -> dict:
        query = dict(query or {})
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        resp = self._request(
            "GET", path, credentials, return_response=True, params=query or None
        )
        body = resp.json() if resp.content else {}
        items = body.get("data") if isinstance(body, dict) else None
        return {
            key: items if isinstance(items, list) else [],
            "next_cursor": self._parse_next_cursor(resp.headers.get("Link")),
        }

    def _replay_path(self, params: dict, credentials: dict) -> str:
        path = self._project_path(params, credentials)
        self._require(params, "replay_id")
        return f"{path}/replays/{_seg(params['replay_id'])}/"

    @staticmethod
    def _replay_query(params: dict) -> dict:
        return _pick(
            params, "project", "environment", "statsPeriod", "start", "end", "query"
        )

    def _list_replays(self, params: dict, credentials: dict) -> dict:
        query = self._replay_query(params)
        query.update(_pick(params, "field", "sort"))
        query["per_page"] = _page_size(params)
        return self._list_enveloped(
            f"{self._org_path(credentials)}/replays/",
            params,
            credentials,
            "replays",
            query,
        )

    def _get_replay(self, params: dict, credentials: dict) -> dict:
        self._require(params, "replay_id")
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/replays/{_seg(params['replay_id'])}/",
            credentials,
            params=_pick(params, "field", "project", "statsPeriod") or None,
        )
        return {"replay": (data or {}).get("data") or {}}

    def _get_replay_count(self, params: dict, credentials: dict) -> dict:
        self._require(params, "query")
        query = self._replay_query(params)
        query["data_source"] = params.get("data_source") or "errors"
        if params.get("returnIds"):
            query["returnIds"] = "true"
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/replay-count/",
            credentials,
            params=query,
        )
        return {"counts": data or {}}

    def _list_replay_selectors(self, params: dict, credentials: dict) -> dict:
        query = self._replay_query(params)
        query.update(_pick(params, "sort"))
        query["per_page"] = _page_size(params)
        return self._list_enveloped(
            f"{self._org_path(credentials)}/replay-selectors/",
            params,
            credentials,
            "selectors",
            query,
        )

    def _list_replay_clicks(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "query", "environment")
        query["per_page"] = _page_size(params)
        return self._list_enveloped(
            f"{self._replay_path(params, credentials)}clicks/",
            params,
            credentials,
            "clicks",
            query,
        )

    def _list_replay_viewers(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", f"{self._replay_path(params, credentials)}viewed-by/", credentials
        )
        viewed = ((data or {}).get("data") or {}).get("viewed_by")
        return {"viewers": viewed if isinstance(viewed, list) else []}

    def _delete_replay(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._replay_path(params, credentials), credentials)
        return {"deleted": True, "replay_id": params["replay_id"]}

    def _list_replay_deletion_jobs(self, params: dict, credentials: dict) -> dict:
        return self._list_enveloped(
            f"{self._project_path(params, credentials)}/replays/jobs/delete/",
            params,
            credentials,
            "jobs",
        )

    def _get_replay_deletion_job(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        self._require(params, "job_id")
        data = self._request(
            "GET",
            f"{path}/replays/jobs/delete/{_seg(params['job_id'])}/",
            credentials,
        )
        return {"job": (data or {}).get("data") or {}}

    def _create_replay_deletion_job(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        self._require(params, "rangeStart", "rangeEnd")
        payload = {
            "rangeStart": params["rangeStart"],
            "rangeEnd": params["rangeEnd"],
            "environments": params.get("environments") or [],
            "query": params.get("query") or "",
        }
        data = self._request(
            "POST",
            f"{path}/replays/jobs/delete/",
            credentials,
            json={"data": payload},
        )
        return {"job": (data or {}).get("data") or {}}

    # -- Integrations -------------------------------------------------------

    def _integration_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "integration_id")
        org = self._org_path(credentials)
        return f"{org}/integrations/{_seg(params['integration_id'])}/"

    def _list_integrations(self, params: dict, credentials: dict) -> dict:
        result = self._list(
            f"{self._org_path(credentials)}/integrations/",
            params,
            credentials,
            "integrations",
            _pick(params, "providerKey", "features"),
        )
        # ``configData`` and ``configOrganization`` can hold provider API keys.
        result["integrations"] = [
            scrub.drop(i, _INTEGRATION_SECRETS) for i in result["integrations"]
        ]
        return result

    def _get_integration(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", self._integration_path(params, credentials), credentials
        )
        # ``configData`` and ``configOrganization`` can hold provider API keys.
        return {"integration": scrub.drop(data or {}, _INTEGRATION_SECRETS)}

    def _delete_integration(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE", self._integration_path(params, credentials), credentials
        )
        return {"deleted": True, "integration_id": params["integration_id"]}

    def _list_integration_repositories(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "search")
        if params.get("installableOnly"):
            query["installableOnly"] = "true"
        data = self._request(
            "GET",
            f"{self._integration_path(params, credentials)}repos/",
            credentials,
            params=query or None,
        )
        repos = (data or {}).get("repos") if isinstance(data, dict) else data
        return {"repositories": repos if isinstance(repos, list) else []}

    def _list_integration_channels(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._integration_path(params, credentials)}channels/",
            credentials,
        )
        if isinstance(data, dict):
            data = data.get("results", data.get("channels"))
        return {"channels": data if isinstance(data, list) else []}

    def _validate_integration_channel(self, params: dict, credentials: dict) -> dict:
        path = self._integration_path(params, credentials)
        self._require(params, "channel")
        data = self._request(
            "GET",
            f"{path}channel-validate/",
            credentials,
            params={"channel": params["channel"]},
        )
        return {"validation": data or {}}

    def _list_integration_providers(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/config/integrations/",
            credentials,
            params=_pick(params, "providerKey") or None,
        )
        providers = (data or {}).get("providers") if isinstance(data, dict) else data
        return {"providers": providers if isinstance(providers, list) else []}

    def _list_sentry_apps(self, params: dict, credentials: dict) -> dict:
        result = self._list(
            f"{self._org_path(credentials)}/sentry-apps/", params, credentials, "apps"
        )
        # ``clientSecret`` is the OAuth secret; ``webhookHeaders`` holds webhook auth.
        result["apps"] = [scrub.drop(a, _SENTRY_APP_SECRETS) for a in result["apps"]]
        return result

    def _list_sentry_app_installations(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._org_path(credentials)}/sentry-app-installations/",
            params,
            credentials,
            "installations",
        )

    def _list_sentry_app_components(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._org_path(credentials)}/sentry-app-components/",
            params,
            credentials,
            "components",
        )

    def _code_mapping_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "config_id")
        org = self._org_path(credentials)
        return f"{org}/code-mappings/{_seg(params['config_id'])}/"

    def _list_code_mappings(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "integrationId", "project")
        query["per_page"] = _page_size(params)
        return self._list(
            f"{self._org_path(credentials)}/code-mappings/",
            params,
            credentials,
            "code_mappings",
            query,
        )

    def _create_code_mapping(self, params: dict, credentials: dict) -> dict:
        self._require(
            params,
            "project_id",
            "repository_id",
            "stack_root",
            "source_root",
            "integration_id",
        )
        body = _pick(params, *_CODE_MAPPING_FIELDS, "integration_id")
        data = self._request(
            "POST",
            f"{self._org_path(credentials)}/code-mappings/",
            credentials,
            json=body,
        )
        return {"code_mapping": data or {}}

    def _update_code_mapping(self, params: dict, credentials: dict) -> dict:
        path = self._code_mapping_path(params, credentials)
        self._require(
            params, "project_id", "repository_id", "stack_root", "source_root"
        )
        data = self._request(
            "PUT", path, credentials, json=_pick(params, *_CODE_MAPPING_FIELDS)
        )
        return {"code_mapping": data or {}}

    def _delete_code_mapping(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE", self._code_mapping_path(params, credentials), credentials
        )
        return {"deleted": True, "config_id": params["config_id"]}

    def _list_codeowners_associations(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/codeowners-associations/",
            credentials,
            params=_pick(params, "provider") or None,
        )
        return {"associations": data or {}}

    def _external_user_body(self, params: dict) -> dict:
        self._require(params, "user_id", "external_name", "provider", "integration_id")
        return _pick(
            params,
            "user_id",
            "external_name",
            "provider",
            "integration_id",
            "external_id",
        )

    def _external_user_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "external_user_id")
        org = self._org_path(credentials)
        return f"{org}/external-users/{_seg(params['external_user_id'])}/"

    def _create_external_user(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST",
            f"{self._org_path(credentials)}/external-users/",
            credentials,
            json=self._external_user_body(params),
        )
        return {"external_user": data or {}}

    def _update_external_user(self, params: dict, credentials: dict) -> dict:
        path = self._external_user_path(params, credentials)
        body = self._external_user_body(params)
        if not str(params["external_user_id"]).isdigit():
            raise ExecutionError(BAD_REQUEST, "external_user_id must be numeric")
        body["id"] = int(params["external_user_id"])
        data = self._request("PUT", path, credentials, json=body)
        return {"external_user": data or {}}

    def _delete_external_user(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE", self._external_user_path(params, credentials), credentials
        )
        return {"deleted": True, "external_user_id": params["external_user_id"]}

    def _external_team_body(self, params: dict) -> dict:
        self._require(params, "team_id", "external_name", "provider", "integration_id")
        return _pick(
            params,
            "team_id",
            "external_name",
            "provider",
            "integration_id",
            "external_id",
        )

    def _external_team_path(self, params: dict, credentials: dict) -> str:
        path = self._team_path(params, credentials)
        self._require(params, "external_team_id")
        return f"{path}/external-teams/{_seg(params['external_team_id'])}/"

    def _create_external_team(self, params: dict, credentials: dict) -> dict:
        path = self._team_path(params, credentials)
        data = self._request(
            "POST",
            f"{path}/external-teams/",
            credentials,
            json=self._external_team_body(params),
        )
        return {"external_team": data or {}}

    def _update_external_team(self, params: dict, credentials: dict) -> dict:
        path = self._external_team_path(params, credentials)
        data = self._request(
            "PUT", path, credentials, json=self._external_team_body(params)
        )
        return {"external_team": data or {}}

    def _delete_external_team(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE", self._external_team_path(params, credentials), credentials
        )
        return {"deleted": True, "external_team_id": params["external_team_id"]}

    def _link_project_repository(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        self._require(params, "repositoryId")
        data = self._request(
            "POST",
            f"{path}/repo/",
            credentials,
            json={"repositoryId": params["repositoryId"]},
        )
        return {"repository": data or {}}

    def _get_stacktrace_link(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        self._require(params, "file")
        data = self._request(
            "GET",
            f"{path}/stacktrace-link/",
            credentials,
            params=_pick(
                params, "file", "platform", "absPath", "commitId", "module", "lineNo"
            ),
        )
        return {"link": data or {}}

    def _issue_integration_path(self, params: dict, credentials: dict) -> str:
        path = self._issue_path(params, credentials)
        self._require(params, "integration_id")
        return f"{path}/integrations/{_seg(params['integration_id'])}/"

    def _list_issue_integrations(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._issue_path(params, credentials)}/integrations/",
            params,
            credentials,
            "integrations",
        )

    def _get_issue_integration_config(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            self._issue_integration_path(params, credentials),
            credentials,
            params={"action": params.get("action") or "create"},
        )
        # ``configData`` and ``configOrganization`` can hold provider API keys.
        return {"config": scrub.drop(data or {}, _INTEGRATION_SECRETS)}

    @staticmethod
    def _external_issue_body(params: dict, *names: str) -> dict:
        fields = params.get("fields") or {}
        if not isinstance(fields, dict):
            raise ExecutionError(BAD_REQUEST, "fields must be an object")
        return {**fields, **_pick(params, *names)}

    def _create_external_issue(self, params: dict, credentials: dict) -> dict:
        path = self._issue_integration_path(params, credentials)
        self._require(params, "title")
        body = self._external_issue_body(params, "title", "description")
        data = self._request("POST", path, credentials, json=body)
        return {"external_issue": data or {}}

    def _link_external_issue(self, params: dict, credentials: dict) -> dict:
        path = self._issue_integration_path(params, credentials)
        self._require(params, "externalIssue")
        body = self._external_issue_body(params, "externalIssue", "repo", "comment")
        data = self._request("PUT", path, credentials, json=body)
        return {"external_issue": data or {}}

    def _unlink_external_issue(self, params: dict, credentials: dict) -> dict:
        path = self._issue_integration_path(params, credentials)
        self._require(params, "external_issue_id")
        self._request(
            "DELETE",
            path,
            credentials,
            params={"externalIssue": params["external_issue_id"]},
        )
        return {"unlinked": True, "external_issue_id": params["external_issue_id"]}

    # -- Alerting: detectors, workflows, notification actions ---------------

    def _id_list(self, params: dict, name: str) -> list:
        ids = params.get(name)
        if not isinstance(ids, list) or not ids or any(i in (None, "") for i in ids):
            raise ExecutionError(BAD_REQUEST, f"{name} must be a non-empty list")
        if len(ids) > 100:
            raise ExecutionError(BAD_REQUEST, f"{name} accepts at most 100 IDs")
        return [str(i) for i in ids]

    def _enabled_flag(self, params: dict) -> bool:
        if not isinstance(params.get("enabled"), bool):
            raise ExecutionError(BAD_REQUEST, "enabled is required")
        return params["enabled"]

    def _detector_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "detector_id")
        org = self._org_path(credentials)
        return f"{org}/detectors/{_seg(params['detector_id'])}/"

    def _list_detectors(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "project", "query", "type", "sortBy")
        if params.get("enabled") is not None:
            query["enabled"] = "true" if params["enabled"] else "false"
        query["per_page"] = _page_size(params)
        return self._list(
            f"{self._org_path(credentials)}/detectors/",
            params,
            credentials,
            "detectors",
            query,
        )

    def _get_detector(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", self._detector_path(params, credentials), credentials
        )
        return {"detector": data or {}}

    def _create_detector(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project_slug", "name", "type")
        _, org = self._creds(credentials)
        data = self._request(
            "POST",
            f"/organizations/{_seg(org)}/projects/{_seg(params['project_slug'])}"
            "/detectors/",
            credentials,
            json=_pick(params, *_DETECTOR_FIELDS),
        )
        return {"detector": data or {}}

    def _update_detector(self, params: dict, credentials: dict) -> dict:
        path = self._detector_path(params, credentials)
        self._require(params, "name", "type")
        data = self._request(
            "PUT", path, credentials, json=_pick(params, *_DETECTOR_FIELDS)
        )
        return {"detector": data or {}}

    def _delete_detector(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._detector_path(params, credentials), credentials)
        return {"deleted": True, "detector_id": params["detector_id"]}

    def _bulk_update_detectors(self, params: dict, credentials: dict) -> dict:
        ids = self._id_list(params, "detector_ids")
        enabled = self._enabled_flag(params)
        data = self._request(
            "PUT",
            f"{self._org_path(credentials)}/detectors/",
            credentials,
            params={"id": ids},
            json={"enabled": enabled},
        )
        return {
            "detectors": data if isinstance(data, list) else [],
            "detector_ids": ids,
        }

    def _bulk_delete_detectors(self, params: dict, credentials: dict) -> dict:
        ids = self._id_list(params, "detector_ids")
        self._request(
            "DELETE",
            f"{self._org_path(credentials)}/detectors/",
            credentials,
            params={"id": ids},
        )
        return {"deleted": True, "detector_ids": ids}

    def _workflow_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "workflow_id")
        org = self._org_path(credentials)
        return f"{org}/workflows/{_seg(params['workflow_id'])}/"

    def _list_workflows(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "project", "query", "detector", "sortBy")
        query["per_page"] = _page_size(params)
        return self._list(
            f"{self._org_path(credentials)}/workflows/",
            params,
            credentials,
            "workflows",
            query,
        )

    def _get_workflow(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", self._workflow_path(params, credentials), credentials
        )
        return {"workflow": data or {}}

    def _create_workflow(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name")
        data = self._request(
            "POST",
            f"{self._org_path(credentials)}/workflows/",
            credentials,
            json=_pick(params, *_WORKFLOW_FIELDS),
        )
        return {"workflow": data or {}}

    def _update_workflow(self, params: dict, credentials: dict) -> dict:
        path = self._workflow_path(params, credentials)
        self._require(params, "name")
        data = self._request(
            "PUT", path, credentials, json=_pick(params, *_WORKFLOW_FIELDS)
        )
        return {"workflow": data or {}}

    def _delete_workflow(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._workflow_path(params, credentials), credentials)
        return {"deleted": True, "workflow_id": params["workflow_id"]}

    def _bulk_update_workflows(self, params: dict, credentials: dict) -> dict:
        ids = self._id_list(params, "workflow_ids")
        enabled = self._enabled_flag(params)
        data = self._request(
            "PUT",
            f"{self._org_path(credentials)}/workflows/",
            credentials,
            params={"id": ids},
            json={"enabled": enabled},
        )
        return {
            "workflows": data if isinstance(data, list) else [],
            "workflow_ids": ids,
        }

    def _bulk_delete_workflows(self, params: dict, credentials: dict) -> dict:
        ids = self._id_list(params, "workflow_ids")
        self._request(
            "DELETE",
            f"{self._org_path(credentials)}/workflows/",
            credentials,
            params={"id": ids},
        )
        return {"deleted": True, "workflow_ids": ids}

    def _notification_action_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "action_id")
        org = self._org_path(credentials)
        return f"{org}/notifications/actions/{_seg(params['action_id'])}/"

    def _notification_action_body(self, params: dict) -> dict:
        self._require(params, "service_type")
        body = _pick(params, *_NOTIFICATION_ACTION_FIELDS)
        body.setdefault("trigger_type", "spike-protection")
        return body

    def _list_notification_actions(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._org_path(credentials)}/notifications/actions/",
            params,
            credentials,
            "actions",
            _pick(params, "project", "triggerType"),
        )

    def _get_notification_action(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", self._notification_action_path(params, credentials), credentials
        )
        return {"action": data or {}}

    def _create_notification_action(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "POST",
            f"{self._org_path(credentials)}/notifications/actions/",
            credentials,
            json=self._notification_action_body(params),
        )
        return {"action": data or {}}

    def _update_notification_action(self, params: dict, credentials: dict) -> dict:
        path = self._notification_action_path(params, credentials)
        data = self._request(
            "PUT", path, credentials, json=self._notification_action_body(params)
        )
        return {"action": data or {}}

    def _delete_notification_action(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE", self._notification_action_path(params, credentials), credentials
        )
        return {"deleted": True, "action_id": params["action_id"]}

    def _spike_protection(self, method: str, params: dict, credentials: dict) -> dict:
        projects = params.get("projects")
        if not isinstance(projects, list) or not projects:
            raise ExecutionError(BAD_REQUEST, "projects must be a non-empty list")
        data = self._request(
            method,
            f"{self._org_path(credentials)}/spike-protections/",
            credentials,
            json={"projects": projects},
        )
        return {"projects": projects, "result": data or {}}

    def _enable_spike_protection(self, params: dict, credentials: dict) -> dict:
        return {"enabled": True, **self._spike_protection("POST", params, credentials)}

    def _disable_spike_protection(self, params: dict, credentials: dict) -> dict:
        return {
            "enabled": False,
            **self._spike_protection("DELETE", params, credentials),
        }

    # -- Feature flag audit logs --------------------------------------------

    def _list_flag_logs(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, "flag", "provider", "statsPeriod", "start", "end", "sort")
        query["per_page"] = _page_size(params)
        return self._list_enveloped(
            f"{self._org_path(credentials)}/flags/logs/",
            params,
            credentials,
            "logs",
            query,
        )

    def _get_flag_log(self, params: dict, credentials: dict) -> dict:
        self._require(params, "flag_log_id")
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/flags/logs/{_seg(params['flag_log_id'])}/",
            credentials,
        )
        return {"log": (data or {}).get("data") or {}}

    # -- Project configuration: CODEOWNERS, filters, symbol sources ---------

    def _codeowners_path(self, params: dict, credentials: dict) -> str:
        path = self._project_path(params, credentials)
        self._require(params, "codeowners_id")
        return f"{path}/codeowners/{_seg(params['codeowners_id'])}/"

    def _list_project_codeowners(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._project_path(params, credentials)}/codeowners/",
            credentials,
            params=_pick(params, "expand") or None,
        )
        return {"codeowners": data if isinstance(data, list) else []}

    def _get_project_codeowners(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", self._codeowners_path(params, credentials), credentials
        )
        return {"codeowners": data or {}}

    def _create_project_codeowners(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        self._require(params, "raw", "codeMappingId")
        data = self._request(
            "POST",
            f"{path}/codeowners/",
            credentials,
            json=_pick(params, "raw", "codeMappingId"),
        )
        return {"codeowners": data or {}}

    def _update_project_codeowners(self, params: dict, credentials: dict) -> dict:
        path = self._codeowners_path(params, credentials)
        body = _pick(params, "raw", "codeMappingId")
        if not body:
            raise ExecutionError(BAD_REQUEST, "raw or codeMappingId is required")
        data = self._request("PUT", path, credentials, json=body)
        return {"codeowners": data or {}}

    def _delete_project_codeowners(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._codeowners_path(params, credentials), credentials)
        return {"deleted": True, "codeowners_id": params["codeowners_id"]}

    def _inbound_filter_path(self, params: dict, credentials: dict) -> str:
        path = self._project_path(params, credentials)
        self._require(params, "filter_id")
        return f"{path}/custom-inbound-filters/{_seg(params['filter_id'])}/"

    def _inbound_filter_body(self, params: dict) -> dict:
        self._require(params, "filter_id", "dataType")
        if not isinstance(params.get("conditions"), list) or not params["conditions"]:
            raise ExecutionError(BAD_REQUEST, "conditions must be a non-empty list")
        body = {"id": params["filter_id"]}
        body.update(_pick(params, "dataType", "conditions", "name", "active"))
        return body

    def _list_custom_inbound_filters(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._project_path(params, credentials)}/custom-inbound-filters/",
            credentials,
        )
        return {"filters": data if isinstance(data, list) else []}

    def _get_custom_inbound_filter(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET", self._inbound_filter_path(params, credentials), credentials
        )
        return {"filter": data or {}}

    def _create_custom_inbound_filter(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        data = self._request(
            "POST",
            f"{path}/custom-inbound-filters/",
            credentials,
            json=self._inbound_filter_body(params),
        )
        return {"filter": data or {}}

    def _update_custom_inbound_filter(self, params: dict, credentials: dict) -> dict:
        path = self._inbound_filter_path(params, credentials)
        data = self._request(
            "PUT", path, credentials, json=self._inbound_filter_body(params)
        )
        return {"filter": data or {}}

    def _delete_custom_inbound_filter(self, params: dict, credentials: dict) -> dict:
        self._request(
            "DELETE", self._inbound_filter_path(params, credentials), credentials
        )
        return {"deleted": True, "filter_id": params["filter_id"]}

    def _list_symbol_sources(self, params: dict, credentials: dict) -> dict:
        query = {"id": params["source_id"]} if params.get("source_id") else None
        data = self._request(
            "GET",
            f"{self._project_path(params, credentials)}/symbol-sources/",
            credentials,
            params=query,
        )
        sources = data if isinstance(data, list) else ([data] if data else [])
        # Symbol sources echo storage creds (password, secret_key, private_key, ...).
        return {"sources": [scrub.drop(s, _SYMBOL_SOURCE_SECRETS) for s in sources]}

    def _symbol_source_body(self, params: dict) -> dict:
        self._require(params, "type", "name")
        body = _pick(params, *_SYMBOL_SOURCE_FIELDS)
        if params.get("source_id"):
            body["id"] = params["source_id"]
        return body

    def _create_symbol_source(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        data = self._request(
            "POST",
            f"{path}/symbol-sources/",
            credentials,
            json=self._symbol_source_body(params),
        )
        # Symbol sources echo storage creds (password, secret_key, private_key, ...).
        return {"source": scrub.drop(data or {}, _SYMBOL_SOURCE_SECRETS)}

    def _update_symbol_source(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        self._require(params, "source_id")
        data = self._request(
            "PUT",
            f"{path}/symbol-sources/",
            credentials,
            params={"id": params["source_id"]},
            json=self._symbol_source_body(params),
        )
        # Symbol sources echo storage creds (password, secret_key, private_key, ...).
        return {"source": scrub.drop(data or {}, _SYMBOL_SOURCE_SECRETS)}

    def _delete_symbol_source(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        self._require(params, "source_id")
        self._request(
            "DELETE",
            f"{path}/symbol-sources/",
            credentials,
            params={"id": params["source_id"]},
        )
        return {"deleted": True, "source_id": params["source_id"]}

    def _bulk_update_project_environments(
        self, params: dict, credentials: dict
    ) -> dict:
        path = self._project_path(params, credentials)
        names = params.get("environmentNames")
        if not isinstance(names, list) or not names:
            raise ExecutionError(
                BAD_REQUEST, "environmentNames must be a non-empty list"
            )
        if not isinstance(params.get("isHidden"), bool):
            raise ExecutionError(BAD_REQUEST, "isHidden is required")
        data = self._request(
            "PUT",
            f"{path}/environments/",
            credentials,
            json={"environmentNames": names, "isHidden": params["isHidden"]},
        )
        return {
            "environments": data if isinstance(data, list) else [],
            "updated": names,
        }

    def _bulk_upsert_code_mappings(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "repository")
        if not isinstance(params.get("mappings"), list) or not params["mappings"]:
            raise ExecutionError(BAD_REQUEST, "mappings must be a non-empty list")
        body = _pick(
            params, "project", "repository", "mappings", "provider", "default_branch"
        )
        data = self._request(
            "POST",
            f"{self._org_path(credentials)}/code-mappings/bulk/",
            credentials,
            json=body,
        )
        return {"result": data or {}}

    def _list_code_mapping_prefixes(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._project_path(params, credentials)}/code-mapping-prefixes/stack/",
            credentials,
        )
        return {"prefixes": data or {}}

    # -- Explore extras -----------------------------------------------------

    @staticmethod
    def _time_filters(params: dict) -> dict:
        return _pick(params, "project", "environment", "statsPeriod", "start", "end")

    def _list_issue_views(self, params: dict, credentials: dict) -> dict:
        return self._list(
            f"{self._org_path(credentials)}/group-search-views/",
            params,
            credentials,
            "views",
            _pick(params, "query", "createdBy", "sort"),
        )

    def _create_issue_view(self, params: dict, credentials: dict) -> dict:
        self._require(params, "name", "query")
        body = _pick(
            params,
            "name",
            "query",
            "projects",
            "environments",
            "timeFilters",
            "querySort",
            "starred",
        )
        body.setdefault("projects", [])
        body.setdefault("environments", [])
        body.setdefault("timeFilters", {"period": "14d"})
        data = self._request(
            "POST",
            f"{self._org_path(credentials)}/group-search-views/",
            credentials,
            json=body,
        )
        return {"view": data or {}}

    def _starred_span(self, method: str, params: dict, credentials: dict) -> dict:
        self._require(params, "project_id", "service_span")
        values = _pick(params, "project_id", "service_span")
        payload = {"json": values} if method == "POST" else {"params": values}
        self._request(
            method,
            f"{self._org_path(credentials)}/starred-service-spans/",
            credentials,
            **payload,
        )
        return values

    def _star_service_span(self, params: dict, credentials: dict) -> dict:
        return {"starred": True, **self._starred_span("POST", params, credentials)}

    def _unstar_service_span(self, params: dict, credentials: dict) -> dict:
        return {"starred": False, **self._starred_span("DELETE", params, credentials)}

    def _get_dropped_events(self, params: dict, credentials: dict) -> dict:
        self._require(params, "dataset")
        query = self._time_filters(params)
        query.update(_pick(params, "dataset", "interval", "outcome", "reason"))
        if not params.get("start") and not params.get("statsPeriod"):
            query["statsPeriod"] = "24h"
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/events-dropped/",
            credentials,
            params=query,
        )
        return {"dropped": data or {}}

    def _list_trace_metrics(self, params: dict, credentials: dict) -> dict:
        query = self._time_filters(params)
        query.update(_pick(params, "query", "sort"))
        if params.get("contextOnly"):
            query["contextOnly"] = "true"
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/trace-items/metrics/",
            credentials,
            params=query or None,
        )
        if isinstance(data, dict):
            data = data.get("data", data.get("metrics"))
        return {"metrics": data if isinstance(data, list) else []}

    def _get_trace_item_stats(self, params: dict, credentials: dict) -> dict:
        if not params.get("statsType"):
            raise ExecutionError(BAD_REQUEST, "statsType is required")
        query = self._time_filters(params)
        query.update(
            _pick(
                params,
                "statsType",
                "itemType",
                "query",
                "substringMatch",
                "traceItemsLimit",
                "cursor",
            )
        )
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/trace-items/stats/",
            credentials,
            params=query,
        )
        return {"stats": data or {}}

    def _list_ai_conversations(self, params: dict, credentials: dict) -> dict:
        query = self._time_filters(params)
        query.update(_pick(params, "query"))
        query["per_page"] = _page_size(params, default=10)
        return self._list(
            f"{self._org_path(credentials)}/agents/conversations/",
            params,
            credentials,
            "conversations",
            query,
        )

    def _get_ai_conversation(self, params: dict, credentials: dict) -> dict:
        self._require(params, "conversation_id")
        query = self._time_filters(params)
        query["view"] = params.get("view") or "timeline"
        if params.get("per_page"):
            query["per_page"] = _page_size(params)
        if params.get("cursor"):
            query["cursor"] = params["cursor"]
        org = self._org_path(credentials)
        resp = self._request(
            "GET",
            f"{org}/agents/conversations/{_seg(params['conversation_id'])}/",
            credentials,
            return_response=True,
            params=query,
        )
        return {
            "conversation": resp.json() if resp.content else {},
            "next_cursor": self._parse_next_cursor(resp.headers.get("Link")),
        }

    def _get_profiling_flamegraph(self, params: dict, credentials: dict) -> dict:
        query = self._time_filters(params)
        query.update(_pick(params, "query", "dataSource", "fingerprint"))
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/profiling/flamegraph/",
            credentials,
            params=query or None,
        )
        return {"flamegraph": data or {}}

    def _get_profiling_chunks(self, params: dict, credentials: dict) -> dict:
        self._require(params, "project", "profiler_id")
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/profiling/chunks/",
            credentials,
            params=_pick(
                params, "project", "profiler_id", "statsPeriod", "start", "end"
            ),
        )
        return {"chunks": data or {}}

    def _get_profile(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        self._require(params, "profile_id")
        data = self._request(
            "GET",
            f"{path}/profiling/profiles/{_seg(params['profile_id'])}/",
            credentials,
        )
        return {"profile": data or {}}

    def _list_seer_models(self, params: dict, credentials: dict) -> dict:
        data = self._request("GET", "/seer/models/", credentials)
        if isinstance(data, dict):
            data = data.get("models", data.get("data"))
        return {"models": data if isinstance(data, list) else []}

    # -- Data forwarding / custom integrations / mobile builds --------------

    def _forwarder_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "data_forwarder_id")
        org = self._org_path(credentials)
        return f"{org}/forwarding/{_seg(params['data_forwarder_id'])}/"

    def _list_data_forwarders(self, params: dict, credentials: dict) -> dict:
        result = self._list(
            f"{self._org_path(credentials)}/forwarding/",
            params,
            credentials,
            "forwarders",
        )
        result["forwarders"] = [_scrub_forwarder(f) for f in result["forwarders"]]
        return result

    def _create_data_forwarder(self, params: dict, credentials: dict) -> dict:
        self._require(params, "organization_id", "provider", "config")
        data = self._request(
            "POST",
            f"{self._org_path(credentials)}/forwarding/",
            credentials,
            json=_pick(params, "organization_id", *_FORWARDER_FIELDS),
        )
        return {"forwarder": _scrub_forwarder(data or {})}

    def _update_data_forwarder(self, params: dict, credentials: dict) -> dict:
        path = self._forwarder_path(params, credentials)
        self._require(params, "organization_id", "provider")
        data = self._request(
            "PUT",
            path,
            credentials,
            json=_pick(params, "organization_id", *_FORWARDER_FIELDS),
        )
        return {"forwarder": _scrub_forwarder(data or {})}

    def _delete_data_forwarder(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._forwarder_path(params, credentials), credentials)
        return {"deleted": True, "data_forwarder_id": params["data_forwarder_id"]}

    def _sentry_app_path(self, params: dict) -> str:
        self._require(params, "sentry_app_slug")
        return f"/sentry-apps/{_seg(params['sentry_app_slug'])}/"

    def _owned_sentry_app(self, params: dict, credentials: dict) -> dict:
        _, org = self._creds(credentials)
        data = self._request("GET", self._sentry_app_path(params), credentials)
        owner = (data or {}).get("owner") if isinstance(data, dict) else None
        owner = owner if isinstance(owner, dict) else {}
        if org not in (owner.get("slug"), str(owner.get("id"))):
            raise ExecutionError(
                NOT_FOUND,
                f"sentry app {params['sentry_app_slug']!r} is not owned by {org!r}",
            )
        return data

    def _get_sentry_app(self, params: dict, credentials: dict) -> dict:
        data = self._owned_sentry_app(params, credentials)
        # ``clientSecret`` is the OAuth secret; ``webhookHeaders`` holds webhook auth.
        return {"app": scrub.drop(data, _SENTRY_APP_SECRETS)}

    def _update_sentry_app(self, params: dict, credentials: dict) -> dict:
        path = self._sentry_app_path(params)
        self._require(params, "name")
        if not isinstance(params.get("scopes"), list):
            raise ExecutionError(BAD_REQUEST, "scopes is required")
        self._owned_sentry_app(params, credentials)
        data = self._request(
            "PUT", path, credentials, json=_pick(params, *_SENTRY_APP_FIELDS)
        )
        # ``clientSecret`` is the OAuth secret; ``webhookHeaders`` holds webhook auth.
        return {"app": scrub.drop(data or {}, _SENTRY_APP_SECRETS)}

    def _delete_sentry_app(self, params: dict, credentials: dict) -> dict:
        self._owned_sentry_app(params, credentials)
        self._request("DELETE", self._sentry_app_path(params), credentials)
        return {"deleted": True, "sentry_app_slug": params["sentry_app_slug"]}

    def _update_repository_settings(self, params: dict, credentials: dict) -> dict:
        ids = params.get("repositoryIds")
        if not isinstance(ids, list) or not ids:
            raise ExecutionError(BAD_REQUEST, "repositoryIds must be a non-empty list")
        body = _pick(params, "repositoryIds", "enabledCodeReview", "codeReviewTriggers")
        if len(body) == 1:
            raise ExecutionError(
                BAD_REQUEST, "enabledCodeReview or codeReviewTriggers is required"
            )
        data = self._request(
            "PUT",
            f"{self._org_path(credentials)}/repos/settings/",
            credentials,
            json=body,
        )
        return {"repositories": data if isinstance(data, list) else data or {}}

    def _delete_issue_external_issue(self, params: dict, credentials: dict) -> dict:
        path = self._issue_path(params, credentials)
        self._require(params, "external_issue_id")
        self._request(
            "DELETE",
            f"{path}/external-issues/{_seg(params['external_issue_id'])}/",
            credentials,
        )
        return {"deleted": True, "external_issue_id": params["external_issue_id"]}

    def _artifact_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "artifact_id")
        org = self._org_path(credentials)
        return f"{org}/preprodartifacts/{_seg(params['artifact_id'])}"

    def _get_build_install_details(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._artifact_path(params, credentials)}/install-details/",
            credentials,
        )
        return {"install": data or {}}

    def _get_build_size_analysis(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._artifact_path(params, credentials)}/size-analysis/",
            credentials,
            params=_pick(params, "baseArtifactId") or None,
        )
        return {"analysis": data or {}}

    def _get_latest_installable_build(self, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        self._require(params, "appId", "platform")
        data = self._request(
            "GET",
            f"{path}/preprodartifacts/build-distribution/latest/",
            credentials,
            params=_pick(
                params,
                "appId",
                "platform",
                "buildVersion",
                "buildNumber",
                "buildConfiguration",
            ),
        )
        return {"build": data or {}}

    def _get_size_status_check_rules(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._project_path(params, credentials)}"
            "/preprod/size-analysis/status-check-rules/",
            credentials,
        )
        return {"rules": data or {}}

    def _skip_status_check(self, kind: str, params: dict, credentials: dict) -> dict:
        path = self._project_path(params, credentials)
        self._require(params, "sha", "repository", "provider")
        body = _pick(params, "sha", "repository", "provider")
        data = self._request(
            "POST",
            f"{path}/preprod/{kind}/status-checks/skip/",
            credentials,
            json=body,
        )
        return {"skipped": True, **body, "result": data or {}}

    def _skip_size_status_check(self, params: dict, credentials: dict) -> dict:
        return self._skip_status_check("size-analysis", params, credentials)

    def _snapshot_path(self, params: dict, credentials: dict) -> str:
        self._require(params, "snapshot_id")
        org = self._org_path(credentials)
        return f"{org}/preprodartifacts/snapshots/{_seg(params['snapshot_id'])}/"

    @staticmethod
    def _compact(params: dict) -> dict:
        return {"compact_metadata": "1"} if params.get("compact_metadata") else {}

    def _get_snapshot(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            self._snapshot_path(params, credentials),
            credentials,
            params=self._compact(params) or None,
        )
        return {"snapshot": data or {}}

    def _get_latest_base_snapshot(self, params: dict, credentials: dict) -> dict:
        self._require(params, "app_id")
        query = _pick(params, "app_id", "branch", "project")
        query.update(self._compact(params))
        data = self._request(
            "GET",
            f"{self._org_path(credentials)}/preprodartifacts/snapshots/latest-base/",
            credentials,
            params=query,
        )
        return {"snapshot": data or {}}

    def _delete_snapshot(self, params: dict, credentials: dict) -> dict:
        self._request("DELETE", self._snapshot_path(params, credentials), credentials)
        return {"deleted": True, "snapshot_id": params["snapshot_id"]}

    def _get_snapshot_status_check_rules(self, params: dict, credentials: dict) -> dict:
        data = self._request(
            "GET",
            f"{self._project_path(params, credentials)}"
            "/preprod/snapshots/status-check-rules/",
            credentials,
        )
        return {"rules": data or {}}

    def _skip_snapshot_status_check(self, params: dict, credentials: dict) -> dict:
        return self._skip_status_check("snapshots", params, credentials)
