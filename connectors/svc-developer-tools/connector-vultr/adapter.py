"""Vultr (v2 REST API) provider adapter -- pure business logic.

Capability map:
    Account:        get_account (also reused for verify)
    Instances:      list/get/create/delete/start/halt/reboot/reinstall/resize
    Catalog:        list_regions, list_plans, list_os
    Snapshots:      list/create/delete
    SSH keys:       list/create/delete
    Block storage:  list/create/attach/detach
    DNS:            list_dns_domains, create_dns_domain, list/create/update/delete_dns_record
    Object storage: list/get
    Kubernetes:     list/create/delete clusters

Routed capabilities (declared in ``_ROUTES``):
    Account:        bandwidth, billing history, invoices and items, pending
                    charges, subaccounts, audit logs, backups
    Catalog:        applications, marketplace app variables, region
                    availability, bare metal plans, public ISOs, VKE versions
    Instances:      update, bulk power, restore, bandwidth, neighbors, VPCs,
                    ISO mount, backup schedule, IPv4/IPv6, reverse DNS,
                    user data, upgrades
    Bare metal:     CRUD, power (single and bulk), reinstall, bandwidth,
                    IPs, user data, upgrades, VPCs
    Storage:        block volume get/update/delete, block snapshots, instance
                    snapshot get/update/import, SSH key get/update, startup
                    scripts, custom ISOs
    Networking:     firewall groups and rules, reserved IPs, VPCs, load
                    balancers with forwarding and firewall rules
    DNS:            domain get/update/delete, SOA, DNSSEC, record get
    Kubernetes:     cluster get/update/upgrade, provisioned resources, node
                    pools, nodes, labels, taints
    Object storage: create/update/delete, clusters, tiers, key rotation,
                    buckets
    Databases:      plans, cluster CRUD, usage, users and ACLs, logical
                    databases, Kafka topics, quotas and connectors,
                    maintenance, alerts, migration, replicas, backups,
                    restore and fork, connection pools, advanced options,
                    version upgrades
    VPC NAT:        NAT gateways, gateway firewall rules, port forwarding
                    rules
    CDN:            pull and push zones, cache purge, push zone files
                    (list, metadata, delete)
    Registry:       container registries, repositories, artifacts,
                    replications, retention schedule and rules, robot
                    accounts, regions, plans
    File storage:   VFS volume CRUD and instance attachments
    Inference:      serverless inference subscriptions and usage
    Users:          account user CRUD
    IAM:            organizations, member suspension, invitations, groups,
                    roles, policies and their links, role trusts, role
                    sessions (tokens redacted), per-user and own lookups
    OIDC:           identity providers, discovery documents, trusted
                    token issuers

Notes:
    - All requests target ``https://api.vultr.com/v2`` with
      ``Authorization: Bearer <api_token>`` and JSON bodies.
    - Pagination is cursor-based via ``per_page`` / ``cursor`` query params;
      the next cursor lives at ``meta.links.next``.
    - Path segments built from params are percent-encoded and ``.``/``..``
      are rejected, so params cannot change the request path or host.
    - The adapter scrubs credential echo from responses: root
      ``default_password`` (instances, bare metal), S3 access/secret keys
      (object storage), passwords and client keys (managed databases, their
      users and migrations), TLS private keys (CDN zones), and root and
      robot passwords (container registries), inference API keys and
      user API keys.
    - Kubeconfig, bare metal VNC URLs, registry Docker credentials, IAM
      role assumption and session lookup by token, OIDC token minting and
      the browser authorize flow, and CDN push zone presigned upload
      endpoints are not exposed at all.
"""

import re
from typing import Any, NamedTuple
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.vultr.com/v2"


