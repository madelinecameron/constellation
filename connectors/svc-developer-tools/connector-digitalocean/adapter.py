"""DigitalOcean adapter — pure business logic for DigitalOcean REST API v2.

Covers compute, networking, storage, Kubernetes, DNS, databases, App
Platform, container registries, monitoring, billing, projects, and AI agents.
Auth: OAuth 2.0 Bearer token via access_token.
"""

import string
from typing import NamedTuple, Optional
from urllib.parse import quote

import requests
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

BASE_URL = "https://api.digitalocean.com/v2"


def _require(params: dict, name: str):
    value = params.get(name)
    if value is None or value == "" or value == [] or value == {}:
        raise ExecutionError(BAD_REQUEST, f"{name} is required")
    return value


def _seg(params: dict, name: str) -> str:
    value = str(_require(params, name))
    if value in (".", "..") or "/" in value or "\\" in value:
        raise ExecutionError(BAD_REQUEST, f"{name} is invalid")
    return quote(value, safe="")


def _pick(params: dict, keys) -> dict:
    return {k: params[k] for k in keys if params.get(k) is not None}


def _paging(params: dict, query: Optional[dict] = None) -> dict:
    query = dict(query or {})
    if params.get("per_page"):
        query["per_page"] = min(params["per_page"], 200)
    if params.get("page"):
        query["page"] = params["page"]
    return query


# Database user passwords, connection URIs, and Kafka client cert and key.
_DB_SECRETS = ("password", "uri", "access_cert", "access_key")
# Datadog API key, rsyslog client key, and sink URLs that embed logins.
_LOGSINK_SECRETS = ("datadog_api_key", "key", "url")
# Log destination API keys, tokens, and basic auth passwords in app specs.
_APP_SECRETS = ("api_key", "token", "password")
# Slack incoming webhook URLs on alert destinations.
_ALERT_SECRETS = ("url",)
# Spaces secret access key, returned once on create.
_SPACES_SECRETS = ("secret_key",)
# Functions namespace API key and access key secret.
_FUNCTIONS_SECRETS = ("key", "secret")
# BGP session MD5 auth key of partner attachments.
_BGP_SECRETS = ("auth_key",)
# OpenSearch login of log forwarding destinations.
_DESTINATION_SECRETS = ("credentials",)
# Webhook auth headers and Slack webhook URLs of notification channels.
_CHANNEL_SECRETS = ("headers", "webhook_url")
# Dedicated Inference access token values.
_DI_TOKEN_SECRETS = ("value",)
# Webhook signing secrets of agent triggers.
_TRIGGER_SECRETS = ("webhook_secret",)
# Agent and function API keys, key secrets, MCP auth headers, and HF tokens.
_GENAI_SECRETS = ("api_key", "secret_key", "authorization", "headers", "hf_token")
_DONE = {"DELETE": "deleted", "PUT": "updated", "PATCH": "updated", "POST": "accepted"}

_MYSQL_AGGREGATES = ("avg", "max", "min")
_MYSQL_SCHEMA_OPS = ("insert", "fetch", "update", "delete")
_METRIC_PARAMS = {
    "digitalocean.monitoring.get_droplet_metrics": {
        "bandwidth": {
            "interface": ("private", "public"),
            "direction": ("inbound", "outbound"),
        },
    },
    "digitalocean.monitoring.get_mysql_metrics": {
        "cpu_usage": {"aggregate": _MYSQL_AGGREGATES},
        "memory_usage": {"aggregate": _MYSQL_AGGREGATES},
        "disk_usage": {"aggregate": _MYSQL_AGGREGATES},
        "load": {"variant": ("load1", "load5", "load15"), "aggregate": ("avg", "max")},
        "op_rates": {"variant": ("select", "insert", "update", "delete")},
        "schema_throughput": {"variant": _MYSQL_SCHEMA_OPS, "schema": None},
        "schema_latency": {"variant": _MYSQL_SCHEMA_OPS, "schema": None},
    },
}


def _check_metric_params(rules: dict, params: dict) -> None:
    metric = params.get("metric")
    for name, allowed in rules.get(metric, {}).items():
        value = _require(params, name)
        if allowed and value not in allowed:
            raise ExecutionError(
                BAD_REQUEST,
                f"{name} for {metric} must be one of: {', '.join(allowed)}",
            )


class _Route(NamedTuple):
    """A typed REST call: params named in the path, query, and body tuples.

    ``query`` entries may be ``param=api_name`` when the API spells the
    query key differently. ``key`` picks one field of the response, ``drop``
    names credential fields removed at any depth, and ``slash`` lists path
    params whose ``/`` is percent-encoded instead of rejected.
    """

    method: str
    path: str
    query: tuple = ()
    body: tuple = ()
    required: tuple = ()
    key: Optional[str] = None
    drop: tuple = ()
    paged: bool = False
    slash: tuple = ()


def _drop_deep(payload, keys):
    if isinstance(payload, list):
        return [_drop_deep(item, keys) for item in payload]
    if isinstance(payload, dict):
        return {k: _drop_deep(v, keys) for k, v in scrub.drop(payload, keys).items()}
    return payload


def _encoded_seg(params: dict, name: str) -> str:
    value = str(_require(params, name))
    if "\\" in value or any(p in ("", ".", "..") for p in value.split("/")):
        raise ExecutionError(BAD_REQUEST, f"{name} is invalid")
    return quote(value, safe="")


def _route_path(route: _Route, params: dict) -> str:
    names = [f for _, f, _, _ in string.Formatter().parse(route.path) if f]
    return route.path.format(
        **{
            n: _encoded_seg(params, n) if n in route.slash else _seg(params, n)
            for n in names
        }
    )


class _DigitalOceanHTTPClient(HTTPClient):
    """HTTPClient with DigitalOcean-specific 422 parsing."""

    def _classify_response(self, resp, extra_ok=None):
        if resp.status_code == 422:
            try:
                msg = resp.json().get("message", "unprocessable entity")
            except ValueError:
                msg = "unprocessable entity"
            return ExecutionError(BAD_REQUEST, msg)
        return super()._classify_response(resp, extra_ok)


