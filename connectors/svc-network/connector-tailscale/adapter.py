"""Tailscale connector adapter — pure business logic, no gRPC/proto.

Tailscale v2 REST API at https://api.tailscale.com/api/v2/. Auth is a bearer
token (``tskey-api-...``); the tailnet name is configured per-credential and
embedded in the path of tailnet-scoped routes. Device-scoped routes do not
embed the tailnet.

Docs: https://tailscale.com/api
"""

import base64
import re
from typing import Any
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.tailscale.com/api/v2"

_FILTER_FIELD = re.compile(r"^[A-Za-z][A-Za-z0-9]*$")


_USER_ROLES = (
    "owner",
    "member",
    "admin",
    "it-admin",
    "network-admin",
    "billing-admin",
    "auditor",
)
_INVITE_ROLES = _USER_ROLES[1:]


_TAILNET_SETTING_FIELDS = (
    "aclsExternallyManagedOn",
    "aclsExternalLink",
    "adminConsoleSessionTimeoutMinutes",
    "devicesApprovalOn",
    "devicesAutoUpdatesOn",
    "devicesKeyDurationDays",
    "usersApprovalOn",
    "usersRoleAllowedToJoinExternalTailnets",
    "networkFlowLoggingOn",
    "routeSelection",
    "postureIdentityCollectionOn",
    "httpsEnabled",
)


_CONTACT_TYPES = ("account", "support", "security")


_POSTURE_PROVIDERS = ("falcon", "intune", "jamfpro", "kandji", "kolide", "sentinelone")
_POSTURE_FIELDS = ["provider", "cloudId", "clientId", "tenantId", "clientSecret"]


_LOG_TYPES = ("configuration", "network")
_LOG_STREAM_FIELDS = [
    "destinationType",
    "url",
    "user",
    "token",
    "uploadPeriodMinutes",
    "compressionFormat",
    "s3Bucket",
    "s3Region",
    "s3KeyPrefix",
    "s3AuthenticationType",
    "s3AccessKeyId",
    "s3SecretAccessKey",
    "s3RoleArn",
    "gcsBucket",
    "gcsKeyPrefix",
    "gcsScopes",
    "gcsCredentials",
]
_LOG_STREAM_SECRETS = ["token", "s3SecretAccessKey", "gcsCredentials"]