class VultrAdapter:
    def __init__(self) -> None:
        self._http_factory = lambda session=None, **kwargs: HTTPClient(
            base_url=API_BASE, session=session, **kwargs
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            "vultr.get_account": self._get_account,
            "vultr.list_instances": self._list_instances,
            "vultr.get_instance": self._get_instance,
            "vultr.create_instance": self._create_instance,
            "vultr.delete_instance": self._delete_instance,
            "vultr.start_instance": self._start_instance,
            "vultr.halt_instance": self._halt_instance,
            "vultr.reboot_instance": self._reboot_instance,
            "vultr.reinstall_instance": self._reinstall_instance,
            "vultr.resize_instance": self._resize_instance,
            "vultr.list_regions": self._list_regions,
            "vultr.list_plans": self._list_plans,
            "vultr.list_os": self._list_os,
            "vultr.list_snapshots": self._list_snapshots,
            "vultr.create_snapshot": self._create_snapshot,
            "vultr.delete_snapshot": self._delete_snapshot,
            "vultr.list_ssh_keys": self._list_ssh_keys,
            "vultr.create_ssh_key": self._create_ssh_key,
            "vultr.delete_ssh_key": self._delete_ssh_key,
            "vultr.list_blocks": self._list_blocks,
            "vultr.create_block": self._create_block,
            "vultr.attach_block": self._attach_block,
            "vultr.detach_block": self._detach_block,
            "vultr.list_dns_domains": self._list_dns_domains,
            "vultr.create_dns_domain": self._create_dns_domain,
            "vultr.list_dns_records": self._list_dns_records,
            "vultr.create_dns_record": self._create_dns_record,
            "vultr.update_dns_record": self._update_dns_record,
            "vultr.delete_dns_record": self._delete_dns_record,
            "vultr.list_object_storage": self._list_object_storage,
            "vultr.get_object_storage": self._get_object_storage,
            "vultr.list_kubernetes_clusters": self._list_kubernetes_clusters,
            "vultr.create_kubernetes_cluster": self._create_kubernetes_cluster,
            "vultr.delete_kubernetes_cluster": self._delete_kubernetes_cluster,
        }
        handler = handlers.get(capability)
        if handler:
            return handler(params, credentials)
        route = _ROUTES.get(capability)
        if route:
            return self._call(route, params, credentials)
        raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "vultr.get_account", credentials)

    # ---- request plumbing --------------------------------------------------

    def _headers(self, credentials: dict) -> dict:
        token = credentials.get("api_token") or credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing api_token in credentials")
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _request(
        self,
        method: str,
        path: str,
        credentials: dict,
        *,
        params: dict = None,
        json_body: dict = None,
    ) -> dict:
        # POSTs create or act on billable resources and Vultr has no
        # idempotency key, so a retried timeout could provision a duplicate.
        http = (
            self._http_factory(max_retries=0)
            if method == "POST"
            else self._http_factory()
        )
        kwargs: dict[str, Any] = {"headers": self._headers(credentials)}
        if params:
            kwargs["params"] = {k: v for k, v in params.items() if v is not None}
        if json_body is not None:
            kwargs["json"] = json_body
        resp = http.request(method, path, **kwargs)
        if resp.status_code == 204 or not resp.content:
            return {}
        try:
            return resp.json()
        except ValueError as e:
            raise ExecutionError(
                UPSTREAM_ERROR, f"non-JSON response: {resp.text[:200]}"
            ) from e

    def _call(self, route: "_Route", params: dict, credentials: dict) -> dict:
        for name in route.required:
            _required(params, name)
        path = _build_path(route.path, params)
        query = _pick(params, route.query)
        body = _pick(params, route.body) if route.body else None
        if route.body_param:
            body = _required(params, route.body_param)
        payload = self._request(
            route.method,
            path,
            credentials,
            params=query or None,
            json_body=body,
        )
        out = {}
        aliases = dict(route.alias)
        for key in route.out:
            value = payload.get(key)
            if value is None and key in aliases:
                value = payload.get(aliases[key])
            if value is None and route.whole_payload:
                value = payload
            out[key] = _scrub_value(value, route.scrub)
        return out

    # ---- account -----------------------------------------------------------

    def _get_account(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/account", credentials)
        return {"account": payload.get("account") or {}}

    # ---- instances ---------------------------------------------------------

    def _list_instances(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("per_page", "cursor", "label", "main_ip", "region"))
        payload = self._request("GET", "/instances", credentials, params=query)
        return {
            "instances": payload.get("instances", []),
            "meta": payload.get("meta", {}),
        }

    def _get_instance(self, params: dict, credentials: dict) -> dict:
        instance_id = _required(params, "instance_id")
        payload = self._request("GET", f"/instances/{_seg(instance_id)}", credentials)
        return {"instance": payload.get("instance") or {}}

    def _create_instance(self, params: dict, credentials: dict) -> dict:
        _required(params, "region")
        _required(params, "plan")
        body = _pick(
            params,
            (
                "region",
                "plan",
                "os_id",
                "iso_id",
                "snapshot_id",
                "app_id",
                "image_id",
                "label",
                "hostname",
                "tags",
                "sshkey_id",
                "user_data",
                "backups",
                "ddos_protection",
                "enable_ipv6",
                "firewall_group_id",
                "vpc2_ids",
                "reserved_ipv4",
            ),
        )
        payload = self._request("POST", "/instances", credentials, json_body=body)
        instance = payload.get("instance") or {}
        # Vultr returns a default_password on create; scrub it.
        return {"instance": scrub.drop(instance, ["default_password"])}

    def _delete_instance(self, params: dict, credentials: dict) -> dict:
        instance_id = _required(params, "instance_id")
        self._request("DELETE", f"/instances/{_seg(instance_id)}", credentials)
        return {}

    def _power_action(self, params: dict, credentials: dict, action: str) -> dict:
        instance_id = _required(params, "instance_id")
        self._request("POST", f"/instances/{_seg(instance_id)}/{action}", credentials)
        return {}

    def _start_instance(self, params: dict, credentials: dict) -> dict:
        return self._power_action(params, credentials, "start")

    def _halt_instance(self, params: dict, credentials: dict) -> dict:
        return self._power_action(params, credentials, "halt")

    def _reboot_instance(self, params: dict, credentials: dict) -> dict:
        return self._power_action(params, credentials, "reboot")

    def _reinstall_instance(self, params: dict, credentials: dict) -> dict:
        instance_id = _required(params, "instance_id")
        body = _pick(params, ("hostname",))
        payload = self._request(
            "POST",
            f"/instances/{_seg(instance_id)}/reinstall",
            credentials,
            json_body=body or None,
        )
        instance = payload.get("instance") or {}
        return {"instance": scrub.drop(instance, ["default_password"])}

    def _resize_instance(self, params: dict, credentials: dict) -> dict:
        instance_id = _required(params, "instance_id")
        _required(params, "plan")
        body = {"plan": params["plan"]}
        payload = self._request(
            "PATCH", f"/instances/{_seg(instance_id)}", credentials, json_body=body
        )
        return {"instance": payload.get("instance") or {}}

    # ---- catalog -----------------------------------------------------------

    def _list_regions(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/regions", credentials)
        return {"regions": payload.get("regions", [])}

    def _list_plans(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("type", "os"))
        payload = self._request("GET", "/plans", credentials, params=query)
        return {"plans": payload.get("plans", [])}

    def _list_os(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/os", credentials)
        return {"os": payload.get("os", [])}

    # ---- snapshots ---------------------------------------------------------

    def _list_snapshots(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("description",))
        payload = self._request("GET", "/snapshots", credentials, params=query)
        return {"snapshots": payload.get("snapshots", [])}

    def _create_snapshot(self, params: dict, credentials: dict) -> dict:
        _required(params, "instance_id")
        body = _pick(params, ("instance_id", "description"))
        payload = self._request("POST", "/snapshots", credentials, json_body=body)
        return {"snapshot": payload.get("snapshot") or {}}

    def _delete_snapshot(self, params: dict, credentials: dict) -> dict:
        snapshot_id = _required(params, "snapshot_id")
        self._request("DELETE", f"/snapshots/{_seg(snapshot_id)}", credentials)
        return {}

    # ---- ssh keys ----------------------------------------------------------

    def _list_ssh_keys(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/ssh-keys", credentials)
        return {"ssh_keys": payload.get("ssh_keys", [])}

    def _create_ssh_key(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        _required(params, "ssh_key")
        body = _pick(params, ("name", "ssh_key"))
        payload = self._request("POST", "/ssh-keys", credentials, json_body=body)
        return {"ssh_key": payload.get("ssh_key") or {}}

    def _delete_ssh_key(self, params: dict, credentials: dict) -> dict:
        ssh_key_id = _required(params, "ssh_key_id")
        self._request("DELETE", f"/ssh-keys/{_seg(ssh_key_id)}", credentials)
        return {}

    # ---- block storage -----------------------------------------------------

    def _list_blocks(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("per_page", "cursor"))
        payload = self._request("GET", "/blocks", credentials, params=query)
        return {
            "blocks": payload.get("blocks", []),
            "meta": payload.get("meta", {}),
        }

    def _create_block(self, params: dict, credentials: dict) -> dict:
        _required(params, "region")
        _required(params, "size_gb")
        body = _pick(
            params,
            (
                "region",
                "size_gb",
                "label",
                "block_type",
                "snapshot_id",
                "os_id",
                "bootable",
            ),
        )
        payload = self._request("POST", "/blocks", credentials, json_body=body)
        return {"block": payload.get("block") or {}}

    def _attach_block(self, params: dict, credentials: dict) -> dict:
        block_id = _required(params, "block_id")
        _required(params, "instance_id")
        body = _pick(params, ("instance_id", "live"))
        self._request(
            "POST", f"/blocks/{_seg(block_id)}/attach", credentials, json_body=body
        )
        return {}

    def _detach_block(self, params: dict, credentials: dict) -> dict:
        block_id = _required(params, "block_id")
        body = _pick(params, ("live",))
        self._request(
            "POST",
            f"/blocks/{_seg(block_id)}/detach",
            credentials,
            json_body=body or None,
        )
        return {}

    # ---- dns ---------------------------------------------------------------

    def _list_dns_domains(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/domains", credentials)
        return {"domains": payload.get("domains", [])}

    def _create_dns_domain(self, params: dict, credentials: dict) -> dict:
        _required(params, "domain")
        body = _pick(params, ("domain", "ip", "dns_sec"))
        payload = self._request("POST", "/domains", credentials, json_body=body)
        return {"domain": payload.get("domain") or {}}

    def _list_dns_records(self, params: dict, credentials: dict) -> dict:
        domain = _required(params, "domain")
        payload = self._request("GET", f"/domains/{_seg(domain)}/records", credentials)
        return {"records": payload.get("records", [])}

    def _create_dns_record(self, params: dict, credentials: dict) -> dict:
        domain = _required(params, "domain")
        for field in ("name", "type", "data"):
            _required(params, field)
        body = _pick(params, ("name", "type", "data", "ttl", "priority"))
        payload = self._request(
            "POST", f"/domains/{_seg(domain)}/records", credentials, json_body=body
        )
        return {"record": payload.get("record") or {}}

    def _update_dns_record(self, params: dict, credentials: dict) -> dict:
        domain = _required(params, "domain")
        record_id = _required(params, "record_id")
        body = _pick(params, ("name", "data", "ttl", "priority"))
        self._request(
            "PATCH",
            f"/domains/{_seg(domain)}/records/{_seg(record_id)}",
            credentials,
            json_body=body,
        )
        return {}

    def _delete_dns_record(self, params: dict, credentials: dict) -> dict:
        domain = _required(params, "domain")
        record_id = _required(params, "record_id")
        self._request(
            "DELETE", f"/domains/{_seg(domain)}/records/{_seg(record_id)}", credentials
        )
        return {}

    # ---- object storage ----------------------------------------------------

    def _list_object_storage(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/object-storage", credentials)
        items = payload.get("object_storages", [])
        scrubbed = [
            scrub.drop(item, ["s3_access_key", "s3_secret_key"]) for item in items
        ]
        return {"object_storages": scrubbed}

    def _get_object_storage(self, params: dict, credentials: dict) -> dict:
        oid = _required(params, "id")
        payload = self._request("GET", f"/object-storage/{_seg(oid)}", credentials)
        item = payload.get("object_storage") or {}
        return {"object_storage": scrub.drop(item, ["s3_access_key", "s3_secret_key"])}

    # ---- kubernetes --------------------------------------------------------

    def _list_kubernetes_clusters(self, params: dict, credentials: dict) -> dict:
        payload = self._request("GET", "/kubernetes/clusters", credentials)
        return {"vke_clusters": payload.get("vke_clusters", [])}

    def _create_kubernetes_cluster(self, params: dict, credentials: dict) -> dict:
        for field in ("region", "version", "node_pools"):
            _required(params, field)
        body = _pick(
            params,
            (
                "label",
                "region",
                "version",
                "ha_controlplanes",
                "enable_firewall",
                "node_pools",
            ),
        )
        payload = self._request(
            "POST", "/kubernetes/clusters", credentials, json_body=body
        )
        return {"vke_cluster": payload.get("vke_cluster") or {}}

    def _delete_kubernetes_cluster(self, params: dict, credentials: dict) -> dict:
        cluster_id = _required(params, "cluster_id")
        if params.get("delete_linked_resources"):
            path = (
                f"/kubernetes/clusters/{_seg(cluster_id)}/delete-with-linked-resources"
            )
        else:
            path = f"/kubernetes/clusters/{_seg(cluster_id)}"
        self._request("DELETE", path, credentials)
        return {}


# ---- module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _pick(params: dict, keys: tuple) -> dict:
    return {k: params[k] for k in keys if k in params and params[k] is not None}


def _seg(value: Any) -> str:
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


_PATH_PARAM = re.compile(r"\{(\w+)\}")


def _build_path(template: str, params: dict) -> str:
    return _PATH_PARAM.sub(lambda m: _seg(_required(params, m.group(1))), template)


def _scrub_value(value: Any, fields: tuple) -> Any:
    if not fields:
        return value
    if isinstance(value, list):
        return [_scrub_value(item, fields) for item in value]
    flat = tuple(f for f in fields if "." not in f)
    out = scrub.drop(value, flat)
    for field in fields:
        if "." not in field or not isinstance(out, dict):
            continue
        parent, child = field.split(".", 1)
        if isinstance(out.get(parent), (dict, list)):
            out = {**out, parent: _scrub_value(out[parent], (child,))}
    return out


class _Route(NamedTuple):
    method: str
    path: str
    out: tuple = ()
    query: tuple = ()
    body: tuple = ()
    required: tuple = ()
    scrub: tuple = ()
    whole_payload: bool = False
    body_param: str = ""
    alias: tuple = ()


_PAGE = ("per_page", "cursor")
_PASSWORD = ("default_password",)
_S3_KEYS = ("s3_access_key", "s3_secret_key")
_INSTANCE = "/instances/{instance_id}"
_BARE_METAL = "/bare-metals/{baremetal_id}"
_FIREWALL = "/firewalls/{firewall_group_id}"
_LB = "/load-balancers/{load_balancer_id}"
_VKE = "/kubernetes/clusters/{cluster_id}"
_POOL = _VKE + "/node-pools/{node_pool_id}"
_OBJ = "/object-storage/{object_storage_id}"

_DB = "/databases/{database_id}"
_DB_OWN_SECRETS = (
    "password",
    "access_key",
    "access_cert",
    "ferretdb_credentials.password",
)
# read_replicas nests full Database objects with their own credentials.
_DB_SECRETS = _DB_OWN_SECRETS + tuple("read_replicas." + f for f in _DB_OWN_SECRETS)
_DB_USER_SECRETS = ("password", "access_key", "access_cert")
_DB_CREATE = (
    "database_engine",
    "database_engine_version",
    "region",
    "plan",
    "label",
    "tag",
    "vpc_id",
    "maintenance_dow",
    "maintenance_time",
    "backup_hour",
    "backup_minute",
    "trusted_ips",
    "mysql_sql_modes",
    "mysql_require_primary_key",
    "mysql_slow_query_log",
    "mysql_long_query_time",
    "eviction_policy",
    "enable_kafka_rest",
    "enable_schema_registry",
    "enable_kafka_connect",
)
_DB_UPDATE = tuple(f for f in _DB_CREATE if not f.startswith("database_engine")) + (
    "cluster_time_zone",
)
_DB_TOPIC = ("partitions", "replication", "retention_hours", "retention_bytes")
_DB_QUOTA = ("consumer_byte_rate", "producer_byte_rate", "request_percentage")
_DB_POOL = ("database", "username", "mode", "size")

_NAT = "/vpcs/{vpc_id}/nat-gateway/{nat_gateway_id}"
_NAT_PFR = (
    "name",
    "description",
    "internal_ip",
    "protocol",
    "external_port",
    "internal_port",
    "enabled",
)

_PULL = "/cdns/pull-zones/{pull_zone_id}"
_PUSH = "/cdns/push-zones/{push_zone_id}"
_CDN_KEY = ("ssl_cert_key",)
_CDN_COMMON = (
    "label",
    "vanity_domain",
    "ssl_cert",
    "ssl_cert_key",
    "cors",
    "gzip",
    "block_ai",
    "block_bad_bots",
    "regions",
)

_VCR = "/registry/{registry_id}"
_VCR_REPO = _VCR + "/repository/{image_name}"
_VCR_ROOT = ("root_user.password",)
_VCR_ROBOT = ("secret",)

_VFS = "/vfs/{vfs_id}"

_INFERENCE = "/inference/{inference_id}"
_API_KEY = ("api_key",)

_ORG = "/organizations/{organization_id}"
_GROUP = "/groups/{group_id}"
_ROLE = "/roles/{role_id}"
_POLICY = "/policies/{policy_id}"
_TRUST = "/role-trusts/{role_trust_id}"
_TRUST_UPDATE = ("trust_type", "conditions", "valid_until")
_TRUST_FIELDS = ("role_id", "trusted_user_id", "trusted_group_id") + _TRUST_UPDATE

_ROUTES = {
    # account, billing, catalog
    "vultr.get_account_bandwidth": _Route(
        "GET", "/account/bandwidth", out=("bandwidth",)
    ),
    "vultr.list_billing_history": _Route(
        "GET", "/billing/history", out=("billing_history", "meta"), query=_PAGE
    ),
    "vultr.list_invoices": _Route(
        "GET", "/billing/invoices", out=("billing_invoices", "meta"), query=_PAGE
    ),
    "vultr.get_invoice": _Route(
        "GET", "/billing/invoices/{invoice_id}", out=("billing_invoice",)
    ),
    "vultr.list_invoice_items": _Route(
        "GET",
        "/billing/invoices/{invoice_id}/items",
        out=("invoice_items", "meta"),
        query=_PAGE,
    ),
    "vultr.list_pending_charges": _Route(
        "GET", "/billing/pending-charges", out=("pending_charges",)
    ),
    "vultr.list_applications": _Route(
        "GET",
        "/applications",
        out=("applications", "meta"),
        query=("type",) + _PAGE,
    ),
    "vultr.list_marketplace_app_variables": _Route(
        "GET", "/marketplace/apps/{image_id}/variables", out=("variables",)
    ),
    "vultr.get_region_availability": _Route(
        "GET",
        "/regions/{region_id}/availability",
        out=("available_plans",),
        query=("type",),
    ),
    "vultr.list_bare_metal_plans": _Route(
        "GET", "/plans-metal", out=("plans_metal", "meta"), query=_PAGE
    ),
    "vultr.list_public_isos": _Route(
        "GET", "/iso-public", out=("public_isos", "meta"), query=_PAGE
    ),
    "vultr.list_backups": _Route(
        "GET", "/backups", out=("backups", "meta"), query=("instance_id",) + _PAGE
    ),
    "vultr.get_backup": _Route("GET", "/backups/{backup_id}", out=("backup",)),
    "vultr.list_kubernetes_versions": _Route(
        "GET", "/kubernetes/versions", out=("versions",)
    ),
    "vultr.list_subaccounts": _Route(
        "GET", "/subaccounts", out=("subaccounts", "meta"), query=_PAGE
    ),
    "vultr.create_subaccount": _Route(
        "POST",
        "/subaccounts",
        out=("subaccount",),
        body=("email", "subaccount_name", "subaccount_id"),
        required=("email",),
    ),
    "vultr.list_logs": _Route(
        "GET",
        "/logs",
        out=("logs", "meta"),
        query=("start_time", "end_time", "log_level", "resource_type", "resource_id"),
        required=("start_time", "end_time"),
    ),
    # instances
    "vultr.update_instance": _Route(
        "PATCH",
        _INSTANCE,
        out=("instance",),
        body=(
            "label",
            "tags",
            "os_id",
            "app_id",
            "image_id",
            "enable_ipv6",
            "attach_vpc",
            "detach_vpc",
            "backups",
            "ddos_protection",
            "user_data",
            "firewall_group_id",
            "user_scheme",
        ),
        # An OS or app change reinstalls the server and returns a new default_password.
        scrub=_PASSWORD,
    ),
    "vultr.start_instances": _Route(
        "POST", "/instances/start", body=("instance_ids",), required=("instance_ids",)
    ),
    "vultr.halt_instances": _Route(
        "POST", "/instances/halt", body=("instance_ids",), required=("instance_ids",)
    ),
    "vultr.reboot_instances": _Route(
        "POST", "/instances/reboot", body=("instance_ids",), required=("instance_ids",)
    ),
    "vultr.restore_instance": _Route(
        "POST",
        _INSTANCE + "/restore",
        out=("status",),
        body=("backup_id", "snapshot_id"),
    ),
    "vultr.get_instance_bandwidth": _Route(
        "GET", _INSTANCE + "/bandwidth", out=("bandwidth",)
    ),
    "vultr.list_instance_neighbors": _Route(
        "GET", _INSTANCE + "/neighbors", out=("neighbors",)
    ),
    "vultr.list_instance_vpcs": _Route(
        "GET", _INSTANCE + "/vpcs", out=("vpcs", "meta"), query=_PAGE
    ),
    "vultr.attach_instance_vpc": _Route(
        "POST", _INSTANCE + "/vpcs/attach", body=("vpc_id",), required=("vpc_id",)
    ),
    "vultr.detach_instance_vpc": _Route(
        "POST", _INSTANCE + "/vpcs/detach", body=("vpc_id",), required=("vpc_id",)
    ),
    "vultr.get_instance_iso_status": _Route(
        "GET", _INSTANCE + "/iso", out=("iso_status",)
    ),
    "vultr.attach_instance_iso": _Route(
        "POST",
        _INSTANCE + "/iso/attach",
        out=("iso_status",),
        body=("iso_id",),
        required=("iso_id",),
    ),
    "vultr.detach_instance_iso": _Route(
        "POST", _INSTANCE + "/iso/detach", out=("iso_status",)
    ),
    "vultr.get_instance_backup_schedule": _Route(
        "GET", _INSTANCE + "/backup-schedule", out=("backup_schedule",)
    ),
    "vultr.set_instance_backup_schedule": _Route(
        "POST",
        _INSTANCE + "/backup-schedule",
        body=("type", "hour", "dow", "dom"),
        required=("type",),
    ),
    "vultr.list_instance_ipv4": _Route(
        "GET",
        _INSTANCE + "/ipv4",
        out=("ipv4s", "meta"),
        query=("public_network",) + _PAGE,
    ),
    "vultr.create_instance_ipv4": _Route(
        "POST", _INSTANCE + "/ipv4", out=("ipv4",), body=("reboot",)
    ),
    "vultr.delete_instance_ipv4": _Route("DELETE", _INSTANCE + "/ipv4/{ipv4}"),
    "vultr.list_instance_ipv6": _Route(
        "GET", _INSTANCE + "/ipv6", out=("ipv6s", "meta"), query=_PAGE
    ),
    "vultr.list_instance_reverse_ipv6": _Route(
        "GET", _INSTANCE + "/ipv6/reverse", out=("reverse_ipv6s",)
    ),
    "vultr.create_instance_reverse_ipv6": _Route(
        "POST",
        _INSTANCE + "/ipv6/reverse",
        body=("ip", "reverse"),
        required=("ip", "reverse"),
    ),
    "vultr.delete_instance_reverse_ipv6": _Route(
        "DELETE", _INSTANCE + "/ipv6/reverse/{ipv6}"
    ),
    "vultr.create_instance_reverse_ipv4": _Route(
        "POST",
        _INSTANCE + "/ipv4/reverse",
        body=("ip", "reverse"),
        required=("ip", "reverse"),
    ),
    "vultr.set_instance_default_reverse_ipv4": _Route(
        "POST", _INSTANCE + "/ipv4/reverse/default", body=("ip",), required=("ip",)
    ),
    "vultr.get_instance_user_data": _Route(
        "GET", _INSTANCE + "/user-data", out=("user_data",)
    ),
    "vultr.list_instance_upgrades": _Route(
        "GET", _INSTANCE + "/upgrades", out=("upgrades",), query=("type",)
    ),
    # bare metal
    "vultr.list_bare_metals": _Route(
        "GET", "/bare-metals", out=("bare_metals", "meta"), query=_PAGE
    ),
    "vultr.get_bare_metal": _Route("GET", _BARE_METAL, out=("bare_metal",)),
    "vultr.create_bare_metal": _Route(
        "POST",
        "/bare-metals",
        out=("bare_metal",),
        body=(
            "region",
            "plan",
            "os_id",
            "script_id",
            "snapshot_id",
            "enable_ipv6",
            "label",
            "sshkey_id",
            "app_id",
            "image_id",
            "user_data",
            "activation_email",
            "hostname",
            "mdisk_mode",
            "reserved_ipv4",
            "persistent_pxe",
            "ipxe_chain_url",
            "tags",
            "user_scheme",
            "app_variables",
        ),
        required=("region", "plan"),
        # Vultr returns the root default_password on create.
        scrub=_PASSWORD,
    ),
    "vultr.update_bare_metal": _Route(
        "PATCH",
        _BARE_METAL,
        out=("bare_metal",),
        body=(
            "os_id",
            "enable_ipv6",
            "label",
            "app_id",
            "image_id",
            "user_data",
            "ipxe_chain_url",
            "mdisk_mode",
            "tags",
            "user_scheme",
        ),
        # An OS or app change reinstalls the server and returns a new default_password.
        scrub=_PASSWORD,
    ),
    "vultr.delete_bare_metal": _Route("DELETE", _BARE_METAL),
    "vultr.get_bare_metal_bandwidth": _Route(
        "GET", _BARE_METAL + "/bandwidth", out=("bandwidth",)
    ),
    "vultr.get_bare_metal_user_data": _Route(
        "GET", _BARE_METAL + "/user-data", out=("user_data",)
    ),
    "vultr.list_bare_metal_ipv4": _Route(
        "GET", _BARE_METAL + "/ipv4", out=("ipv4s", "meta"), query=_PAGE
    ),
    "vultr.list_bare_metal_ipv6": _Route(
        "GET", _BARE_METAL + "/ipv6", out=("ipv6s", "meta"), query=_PAGE
    ),
    "vultr.start_bare_metal": _Route("POST", _BARE_METAL + "/start"),
    "vultr.halt_bare_metal": _Route("POST", _BARE_METAL + "/halt"),
    "vultr.reboot_bare_metal": _Route("POST", _BARE_METAL + "/reboot"),
    "vultr.reinstall_bare_metal": _Route(
        "POST",
        _BARE_METAL + "/reinstall",
        out=("bare_metal",),
        body=("hostname",),
        # Reinstall returns a fresh root default_password.
        scrub=_PASSWORD,
    ),
    "vultr.start_bare_metals": _Route(
        "POST",
        "/bare-metals/start",
        body=("baremetal_ids",),
        required=("baremetal_ids",),
    ),
    "vultr.halt_bare_metals": _Route(
        "POST",
        "/bare-metals/halt",
        body=("baremetal_ids",),
        required=("baremetal_ids",),
    ),
    "vultr.reboot_bare_metals": _Route(
        "POST",
        "/bare-metals/reboot",
        body=("baremetal_ids",),
        required=("baremetal_ids",),
    ),
    "vultr.list_bare_metal_upgrades": _Route(
        "GET", _BARE_METAL + "/upgrades", out=("upgrades",), query=("type",)
    ),
    "vultr.list_bare_metal_vpcs": _Route(
        "GET", _BARE_METAL + "/vpcs", out=("vpcs", "meta"), query=_PAGE
    ),
    "vultr.attach_bare_metal_vpc": _Route(
        "POST", _BARE_METAL + "/vpcs/attach", body=("vpc_id",), required=("vpc_id",)
    ),
    "vultr.detach_bare_metal_vpc": _Route(
        "POST", _BARE_METAL + "/vpcs/detach", body=("vpc_id",), required=("vpc_id",)
    ),
    # block storage
    "vultr.get_block": _Route("GET", "/blocks/{block_id}", out=("block",)),
    "vultr.update_block": _Route(
        "PATCH", "/blocks/{block_id}", body=("size_gb", "label")
    ),
    "vultr.delete_block": _Route("DELETE", "/blocks/{block_id}"),
    "vultr.list_block_snapshots": _Route(
        "GET", "/blocks/snapshots", out=("snapshots", "meta"), query=_PAGE
    ),
    "vultr.get_block_snapshot": _Route(
        "GET",
        "/blocks/snapshots/{block_snapshot_id}",
        out=("snapshot",),
        whole_payload=True,
    ),
    "vultr.create_block_snapshot": _Route(
        "POST",
        "/blocks/snapshots",
        out=("snapshot",),
        body=("block_id", "description"),
        required=("block_id",),
        whole_payload=True,
    ),
    "vultr.update_block_snapshot": _Route(
        "PUT",
        "/blocks/snapshots/{block_snapshot_id}",
        body=("description",),
        required=("description",),
    ),
    "vultr.delete_block_snapshot": _Route(
        "DELETE", "/blocks/snapshots/{block_snapshot_id}"
    ),
    # snapshots
    "vultr.get_snapshot": _Route("GET", "/snapshots/{snapshot_id}", out=("snapshot",)),
    "vultr.update_snapshot": _Route(
        "PUT",
        "/snapshots/{snapshot_id}",
        body=("description",),
        required=("description",),
    ),
    "vultr.create_snapshot_from_url": _Route(
        "POST",
        "/snapshots/create-from-url",
        out=("snapshot",),
        body=("url", "description", "uefi"),
        required=("url",),
    ),
    # ssh keys
    "vultr.get_ssh_key": _Route("GET", "/ssh-keys/{ssh_key_id}", out=("ssh_key",)),
    "vultr.update_ssh_key": _Route(
        "PATCH", "/ssh-keys/{ssh_key_id}", body=("name", "ssh_key")
    ),
    # startup scripts
    "vultr.list_startup_scripts": _Route(
        "GET", "/startup-scripts", out=("startup_scripts", "meta"), query=_PAGE
    ),
    "vultr.get_startup_script": _Route(
        "GET", "/startup-scripts/{startup_script_id}", out=("startup_script",)
    ),
    "vultr.create_startup_script": _Route(
        "POST",
        "/startup-scripts",
        out=("startup_script",),
        body=("name", "script", "type"),
        required=("name", "script"),
    ),
    "vultr.update_startup_script": _Route(
        "PATCH",
        "/startup-scripts/{startup_script_id}",
        body=("name", "script", "type"),
    ),
    "vultr.delete_startup_script": _Route(
        "DELETE", "/startup-scripts/{startup_script_id}"
    ),
    # iso
    "vultr.list_isos": _Route("GET", "/iso", out=("isos", "meta"), query=_PAGE),
    "vultr.get_iso": _Route("GET", "/iso/{iso_id}", out=("iso",)),
    "vultr.create_iso": _Route(
        "POST", "/iso", out=("iso",), body=("url",), required=("url",)
    ),
    "vultr.delete_iso": _Route("DELETE", "/iso/{iso_id}"),
    # firewalls
    "vultr.list_firewall_groups": _Route(
        "GET", "/firewalls", out=("firewall_groups", "meta"), query=_PAGE
    ),
    "vultr.get_firewall_group": _Route("GET", _FIREWALL, out=("firewall_group",)),
    "vultr.create_firewall_group": _Route(
        "POST", "/firewalls", out=("firewall_group",), body=("description",)
    ),
    "vultr.update_firewall_group": _Route(
        "PUT", _FIREWALL, body=("description",), required=("description",)
    ),
    "vultr.delete_firewall_group": _Route("DELETE", _FIREWALL),
    "vultr.list_firewall_rules": _Route(
        "GET", _FIREWALL + "/rules", out=("firewall_rules", "meta"), query=_PAGE
    ),
    "vultr.get_firewall_rule": _Route(
        "GET", _FIREWALL + "/rules/{firewall_rule_id}", out=("firewall_rule",)
    ),
    "vultr.create_firewall_rule": _Route(
        "POST",
        _FIREWALL + "/rules",
        out=("firewall_rule",),
        body=(
            "ip_type",
            "protocol",
            "subnet",
            "subnet_size",
            "port",
            "source",
            "notes",
        ),
        required=("ip_type", "protocol", "subnet", "subnet_size"),
    ),
    "vultr.delete_firewall_rule": _Route(
        "DELETE", _FIREWALL + "/rules/{firewall_rule_id}"
    ),
    # reserved ips
    "vultr.list_reserved_ips": _Route(
        "GET", "/reserved-ips", out=("reserved_ips", "meta"), query=_PAGE
    ),
    "vultr.get_reserved_ip": _Route(
        "GET", "/reserved-ips/{reserved_ip_id}", out=("reserved_ip",)
    ),
    "vultr.create_reserved_ip": _Route(
        "POST",
        "/reserved-ips",
        out=("reserved_ip",),
        body=("region", "ip_type", "label"),
        required=("region", "ip_type"),
    ),
    "vultr.update_reserved_ip": _Route(
        "PATCH",
        "/reserved-ips/{reserved_ip_id}",
        out=("reserved_ip",),
        body=("label",),
        required=("label",),
    ),
    "vultr.delete_reserved_ip": _Route("DELETE", "/reserved-ips/{reserved_ip_id}"),
    "vultr.convert_reserved_ip": _Route(
        "POST",
        "/reserved-ips/convert",
        out=("reserved_ip",),
        body=("ip_address", "label"),
        required=("ip_address",),
    ),
    "vultr.attach_reserved_ip": _Route(
        "POST",
        "/reserved-ips/{reserved_ip_id}/attach",
        body=("instance_id",),
        required=("instance_id",),
    ),
    "vultr.detach_reserved_ip": _Route("POST", "/reserved-ips/{reserved_ip_id}/detach"),
    # vpcs
    "vultr.list_vpcs": _Route("GET", "/vpcs", out=("vpcs", "meta"), query=_PAGE),
    "vultr.get_vpc": _Route("GET", "/vpcs/{vpc_id}", out=("vpc",)),
    "vultr.create_vpc": _Route(
        "POST",
        "/vpcs",
        out=("vpc",),
        body=("region", "description", "v4_subnet", "v4_subnet_mask"),
        required=("region",),
    ),
    "vultr.update_vpc": _Route(
        "PUT", "/vpcs/{vpc_id}", body=("description",), required=("description",)
    ),
    "vultr.delete_vpc": _Route("DELETE", "/vpcs/{vpc_id}"),
    "vultr.list_vpc_attachments": _Route(
        "GET", "/vpcs/{vpc_id}/attachments", out=("attachments", "meta"), query=_PAGE
    ),
    # load balancers
    "vultr.list_load_balancers": _Route(
        "GET", "/load-balancers", out=("load_balancers", "meta"), query=_PAGE
    ),
    "vultr.get_load_balancer": _Route("GET", _LB, out=("load_balancer",)),
    "vultr.create_load_balancer": _Route(
        "POST",
        "/load-balancers",
        out=("load_balancer",),
        body=(
            "region",
            "label",
            "instances",
            "nodes",
            "health_check",
            "sticky_session",
            "forwarding_rules",
            "ssl",
            "auto_ssl",
            "ssl_redirect",
            "http2",
            "http3",
            "proxy_protocol",
            "balancing_algorithm",
            "firewall_rules",
            "timeout",
            "vpc",
            "global_regions",
        ),
        required=("region",),
    ),
    "vultr.update_load_balancer": _Route(
        "PATCH",
        _LB,
        body=(
            "label",
            "instances",
            "nodes",
            "health_check",
            "sticky_session",
            "forwarding_rules",
            "ssl",
            "auto_ssl",
            "ssl_redirect",
            "http2",
            "http3",
            "proxy_protocol",
            "balancing_algorithm",
            "firewall_rules",
            "timeout",
            "vpc",
            "global_regions",
        ),
    ),
    "vultr.delete_load_balancer": _Route("DELETE", _LB),
    "vultr.list_load_balancer_forwarding_rules": _Route(
        "GET",
        _LB + "/forwarding-rules",
        out=("forwarding_rules", "meta"),
        query=_PAGE,
    ),
    "vultr.get_load_balancer_forwarding_rule": _Route(
        "GET",
        _LB + "/forwarding-rules/{forwarding_rule_id}",
        out=("forwarding_rule",),
    ),
    "vultr.create_load_balancer_forwarding_rule": _Route(
        "POST",
        _LB + "/forwarding-rules",
        body=("frontend_protocol", "frontend_port", "backend_protocol", "backend_port"),
        required=(
            "frontend_protocol",
            "frontend_port",
            "backend_protocol",
            "backend_port",
        ),
    ),
    "vultr.delete_load_balancer_forwarding_rule": _Route(
        "DELETE", _LB + "/forwarding-rules/{forwarding_rule_id}"
    ),
    "vultr.list_load_balancer_firewall_rules": _Route(
        "GET", _LB + "/firewall-rules", out=("firewall_rules", "meta"), query=_PAGE
    ),
    "vultr.get_load_balancer_firewall_rule": _Route(
        "GET", _LB + "/firewall-rules/{lb_firewall_rule_id}", out=("firewall_rule",)
    ),
    "vultr.create_load_balancer_firewall_rules": _Route(
        "POST",
        _LB + "/firewall-rules",
        body=("firewall_rules",),
        required=("firewall_rules",),
    ),
    "vultr.delete_load_balancer_firewall_rule": _Route(
        "DELETE", _LB + "/firewall-rules/{lb_firewall_rule_id}"
    ),
    "vultr.delete_load_balancer_ssl": _Route("DELETE", _LB + "/ssl"),
    "vultr.delete_load_balancer_auto_ssl": _Route("DELETE", _LB + "/auto_ssl"),
    # dns
    "vultr.get_dns_domain": _Route("GET", "/domains/{domain}", out=("domain",)),
    "vultr.update_dns_domain": _Route(
        "PUT", "/domains/{domain}", body=("dns_sec",), required=("dns_sec",)
    ),
    "vultr.delete_dns_domain": _Route("DELETE", "/domains/{domain}"),
    "vultr.get_dns_soa": _Route("GET", "/domains/{domain}/soa", out=("dns_soa",)),
    "vultr.update_dns_soa": _Route(
        "PATCH", "/domains/{domain}/soa", body=("nsprimary", "email")
    ),
    "vultr.get_dns_dnssec": _Route("GET", "/domains/{domain}/dnssec", out=("dns_sec",)),
    "vultr.get_dns_record": _Route(
        "GET", "/domains/{domain}/records/{record_id}", out=("record",)
    ),
    # kubernetes
    "vultr.get_kubernetes_cluster": _Route("GET", _VKE, out=("vke_cluster",)),
    "vultr.update_kubernetes_cluster": _Route("PUT", _VKE, body=("label", "oidc")),
    "vultr.list_kubernetes_cluster_upgrades": _Route(
        "GET", _VKE + "/available-upgrades", out=("available_upgrades",)
    ),
    "vultr.list_kubernetes_cluster_resources": _Route(
        "GET", _VKE + "/resources", out=("resources",)
    ),
    "vultr.upgrade_kubernetes_cluster": _Route(
        "POST",
        _VKE + "/upgrades",
        body=("upgrade_version",),
        required=("upgrade_version",),
    ),
    "vultr.list_kubernetes_node_pools": _Route(
        "GET", _VKE + "/node-pools", out=("node_pools", "meta"), query=_PAGE
    ),
    "vultr.get_kubernetes_node_pool": _Route("GET", _POOL, out=("node_pool",)),
    "vultr.create_kubernetes_node_pool": _Route(
        "POST",
        _VKE + "/node-pools",
        out=("node_pool",),
        body=(
            "node_quantity",
            "label",
            "plan",
            "tag",
            "min_nodes",
            "max_nodes",
            "auto_scaler",
            "vpc_only",
            "labels",
            "taints",
            "user_data",
        ),
        required=("node_quantity", "label", "plan"),
    ),
    "vultr.update_kubernetes_node_pool": _Route(
        "PATCH",
        _POOL,
        out=("node_pool",),
        body=(
            "node_quantity",
            "tag",
            "min_nodes",
            "max_nodes",
            "auto_scaler",
            "labels",
            "taints",
            "user_data",
        ),
    ),
    "vultr.delete_kubernetes_node_pool": _Route("DELETE", _POOL),
    "vultr.list_kubernetes_nodes": _Route(
        "GET", _POOL + "/nodes", out=("worker_nodes", "meta"), query=_PAGE
    ),
    "vultr.delete_kubernetes_node": _Route("DELETE", _POOL + "/nodes/{node_id}"),
    "vultr.recycle_kubernetes_node": _Route("POST", _POOL + "/nodes/{node_id}/recycle"),
    "vultr.list_kubernetes_node_pool_labels": _Route(
        "GET", _POOL + "/labels", out=("labels",)
    ),
    "vultr.get_kubernetes_node_pool_label": _Route(
        "GET", _POOL + "/labels/{label_id}", out=("label",)
    ),
    "vultr.create_kubernetes_node_pool_label": _Route(
        "POST",
        _POOL + "/labels",
        out=("label",),
        body=("key", "value"),
        required=("key", "value"),
    ),
    "vultr.delete_kubernetes_node_pool_label": _Route(
        "DELETE", _POOL + "/labels/{label_id}"
    ),
    "vultr.list_kubernetes_node_pool_taints": _Route(
        "GET", _POOL + "/taints", out=("taints",)
    ),
    "vultr.get_kubernetes_node_pool_taint": _Route(
        "GET", _POOL + "/taints/{taint_id}", out=("taint",)
    ),
    "vultr.create_kubernetes_node_pool_taint": _Route(
        "POST",
        _POOL + "/taints",
        out=("taint",),
        body=("key", "value", "effect"),
        required=("key", "value", "effect"),
    ),
    "vultr.delete_kubernetes_node_pool_taint": _Route(
        "DELETE", _POOL + "/taints/{taint_id}"
    ),
    # object storage
    "vultr.create_object_storage": _Route(
        "POST",
        "/object-storage",
        out=("object_storage",),
        body=("cluster_id", "tier_id", "label"),
        required=("cluster_id",),
        # The new subscription carries its S3 access and secret keys.
        scrub=_S3_KEYS,
    ),
    "vultr.update_object_storage": _Route(
        "PUT", _OBJ, body=("label",), required=("label",)
    ),
    "vultr.delete_object_storage": _Route("DELETE", _OBJ),
    "vultr.list_object_storage_clusters": _Route(
        "GET", "/object-storage/clusters", out=("clusters", "meta"), query=_PAGE
    ),
    "vultr.list_object_storage_tiers": _Route(
        "GET", "/object-storage/tiers", out=("tiers",)
    ),
    "vultr.list_object_storage_cluster_tiers": _Route(
        "GET", "/object-storage/clusters/{cluster_id}/tiers", out=("tiers",)
    ),
    "vultr.regenerate_object_storage_keys": _Route(
        "POST",
        _OBJ + "/regenerate-keys",
        out=("s3_credentials",),
        # s3_access_key and s3_secret_key are the fresh S3 credentials.
        scrub=_S3_KEYS,
    ),
    "vultr.list_object_storage_buckets": _Route(
        "GET", _OBJ + "/bucket", out=("buckets",)
    ),
    "vultr.create_object_storage_bucket": _Route(
        "POST",
        _OBJ + "/bucket",
        body=("name", "enable_bucket_versioning", "enable_object_lock"),
        required=("name",),
    ),
    "vultr.delete_object_storage_bucket": _Route(
        "DELETE", _OBJ + "/bucket/{bucket_name}"
    ),
    # databases
    "vultr.list_database_plans": _Route(
        "GET",
        "/databases/plans",
        out=("plans", "meta"),
        query=("engine", "nodes", "region"),
    ),
    "vultr.list_databases": _Route(
        "GET",
        "/databases",
        out=("databases", "meta"),
        query=("label", "tag", "region"),
        # Each cluster carries its admin password and Kafka client key and cert.
        scrub=_DB_SECRETS,
    ),
    "vultr.create_database": _Route(
        "POST",
        "/databases",
        out=("database",),
        body=_DB_CREATE,
        required=(
            "database_engine",
            "database_engine_version",
            "region",
            "plan",
            "label",
        ),
        # The new cluster carries its admin password and Kafka client key and cert.
        scrub=_DB_SECRETS,
    ),
    "vultr.get_database": _Route(
        "GET",
        _DB,
        out=("database",),
        # The cluster carries its admin password and Kafka client key and cert.
        scrub=_DB_SECRETS,
    ),
    "vultr.update_database": _Route(
        "PUT",
        _DB,
        out=("database",),
        body=_DB_UPDATE,
        # The cluster carries its admin password and Kafka client key and cert.
        scrub=_DB_SECRETS,
    ),
    "vultr.delete_database": _Route("DELETE", _DB),
    "vultr.get_database_usage": _Route("GET", _DB + "/usage", out=("usage",)),
    "vultr.list_database_users": _Route(
        "GET",
        _DB + "/users",
        out=("users", "meta"),
        # Each user carries its password and Kafka client key and cert.
        scrub=_DB_USER_SECRETS,
    ),
    "vultr.create_database_user": _Route(
        "POST",
        _DB + "/users",
        out=("user",),
        body=("username", "password", "encryption", "permission"),
        required=("username",),
        # password echoes the new (or generated) user password.
        scrub=_DB_USER_SECRETS,
    ),
    "vultr.get_database_user": _Route(
        "GET",
        _DB + "/users/{username}",
        out=("user",),
        # The user carries its password and Kafka client key and cert.
        scrub=_DB_USER_SECRETS,
    ),
    "vultr.update_database_user": _Route(
        "PUT",
        _DB + "/users/{username}",
        out=("user",),
        body=("password",),
        # password echoes the new user password.
        scrub=_DB_USER_SECRETS,
    ),
    "vultr.delete_database_user": _Route("DELETE", _DB + "/users/{username}"),
    "vultr.update_database_user_acl": _Route(
        "PUT",
        _DB + "/users/{username}/access-control",
        out=("user",),
        body=(
            "acl_categories",
            "acl_channels",
            "acl_commands",
            "acl_keys",
            "permission",
        ),
        # The user carries its password and Kafka client key and cert.
        scrub=_DB_USER_SECRETS,
    ),
    "vultr.list_database_dbs": _Route("GET", _DB + "/dbs", out=("dbs", "meta")),
    "vultr.create_database_db": _Route(
        "POST", _DB + "/dbs", out=("db",), body=("name",), required=("name",)
    ),
    "vultr.get_database_db": _Route("GET", _DB + "/dbs/{db_name}", out=("db",)),
    "vultr.delete_database_db": _Route("DELETE", _DB + "/dbs/{db_name}"),
    "vultr.list_database_topics": _Route(
        "GET", _DB + "/topics", out=("topics", "meta")
    ),
    "vultr.create_database_topic": _Route(
        "POST",
        _DB + "/topics",
        out=("topic",),
        body=("name",) + _DB_TOPIC,
        required=("name",) + _DB_TOPIC,
    ),
    "vultr.get_database_topic": _Route(
        "GET", _DB + "/topics/{topic_name}", out=("topic",)
    ),
    "vultr.update_database_topic": _Route(
        "PUT",
        _DB + "/topics/{topic_name}",
        out=("topic",),
        body=_DB_TOPIC,
        required=_DB_TOPIC,
    ),
    "vultr.delete_database_topic": _Route("DELETE", _DB + "/topics/{topic_name}"),
    "vultr.list_database_quotas": _Route(
        "GET", _DB + "/quotas", out=("quotas", "meta")
    ),
    "vultr.create_database_quota": _Route(
        "POST",
        _DB + "/quotas",
        out=("quota",),
        body=("client_id", "user") + _DB_QUOTA,
        required=("client_id", "user") + _DB_QUOTA,
    ),
    "vultr.get_database_quota": _Route(
        "GET", _DB + "/quotas/{client_id}/{username}", out=("quota",)
    ),
    "vultr.update_database_quota": _Route(
        "PUT",
        _DB + "/quotas/{client_id}/{username}",
        out=("quota",),
        body=_DB_QUOTA,
    ),
    "vultr.delete_database_quota": _Route(
        "DELETE", _DB + "/quotas/{client_id}/{username}"
    ),
    "vultr.list_database_maintenance_updates": _Route(
        "GET", _DB + "/maintenance", out=("available_updates",)
    ),
    "vultr.start_database_maintenance": _Route(
        "POST", _DB + "/maintenance", out=("message",)
    ),
    "vultr.list_database_available_connectors": _Route(
        "GET", _DB + "/available-connectors", out=("available_connectors",)
    ),
    "vultr.get_database_connector_schema": _Route(
        "GET",
        _DB + "/available-connectors/{connector_class}/configuration",
        out=("configuration_schema",),
    ),
    "vultr.list_database_connectors": _Route(
        "GET", _DB + "/connectors", out=("connectors", "meta")
    ),
    "vultr.create_database_connector": _Route(
        "POST",
        _DB + "/connectors",
        out=("connector",),
        body=("name", "class", "topics", "config"),
        required=("name", "class", "topics"),
    ),
    "vultr.get_database_connector": _Route(
        "GET", _DB + "/connectors/{connector_name}", out=("connector",)
    ),
    "vultr.update_database_connector": _Route(
        "PUT",
        _DB + "/connectors/{connector_name}",
        out=("connector",),
        body=("topics", "config"),
    ),
    "vultr.delete_database_connector": _Route(
        "DELETE", _DB + "/connectors/{connector_name}"
    ),
    "vultr.get_database_connector_status": _Route(
        "GET", _DB + "/connectors/{connector_name}/status", out=("connector_status",)
    ),
    "vultr.restart_database_connector": _Route(
        "POST", _DB + "/connectors/{connector_name}/restart"
    ),
    "vultr.pause_database_connector": _Route(
        "POST", _DB + "/connectors/{connector_name}/pause"
    ),
    "vultr.resume_database_connector": _Route(
        "POST", _DB + "/connectors/{connector_name}/resume"
    ),
    "vultr.restart_database_connector_task": _Route(
        "POST", _DB + "/connectors/{connector_name}/tasks/{task_id}/restart"
    ),
    "vultr.list_database_alerts": _Route(
        "POST", _DB + "/alerts", out=("alerts",), body=("period",), required=("period",)
    ),
    "vultr.get_database_migration": _Route(
        "GET",
        _DB + "/migration",
        out=("migration",),
        # credentials.password is the source database password.
        scrub=("credentials.password",),
    ),
    "vultr.start_database_migration": _Route(
        "POST",
        _DB + "/migration",
        out=("migration",),
        body=(
            "host",
            "port",
            "username",
            "password",
            "database",
            "ignored_databases",
            "ssl",
        ),
        required=("host", "port", "username", "password", "ssl"),
        # credentials.password echoes the source database password.
        scrub=("credentials.password",),
    ),
    "vultr.detach_database_migration": _Route("DELETE", _DB + "/migration"),
    "vultr.create_database_read_replica": _Route(
        "POST",
        _DB + "/read-replica",
        out=("database",),
        body=("region", "label"),
        required=("region", "label"),
        # The replica carries its admin password and Kafka client key and cert.
        scrub=_DB_SECRETS,
    ),
    "vultr.promote_database_read_replica": _Route(
        "POST", _DB + "/promote-read-replica"
    ),
    "vultr.get_database_backups": _Route(
        "GET", _DB + "/backups", out=("latest_backup", "oldest_backup")
    ),
    "vultr.restore_database_backup": _Route(
        "POST",
        _DB + "/restore",
        out=("database",),
        body=("label", "type", "date", "time"),
        required=("label",),
        # The new cluster carries its admin password and Kafka client key and cert.
        scrub=_DB_SECRETS,
    ),
    "vultr.fork_database": _Route(
        "POST",
        _DB + "/fork",
        out=("database",),
        body=("label", "region", "plan", "type", "date", "time"),
        required=("label", "region", "plan"),
        # The fork carries its admin password and Kafka client key and cert.
        scrub=_DB_SECRETS,
    ),
    "vultr.list_database_connection_pools": _Route(
        "GET",
        _DB + "/connection-pools",
        out=("connections", "connection_pools", "meta"),
    ),
    "vultr.create_database_connection_pool": _Route(
        "POST",
        _DB + "/connection-pools",
        out=("connection_pool",),
        body=("name",) + _DB_POOL,
        required=("name",) + _DB_POOL,
    ),
    "vultr.get_database_connection_pool": _Route(
        "GET", _DB + "/connection-pools/{pool_name}", out=("connection_pool",)
    ),
    "vultr.update_database_connection_pool": _Route(
        "PUT",
        _DB + "/connection-pools/{pool_name}",
        out=("connection_pool",),
        body=_DB_POOL,
    ),
    "vultr.delete_database_connection_pool": _Route(
        "DELETE", _DB + "/connection-pools/{pool_name}"
    ),
    "vultr.get_database_advanced_options": _Route(
        "GET",
        _DB + "/advanced-options",
        out=("configured_options", "available_options"),
    ),
    "vultr.update_database_advanced_options": _Route(
        "PUT",
        _DB + "/advanced-options",
        out=("configured_options", "available_options"),
        required=("options",),
        body_param="options",
    ),
    "vultr.get_database_kafka_rest_options": _Route(
        "GET",
        _DB + "/advanced-options/kafka-rest",
        out=("configured_options", "available_options"),
    ),
    "vultr.update_database_kafka_rest_options": _Route(
        "PUT",
        _DB + "/advanced-options/kafka-rest",
        out=("configured_options", "available_options"),
        required=("options",),
        body_param="options",
    ),
    "vultr.get_database_schema_registry_options": _Route(
        "GET",
        _DB + "/advanced-options/schema-registry",
        out=("configured_options", "available_options"),
    ),
    "vultr.update_database_schema_registry_options": _Route(
        "PUT",
        _DB + "/advanced-options/schema-registry",
        out=("configured_options", "available_options"),
        required=("options",),
        body_param="options",
    ),
    "vultr.get_database_kafka_connect_options": _Route(
        "GET",
        _DB + "/advanced-options/kafka-connect",
        out=("configured_options", "available_options"),
    ),
    "vultr.update_database_kafka_connect_options": _Route(
        "PUT",
        _DB + "/advanced-options/kafka-connect",
        out=("configured_options", "available_options"),
        required=("options",),
        body_param="options",
    ),
    "vultr.list_database_versions": _Route(
        "GET", _DB + "/version-upgrade", out=("available_versions",)
    ),
    "vultr.start_database_version_upgrade": _Route(
        "POST",
        _DB + "/version-upgrade",
        out=("message",),
        body=("version",),
        required=("version",),
    ),
    # vpc nat gateways
    "vultr.list_vpc_nat_gateways": _Route(
        "GET", "/vpcs/{vpc_id}/nat-gateway", out=("nat_gateways", "meta"), query=_PAGE
    ),
    "vultr.create_vpc_nat_gateway": _Route(
        "POST",
        "/vpcs/{vpc_id}/nat-gateway",
        out=("nat_gateway",),
        body=("label", "tag"),
    ),
    "vultr.get_vpc_nat_gateway": _Route("GET", _NAT, out=("nat_gateway",)),
    "vultr.update_vpc_nat_gateway": _Route(
        "PUT", _NAT, out=("nat_gateway",), body=("label", "tag")
    ),
    "vultr.delete_vpc_nat_gateway": _Route("DELETE", _NAT),
    "vultr.list_nat_gateway_firewall_rules": _Route(
        "GET",
        _NAT + "/global/firewall-rules",
        out=("firewall_rules", "meta"),
        query=_PAGE,
    ),
    "vultr.create_nat_gateway_firewall_rule": _Route(
        "POST",
        _NAT + "/global/firewall-rules",
        out=("firewall_rule",),
        body=("protocol", "port", "subnet", "subnet_size", "notes"),
        required=("protocol", "port", "subnet", "subnet_size"),
    ),
    "vultr.get_nat_gateway_firewall_rule": _Route(
        "GET", _NAT + "/global/firewall-rules/{nat_rule_id}", out=("firewall_rule",)
    ),
    "vultr.update_nat_gateway_firewall_rule": _Route(
        "PUT",
        _NAT + "/global/firewall-rules/{nat_rule_id}",
        out=("firewall_rule",),
        body=("notes",),
        required=("notes",),
    ),
    "vultr.delete_nat_gateway_firewall_rule": _Route(
        "DELETE", _NAT + "/global/firewall-rules/{nat_rule_id}"
    ),
    "vultr.list_nat_gateway_port_forwarding_rules": _Route(
        "GET",
        _NAT + "/global/port-forwarding-rules",
        out=("port_forwarding_rules", "meta"),
        query=_PAGE,
    ),
    "vultr.create_nat_gateway_port_forwarding_rule": _Route(
        "POST",
        _NAT + "/global/port-forwarding-rules",
        out=("port_forwarding_rule",),
        body=_NAT_PFR,
        required=("name", "internal_ip", "protocol", "external_port", "internal_port"),
    ),
    "vultr.get_nat_gateway_port_forwarding_rule": _Route(
        "GET",
        _NAT + "/global/port-forwarding-rules/{nat_rule_id}",
        out=("port_forwarding_rule",),
    ),
    "vultr.update_nat_gateway_port_forwarding_rule": _Route(
        "PUT",
        _NAT + "/global/port-forwarding-rules/{nat_rule_id}",
        out=("port_forwarding_rule",),
        body=_NAT_PFR,
    ),
    "vultr.delete_nat_gateway_port_forwarding_rule": _Route(
        "DELETE", _NAT + "/global/port-forwarding-rules/{nat_rule_id}"
    ),
    # cdn
    "vultr.list_cdn_pull_zones": _Route(
        "GET",
        "/cdns/pull-zones",
        out=("pull_zones", "meta"),
        # ssl_cert_key is the zone's custom TLS private key.
        scrub=_CDN_KEY,
    ),
    "vultr.create_cdn_pull_zone": _Route(
        "POST",
        "/cdns/pull-zones",
        out=("pull_zone",),
        body=_CDN_COMMON + ("origin_scheme", "origin_domain"),
        required=("label", "origin_scheme", "origin_domain"),
        # ssl_cert_key echoes the zone's custom TLS private key.
        scrub=_CDN_KEY,
    ),
    "vultr.get_cdn_pull_zone": _Route(
        "GET",
        _PULL,
        out=("pull_zone",),
        # ssl_cert_key is the zone's custom TLS private key.
        scrub=_CDN_KEY,
    ),
    "vultr.update_cdn_pull_zone": _Route(
        "PUT",
        _PULL,
        out=("pull_zone",),
        body=_CDN_COMMON,
        # ssl_cert_key echoes the zone's custom TLS private key.
        scrub=_CDN_KEY,
    ),
    "vultr.delete_cdn_pull_zone": _Route("DELETE", _PULL),
    "vultr.purge_cdn_pull_zone": _Route("GET", _PULL + "/purge"),
    "vultr.list_cdn_push_zones": _Route(
        "GET",
        "/cdns/push-zones",
        out=("push_zones", "meta"),
        # ssl_cert_key is the zone's custom TLS private key.
        scrub=_CDN_KEY,
    ),
    "vultr.create_cdn_push_zone": _Route(
        "POST",
        "/cdns/push-zones",
        out=("push_zone",),
        body=_CDN_COMMON,
        required=("label",),
        # ssl_cert_key echoes the zone's custom TLS private key.
        scrub=_CDN_KEY,
    ),
    "vultr.get_cdn_push_zone": _Route(
        "GET",
        _PUSH,
        out=("push_zone",),
        # ssl_cert_key is the zone's custom TLS private key.
        scrub=_CDN_KEY,
    ),
    "vultr.update_cdn_push_zone": _Route(
        "PUT",
        _PUSH,
        out=("push_zone",),
        body=_CDN_COMMON,
        # ssl_cert_key echoes the zone's custom TLS private key.
        scrub=_CDN_KEY,
    ),
    "vultr.delete_cdn_push_zone": _Route("DELETE", _PUSH),
    "vultr.list_cdn_push_zone_files": _Route(
        "GET", _PUSH + "/files", out=("files", "count", "total_size")
    ),
    "vultr.get_cdn_push_zone_file": _Route(
        "GET", _PUSH + "/files/{file_name}", out=("file",), whole_payload=True
    ),
    "vultr.delete_cdn_push_zone_file": _Route("DELETE", _PUSH + "/files/{file_name}"),
    # container registry
    "vultr.list_registries": _Route(
        "GET",
        "/registries",
        out=("registries", "meta"),
        query=_PAGE,
        # root_user.password is the registry's root login password.
        scrub=_VCR_ROOT,
    ),
    "vultr.create_registry": _Route(
        "POST",
        "/registry",
        out=("registry",),
        body=("name", "public", "region", "plan"),
        required=("name", "public", "region", "plan"),
        # root_user.password is the registry's root login password.
        scrub=_VCR_ROOT,
        whole_payload=True,
    ),
    "vultr.get_registry": _Route(
        "GET",
        _VCR,
        out=("registry",),
        # root_user.password is the registry's root login password.
        scrub=_VCR_ROOT,
        whole_payload=True,
    ),
    "vultr.update_registry": _Route(
        "PUT",
        _VCR,
        out=("registry",),
        body=("public", "plan"),
        # root_user.password is the registry's root login password.
        scrub=_VCR_ROOT,
        whole_payload=True,
    ),
    "vultr.delete_registry": _Route("DELETE", _VCR),
    "vultr.list_registry_repositories": _Route(
        "GET", _VCR + "/repositories", out=("repositories", "meta"), query=_PAGE
    ),
    "vultr.get_registry_repository": _Route(
        "GET", _VCR_REPO, out=("repository",), whole_payload=True
    ),
    "vultr.update_registry_repository": _Route(
        "PUT",
        _VCR_REPO,
        out=("repository",),
        body=("description",),
        required=("description",),
        whole_payload=True,
    ),
    "vultr.delete_registry_repository": _Route("DELETE", _VCR_REPO),
    "vultr.list_registry_artifacts": _Route(
        "GET", _VCR_REPO + "/artifacts", out=("artifacts", "meta"), query=_PAGE
    ),
    "vultr.get_registry_artifact": _Route(
        "GET", _VCR_REPO + "/artifact/{digest}", out=("artifact",), whole_payload=True
    ),
    "vultr.delete_registry_artifact": _Route(
        "DELETE", _VCR_REPO + "/artifact/{digest}"
    ),
    "vultr.list_registry_replications": _Route(
        "GET", _VCR + "/replications", out=("replications", "meta"), query=_PAGE
    ),
    "vultr.create_registry_replication": _Route(
        "POST",
        _VCR + "/replication",
        out=("replication",),
        body=("region",),
        required=("region",),
        whole_payload=True,
    ),
    "vultr.get_registry_replication": _Route(
        "GET",
        _VCR + "/replication/{replication_region}",
        out=("replication",),
        whole_payload=True,
    ),
    "vultr.delete_registry_replication": _Route(
        "DELETE", _VCR + "/replication/{replication_region}"
    ),
    "vultr.update_registry_retention_schedule": _Route(
        "PUT",
        _VCR + "/retention/schedule",
        out=("schedule",),
        body=("cron",),
        required=("cron",),
        whole_payload=True,
    ),
    "vultr.execute_registry_retention": _Route(
        "POST",
        _VCR + "/retention/executions",
        out=("execution",),
        body=("dry_run",),
        whole_payload=True,
    ),
    "vultr.list_registry_retention_rules": _Route(
        "GET",
        _VCR + "/retention/rules",
        out=("retention_rules", "meta"),
        query=_PAGE,
    ),
    "vultr.create_registry_retention_rule": _Route(
        "POST",
        _VCR + "/retention/rules",
        out=("retention_rule",),
        body=(
            "rule_type",
            "count",
            "repository_action",
            "repository_match",
            "tag_action",
            "tag_match",
            "untagged",
        ),
        required=("rule_type",),
        whole_payload=True,
    ),
    "vultr.get_registry_retention_rule": _Route(
        "GET",
        _VCR + "/retention/rules/{retention_rule_id}",
        out=("retention_rule",),
        whole_payload=True,
    ),
    "vultr.update_registry_retention_rule": _Route(
        "PUT",
        _VCR + "/retention/rules/{retention_rule_id}",
        out=("retention_rule",),
        body=("disabled",),
        required=("disabled",),
        whole_payload=True,
    ),
    "vultr.delete_registry_retention_rule": _Route(
        "DELETE", _VCR + "/retention/rules/{retention_rule_id}"
    ),
    "vultr.list_registry_robots": _Route(
        "GET",
        _VCR + "/robots",
        out=("robots", "meta"),
        query=_PAGE,
        # secret is the robot account's registry login secret.
        scrub=_VCR_ROBOT,
    ),
    "vultr.get_registry_robot": _Route(
        "GET",
        _VCR + "/robot/{robot_name}",
        out=("robot",),
        # secret is the robot account's registry login secret.
        scrub=_VCR_ROBOT,
        whole_payload=True,
    ),
    "vultr.update_registry_robot": _Route(
        "PUT",
        _VCR + "/robot/{robot_name}",
        out=("robot",),
        body=("description", "disable", "duration", "access"),
        # secret is the robot account's registry login secret.
        scrub=_VCR_ROBOT,
        whole_payload=True,
    ),
    "vultr.delete_registry_robot": _Route("DELETE", _VCR + "/robot/{robot_name}"),
    "vultr.list_registry_regions": _Route(
        "GET", "/registry/region/list", out=("regions", "meta"), query=_PAGE
    ),
    "vultr.list_registry_plans": _Route("GET", "/registry/plan/list", out=("plans",)),
    # file system storage
    "vultr.list_vfs": _Route("GET", "/vfs", out=("vfs", "meta"), query=_PAGE),
    "vultr.create_vfs": _Route(
        "POST",
        "/vfs",
        out=("vfs",),
        body=("region", "label", "storage_size", "disk_type", "tags"),
        required=("region", "label", "storage_size"),
        whole_payload=True,
    ),
    "vultr.get_vfs": _Route("GET", _VFS, out=("vfs",), whole_payload=True),
    "vultr.update_vfs": _Route(
        "PUT",
        _VFS,
        out=("vfs",),
        body=("label", "storage_size"),
        whole_payload=True,
    ),
    "vultr.delete_vfs": _Route("DELETE", _VFS),
    "vultr.list_vfs_attachments": _Route(
        "GET", _VFS + "/attachments", out=("attachments",)
    ),
    "vultr.attach_vfs": _Route(
        "PUT",
        _VFS + "/attachments/{target_id}",
        out=("attachment",),
        whole_payload=True,
    ),
    "vultr.get_vfs_attachment": _Route(
        "GET",
        _VFS + "/attachments/{target_id}",
        out=("attachment",),
        whole_payload=True,
    ),
    "vultr.detach_vfs": _Route("DELETE", _VFS + "/attachments/{target_id}"),
    # serverless inference
    "vultr.list_inference": _Route(
        "GET",
        "/inference",
        out=("subscriptions",),
        # api_key is the subscription's inference API key.
        scrub=_API_KEY,
    ),
    "vultr.create_inference": _Route(
        "POST",
        "/inference",
        out=("subscription",),
        body=("label",),
        required=("label",),
        # api_key is the new subscription's inference API key.
        scrub=_API_KEY,
    ),
    "vultr.get_inference": _Route(
        "GET",
        _INFERENCE,
        out=("subscription",),
        # api_key is the subscription's inference API key.
        scrub=_API_KEY,
    ),
    "vultr.update_inference": _Route(
        "PATCH",
        _INFERENCE,
        out=("subscription",),
        body=("label",),
        required=("label",),
        # api_key is the subscription's inference API key.
        scrub=_API_KEY,
    ),
    "vultr.delete_inference": _Route("DELETE", _INFERENCE),
    "vultr.get_inference_usage": _Route("GET", _INFERENCE + "/usage", out=("usage",)),
    # users
    "vultr.list_users": _Route(
        "GET",
        "/users",
        out=("users", "meta"),
        query=_PAGE,
        # api_key is each user's personal Vultr API key.
        scrub=_API_KEY,
    ),
    "vultr.create_user": _Route(
        "POST",
        "/users",
        out=("user",),
        body=("email", "name", "password", "api_enabled", "acls", "service_user"),
        required=("email", "name"),
        # api_key is the new user's personal Vultr API key.
        scrub=_API_KEY,
    ),
    "vultr.get_user": _Route(
        "GET",
        "/users/{user_id}",
        out=("user",),
        # api_key is the user's personal Vultr API key.
        scrub=_API_KEY,
    ),
    "vultr.update_user": _Route(
        "PATCH",
        "/users/{user_id}",
        body=("email", "name", "password", "api_enabled", "acls"),
    ),
    "vultr.delete_user": _Route("DELETE", "/users/{user_id}"),
    # organizations and iam
    "vultr.list_organizations": _Route(
        "GET", "/organizations", out=("orgs", "meta"), query=_PAGE
    ),
    "vultr.create_organization": _Route(
        "POST",
        "/organizations",
        out=("organization",),
        body=("name", "type"),
        required=("name",),
        whole_payload=True,
    ),
    "vultr.get_organization": _Route(
        "GET", _ORG, out=("organization",), whole_payload=True
    ),
    "vultr.update_organization": _Route(
        "PUT",
        _ORG,
        out=("organization",),
        body=("name",),
        required=("name",),
        whole_payload=True,
    ),
    "vultr.delete_organization": _Route("DELETE", _ORG),
    "vultr.restore_organization": _Route("PATCH", _ORG + "/restore"),
    "vultr.remove_organization_user": _Route("DELETE", _ORG + "/user/{user_id}"),
    "vultr.suspend_organization_user": _Route("PUT", _ORG + "/user/{user_id}/suspend"),
    "vultr.unsuspend_organization_user": _Route(
        "PUT", _ORG + "/user/{user_id}/unsuspend"
    ),
    "vultr.list_organization_suspended_users": _Route(
        "GET", _ORG + "/suspended-users", out=("users", "meta"), query=_PAGE
    ),
    "vultr.list_invitations": _Route(
        "GET", "/invitation", out=("invites", "meta"), query=_PAGE
    ),
    "vultr.create_invitation": _Route(
        "POST",
        "/invitation",
        out=("invitation",),
        body=("email_invited", "permissions"),
        required=("email_invited",),
        whole_payload=True,
    ),
    "vultr.get_invitation": _Route(
        "GET", "/invitation/{invitation_id}", out=("invitation",), whole_payload=True
    ),
    "vultr.resend_invitation": _Route(
        "POST",
        "/invitation/{invitation_id}/resend",
        out=("invitation",),
        whole_payload=True,
    ),
    "vultr.list_groups": _Route("GET", "/groups", out=("groups", "meta"), query=_PAGE),
    "vultr.create_group": _Route(
        "POST",
        "/groups",
        out=("group",),
        body=("display_name", "description"),
        required=("display_name",),
        whole_payload=True,
    ),
    "vultr.get_group": _Route("GET", _GROUP, out=("group",), whole_payload=True),
    "vultr.update_group": _Route(
        "PUT",
        _GROUP,
        out=("group",),
        body=("display_name", "description"),
        whole_payload=True,
    ),
    "vultr.delete_group": _Route("DELETE", _GROUP),
    "vultr.add_group_member": _Route(
        "POST",
        _GROUP + "/members",
        body=("user_id", "display_name"),
        required=("user_id",),
    ),
    "vultr.remove_group_member": _Route("DELETE", _GROUP + "/members/{user_id}"),
    "vultr.list_group_policies": _Route(
        "GET", _GROUP + "/policies", out=("policies", "meta")
    ),
    "vultr.list_group_roles": _Route(
        "GET", _GROUP + "/roles", out=("roles", "meta"), alias=(("roles", "Roles"),)
    ),
    "vultr.list_roles": _Route("GET", "/roles", out=("roles", "meta"), query=_PAGE),
    "vultr.create_role": _Route(
        "POST",
        "/roles",
        out=("role",),
        body=("name", "description", "role_type", "max_session_duration"),
        required=("name",),
        whole_payload=True,
    ),
    "vultr.get_role": _Route("GET", _ROLE, out=("role",), whole_payload=True),
    "vultr.update_role": _Route(
        "PUT",
        _ROLE,
        out=("role",),
        body=("name", "description", "role_type", "max_session_duration"),
        whole_payload=True,
    ),
    "vultr.delete_role": _Route("DELETE", _ROLE),
    "vultr.restore_role": _Route(
        "PATCH", _ROLE + "/restore", out=("role",), whole_payload=True
    ),
    "vultr.list_policies": _Route(
        "GET", "/policies", out=("policies", "meta"), query=_PAGE
    ),
    "vultr.create_policy": _Route(
        "POST",
        "/policies",
        out=("policy",),
        body=("name", "description", "policy_document"),
        required=("name", "policy_document"),
        whole_payload=True,
    ),
    "vultr.get_policy": _Route("GET", _POLICY, out=("policy",), whole_payload=True),
    "vultr.update_policy": _Route(
        "PUT",
        _POLICY,
        out=("policy",),
        body=("name", "description", "policy_document"),
        whole_payload=True,
    ),
    "vultr.delete_policy": _Route("DELETE", _POLICY),
    "vultr.restore_policy": _Route(
        "PATCH", _POLICY + "/restore", out=("policy",), whole_payload=True
    ),
    "vultr.list_role_policies": _Route(
        "GET", _ROLE + "/policies", out=("policies", "meta"), query=_PAGE
    ),
    "vultr.attach_role_policy": _Route(
        "POST",
        _ROLE + "/policies",
        out=("attachment",),
        body=("policy_id",),
        required=("policy_id",),
        whole_payload=True,
    ),
    "vultr.detach_role_policy": _Route("DELETE", _ROLE + "/policies/{policy_id}"),
    "vultr.list_role_users": _Route(
        "GET", _ROLE + "/users", out=("assignments", "meta"), query=_PAGE
    ),
    "vultr.attach_role_user": _Route(
        "POST", _ROLE + "/users/{user_id}", out=("assignment",), whole_payload=True
    ),
    "vultr.detach_role_user": _Route("DELETE", _ROLE + "/users/{user_id}"),
    "vultr.list_role_groups": _Route(
        "GET", _ROLE + "/groups", out=("assignments", "meta"), query=_PAGE
    ),
    "vultr.attach_role_group": _Route(
        "POST", _ROLE + "/groups/{group_id}", out=("assignment",), whole_payload=True
    ),
    "vultr.detach_role_group": _Route("DELETE", _ROLE + "/groups/{group_id}"),
    "vultr.list_policy_users": _Route(
        "GET", _POLICY + "/users", out=("users", "meta"), query=_PAGE
    ),
    "vultr.attach_policy_user": _Route("POST", _POLICY + "/users/{user_id}"),
    "vultr.detach_policy_user": _Route("DELETE", _POLICY + "/users/{user_id}"),
    "vultr.list_policy_groups": _Route(
        "GET", _POLICY + "/groups", out=("groups", "meta"), query=_PAGE
    ),
    "vultr.attach_policy_group": _Route("POST", _POLICY + "/groups/{group_id}"),
    "vultr.detach_policy_group": _Route("DELETE", _POLICY + "/groups/{group_id}"),
    "vultr.list_role_trusts": _Route(
        "GET", "/role-trusts", out=("role_trusts", "meta"), query=_PAGE
    ),
    "vultr.create_role_trust": _Route(
        "POST",
        "/role-trusts",
        out=("role_trust",),
        body=_TRUST_FIELDS,
        required=("role_id",),
        whole_payload=True,
    ),
    "vultr.get_role_trust": _Route(
        "GET", _TRUST, out=("role_trust",), whole_payload=True
    ),
    "vultr.update_role_trust": _Route(
        "PUT", _TRUST, out=("role_trust",), body=_TRUST_UPDATE, whole_payload=True
    ),
    "vultr.delete_role_trust": _Route("DELETE", _TRUST),
    "vultr.restore_role_trust": _Route(
        "PATCH", _TRUST + "/restore", out=("role_trust",), whole_payload=True
    ),
    "vultr.list_role_trusts_by_role": _Route(
        "GET", "/role-trusts/by-role/{role_id}", out=("role_trusts", "meta")
    ),
    "vultr.list_assumable_role_trusts": _Route(
        "GET", "/role-trusts/assumable/{user_id}", out=("assumable_roles", "meta")
    ),
    "vultr.list_role_sessions": _Route(
        "GET",
        "/assumed-roles/users/{user_id}/sessions",
        out=("sessions", "meta"),
        # session_token is a live bearer credential for the assumed role.
        scrub=("session_token",),
    ),
    "vultr.list_user_groups": _Route(
        "GET", "/users/{user_id}/groups", out=("groups", "meta"), query=_PAGE
    ),
    "vultr.list_user_roles": _Route(
        "GET", "/users/{user_id}/roles", out=("roles", "meta"), query=_PAGE
    ),
    "vultr.list_user_policies": _Route(
        "GET", "/users/{user_id}/policies", out=("policies", "meta"), query=_PAGE
    ),
    "vultr.list_my_groups": _Route(
        "GET", "/users/me/groups", out=("groups", "meta"), query=_PAGE
    ),
    "vultr.list_my_roles": _Route(
        "GET", "/users/me/roles", out=("roles", "meta"), query=_PAGE
    ),
    "vultr.list_my_policies": _Route(
        "GET", "/users/me/policies", out=("policies", "meta"), query=_PAGE
    ),
    # oidc
    "vultr.list_oidc_providers": _Route("GET", "/oidc/provider", out=("providers",)),
    "vultr.create_oidc_provider": _Route(
        "POST", "/oidc/provider", out=("provider",), body=("name",), required=("name",)
    ),
    "vultr.get_oidc_provider": _Route(
        "GET", "/oidc/provider/{oidc_provider_id}", out=("provider",)
    ),
    "vultr.delete_oidc_provider": _Route("DELETE", "/oidc/provider/{oidc_provider_id}"),
    "vultr.get_oidc_configuration": _Route(
        "GET",
        "/oidc/{oidc_provider_id}/.well-known/openid-configuration",
        out=("configuration",),
        whole_payload=True,
    ),
    "vultr.list_oidc_issuers": _Route("GET", "/oidc/issuer", out=("issuers",)),
    "vultr.create_oidc_issuer": _Route(
        "POST",
        "/oidc/issuer",
        out=("issuer",),
        body=("issuer",),
        required=("issuer",),
    ),
    "vultr.get_oidc_issuer": _Route(
        "GET", "/oidc/issuer/{oidc_issuer_id}", out=("issuer",)
    ),
    "vultr.delete_oidc_issuer": _Route("DELETE", "/oidc/issuer/{oidc_issuer_id}"),
}