class DigitalOceanAdapter:
    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
    ):
        self.base_url = base_url or BASE_URL
        self.http = _DigitalOceanHTTPClient(base_url=self.base_url, session=session)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "digitalocean.get_account", credentials)

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # Identity / Verify
            "digitalocean.get_account": self._get_account,
            # Droplets
            "digitalocean.droplets.list": self._list_droplets,
            "digitalocean.droplets.get": self._get_droplet,
            "digitalocean.droplets.create": self._create_droplet,
            "digitalocean.droplets.delete": self._delete_droplet,
            "digitalocean.droplets.action": self._droplet_action,
            # Domains
            "digitalocean.domains.list": self._list_domains,
            "digitalocean.domains.get": self._get_domain,
            # DNS Records
            "digitalocean.domains.records.list": self._list_domain_records,
            "digitalocean.domains.records.create": self._create_domain_record,
            "digitalocean.domains.records.update": self._update_domain_record,
            "digitalocean.domains.records.delete": self._delete_domain_record,
            # Databases
            "digitalocean.databases.list": self._list_databases,
            "digitalocean.databases.get": self._get_database,
            # App Platform
            "digitalocean.apps.list": self._list_apps,
            "digitalocean.apps.get": self._get_app,
            "digitalocean.apps.create_deployment": self._create_app_deployment,
            # Volumes
            "digitalocean.volumes.list": self._list_volumes,
            "digitalocean.volumes.get": self._get_volume,
            # Droplet snapshots
            "digitalocean.droplets.snapshot": self._snapshot_droplet,
            "digitalocean.droplets.list_snapshots": self._list_droplet_snapshots,
            # Account snapshots
            "digitalocean.snapshots.list": self._list_snapshots,
            "digitalocean.snapshots.delete": self._delete_snapshot,
            # Images
            "digitalocean.images.list": self._list_images,
            # SSH keys
            "digitalocean.ssh_keys.list": self._list_ssh_keys,
            "digitalocean.ssh_keys.create": self._create_ssh_key,
            "digitalocean.ssh_keys.delete": self._delete_ssh_key,
            # Resolvers
            "digitalocean.regions.list": self._list_regions,
            "digitalocean.sizes.list": self._list_sizes,
            # Database extras
            "digitalocean.databases.list_firewall_rules": self._list_db_firewall_rules,
            "digitalocean.databases.list_backups": self._list_db_backups,
            # App Platform extras
            "digitalocean.apps.list_deployments": self._list_app_deployments,
            "digitalocean.apps.get_deployment": self._get_app_deployment,
            "digitalocean.apps.get_logs": self._get_app_logs,
            # Kubernetes (DOKS)
            "digitalocean.kubernetes.list_clusters": self._list_kube_clusters,
            "digitalocean.kubernetes.get_cluster": self._get_kube_cluster,
            "digitalocean.kubernetes.get_kubeconfig": self._get_kubeconfig,
            "digitalocean.kubernetes.delete_cluster": self._delete_kube_cluster,
            # Load balancers
            "digitalocean.load_balancers.list": self._list_load_balancers,
            "digitalocean.load_balancers.get": self._get_load_balancer,
            # Actions
            "digitalocean.actions.get": self._get_action,
            # Projects
            "digitalocean.projects.list": self._list_projects,
            # Account-level actions
            "digitalocean.actions.list": self._list_actions,
            # SSH key extras
            "digitalocean.ssh_keys.get": self._get_ssh_key,
            "digitalocean.ssh_keys.update": self._update_ssh_key,
            # Snapshot extras
            "digitalocean.snapshots.get": self._get_snapshot,
            # Image extras
            "digitalocean.images.get": self._get_image,
            "digitalocean.images.create": self._create_image,
            "digitalocean.images.update": self._update_image,
            "digitalocean.images.delete": self._delete_image,
            "digitalocean.images.action": self._image_action,
            "digitalocean.images.list_actions": self._list_image_actions,
            "digitalocean.images.get_action": self._get_image_action,
            # 1-Click applications
            "digitalocean.one_clicks.list": self._list_one_clicks,
            "digitalocean.one_clicks.install_kubernetes": (
                self._install_kubernetes_one_clicks
            ),
            # Droplet extras
            "digitalocean.droplets.list_actions": self._list_droplet_actions,
            "digitalocean.droplets.get_action": self._get_droplet_action,
            "digitalocean.droplets.action_by_tag": self._droplet_action_by_tag,
            "digitalocean.droplets.delete_by_tag": self._delete_droplets_by_tag,
            "digitalocean.droplets.list_backups": self._list_droplet_backups,
            "digitalocean.droplets.get_backup_policy": self._get_droplet_backup_policy,
            "digitalocean.droplets.list_backup_policies": (
                self._list_droplet_backup_policies
            ),
            "digitalocean.droplets.list_supported_backup_policies": (
                self._list_supported_backup_policies
            ),
            "digitalocean.droplets.list_kernels": self._list_droplet_kernels,
            "digitalocean.droplets.list_firewalls": self._list_droplet_firewalls,
            "digitalocean.droplets.list_neighbors": self._list_droplet_neighbors,
            "digitalocean.droplets.list_neighbor_ids": self._list_droplet_neighbor_ids,
            "digitalocean.droplets.list_associated_resources": (
                self._list_droplet_associated_resources
            ),
            "digitalocean.droplets.destroy_with_resources": (
                self._destroy_droplet_selective
            ),
            "digitalocean.droplets.destroy_with_all_resources": (
                self._destroy_droplet_dangerous
            ),
            "digitalocean.droplets.get_destroy_status": self._get_droplet_destroy_status,
            "digitalocean.droplets.retry_destroy": self._retry_droplet_destroy,
            # Droplet autoscale pools
            "digitalocean.autoscale_pools.list": self._list_autoscale_pools,
            "digitalocean.autoscale_pools.create": self._create_autoscale_pool,
            "digitalocean.autoscale_pools.get": self._get_autoscale_pool,
            "digitalocean.autoscale_pools.update": self._update_autoscale_pool,
            "digitalocean.autoscale_pools.delete": self._delete_autoscale_pool,
            "digitalocean.autoscale_pools.delete_with_droplets": (
                self._delete_autoscale_pool_dangerous
            ),
            "digitalocean.autoscale_pools.list_members": (
                self._list_autoscale_pool_members
            ),
            "digitalocean.autoscale_pools.list_history": (
                self._list_autoscale_pool_history
            ),
            # Domain extras
            "digitalocean.domains.create": self._create_domain,
            "digitalocean.domains.delete": self._delete_domain,
            "digitalocean.domains.records.get": self._get_domain_record,
            # Firewalls
            "digitalocean.firewalls.list": self._list_firewalls,
            "digitalocean.firewalls.create": self._create_firewall,
            "digitalocean.firewalls.get": self._get_firewall,
            "digitalocean.firewalls.update": self._update_firewall,
            "digitalocean.firewalls.delete": self._delete_firewall,
            "digitalocean.firewalls.add_droplets": self._add_firewall_droplets,
            "digitalocean.firewalls.remove_droplets": self._remove_firewall_droplets,
            "digitalocean.firewalls.add_tags": self._add_firewall_tags,
            "digitalocean.firewalls.remove_tags": self._remove_firewall_tags,
            "digitalocean.firewalls.add_rules": self._add_firewall_rules,
            "digitalocean.firewalls.remove_rules": self._remove_firewall_rules,
            # Reserved IPs
            "digitalocean.reserved_ips.list": self._list_reserved_ips,
            "digitalocean.reserved_ips.create": self._create_reserved_ip,
            "digitalocean.reserved_ips.get": self._get_reserved_ip,
            "digitalocean.reserved_ips.delete": self._delete_reserved_ip,
            "digitalocean.reserved_ips.action": self._reserved_ip_action,
            "digitalocean.reserved_ips.list_actions": self._list_reserved_ip_actions,
            "digitalocean.reserved_ips.get_action": self._get_reserved_ip_action,
            "digitalocean.reserved_ipv6.list": self._list_reserved_ipv6,
            "digitalocean.reserved_ipv6.create": self._create_reserved_ipv6,
            "digitalocean.reserved_ipv6.get": self._get_reserved_ipv6,
            "digitalocean.reserved_ipv6.delete": self._delete_reserved_ipv6,
            "digitalocean.reserved_ipv6.action": self._reserved_ipv6_action,
            # VPCs
            "digitalocean.vpcs.list": self._list_vpcs,
            "digitalocean.vpcs.create": self._create_vpc,
            "digitalocean.vpcs.get": self._get_vpc,
            "digitalocean.vpcs.update": self._update_vpc,
            "digitalocean.vpcs.delete": self._delete_vpc,
            "digitalocean.vpcs.list_members": self._list_vpc_members,
            "digitalocean.vpcs.list_peerings": self._list_vpc_peerings_for_vpc,
            "digitalocean.vpcs.create_peering": self._create_vpc_peering_for_vpc,
            "digitalocean.vpcs.update_peering": self._update_vpc_peering_for_vpc,
            # VPC peerings
            "digitalocean.vpc_peerings.list": self._list_vpc_peerings,
            "digitalocean.vpc_peerings.create": self._create_vpc_peering,
            "digitalocean.vpc_peerings.get": self._get_vpc_peering,
            "digitalocean.vpc_peerings.update": self._update_vpc_peering,
            "digitalocean.vpc_peerings.delete": self._delete_vpc_peering,
            # VPC NAT gateways
            "digitalocean.nat_gateways.list": self._list_nat_gateways,
            "digitalocean.nat_gateways.create": self._create_nat_gateway,
            "digitalocean.nat_gateways.get": self._get_nat_gateway,
            "digitalocean.nat_gateways.update": self._update_nat_gateway,
            "digitalocean.nat_gateways.delete": self._delete_nat_gateway,
            # Tags
            "digitalocean.tags.list": self._list_tags,
            "digitalocean.tags.create": self._create_tag,
            "digitalocean.tags.get": self._get_tag,
            "digitalocean.tags.delete": self._delete_tag,
            "digitalocean.tags.tag_resources": self._tag_resources,
            "digitalocean.tags.untag_resources": self._untag_resources,
            # Volume extras
            "digitalocean.volumes.create": self._create_volume,
            "digitalocean.volumes.delete": self._delete_volume,
            "digitalocean.volumes.delete_by_name": self._delete_volume_by_name,
            "digitalocean.volumes.list_snapshots": self._list_volume_snapshots,
            "digitalocean.volumes.create_snapshot": self._create_volume_snapshot,
            "digitalocean.volumes.get_snapshot": self._get_volume_snapshot,
            "digitalocean.volumes.delete_snapshot": self._delete_volume_snapshot,
            "digitalocean.volumes.action": self._volume_action,
            "digitalocean.volumes.action_by_name": self._volume_action_by_name,
            "digitalocean.volumes.list_actions": self._list_volume_actions,
            "digitalocean.volumes.get_action": self._get_volume_action,
            # Load balancer extras
            "digitalocean.load_balancers.create": self._create_load_balancer,
            "digitalocean.load_balancers.update": self._update_load_balancer,
            "digitalocean.load_balancers.delete": self._delete_load_balancer,
            "digitalocean.load_balancers.purge_cache": self._purge_load_balancer_cache,
            "digitalocean.load_balancers.add_droplets": self._add_lb_droplets,
            "digitalocean.load_balancers.remove_droplets": self._remove_lb_droplets,
            "digitalocean.load_balancers.add_forwarding_rules": (
                self._add_lb_forwarding_rules
            ),
            "digitalocean.load_balancers.remove_forwarding_rules": (
                self._remove_lb_forwarding_rules
            ),
            # Certificates
            "digitalocean.certificates.list": self._list_certificates,
            "digitalocean.certificates.create": self._create_certificate,
            "digitalocean.certificates.get": self._get_certificate,
            "digitalocean.certificates.delete": self._delete_certificate,
            # Kubernetes extras
            "digitalocean.kubernetes.create_cluster": self._create_kube_cluster,
            "digitalocean.kubernetes.update_cluster": self._update_kube_cluster,
            "digitalocean.kubernetes.list_associated_resources": (
                self._list_kube_associated_resources
            ),
            "digitalocean.kubernetes.destroy_with_resources": (
                self._destroy_kube_selective
            ),
            "digitalocean.kubernetes.destroy_with_all_resources": (
                self._destroy_kube_dangerous
            ),
            "digitalocean.kubernetes.list_upgrades": self._list_kube_upgrades,
            "digitalocean.kubernetes.upgrade_cluster": self._upgrade_kube_cluster,
            "digitalocean.kubernetes.list_node_pools": self._list_node_pools,
            "digitalocean.kubernetes.create_node_pool": self._create_node_pool,
            "digitalocean.kubernetes.get_node_pool": self._get_node_pool,
            "digitalocean.kubernetes.update_node_pool": self._update_node_pool,
            "digitalocean.kubernetes.delete_node_pool": self._delete_node_pool,
            "digitalocean.kubernetes.delete_node": self._delete_kube_node,
            "digitalocean.kubernetes.get_user": self._get_kube_user,
            "digitalocean.kubernetes.get_options": self._get_kube_options,
            "digitalocean.kubernetes.run_clusterlint": self._run_clusterlint,
            "digitalocean.kubernetes.get_clusterlint": self._get_clusterlint,
            "digitalocean.kubernetes.add_registry": self._add_kube_registry,
            "digitalocean.kubernetes.remove_registry": self._remove_kube_registry,
            "digitalocean.kubernetes.list_status_messages": (
                self._list_kube_status_messages
            ),
            # Project extras
            "digitalocean.projects.create": self._create_project,
            "digitalocean.projects.get": self._get_project,
            "digitalocean.projects.update": self._update_project,
            "digitalocean.projects.delete": self._delete_project,
            "digitalocean.projects.get_default": self._get_default_project,
            "digitalocean.projects.update_default": self._update_default_project,
            "digitalocean.projects.list_resources": self._list_project_resources,
            "digitalocean.projects.assign_resources": self._assign_project_resources,
            "digitalocean.projects.list_default_resources": (
                self._list_default_project_resources
            ),
            "digitalocean.projects.assign_default_resources": (
                self._assign_default_project_resources
            ),
            # Billing
            "digitalocean.billing.get_invoice_csv": self._get_invoice_csv,
            # Harness Runtime
            "digitalocean.harness.validate_policy": self._validate_harness_policy,
        }
        handler = handlers.get(capability)
        if handler:
            return handler(params, credentials)
        route = _ROUTES.get(capability)
        if not route:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        if capability in _METRIC_PARAMS:
            _check_metric_params(_METRIC_PARAMS[capability], params)
        return self._run_route(route, params, credentials)

    def _run_route(self, route: _Route, params: dict, credentials: dict) -> dict:
        path = _route_path(route, params)
        for name in route.required:
            _require(params, name)
        query = {}
        for spec in route.query:
            name, _, api_name = spec.partition("=")
            if params.get(name) is not None:
                query[api_name or name] = params[name]
        if route.paged:
            query = _paging(params, query)
        kwargs = {}
        if query:
            kwargs["params"] = query
        if route.body:
            kwargs["json"] = _pick(params, route.body)
        data = self._do_request(route.method, path, credentials, **kwargs)
        if not data and route.method != "GET":
            return {_DONE[route.method]: True}
        value = data.get(route.key) if route.key else data
        if route.drop:
            value = _drop_deep(value, route.drop)
        if not route.key:
            return value
        result = {route.key: value}
        if route.paged:
            result.update(_pick(data, ("meta", "links")))
        return result

    def _do_request(self, method: str, path: str, credentials: dict, **kwargs) -> dict:
        """Make an authenticated request to the DigitalOcean API v2."""
        headers = {
            "Authorization": f"Bearer {credentials['access_token']}",
            "Content-Type": "application/json",
            **(kwargs.pop("headers", None) or {}),
        }
        resp = self.http.request(method, path, headers=headers, **kwargs)

        if resp.status_code == 204 or not resp.content:
            return {}
        return resp.json()

    # --- Identity / Verify ---

    def _get_account(self, params: dict, credentials: dict) -> dict:
        """Get the authenticated account (GET /account)."""
        data = self._do_request("GET", "/account", credentials)
        a = data.get("account", {})
        return {
            "account": {
                "uuid": a.get("uuid"),
                "email": a.get("email"),
                "email_verified": a.get("email_verified"),
                "status": a.get("status"),
                "droplet_limit": a.get("droplet_limit"),
                "team": a.get("team"),
            }
        }

    # --- Droplets ---

    def _list_droplets(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("tag_name"):
            query["tag_name"] = params["tag_name"]
        if params.get("name"):
            query["name"] = params["name"]
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request("GET", "/droplets", credentials, params=query)

        droplets = []
        for d in data.get("droplets", []):
            droplets.append(self._extract_droplet(d))
        return {"droplets": droplets}

    def _get_droplet(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        if not droplet_id:
            raise ExecutionError(BAD_REQUEST, "droplet_id is required")

        data = self._do_request("GET", f"/droplets/{droplet_id}", credentials)
        return {"droplet": self._extract_droplet(data.get("droplet", {}))}

    def _create_droplet(self, params: dict, credentials: dict) -> dict:
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        region = params.get("region")
        if not region:
            raise ExecutionError(BAD_REQUEST, "region is required")
        size = params.get("size")
        if not size:
            raise ExecutionError(BAD_REQUEST, "size is required")
        image = params.get("image")
        if not image:
            raise ExecutionError(BAD_REQUEST, "image is required")

        body = {
            "name": name,
            "region": region,
            "size": size,
            "image": image,
        }
        if params.get("ssh_keys"):
            body["ssh_keys"] = params["ssh_keys"]
        if params.get("tags"):
            body["tags"] = params["tags"]
        if params.get("vpc_uuid"):
            body["vpc_uuid"] = params["vpc_uuid"]
        if params.get("user_data"):
            body["user_data"] = params["user_data"]
        body.update(
            _pick(params, ["backups", "ipv6", "monitoring", "volumes", "backup_policy"])
        )

        data = self._do_request("POST", "/droplets", credentials, json=body)
        return {"droplet": self._extract_droplet(data.get("droplet", {}))}

    def _delete_droplet(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        if not droplet_id:
            raise ExecutionError(BAD_REQUEST, "droplet_id is required")

        self._do_request("DELETE", f"/droplets/{droplet_id}", credentials)
        return {"deleted": True}

    def _droplet_action(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        if not droplet_id:
            raise ExecutionError(BAD_REQUEST, "droplet_id is required")
        action_type = params.get("type")
        if not action_type:
            raise ExecutionError(BAD_REQUEST, "type is required")

        body = {"type": action_type}
        body.update(
            _pick(
                params,
                ["size", "disk", "image", "name", "kernel", "backup_policy"],
            )
        )
        data = self._do_request(
            "POST",
            f"/droplets/{droplet_id}/actions",
            credentials,
            json=body,
        )
        action = data.get("action", {})
        return {
            "action": {
                "id": action.get("id"),
                "status": action.get("status"),
                "type": action.get("type"),
                "started_at": action.get("started_at"),
                "completed_at": action.get("completed_at"),
            }
        }

    # --- Domains ---

    def _list_domains(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request("GET", "/domains", credentials, params=query)

        domains = []
        for d in data.get("domains", []):
            domains.append(
                {
                    "name": d.get("name"),
                    "ttl": d.get("ttl"),
                    "zone_file": d.get("zone_file"),
                }
            )
        return {"domains": domains}

    def _get_domain(self, params: dict, credentials: dict) -> dict:
        domain_name = _seg(params, "domain_name")
        if not domain_name:
            raise ExecutionError(BAD_REQUEST, "domain_name is required")

        data = self._do_request("GET", f"/domains/{domain_name}", credentials)
        d = data.get("domain", {})
        return {
            "domain": {
                "name": d.get("name"),
                "ttl": d.get("ttl"),
                "zone_file": d.get("zone_file"),
            }
        }

    # --- DNS Records ---

    def _list_domain_records(self, params: dict, credentials: dict) -> dict:
        domain_name = _seg(params, "domain_name")
        if not domain_name:
            raise ExecutionError(BAD_REQUEST, "domain_name is required")

        query = {}
        if params.get("type"):
            query["type"] = params["type"]
        if params.get("name"):
            query["name"] = params["name"]
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request(
            "GET",
            f"/domains/{domain_name}/records",
            credentials,
            params=query,
        )

        records = []
        for r in data.get("domain_records", []):
            records.append(self._extract_record(r))
        return {"records": records}

    def _create_domain_record(self, params: dict, credentials: dict) -> dict:
        domain_name = _seg(params, "domain_name")
        if not domain_name:
            raise ExecutionError(BAD_REQUEST, "domain_name is required")
        record_type = params.get("type")
        if not record_type:
            raise ExecutionError(BAD_REQUEST, "type is required")
        name = params.get("name")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        data_val = params.get("data")
        if not data_val:
            raise ExecutionError(BAD_REQUEST, "data is required")

        body = {
            "type": record_type,
            "name": name,
            "data": data_val,
        }
        if params.get("ttl"):
            body["ttl"] = params["ttl"]
        if params.get("priority") is not None:
            body["priority"] = params["priority"]
        if params.get("port") is not None:
            body["port"] = params["port"]
        if params.get("weight") is not None:
            body["weight"] = params["weight"]

        data = self._do_request(
            "POST",
            f"/domains/{domain_name}/records",
            credentials,
            json=body,
        )
        return {"record": self._extract_record(data.get("domain_record", {}))}

    def _update_domain_record(self, params: dict, credentials: dict) -> dict:
        domain_name = _seg(params, "domain_name")
        if not domain_name:
            raise ExecutionError(BAD_REQUEST, "domain_name is required")
        record_id = _seg(params, "record_id")
        if not record_id:
            raise ExecutionError(BAD_REQUEST, "record_id is required")

        body = {}
        if params.get("name"):
            body["name"] = params["name"]
        if params.get("data"):
            body["data"] = params["data"]
        if params.get("ttl"):
            body["ttl"] = params["ttl"]
        if params.get("priority") is not None:
            body["priority"] = params["priority"]

        data = self._do_request(
            "PUT",
            f"/domains/{domain_name}/records/{record_id}",
            credentials,
            json=body,
        )
        return {"record": self._extract_record(data.get("domain_record", {}))}

    def _delete_domain_record(self, params: dict, credentials: dict) -> dict:
        domain_name = _seg(params, "domain_name")
        if not domain_name:
            raise ExecutionError(BAD_REQUEST, "domain_name is required")
        record_id = _seg(params, "record_id")
        if not record_id:
            raise ExecutionError(BAD_REQUEST, "record_id is required")

        self._do_request(
            "DELETE",
            f"/domains/{domain_name}/records/{record_id}",
            credentials,
        )
        return {"deleted": True}

    # --- Databases ---

    def _list_databases(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request("GET", "/databases", credentials, params=query)

        databases = []
        for db in data.get("databases", []):
            databases.append(self._extract_database(db))
        return {"databases": databases}

    def _get_database(self, params: dict, credentials: dict) -> dict:
        database_id = _seg(params, "database_id")
        if not database_id:
            raise ExecutionError(BAD_REQUEST, "database_id is required")

        data = self._do_request("GET", f"/databases/{database_id}", credentials)
        return {"database": self._extract_database(data.get("database", {}))}

    # --- App Platform ---

    def _list_apps(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request("GET", "/apps", credentials, params=query)

        apps = []
        for a in data.get("apps", []):
            apps.append(self._extract_app(a))
        return {"apps": apps}

    def _get_app(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        if not app_id:
            raise ExecutionError(BAD_REQUEST, "app_id is required")

        data = self._do_request("GET", f"/apps/{app_id}", credentials)
        return {"app": self._extract_app(data.get("app", {}))}

    def _create_app_deployment(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        if not app_id:
            raise ExecutionError(BAD_REQUEST, "app_id is required")

        body = {}
        if params.get("force_build"):
            body["force_build"] = params["force_build"]

        data = self._do_request(
            "POST",
            f"/apps/{app_id}/deployments",
            credentials,
            json=body,
        )
        dep = data.get("deployment", {})
        return {
            "deployment": {
                "id": dep.get("id"),
                "phase": dep.get("phase"),
                "created_at": dep.get("created_at"),
                "updated_at": dep.get("updated_at"),
                "cause": dep.get("cause"),
            }
        }

    # --- Volumes ---

    def _list_volumes(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("region"):
            query["region"] = params["region"]
        if params.get("name"):
            query["name"] = params["name"]
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request("GET", "/volumes", credentials, params=query)

        volumes = []
        for v in data.get("volumes", []):
            volumes.append(self._extract_volume(v))
        return {"volumes": volumes}

    def _get_volume(self, params: dict, credentials: dict) -> dict:
        volume_id = _seg(params, "volume_id")
        if not volume_id:
            raise ExecutionError(BAD_REQUEST, "volume_id is required")

        data = self._do_request("GET", f"/volumes/{volume_id}", credentials)
        return {"volume": self._extract_volume(data.get("volume", {}))}

    # --- Droplet snapshots ---

    def _snapshot_droplet(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        if not droplet_id:
            raise ExecutionError(BAD_REQUEST, "droplet_id is required")

        body = {"type": "snapshot"}
        if params.get("name"):
            body["name"] = params["name"]

        data = self._do_request(
            "POST",
            f"/droplets/{droplet_id}/actions",
            credentials,
            json=body,
        )
        action = data.get("action", {})
        return {
            "action": {
                "id": action.get("id"),
                "status": action.get("status"),
                "type": action.get("type"),
                "started_at": action.get("started_at"),
                "completed_at": action.get("completed_at"),
            }
        }

    def _list_droplet_snapshots(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        if not droplet_id:
            raise ExecutionError(BAD_REQUEST, "droplet_id is required")

        data = self._do_request("GET", f"/droplets/{droplet_id}/snapshots", credentials)
        return {
            "snapshots": [self._extract_snapshot(s) for s in data.get("snapshots", [])]
        }

    # --- Account snapshots ---

    def _list_snapshots(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("resource_type"):
            query["resource_type"] = params["resource_type"]
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request("GET", "/snapshots", credentials, params=query)
        return {
            "snapshots": [self._extract_snapshot(s) for s in data.get("snapshots", [])]
        }

    def _delete_snapshot(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _seg(params, "snapshot_id")
        if not snapshot_id:
            raise ExecutionError(BAD_REQUEST, "snapshot_id is required")

        self._do_request("DELETE", f"/snapshots/{snapshot_id}", credentials)
        return {"deleted": True}

    # --- Images ---

    def _list_images(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("type"):
            query["type"] = params["type"]
        if params.get("private") is not None:
            query["private"] = "true" if params["private"] else "false"
        if params.get("tag_name"):
            query["tag_name"] = params["tag_name"]
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request("GET", "/images", credentials, params=query)
        return {
            "images": [
                {
                    "id": i.get("id"),
                    "name": i.get("name"),
                    "distribution": i.get("distribution"),
                    "slug": i.get("slug"),
                    "public": i.get("public"),
                    "regions": i.get("regions", []),
                    "type": i.get("type"),
                    "size_gigabytes": i.get("size_gigabytes"),
                    "created_at": i.get("created_at"),
                }
                for i in data.get("images", [])
            ]
        }

    # --- SSH keys ---

    def _list_ssh_keys(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request("GET", "/account/keys", credentials, params=query)
        return {
            "ssh_keys": [
                {
                    "id": k.get("id"),
                    "name": k.get("name"),
                    "fingerprint": k.get("fingerprint"),
                }
                for k in data.get("ssh_keys", [])
            ]
        }

    def _create_ssh_key(self, params: dict, credentials: dict) -> dict:
        name = params.get("name")
        public_key = params.get("public_key")
        if not name:
            raise ExecutionError(BAD_REQUEST, "name is required")
        if not public_key:
            raise ExecutionError(BAD_REQUEST, "public_key is required")

        body = {"name": name, "public_key": public_key}
        data = self._do_request("POST", "/account/keys", credentials, json=body)
        k = data.get("ssh_key", {})
        return {
            "ssh_key": {
                "id": k.get("id"),
                "name": k.get("name"),
                "fingerprint": k.get("fingerprint"),
            }
        }

    def _delete_ssh_key(self, params: dict, credentials: dict) -> dict:
        ssh_key_id = _seg(params, "ssh_key_id")
        if not ssh_key_id:
            raise ExecutionError(BAD_REQUEST, "ssh_key_id is required")

        self._do_request("DELETE", f"/account/keys/{ssh_key_id}", credentials)
        return {"deleted": True}

    # --- Resolvers ---

    def _list_regions(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request("GET", "/regions", credentials, params=query)
        return {
            "regions": [
                {
                    "slug": r.get("slug"),
                    "name": r.get("name"),
                    "available": r.get("available"),
                    "features": r.get("features", []),
                    "sizes": r.get("sizes", []),
                }
                for r in data.get("regions", [])
            ]
        }

    def _list_sizes(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request("GET", "/sizes", credentials, params=query)
        return {
            "sizes": [
                {
                    "slug": s.get("slug"),
                    "memory": s.get("memory"),
                    "vcpus": s.get("vcpus"),
                    "disk": s.get("disk"),
                    "transfer": s.get("transfer"),
                    "price_monthly": s.get("price_monthly"),
                    "price_hourly": s.get("price_hourly"),
                    "regions": s.get("regions", []),
                    "available": s.get("available"),
                }
                for s in data.get("sizes", [])
            ]
        }

    # --- Database extras ---

    def _list_db_firewall_rules(self, params: dict, credentials: dict) -> dict:
        database_id = _seg(params, "database_id")
        if not database_id:
            raise ExecutionError(BAD_REQUEST, "database_id is required")

        data = self._do_request(
            "GET", f"/databases/{database_id}/firewall", credentials
        )
        return {"rules": data.get("rules", [])}

    def _list_db_backups(self, params: dict, credentials: dict) -> dict:
        database_id = _seg(params, "database_id")
        if not database_id:
            raise ExecutionError(BAD_REQUEST, "database_id is required")

        data = self._do_request("GET", f"/databases/{database_id}/backups", credentials)
        return {"backups": data.get("backups", [])}

    # --- App Platform extras ---

    def _list_app_deployments(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        if not app_id:
            raise ExecutionError(BAD_REQUEST, "app_id is required")

        query = {}
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request(
            "GET", f"/apps/{app_id}/deployments", credentials, params=query
        )
        return {
            "deployments": [
                {
                    "id": d.get("id"),
                    "phase": d.get("phase"),
                    "created_at": d.get("created_at"),
                    "updated_at": d.get("updated_at"),
                    "cause": d.get("cause"),
                }
                for d in data.get("deployments", [])
            ]
        }

    def _get_app_deployment(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        deployment_id = _seg(params, "deployment_id")
        if not app_id:
            raise ExecutionError(BAD_REQUEST, "app_id is required")
        if not deployment_id:
            raise ExecutionError(BAD_REQUEST, "deployment_id is required")

        data = self._do_request(
            "GET", f"/apps/{app_id}/deployments/{deployment_id}", credentials
        )
        d = data.get("deployment", {})
        return {
            "deployment": {
                "id": d.get("id"),
                "phase": d.get("phase"),
                "created_at": d.get("created_at"),
                "updated_at": d.get("updated_at"),
                "cause": d.get("cause"),
                "progress": d.get("progress"),
            }
        }

    def _get_app_logs(self, params: dict, credentials: dict) -> dict:
        app_id = _seg(params, "app_id")
        deployment_id = _seg(params, "deployment_id")
        if not app_id:
            raise ExecutionError(BAD_REQUEST, "app_id is required")
        if not deployment_id:
            raise ExecutionError(BAD_REQUEST, "deployment_id is required")

        component_name = params.get("component_name")
        path = (
            f"/apps/{app_id}/deployments/{deployment_id}/components/{_seg(params, 'component_name')}/logs"
            if component_name
            else f"/apps/{app_id}/deployments/{deployment_id}/logs"
        )

        query = {}
        if params.get("type"):
            query["type"] = params["type"]

        data = self._do_request("GET", path, credentials, params=query)
        # Response contains presigned `historic_urls` and `live_url` — scrub these.
        return scrub.drop(data, ["historic_urls", "live_url"])

    # --- Kubernetes (DOKS) ---

    def _list_kube_clusters(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request(
            "GET", "/kubernetes/clusters", credentials, params=query
        )
        return {
            "kubernetes_clusters": [
                self._extract_kube_cluster(c)
                for c in data.get("kubernetes_clusters", [])
            ]
        }

    def _get_kube_cluster(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        if not cluster_id:
            raise ExecutionError(BAD_REQUEST, "cluster_id is required")

        data = self._do_request(
            "GET", f"/kubernetes/clusters/{cluster_id}", credentials
        )
        return {
            "kubernetes_cluster": self._extract_kube_cluster(
                data.get("kubernetes_cluster", {})
            )
        }

    def _get_kubeconfig(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        if not cluster_id:
            raise ExecutionError(BAD_REQUEST, "cluster_id is required")

        query = {}
        if params.get("expiry_seconds"):
            query["expiry_seconds"] = params["expiry_seconds"]

        # Kubeconfig is YAML; the API returns text. We surface bytes -- but
        # the embedded token IS the credential. Scrub from the kubeconfig
        # before returning, so the agent gets cluster topology without the
        # bearer token.
        token = credentials["access_token"]
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/yaml",
        }
        resp = self.http.request(
            "GET",
            f"/kubernetes/clusters/{cluster_id}/kubeconfig",
            headers=headers,
            params=query,
        )
        body = resp.text if resp.content else ""
        # Drop the token line(s) so credentials never leave the gateway.
        scrubbed_lines = []
        for line in body.splitlines():
            stripped = line.strip()
            if (
                stripped.startswith("token:")
                or stripped.startswith("client-certificate-data:")
                or stripped.startswith("client-key-data:")
            ):
                key = stripped.split(":", 1)[0]
                indent = line[: len(line) - len(line.lstrip())]
                scrubbed_lines.append(f"{indent}{key}: ***")
            else:
                scrubbed_lines.append(line)
        return {"kubeconfig": "\n".join(scrubbed_lines)}

    def _delete_kube_cluster(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        if not cluster_id:
            raise ExecutionError(BAD_REQUEST, "cluster_id is required")

        self._do_request("DELETE", f"/kubernetes/clusters/{cluster_id}", credentials)
        return {"deleted": True}

    # --- Load balancers ---

    def _list_load_balancers(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request("GET", "/load_balancers", credentials, params=query)
        return {
            "load_balancers": [
                self._extract_lb(lb) for lb in data.get("load_balancers", [])
            ]
        }

    def _get_load_balancer(self, params: dict, credentials: dict) -> dict:
        lb_id = _seg(params, "lb_id")
        if not lb_id:
            raise ExecutionError(BAD_REQUEST, "lb_id is required")

        data = self._do_request("GET", f"/load_balancers/{lb_id}", credentials)
        return {"load_balancer": self._extract_lb(data.get("load_balancer", {}))}

    # --- Actions ---

    def _get_action(self, params: dict, credentials: dict) -> dict:
        action_id = _seg(params, "action_id")
        if not action_id:
            raise ExecutionError(BAD_REQUEST, "action_id is required")

        data = self._do_request("GET", f"/actions/{action_id}", credentials)
        action = data.get("action", {})
        return {
            "action": {
                "id": action.get("id"),
                "status": action.get("status"),
                "type": action.get("type"),
                "started_at": action.get("started_at"),
                "completed_at": action.get("completed_at"),
                "resource_id": action.get("resource_id"),
                "resource_type": action.get("resource_type"),
                "region_slug": action.get("region_slug"),
            }
        }

    # --- Projects ---

    def _list_projects(self, params: dict, credentials: dict) -> dict:
        query = {}
        if params.get("per_page"):
            query["per_page"] = min(params["per_page"], 200)
        if params.get("page"):
            query["page"] = params["page"]

        data = self._do_request("GET", "/projects", credentials, params=query)
        return {
            "projects": [
                {
                    "id": p.get("id"),
                    "name": p.get("name"),
                    "description": p.get("description"),
                    "purpose": p.get("purpose"),
                    "environment": p.get("environment"),
                    "is_default": p.get("is_default"),
                    "created_at": p.get("created_at"),
                    "updated_at": p.get("updated_at"),
                }
                for p in data.get("projects", [])
            ]
        }

    # --- Account-level actions ---

    def _list_actions(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/actions", credentials, params=_paging(params))
        return {"actions": [self._extract_action(a) for a in data.get("actions", [])]}

    # --- SSH key extras ---

    def _get_ssh_key(self, params: dict, credentials: dict) -> dict:
        key_id = _seg(params, "ssh_key_id")
        data = self._do_request("GET", f"/account/keys/{key_id}", credentials)
        return {"ssh_key": self._extract_ssh_key(data.get("ssh_key", {}))}

    def _update_ssh_key(self, params: dict, credentials: dict) -> dict:
        key_id = _seg(params, "ssh_key_id")
        body = {"name": _require(params, "name")}
        data = self._do_request(
            "PUT", f"/account/keys/{key_id}", credentials, json=body
        )
        return {"ssh_key": self._extract_ssh_key(data.get("ssh_key", {}))}

    # --- Snapshot extras ---

    def _get_snapshot(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _seg(params, "snapshot_id")
        data = self._do_request("GET", f"/snapshots/{snapshot_id}", credentials)
        return {"snapshot": self._extract_snapshot(data.get("snapshot", {}))}

    # --- Image extras ---

    def _get_image(self, params: dict, credentials: dict) -> dict:
        image_id = _seg(params, "image_id")
        data = self._do_request("GET", f"/images/{image_id}", credentials)
        return {"image": data.get("image", {})}

    def _create_image(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _require(params, "name"),
            "url": _require(params, "url"),
            "region": _require(params, "region"),
            **_pick(params, ["distribution", "description", "tags"]),
        }
        data = self._do_request("POST", "/images", credentials, json=body)
        return {"image": data.get("image", {})}

    def _update_image(self, params: dict, credentials: dict) -> dict:
        image_id = _seg(params, "image_id")
        body = _pick(params, ["name", "distribution", "description"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "one of name, distribution or description is required"
            )
        data = self._do_request("PUT", f"/images/{image_id}", credentials, json=body)
        return {"image": data.get("image", {})}

    def _delete_image(self, params: dict, credentials: dict) -> dict:
        image_id = _seg(params, "image_id")
        self._do_request("DELETE", f"/images/{image_id}", credentials)
        return {"deleted": True}

    def _image_action(self, params: dict, credentials: dict) -> dict:
        image_id = _seg(params, "image_id")
        action_type = _require(params, "type")
        body = {"type": action_type}
        if action_type == "transfer":
            body["region"] = _require(params, "region")
        data = self._do_request(
            "POST", f"/images/{image_id}/actions", credentials, json=body
        )
        return {"action": self._extract_action(data.get("action", data))}

    def _list_image_actions(self, params: dict, credentials: dict) -> dict:
        image_id = _seg(params, "image_id")
        data = self._do_request(
            "GET", f"/images/{image_id}/actions", credentials, params=_paging(params)
        )
        return {"actions": [self._extract_action(a) for a in data.get("actions", [])]}

    def _get_image_action(self, params: dict, credentials: dict) -> dict:
        image_id = _seg(params, "image_id")
        action_id = _seg(params, "action_id")
        data = self._do_request(
            "GET", f"/images/{image_id}/actions/{action_id}", credentials
        )
        return {"action": self._extract_action(data.get("action", data))}

    # --- 1-Click applications ---

    def _list_one_clicks(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ["type"])
        data = self._do_request("GET", "/1-clicks", credentials, params=query)
        return {"one_clicks": data.get("1_clicks", [])}

    def _install_kubernetes_one_clicks(self, params: dict, credentials: dict) -> dict:
        body = {
            "addon_slugs": _require(params, "addon_slugs"),
            "cluster_uuid": _require(params, "cluster_uuid"),
        }
        data = self._do_request("POST", "/1-clicks/kubernetes", credentials, json=body)
        return {"message": data.get("message")}

    # --- Droplet extras ---

    def _list_droplet_actions(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        data = self._do_request(
            "GET",
            f"/droplets/{droplet_id}/actions",
            credentials,
            params=_paging(params),
        )
        return {"actions": [self._extract_action(a) for a in data.get("actions", [])]}

    def _get_droplet_action(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        action_id = _seg(params, "action_id")
        data = self._do_request(
            "GET", f"/droplets/{droplet_id}/actions/{action_id}", credentials
        )
        return {"action": self._extract_action(data.get("action", {}))}

    def _droplet_action_by_tag(self, params: dict, credentials: dict) -> dict:
        query = {"tag_name": _require(params, "tag_name")}
        body = {"type": _require(params, "type")}
        if params.get("name"):
            body["name"] = params["name"]
        data = self._do_request(
            "POST", "/droplets/actions", credentials, params=query, json=body
        )
        return {"actions": [self._extract_action(a) for a in data.get("actions", [])]}

    def _delete_droplets_by_tag(self, params: dict, credentials: dict) -> dict:
        query = {"tag_name": _require(params, "tag_name")}
        self._do_request("DELETE", "/droplets", credentials, params=query)
        return {"deleted": True}

    def _list_droplet_backups(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        data = self._do_request(
            "GET",
            f"/droplets/{droplet_id}/backups",
            credentials,
            params=_paging(params),
        )
        return {"backups": [self._extract_snapshot(b) for b in data.get("backups", [])]}

    def _get_droplet_backup_policy(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        data = self._do_request(
            "GET", f"/droplets/{droplet_id}/backups/policy", credentials
        )
        return {"policy": data.get("policy", {})}

    def _list_droplet_backup_policies(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET", "/droplets/backups/policies", credentials, params=_paging(params)
        )
        return {"policies": data.get("policies", {})}

    def _list_supported_backup_policies(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET", "/droplets/backups/supported_policies", credentials
        )
        return {"supported_policies": data.get("supported_policies", [])}

    def _list_droplet_kernels(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        data = self._do_request(
            "GET",
            f"/droplets/{droplet_id}/kernels",
            credentials,
            params=_paging(params),
        )
        return {"kernels": data.get("kernels", [])}

    def _list_droplet_firewalls(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        data = self._do_request(
            "GET",
            f"/droplets/{droplet_id}/firewalls",
            credentials,
            params=_paging(params),
        )
        return {"firewalls": data.get("firewalls", [])}

    def _list_droplet_neighbors(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        data = self._do_request("GET", f"/droplets/{droplet_id}/neighbors", credentials)
        return {
            "droplets": [self._extract_droplet(d) for d in data.get("droplets", [])]
        }

    def _list_droplet_neighbor_ids(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/reports/droplet_neighbors_ids", credentials)
        return {"neighbor_ids": data.get("neighbor_ids", [])}

    def _list_droplet_associated_resources(
        self, params: dict, credentials: dict
    ) -> dict:
        droplet_id = _seg(params, "droplet_id")
        data = self._do_request(
            "GET",
            f"/droplets/{droplet_id}/destroy_with_associated_resources",
            credentials,
        )
        return {
            key: data.get(key, [])
            for key in (
                "reserved_ips",
                "floating_ips",
                "snapshots",
                "volumes",
                "volume_snapshots",
            )
        }

    def _destroy_droplet_selective(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        body = _pick(
            params,
            [
                "reserved_ips",
                "floating_ips",
                "snapshots",
                "volumes",
                "volume_snapshots",
            ],
        )
        self._do_request(
            "DELETE",
            f"/droplets/{droplet_id}/destroy_with_associated_resources/selective",
            credentials,
            json=body,
        )
        return {"accepted": True}

    def _destroy_droplet_dangerous(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        self._do_request(
            "DELETE",
            f"/droplets/{droplet_id}/destroy_with_associated_resources/dangerous",
            credentials,
            headers={"X-Dangerous": "true"},
        )
        return {"accepted": True}

    def _get_droplet_destroy_status(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        data = self._do_request(
            "GET",
            f"/droplets/{droplet_id}/destroy_with_associated_resources/status",
            credentials,
        )
        return {
            "status": {
                "droplet": data.get("droplet"),
                "resources": data.get("resources"),
                "completed_at": data.get("completed_at"),
                "failures": data.get("failures"),
            }
        }

    def _retry_droplet_destroy(self, params: dict, credentials: dict) -> dict:
        droplet_id = _seg(params, "droplet_id")
        self._do_request(
            "POST",
            f"/droplets/{droplet_id}/destroy_with_associated_resources/retry",
            credentials,
        )
        return {"accepted": True}

    # --- Droplet autoscale pools ---

    def _list_autoscale_pools(self, params: dict, credentials: dict) -> dict:
        query = _paging(params, _pick(params, ["name"]))
        data = self._do_request("GET", "/droplets/autoscale", credentials, params=query)
        return {"autoscale_pools": data.get("autoscale_pools", [])}

    def _create_autoscale_pool(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _require(params, "name"),
            "config": _require(params, "config"),
            "droplet_template": _require(params, "droplet_template"),
        }
        data = self._do_request("POST", "/droplets/autoscale", credentials, json=body)
        return {"autoscale_pool": data.get("autoscale_pool", {})}

    def _get_autoscale_pool(self, params: dict, credentials: dict) -> dict:
        pool_id = _seg(params, "autoscale_pool_id")
        data = self._do_request("GET", f"/droplets/autoscale/{pool_id}", credentials)
        return {"autoscale_pool": data.get("autoscale_pool", {})}

    def _update_autoscale_pool(self, params: dict, credentials: dict) -> dict:
        pool_id = _seg(params, "autoscale_pool_id")
        body = {
            "name": _require(params, "name"),
            "config": _require(params, "config"),
            "droplet_template": _require(params, "droplet_template"),
        }
        data = self._do_request(
            "PUT", f"/droplets/autoscale/{pool_id}", credentials, json=body
        )
        return {"autoscale_pool": data.get("autoscale_pool", {})}

    def _delete_autoscale_pool(self, params: dict, credentials: dict) -> dict:
        pool_id = _seg(params, "autoscale_pool_id")
        self._do_request("DELETE", f"/droplets/autoscale/{pool_id}", credentials)
        return {"deleted": True}

    def _delete_autoscale_pool_dangerous(self, params: dict, credentials: dict) -> dict:
        pool_id = _seg(params, "autoscale_pool_id")
        self._do_request(
            "DELETE",
            f"/droplets/autoscale/{pool_id}/dangerous",
            credentials,
            headers={"X-Dangerous": "true"},
        )
        return {"deleted": True}

    def _list_autoscale_pool_members(self, params: dict, credentials: dict) -> dict:
        pool_id = _seg(params, "autoscale_pool_id")
        data = self._do_request(
            "GET",
            f"/droplets/autoscale/{pool_id}/members",
            credentials,
            params=_paging(params),
        )
        return {"droplets": data.get("droplets", [])}

    def _list_autoscale_pool_history(self, params: dict, credentials: dict) -> dict:
        pool_id = _seg(params, "autoscale_pool_id")
        data = self._do_request(
            "GET",
            f"/droplets/autoscale/{pool_id}/history",
            credentials,
            params=_paging(params),
        )
        return {"history": data.get("history", [])}

    # --- Domain extras ---

    def _create_domain(self, params: dict, credentials: dict) -> dict:
        body = {"name": _require(params, "name"), **_pick(params, ["ip_address"])}
        data = self._do_request("POST", "/domains", credentials, json=body)
        d = data.get("domain", {})
        return {
            "domain": {
                "name": d.get("name"),
                "ttl": d.get("ttl"),
                "zone_file": d.get("zone_file"),
            }
        }

    def _delete_domain(self, params: dict, credentials: dict) -> dict:
        domain_name = _seg(params, "domain_name")
        self._do_request("DELETE", f"/domains/{domain_name}", credentials)
        return {"deleted": True}

    def _get_domain_record(self, params: dict, credentials: dict) -> dict:
        domain_name = _seg(params, "domain_name")
        record_id = _seg(params, "record_id")
        data = self._do_request(
            "GET", f"/domains/{domain_name}/records/{record_id}", credentials
        )
        return {"record": self._extract_record(data.get("domain_record", {}))}

    # --- Firewalls ---

    def _list_firewalls(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET", "/firewalls", credentials, params=_paging(params)
        )
        return {"firewalls": data.get("firewalls", [])}

    def _create_firewall(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _require(params, "name"),
            **_pick(params, ["inbound_rules", "outbound_rules", "droplet_ids", "tags"]),
        }
        data = self._do_request("POST", "/firewalls", credentials, json=body)
        return {"firewall": data.get("firewall", {})}

    def _get_firewall(self, params: dict, credentials: dict) -> dict:
        firewall_id = _seg(params, "firewall_id")
        data = self._do_request("GET", f"/firewalls/{firewall_id}", credentials)
        return {"firewall": data.get("firewall", {})}

    def _update_firewall(self, params: dict, credentials: dict) -> dict:
        firewall_id = _seg(params, "firewall_id")
        body = {
            "name": _require(params, "name"),
            **_pick(params, ["inbound_rules", "outbound_rules", "droplet_ids", "tags"]),
        }
        data = self._do_request(
            "PUT", f"/firewalls/{firewall_id}", credentials, json=body
        )
        return {"firewall": data.get("firewall", {})}

    def _delete_firewall(self, params: dict, credentials: dict) -> dict:
        firewall_id = _seg(params, "firewall_id")
        self._do_request("DELETE", f"/firewalls/{firewall_id}", credentials)
        return {"deleted": True}

    def _firewall_droplets(self, method: str, params: dict, credentials: dict) -> dict:
        firewall_id = _seg(params, "firewall_id")
        body = {"droplet_ids": _require(params, "droplet_ids")}
        self._do_request(
            method, f"/firewalls/{firewall_id}/droplets", credentials, json=body
        )
        return {"updated": True}

    def _add_firewall_droplets(self, params: dict, credentials: dict) -> dict:
        return self._firewall_droplets("POST", params, credentials)

    def _remove_firewall_droplets(self, params: dict, credentials: dict) -> dict:
        return self._firewall_droplets("DELETE", params, credentials)

    def _firewall_tags(self, method: str, params: dict, credentials: dict) -> dict:
        firewall_id = _seg(params, "firewall_id")
        body = {"tags": _require(params, "tags")}
        self._do_request(
            method, f"/firewalls/{firewall_id}/tags", credentials, json=body
        )
        return {"updated": True}

    def _add_firewall_tags(self, params: dict, credentials: dict) -> dict:
        return self._firewall_tags("POST", params, credentials)

    def _remove_firewall_tags(self, params: dict, credentials: dict) -> dict:
        return self._firewall_tags("DELETE", params, credentials)

    def _firewall_rules(self, method: str, params: dict, credentials: dict) -> dict:
        firewall_id = _seg(params, "firewall_id")
        body = _pick(params, ["inbound_rules", "outbound_rules"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "inbound_rules or outbound_rules is required"
            )
        self._do_request(
            method, f"/firewalls/{firewall_id}/rules", credentials, json=body
        )
        return {"updated": True}

    def _add_firewall_rules(self, params: dict, credentials: dict) -> dict:
        return self._firewall_rules("POST", params, credentials)

    def _remove_firewall_rules(self, params: dict, credentials: dict) -> dict:
        return self._firewall_rules("DELETE", params, credentials)

    # --- Reserved IPs ---

    def _list_reserved_ips(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET", "/reserved_ips", credentials, params=_paging(params)
        )
        return {"reserved_ips": data.get("reserved_ips", [])}

    def _create_reserved_ip(self, params: dict, credentials: dict) -> dict:
        body = _pick(params, ["droplet_id", "region", "project_id"])
        if "droplet_id" not in body and "region" not in body:
            raise ExecutionError(BAD_REQUEST, "droplet_id or region is required")
        data = self._do_request("POST", "/reserved_ips", credentials, json=body)
        return {"reserved_ip": data.get("reserved_ip", {})}

    def _get_reserved_ip(self, params: dict, credentials: dict) -> dict:
        ip = _seg(params, "reserved_ip")
        data = self._do_request("GET", f"/reserved_ips/{ip}", credentials)
        return {"reserved_ip": data.get("reserved_ip", {})}

    def _delete_reserved_ip(self, params: dict, credentials: dict) -> dict:
        ip = _seg(params, "reserved_ip")
        self._do_request("DELETE", f"/reserved_ips/{ip}", credentials)
        return {"deleted": True}

    def _reserved_ip_action(self, params: dict, credentials: dict) -> dict:
        ip = _seg(params, "reserved_ip")
        action_type = _require(params, "type")
        body = {"type": action_type}
        if action_type == "assign":
            body["droplet_id"] = _require(params, "droplet_id")
        data = self._do_request(
            "POST", f"/reserved_ips/{ip}/actions", credentials, json=body
        )
        return {"action": self._extract_action(data.get("action", {}))}

    def _list_reserved_ip_actions(self, params: dict, credentials: dict) -> dict:
        ip = _seg(params, "reserved_ip")
        data = self._do_request(
            "GET", f"/reserved_ips/{ip}/actions", credentials, params=_paging(params)
        )
        return {"actions": [self._extract_action(a) for a in data.get("actions", [])]}

    def _get_reserved_ip_action(self, params: dict, credentials: dict) -> dict:
        ip = _seg(params, "reserved_ip")
        action_id = _seg(params, "action_id")
        data = self._do_request(
            "GET", f"/reserved_ips/{ip}/actions/{action_id}", credentials
        )
        return {"action": self._extract_action(data.get("action", {}))}

    def _list_reserved_ipv6(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET", "/reserved_ipv6", credentials, params=_paging(params)
        )
        return {"reserved_ipv6s": data.get("reserved_ipv6s", [])}

    def _create_reserved_ipv6(self, params: dict, credentials: dict) -> dict:
        body = {"region_slug": _require(params, "region_slug")}
        data = self._do_request("POST", "/reserved_ipv6", credentials, json=body)
        return {"reserved_ipv6": data.get("reserved_ipv6", {})}

    def _get_reserved_ipv6(self, params: dict, credentials: dict) -> dict:
        ip = _seg(params, "reserved_ipv6")
        data = self._do_request("GET", f"/reserved_ipv6/{ip}", credentials)
        return {"reserved_ipv6": data.get("reserved_ipv6", {})}

    def _delete_reserved_ipv6(self, params: dict, credentials: dict) -> dict:
        ip = _seg(params, "reserved_ipv6")
        self._do_request("DELETE", f"/reserved_ipv6/{ip}", credentials)
        return {"deleted": True}

    def _reserved_ipv6_action(self, params: dict, credentials: dict) -> dict:
        ip = _seg(params, "reserved_ipv6")
        action_type = _require(params, "type")
        body = {"type": action_type}
        if action_type == "assign":
            body["droplet_id"] = _require(params, "droplet_id")
        data = self._do_request(
            "POST", f"/reserved_ipv6/{ip}/actions", credentials, json=body
        )
        return {"action": self._extract_action(data.get("action", {}))}

    # --- VPCs ---

    def _list_vpcs(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/vpcs", credentials, params=_paging(params))
        return {"vpcs": data.get("vpcs", [])}

    def _create_vpc(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _require(params, "name"),
            "region": _require(params, "region"),
            **_pick(params, ["description", "ip_range"]),
        }
        data = self._do_request("POST", "/vpcs", credentials, json=body)
        return {"vpc": data.get("vpc", {})}

    def _get_vpc(self, params: dict, credentials: dict) -> dict:
        vpc_id = _seg(params, "vpc_id")
        data = self._do_request("GET", f"/vpcs/{vpc_id}", credentials)
        return {"vpc": data.get("vpc", {})}

    def _update_vpc(self, params: dict, credentials: dict) -> dict:
        vpc_id = _seg(params, "vpc_id")
        body = _pick(params, ["name", "description", "default"])
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "one of name, description or default is required"
            )
        data = self._do_request("PATCH", f"/vpcs/{vpc_id}", credentials, json=body)
        return {"vpc": data.get("vpc", {})}

    def _delete_vpc(self, params: dict, credentials: dict) -> dict:
        vpc_id = _seg(params, "vpc_id")
        self._do_request("DELETE", f"/vpcs/{vpc_id}", credentials)
        return {"deleted": True}

    def _list_vpc_members(self, params: dict, credentials: dict) -> dict:
        vpc_id = _seg(params, "vpc_id")
        query = _paging(params, _pick(params, ["resource_type"]))
        data = self._do_request(
            "GET", f"/vpcs/{vpc_id}/members", credentials, params=query
        )
        return {"members": data.get("members", [])}

    def _list_vpc_peerings_for_vpc(self, params: dict, credentials: dict) -> dict:
        vpc_id = _seg(params, "vpc_id")
        data = self._do_request(
            "GET", f"/vpcs/{vpc_id}/peerings", credentials, params=_paging(params)
        )
        return {"peerings": data.get("peerings", [])}

    def _create_vpc_peering_for_vpc(self, params: dict, credentials: dict) -> dict:
        vpc_id = _seg(params, "vpc_id")
        body = {
            "name": _require(params, "name"),
            "vpc_id": _require(params, "peer_vpc_id"),
        }
        data = self._do_request(
            "POST", f"/vpcs/{vpc_id}/peerings", credentials, json=body
        )
        return {"peering": data.get("peering", {})}

    def _update_vpc_peering_for_vpc(self, params: dict, credentials: dict) -> dict:
        vpc_id = _seg(params, "vpc_id")
        peering_id = _seg(params, "vpc_peering_id")
        body = {"name": _require(params, "name")}
        data = self._do_request(
            "PATCH",
            f"/vpcs/{vpc_id}/peerings/{peering_id}",
            credentials,
            json=body,
        )
        return {"peering": data.get("peering", {})}

    # --- VPC peerings ---

    def _list_vpc_peerings(self, params: dict, credentials: dict) -> dict:
        query = _paging(params, _pick(params, ["region"]))
        data = self._do_request("GET", "/vpc_peerings", credentials, params=query)
        return {"vpc_peerings": data.get("vpc_peerings", [])}

    def _create_vpc_peering(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _require(params, "name"),
            "vpc_ids": _require(params, "vpc_ids"),
        }
        data = self._do_request("POST", "/vpc_peerings", credentials, json=body)
        return {"vpc_peering": data.get("vpc_peering", {})}

    def _get_vpc_peering(self, params: dict, credentials: dict) -> dict:
        peering_id = _seg(params, "vpc_peering_id")
        data = self._do_request("GET", f"/vpc_peerings/{peering_id}", credentials)
        return {"vpc_peering": data.get("vpc_peering", {})}

    def _update_vpc_peering(self, params: dict, credentials: dict) -> dict:
        peering_id = _seg(params, "vpc_peering_id")
        body = {"name": _require(params, "name")}
        data = self._do_request(
            "PATCH", f"/vpc_peerings/{peering_id}", credentials, json=body
        )
        return {"vpc_peering": data.get("vpc_peering", {})}

    def _delete_vpc_peering(self, params: dict, credentials: dict) -> dict:
        peering_id = _seg(params, "vpc_peering_id")
        data = self._do_request("DELETE", f"/vpc_peerings/{peering_id}", credentials)
        return {"vpc_peering": data.get("vpc_peering", {})}

    # --- VPC NAT gateways ---

    def _list_nat_gateways(self, params: dict, credentials: dict) -> dict:
        query = _paging(params, _pick(params, ["state", "region", "type", "name"]))
        data = self._do_request("GET", "/vpc_nat_gateways", credentials, params=query)
        return {"vpc_nat_gateways": data.get("vpc_nat_gateways", [])}

    def _create_nat_gateway(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _require(params, "name"),
            "type": params.get("type") or "PUBLIC",
            "region": _require(params, "region"),
            "size": _require(params, "size"),
            "vpcs": _require(params, "vpcs"),
            **_pick(
                params,
                [
                    "udp_timeout_seconds",
                    "icmp_timeout_seconds",
                    "tcp_timeout_seconds",
                    "egresses",
                ],
            ),
        }
        data = self._do_request("POST", "/vpc_nat_gateways", credentials, json=body)
        return {"vpc_nat_gateway": data.get("vpc_nat_gateway", {})}

    def _get_nat_gateway(self, params: dict, credentials: dict) -> dict:
        gateway_id = _seg(params, "nat_gateway_id")
        data = self._do_request("GET", f"/vpc_nat_gateways/{gateway_id}", credentials)
        return {"vpc_nat_gateway": data.get("vpc_nat_gateway", {})}

    def _update_nat_gateway(self, params: dict, credentials: dict) -> dict:
        gateway_id = _seg(params, "nat_gateway_id")
        body = {
            "name": _require(params, "name"),
            "size": _require(params, "size"),
            **_pick(
                params,
                ["udp_timeout_seconds", "icmp_timeout_seconds", "tcp_timeout_seconds"],
            ),
        }
        data = self._do_request(
            "PUT", f"/vpc_nat_gateways/{gateway_id}", credentials, json=body
        )
        return {"vpc_nat_gateway": data.get("vpc_nat_gateway", {})}

    def _delete_nat_gateway(self, params: dict, credentials: dict) -> dict:
        gateway_id = _seg(params, "nat_gateway_id")
        self._do_request("DELETE", f"/vpc_nat_gateways/{gateway_id}", credentials)
        return {"deleted": True}

    # --- Tags ---

    def _list_tags(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/tags", credentials, params=_paging(params))
        return {"tags": data.get("tags", [])}

    def _create_tag(self, params: dict, credentials: dict) -> dict:
        body = {"name": _require(params, "name")}
        data = self._do_request("POST", "/tags", credentials, json=body)
        return {"tag": data.get("tag", {})}

    def _get_tag(self, params: dict, credentials: dict) -> dict:
        tag = _seg(params, "tag_name")
        data = self._do_request("GET", f"/tags/{tag}", credentials)
        return {"tag": data.get("tag", {})}

    def _delete_tag(self, params: dict, credentials: dict) -> dict:
        tag = _seg(params, "tag_name")
        self._do_request("DELETE", f"/tags/{tag}", credentials)
        return {"deleted": True}

    def _tag_resources_request(
        self, method: str, params: dict, credentials: dict
    ) -> dict:
        tag = _seg(params, "tag_name")
        body = {"resources": _require(params, "resources")}
        self._do_request(method, f"/tags/{tag}/resources", credentials, json=body)
        return {"updated": True}

    def _tag_resources(self, params: dict, credentials: dict) -> dict:
        return self._tag_resources_request("POST", params, credentials)

    def _untag_resources(self, params: dict, credentials: dict) -> dict:
        return self._tag_resources_request("DELETE", params, credentials)

    # --- Volume extras ---

    def _create_volume(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _require(params, "name"),
            "size_gigabytes": _require(params, "size_gigabytes"),
            **_pick(
                params,
                [
                    "region",
                    "snapshot_id",
                    "description",
                    "filesystem_type",
                    "filesystem_label",
                    "tags",
                ],
            ),
        }
        if "region" not in body and "snapshot_id" not in body:
            raise ExecutionError(BAD_REQUEST, "region or snapshot_id is required")
        data = self._do_request("POST", "/volumes", credentials, json=body)
        return {"volume": self._extract_volume(data.get("volume", {}))}

    def _delete_volume(self, params: dict, credentials: dict) -> dict:
        volume_id = _seg(params, "volume_id")
        self._do_request("DELETE", f"/volumes/{volume_id}", credentials)
        return {"deleted": True}

    def _delete_volume_by_name(self, params: dict, credentials: dict) -> dict:
        query = {
            "name": _require(params, "name"),
            "region": _require(params, "region"),
        }
        self._do_request("DELETE", "/volumes", credentials, params=query)
        return {"deleted": True}

    def _list_volume_snapshots(self, params: dict, credentials: dict) -> dict:
        volume_id = _seg(params, "volume_id")
        data = self._do_request(
            "GET",
            f"/volumes/{volume_id}/snapshots",
            credentials,
            params=_paging(params),
        )
        return {
            "snapshots": [self._extract_snapshot(s) for s in data.get("snapshots", [])]
        }

    def _create_volume_snapshot(self, params: dict, credentials: dict) -> dict:
        volume_id = _seg(params, "volume_id")
        body = {"name": _require(params, "name"), **_pick(params, ["tags"])}
        data = self._do_request(
            "POST", f"/volumes/{volume_id}/snapshots", credentials, json=body
        )
        return {"snapshot": self._extract_snapshot(data.get("snapshot", {}))}

    def _get_volume_snapshot(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _seg(params, "snapshot_id")
        data = self._do_request("GET", f"/volumes/snapshots/{snapshot_id}", credentials)
        return {"snapshot": self._extract_snapshot(data.get("snapshot", {}))}

    def _delete_volume_snapshot(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _seg(params, "snapshot_id")
        self._do_request("DELETE", f"/volumes/snapshots/{snapshot_id}", credentials)
        return {"deleted": True}

    @staticmethod
    def _volume_action_body(params: dict) -> dict:
        action_type = _require(params, "type")
        body = {"type": action_type, **_pick(params, ["region", "tags"])}
        if action_type in ("attach", "detach"):
            body["droplet_id"] = _require(params, "droplet_id")
        elif action_type == "resize":
            body["size_gigabytes"] = _require(params, "size_gigabytes")
        return body

    def _volume_action(self, params: dict, credentials: dict) -> dict:
        volume_id = _seg(params, "volume_id")
        data = self._do_request(
            "POST",
            f"/volumes/{volume_id}/actions",
            credentials,
            json=self._volume_action_body(params),
        )
        return {"action": self._extract_action(data.get("action", {}))}

    def _volume_action_by_name(self, params: dict, credentials: dict) -> dict:
        body = self._volume_action_body(params)
        if body["type"] == "resize":
            raise ExecutionError(BAD_REQUEST, "resize requires volume_id")
        body["volume_name"] = _require(params, "volume_name")
        body["region"] = _require(params, "region")
        data = self._do_request("POST", "/volumes/actions", credentials, json=body)
        return {"action": self._extract_action(data.get("action", {}))}

    def _list_volume_actions(self, params: dict, credentials: dict) -> dict:
        volume_id = _seg(params, "volume_id")
        data = self._do_request(
            "GET",
            f"/volumes/{volume_id}/actions",
            credentials,
            params=_paging(params),
        )
        return {"actions": [self._extract_action(a) for a in data.get("actions", [])]}

    def _get_volume_action(self, params: dict, credentials: dict) -> dict:
        volume_id = _seg(params, "volume_id")
        action_id = _seg(params, "action_id")
        data = self._do_request(
            "GET", f"/volumes/{volume_id}/actions/{action_id}", credentials
        )
        return {"action": self._extract_action(data.get("action", {}))}

    # --- Load balancer extras ---

    _LB_FIELDS = [
        "name",
        "region",
        "size",
        "size_unit",
        "type",
        "network",
        "network_stack",
        "algorithm",
        "forwarding_rules",
        "health_check",
        "sticky_sessions",
        "redirect_http_to_https",
        "enable_proxy_protocol",
        "enable_backend_keepalive",
        "http_idle_timeout_seconds",
        "disable_lets_encrypt_dns_records",
        "firewall",
        "droplet_ids",
        "tag",
        "vpc_uuid",
        "project_id",
        "domains",
        "glb_settings",
        "target_load_balancer_ids",
        "tls_cipher_policy",
    ]

    def _create_load_balancer(self, params: dict, credentials: dict) -> dict:
        _require(params, "forwarding_rules")
        body = _pick(params, self._LB_FIELDS)
        data = self._do_request("POST", "/load_balancers", credentials, json=body)
        return {"load_balancer": self._extract_lb(data.get("load_balancer", {}))}

    def _update_load_balancer(self, params: dict, credentials: dict) -> dict:
        lb_id = _seg(params, "lb_id")
        _require(params, "forwarding_rules")
        body = _pick(params, self._LB_FIELDS)
        data = self._do_request(
            "PUT", f"/load_balancers/{lb_id}", credentials, json=body
        )
        return {"load_balancer": self._extract_lb(data.get("load_balancer", {}))}

    def _delete_load_balancer(self, params: dict, credentials: dict) -> dict:
        lb_id = _seg(params, "lb_id")
        self._do_request("DELETE", f"/load_balancers/{lb_id}", credentials)
        return {"deleted": True}

    def _purge_load_balancer_cache(self, params: dict, credentials: dict) -> dict:
        lb_id = _seg(params, "lb_id")
        self._do_request("DELETE", f"/load_balancers/{lb_id}/cache", credentials)
        return {"purged": True}

    def _lb_droplets(self, method: str, params: dict, credentials: dict) -> dict:
        lb_id = _seg(params, "lb_id")
        body = {"droplet_ids": _require(params, "droplet_ids")}
        self._do_request(
            method, f"/load_balancers/{lb_id}/droplets", credentials, json=body
        )
        return {"updated": True}

    def _add_lb_droplets(self, params: dict, credentials: dict) -> dict:
        return self._lb_droplets("POST", params, credentials)

    def _remove_lb_droplets(self, params: dict, credentials: dict) -> dict:
        return self._lb_droplets("DELETE", params, credentials)

    def _lb_forwarding_rules(
        self, method: str, params: dict, credentials: dict
    ) -> dict:
        lb_id = _seg(params, "lb_id")
        body = {"forwarding_rules": _require(params, "forwarding_rules")}
        self._do_request(
            method,
            f"/load_balancers/{lb_id}/forwarding_rules",
            credentials,
            json=body,
        )
        return {"updated": True}

    def _add_lb_forwarding_rules(self, params: dict, credentials: dict) -> dict:
        return self._lb_forwarding_rules("POST", params, credentials)

    def _remove_lb_forwarding_rules(self, params: dict, credentials: dict) -> dict:
        return self._lb_forwarding_rules("DELETE", params, credentials)

    # --- Certificates ---

    def _list_certificates(self, params: dict, credentials: dict) -> dict:
        query = _paging(params, _pick(params, ["name"]))
        data = self._do_request("GET", "/certificates", credentials, params=query)
        return {"certificates": data.get("certificates", [])}

    def _create_certificate(self, params: dict, credentials: dict) -> dict:
        cert_type = params.get("type") or "custom"
        body = {"name": _require(params, "name"), "type": cert_type}
        if cert_type == "lets_encrypt":
            body["dns_names"] = _require(params, "dns_names")
        else:
            body["private_key"] = _require(params, "private_key")
            body["leaf_certificate"] = _require(params, "leaf_certificate")
            if params.get("certificate_chain"):
                body["certificate_chain"] = params["certificate_chain"]
        data = self._do_request("POST", "/certificates", credentials, json=body)
        # private_key is write-only input; never echoed, dropped defensively.
        return {"certificate": scrub.drop(data.get("certificate", {}), ["private_key"])}

    def _get_certificate(self, params: dict, credentials: dict) -> dict:
        cert_id = _seg(params, "certificate_id")
        data = self._do_request("GET", f"/certificates/{cert_id}", credentials)
        return {"certificate": data.get("certificate", {})}

    def _delete_certificate(self, params: dict, credentials: dict) -> dict:
        cert_id = _seg(params, "certificate_id")
        self._do_request("DELETE", f"/certificates/{cert_id}", credentials)
        return {"deleted": True}

    # --- Kubernetes extras ---

    _KUBE_UPDATE_FIELDS = [
        "name",
        "tags",
        "maintenance_policy",
        "auto_upgrade",
        "surge_upgrade",
        "ha",
        "control_plane_firewall",
        "cluster_autoscaler_configuration",
    ]

    def _create_kube_cluster(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _require(params, "name"),
            "region": _require(params, "region"),
            "version": _require(params, "version"),
            "node_pools": _require(params, "node_pools"),
            **_pick(
                params,
                self._KUBE_UPDATE_FIELDS[1:]
                + ["vpc_uuid", "cluster_subnet", "service_subnet"],
            ),
        }
        data = self._do_request("POST", "/kubernetes/clusters", credentials, json=body)
        return {
            "kubernetes_cluster": self._extract_kube_cluster(
                data.get("kubernetes_cluster", {})
            )
        }

    def _update_kube_cluster(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        body = {
            "name": _require(params, "name"),
            **_pick(params, self._KUBE_UPDATE_FIELDS[1:]),
        }
        data = self._do_request(
            "PUT", f"/kubernetes/clusters/{cluster_id}", credentials, json=body
        )
        return {
            "kubernetes_cluster": self._extract_kube_cluster(
                data.get("kubernetes_cluster", {})
            )
        }

    def _list_kube_associated_resources(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        data = self._do_request(
            "GET",
            f"/kubernetes/clusters/{cluster_id}/destroy_with_associated_resources",
            credentials,
        )
        return {
            key: data.get(key, [])
            for key in ("load_balancers", "volumes", "volume_snapshots")
        }

    def _destroy_kube_selective(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        body = _pick(params, ["load_balancers", "volumes", "volume_snapshots"])
        self._do_request(
            "DELETE",
            f"/kubernetes/clusters/{cluster_id}/destroy_with_associated_resources/selective",
            credentials,
            json=body,
        )
        return {"deleted": True}

    def _destroy_kube_dangerous(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        self._do_request(
            "DELETE",
            f"/kubernetes/clusters/{cluster_id}/destroy_with_associated_resources/dangerous",
            credentials,
        )
        return {"deleted": True}

    def _list_kube_upgrades(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        data = self._do_request(
            "GET", f"/kubernetes/clusters/{cluster_id}/upgrades", credentials
        )
        return {
            "available_upgrade_versions": data.get("available_upgrade_versions") or []
        }

    def _upgrade_kube_cluster(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        body = {"version": _require(params, "version")}
        self._do_request(
            "POST",
            f"/kubernetes/clusters/{cluster_id}/upgrade",
            credentials,
            json=body,
        )
        return {"accepted": True}

    def _list_node_pools(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        data = self._do_request(
            "GET", f"/kubernetes/clusters/{cluster_id}/node_pools", credentials
        )
        return {"node_pools": data.get("node_pools", [])}

    _NODE_POOL_FIELDS = [
        "name",
        "count",
        "tags",
        "labels",
        "taints",
        "auto_scale",
        "min_nodes",
        "max_nodes",
    ]

    def _create_node_pool(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        body = {
            "size": _require(params, "size"),
            "name": _require(params, "name"),
            "count": _require(params, "count"),
            **_pick(params, self._NODE_POOL_FIELDS[2:]),
        }
        data = self._do_request(
            "POST",
            f"/kubernetes/clusters/{cluster_id}/node_pools",
            credentials,
            json=body,
        )
        return {"node_pool": data.get("node_pool", {})}

    def _get_node_pool(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        pool_id = _seg(params, "node_pool_id")
        data = self._do_request(
            "GET",
            f"/kubernetes/clusters/{cluster_id}/node_pools/{pool_id}",
            credentials,
        )
        return {"node_pool": data.get("node_pool", {})}

    def _update_node_pool(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        pool_id = _seg(params, "node_pool_id")
        body = {
            "name": _require(params, "name"),
            "count": _require(params, "count"),
            **_pick(params, self._NODE_POOL_FIELDS[2:]),
        }
        data = self._do_request(
            "PUT",
            f"/kubernetes/clusters/{cluster_id}/node_pools/{pool_id}",
            credentials,
            json=body,
        )
        return {"node_pool": data.get("node_pool", {})}

    def _delete_node_pool(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        pool_id = _seg(params, "node_pool_id")
        self._do_request(
            "DELETE",
            f"/kubernetes/clusters/{cluster_id}/node_pools/{pool_id}",
            credentials,
        )
        return {"deleted": True}

    def _delete_kube_node(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        pool_id = _seg(params, "node_pool_id")
        node_id = _seg(params, "node_id")
        query = {}
        if params.get("skip_drain"):
            query["skip_drain"] = 1
        if params.get("replace"):
            query["replace"] = 1
        self._do_request(
            "DELETE",
            f"/kubernetes/clusters/{cluster_id}/node_pools/{pool_id}/nodes/{node_id}",
            credentials,
            params=query,
        )
        return {"accepted": True}

    def _get_kube_user(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        data = self._do_request(
            "GET", f"/kubernetes/clusters/{cluster_id}/user", credentials
        )
        return {"kubernetes_cluster_user": data.get("kubernetes_cluster_user", {})}

    def _get_kube_options(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/kubernetes/options", credentials)
        return {"options": data.get("options", {})}

    def _run_clusterlint(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        body = _pick(
            params,
            ["include_groups", "include_checks", "exclude_groups", "exclude_checks"],
        )
        data = self._do_request(
            "POST",
            f"/kubernetes/clusters/{cluster_id}/clusterlint",
            credentials,
            json=body,
        )
        return {"run_id": data.get("run_id")}

    def _get_clusterlint(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        query = _pick(params, ["run_id"])
        data = self._do_request(
            "GET",
            f"/kubernetes/clusters/{cluster_id}/clusterlint",
            credentials,
            params=query,
        )
        return {
            "run_id": data.get("run_id"),
            "requested_at": data.get("requested_at"),
            "completed_at": data.get("completed_at"),
            "diagnostics": data.get("diagnostics", []),
        }

    def _kube_registry(self, method: str, params: dict, credentials: dict) -> dict:
        body = {"cluster_uuids": _require(params, "cluster_uuids")}
        if params.get("registries"):
            body["registries"] = params["registries"]
            path = "/kubernetes/registries"
        else:
            path = "/kubernetes/registry"
        self._do_request(method, path, credentials, json=body)
        return {"updated": True}

    def _add_kube_registry(self, params: dict, credentials: dict) -> dict:
        return self._kube_registry("POST", params, credentials)

    def _remove_kube_registry(self, params: dict, credentials: dict) -> dict:
        return self._kube_registry("DELETE", params, credentials)

    def _list_kube_status_messages(self, params: dict, credentials: dict) -> dict:
        cluster_id = _seg(params, "cluster_id")
        query = _pick(params, ["since"])
        data = self._do_request(
            "GET",
            f"/kubernetes/clusters/{cluster_id}/status_messages",
            credentials,
            params=query,
        )
        return {"messages": data.get("messages", [])}

    # --- Project extras ---

    def _create_project(self, params: dict, credentials: dict) -> dict:
        body = {
            "name": _require(params, "name"),
            "purpose": _require(params, "purpose"),
            **_pick(params, ["description", "environment"]),
        }
        data = self._do_request("POST", "/projects", credentials, json=body)
        return {"project": self._extract_project(data.get("project", {}))}

    def _get_project(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(params, "project_id")
        data = self._do_request("GET", f"/projects/{project_id}", credentials)
        return {"project": self._extract_project(data.get("project", {}))}

    def _get_default_project(self, params: dict, credentials: dict) -> dict:
        data = self._do_request("GET", "/projects/default", credentials)
        return {"project": self._extract_project(data.get("project", {}))}

    def _patch_project(self, path: str, params: dict, credentials: dict) -> dict:
        body = _pick(
            params, ["name", "description", "purpose", "environment", "is_default"]
        )
        if not body:
            raise ExecutionError(
                BAD_REQUEST, "at least one field to update is required"
            )
        data = self._do_request("PATCH", path, credentials, json=body)
        return {"project": self._extract_project(data.get("project", {}))}

    def _update_project(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(params, "project_id")
        return self._patch_project(f"/projects/{project_id}", params, credentials)

    def _update_default_project(self, params: dict, credentials: dict) -> dict:
        return self._patch_project("/projects/default", params, credentials)

    def _delete_project(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(params, "project_id")
        self._do_request("DELETE", f"/projects/{project_id}", credentials)
        return {"deleted": True}

    def _list_project_resources(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(params, "project_id")
        data = self._do_request(
            "GET",
            f"/projects/{project_id}/resources",
            credentials,
            params=_paging(params),
        )
        return {"resources": data.get("resources", [])}

    def _list_default_project_resources(self, params: dict, credentials: dict) -> dict:
        data = self._do_request(
            "GET", "/projects/default/resources", credentials, params=_paging(params)
        )
        return {"resources": data.get("resources", [])}

    def _assign_project_resources(self, params: dict, credentials: dict) -> dict:
        project_id = _seg(params, "project_id")
        body = {"resources": _require(params, "resources")}
        data = self._do_request(
            "POST", f"/projects/{project_id}/resources", credentials, json=body
        )
        return {"resources": data.get("resources", [])}

    def _assign_default_project_resources(
        self, params: dict, credentials: dict
    ) -> dict:
        body = {"resources": _require(params, "resources")}
        data = self._do_request(
            "POST", "/projects/default/resources", credentials, json=body
        )
        return {"resources": data.get("resources", [])}

    # --- Billing ---

    def _get_invoice_csv(self, params: dict, credentials: dict) -> dict:
        invoice_uuid = _seg(params, "invoice_uuid")
        resp = self.http.request(
            "GET",
            f"/customers/my/invoices/{invoice_uuid}/csv",
            headers={
                "Authorization": f"Bearer {credentials['access_token']}",
                "Accept": "text/csv",
            },
        )
        return {"csv": resp.text if resp.content else ""}

    def _validate_harness_policy(self, params: dict, credentials: dict) -> dict:
        manifest = str(_require(params, "manifest_yaml"))
        return self._do_request(
            "POST",
            "/agents/sessions/policy/validate",
            credentials,
            data=manifest.encode(),
            headers={"Content-Type": "application/x-yaml"},
        )

    # --- Helpers ---

    @staticmethod
    def _extract_action(a):
        if not a:
            return {}
        region = a.get("region")
        return {
            "id": a.get("id"),
            "status": a.get("status"),
            "type": a.get("type"),
            "started_at": a.get("started_at"),
            "completed_at": a.get("completed_at"),
            "resource_id": a.get("resource_id"),
            "resource_type": a.get("resource_type"),
            "region_slug": a.get("region_slug")
            or (region.get("slug") if isinstance(region, dict) else region),
        }

    @staticmethod
    def _extract_ssh_key(k):
        if not k:
            return {}
        return {
            "id": k.get("id"),
            "name": k.get("name"),
            "fingerprint": k.get("fingerprint"),
            "public_key": k.get("public_key"),
        }

    @staticmethod
    def _extract_project(p):
        if not p:
            return {}
        return {
            "id": p.get("id"),
            "name": p.get("name"),
            "description": p.get("description"),
            "purpose": p.get("purpose"),
            "environment": p.get("environment"),
            "is_default": p.get("is_default"),
            "created_at": p.get("created_at"),
            "updated_at": p.get("updated_at"),
        }

    @staticmethod
    def _extract_snapshot(s):
        if not s:
            return {}
        return {
            "id": s.get("id"),
            "name": s.get("name"),
            "regions": s.get("regions", []),
            "created_at": s.get("created_at"),
            "resource_id": s.get("resource_id"),
            "resource_type": s.get("resource_type"),
            "min_disk_size": s.get("min_disk_size"),
            "size_gigabytes": s.get("size_gigabytes"),
        }

    @staticmethod
    def _extract_kube_cluster(c):
        if not c:
            return {}
        return {
            "id": c.get("id"),
            "name": c.get("name"),
            "region": c.get("region"),
            "version": c.get("version"),
            "endpoint": c.get("endpoint"),
            "status": (c.get("status", {}) or {}).get("state")
            if isinstance(c.get("status"), dict)
            else c.get("status"),
            "node_pools": [
                {
                    "id": np.get("id"),
                    "name": np.get("name"),
                    "size": np.get("size"),
                    "count": np.get("count"),
                }
                for np in c.get("node_pools", [])
            ],
            "created_at": c.get("created_at"),
            "updated_at": c.get("updated_at"),
        }

    @staticmethod
    def _extract_lb(lb):
        if not lb:
            return {}
        return {
            "id": lb.get("id"),
            "name": lb.get("name"),
            "ip": lb.get("ip"),
            "status": lb.get("status"),
            "algorithm": lb.get("algorithm"),
            "region": lb.get("region", {}).get("slug")
            if isinstance(lb.get("region"), dict)
            else lb.get("region"),
            "tag": lb.get("tag"),
            "droplet_ids": lb.get("droplet_ids", []),
            "created_at": lb.get("created_at"),
        }

    @staticmethod
    def _extract_droplet(d):
        if not d:
            return {}
        networks = d.get("networks", {})
        v4_addrs = networks.get("v4", [])
        public_ip = None
        private_ip = None
        for net in v4_addrs:
            if net.get("type") == "public":
                public_ip = net.get("ip_address")
            elif net.get("type") == "private":
                private_ip = net.get("ip_address")
        return {
            "id": d.get("id"),
            "name": d.get("name"),
            "status": d.get("status"),
            "memory": d.get("memory"),
            "vcpus": d.get("vcpus"),
            "disk": d.get("disk"),
            "region": d.get("region", {}).get("slug")
            if isinstance(d.get("region"), dict)
            else d.get("region"),
            "image": d.get("image", {}).get("slug")
            if isinstance(d.get("image"), dict)
            else d.get("image"),
            "size_slug": d.get("size_slug"),
            "public_ip": public_ip,
            "private_ip": private_ip,
            "tags": d.get("tags", []),
            "created_at": d.get("created_at"),
            "vpc_uuid": d.get("vpc_uuid"),
        }

    @staticmethod
    def _extract_record(r):
        if not r:
            return {}
        return {
            "id": r.get("id"),
            "type": r.get("type"),
            "name": r.get("name"),
            "data": r.get("data"),
            "ttl": r.get("ttl"),
            "priority": r.get("priority"),
            "port": r.get("port"),
            "weight": r.get("weight"),
        }

    @staticmethod
    def _extract_database(db):
        if not db:
            return {}
        return {
            "id": db.get("id"),
            "name": db.get("name"),
            "engine": db.get("engine"),
            "version": db.get("version"),
            "status": db.get("status"),
            "size": db.get("size"),
            "region": db.get("region"),
            "num_nodes": db.get("num_nodes"),
            "created_at": db.get("created_at"),
            "db_names": db.get("db_names", []),
        }

    @staticmethod
    def _extract_app(a):
        if not a:
            return {}
        return {
            "id": a.get("id"),
            "default_ingress": a.get("default_ingress"),
            "live_url": a.get("live_url"),
            "created_at": a.get("created_at"),
            "updated_at": a.get("updated_at"),
            "active_deployment_id": (a.get("active_deployment", {}) or {}).get("id"),
            "spec_name": (a.get("spec", {}) or {}).get("name"),
            "region": (a.get("region", {}) or {}).get("slug")
            if isinstance(a.get("region"), dict)
            else a.get("region"),
        }

    @staticmethod
    def _extract_volume(v):
        if not v:
            return {}
        return {
            "id": v.get("id"),
            "name": v.get("name"),
            "size_gigabytes": v.get("size_gigabytes"),
            "region": v.get("region", {}).get("slug")
            if isinstance(v.get("region"), dict)
            else v.get("region"),
            "droplet_ids": v.get("droplet_ids", []),
            "filesystem_type": v.get("filesystem_type"),
            "filesystem_label": v.get("filesystem_label"),
            "created_at": v.get("created_at"),
            "description": v.get("description"),
        }


_ROUTES = {
    "digitalocean.databases.get_options": _Route("GET", "/databases/options"),
    "digitalocean.databases.create": _Route(
        "POST",
        "/databases",
        body=(
            "name",
            "engine",
            "version",
            "num_nodes",
            "size",
            "region",
            "private_network_uuid",
            "tags",
            "project_id",
            "rules",
            "storage_size_mib",
            "autoscale",
            "do_settings",
            "backup_restore",
        ),
        required=("name", "engine", "num_nodes", "size", "region"),
        key="database",
        drop=_DB_SECRETS,
    ),
    "digitalocean.databases.delete": _Route("DELETE", "/databases/{database_id}"),
    "digitalocean.databases.get_config": _Route(
        "GET", "/databases/{database_id}/config", key="config"
    ),
    "digitalocean.databases.update_config": _Route(
        "PATCH",
        "/databases/{database_id}/config",
        body=("config",),
        required=("config",),
    ),
    "digitalocean.databases.get_ca": _Route(
        "GET", "/databases/{database_id}/ca", key="ca"
    ),
    "digitalocean.databases.get_online_migration": _Route(
        "GET", "/databases/{database_id}/online-migration"
    ),
    "digitalocean.databases.start_online_migration": _Route(
        "PUT",
        "/databases/{database_id}/online-migration",
        body=("source", "disable_ssl", "ignore_dbs"),
        required=("source",),
    ),
    "digitalocean.databases.stop_online_migration": _Route(
        "DELETE", "/databases/{database_id}/online-migration/{migration_id}"
    ),
    "digitalocean.databases.migrate": _Route(
        "PUT",
        "/databases/{database_id}/migrate",
        body=("region",),
        required=("region",),
    ),
    "digitalocean.databases.resize": _Route(
        "PUT",
        "/databases/{database_id}/resize",
        body=("size", "num_nodes", "storage_size_mib"),
        required=("size", "num_nodes"),
    ),
    "digitalocean.databases.update_firewall_rules": _Route(
        "PUT", "/databases/{database_id}/firewall", body=("rules",), required=("rules",)
    ),
    "digitalocean.databases.get_do_settings": _Route(
        "GET", "/databases/{database_id}/do_settings", key="do_settings"
    ),
    "digitalocean.databases.update_do_settings": _Route(
        "PUT",
        "/databases/{database_id}/do_settings",
        body=("do_settings",),
        required=("do_settings",),
    ),
    "digitalocean.databases.update_maintenance_window": _Route(
        "PUT",
        "/databases/{database_id}/maintenance",
        body=("day", "hour"),
        required=("day", "hour"),
    ),
    "digitalocean.databases.install_update": _Route(
        "PUT", "/databases/{database_id}/install_update"
    ),
    "digitalocean.databases.list_replicas": _Route(
        "GET", "/databases/{database_id}/replicas", key="replicas", drop=_DB_SECRETS
    ),
    "digitalocean.databases.create_replica": _Route(
        "POST",
        "/databases/{database_id}/replicas",
        body=(
            "name",
            "size",
            "region",
            "tags",
            "private_network_uuid",
            "storage_size_mib",
            "do_settings",
        ),
        required=("name", "size"),
        key="replica",
        drop=_DB_SECRETS,
    ),
    "digitalocean.databases.list_events": _Route(
        "GET", "/databases/{database_id}/events", key="events"
    ),
    "digitalocean.databases.get_replica": _Route(
        "GET",
        "/databases/{database_id}/replicas/{replica_name}",
        key="replica",
        drop=_DB_SECRETS,
    ),
    "digitalocean.databases.delete_replica": _Route(
        "DELETE", "/databases/{database_id}/replicas/{replica_name}"
    ),
    "digitalocean.databases.promote_replica": _Route(
        "PUT", "/databases/{database_id}/replicas/{replica_name}/promote"
    ),
    "digitalocean.databases.list_users": _Route(
        "GET", "/databases/{database_id}/users", key="users", drop=_DB_SECRETS
    ),
    "digitalocean.databases.create_user": _Route(
        "POST",
        "/databases/{database_id}/users",
        body=("name", "mysql_settings", "settings", "readonly"),
        required=("name",),
        key="user",
        drop=_DB_SECRETS,
    ),
    "digitalocean.databases.get_user": _Route(
        "GET", "/databases/{database_id}/users/{username}", key="user", drop=_DB_SECRETS
    ),
    "digitalocean.databases.delete_user": _Route(
        "DELETE", "/databases/{database_id}/users/{username}"
    ),
    "digitalocean.databases.update_user": _Route(
        "PUT",
        "/databases/{database_id}/users/{username}",
        body=("settings",),
        required=("settings",),
        key="user",
        drop=_DB_SECRETS,
    ),
    "digitalocean.databases.reset_user_auth": _Route(
        "POST",
        "/databases/{database_id}/users/{username}/reset_auth",
        body=("mysql_settings",),
        key="user",
        drop=_DB_SECRETS,
    ),
    "digitalocean.databases.list_dbs": _Route(
        "GET", "/databases/{database_id}/dbs", key="dbs"
    ),
    "digitalocean.databases.create_db": _Route(
        "POST",
        "/databases/{database_id}/dbs",
        body=("name",),
        required=("name",),
        key="db",
    ),
    "digitalocean.databases.get_db": _Route(
        "GET", "/databases/{database_id}/dbs/{database_name}", key="db"
    ),
    "digitalocean.databases.delete_db": _Route(
        "DELETE", "/databases/{database_id}/dbs/{database_name}"
    ),
    "digitalocean.databases.list_pools": _Route(
        "GET", "/databases/{database_id}/pools", key="pools", drop=_DB_SECRETS
    ),
    "digitalocean.databases.create_pool": _Route(
        "POST",
        "/databases/{database_id}/pools",
        body=("name", "mode", "size", "db", "user"),
        required=("name", "mode", "size", "db"),
        key="pool",
        drop=_DB_SECRETS,
    ),
    "digitalocean.databases.get_pool": _Route(
        "GET",
        "/databases/{database_id}/pools/{pool_name}",
        key="pool",
        drop=_DB_SECRETS,
    ),
    "digitalocean.databases.update_pool": _Route(
        "PUT",
        "/databases/{database_id}/pools/{pool_name}",
        body=("mode", "size", "db", "user"),
        required=("mode", "size", "db"),
    ),
    "digitalocean.databases.delete_pool": _Route(
        "DELETE", "/databases/{database_id}/pools/{pool_name}"
    ),
    "digitalocean.databases.get_eviction_policy": _Route(
        "GET", "/databases/{database_id}/eviction_policy", key="eviction_policy"
    ),
    "digitalocean.databases.update_eviction_policy": _Route(
        "PUT",
        "/databases/{database_id}/eviction_policy",
        body=("eviction_policy",),
        required=("eviction_policy",),
    ),
    "digitalocean.databases.get_sql_mode": _Route(
        "GET", "/databases/{database_id}/sql_mode", key="sql_mode"
    ),
    "digitalocean.databases.update_sql_mode": _Route(
        "PUT",
        "/databases/{database_id}/sql_mode",
        body=("sql_mode",),
        required=("sql_mode",),
    ),
    "digitalocean.databases.upgrade_major_version": _Route(
        "PUT",
        "/databases/{database_id}/upgrade",
        body=("version",),
        required=("version",),
    ),
    "digitalocean.databases.get_autoscale": _Route(
        "GET", "/databases/{database_id}/autoscale", key="autoscale"
    ),
    "digitalocean.databases.update_autoscale": _Route(
        "PUT",
        "/databases/{database_id}/autoscale",
        body=("storage",),
        required=("storage",),
    ),
    "digitalocean.databases.list_kafka_topics": _Route(
        "GET", "/databases/{database_id}/topics", key="topics"
    ),
    "digitalocean.databases.create_kafka_topic": _Route(
        "POST",
        "/databases/{database_id}/topics",
        body=("name", "replication_factor", "partition_count", "config"),
        required=("name",),
        key="topic",
    ),
    "digitalocean.databases.get_kafka_topic": _Route(
        "GET", "/databases/{database_id}/topics/{topic_name}", key="topic"
    ),
    "digitalocean.databases.update_kafka_topic": _Route(
        "PUT",
        "/databases/{database_id}/topics/{topic_name}",
        body=("replication_factor", "partition_count", "config"),
        key="topic",
    ),
    "digitalocean.databases.delete_kafka_topic": _Route(
        "DELETE", "/databases/{database_id}/topics/{topic_name}"
    ),
    "digitalocean.databases.list_logsinks": _Route(
        "GET", "/databases/{database_id}/logsink", key="sinks", drop=_LOGSINK_SECRETS
    ),
    "digitalocean.databases.create_logsink": _Route(
        "POST",
        "/databases/{database_id}/logsink",
        body=("sink_name", "sink_type", "config"),
        required=("sink_name", "sink_type", "config"),
        key="sink",
        drop=_LOGSINK_SECRETS,
    ),
    "digitalocean.databases.get_logsink": _Route(
        "GET", "/databases/{database_id}/logsink/{logsink_id}", drop=_LOGSINK_SECRETS
    ),
    "digitalocean.databases.update_logsink": _Route(
        "PUT",
        "/databases/{database_id}/logsink/{logsink_id}",
        body=("config",),
        required=("config",),
    ),
    "digitalocean.databases.delete_logsink": _Route(
        "DELETE", "/databases/{database_id}/logsink/{logsink_id}"
    ),
    "digitalocean.databases.list_kafka_schemas": _Route(
        "GET", "/databases/{database_id}/schema-registry", key="subjects"
    ),
    "digitalocean.databases.create_kafka_schema": _Route(
        "POST",
        "/databases/{database_id}/schema-registry",
        body=("subject_name", "schema_type", "schema"),
        required=("subject_name", "schema_type", "schema"),
    ),
    "digitalocean.databases.get_kafka_schema": _Route(
        "GET", "/databases/{database_id}/schema-registry/{subject_name}"
    ),
    "digitalocean.databases.delete_kafka_schema": _Route(
        "DELETE", "/databases/{database_id}/schema-registry/{subject_name}"
    ),
    "digitalocean.databases.get_kafka_schema_version": _Route(
        "GET",
        "/databases/{database_id}/schema-registry/{subject_name}/versions/{version}",
    ),
    "digitalocean.databases.get_schema_registry_config": _Route(
        "GET", "/databases/{database_id}/schema-registry/config"
    ),
    "digitalocean.databases.update_schema_registry_config": _Route(
        "PUT",
        "/databases/{database_id}/schema-registry/config",
        body=("compatibility_level",),
        required=("compatibility_level",),
    ),
    "digitalocean.databases.get_kafka_schema_subject_config": _Route(
        "GET", "/databases/{database_id}/schema-registry/config/{subject_name}"
    ),
    "digitalocean.databases.update_kafka_schema_subject_config": _Route(
        "PUT",
        "/databases/{database_id}/schema-registry/config/{subject_name}",
        body=("compatibility_level",),
        required=("compatibility_level",),
    ),
    "digitalocean.databases.update_metrics_credentials": _Route(
        "PUT",
        "/databases/metrics/credentials",
        body=("credentials",),
        required=("credentials",),
    ),
    "digitalocean.databases.list_opensearch_indexes": _Route(
        "GET", "/databases/{database_id}/indexes", key="indexes"
    ),
    "digitalocean.databases.delete_opensearch_index": _Route(
        "DELETE", "/databases/{database_id}/indexes/{index_name}"
    ),
    "digitalocean.apps.create": _Route(
        "POST",
        "/apps",
        body=("spec", "project_id"),
        required=("spec",),
        key="app",
        drop=_APP_SECRETS,
    ),
    "digitalocean.apps.update": _Route(
        "PUT",
        "/apps/{app_id}",
        body=("spec", "update_all_source_versions"),
        required=("spec",),
        key="app",
        drop=_APP_SECRETS,
    ),
    "digitalocean.apps.delete": _Route("DELETE", "/apps/{app_id}", key="id"),
    "digitalocean.apps.restart": _Route(
        "POST",
        "/apps/{app_id}/restart",
        body=("components",),
        key="deployment",
        drop=_APP_SECRETS,
    ),
    "digitalocean.apps.list_instances": _Route(
        "GET", "/apps/{app_id}/instances", key="instances"
    ),
    "digitalocean.apps.cancel_deployment": _Route(
        "POST",
        "/apps/{app_id}/deployments/{deployment_id}/cancel",
        key="deployment",
        drop=_APP_SECRETS,
    ),
    "digitalocean.apps.list_job_invocations": _Route(
        "GET",
        "/apps/{app_id}/job-invocations",
        query=("job_names", "deployment_id"),
        key="job_invocations",
        paged=True,
    ),
    "digitalocean.apps.get_job_invocation": _Route(
        "GET", "/apps/{app_id}/job-invocations/{job_invocation_id}", query=("job_name",)
    ),
    "digitalocean.apps.cancel_job_invocation": _Route(
        "POST",
        "/apps/{app_id}/job-invocations/{job_invocation_id}/cancel",
        query=("job_name",),
    ),
    "digitalocean.apps.list_events": _Route(
        "GET",
        "/apps/{app_id}/events",
        query=("event_types",),
        key="events",
        drop=_APP_SECRETS,
        paged=True,
    ),
    "digitalocean.apps.get_event": _Route(
        "GET", "/apps/{app_id}/events/{event_id}", key="event", drop=_APP_SECRETS
    ),
    "digitalocean.apps.cancel_event": _Route(
        "POST",
        "/apps/{app_id}/events/{event_id}/cancel",
        key="event",
        drop=_APP_SECRETS,
    ),
    "digitalocean.apps.list_instance_sizes": _Route(
        "GET", "/apps/tiers/instance_sizes"
    ),
    "digitalocean.apps.get_instance_size": _Route(
        "GET", "/apps/tiers/instance_sizes/{slug}", key="instance_size"
    ),
    "digitalocean.apps.list_regions": _Route("GET", "/apps/regions", key="regions"),
    "digitalocean.apps.propose": _Route(
        "POST",
        "/apps/propose",
        body=("spec", "app_id"),
        required=("spec",),
        drop=_APP_SECRETS,
    ),
    "digitalocean.apps.list_alerts": _Route(
        "GET", "/apps/{app_id}/alerts", key="alerts", drop=_ALERT_SECRETS
    ),
    "digitalocean.apps.update_alert_destinations": _Route(
        "POST",
        "/apps/{app_id}/alerts/{alert_id}/destinations",
        body=("emails", "slack_webhooks"),
        key="alert",
        drop=_ALERT_SECRETS,
    ),
    "digitalocean.apps.rollback": _Route(
        "POST",
        "/apps/{app_id}/rollback",
        body=("deployment_id", "skip_pin"),
        required=("deployment_id",),
        key="deployment",
        drop=_APP_SECRETS,
    ),
    "digitalocean.apps.validate_rollback": _Route(
        "POST",
        "/apps/{app_id}/rollback/validate",
        body=("deployment_id", "skip_pin"),
        required=("deployment_id",),
    ),
    "digitalocean.apps.commit_rollback": _Route(
        "POST", "/apps/{app_id}/rollback/commit"
    ),
    "digitalocean.apps.revert_rollback": _Route(
        "POST", "/apps/{app_id}/rollback/revert", key="deployment", drop=_APP_SECRETS
    ),
    "digitalocean.apps.get_bandwidth_metrics": _Route(
        "GET", "/apps/{app_id}/metrics/bandwidth_daily", query=("date",)
    ),
    "digitalocean.apps.list_bandwidth_metrics": _Route(
        "POST",
        "/apps/metrics/bandwidth_daily",
        body=("app_ids", "date"),
        required=("app_ids",),
    ),
    "digitalocean.apps.get_health": _Route(
        "GET", "/apps/{app_id}/health", key="app_health"
    ),
    "digitalocean.registries.list": _Route("GET", "/registries", key="registries"),
    "digitalocean.registries.create": _Route(
        "POST",
        "/registries",
        body=("name", "subscription_tier_slug", "region"),
        required=("name",),
        key="registry",
    ),
    "digitalocean.registries.get": _Route(
        "GET", "/registries/{registry_name}", key="registry"
    ),
    "digitalocean.registries.delete": _Route("DELETE", "/registries/{registry_name}"),
    "digitalocean.registries.get_subscription": _Route(
        "GET", "/registries/subscription", key="subscription"
    ),
    "digitalocean.registries.update_subscription": _Route(
        "POST",
        "/registries/subscription",
        body=("tier_slug",),
        required=("tier_slug",),
        key="subscription",
    ),
    "digitalocean.registries.get_options": _Route(
        "GET", "/registries/options", key="options"
    ),
    "digitalocean.registries.get_garbage_collection": _Route(
        "GET",
        "/registries/{registry_name}/garbage-collection",
        key="garbage_collection",
    ),
    "digitalocean.registries.run_garbage_collection": _Route(
        "POST",
        "/registries/{registry_name}/garbage-collection",
        key="garbage_collection",
    ),
    "digitalocean.registries.list_garbage_collections": _Route(
        "GET",
        "/registries/{registry_name}/garbage-collections",
        key="garbage_collections",
        paged=True,
    ),
    "digitalocean.registries.update_garbage_collection": _Route(
        "PUT",
        "/registries/{registry_name}/garbage-collection/{garbage_collection_uuid}",
        body=("cancel",),
        required=("cancel",),
        key="garbage_collection",
    ),
    "digitalocean.registries.list_repositories": _Route(
        "GET",
        "/registries/{registry_name}/repositoriesV2",
        query=("page_token",),
        key="repositories",
        paged=True,
    ),
    "digitalocean.registries.delete_repository": _Route(
        "DELETE",
        "/registries/{registry_name}/repositories/{repository_name}",
        slash=("repository_name",),
    ),
    "digitalocean.registries.list_repository_tags": _Route(
        "GET",
        "/registries/{registry_name}/repositories/{repository_name}/tags",
        key="tags",
        paged=True,
        slash=("repository_name",),
    ),
    "digitalocean.registries.delete_repository_tag": _Route(
        "DELETE",
        "/registries/{registry_name}/repositories/{repository_name}/tags/{repository_tag}",
        slash=("repository_name",),
    ),
    "digitalocean.registries.list_repository_manifests": _Route(
        "GET",
        "/registries/{registry_name}/repositories/{repository_name}/digests",
        key="manifests",
        paged=True,
        slash=("repository_name",),
    ),
    "digitalocean.registries.delete_repository_manifest": _Route(
        "DELETE",
        "/registries/{registry_name}/repositories/{repository_name}/digests/{manifest_digest}",
        slash=("repository_name",),
    ),
    "digitalocean.registries.validate_name": _Route(
        "POST", "/registries/validate-name", body=("name",), required=("name",)
    ),
    "digitalocean.cdn.list_endpoints": _Route(
        "GET", "/cdn/endpoints", key="endpoints", paged=True
    ),
    "digitalocean.cdn.create_endpoint": _Route(
        "POST",
        "/cdn/endpoints",
        body=("origin", "ttl", "certificate_id", "custom_domain"),
        required=("origin",),
        key="endpoint",
    ),
    "digitalocean.cdn.get_endpoint": _Route(
        "GET", "/cdn/endpoints/{cdn_id}", key="endpoint"
    ),
    "digitalocean.cdn.update_endpoint": _Route(
        "PUT",
        "/cdn/endpoints/{cdn_id}",
        body=("ttl", "certificate_id", "custom_domain"),
        key="endpoint",
    ),
    "digitalocean.cdn.delete_endpoint": _Route("DELETE", "/cdn/endpoints/{cdn_id}"),
    "digitalocean.cdn.purge_cache": _Route(
        "DELETE", "/cdn/endpoints/{cdn_id}/cache", body=("files",), required=("files",)
    ),
    "digitalocean.uptime.list_checks": _Route(
        "GET", "/uptime/checks", key="checks", paged=True
    ),
    "digitalocean.uptime.create_check": _Route(
        "POST",
        "/uptime/checks",
        body=("name", "type", "target", "regions", "enabled"),
        required=("name", "type", "target", "regions", "enabled"),
        key="check",
    ),
    "digitalocean.uptime.get_check": _Route(
        "GET", "/uptime/checks/{check_id}", key="check"
    ),
    "digitalocean.uptime.update_check": _Route(
        "PUT",
        "/uptime/checks/{check_id}",
        body=("name", "type", "target", "regions", "enabled"),
        key="check",
    ),
    "digitalocean.uptime.delete_check": _Route("DELETE", "/uptime/checks/{check_id}"),
    "digitalocean.uptime.get_check_state": _Route(
        "GET", "/uptime/checks/{check_id}/state", key="state"
    ),
    "digitalocean.uptime.list_alerts": _Route(
        "GET",
        "/uptime/checks/{check_id}/alerts",
        key="alerts",
        drop=_ALERT_SECRETS,
        paged=True,
    ),
    "digitalocean.uptime.create_alert": _Route(
        "POST",
        "/uptime/checks/{check_id}/alerts",
        body=("name", "type", "threshold", "comparison", "notifications", "period"),
        required=("name", "type", "notifications", "period"),
        key="alert",
        drop=_ALERT_SECRETS,
    ),
    "digitalocean.uptime.get_alert": _Route(
        "GET",
        "/uptime/checks/{check_id}/alerts/{alert_id}",
        key="alert",
        drop=_ALERT_SECRETS,
    ),
    "digitalocean.uptime.update_alert": _Route(
        "PUT",
        "/uptime/checks/{check_id}/alerts/{alert_id}",
        body=("name", "type", "threshold", "comparison", "notifications", "period"),
        required=("name", "type", "notifications", "period"),
        key="alert",
        drop=_ALERT_SECRETS,
    ),
    "digitalocean.uptime.delete_alert": _Route(
        "DELETE", "/uptime/checks/{check_id}/alerts/{alert_id}"
    ),
    "digitalocean.spaces_keys.list": _Route(
        "GET",
        "/spaces/keys",
        query=("name", "bucket", "permission", "sort", "sort_direction"),
        key="keys",
        paged=True,
    ),
    "digitalocean.spaces_keys.create": _Route(
        "POST",
        "/spaces/keys",
        body=("name", "grants"),
        required=("name", "grants"),
        key="key",
        drop=_SPACES_SECRETS,
    ),
    "digitalocean.spaces_keys.get": _Route(
        "GET", "/spaces/keys/{access_key}", key="key", drop=_SPACES_SECRETS
    ),
    "digitalocean.spaces_keys.update": _Route(
        "PATCH",
        "/spaces/keys/{access_key}",
        body=("name", "grants"),
        key="key",
        drop=_SPACES_SECRETS,
    ),
    "digitalocean.spaces_keys.delete": _Route("DELETE", "/spaces/keys/{access_key}"),
    "digitalocean.billing.get_balance": _Route("GET", "/customers/my/balance"),
    "digitalocean.billing.get_prepayment_config": _Route(
        "GET", "/customers/my/prepayment_config"
    ),
    "digitalocean.billing.get_prepayment_status": _Route(
        "GET", "/customers/my/prepayment_status", key="status"
    ),
    "digitalocean.billing.list_history": _Route(
        "GET", "/customers/my/billing_history", key="billing_history", paged=True
    ),
    "digitalocean.billing.list_invoices": _Route(
        "GET", "/customers/my/invoices", paged=True
    ),
    "digitalocean.billing.get_invoice": _Route(
        "GET", "/customers/my/invoices/{invoice_uuid}", key="invoice_items", paged=True
    ),
    "digitalocean.billing.get_invoice_summary": _Route(
        "GET", "/customers/my/invoices/{invoice_uuid}/summary"
    ),
    "digitalocean.billing.list_insights": _Route(
        "GET", "/billing/{account_urn}/insights/{start_date}/{end_date}", paged=True
    ),
    "digitalocean.functions.list_namespaces": _Route(
        "GET", "/functions/namespaces", key="namespaces", drop=_FUNCTIONS_SECRETS
    ),
    "digitalocean.functions.create_namespace": _Route(
        "POST",
        "/functions/namespaces",
        body=("region", "label"),
        required=("region", "label"),
        key="namespace",
        drop=_FUNCTIONS_SECRETS,
    ),
    "digitalocean.functions.get_namespace": _Route(
        "GET",
        "/functions/namespaces/{namespace_id}",
        key="namespace",
        drop=_FUNCTIONS_SECRETS,
    ),
    "digitalocean.functions.delete_namespace": _Route(
        "DELETE", "/functions/namespaces/{namespace_id}"
    ),
    "digitalocean.functions.list_triggers": _Route(
        "GET", "/functions/namespaces/{namespace_id}/triggers", key="triggers"
    ),
    "digitalocean.functions.create_trigger": _Route(
        "POST",
        "/functions/namespaces/{namespace_id}/triggers",
        body=("name", "function", "type", "is_enabled", "scheduled_details"),
        required=("name", "function", "type", "is_enabled", "scheduled_details"),
        key="trigger",
    ),
    "digitalocean.functions.get_trigger": _Route(
        "GET",
        "/functions/namespaces/{namespace_id}/triggers/{trigger_name}",
        key="trigger",
    ),
    "digitalocean.functions.update_trigger": _Route(
        "PUT",
        "/functions/namespaces/{namespace_id}/triggers/{trigger_name}",
        body=("is_enabled", "scheduled_details"),
        key="trigger",
    ),
    "digitalocean.functions.delete_trigger": _Route(
        "DELETE", "/functions/namespaces/{namespace_id}/triggers/{trigger_name}"
    ),
    "digitalocean.functions.list_keys": _Route(
        "GET", "/functions/namespaces/{namespace_id}/keys", key="access_keys"
    ),
    "digitalocean.functions.create_key": _Route(
        "POST",
        "/functions/namespaces/{namespace_id}/keys",
        body=("name", "expires_in"),
        required=("name",),
        key="access_key",
        drop=_FUNCTIONS_SECRETS,
    ),
    "digitalocean.functions.update_key": _Route(
        "PUT",
        "/functions/namespaces/{namespace_id}/keys/{key_id}",
        body=("name",),
        required=("name",),
        key="access_key",
        drop=_FUNCTIONS_SECRETS,
    ),
    "digitalocean.functions.delete_key": _Route(
        "DELETE", "/functions/namespaces/{namespace_id}/keys/{key_id}"
    ),
    "digitalocean.nfs.list": _Route("GET", "/nfs", query=("region",), key="shares"),
    "digitalocean.nfs.create": _Route(
        "POST",
        "/nfs",
        body=("name", "size_gib", "region", "vpc_ids", "performance_tier"),
        required=("name", "size_gib", "region", "vpc_ids"),
        key="share",
    ),
    "digitalocean.nfs.get": _Route(
        "GET", "/nfs/{nfs_id}", query=("region",), key="share"
    ),
    "digitalocean.nfs.delete": _Route("DELETE", "/nfs/{nfs_id}", query=("region",)),
    "digitalocean.nfs.action": _Route(
        "POST",
        "/nfs/{nfs_id}/actions",
        body=("type", "region", "params"),
        required=("type",),
        key="action",
    ),
    "digitalocean.nfs.list_snapshots": _Route(
        "GET", "/nfs/snapshots", query=("region", "share_id"), key="snapshots"
    ),
    "digitalocean.nfs.get_snapshot": _Route(
        "GET", "/nfs/snapshots/{nfs_snapshot_id}", query=("region",), key="snapshot"
    ),
    "digitalocean.nfs.delete_snapshot": _Route(
        "DELETE", "/nfs/snapshots/{nfs_snapshot_id}", query=("region",)
    ),
    "digitalocean.nfs.create_access_point": _Route(
        "POST",
        "/nfs/shares/{share_id}/access_points",
        body=("name", "path", "access_policy", "vpc_id"),
        required=("name", "path", "access_policy", "vpc_id"),
        key="access_point",
    ),
    "digitalocean.nfs.list_access_points": _Route(
        "GET",
        "/nfs/shares/{share_id}/access_points",
        query=("status",),
        key="access_points",
    ),
    "digitalocean.nfs.get_access_point": _Route(
        "GET", "/nfs/access_points/{access_point_id}", key="access_point"
    ),
    "digitalocean.nfs.delete_access_point": _Route(
        "DELETE", "/nfs/access_points/{access_point_id}", key="access_point"
    ),
    "digitalocean.byoip_prefixes.list": _Route(
        "GET", "/byoip_prefixes", key="byoip_prefixes", paged=True
    ),
    "digitalocean.byoip_prefixes.create": _Route(
        "POST",
        "/byoip_prefixes",
        body=("prefix", "region", "signature"),
        required=("prefix", "region", "signature"),
    ),
    "digitalocean.byoip_prefixes.get": _Route(
        "GET", "/byoip_prefixes/{byoip_prefix_uuid}", key="byoip_prefix"
    ),
    "digitalocean.byoip_prefixes.update": _Route(
        "PATCH",
        "/byoip_prefixes/{byoip_prefix_uuid}",
        body=("advertise",),
        required=("advertise",),
        key="byoip_prefix",
    ),
    "digitalocean.byoip_prefixes.delete": _Route(
        "DELETE", "/byoip_prefixes/{byoip_prefix_uuid}"
    ),
    "digitalocean.byoip_prefixes.list_ips": _Route(
        "GET", "/byoip_prefixes/{byoip_prefix_uuid}/ips", key="ips", paged=True
    ),
    "digitalocean.partner_attachments.list": _Route(
        "GET",
        "/partner_network_connect/attachments",
        key="partner_attachments",
        drop=_BGP_SECRETS,
        paged=True,
    ),
    "digitalocean.partner_attachments.create": _Route(
        "POST",
        "/partner_network_connect/attachments",
        body=(
            "name",
            "connection_bandwidth_in_mbps",
            "region",
            "naas_provider",
            "vpc_ids",
            "parent_uuid",
            "bgp",
            "redundancy_zone",
        ),
        required=(
            "name",
            "connection_bandwidth_in_mbps",
            "region",
            "naas_provider",
            "vpc_ids",
        ),
        key="partner_attachment",
        drop=_BGP_SECRETS,
    ),
    "digitalocean.partner_attachments.get": _Route(
        "GET",
        "/partner_network_connect/attachments/{pa_id}",
        key="partner_attachment",
        drop=_BGP_SECRETS,
    ),
    "digitalocean.partner_attachments.update": _Route(
        "PATCH",
        "/partner_network_connect/attachments/{pa_id}",
        body=("name", "vpc_ids", "bgp"),
        key="partner_attachment",
        drop=_BGP_SECRETS,
    ),
    "digitalocean.partner_attachments.delete": _Route(
        "DELETE",
        "/partner_network_connect/attachments/{pa_id}",
        key="partner_attachment",
        drop=_BGP_SECRETS,
    ),
    "digitalocean.partner_attachments.list_remote_routes": _Route(
        "GET",
        "/partner_network_connect/attachments/{pa_id}/remote_routes",
        key="remote_routes",
        paged=True,
    ),
    "digitalocean.partner_attachments.regenerate_service_key": _Route(
        "POST", "/partner_network_connect/attachments/{pa_id}/service_key"
    ),
    "digitalocean.addons.list_apps": _Route("GET", "/add-ons/apps", key="apps"),
    "digitalocean.addons.get_app_metadata": _Route(
        "GET", "/add-ons/apps/{app_slug}/metadata", key="metadata"
    ),
    "digitalocean.addons.list": _Route("GET", "/add-ons/saas", key="resources"),
    "digitalocean.addons.create": _Route(
        "POST",
        "/add-ons/saas",
        body=(
            "app_slug",
            "plan_slug",
            "name",
            "metadata",
            "linked_droplet_id",
            "fleet_uuid",
        ),
        required=("app_slug", "plan_slug", "name", "metadata"),
        key="resource",
    ),
    "digitalocean.addons.get": _Route(
        "GET", "/add-ons/saas/{resource_uuid}", key="resource"
    ),
    "digitalocean.addons.delete": _Route("DELETE", "/add-ons/saas/{resource_uuid}"),
    "digitalocean.addons.update": _Route(
        "PATCH",
        "/add-ons/saas/{resource_uuid}",
        body=("name",),
        required=("name",),
        key="resource",
    ),
    "digitalocean.addons.update_plan": _Route(
        "PATCH",
        "/add-ons/saas/{resource_uuid}/plan",
        body=("plan_slug",),
        required=("plan_slug",),
        key="resource",
    ),
    "digitalocean.security.list_scans": _Route(
        "GET", "/security/scans", key="scans", paged=True
    ),
    "digitalocean.security.create_scan": _Route("POST", "/security/scans", key="scan"),
    "digitalocean.security.get_scan": _Route(
        "GET",
        "/security/scans/{scan_id}",
        query=("severity", "type"),
        key="scan",
        paged=True,
    ),
    "digitalocean.security.get_latest_scan": _Route(
        "GET",
        "/security/scans/latest",
        query=("severity", "type"),
        key="scan",
        paged=True,
    ),
    "digitalocean.security.create_scan_rule": _Route(
        "POST", "/security/scans/rules", body=("resource",), required=("resource",)
    ),
    "digitalocean.security.list_affected_resources": _Route(
        "GET",
        "/security/scans/{scan_id}/findings/{finding_uuid}/affected_resources",
        key="affected_resources",
        paged=True,
    ),
    "digitalocean.security.get_settings": _Route(
        "GET", "/security/settings", key="settings", paged=True
    ),
    "digitalocean.security.update_plan": _Route(
        "PUT",
        "/security/settings/plan",
        body=("tier_coverage",),
        required=("tier_coverage",),
        key="tier_coverage",
    ),
    "digitalocean.security.create_suppression": _Route(
        "POST",
        "/security/settings/suppressions",
        body=("rule_uuid", "resources"),
        required=("rule_uuid", "resources"),
        key="resources",
    ),
    "digitalocean.security.delete_suppression": _Route(
        "DELETE", "/security/settings/suppressions/{suppression_uuid}"
    ),
    "digitalocean.organizations.list_teams": _Route(
        "GET", "/organizations/teams", key="teams"
    ),
    "digitalocean.organizations.create_team": _Route(
        "POST",
        "/organizations/team",
        body=("name", "invitations"),
        required=("name",),
        key="team",
    ),
    "digitalocean.vpcs.list_subnets": _Route(
        "GET", "/vpcs/{vpc_uuid}/subnets", key="vpc_subnet", paged=True
    ),
    "digitalocean.vpcs.create_subnet": _Route(
        "POST",
        "/vpcs/{vpc_uuid}/subnets",
        body=("name", "ip_range"),
        required=("name",),
        key="vpc_subnet",
    ),
    "digitalocean.vpcs.get_subnet": _Route(
        "GET", "/vpcs/{vpc_uuid}/subnets/{subnet_uuid}", key="vpc_subnet"
    ),
    "digitalocean.vpcs.update_subnet": _Route(
        "PATCH",
        "/vpcs/{vpc_uuid}/subnets/{subnet_uuid}",
        body=("name",),
        required=("name",),
        key="vpc_subnet",
    ),
    "digitalocean.vpcs.delete_subnet": _Route(
        "DELETE", "/vpcs/{vpc_uuid}/subnets/{subnet_uuid}"
    ),
    "digitalocean.vpcs.list_subnet_members": _Route(
        "GET",
        "/vpcs/{vpc_uuid}/subnets/{subnet_uuid}/members",
        query=("resource_type",),
        key="members",
        paged=True,
    ),
    "digitalocean.vpcs.list_routes": _Route(
        "GET", "/vpcs/{vpc_uuid}/routes", key="routes", paged=True
    ),
    "digitalocean.vpcs.list_subnet_routes": _Route(
        "GET", "/vpcs/{vpc_uuid}/subnets/{subnet_uuid}/routes", key="routes", paged=True
    ),
    "digitalocean.vpcs.create_subnet_route": _Route(
        "POST",
        "/vpcs/{vpc_uuid}/subnets/{subnet_uuid}/routes",
        body=("destination_cidr", "target_urns"),
        required=("destination_cidr", "target_urns"),
        key="route",
    ),
    "digitalocean.vpcs.update_subnet_route": _Route(
        "PATCH",
        "/vpcs/{vpc_uuid}/subnets/{subnet_uuid}/routes/{route_uuid}",
        body=("target_urns",),
        required=("target_urns",),
        key="route",
    ),
    "digitalocean.vpcs.delete_subnet_route": _Route(
        "DELETE", "/vpcs/{vpc_uuid}/subnets/{subnet_uuid}/routes/{route_uuid}"
    ),
    "digitalocean.vector_databases.list": _Route(
        "GET", "/vector-databases", key="vector_dbs", paged=True
    ),
    "digitalocean.vector_databases.create": _Route(
        "POST",
        "/vector-databases",
        body=("name", "project_id", "region", "size", "tags"),
        required=("name", "project_id", "region", "size"),
        key="vector_db",
    ),
    "digitalocean.vector_databases.get": _Route(
        "GET", "/vector-databases/{id}", key="vector_db"
    ),
    "digitalocean.vector_databases.update": _Route(
        "PUT", "/vector-databases/{id}", body=("config", "project_id"), key="vector_db"
    ),
    "digitalocean.vector_databases.delete": _Route("DELETE", "/vector-databases/{id}"),
    "digitalocean.vector_databases.list_backups": _Route(
        "GET", "/vector-databases/{id}/backups", key="backups"
    ),
    "digitalocean.vector_databases.get_restore_status": _Route(
        "GET", "/vector-databases/{id}/backups/{backup_id}/restore"
    ),
    "digitalocean.vector_databases.restore_backup": _Route(
        "POST", "/vector-databases/{id}/backups/{backup_id}/restore"
    ),
    "digitalocean.vector_databases.resize": _Route(
        "POST",
        "/vector-databases/{id}/resize",
        body=("size",),
        required=("size",),
        key="vector_db",
    ),
    "digitalocean.vector_databases.update_tags": _Route(
        "PUT",
        "/vector-databases/{id}/tags",
        body=("tags",),
        required=("tags",),
        key="vector_db",
    ),
    "digitalocean.images.start_transfer": _Route(
        "POST",
        "/images/{image_id}/account_transfer",
        body=("recipient_email", "recipient_uuid"),
        required=("recipient_email", "recipient_uuid"),
    ),
    "digitalocean.images.accept_transfer": _Route(
        "POST",
        "/images/{image_id}/account_transfer/accept",
        body=("transfer_id", "recipient_uuid"),
        required=("transfer_id", "recipient_uuid"),
    ),
    "digitalocean.images.cancel_transfer": _Route(
        "POST",
        "/images/{image_id}/account_transfer/cancel",
        body=("transfer_id",),
        required=("transfer_id",),
    ),
    "digitalocean.images.decline_transfer": _Route(
        "POST",
        "/images/{image_id}/account_transfer/decline",
        body=("transfer_id",),
        required=("transfer_id",),
    ),
    "digitalocean.monitoring.list_alert_policies": _Route(
        "GET", "/monitoring/alerts", key="policies", drop=_ALERT_SECRETS, paged=True
    ),
    "digitalocean.monitoring.create_alert_policy": _Route(
        "POST",
        "/monitoring/alerts",
        body=(
            "type",
            "description",
            "compare",
            "value",
            "window",
            "entities",
            "tags",
            "alerts",
            "enabled",
        ),
        required=(
            "type",
            "description",
            "compare",
            "value",
            "window",
            "entities",
            "tags",
            "alerts",
            "enabled",
        ),
        key="policy",
        drop=_ALERT_SECRETS,
    ),
    "digitalocean.monitoring.get_alert_policy": _Route(
        "GET", "/monitoring/alerts/{alert_uuid}", key="policy", drop=_ALERT_SECRETS
    ),
    "digitalocean.monitoring.update_alert_policy": _Route(
        "PUT",
        "/monitoring/alerts/{alert_uuid}",
        body=(
            "type",
            "description",
            "compare",
            "value",
            "window",
            "entities",
            "tags",
            "alerts",
            "enabled",
        ),
        required=(
            "type",
            "description",
            "compare",
            "value",
            "window",
            "entities",
            "tags",
            "alerts",
            "enabled",
        ),
        key="policy",
        drop=_ALERT_SECRETS,
    ),
    "digitalocean.monitoring.delete_alert_policy": _Route(
        "DELETE", "/monitoring/alerts/{alert_uuid}"
    ),
    "digitalocean.monitoring.get_droplet_metrics": _Route(
        "GET",
        "/monitoring/metrics/droplet/{metric}",
        query=("droplet_id=host_id", "start", "end", "interface", "direction"),
        required=("droplet_id", "start", "end"),
    ),
    "digitalocean.monitoring.get_app_metrics": _Route(
        "GET",
        "/monitoring/metrics/apps/{metric}",
        query=("app_id", "app_component", "start", "end"),
        required=("app_id", "start", "end"),
    ),
    "digitalocean.monitoring.get_load_balancer_metrics": _Route(
        "GET",
        "/monitoring/metrics/load_balancer/{metric}",
        query=("lb_id", "start", "end"),
        required=("lb_id", "start", "end"),
    ),
    "digitalocean.monitoring.get_autoscale_pool_metrics": _Route(
        "GET",
        "/monitoring/metrics/droplet_autoscale/{metric}",
        query=("autoscale_pool_id", "start", "end"),
        required=("autoscale_pool_id", "start", "end"),
    ),
    "digitalocean.monitoring.get_mysql_metrics": _Route(
        "GET",
        "/monitoring/metrics/database/mysql/{metric}",
        query=(
            "database_id=db_id",
            "start",
            "end",
            "aggregate",
            "variant=metric",
            "schema",
        ),
        required=("database_id", "start", "end"),
    ),
    "digitalocean.monitoring.list_destinations": _Route(
        "GET",
        "/monitoring/sinks/destinations",
        key="destinations",
        drop=_DESTINATION_SECRETS,
    ),
    "digitalocean.monitoring.create_destination": _Route(
        "POST",
        "/monitoring/sinks/destinations",
        body=("name", "type", "config"),
        required=("type", "config"),
        key="destination",
        drop=_DESTINATION_SECRETS,
    ),
    "digitalocean.monitoring.get_destination": _Route(
        "GET",
        "/monitoring/sinks/destinations/{destination_uuid}",
        key="destination",
        drop=_DESTINATION_SECRETS,
    ),
    "digitalocean.monitoring.update_destination": _Route(
        "POST",
        "/monitoring/sinks/destinations/{destination_uuid}",
        body=("name", "type", "config"),
        required=("type", "config"),
    ),
    "digitalocean.monitoring.delete_destination": _Route(
        "DELETE", "/monitoring/sinks/destinations/{destination_uuid}"
    ),
    "digitalocean.monitoring.list_sinks": _Route(
        "GET",
        "/monitoring/sinks",
        query=("resource_id",),
        key="sinks",
        drop=_DESTINATION_SECRETS,
    ),
    "digitalocean.monitoring.create_sink": _Route(
        "POST",
        "/monitoring/sinks",
        body=("destination_uuid", "resources"),
        required=("destination_uuid", "resources"),
    ),
    "digitalocean.monitoring.get_sink": _Route(
        "GET", "/monitoring/sinks/{sink_uuid}", key="sink", drop=_DESTINATION_SECRETS
    ),
    "digitalocean.monitoring.delete_sink": _Route(
        "DELETE", "/monitoring/sinks/{sink_uuid}"
    ),
    "digitalocean.insights.list_alert_instances": _Route(
        "GET",
        "/insights/alert-instances",
        query=("status", "rule_id", "resource_urn"),
        key="alert_instances",
        paged=True,
    ),
    "digitalocean.insights.get_alert_instance": _Route(
        "GET", "/insights/alert-instances/{id}", key="alert_instance"
    ),
    "digitalocean.insights.list_alert_rules": _Route(
        "GET",
        "/insights/alert-rules",
        query=("resource_urn",),
        key="alert_rules",
        paged=True,
    ),
    "digitalocean.insights.create_alert_rule": _Route(
        "POST",
        "/insights/alert-rules",
        body=("spec", "status"),
        required=("spec",),
        key="alert_rule",
    ),
    "digitalocean.insights.get_alert_rule": _Route(
        "GET", "/insights/alert-rules/{id}", key="alert_rule"
    ),
    "digitalocean.insights.update_alert_rule": _Route(
        "PUT",
        "/insights/alert-rules/{id}",
        body=("spec", "status"),
        required=("spec",),
        key="alert_rule",
    ),
    "digitalocean.insights.delete_alert_rule": _Route(
        "DELETE", "/insights/alert-rules/{id}"
    ),
    "digitalocean.insights.list_notification_channels": _Route(
        "GET",
        "/insights/notification-channels",
        key="notification_channels",
        drop=_CHANNEL_SECRETS,
        paged=True,
    ),
    "digitalocean.insights.create_notification_channel": _Route(
        "POST",
        "/insights/notification-channels",
        body=("name", "email", "slack", "webhook"),
        required=("name",),
        key="notification_channel",
        drop=_CHANNEL_SECRETS,
    ),
    "digitalocean.insights.get_notification_channel": _Route(
        "GET",
        "/insights/notification-channels/{id}",
        key="notification_channel",
        drop=_CHANNEL_SECRETS,
    ),
    "digitalocean.insights.update_notification_channel": _Route(
        "PUT",
        "/insights/notification-channels/{id}",
        body=("name", "email", "slack", "webhook"),
        required=("name",),
        key="notification_channel",
        drop=_CHANNEL_SECRETS,
    ),
    "digitalocean.insights.delete_notification_channel": _Route(
        "DELETE", "/insights/notification-channels/{id}"
    ),
    "digitalocean.insights.query": _Route(
        "GET",
        "/insights/query/{region}/prom/api/v1/query",
        query=("query", "time", "timeout"),
        required=("query",),
    ),
    "digitalocean.insights.query_range": _Route(
        "GET",
        "/insights/query/{region}/prom/api/v1/query_range",
        query=("query", "start", "end", "step", "timeout"),
        required=("query", "start", "end", "step"),
    ),
    "digitalocean.insights.list_labels": _Route(
        "GET",
        "/insights/query/{region}/prom/api/v1/labels",
        query=("start", "end", "match=match[]"),
    ),
    "digitalocean.insights.list_label_values": _Route(
        "GET",
        "/insights/query/{region}/prom/api/v1/label/{name}/values",
        query=("start", "end", "match=match[]"),
    ),
    "digitalocean.insights.list_series": _Route(
        "GET",
        "/insights/query/{region}/prom/api/v1/series",
        query=("match=match[]", "start", "end"),
        required=("match",),
    ),
    "digitalocean.insights.search_logs": _Route(
        "POST",
        "/insights/query/{region}/logs/search",
        body=("time_range", "filter", "order_by", "pagination"),
        required=("time_range",),
    ),
    "digitalocean.insights.search_traces": _Route(
        "POST",
        "/insights/query/{region}/traces/search",
        body=("time_range", "filter", "order_by", "pagination"),
        required=("time_range",),
    ),
    "digitalocean.insights.get_trace": _Route(
        "GET", "/insights/query/{region}/traces/{trace_id}", query=("from", "to")
    ),
    "digitalocean.insights.search_spans": _Route(
        "POST",
        "/insights/query/{region}/spans/search",
        body=("time_range", "filter", "order_by", "pagination"),
        required=("time_range",),
    ),
    "digitalocean.insights.list_resources": _Route(
        "GET",
        "/insights/resources",
        query=(
            "product_types=filter.product_types",
            "regions=filter.regions",
            "page=pagination.page",
            "per_page=pagination.per_page",
            "sort=pagination.sort",
            "sort_direction=pagination.sort_direction",
        ),
        key="resources",
    ),
    "digitalocean.insights.get_resource": _Route(
        "GET", "/insights/resources/{resource_urn}", key="resource"
    ),
    "digitalocean.insights.update_resource_signals": _Route(
        "PUT",
        "/insights/resources/{resource_urn}/signals",
        body=("region", "metrics", "logs", "traces"),
        key="resource",
    ),
    "digitalocean.dedicated_inference.list": _Route(
        "GET",
        "/dedicated-inferences",
        query=("region",),
        key="dedicated_inferences",
        paged=True,
    ),
    "digitalocean.dedicated_inference.create": _Route(
        "POST",
        "/dedicated-inferences",
        body=("spec", "access_tokens"),
        required=("spec",),
        drop=_DI_TOKEN_SECRETS,
    ),
    "digitalocean.dedicated_inference.get": _Route(
        "GET",
        "/dedicated-inferences/{dedicated_inference_id}",
        key="dedicated_inference",
    ),
    "digitalocean.dedicated_inference.update": _Route(
        "PATCH",
        "/dedicated-inferences/{dedicated_inference_id}",
        body=("spec", "access_tokens"),
        key="dedicated_inference",
    ),
    "digitalocean.dedicated_inference.delete": _Route(
        "DELETE", "/dedicated-inferences/{dedicated_inference_id}"
    ),
    "digitalocean.dedicated_inference.list_accelerators": _Route(
        "GET",
        "/dedicated-inferences/{dedicated_inference_id}/accelerators",
        query=("slug",),
        key="accelerators",
        paged=True,
    ),
    "digitalocean.dedicated_inference.get_accelerator": _Route(
        "GET",
        "/dedicated-inferences/{dedicated_inference_id}/accelerators/{accelerator_id}",
    ),
    "digitalocean.dedicated_inference.get_ca": _Route(
        "GET", "/dedicated-inferences/{dedicated_inference_id}/ca"
    ),
    "digitalocean.dedicated_inference.list_tokens": _Route(
        "GET",
        "/dedicated-inferences/{dedicated_inference_id}/tokens",
        key="tokens",
        drop=_DI_TOKEN_SECRETS,
        paged=True,
    ),
    "digitalocean.dedicated_inference.create_token": _Route(
        "POST",
        "/dedicated-inferences/{dedicated_inference_id}/tokens",
        body=("name",),
        required=("name",),
        key="token",
        drop=_DI_TOKEN_SECRETS,
    ),
    "digitalocean.dedicated_inference.delete_token": _Route(
        "DELETE", "/dedicated-inferences/{dedicated_inference_id}/tokens/{token_id}"
    ),
    "digitalocean.dedicated_inference.list_sizes": _Route(
        "GET", "/dedicated-inferences/sizes"
    ),
    "digitalocean.dedicated_inference.get_gpu_model_config": _Route(
        "GET", "/dedicated-inferences/gpu-model-config"
    ),
    "digitalocean.microvms.list": _Route(
        "GET",
        "/microvms",
        query=("region", "name", "tag_name"),
        key="microvms",
        paged=True,
    ),
    "digitalocean.microvms.create": _Route(
        "POST",
        "/microvms",
        body=(
            "name",
            "source",
            "region",
            "size",
            "networking",
            "vpc_uuid",
            "auto_pause",
            "auto_resume",
            "http_port",
            "http_protocol",
            "ports",
            "environment",
            "tags",
        ),
        required=("name", "source"),
        key="microvm",
    ),
    "digitalocean.microvms.get_options": _Route("GET", "/microvms/options"),
    "digitalocean.microvms.list_checkpoints": _Route(
        "GET",
        "/microvms/checkpoints",
        query=("microvm_id",),
        key="checkpoints",
        paged=True,
    ),
    "digitalocean.microvms.get_checkpoint": _Route(
        "GET", "/microvms/checkpoints/{checkpoint_id}", key="checkpoint"
    ),
    "digitalocean.microvms.delete_checkpoint": _Route(
        "DELETE", "/microvms/checkpoints/{checkpoint_id}"
    ),
    "digitalocean.microvms.get": _Route("GET", "/microvms/{microvm_id}", key="microvm"),
    "digitalocean.microvms.delete": _Route("DELETE", "/microvms/{microvm_id}"),
    "digitalocean.microvms.pause": _Route(
        "POST", "/microvms/{microvm_id}/pause", key="microvm"
    ),
    "digitalocean.microvms.resume": _Route(
        "POST", "/microvms/{microvm_id}/resume", key="microvm"
    ),
    "digitalocean.microvms.run_command": _Route(
        "POST", "/microvms/{microvm_id}/exec", body=("argv", "cwd"), required=("argv",)
    ),
    "digitalocean.microvms.create_checkpoint": _Route(
        "POST", "/microvms/{microvm_id}/checkpoints", body=("name",), key="checkpoint"
    ),
    "digitalocean.harness.list_configs": _Route(
        "GET", "/agents/configs", query=("page_size", "page_token", "search")
    ),
    "digitalocean.harness.create_config": _Route(
        "POST",
        "/agents/configs",
        body=("name", "manifest_yaml", "insights"),
        required=("name", "manifest_yaml"),
        key="config",
    ),
    "digitalocean.harness.get_config": _Route(
        "GET", "/agents/configs/{config_id}", key="config"
    ),
    "digitalocean.harness.delete_config": _Route(
        "DELETE", "/agents/configs/{config_id}"
    ),
    "digitalocean.harness.clone_config": _Route(
        "POST",
        "/agents/configs/{config_id}/clone",
        body=("name", "secrets", "oauth_assignments"),
        required=("name",),
        key="config",
    ),
    "digitalocean.harness.list_config_sessions": _Route(
        "GET",
        "/agents/configs/{config_id}/sessions",
        query=("page_size", "page_token", "status"),
    ),
    "digitalocean.harness.list_sessions": _Route(
        "GET",
        "/agents/sessions",
        query=("page_size", "page_token", "status", "name", "search"),
    ),
    "digitalocean.harness.create_session": _Route(
        "POST",
        "/agents/sessions",
        query=("openai_session_id",),
        body=("name", "config_id", "resume_on_topoff"),
        required=("name", "config_id"),
        key="session",
    ),
    "digitalocean.harness.list_sandbox_sizes": _Route(
        "GET", "/agents/sessions/sandbox/sizes"
    ),
    "digitalocean.harness.delete_session": _Route(
        "DELETE", "/agents/sessions/{session_id}"
    ),
    "digitalocean.harness.get_session": _Route(
        "GET", "/agents/sessions/{session_id}", key="session"
    ),
    "digitalocean.harness.update_session": _Route(
        "PATCH",
        "/agents/sessions/{session_id}",
        body=("resume_on_topoff",),
        key="session",
    ),
    "digitalocean.harness.list_session_checkpoints": _Route(
        "GET",
        "/agents/sessions/{session_id}/checkpoints",
        query=("page_size", "page_token"),
    ),
    "digitalocean.harness.create_session_checkpoint": _Route(
        "POST",
        "/agents/sessions/{session_id}/checkpoints",
        body=("label",),
        key="checkpoint",
    ),
    "digitalocean.harness.get_session_checkpoint": _Route(
        "GET",
        "/agents/sessions/{session_id}/checkpoints/{checkpoint_id}",
        key="checkpoint",
    ),
    "digitalocean.harness.delete_session_checkpoint": _Route(
        "DELETE", "/agents/sessions/{session_id}/checkpoints/{checkpoint_id}"
    ),
    "digitalocean.harness.rollback_session": _Route(
        "POST",
        "/agents/sessions/{session_id}/checkpoints/{checkpoint_id}/rollback",
        key="session",
    ),
    "digitalocean.harness.fork_session": _Route(
        "POST",
        "/agents/sessions/{session_id}/fork",
        body=("from_checkpoint_id", "count"),
        key="sessions",
    ),
    "digitalocean.harness.resolve_hitl": _Route(
        "POST",
        "/agents/sessions/{session_id}/hitl/{request_id}",
        body=("outcome", "reason"),
        required=("outcome",),
    ),
    "digitalocean.harness.send_input": _Route(
        "POST",
        "/agents/sessions/{session_id}/input",
        body=("text",),
        required=("text",),
    ),
    "digitalocean.harness.pause_session": _Route(
        "POST", "/agents/sessions/{session_id}/pause"
    ),
    "digitalocean.harness.resume_session": _Route(
        "POST", "/agents/sessions/{session_id}/resume"
    ),
    "digitalocean.harness.exec_in_sandbox": _Route(
        "POST",
        "/agents/sessions/{session_id}/sandbox/exec",
        body=("argv", "workdir", "stdin", "timeout_seconds"),
        required=("argv",),
    ),
    "digitalocean.harness.get_session_ingress": _Route(
        "GET", "/agents/sessions/{session_id}/ingress", key="ingress_url"
    ),
    "digitalocean.harness.list_templates": _Route(
        "GET", "/agents/templates", query=("page_size", "page_token")
    ),
    "digitalocean.harness.create_template": _Route(
        "POST",
        "/agents/templates",
        body=("name", "base_template", "source_oci_ref"),
        required=("name", "base_template", "source_oci_ref"),
        key="template",
    ),
    "digitalocean.harness.get_template": _Route(
        "GET", "/agents/templates/{template_id}", key="template"
    ),
    "digitalocean.harness.update_template": _Route(
        "PUT",
        "/agents/templates/{template_id}",
        body=("source_oci_ref", "base_template"),
        key="template",
    ),
    "digitalocean.harness.delete_template": _Route(
        "DELETE", "/agents/templates/{template_id}"
    ),
    "digitalocean.harness.list_template_builds": _Route(
        "GET",
        "/agents/templates/{template_id}/builds",
        query=("page_size", "page_token"),
    ),
    "digitalocean.harness.get_template_build": _Route(
        "GET", "/agents/templates/{template_id}/builds/{build_id}", key="build"
    ),
    "digitalocean.harness.list_triggers": _Route(
        "GET", "/agents/triggers", query=("page_size", "page_token", "kind", "status")
    ),
    "digitalocean.harness.create_trigger": _Route(
        "POST",
        "/agents/triggers",
        body=(
            "kind",
            "name",
            "session_mode",
            "prompt_template",
            "output",
            "session_template",
            "bound_session_id",
            "webhook",
            "cron",
        ),
        required=("kind", "name", "session_mode", "prompt_template", "output"),
        key="trigger",
        drop=_TRIGGER_SECRETS,
    ),
    "digitalocean.harness.get_trigger_by_session": _Route(
        "GET", "/agents/triggers/by-session/{session_id}", key="trigger"
    ),
    "digitalocean.harness.list_reusable_sessions": _Route(
        "GET", "/agents/triggers/reusable-sessions", query=("page_size", "page_token")
    ),
    "digitalocean.harness.get_trigger": _Route(
        "GET", "/agents/triggers/{trigger_id}", key="trigger"
    ),
    "digitalocean.harness.update_trigger": _Route(
        "PATCH",
        "/agents/triggers/{trigger_id}",
        body=(
            "name",
            "status",
            "prompt_template",
            "output",
            "session_template",
            "bound_session_id",
            "cron",
        ),
        key="trigger",
    ),
    "digitalocean.harness.delete_trigger": _Route(
        "DELETE", "/agents/triggers/{trigger_id}"
    ),
    "digitalocean.harness.list_trigger_executions": _Route(
        "GET",
        "/agents/triggers/{trigger_id}/executions",
        query=("page_size", "page_token", "status"),
    ),
    "digitalocean.harness.get_trigger_execution": _Route(
        "GET",
        "/agents/triggers/{trigger_id}/executions/{execution_id}",
        key="execution",
    ),
    "digitalocean.harness.cancel_trigger_execution": _Route(
        "POST",
        "/agents/triggers/{trigger_id}/executions/{execution_id}/cancel",
        query=("force",),
        key="execution",
    ),
    "digitalocean.harness.rotate_trigger_secret": _Route(
        "POST",
        "/agents/triggers/{trigger_id}/rotate-secret",
        query=("grace_period_seconds",),
        drop=_TRIGGER_SECRETS,
    ),
    "digitalocean.harness.list_webhook_providers": _Route(
        "GET", "/agents/webhook-providers"
    ),
    "digitalocean.action_gateway.get_actor_limits": _Route(
        "GET", "/action-gateway/actors/{actor_id}/limits"
    ),
    "digitalocean.action_gateway.clear_actor_limits": _Route(
        "POST",
        "/action-gateway/actors/{actor_id}/limits:clear",
        body=("categories",),
        required=("categories",),
    ),
    "digitalocean.action_gateway.set_actor_limits": _Route(
        "POST",
        "/action-gateway/actors/{actor_id}/limits:set",
        body=("overrides",),
        required=("overrides",),
    ),
    "digitalocean.action_gateway.create_connection": _Route(
        "POST",
        "/action-gateway/connections",
        body=(
            "provider",
            "user_id",
            "scopes",
            "connection_parameters",
            "credential",
            "network",
        ),
        required=("provider", "user_id"),
    ),
    "digitalocean.action_gateway.list_connections": _Route(
        "GET",
        "/action-gateway/connections",
        query=("provider", "user_id", "status", "sort", "sort_direction"),
        paged=True,
    ),
    "digitalocean.action_gateway.get_connection": _Route(
        "GET", "/action-gateway/connections/{id}"
    ),
    "digitalocean.action_gateway.delete_connection": _Route(
        "DELETE", "/action-gateway/connections/{id}"
    ),
    "digitalocean.action_gateway.create_mcp_server": _Route(
        "POST",
        "/action-gateway/mcp-servers",
        body=(
            "serverRef",
            "endpoint",
            "transport",
            "credentialRefSource",
            "description",
            "credentialRef",
            "api_key",
            "oauth_client_id",
            "oauth_client_secret",
            "oauth_authorize_url",
            "oauth_token_url",
            "oauth_scopes",
            "oauth_authorization_ttl_seconds",
        ),
        required=("serverRef", "endpoint"),
        key="mcpServer",
    ),
    "digitalocean.action_gateway.list_mcp_servers": _Route(
        "GET", "/action-gateway/mcp-servers", key="mcpServers"
    ),
    "digitalocean.action_gateway.get_mcp_server": _Route(
        "GET", "/action-gateway/mcp-servers/{server_ref}", key="mcpServer"
    ),
    "digitalocean.action_gateway.update_mcp_server": _Route(
        "PATCH",
        "/action-gateway/mcp-servers/{server_ref}",
        body=("description",),
        key="mcpServer",
    ),
    "digitalocean.action_gateway.delete_mcp_server": _Route(
        "DELETE", "/action-gateway/mcp-servers/{server_ref}", key="mcpServer"
    ),
    "digitalocean.action_gateway.resync_mcp_server": _Route(
        "POST", "/action-gateway/mcp-servers/{server_ref}/resync", body=("user_id",)
    ),
    "digitalocean.action_gateway.list_mcp_server_tools": _Route(
        "GET", "/action-gateway/mcp-servers/{server_ref}/tools", key="tools"
    ),
    "digitalocean.action_gateway.set_mcp_server_tools": _Route(
        "PUT",
        "/action-gateway/mcp-servers/{server_ref}/tools",
        body=("enabledToolSlugs", "user_id"),
        required=("enabledToolSlugs",),
        key="tools",
    ),
    "digitalocean.action_gateway.create_output_view": _Route(
        "POST",
        "/action-gateway/output-views",
        body=("tool", "tool_id", "name", "description", "fields"),
        required=("name", "fields"),
        key="view",
    ),
    "digitalocean.action_gateway.list_output_views": _Route(
        "GET",
        "/action-gateway/output-views",
        query=("tool", "tool_id", "page_size", "page_token"),
    ),
    "digitalocean.action_gateway.preview_output_view": _Route(
        "POST",
        "/action-gateway/output-views/preview",
        body=("tool", "tool_id", "name", "description", "fields"),
        required=("fields",),
        key="view",
    ),
    "digitalocean.action_gateway.get_output_view": _Route(
        "GET", "/action-gateway/output-views/{view_id}", key="view"
    ),
    "digitalocean.action_gateway.delete_output_view": _Route(
        "DELETE", "/action-gateway/output-views/{view_id}", key="view"
    ),
    "digitalocean.action_gateway.create_session": _Route(
        "POST",
        "/action-gateway/sessions",
        body=("name", "actorId", "policy", "tools", "config", "network", "insights"),
        required=("name",),
    ),
    "digitalocean.action_gateway.list_sessions": _Route(
        "GET", "/action-gateway/sessions", query=("end_user_id",), paged=True
    ),
    "digitalocean.action_gateway.search_sessions": _Route(
        "GET",
        "/action-gateway/sessions/search",
        query=("query", "end_user_id", "page_size", "page_token"),
    ),
    "digitalocean.action_gateway.delete_session": _Route(
        "DELETE", "/action-gateway/sessions/{session_urn}"
    ),
    "digitalocean.action_gateway.create_toolbelt": _Route(
        "POST",
        "/action-gateway/toolbelts",
        body=("name", "version", "display_name", "description", "tools"),
        required=("name",),
        key="toolbelt",
    ),
    "digitalocean.action_gateway.list_toolbelts": _Route(
        "GET", "/action-gateway/toolbelts", query=("status",), paged=True
    ),
    "digitalocean.action_gateway.search_toolbelts": _Route(
        "GET",
        "/action-gateway/toolbelts/search",
        query=("query", "status", "page_size", "page_token"),
    ),
    "digitalocean.action_gateway.get_toolbelt": _Route(
        "GET",
        "/action-gateway/toolbelts/{name}",
        query=("version", "page_size", "page_token", "search"),
    ),
    "digitalocean.action_gateway.delete_toolbelt": _Route(
        "DELETE", "/action-gateway/toolbelts/{name}", key="toolbelt"
    ),
    "digitalocean.action_gateway.list_toolbelt_providers": _Route(
        "GET",
        "/action-gateway/toolbelts/{name}/providers",
        query=("version", "search"),
        paged=True,
    ),
    "digitalocean.action_gateway.list_toolbelt_provider_tools": _Route(
        "GET",
        "/action-gateway/toolbelts/{name}/providers/{provider}/tools",
        query=("version", "search"),
        paged=True,
    ),
    "digitalocean.action_gateway.add_toolbelt_tools": _Route(
        "POST",
        "/action-gateway/toolbelts/{name}/tools/add",
        body=("tools",),
        required=("tools",),
        key="toolbelt",
    ),
    "digitalocean.action_gateway.remove_toolbelt_tools": _Route(
        "POST",
        "/action-gateway/toolbelts/{name}/tools/remove",
        body=("tools",),
        required=("tools",),
        key="toolbelt",
    ),
    "digitalocean.action_gateway.list_tools": _Route(
        "GET", "/action-gateway/tools", query=("toolkit_id",), paged=True
    ),
    "digitalocean.action_gateway.list_tool_health": _Route(
        "GET", "/action-gateway/tools/health", query=("provider", "window"), paged=True
    ),
    "digitalocean.action_gateway.list_provider_health": _Route(
        "GET",
        "/action-gateway/tools/health/providers",
        query=("provider", "window"),
        paged=True,
    ),
    "digitalocean.action_gateway.get_tool_health": _Route(
        "GET",
        "/action-gateway/tools/health/tools/{tool_slug}",
        query=("window", "include_history"),
    ),
    "digitalocean.action_gateway.list_providers": _Route(
        "GET", "/action-gateway/tools/providers", key="providers"
    ),
    "digitalocean.action_gateway.search_providers": _Route(
        "GET",
        "/action-gateway/tools/providers/search",
        query=("query", "page_size", "page_token"),
    ),
    "digitalocean.action_gateway.search_tools": _Route(
        "GET",
        "/action-gateway/tools/search",
        query=("query", "provider", "toolbelt", "page_size", "page_token"),
    ),
    "digitalocean.action_gateway.list_toolkits": _Route(
        "GET", "/action-gateway/tools/toolkits"
    ),
    "digitalocean.action_gateway.list_users": _Route(
        "GET",
        "/action-gateway/users",
        query=("user_id", "sort", "sort_direction"),
        paged=True,
    ),
    "digitalocean.action_gateway.get_user": _Route(
        "GET", "/action-gateway/users/{user_id}", key="user"
    ),
    "digitalocean.genai.list_agents": _Route(
        "GET",
        "/gen-ai/agents",
        query=("only_deployed",),
        key="agents",
        drop=_GENAI_SECRETS,
        paged=True,
    ),
    "digitalocean.genai.create_agent": _Route(
        "POST",
        "/gen-ai/agents",
        body=(
            "knowledge_base_uuid",
            "region",
            "name",
            "description",
            "instruction",
            "model_uuid",
            "model_router_uuid",
            "router_preset_slug",
            "anthropic_key_uuid",
            "open_ai_key_uuid",
            "model_provider_key_uuid",
            "project_id",
            "workspace_uuid",
            "mcp_servers",
            "reasoning_effort",
            "thinking_token_budget",
            "web_fetch_enabled",
            "web_search_enabled",
            "tags",
        ),
        required=("name",),
        key="agent",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.list_agent_api_keys": _Route(
        "GET",
        "/gen-ai/agents/{agent_uuid}/api_keys",
        key="api_key_infos",
        drop=_GENAI_SECRETS,
        paged=True,
    ),
    "digitalocean.genai.create_agent_api_key": _Route(
        "POST",
        "/gen-ai/agents/{agent_uuid}/api_keys",
        body=("name",),
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.update_agent_api_key": _Route(
        "PUT",
        "/gen-ai/agents/{agent_uuid}/api_keys/{api_key_uuid}",
        body=("name",),
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.delete_agent_api_key": _Route(
        "DELETE",
        "/gen-ai/agents/{agent_uuid}/api_keys/{api_key_uuid}",
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.regenerate_agent_api_key": _Route(
        "PUT",
        "/gen-ai/agents/{agent_uuid}/api_keys/{api_key_uuid}/regenerate",
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.attach_agent_function": _Route(
        "POST",
        "/gen-ai/agents/{agent_uuid}/functions",
        body=(
            "description",
            "faas_name",
            "faas_namespace",
            "function_name",
            "input_schema",
            "output_schema",
        ),
        key="agent",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.update_agent_function": _Route(
        "PUT",
        "/gen-ai/agents/{agent_uuid}/functions/{function_uuid}",
        body=(
            "description",
            "faas_name",
            "faas_namespace",
            "function_name",
            "input_schema",
            "output_schema",
        ),
        key="agent",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.detach_agent_function": _Route(
        "DELETE",
        "/gen-ai/agents/{agent_uuid}/functions/{function_uuid}",
        key="agent",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.attach_agent_guardrails": _Route(
        "POST",
        "/gen-ai/agents/{agent_uuid}/guardrails",
        body=("guardrails",),
        required=("guardrails",),
        key="agent",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.detach_agent_guardrail": _Route(
        "DELETE",
        "/gen-ai/agents/{agent_uuid}/guardrails/{guardrail_uuid}",
        key="agent",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.attach_knowledge_base": _Route(
        "POST",
        "/gen-ai/agents/{agent_uuid}/knowledge_bases/{knowledge_base_uuid}",
        key="agent",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.detach_knowledge_base": _Route(
        "DELETE",
        "/gen-ai/agents/{agent_uuid}/knowledge_bases/{knowledge_base_uuid}",
        key="agent",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.attach_child_agent": _Route(
        "POST",
        "/gen-ai/agents/{parent_agent_uuid}/child_agents/{child_agent_uuid}",
        body=("if_case", "route_name"),
    ),
    "digitalocean.genai.update_child_agent": _Route(
        "PUT",
        "/gen-ai/agents/{parent_agent_uuid}/child_agents/{child_agent_uuid}",
        body=("if_case", "route_name", "uuid"),
    ),
    "digitalocean.genai.detach_child_agent": _Route(
        "DELETE", "/gen-ai/agents/{parent_agent_uuid}/child_agents/{child_agent_uuid}"
    ),
    "digitalocean.genai.get_agent": _Route(
        "GET", "/gen-ai/agents/{uuid}", key="agent", drop=_GENAI_SECRETS
    ),
    "digitalocean.genai.update_agent": _Route(
        "PUT",
        "/gen-ai/agents/{uuid}",
        body=(
            "agent_log_insights_enabled",
            "allowed_domains",
            "clear_mcp_servers",
            "conversation_logs_enabled",
            "k",
            "max_tokens",
            "provide_citations",
            "retrieval_method",
            "temperature",
            "top_p",
            "name",
            "description",
            "instruction",
            "model_uuid",
            "model_router_uuid",
            "router_preset_slug",
            "anthropic_key_uuid",
            "open_ai_key_uuid",
            "model_provider_key_uuid",
            "project_id",
            "mcp_servers",
            "reasoning_effort",
            "thinking_token_budget",
            "web_fetch_enabled",
            "web_search_enabled",
            "tags",
        ),
        key="agent",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.delete_agent": _Route(
        "DELETE", "/gen-ai/agents/{uuid}", key="agent", drop=_GENAI_SECRETS
    ),
    "digitalocean.genai.list_child_agents": _Route(
        "GET", "/gen-ai/agents/{uuid}/child_agents", key="children", drop=_GENAI_SECRETS
    ),
    "digitalocean.genai.update_agent_visibility": _Route(
        "PUT",
        "/gen-ai/agents/{uuid}/deployment_visibility",
        body=("visibility",),
        required=("visibility",),
        key="agent",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.get_agent_usage": _Route(
        "GET", "/gen-ai/agents/{uuid}/usage", query=("start", "stop")
    ),
    "digitalocean.genai.list_agent_versions": _Route(
        "GET",
        "/gen-ai/agents/{uuid}/versions",
        key="agent_versions",
        drop=_GENAI_SECRETS,
        paged=True,
    ),
    "digitalocean.genai.rollback_agent_version": _Route(
        "PUT",
        "/gen-ai/agents/{uuid}/versions",
        body=("version_hash",),
        required=("version_hash",),
    ),
    "digitalocean.genai.list_anthropic_api_keys": _Route(
        "GET",
        "/gen-ai/anthropic/keys",
        key="api_key_infos",
        drop=_GENAI_SECRETS,
        paged=True,
    ),
    "digitalocean.genai.create_anthropic_api_key": _Route(
        "POST",
        "/gen-ai/anthropic/keys",
        body=("name", "api_key"),
        required=("api_key",),
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.get_anthropic_api_key": _Route(
        "GET",
        "/gen-ai/anthropic/keys/{api_key_uuid}",
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.update_anthropic_api_key": _Route(
        "PUT",
        "/gen-ai/anthropic/keys/{api_key_uuid}",
        body=("name", "api_key"),
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.delete_anthropic_api_key": _Route(
        "DELETE",
        "/gen-ai/anthropic/keys/{api_key_uuid}",
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.list_agents_by_anthropic_key": _Route(
        "GET",
        "/gen-ai/anthropic/keys/{uuid}/agents",
        key="agents",
        drop=_GENAI_SECRETS,
        paged=True,
    ),
    "digitalocean.genai.list_openai_api_keys": _Route(
        "GET",
        "/gen-ai/openai/keys",
        key="api_key_infos",
        drop=_GENAI_SECRETS,
        paged=True,
    ),
    "digitalocean.genai.create_openai_api_key": _Route(
        "POST",
        "/gen-ai/openai/keys",
        body=("name", "api_key"),
        required=("api_key",),
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.get_openai_api_key": _Route(
        "GET",
        "/gen-ai/openai/keys/{api_key_uuid}",
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.update_openai_api_key": _Route(
        "PUT",
        "/gen-ai/openai/keys/{api_key_uuid}",
        body=("name", "api_key"),
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.delete_openai_api_key": _Route(
        "DELETE",
        "/gen-ai/openai/keys/{api_key_uuid}",
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.list_agents_by_openai_key": _Route(
        "GET",
        "/gen-ai/openai/keys/{uuid}/agents",
        key="agents",
        drop=_GENAI_SECRETS,
        paged=True,
    ),
    "digitalocean.genai.list_custom_models": _Route(
        "GET",
        "/gen-ai/custom_models",
        query=("status",),
        key="models",
        drop=_GENAI_SECRETS,
        paged=True,
    ),
    "digitalocean.genai.import_custom_model": _Route(
        "POST",
        "/gen-ai/custom_models/import",
        body=(
            "name",
            "description",
            "source_type",
            "source_ref",
            "preferred_gpu_region",
            "accept_hf_token_storage",
            "accept_terms_and_conditions",
            "tags",
        ),
        required=("name", "source_type", "source_ref"),
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.get_custom_model": _Route(
        "GET", "/gen-ai/custom_models/{uuid}", key="model", drop=_GENAI_SECRETS
    ),
    "digitalocean.genai.delete_custom_model": _Route(
        "DELETE", "/gen-ai/custom_models/{uuid}"
    ),
    "digitalocean.genai.update_custom_model": _Route(
        "PATCH",
        "/gen-ai/custom_models/{uuid}/metadata",
        body=(
            "name",
            "description",
            "license",
            "parameters",
            "input_modalities",
            "output_modalities",
            "tags",
        ),
        key="model",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.list_evaluation_datasets": _Route(
        "GET",
        "/gen-ai/evaluation_datasets",
        query=("dataset_type", "dataset_paradigm", "has_ground_truth"),
    ),
    "digitalocean.genai.create_evaluation_dataset": _Route(
        "POST",
        "/gen-ai/evaluation_datasets",
        body=("name", "dataset_type", "dataset_paradigm", "file_upload_dataset"),
        required=("name", "file_upload_dataset"),
    ),
    "digitalocean.genai.delete_evaluation_dataset": _Route(
        "DELETE", "/gen-ai/evaluation_datasets/{dataset_uuid}"
    ),
    "digitalocean.genai.list_evaluation_metrics": _Route(
        "GET", "/gen-ai/evaluation_metrics"
    ),
    "digitalocean.genai.create_custom_evaluation_metric": _Route(
        "POST",
        "/gen-ai/custom_evaluation_metrics",
        body=("metric_name", "description", "config"),
        required=("metric_name", "config"),
        key="metric",
    ),
    "digitalocean.genai.update_custom_evaluation_metric": _Route(
        "PUT",
        "/gen-ai/custom_evaluation_metrics/{metric_uuid}",
        body=("metric_name", "description", "config"),
        key="metric",
    ),
    "digitalocean.genai.delete_custom_evaluation_metric": _Route(
        "DELETE", "/gen-ai/custom_evaluation_metrics/{metric_uuid}"
    ),
    "digitalocean.genai.run_evaluation_test_case": _Route(
        "POST",
        "/gen-ai/evaluation_runs",
        body=("test_case_uuid", "agent_uuids", "agent_deployment_names", "run_name"),
        required=("test_case_uuid",),
    ),
    "digitalocean.genai.get_evaluation_run": _Route(
        "GET", "/gen-ai/evaluation_runs/{evaluation_run_uuid}", key="evaluation_run"
    ),
    "digitalocean.genai.get_evaluation_run_results": _Route(
        "GET", "/gen-ai/evaluation_runs/{evaluation_run_uuid}/results", paged=True
    ),
    "digitalocean.genai.get_evaluation_run_prompt_results": _Route(
        "GET",
        "/gen-ai/evaluation_runs/{evaluation_run_uuid}/results/{prompt_id}",
        key="prompt",
    ),
    "digitalocean.genai.list_evaluation_test_cases": _Route(
        "GET", "/gen-ai/evaluation_test_cases"
    ),
    "digitalocean.genai.create_evaluation_test_case": _Route(
        "POST",
        "/gen-ai/evaluation_test_cases",
        body=(
            "name",
            "description",
            "dataset_uuid",
            "star_metric",
            "metrics",
            "workspace_uuid",
            "agent_workspace_name",
        ),
        required=("name", "dataset_uuid"),
    ),
    "digitalocean.genai.list_evaluation_runs_by_test_case": _Route(
        "GET",
        "/gen-ai/evaluation_test_cases/{evaluation_test_case_uuid}/evaluation_runs",
        query=("evaluation_test_case_version",),
    ),
    "digitalocean.genai.get_evaluation_test_case": _Route(
        "GET",
        "/gen-ai/evaluation_test_cases/{test_case_uuid}",
        query=("evaluation_test_case_version",),
        key="evaluation_test_case",
    ),
    "digitalocean.genai.update_evaluation_test_case": _Route(
        "PUT",
        "/gen-ai/evaluation_test_cases/{test_case_uuid}",
        body=("name", "description", "dataset_uuid", "star_metric", "metrics"),
    ),
    "digitalocean.genai.list_indexing_jobs": _Route(
        "GET", "/gen-ai/indexing_jobs", key="jobs", paged=True
    ),
    "digitalocean.genai.create_indexing_job": _Route(
        "POST",
        "/gen-ai/indexing_jobs",
        body=("knowledge_base_uuid", "data_source_uuids"),
        required=("knowledge_base_uuid",),
        key="job",
    ),
    "digitalocean.genai.list_indexing_job_data_sources": _Route(
        "GET",
        "/gen-ai/indexing_jobs/{indexing_job_uuid}/data_sources",
        key="indexed_data_sources",
    ),
    "digitalocean.genai.get_indexing_job": _Route(
        "GET", "/gen-ai/indexing_jobs/{uuid}", key="job"
    ),
    "digitalocean.genai.cancel_indexing_job": _Route(
        "PUT", "/gen-ai/indexing_jobs/{uuid}/cancel", key="job"
    ),
    "digitalocean.genai.list_knowledge_bases": _Route(
        "GET",
        "/gen-ai/knowledge_bases",
        key="knowledge_bases",
        drop=_GENAI_SECRETS,
        paged=True,
    ),
    "digitalocean.genai.create_knowledge_base": _Route(
        "POST",
        "/gen-ai/knowledge_bases",
        body=(
            "name",
            "embedding_model_uuid",
            "project_id",
            "region",
            "database_id",
            "datasources",
            "reranking_config",
            "size",
            "tags",
            "vpc_uuid",
        ),
        required=("name", "embedding_model_uuid", "project_id", "region"),
        key="knowledge_base",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.list_knowledge_base_data_sources": _Route(
        "GET",
        "/gen-ai/knowledge_bases/{knowledge_base_uuid}/data_sources",
        key="knowledge_base_data_sources",
        drop=_GENAI_SECRETS,
        paged=True,
    ),
    "digitalocean.genai.create_knowledge_base_data_source": _Route(
        "POST",
        "/gen-ai/knowledge_bases/{knowledge_base_uuid}/data_sources",
        body=(
            "spaces_data_source",
            "aws_data_source",
            "web_crawler_data_source",
            "chunking_algorithm",
            "chunking_options",
        ),
        key="knowledge_base_data_source",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.update_knowledge_base_data_source": _Route(
        "PUT",
        "/gen-ai/knowledge_bases/{knowledge_base_uuid}/data_sources/{data_source_uuid}",
        body=("chunking_algorithm", "chunking_options"),
        key="knowledge_base_data_source",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.delete_knowledge_base_data_source": _Route(
        "DELETE",
        "/gen-ai/knowledge_bases/{knowledge_base_uuid}/data_sources/{data_source_uuid}",
    ),
    "digitalocean.genai.list_knowledge_base_indexing_jobs": _Route(
        "GET", "/gen-ai/knowledge_bases/{knowledge_base_uuid}/indexing_jobs", key="jobs"
    ),
    "digitalocean.genai.get_knowledge_base": _Route(
        "GET", "/gen-ai/knowledge_bases/{uuid}", drop=_GENAI_SECRETS
    ),
    "digitalocean.genai.update_knowledge_base": _Route(
        "PUT",
        "/gen-ai/knowledge_bases/{uuid}",
        body=("name", "database_id", "project_id", "reranking_config", "tags"),
        key="knowledge_base",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.delete_knowledge_base": _Route(
        "DELETE", "/gen-ai/knowledge_bases/{uuid}"
    ),
    "digitalocean.genai.list_model_evaluation_metrics": _Route(
        "GET", "/gen-ai/model_evaluation_metrics"
    ),
    "digitalocean.genai.list_model_evaluation_presets": _Route(
        "GET", "/gen-ai/model_evaluation_presets"
    ),
    "digitalocean.genai.get_model_evaluation_preset": _Route(
        "GET", "/gen-ai/model_evaluation_presets/{eval_preset_uuid}", key="preset"
    ),
    "digitalocean.genai.delete_model_evaluation_preset": _Route(
        "DELETE", "/gen-ai/model_evaluation_presets/{eval_preset_uuid}"
    ),
    "digitalocean.genai.list_model_evaluation_runs": _Route(
        "GET",
        "/gen-ai/model_evaluation_runs",
        query=(
            "eval_preset_uuid",
            "status",
            "statuses",
            "candidate_types",
            "search",
            "sort_by",
            "sort_direction",
        ),
        key="runs",
        paged=True,
    ),
    "digitalocean.genai.create_model_evaluation_run": _Route(
        "POST",
        "/gen-ai/model_evaluation_runs",
        body=(
            "name",
            "dataset_uuid",
            "candidate_model_uuid",
            "candidate_model_name",
            "candidate_model_source",
            "candidate_inference_config",
            "judge_model_uuid",
            "metric_uuids",
            "star_metric",
            "epochs",
            "eval_preset_uuid",
            "preset_name",
            "preset_save_sections",
            "source",
        ),
    ),
    "digitalocean.genai.get_model_evaluation_run": _Route(
        "GET", "/gen-ai/model_evaluation_runs/{eval_run_uuid}", paged=True
    ),
    "digitalocean.genai.delete_model_evaluation_run": _Route(
        "DELETE", "/gen-ai/model_evaluation_runs/{eval_run_uuid}"
    ),
    "digitalocean.genai.update_model_evaluation_run": _Route(
        "PATCH",
        "/gen-ai/model_evaluation_runs/{eval_run_uuid}",
        body=("name",),
        required=("name",),
        key="run",
    ),
    "digitalocean.genai.cancel_model_evaluation_run": _Route(
        "PUT", "/gen-ai/model_evaluation_runs/{eval_run_uuid}/cancel", key="run"
    ),
    "digitalocean.genai.list_models": _Route(
        "GET",
        "/gen-ai/models",
        query=("usecases", "public_only"),
        key="models",
        paged=True,
    ),
    "digitalocean.genai.list_model_api_keys": _Route(
        "GET",
        "/gen-ai/models/api_keys",
        key="api_key_infos",
        drop=_GENAI_SECRETS,
        paged=True,
    ),
    "digitalocean.genai.update_model_api_key": _Route(
        "PUT",
        "/gen-ai/models/api_keys/{api_key_uuid}",
        body=("name",),
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.delete_model_api_key": _Route(
        "DELETE",
        "/gen-ai/models/api_keys/{api_key_uuid}",
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.regenerate_model_api_key": _Route(
        "PUT",
        "/gen-ai/models/api_keys/{api_key_uuid}/regenerate",
        key="api_key_info",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.list_model_catalog": _Route(
        "GET",
        "/gen-ai/models/catalog",
        query=(
            "search",
            "model_type",
            "provider",
            "availability",
            "badges",
            "sort_by",
            "sort_direction",
            "use_case",
        ),
        paged=True,
    ),
    "digitalocean.genai.get_model_catalog_card": _Route(
        "GET", "/gen-ai/models/catalog/{id}", query=("model_id",), key="data"
    ),
    "digitalocean.genai.list_model_routers": _Route(
        "GET", "/gen-ai/models/routers", key="model_routers", paged=True
    ),
    "digitalocean.genai.create_model_router": _Route(
        "POST",
        "/gen-ai/models/routers",
        body=("name", "description", "fallback_models", "policies"),
        required=("name", "fallback_models"),
        key="model_router",
    ),
    "digitalocean.genai.list_model_router_presets": _Route(
        "GET", "/gen-ai/models/routers/presets", key="presets", paged=True
    ),
    "digitalocean.genai.list_model_router_task_presets": _Route(
        "GET", "/gen-ai/models/routers/tasks/presets", key="tasks", paged=True
    ),
    "digitalocean.genai.get_model_router": _Route(
        "GET", "/gen-ai/models/routers/{uuid}", key="model_router"
    ),
    "digitalocean.genai.update_model_router": _Route(
        "PUT",
        "/gen-ai/models/routers/{uuid}",
        body=("name", "description", "fallback_models", "policies"),
        key="model_router",
    ),
    "digitalocean.genai.delete_model_router": _Route(
        "DELETE", "/gen-ai/models/routers/{uuid}"
    ),
    "digitalocean.genai.get_oauth2_url": _Route(
        "GET", "/gen-ai/oauth2/url", query=("type", "redirect_url"), required=("type",)
    ),
    "digitalocean.genai.list_regions": _Route(
        "GET",
        "/gen-ai/regions",
        query=("serves_inference", "serves_batch"),
        key="regions",
    ),
    "digitalocean.genai.list_scenario_library": _Route(
        "GET",
        "/gen-ai/scenario_library",
        query=("category", "search", "sort_by", "sort_direction"),
        key="scenarios",
        paged=True,
    ),
    "digitalocean.genai.create_scenario_set_from_library": _Route(
        "POST",
        "/gen-ai/scenario_library/{library_scenario_uuid}/create_scenario_set",
        body=("name",),
        key="scenario_set",
    ),
    "digitalocean.genai.list_scenario_library_scenarios": _Route(
        "GET",
        "/gen-ai/scenario_library/{library_scenario_uuid}/scenarios",
        query=("search", "sort_by", "sort_direction"),
        key="scenarios",
        paged=True,
    ),
    "digitalocean.genai.list_scenario_sets": _Route(
        "GET",
        "/gen-ai/scenario_sets",
        query=("statuses", "source_kinds", "search", "sort_by", "sort_direction"),
        key="scenario_sets",
        paged=True,
    ),
    "digitalocean.genai.create_scenario_set": _Route(
        "POST",
        "/gen-ai/scenario_sets",
        body=("name", "scenarios", "file_upload_scenario_set"),
        required=("name",),
        key="scenario_set",
    ),
    "digitalocean.genai.generate_scenario_set": _Route(
        "POST",
        "/gen-ai/scenario_sets/generate",
        body=("name", "goal_description", "num_scenarios", "generator_model_uuid"),
        required=("name", "goal_description"),
        key="scenario_set",
    ),
    "digitalocean.genai.get_scenario_set": _Route(
        "GET", "/gen-ai/scenario_sets/{scenario_set_uuid}", key="scenario_set"
    ),
    "digitalocean.genai.update_scenario_set": _Route(
        "PUT",
        "/gen-ai/scenario_sets/{scenario_set_uuid}",
        body=("name", "scenarios"),
        key="scenario_set",
    ),
    "digitalocean.genai.delete_scenario_set": _Route(
        "DELETE", "/gen-ai/scenario_sets/{scenario_set_uuid}"
    ),
    "digitalocean.genai.duplicate_scenario_set": _Route(
        "POST",
        "/gen-ai/scenario_sets/{scenario_set_uuid}/duplicate",
        key="scenario_set",
    ),
    "digitalocean.genai.list_scenarios": _Route(
        "GET",
        "/gen-ai/scenario_sets/{scenario_set_uuid}/scenarios",
        query=("search", "sort_by", "sort_direction"),
        key="scenarios",
        paged=True,
    ),
    "digitalocean.genai.create_scheduled_indexing": _Route(
        "POST",
        "/gen-ai/scheduled-indexing",
        body=("knowledge_base_uuid", "days", "time"),
        required=("knowledge_base_uuid", "days", "time"),
        key="indexing_info",
    ),
    "digitalocean.genai.get_scheduled_indexing": _Route(
        "GET",
        "/gen-ai/scheduled-indexing/knowledge-base/{knowledge_base_uuid}",
        key="indexing_info",
    ),
    "digitalocean.genai.delete_scheduled_indexing": _Route(
        "DELETE", "/gen-ai/scheduled-indexing/{uuid}", key="indexing_info"
    ),
    "digitalocean.genai.list_simulation_runs": _Route(
        "GET",
        "/gen-ai/simulation_runs",
        query=("scenario_set_uuid", "statuses", "search", "sort_by", "sort_direction"),
        key="simulation_runs",
        paged=True,
    ),
    "digitalocean.genai.create_simulation_run": _Route(
        "POST",
        "/gen-ai/simulation_runs",
        body=(
            "scenario_set_uuid",
            "agent_config",
            "name",
            "evaluation_config",
            "exploration_budget",
            "max_turns",
            "judge_model_uuid",
            "user_simulator_model_uuid",
            "user_simulator_config",
        ),
        required=("scenario_set_uuid", "agent_config"),
        key="simulation_run",
    ),
    "digitalocean.genai.get_simulation_run": _Route(
        "GET", "/gen-ai/simulation_runs/{run_uuid}"
    ),
    "digitalocean.genai.update_simulation_run": _Route(
        "PUT",
        "/gen-ai/simulation_runs/{run_uuid}",
        body=("name",),
        required=("name",),
        key="simulation_run",
    ),
    "digitalocean.genai.delete_simulation_run": _Route(
        "DELETE", "/gen-ai/simulation_runs/{run_uuid}"
    ),
    "digitalocean.genai.cancel_simulation_run": _Route(
        "PATCH", "/gen-ai/simulation_runs/{run_uuid}/cancel", key="simulation_run"
    ),
    "digitalocean.genai.list_simulation_episodes": _Route(
        "GET",
        "/gen-ai/simulation_runs/{run_uuid}/episodes",
        query=(
            "scenario_uuid",
            "statuses",
            "verdicts",
            "search",
            "sort_by",
            "sort_direction",
        ),
        key="episodes",
        paged=True,
    ),
    "digitalocean.genai.get_simulation_episode": _Route(
        "GET",
        "/gen-ai/simulation_runs/{run_uuid}/episodes/{episode_uuid}",
        key="episode",
    ),
    "digitalocean.genai.get_simulation_episode_trajectory": _Route(
        "GET",
        "/gen-ai/simulation_runs/{run_uuid}/episodes/{episode_uuid}/trajectory",
        key="trajectory",
    ),
    "digitalocean.genai.list_workspaces": _Route(
        "GET", "/gen-ai/workspaces", key="workspaces", drop=_GENAI_SECRETS
    ),
    "digitalocean.genai.create_workspace": _Route(
        "POST",
        "/gen-ai/workspaces",
        body=("name", "description", "agent_uuids"),
        required=("name",),
        key="workspace",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.get_workspace": _Route(
        "GET",
        "/gen-ai/workspaces/{workspace_uuid}",
        key="workspace",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.update_workspace": _Route(
        "PUT",
        "/gen-ai/workspaces/{workspace_uuid}",
        body=("name", "description"),
        key="workspace",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.delete_workspace": _Route(
        "DELETE", "/gen-ai/workspaces/{workspace_uuid}"
    ),
    "digitalocean.genai.list_workspace_agents": _Route(
        "GET",
        "/gen-ai/workspaces/{workspace_uuid}/agents",
        query=("only_deployed",),
        key="agents",
        drop=_GENAI_SECRETS,
        paged=True,
    ),
    "digitalocean.genai.move_agents_to_workspace": _Route(
        "PUT",
        "/gen-ai/workspaces/{workspace_uuid}/agents",
        body=("agent_uuids",),
        required=("agent_uuids",),
        key="workspace",
        drop=_GENAI_SECRETS,
    ),
    "digitalocean.genai.list_workspace_evaluation_test_cases": _Route(
        "GET", "/gen-ai/workspaces/{workspace_uuid}/evaluation_test_cases"
    ),
}