class TailscaleAdapter:
    def __init__(self):
        self._http_factory = lambda session=None: HTTPClient(
            base_url=API_BASE, session=session
        )

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "tailscale.list_devices", credentials, params={"fields": "default"}
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # devices
            "tailscale.list_devices": self._list_devices,
            "tailscale.get_device": self._get_device,
            "tailscale.delete_device": self._delete_device,
            "tailscale.expire_device_key": self._expire_device_key,
            "tailscale.authorize_device": self._authorize_device,
            "tailscale.set_device_tags": self._set_device_tags,
            "tailscale.set_device_name": self._set_device_name,
            "tailscale.get_device_routes": self._get_device_routes,
            "tailscale.set_device_routes": self._set_device_routes,
            "tailscale.set_device_key_expiry": self._set_device_key_expiry,
            "tailscale.set_device_ip": self._set_device_ip,
            "tailscale.get_device_posture_attributes": (
                self._get_device_posture_attributes
            ),
            "tailscale.set_device_posture_attribute": (
                self._set_device_posture_attribute
            ),
            "tailscale.delete_device_posture_attribute": (
                self._delete_device_posture_attribute
            ),
            "tailscale.batch_update_device_posture_attributes": (
                self._batch_update_device_posture_attributes
            ),
            # acl
            "tailscale.get_acl": self._get_acl,
            "tailscale.update_acl": self._update_acl,
            "tailscale.validate_acl": self._validate_acl,
            # keys
            "tailscale.list_keys": self._list_keys,
            "tailscale.get_key": self._get_key,
            "tailscale.create_auth_key": self._create_auth_key,
            "tailscale.revoke_key": self._revoke_key,
            # users
            "tailscale.list_users": self._list_users,
            "tailscale.get_user": self._get_user,
            "tailscale.update_user_role": self._update_user_role,
            "tailscale.approve_user": self._approve_user,
            "tailscale.suspend_user": self._suspend_user,
            "tailscale.restore_user": self._restore_user,
            "tailscale.delete_user": self._delete_user,
            # dns
            "tailscale.get_dns_settings": self._get_dns_settings,
            "tailscale.set_dns_nameservers": self._set_dns_nameservers,
            "tailscale.set_dns_preferences": self._set_dns_preferences,
            "tailscale.set_dns_search_paths": self._set_dns_search_paths,
            # user invites
            "tailscale.list_user_invites": self._list_user_invites,
            "tailscale.create_user_invites": self._create_user_invites,
            "tailscale.get_user_invite": self._get_user_invite,
            "tailscale.delete_user_invite": self._delete_user_invite,
            "tailscale.resend_user_invite": self._resend_user_invite,
            # device invites
            "tailscale.list_device_invites": self._list_device_invites,
            "tailscale.create_device_invites": self._create_device_invites,
            "tailscale.get_device_invite": self._get_device_invite,
            "tailscale.delete_device_invite": self._delete_device_invite,
            "tailscale.resend_device_invite": self._resend_device_invite,
            "tailscale.accept_device_invite": self._accept_device_invite,
            # dns
            "tailscale.get_split_dns": self._get_split_dns,
            "tailscale.update_split_dns": self._update_split_dns,
            "tailscale.set_split_dns": self._set_split_dns,
            "tailscale.get_dns_configuration": self._get_dns_configuration,
            "tailscale.set_dns_configuration": self._set_dns_configuration,
            # trust credentials
            "tailscale.create_oauth_client": self._create_oauth_client,
            "tailscale.create_federated_identity": self._create_federated_identity,
            "tailscale.update_key": self._update_key,
            "tailscale.run_acl_tests": self._run_acl_tests,
            "tailscale.preview_acl_rules": self._preview_acl_rules,
            # settings
            "tailscale.get_tailnet_settings": self._get_tailnet_settings,
            "tailscale.update_tailnet_settings": self._update_tailnet_settings,
            # contacts
            "tailscale.get_contacts": self._get_contacts,
            "tailscale.update_contact": self._update_contact,
            "tailscale.resend_contact_verification": (
                self._resend_contact_verification
            ),
            # webhooks
            "tailscale.list_webhooks": self._list_webhooks,
            "tailscale.get_webhook": self._get_webhook,
            "tailscale.create_webhook": self._create_webhook,
            "tailscale.update_webhook": self._update_webhook,
            "tailscale.delete_webhook": self._delete_webhook,
            "tailscale.test_webhook": self._test_webhook,
            "tailscale.rotate_webhook_secret": self._rotate_webhook_secret,
            # posture integrations
            "tailscale.list_posture_integrations": self._list_posture_integrations,
            "tailscale.get_posture_integration": self._get_posture_integration,
            "tailscale.create_posture_integration": self._create_posture_integration,
            "tailscale.update_posture_integration": self._update_posture_integration,
            "tailscale.delete_posture_integration": self._delete_posture_integration,
            # services
            "tailscale.list_services": self._list_services,
            "tailscale.get_service": self._get_service,
            "tailscale.upsert_service": self._upsert_service,
            "tailscale.delete_service": self._delete_service,
            "tailscale.list_service_hosts": self._list_service_hosts,
            "tailscale.get_service_device_approval": (
                self._get_service_device_approval
            ),
            "tailscale.set_service_device_approval": (
                self._set_service_device_approval
            ),
            # logging
            "tailscale.list_configuration_audit_logs": (
                self._list_configuration_audit_logs
            ),
            "tailscale.list_network_flow_logs": self._list_network_flow_logs,
            "tailscale.get_log_streaming_status": self._get_log_streaming_status,
            "tailscale.get_log_streaming_configuration": (
                self._get_log_streaming_configuration
            ),
            "tailscale.set_log_streaming_configuration": (
                self._set_log_streaming_configuration
            ),
            "tailscale.disable_log_streaming": self._disable_log_streaming,
            "tailscale.create_aws_external_id": self._create_aws_external_id,
            "tailscale.validate_aws_trust_policy": self._validate_aws_trust_policy,
            # oauth apps
            "tailscale.list_oauth_apps": self._list_oauth_apps,
            "tailscale.get_oauth_app": self._get_oauth_app,
            "tailscale.create_oauth_app": self._create_oauth_app,
            "tailscale.update_oauth_app": self._update_oauth_app,
            "tailscale.delete_oauth_app": self._delete_oauth_app,
            # organizations
            "tailscale.list_organization_tailnets": self._list_organization_tailnets,
            "tailscale.create_organization_tailnet": (
                self._create_organization_tailnet
            ),
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    # ---- Auth / HTTP -------------------------------------------------------

    def _http(self, credentials: dict) -> tuple[HTTPClient, str, dict]:
        token = credentials.get("api_key")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing api_key in credentials")
        tailnet = credentials.get("tailnet_name")
        if not tailnet:
            raise ExecutionError(BAD_REQUEST, "missing tailnet_name in credentials")
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        # Tailnet is URL-encoded into the path. The literal "-" passes through
        # quote() unchanged and is preserved as Tailscale's "tailnet of the
        # authenticated user" shortcut.
        return self._http_factory(), _quote(tailnet), headers

    def _tailnet_path(self, tailnet: str, suffix: str) -> str:
        return f"/tailnet/{tailnet}{suffix}"

    # ---- Devices -----------------------------------------------------------

    def _list_devices(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        query = {**_device_filters(params), "fields": params.get("fields") or "all"}
        payload = http.get_json(
            self._tailnet_path(tailnet, "/devices"),
            params=query,
            headers=headers,
        )
        return {"devices": (payload or {}).get("devices") or []}

    def _get_device(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        http, _tailnet, headers = self._http(credentials)
        fields = params.get("fields") or "all"
        payload = http.get_json(
            f"/device/{_quote(device_id)}",
            params={"fields": fields},
            headers=headers,
        )
        return {"device": payload or {}}

    def _delete_device(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        http, _tailnet, headers = self._http(credentials)
        http.delete(f"/device/{_quote(device_id)}", headers=headers)
        return {"ok": True}

    def _expire_device_key(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        http, _tailnet, headers = self._http(credentials)
        http.post(f"/device/{_quote(device_id)}/expire", headers=headers)
        return {"ok": True}

    def _authorize_device(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        if "authorized" not in params:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: authorized")
        http, _tailnet, headers = self._http(credentials)
        http.post(
            f"/device/{_quote(device_id)}/authorized",
            json={"authorized": bool(params["authorized"])},
            headers=headers,
        )
        return {"ok": True}

    def _set_device_tags(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        tags = _required(params, "tags")
        if not isinstance(tags, list):
            raise ExecutionError(BAD_REQUEST, "tags must be an array of strings")
        http, _tailnet, headers = self._http(credentials)
        http.post(
            f"/device/{_quote(device_id)}/tags",
            json={"tags": tags},
            headers=headers,
        )
        return {"ok": True}

    def _set_device_name(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        name = _required(params, "name")
        http, _tailnet, headers = self._http(credentials)
        http.post(
            f"/device/{_quote(device_id)}/name",
            json={"name": name},
            headers=headers,
        )
        return {"ok": True}

    def _get_device_routes(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        http, _tailnet, headers = self._http(credentials)
        payload = http.get_json(
            f"/device/{_quote(device_id)}/routes",
            headers=headers,
        )
        return payload or {"advertisedRoutes": [], "enabledRoutes": []}

    def _set_device_routes(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        routes = _required(params, "routes")
        if not isinstance(routes, list):
            raise ExecutionError(BAD_REQUEST, "routes must be an array of CIDR strings")
        http, _tailnet, headers = self._http(credentials)
        payload = http.post_json(
            f"/device/{_quote(device_id)}/routes",
            json={"routes": routes},
            headers=headers,
        )
        return payload or {"advertisedRoutes": [], "enabledRoutes": []}

    def _set_device_key_expiry(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        disabled = _required_bool(params, "keyExpiryDisabled")
        http, _tailnet, headers = self._http(credentials)
        http.post(
            f"/device/{_quote(device_id)}/key",
            json={"keyExpiryDisabled": disabled},
            headers=headers,
        )
        return {"ok": True}

    def _set_device_ip(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        ipv4 = _required(params, "ipv4")
        http, _tailnet, headers = self._http(credentials)
        http.post(
            f"/device/{_quote(device_id)}/ip",
            json={"ipv4": ipv4},
            headers=headers,
        )
        return {"ok": True}

    def _get_device_posture_attributes(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        http, _tailnet, headers = self._http(credentials)
        payload = http.get_json(
            f"/device/{_quote(device_id)}/attributes",
            headers=headers,
        )
        return payload or {"attributes": {}, "expiries": {}}

    def _set_device_posture_attribute(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        attribute_key = _custom_attribute_key(params)
        if "value" not in params or params["value"] is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: value")
        body = {"value": params["value"], **_pick(params, ["expiry", "comment"])}
        http, _tailnet, headers = self._http(credentials)
        payload = http.post_json(
            f"/device/{_quote(device_id)}/attributes/{_quote(attribute_key)}",
            json=body,
            headers=headers,
        )
        return payload or {"attributes": {}, "expiries": {}}

    def _delete_device_posture_attribute(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        attribute_key = _custom_attribute_key(params)
        http, _tailnet, headers = self._http(credentials)
        http.delete(
            f"/device/{_quote(device_id)}/attributes/{_quote(attribute_key)}",
            headers=headers,
        )
        return {"ok": True}

    def _batch_update_device_posture_attributes(
        self, params: dict, credentials: dict
    ) -> dict:
        nodes = _required_dict(params, "nodes")
        for attributes in nodes.values():
            if not isinstance(attributes, dict):
                raise ExecutionError(
                    BAD_REQUEST, "nodes must map device ids to attribute objects"
                )
            for key in attributes:
                if not str(key).startswith("custom:"):
                    raise ExecutionError(
                        BAD_REQUEST, "posture attribute keys must start with custom:"
                    )
        body = {"nodes": nodes, **_pick(params, ["comment"])}
        http, tailnet, headers = self._http(credentials)
        http.patch(
            self._tailnet_path(tailnet, "/device-attributes"),
            json=body,
            headers=headers,
        )
        return {"ok": True}

    # ---- ACL ---------------------------------------------------------------

    def _get_acl(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        if params.get("details"):
            return self._get_acl_details(http, tailnet, headers)
        fmt = (params.get("format") or "json").lower()
        acl_accept = "application/hujson" if fmt == "hujson" else "application/json"
        resp = http.get(
            self._tailnet_path(tailnet, "/acl"),
            headers={**headers, "Accept": acl_accept},
        )
        if fmt == "hujson":
            policy: Any = resp.text
        else:
            try:
                policy = resp.json() if resp.content else {}
            except ValueError:
                policy = resp.text
        return {
            "policy": policy,
            "etag": resp.headers.get("ETag"),
            "format": fmt,
        }

    def _get_acl_details(self, http: HTTPClient, tailnet: str, headers: dict) -> dict:
        resp = http.get(
            self._tailnet_path(tailnet, "/acl"),
            params={"details": "true"},
            headers={k: v for k, v in headers.items() if k != "Accept"},
        )
        payload = _json_or_none(resp) or {}
        encoded = payload.get("acl") or ""
        return {
            "policy": base64.b64decode(encoded).decode("utf-8") if encoded else "",
            "etag": resp.headers.get("ETag"),
            "format": "hujson",
            "warnings": payload.get("warnings") or [],
            "errors": payload.get("errors") or [],
        }

    def _update_acl(self, params: dict, credentials: dict) -> dict:
        policy = _required(params, "policy")
        http, tailnet, headers = self._http(credentials)
        fmt = (params.get("format") or "hujson").lower()
        content_type = "application/hujson" if fmt == "hujson" else "application/json"
        send_headers = {**headers, "Content-Type": content_type}
        if params.get("etag"):
            send_headers["If-Match"] = str(params["etag"])
        resp = http.request(
            "POST",
            self._tailnet_path(tailnet, "/acl"),
            data=policy if isinstance(policy, str) else None,
            json=None if isinstance(policy, str) else policy,
            headers=send_headers,
        )
        return {"ok": True, "etag": resp.headers.get("ETag")}

    def _validate_acl(self, params: dict, credentials: dict) -> dict:
        policy = _required(params, "policy")
        http, tailnet, headers = self._http(credentials)
        fmt = (params.get("format") or "hujson").lower()
        content_type = "application/hujson" if fmt == "hujson" else "application/json"
        send_headers = {**headers, "Content-Type": content_type}
        resp = http.request(
            "POST",
            self._tailnet_path(tailnet, "/acl/validate"),
            data=policy if isinstance(policy, str) else None,
            json=None if isinstance(policy, str) else policy,
            headers=send_headers,
        )
        body = resp.json() if (resp.content and (resp.text or "").strip()) else {}
        # Tailscale returns 200 with an error body on lint failures.
        if isinstance(body, dict) and body.get("message"):
            return {"ok": False, "errors": [body.get("message")]}
        return {"ok": True}

    # ---- Keys --------------------------------------------------------------

    def _list_keys(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._tailnet_path(tailnet, "/keys"),
            params={"all": "true"} if params.get("all") else None,
            headers=headers,
        )
        keys = (payload or {}).get("keys") or []
        # key is secret material; with all=true this spans every user's keys.
        return {"keys": [scrub.drop(k, ["key"]) for k in keys]}

    def _get_key(self, params: dict, credentials: dict) -> dict:
        key_id = _required(params, "key_id")
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._tailnet_path(tailnet, f"/keys/{_quote(key_id)}"),
            headers=headers,
        )
        # The metadata endpoint doesn't return the secret, but be defensive:
        # if Tailscale ever leaks a "key" field here, drop it so a narrow
        # capability can't extract auth-key secrets. See
        # specs/connector-response-scrubbing.md.
        return scrub.drop(payload or {}, ["key"])

    def _create_auth_key(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        capabilities: dict[str, Any] = {
            "devices": {
                "create": {
                    "reusable": bool(params.get("reusable", False)),
                    "ephemeral": bool(params.get("ephemeral", False)),
                    "preauthorized": bool(params.get("preauthorized", False)),
                }
            }
        }
        if params.get("tags"):
            capabilities["devices"]["create"]["tags"] = list(params["tags"])
        body: dict[str, Any] = {
            "capabilities": capabilities,
            "expirySeconds": int(params.get("expirySeconds", 7776000)),
        }
        if params.get("description"):
            body["description"] = params["description"]
        payload = http.post_json(
            self._tailnet_path(tailnet, "/keys"),
            json=body,
            headers=headers,
        )
        # The "key" field is the one-time-visible secret. The spec requires
        # surfacing it to the caller (the backend audit log redacts it
        # downstream); do NOT scrub here.
        return payload or {}

    def _revoke_key(self, params: dict, credentials: dict) -> dict:
        key_id = _required(params, "key_id")
        http, tailnet, headers = self._http(credentials)
        http.delete(
            self._tailnet_path(tailnet, f"/keys/{_quote(key_id)}"),
            headers=headers,
        )
        return {"ok": True}

    # ---- Users -------------------------------------------------------------

    def _list_users(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        query: dict[str, str] = {}
        if params.get("type"):
            query["type"] = str(params["type"])
        if params.get("role"):
            query["role"] = str(params["role"])
        payload = http.get_json(
            self._tailnet_path(tailnet, "/users"),
            params=query or None,
            headers=headers,
        )
        return {"users": (payload or {}).get("users") or []}

    def _get_user(self, params: dict, credentials: dict) -> dict:
        user_id = _required(params, "user_id")
        http, _tailnet, headers = self._http(credentials)
        payload = http.get_json(f"/users/{_quote(user_id)}", headers=headers)
        return {"user": payload or {}}

    def _update_user_role(self, params: dict, credentials: dict) -> dict:
        user_id = _required(params, "user_id")
        role = _one_of(params, "role", _USER_ROLES)
        http, _tailnet, headers = self._http(credentials)
        http.post(
            f"/users/{_quote(user_id)}/role",
            json={"role": role},
            headers=headers,
        )
        return {"ok": True}

    def _approve_user(self, params: dict, credentials: dict) -> dict:
        return self._user_action(params, credentials, "approve")

    def _suspend_user(self, params: dict, credentials: dict) -> dict:
        return self._user_action(params, credentials, "suspend")

    def _restore_user(self, params: dict, credentials: dict) -> dict:
        return self._user_action(params, credentials, "restore")

    def _delete_user(self, params: dict, credentials: dict) -> dict:
        return self._user_action(params, credentials, "delete")

    def _user_action(self, params: dict, credentials: dict, action: str) -> dict:
        user_id = _required(params, "user_id")
        http, _tailnet, headers = self._http(credentials)
        http.post(f"/users/{_quote(user_id)}/{action}", headers=headers)
        return {"ok": True}

    # ---- DNS ---------------------------------------------------------------

    def _get_dns_settings(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        nameservers = (
            http.get_json(
                self._tailnet_path(tailnet, "/dns/nameservers"),
                headers=headers,
            )
            or {}
        )
        preferences = (
            http.get_json(
                self._tailnet_path(tailnet, "/dns/preferences"),
                headers=headers,
            )
            or {}
        )
        search = (
            http.get_json(
                self._tailnet_path(tailnet, "/dns/searchpaths"),
                headers=headers,
            )
            or {}
        )
        return {
            "nameservers": nameservers.get("dns") or [],
            "magicDNS": bool(preferences.get("magicDNS", False)),
            "searchPaths": search.get("searchPaths") or [],
        }

    def _set_dns_nameservers(self, params: dict, credentials: dict) -> dict:
        dns = _required(params, "dns")
        if not isinstance(dns, list):
            raise ExecutionError(BAD_REQUEST, "dns must be an array of strings")
        http, tailnet, headers = self._http(credentials)
        http.post(
            self._tailnet_path(tailnet, "/dns/nameservers"),
            json={"dns": dns},
            headers=headers,
        )
        return {"ok": True}

    def _set_dns_preferences(self, params: dict, credentials: dict) -> dict:
        if "magicDNS" not in params:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: magicDNS")
        http, tailnet, headers = self._http(credentials)
        http.post(
            self._tailnet_path(tailnet, "/dns/preferences"),
            json={"magicDNS": bool(params["magicDNS"])},
            headers=headers,
        )
        return {"ok": True}

    def _set_dns_search_paths(self, params: dict, credentials: dict) -> dict:
        search = _required(params, "searchPaths")
        if not isinstance(search, list):
            raise ExecutionError(BAD_REQUEST, "searchPaths must be an array of strings")
        http, tailnet, headers = self._http(credentials)
        http.post(
            self._tailnet_path(tailnet, "/dns/searchpaths"),
            json={"searchPaths": search},
            headers=headers,
        )
        return {"ok": True}

    # ---- User invites ------------------------------------------------------

    def _list_user_invites(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._tailnet_path(tailnet, "/user-invites"),
            headers=headers,
        )
        # inviteUrl is a bearer join link; only the create call returns it.
        return {"invites": [scrub.drop(i, ["inviteUrl"]) for i in payload or []]}

    def _create_user_invites(self, params: dict, credentials: dict) -> dict:
        invites = _required_list(params, "invites")
        body = []
        for invite in invites:
            if not isinstance(invite, dict):
                raise ExecutionError(BAD_REQUEST, "invites must be an array of objects")
            entry = _pick(invite, ["role", "email"])
            if "role" in entry and entry["role"] not in _INVITE_ROLES:
                raise ExecutionError(BAD_REQUEST, f"unknown role: {entry['role']}")
            body.append(entry)
        http, tailnet, headers = self._http(credentials)
        payload = http.post_json(
            self._tailnet_path(tailnet, "/user-invites"),
            json=body,
            headers=headers,
        )
        return {"invites": payload or []}

    def _get_user_invite(self, params: dict, credentials: dict) -> dict:
        invite_id = _required(params, "user_invite_id")
        http, _tailnet, headers = self._http(credentials)
        payload = http.get_json(
            f"/user-invites/{_quote(invite_id)}",
            headers=headers,
        )
        # inviteUrl is a bearer join link; only the create call returns it.
        return {"invite": scrub.drop(payload or {}, ["inviteUrl"])}

    def _delete_user_invite(self, params: dict, credentials: dict) -> dict:
        invite_id = _required(params, "user_invite_id")
        http, _tailnet, headers = self._http(credentials)
        http.delete(f"/user-invites/{_quote(invite_id)}", headers=headers)
        return {"ok": True}

    def _resend_user_invite(self, params: dict, credentials: dict) -> dict:
        invite_id = _required(params, "user_invite_id")
        http, _tailnet, headers = self._http(credentials)
        http.post(f"/user-invites/{_quote(invite_id)}/resend", headers=headers)
        return {"ok": True}

    # ---- Device invites ----------------------------------------------------

    def _list_device_invites(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        http, _tailnet, headers = self._http(credentials)
        payload = http.get_json(
            f"/device/{_quote(device_id)}/device-invites",
            headers=headers,
        )
        # inviteUrl is a bearer share link; only the create call returns it.
        return {"invites": [scrub.drop(i, ["inviteUrl"]) for i in payload or []]}

    def _create_device_invites(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        invites = _required_list(params, "invites")
        body = []
        for invite in invites:
            if not isinstance(invite, dict):
                raise ExecutionError(BAD_REQUEST, "invites must be an array of objects")
            body.append(_pick(invite, ["multiUse", "allowExitNode", "email"]))
        http, _tailnet, headers = self._http(credentials)
        payload = http.post_json(
            f"/device/{_quote(device_id)}/device-invites",
            json=body,
            headers=headers,
        )
        return {"invites": payload or []}

    def _get_device_invite(self, params: dict, credentials: dict) -> dict:
        invite_id = _required(params, "device_invite_id")
        http, _tailnet, headers = self._http(credentials)
        payload = http.get_json(
            f"/device-invites/{_quote(invite_id)}",
            headers=headers,
        )
        # inviteUrl is a bearer share link; only the create call returns it.
        return {"invite": scrub.drop(payload or {}, ["inviteUrl"])}

    def _delete_device_invite(self, params: dict, credentials: dict) -> dict:
        invite_id = _required(params, "device_invite_id")
        http, _tailnet, headers = self._http(credentials)
        http.delete(f"/device-invites/{_quote(invite_id)}", headers=headers)
        return {"ok": True}

    def _resend_device_invite(self, params: dict, credentials: dict) -> dict:
        invite_id = _required(params, "device_invite_id")
        http, _tailnet, headers = self._http(credentials)
        http.post(f"/device-invites/{_quote(invite_id)}/resend", headers=headers)
        return {"ok": True}

    def _accept_device_invite(self, params: dict, credentials: dict) -> dict:
        invite = _required(params, "invite")
        http, _tailnet, headers = self._http(credentials)
        payload = http.post_json(
            "/device-invites/-/accept",
            json={"invite": invite},
            headers=headers,
        )
        return payload or {}

    def _get_split_dns(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._tailnet_path(tailnet, "/dns/split-dns"),
            headers=headers,
        )
        return {"splitDNS": payload or {}}

    def _update_split_dns(self, params: dict, credentials: dict) -> dict:
        return self._write_split_dns("PATCH", params, credentials)

    def _set_split_dns(self, params: dict, credentials: dict) -> dict:
        return self._write_split_dns("PUT", params, credentials)

    def _write_split_dns(self, method: str, params: dict, credentials: dict) -> dict:
        split = params.get("splitDNS")
        if not isinstance(split, dict):
            raise ExecutionError(BAD_REQUEST, "splitDNS must be an object")
        for domain, servers in split.items():
            if servers is not None and not isinstance(servers, list):
                raise ExecutionError(
                    BAD_REQUEST, f"splitDNS[{domain}] must be an array or null"
                )
        http, tailnet, headers = self._http(credentials)
        resp = http.request(
            method,
            self._tailnet_path(tailnet, "/dns/split-dns"),
            json=split,
            headers=headers,
        )
        return {"splitDNS": _json_or_none(resp) or {}}

    def _get_dns_configuration(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._tailnet_path(tailnet, "/dns/configuration"),
            headers=headers,
        )
        return payload or {}

    def _set_dns_configuration(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ["nameservers", "splitDNS", "searchPaths", "preferences"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST,
                "provide at least one of nameservers, splitDNS, searchPaths, preferences",
            )
        http, tailnet, headers = self._http(credentials)
        payload = http.post_json(
            self._tailnet_path(tailnet, "/dns/configuration"),
            json=body,
            headers=headers,
        )
        return payload or {}

    # ---- Trust credentials (OAuth clients, federated identities) -----------

    def _create_oauth_client(self, params: dict, credentials: dict) -> dict:
        body = {
            "keyType": "client",
            "scopes": _required_list(params, "scopes"),
            **_pick(params, ["description", "tags"]),
        }
        http, tailnet, headers = self._http(credentials)
        payload = http.post_json(
            self._tailnet_path(tailnet, "/keys"),
            json=body,
            headers=headers,
        )
        # key is the OAuth client secret, a long-lived API credential.
        return scrub.drop(payload or {}, ["key"])

    def _create_federated_identity(self, params: dict, credentials: dict) -> dict:
        body = {
            "keyType": "federated",
            "scopes": _required_list(params, "scopes"),
            "issuer": _required(params, "issuer"),
            "subject": _required(params, "subject"),
            **_pick(params, ["description", "tags", "audience", "customClaimRules"]),
        }
        http, tailnet, headers = self._http(credentials)
        payload = http.post_json(
            self._tailnet_path(tailnet, "/keys"),
            json=body,
            headers=headers,
        )
        return payload or {}

    def _update_key(self, params: dict, credentials: dict) -> dict:
        key_id = _required(params, "key_id")
        body = {
            "keyType": _one_of(params, "keyType", ("client", "federated")),
            "scopes": _required_list(params, "scopes"),
            **_pick(
                params,
                [
                    "description",
                    "tags",
                    "issuer",
                    "subject",
                    "audience",
                    "customClaimRules",
                ],
            ),
        }
        http, tailnet, headers = self._http(credentials)
        resp = http.put(
            self._tailnet_path(tailnet, f"/keys/{_quote(key_id)}"),
            json=body,
            headers=headers,
        )
        # Updates never mint a secret; drop "key" if one is ever echoed back.
        return scrub.drop(_json_or_none(resp) or {}, ["key"])

    def _run_acl_tests(self, params: dict, credentials: dict) -> dict:
        tests = _required_list(params, "tests")
        http, tailnet, headers = self._http(credentials)
        resp = http.post(
            self._tailnet_path(tailnet, "/acl/validate"),
            json=tests,
            headers={**headers, "Content-Type": "application/json"},
        )
        body = _json_or_none(resp) or {}
        # Tailscale returns 200 with a message and per-test data on failures.
        if isinstance(body, dict) and body.get("message"):
            return {
                "ok": False,
                "errors": [body["message"]],
                "results": body.get("data") or [],
            }
        return {"ok": True, "errors": [], "results": []}

    def _preview_acl_rules(self, params: dict, credentials: dict) -> dict:
        policy = _required(params, "policy")
        preview_type = _one_of(params, "type", ("user", "ipport"))
        preview_for = _required(params, "previewFor")
        fmt = (params.get("format") or "hujson").lower()
        content_type = "application/hujson" if fmt == "hujson" else "application/json"
        http, tailnet, headers = self._http(credentials)
        resp = http.request(
            "POST",
            self._tailnet_path(tailnet, "/acl/preview"),
            params={"type": preview_type, "previewFor": preview_for},
            data=policy if isinstance(policy, str) else None,
            json=None if isinstance(policy, str) else policy,
            headers={**headers, "Content-Type": content_type},
        )
        payload = _json_or_none(resp) or {}
        return {
            "matches": payload.get("matches") or [],
            "type": payload.get("type", preview_type),
            "previewFor": payload.get("previewFor", preview_for),
        }

    # ---- Tailnet settings --------------------------------------------------

    def _get_tailnet_settings(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._tailnet_path(tailnet, "/settings"),
            headers=headers,
        )
        return {"settings": payload or {}}

    def _update_tailnet_settings(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, list(_TAILNET_SETTING_FIELDS))
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one setting to change")
        http, tailnet, headers = self._http(credentials)
        resp = http.patch(
            self._tailnet_path(tailnet, "/settings"),
            json=body,
            headers=headers,
        )
        return {"settings": _json_or_none(resp) or {}}

    # ---- Contacts ----------------------------------------------------------

    def _get_contacts(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._tailnet_path(tailnet, "/contacts"),
            headers=headers,
        )
        return {"contacts": payload or {}}

    def _update_contact(self, params: dict, credentials: dict) -> dict:
        contact_type = _one_of(params, "contact_type", _CONTACT_TYPES)
        email = _required(params, "email")
        http, tailnet, headers = self._http(credentials)
        http.patch(
            self._tailnet_path(tailnet, f"/contacts/{contact_type}"),
            json={"email": email},
            headers=headers,
        )
        return {"ok": True}

    def _resend_contact_verification(self, params: dict, credentials: dict) -> dict:
        contact_type = _one_of(params, "contact_type", _CONTACT_TYPES)
        http, tailnet, headers = self._http(credentials)
        http.post(
            self._tailnet_path(
                tailnet, f"/contacts/{contact_type}/resend-verification-email"
            ),
            headers=headers,
        )
        return {"ok": True}

    # ---- Webhooks ----------------------------------------------------------

    def _list_webhooks(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._tailnet_path(tailnet, "/webhooks"),
            headers=headers,
        )
        hooks = (payload or {}).get("webhooks") or []
        # secret is the signing key; only create and rotate return it.
        return {"webhooks": [scrub.drop(h, ["secret"]) for h in hooks]}

    def _get_webhook(self, params: dict, credentials: dict) -> dict:
        endpoint_id = _required(params, "endpoint_id")
        http, _tailnet, headers = self._http(credentials)
        payload = http.get_json(
            f"/webhooks/{_quote(endpoint_id)}",
            headers=headers,
        )
        # secret is the signing key; only create and rotate return it.
        return {"webhook": scrub.drop(payload or {}, ["secret"])}

    def _create_webhook(self, params: dict, credentials: dict) -> dict:
        body = {
            "endpointUrl": _required(params, "endpointUrl"),
            "subscriptions": _required_list(params, "subscriptions"),
            **_pick(params, ["providerType"]),
        }
        http, tailnet, headers = self._http(credentials)
        payload = http.post_json(
            self._tailnet_path(tailnet, "/webhooks"),
            json=body,
            headers=headers,
        )
        # secret is the signing key; it would let an agent forge events.
        return {"webhook": scrub.drop(payload or {}, ["secret"])}

    def _update_webhook(self, params: dict, credentials: dict) -> dict:
        endpoint_id = _required(params, "endpoint_id")
        subscriptions = _required_list(params, "subscriptions")
        http, _tailnet, headers = self._http(credentials)
        resp = http.patch(
            f"/webhooks/{_quote(endpoint_id)}",
            json={"subscriptions": subscriptions},
            headers=headers,
        )
        # secret is the existing signing key; do not echo it.
        return {"webhook": scrub.drop(_json_or_none(resp) or {}, ["secret"])}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        endpoint_id = _required(params, "endpoint_id")
        http, _tailnet, headers = self._http(credentials)
        http.delete(f"/webhooks/{_quote(endpoint_id)}", headers=headers)
        return {"ok": True}

    def _test_webhook(self, params: dict, credentials: dict) -> dict:
        endpoint_id = _required(params, "endpoint_id")
        http, _tailnet, headers = self._http(credentials)
        http.post(f"/webhooks/{_quote(endpoint_id)}/test", headers=headers)
        return {"ok": True}

    def _rotate_webhook_secret(self, params: dict, credentials: dict) -> dict:
        endpoint_id = _required(params, "endpoint_id")
        http, _tailnet, headers = self._http(credentials)
        payload = http.post_json(
            f"/webhooks/{_quote(endpoint_id)}/rotate",
            headers=headers,
        )
        # secret is the signing key; it would let an agent forge events.
        return {"webhook": scrub.drop(payload or {}, ["secret"])}

    # ---- Posture integrations ----------------------------------------------

    def _list_posture_integrations(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._tailnet_path(tailnet, "/posture/integrations"),
            headers=headers,
        )
        integrations = (payload or {}).get("integrations") or []
        # clientSecret is the third-party provider credential; never echo it.
        return {"integrations": [scrub.drop(i, ["clientSecret"]) for i in integrations]}

    def _get_posture_integration(self, params: dict, credentials: dict) -> dict:
        integration_id = _required(params, "integration_id")
        http, _tailnet, headers = self._http(credentials)
        payload = http.get_json(
            f"/posture/integrations/{_quote(integration_id)}",
            headers=headers,
        )
        # clientSecret is the third-party provider credential; never echo it.
        return {"integration": scrub.drop(payload or {}, ["clientSecret"])}

    def _create_posture_integration(self, params: dict, credentials: dict) -> dict:
        _one_of(params, "provider", _POSTURE_PROVIDERS)
        body = _pick(params, _POSTURE_FIELDS)
        http, tailnet, headers = self._http(credentials)
        payload = http.post_json(
            self._tailnet_path(tailnet, "/posture/integrations"),
            json=body,
            headers=headers,
        )
        # clientSecret is the third-party provider credential; never echo it.
        return {"integration": scrub.drop(payload or {}, ["clientSecret"])}

    def _update_posture_integration(self, params: dict, credentials: dict) -> dict:
        integration_id = _required(params, "integration_id")
        if params.get("provider") is not None:
            _one_of(params, "provider", _POSTURE_PROVIDERS)
        body = _pick(params, _POSTURE_FIELDS)
        if not body:
            raise ExecutionError(BAD_REQUEST, "provide at least one field to change")
        http, _tailnet, headers = self._http(credentials)
        resp = http.patch(
            f"/posture/integrations/{_quote(integration_id)}",
            json=body,
            headers=headers,
        )
        # clientSecret is the third-party provider credential; never echo it.
        return {"integration": scrub.drop(_json_or_none(resp) or {}, ["clientSecret"])}

    def _delete_posture_integration(self, params: dict, credentials: dict) -> dict:
        integration_id = _required(params, "integration_id")
        http, _tailnet, headers = self._http(credentials)
        http.delete(
            f"/posture/integrations/{_quote(integration_id)}",
            headers=headers,
        )
        return {"ok": True}

    # ---- Services ----------------------------------------------------------

    def _service_path(self, tailnet: str, params: dict, suffix: str = "") -> str:
        name = _required(params, "service_name")
        return self._tailnet_path(tailnet, f"/services/{_quote(name)}{suffix}")

    def _list_services(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._tailnet_path(tailnet, "/services"),
            headers=headers,
        )
        return {"services": (payload or {}).get("vipServices") or []}

    def _get_service(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._service_path(tailnet, params),
            headers=headers,
        )
        return {"service": payload or {}}

    def _upsert_service(self, params: dict, credentials: dict) -> dict:
        service_name = _required(params, "service_name")
        body = {
            "name": params.get("name") or service_name,
            **_pick(params, ["displayName", "addrs", "comment", "ports", "tags"]),
        }
        http, tailnet, headers = self._http(credentials)
        resp = http.put(
            self._service_path(tailnet, params),
            json=body,
            headers=headers,
        )
        return {"service": _json_or_none(resp) or {}}

    def _delete_service(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        http.delete(self._service_path(tailnet, params), headers=headers)
        return {"ok": True}

    def _list_service_hosts(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._service_path(tailnet, params, "/devices"),
            headers=headers,
        )
        return {"hosts": (payload or {}).get("hosts") or []}

    def _get_service_device_approval(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._service_path(
                tailnet, params, f"/device/{_quote(device_id)}/approved"
            ),
            headers=headers,
        )
        return payload or {"approved": False, "autoApproved": False}

    def _set_service_device_approval(self, params: dict, credentials: dict) -> dict:
        device_id = _required(params, "device_id")
        approved = _required_bool(params, "approved")
        http, tailnet, headers = self._http(credentials)
        payload = http.post_json(
            self._service_path(
                tailnet, params, f"/device/{_quote(device_id)}/approved"
            ),
            json={"approved": approved},
            headers=headers,
        )
        return payload or {"approved": approved}

    # ---- Logging -----------------------------------------------------------

    def _log_stream_path(self, tailnet: str, params: dict, suffix: str = "") -> str:
        log_type = _one_of(params, "log_type", _LOG_TYPES)
        return self._tailnet_path(tailnet, f"/logging/{log_type}/stream{suffix}")

    def _list_configuration_audit_logs(self, params: dict, credentials: dict) -> dict:
        query: dict[str, Any] = {
            "start": _required(params, "start"),
            "end": _required(params, "end"),
        }
        for name in ("actor", "target", "event"):
            values = params.get(name)
            if values:
                if not isinstance(values, list):
                    raise ExecutionError(BAD_REQUEST, f"{name} must be an array")
                query[name] = values
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._tailnet_path(tailnet, "/logging/configuration"),
            params=query,
            headers=headers,
        )
        return {"logs": (payload or {}).get("logs") or []}

    def _list_network_flow_logs(self, params: dict, credentials: dict) -> dict:
        query = {"start": _required(params, "start"), "end": _required(params, "end")}
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._tailnet_path(tailnet, "/logging/network"),
            params=query,
            headers=headers,
        )
        return {"logs": (payload or {}).get("logs") or []}

    def _get_log_streaming_status(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._log_stream_path(tailnet, params, "/status"),
            headers=headers,
        )
        return {"status": payload or {}}

    def _get_log_streaming_configuration(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._log_stream_path(tailnet, params),
            headers=headers,
        )
        # token, s3SecretAccessKey and gcsCredentials are destination secrets.
        return {"configuration": scrub.drop(payload or {}, _LOG_STREAM_SECRETS)}

    def _set_log_streaming_configuration(self, params: dict, credentials: dict) -> dict:
        _required(params, "destinationType")
        log_type = _one_of(params, "log_type", _LOG_TYPES)
        body = {"logType": log_type, **_pick(params, _LOG_STREAM_FIELDS)}
        http, tailnet, headers = self._http(credentials)
        http.put(
            self._log_stream_path(tailnet, params),
            json=body,
            headers=headers,
        )
        return {"ok": True}

    def _disable_log_streaming(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        http.delete(self._log_stream_path(tailnet, params), headers=headers)
        return {"ok": True}

    def _create_aws_external_id(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.post_json(
            self._tailnet_path(tailnet, "/aws-external-id"),
            json={"reusable": bool(params.get("reusable", True))},
            headers=headers,
        )
        return payload or {}

    def _validate_aws_trust_policy(self, params: dict, credentials: dict) -> dict:
        external_id = _required(params, "external_id")
        role_arn = _required(params, "roleArn")
        http, tailnet, headers = self._http(credentials)
        http.post(
            self._tailnet_path(
                tailnet,
                f"/aws-external-id/{_quote(external_id)}/validate-aws-trust-policy",
            ),
            json={"roleArn": role_arn},
            headers=headers,
        )
        return {"ok": True}

    # ---- OAuth apps --------------------------------------------------------

    def _list_oauth_apps(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._tailnet_path(tailnet, "/oauth-apps"),
            headers=headers,
        )
        apps = (payload or {}).get("oauthApps") or []
        # clientSecret is only meant to be seen once, at creation.
        return {"oauthApps": [scrub.drop(a, ["clientSecret"]) for a in apps]}

    def _get_oauth_app(self, params: dict, credentials: dict) -> dict:
        app_id = _required(params, "app_id")
        http, tailnet, headers = self._http(credentials)
        payload = http.get_json(
            self._tailnet_path(tailnet, f"/oauth-apps/{_quote(app_id)}"),
            headers=headers,
        )
        # clientSecret is only meant to be seen once, at creation.
        return {"oauthApp": scrub.drop(payload or {}, ["clientSecret"])}

    def _create_oauth_app(self, params: dict, credentials: dict) -> dict:
        http, tailnet, headers = self._http(credentials)
        payload = http.post_json(
            self._tailnet_path(tailnet, "/oauth-apps"),
            json=_oauth_app_body(params),
            headers=headers,
        )
        # clientSecret is minted here and cannot be retrieved later; surface it.
        return {"oauthApp": payload or {}}

    def _update_oauth_app(self, params: dict, credentials: dict) -> dict:
        app_id = _required(params, "app_id")
        body = _oauth_app_body(params)
        http, tailnet, headers = self._http(credentials)
        resp = http.put(
            self._tailnet_path(tailnet, f"/oauth-apps/{_quote(app_id)}"),
            json=body,
            headers=headers,
        )
        # clientSecret is only meant to be seen once, at creation.
        return {"oauthApp": scrub.drop(_json_or_none(resp) or {}, ["clientSecret"])}

    def _delete_oauth_app(self, params: dict, credentials: dict) -> dict:
        app_id = _required(params, "app_id")
        http, tailnet, headers = self._http(credentials)
        http.delete(
            self._tailnet_path(tailnet, f"/oauth-apps/{_quote(app_id)}"),
            headers=headers,
        )
        return {"ok": True}

    # ---- Organizations -----------------------------------------------------

    def _list_organization_tailnets(self, params: dict, credentials: dict) -> dict:
        organization = params.get("organization") or "-"
        query = _pick(params, ["limit", "cursor"])
        http, _tailnet, headers = self._http(credentials)
        payload = (
            http.get_json(
                f"/organizations/{_quote(organization)}/tailnets",
                params=query or None,
                headers=headers,
            )
            or {}
        )
        return {
            "tailnets": payload.get("tailnets") or [],
            "cursor": payload.get("cursor") or None,
            "totalCount": payload.get("totalCount"),
        }

    def _create_organization_tailnet(self, params: dict, credentials: dict) -> dict:
        display_name = _required(params, "displayName")
        organization = params.get("organization") or "-"
        http, _tailnet, headers = self._http(credentials)
        payload = http.post_json(
            f"/organizations/{_quote(organization)}/tailnets",
            json={"displayName": display_name},
            headers=headers,
        )
        payload = payload or {}
        if isinstance(payload.get("oauthClient"), dict):
            # oauthClient.secret is an API credential for the new tailnet.
            payload = {
                **payload,
                "oauthClient": scrub.drop(payload["oauthClient"], ["secret"]),
            }
        return payload


# ---- Module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _quote(value: Any) -> str:
    text = str(value)
    if text.strip() in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _required_bool(params: dict, name: str) -> bool:
    if name not in params or params[name] is None:
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return bool(params[name])


def _required_list(params: dict, name: str) -> list:
    value = _required(params, name)
    if not isinstance(value, list):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an array")
    return value


def _required_dict(params: dict, name: str) -> dict:
    value = _required(params, name)
    if not isinstance(value, dict):
        raise ExecutionError(BAD_REQUEST, f"{name} must be an object")
    return value


def _one_of(params: dict, name: str, allowed: tuple[str, ...]) -> str:
    value = _required(params, name)
    if value not in allowed:
        raise ExecutionError(
            BAD_REQUEST, f"{name} must be one of: {', '.join(allowed)}"
        )
    return value


def _pick(params: dict, names: list[str]) -> dict:
    return {name: params[name] for name in names if params.get(name) is not None}


def _custom_attribute_key(params: dict) -> str:
    key = str(_required(params, "attribute_key"))
    if not key.startswith("custom:"):
        raise ExecutionError(BAD_REQUEST, "attribute_key must start with custom:")
    return key


def _json_or_none(resp: Any) -> Any:
    if not resp.content or not (resp.text or "").strip():
        return None
    return resp.json()


def _oauth_app_body(params: dict) -> dict:
    return {
        "name": _required(params, "name"),
        "redirectURIs": _required_list(params, "redirectURIs"),
        "scopes": _required_list(params, "scopes"),
        **_pick(params, ["description", "allowedNodeAttributes"]),
    }


def _device_filters(params: dict) -> dict:
    filters = params.get("filters") or {}
    if not isinstance(filters, dict):
        raise ExecutionError(BAD_REQUEST, "filters must be an object")
    query = {}
    for field, value in filters.items():
        if not _FILTER_FIELD.match(str(field)) or field == "fields":
            raise ExecutionError(BAD_REQUEST, f"invalid device filter field: {field}")
        if isinstance(value, list):
            query[field] = [_filter_value(v) for v in value]
        else:
            query[field] = _filter_value(value)
    return query


def _filter_value(value: Any) -> str:
    if isinstance(value, (list, dict)):
        raise ExecutionError(BAD_REQUEST, "device filter values must be scalars")
    return str(value).lower() if isinstance(value, bool) else str(value)
