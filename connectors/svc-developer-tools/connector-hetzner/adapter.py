"""Hetzner Cloud provider adapter -- pure business logic.

Capability map (mirrors capabilities.CAPABILITIES; ids are hetzner.<name>):
    Servers:        list/get/create/update/delete, power and reset actions,
                    resize, rebuild, rescue, backups, ISO, placement group,
                    network attach, alias IPs, reverse DNS, protection,
                    create_server_image, metrics, actions
    Catalog:        server types, locations, pricing (list_datacenters fails
                    with BAD_REQUEST: Hetzner removed the endpoint)
    Images, ISOs:   list/get/update/delete images, protection, actions; ISOs
    SSH keys:       list/get/create/update/delete
    Volumes:        list/get/create/update/delete, attach, detach, resize,
                    protection, actions
    Networks:       list/get/create/update/delete, routes, subnets, IP range,
                    protection, members, actions
    Firewalls:      list/get/create/update/delete, rules, apply/remove, actions
    Floating IPs:   list/get/create/update/delete, assign, reverse DNS,
                    protection, actions
    Primary IPs:    list/get/create/update/delete, assign, reverse DNS,
                    protection, actions
    Placement:      list/get/create/update/delete placement groups
    Load balancers: list/get/create/update/delete, services, targets,
                    networks, algorithm, type, public interface, reverse DNS,
                    protection, metrics, actions; load balancer types
    Certificates:   list/get/create/update/delete, retry, actions
    DNS:            zones (CRUD, zone file import/export, TTL, nameservers,
                    protection, actions) and RRSets (CRUD, records, TTL,
                    protection)
    Storage Boxes:  boxes, subaccounts, snapshots, snapshot plans, access
                    settings, folders, types, actions (api.hetzner.com)
    Actions:        list_actions, get_action

Notes:
    - Hetzner Cloud is a flat REST API at api.hetzner.cloud/v1 authed via a
      project-scoped bearer token. Capability-level deny is the only
      permissioning lever.
    - Server create / rebuild may return a one-shot ``root_password`` when
      no SSH key is provided. The adapter scrubs that field out before the
      response reaches the agent (the operator can retrieve it from Hetzner
      console). See ``specs/connector-response-scrubbing.md``.
    - Storage Box endpoints live on api.hetzner.com/v1 and accept the same
      project token. Both hosts are fixed; params never change the host and
      every path segment built from params goes through ``_seg``.
    - enable_server_rescue drops the one-shot rescue ``root_password``; zone
      responses drop ``tsig_key`` from primary nameservers; certificate
      create drops any ``private_key`` echo.
    - Not exposed: request_console (websocket plus VNC password) and
      reset_password on servers (the only output is a root password).
    - The shared HTTPClient already maps 401/403 -> INVALID_TOKEN, 404 ->
      NOT_FOUND, 429 -> RATE_LIMITED (retry), 5xx -> UPSTREAM_ERROR (retry).
"""

from typing import Any
from urllib.parse import quote

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    probe_verify,
    scrub,
)

API_BASE = "https://api.hetzner.cloud/v1"
STORAGE_API_BASE = "https://api.hetzner.com/v1"


class HetznerAdapter:
    def __init__(self) -> None:
        self._http_factory = lambda session=None, base_url=API_BASE: HTTPClient(
            base_url=base_url, session=session
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # servers
            "hetzner.list_servers": self._list_servers,
            "hetzner.get_server": self._get_server,
            "hetzner.create_server": self._create_server,
            "hetzner.delete_server": self._delete_server,
            "hetzner.power_on_server": self._power_on_server,
            "hetzner.power_off_server": self._power_off_server,
            "hetzner.reboot_server": self._reboot_server,
            "hetzner.reset_server": self._reset_server,
            "hetzner.shutdown_server": self._shutdown_server,
            "hetzner.resize_server": self._resize_server,
            "hetzner.rebuild_server": self._rebuild_server,
            # catalog
            "hetzner.list_server_types": self._list_server_types,
            "hetzner.list_locations": self._list_locations,
            "hetzner.list_datacenters": self._list_datacenters,
            "hetzner.list_images": self._list_images,
            # ssh keys
            "hetzner.list_ssh_keys": self._list_ssh_keys,
            "hetzner.create_ssh_key": self._create_ssh_key,
            "hetzner.delete_ssh_key": self._delete_ssh_key,
            # volumes
            "hetzner.list_volumes": self._list_volumes,
            "hetzner.create_volume": self._create_volume,
            "hetzner.attach_volume": self._attach_volume,
            "hetzner.detach_volume": self._detach_volume,
            "hetzner.delete_volume": self._delete_volume,
            # networks
            "hetzner.list_networks": self._list_networks,
            "hetzner.create_network": self._create_network,
            "hetzner.delete_network": self._delete_network,
            # firewalls
            "hetzner.list_firewalls": self._list_firewalls,
            "hetzner.create_firewall": self._create_firewall,
            "hetzner.set_firewall_rules": self._set_firewall_rules,
            "hetzner.apply_firewall_to_resources": self._apply_firewall_to_resources,
            "hetzner.remove_firewall_from_resources": self._remove_firewall_from_resources,
            # floating ips
            "hetzner.list_floating_ips": self._list_floating_ips,
            "hetzner.create_floating_ip": self._create_floating_ip,
            "hetzner.assign_floating_ip": self._assign_floating_ip,
            "hetzner.unassign_floating_ip": self._unassign_floating_ip,
            # load balancers
            "hetzner.list_load_balancers": self._list_load_balancers,
            "hetzner.create_load_balancer": self._create_load_balancer,
            # actions
            "hetzner.list_actions": self._list_actions,
            "hetzner.get_action": self._get_action,
            # servers (extended)
            "hetzner.update_server": self._update_server,
            "hetzner.list_server_actions": self._list_server_actions,
            "hetzner.add_server_to_placement_group": self._add_server_to_placement_group,
            "hetzner.remove_server_from_placement_group": self._remove_server_from_placement_group,
            "hetzner.attach_iso_to_server": self._attach_iso_to_server,
            "hetzner.detach_iso_from_server": self._detach_iso_from_server,
            "hetzner.attach_server_to_network": self._attach_server_to_network,
            "hetzner.detach_server_from_network": self._detach_server_from_network,
            "hetzner.change_server_alias_ips": self._change_server_alias_ips,
            "hetzner.change_server_dns_ptr": self._change_server_dns_ptr,
            "hetzner.change_server_protection": self._change_server_protection,
            "hetzner.create_server_image": self._create_server_image,
            "hetzner.enable_server_backup": self._enable_server_backup,
            "hetzner.disable_server_backup": self._disable_server_backup,
            "hetzner.enable_server_rescue": self._enable_server_rescue,
            "hetzner.disable_server_rescue": self._disable_server_rescue,
            "hetzner.get_server_metrics": self._get_server_metrics,
            # catalog (extended)
            "hetzner.get_server_type": self._get_server_type,
            "hetzner.get_location": self._get_location,
            "hetzner.get_pricing": self._get_pricing,
            # images
            "hetzner.get_image": self._get_image,
            "hetzner.update_image": self._update_image,
            "hetzner.delete_image": self._delete_image,
            "hetzner.change_image_protection": self._change_image_protection,
            "hetzner.list_image_actions": self._list_image_actions,
            # isos
            "hetzner.list_isos": self._list_isos,
            "hetzner.get_iso": self._get_iso,
            # ssh keys (extended)
            "hetzner.get_ssh_key": self._get_ssh_key,
            "hetzner.update_ssh_key": self._update_ssh_key,
            # volumes (extended)
            "hetzner.get_volume": self._get_volume,
            "hetzner.update_volume": self._update_volume,
            "hetzner.resize_volume": self._resize_volume,
            "hetzner.change_volume_protection": self._change_volume_protection,
            "hetzner.list_volume_actions": self._list_volume_actions,
            # networks (extended)
            "hetzner.get_network": self._get_network,
            "hetzner.update_network": self._update_network,
            "hetzner.add_network_route": self._add_network_route,
            "hetzner.delete_network_route": self._delete_network_route,
            "hetzner.add_network_subnet": self._add_network_subnet,
            "hetzner.delete_network_subnet": self._delete_network_subnet,
            "hetzner.change_network_ip_range": self._change_network_ip_range,
            "hetzner.change_network_protection": self._change_network_protection,
            "hetzner.list_network_members": self._list_network_members,
            "hetzner.list_network_actions": self._list_network_actions,
            # firewalls (extended)
            "hetzner.get_firewall": self._get_firewall,
            "hetzner.update_firewall": self._update_firewall,
            "hetzner.delete_firewall": self._delete_firewall,
            "hetzner.list_firewall_actions": self._list_firewall_actions,
            # floating ips (extended)
            "hetzner.get_floating_ip": self._get_floating_ip,
            "hetzner.update_floating_ip": self._update_floating_ip,
            "hetzner.delete_floating_ip": self._delete_floating_ip,
            "hetzner.change_floating_ip_dns_ptr": self._change_floating_ip_dns_ptr,
            "hetzner.change_floating_ip_protection": self._change_floating_ip_protection,
            "hetzner.list_floating_ip_actions": self._list_floating_ip_actions,
            # primary ips
            "hetzner.list_primary_ips": self._list_primary_ips,
            "hetzner.get_primary_ip": self._get_primary_ip,
            "hetzner.create_primary_ip": self._create_primary_ip,
            "hetzner.update_primary_ip": self._update_primary_ip,
            "hetzner.delete_primary_ip": self._delete_primary_ip,
            "hetzner.assign_primary_ip": self._assign_primary_ip,
            "hetzner.unassign_primary_ip": self._unassign_primary_ip,
            "hetzner.change_primary_ip_dns_ptr": self._change_primary_ip_dns_ptr,
            "hetzner.change_primary_ip_protection": self._change_primary_ip_protection,
            "hetzner.list_primary_ip_actions": self._list_primary_ip_actions,
            # placement groups
            "hetzner.list_placement_groups": self._list_placement_groups,
            "hetzner.get_placement_group": self._get_placement_group,
            "hetzner.create_placement_group": self._create_placement_group,
            "hetzner.update_placement_group": self._update_placement_group,
            "hetzner.delete_placement_group": self._delete_placement_group,
            # load balancers (extended)
            "hetzner.get_load_balancer": self._get_load_balancer,
            "hetzner.update_load_balancer": self._update_load_balancer,
            "hetzner.delete_load_balancer": self._delete_load_balancer,
            "hetzner.add_load_balancer_service": self._add_load_balancer_service,
            "hetzner.update_load_balancer_service": self._update_load_balancer_service,
            "hetzner.delete_load_balancer_service": self._delete_load_balancer_service,
            "hetzner.add_load_balancer_target": self._add_load_balancer_target,
            "hetzner.remove_load_balancer_target": self._remove_load_balancer_target,
            "hetzner.attach_load_balancer_to_network": self._attach_load_balancer_to_network,
            "hetzner.detach_load_balancer_from_network": self._detach_load_balancer_from_network,
            "hetzner.change_load_balancer_algorithm": self._change_load_balancer_algorithm,
            "hetzner.change_load_balancer_dns_ptr": self._change_load_balancer_dns_ptr,
            "hetzner.change_load_balancer_protection": self._change_load_balancer_protection,
            "hetzner.change_load_balancer_type": self._change_load_balancer_type,
            "hetzner.enable_load_balancer_public_interface": self._enable_load_balancer_public_interface,
            "hetzner.disable_load_balancer_public_interface": self._disable_load_balancer_public_interface,
            "hetzner.get_load_balancer_metrics": self._get_load_balancer_metrics,
            "hetzner.list_load_balancer_actions": self._list_load_balancer_actions,
            "hetzner.list_load_balancer_types": self._list_load_balancer_types,
            "hetzner.get_load_balancer_type": self._get_load_balancer_type,
            # certificates
            "hetzner.list_certificates": self._list_certificates,
            "hetzner.get_certificate": self._get_certificate,
            "hetzner.create_certificate": self._create_certificate,
            "hetzner.update_certificate": self._update_certificate,
            "hetzner.delete_certificate": self._delete_certificate,
            "hetzner.retry_certificate": self._retry_certificate,
            "hetzner.list_certificate_actions": self._list_certificate_actions,
            # dns zones
            "hetzner.list_zones": self._list_zones,
            "hetzner.get_zone": self._get_zone,
            "hetzner.create_zone": self._create_zone,
            "hetzner.update_zone": self._update_zone,
            "hetzner.delete_zone": self._delete_zone,
            "hetzner.export_zone_file": self._export_zone_file,
            "hetzner.import_zone_file": self._import_zone_file,
            "hetzner.change_zone_primary_nameservers": self._change_zone_primary_nameservers,
            "hetzner.change_zone_protection": self._change_zone_protection,
            "hetzner.change_zone_ttl": self._change_zone_ttl,
            "hetzner.list_zone_actions": self._list_zone_actions,
            # dns rrsets
            "hetzner.list_zone_rrsets": self._list_zone_rrsets,
            "hetzner.get_zone_rrset": self._get_zone_rrset,
            "hetzner.create_zone_rrset": self._create_zone_rrset,
            "hetzner.update_zone_rrset": self._update_zone_rrset,
            "hetzner.delete_zone_rrset": self._delete_zone_rrset,
            "hetzner.change_zone_rrset_protection": self._change_zone_rrset_protection,
            "hetzner.change_zone_rrset_ttl": self._change_zone_rrset_ttl,
            "hetzner.set_zone_rrset_records": self._set_zone_rrset_records,
            "hetzner.add_zone_rrset_records": self._add_zone_rrset_records,
            "hetzner.remove_zone_rrset_records": self._remove_zone_rrset_records,
            "hetzner.update_zone_rrset_records": self._update_zone_rrset_records,
            # storage boxes
            "hetzner.list_storage_boxes": self._list_storage_boxes,
            "hetzner.get_storage_box": self._get_storage_box,
            "hetzner.create_storage_box": self._create_storage_box,
            "hetzner.update_storage_box": self._update_storage_box,
            "hetzner.delete_storage_box": self._delete_storage_box,
            "hetzner.list_storage_box_folders": self._list_storage_box_folders,
            "hetzner.list_storage_box_actions": self._list_storage_box_actions,
            "hetzner.get_storage_box_action": self._get_storage_box_action,
            "hetzner.change_storage_box_protection": self._change_storage_box_protection,
            "hetzner.change_storage_box_type": self._change_storage_box_type,
            "hetzner.reset_storage_box_password": self._reset_storage_box_password,
            "hetzner.update_storage_box_access_settings": self._update_storage_box_access_settings,
            "hetzner.rollback_storage_box_snapshot": self._rollback_storage_box_snapshot,
            "hetzner.enable_storage_box_snapshot_plan": self._enable_storage_box_snapshot_plan,
            "hetzner.disable_storage_box_snapshot_plan": self._disable_storage_box_snapshot_plan,
            "hetzner.list_storage_box_subaccounts": self._list_storage_box_subaccounts,
            "hetzner.get_storage_box_subaccount": self._get_storage_box_subaccount,
            "hetzner.create_storage_box_subaccount": self._create_storage_box_subaccount,
            "hetzner.update_storage_box_subaccount": self._update_storage_box_subaccount,
            "hetzner.delete_storage_box_subaccount": self._delete_storage_box_subaccount,
            "hetzner.change_storage_box_subaccount_home_directory": self._change_storage_box_subaccount_home_directory,
            "hetzner.reset_storage_box_subaccount_password": self._reset_storage_box_subaccount_password,
            "hetzner.update_storage_box_subaccount_access_settings": self._update_storage_box_subaccount_access_settings,
            "hetzner.list_storage_box_snapshots": self._list_storage_box_snapshots,
            "hetzner.get_storage_box_snapshot": self._get_storage_box_snapshot,
            "hetzner.create_storage_box_snapshot": self._create_storage_box_snapshot,
            "hetzner.update_storage_box_snapshot": self._update_storage_box_snapshot,
            "hetzner.delete_storage_box_snapshot": self._delete_storage_box_snapshot,
            "hetzner.list_storage_box_types": self._list_storage_box_types,
            "hetzner.get_storage_box_type": self._get_storage_box_type,
        }
        handler = handlers.get(capability)
        if not handler:
            raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")
        return handler(params, credentials)

    def verify(self, credentials: dict) -> dict:
        return probe_verify(
            self, "hetzner.list_servers", credentials, params={"per_page": 1}
        )

    # ---- request plumbing --------------------------------------------------

    def _client(self, credentials: dict, base_url: str = API_BASE) -> HTTPClient:
        token = credentials.get("api_token") or credentials.get("access_token")
        if not token:
            raise ExecutionError(BAD_REQUEST, "missing api_token in credentials")
        http = self._http_factory(base_url=base_url)
        http.default_headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        return http

    def _list_resource(
        self,
        params: dict,
        credentials: dict,
        path: str,
        key: str,
        query_keys: tuple[str, ...],
        base_url: str = API_BASE,
    ) -> dict:
        query = _pick(params, query_keys)
        payload = _json(self._client(credentials, base_url).get(path, params=query))
        return {key: payload.get(key, []), "meta": payload.get("meta", {})}

    def _get_resource(
        self, credentials: dict, path: str, key: str, base_url: str = API_BASE
    ) -> dict:
        payload = _json(self._client(credentials, base_url).get(path))
        return {key: payload.get(key) or {}}

    def _write(
        self,
        credentials: dict,
        method: str,
        path: str,
        body: dict | None,
        keys: tuple[str, ...],
        base_url: str = API_BASE,
    ) -> dict:
        client = self._client(credentials, base_url)
        if body is None:
            payload = _json(client.request(method, path))
        else:
            payload = _json(client.request(method, path, json=body))
        return _shape(payload, keys)

    def _post_action(
        self,
        params: dict,
        credentials: dict,
        resource_path: str,
        verb: str,
        body_keys: tuple[str, ...] = (),
        required: tuple[str, ...] = (),
        base_url: str = API_BASE,
    ) -> dict:
        for field in required:
            _required(params, field)
        return self._write(
            credentials,
            "POST",
            f"{resource_path}/actions/{verb}",
            _pick(params, body_keys),
            ("action",),
            base_url,
        )

    def _list_resource_actions(
        self,
        params: dict,
        credentials: dict,
        collection: str,
        id_param: str,
        base_url: str = API_BASE,
    ) -> dict:
        query_keys: tuple[str, ...] = ("sort", "status", "page", "per_page")
        if params.get(id_param) in (None, ""):
            path = f"/{collection}/actions"
            query_keys = ("id", *query_keys)
        else:
            path = f"/{collection}/{_seg(params[id_param])}/actions"
        return self._list_resource(
            params, credentials, path, "actions", query_keys, base_url
        )

    # ---- servers -----------------------------------------------------------

    def _list_servers(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            ("name", "label_selector", "status", "sort", "page", "per_page"),
        )
        payload = _json(self._client(credentials).get("/servers", params=query))
        return {
            "servers": payload.get("servers", []),
            "meta": payload.get("meta", {}),
        }

    def _get_server(self, params: dict, credentials: dict) -> dict:
        server_id = _required(params, "server_id")
        payload = _json(self._client(credentials).get(f"/servers/{_seg(server_id)}"))
        return {"server": payload.get("server") or {}}

    def _create_server(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "server_type", "image"):
            _required(params, field)
        body = _pick(
            params,
            (
                "name",
                "server_type",
                "image",
                "location",
                "ssh_keys",
                "user_data",
                "start_after_create",
                "labels",
                "firewalls",
                "networks",
                "volumes",
                "placement_group",
                "public_net",
                "automount",
            ),
        )
        payload = _json(self._client(credentials).post("/servers", json=body))
        # Drop the one-shot root_password so agents cannot exfiltrate it.
        return scrub.drop(payload, ["root_password"])

    def _delete_server(self, params: dict, credentials: dict) -> dict:
        server_id = _required(params, "server_id")
        payload = _json(self._client(credentials).delete(f"/servers/{_seg(server_id)}"))
        return {"action": payload.get("action") or {}}

    def _power_on_server(self, params: dict, credentials: dict) -> dict:
        return self._server_action(params, credentials, "poweron")

    def _power_off_server(self, params: dict, credentials: dict) -> dict:
        return self._server_action(params, credentials, "poweroff")

    def _reboot_server(self, params: dict, credentials: dict) -> dict:
        return self._server_action(params, credentials, "reboot")

    def _reset_server(self, params: dict, credentials: dict) -> dict:
        return self._server_action(params, credentials, "reset")

    def _shutdown_server(self, params: dict, credentials: dict) -> dict:
        return self._server_action(params, credentials, "shutdown")

    def _server_action(self, params: dict, credentials: dict, verb: str) -> dict:
        server_id = _required(params, "server_id")
        payload = _json(
            self._client(credentials).post(
                f"/servers/{_seg(server_id)}/actions/{verb}", json={}
            )
        )
        return {"action": payload.get("action") or {}}

    def _resize_server(self, params: dict, credentials: dict) -> dict:
        server_id = _required(params, "server_id")
        _required(params, "server_type")
        body = _pick(params, ("server_type", "upgrade_disk"))
        payload = _json(
            self._client(credentials).post(
                f"/servers/{_seg(server_id)}/actions/change_type", json=body
            )
        )
        return {"action": payload.get("action") or {}}

    def _rebuild_server(self, params: dict, credentials: dict) -> dict:
        server_id = _required(params, "server_id")
        _required(params, "image")
        body = _pick(params, ("image", "user_data"))
        payload = _json(
            self._client(credentials).post(
                f"/servers/{_seg(server_id)}/actions/rebuild", json=body
            )
        )
        # Drop the one-shot root_password so agents cannot exfiltrate it.
        return scrub.drop(payload, ["root_password"])

    # ---- catalog -----------------------------------------------------------

    def _list_server_types(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("name", "page", "per_page"))
        payload = _json(self._client(credentials).get("/server_types", params=query))
        return {
            "server_types": payload.get("server_types", []),
            "meta": payload.get("meta", {}),
        }

    def _list_locations(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("name", "sort", "page", "per_page"))
        payload = _json(self._client(credentials).get("/locations", params=query))
        return {
            "locations": payload.get("locations", []),
            "meta": payload.get("meta", {}),
        }

    def _list_datacenters(self, params: dict, credentials: dict) -> dict:
        raise ExecutionError(
            BAD_REQUEST,
            "Hetzner removed GET /datacenters; use hetzner.list_locations and the "
            "locations field of hetzner.list_server_types instead",
        )

    def _list_images(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            (
                "type",
                "name",
                "label_selector",
                "sort",
                "status",
                "bound_to",
                "include_deprecated",
                "architecture",
                "page",
                "per_page",
            ),
        )
        payload = _json(self._client(credentials).get("/images", params=query))
        return {
            "images": payload.get("images", []),
            "meta": payload.get("meta", {}),
        }

    # ---- ssh keys ----------------------------------------------------------

    def _list_ssh_keys(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            ("name", "fingerprint", "label_selector", "sort", "page", "per_page"),
        )
        payload = _json(self._client(credentials).get("/ssh_keys", params=query))
        return {
            "ssh_keys": payload.get("ssh_keys", []),
            "meta": payload.get("meta", {}),
        }

    def _create_ssh_key(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "public_key"):
            _required(params, field)
        body = _pick(params, ("name", "public_key", "labels"))
        payload = _json(self._client(credentials).post("/ssh_keys", json=body))
        return {"ssh_key": payload.get("ssh_key") or {}}

    def _delete_ssh_key(self, params: dict, credentials: dict) -> dict:
        ssh_key_id = _required(params, "ssh_key_id")
        self._client(credentials).delete(f"/ssh_keys/{_seg(ssh_key_id)}")
        return {"deleted": True, "ssh_key_id": ssh_key_id}

    # ---- volumes -----------------------------------------------------------

    def _list_volumes(self, params: dict, credentials: dict) -> dict:
        query = _pick(
            params,
            ("name", "label_selector", "status", "page", "per_page"),
        )
        payload = _json(self._client(credentials).get("/volumes", params=query))
        return {
            "volumes": payload.get("volumes", []),
            "meta": payload.get("meta", {}),
        }

    def _create_volume(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "size"):
            _required(params, field)
        body = _pick(
            params, ("name", "size", "location", "automount", "format", "labels")
        )
        if params.get("server") is not None:
            body["assignee"] = _server_assignee(params["server"])
        payload = _json(self._client(credentials).post("/volumes", json=body))
        return {
            "volume": payload.get("volume") or {},
            "action": payload.get("action") or {},
        }

    def _attach_volume(self, params: dict, credentials: dict) -> dict:
        volume_id = _required(params, "volume_id")
        server = _required(params, "server")
        body = {"assignee": _server_assignee(server), **_pick(params, ("automount",))}
        payload = _json(
            self._client(credentials).post(
                f"/volumes/{_seg(volume_id)}/actions/attach", json=body
            )
        )
        return {"action": payload.get("action") or {}}

    def _detach_volume(self, params: dict, credentials: dict) -> dict:
        volume_id = _required(params, "volume_id")
        payload = _json(
            self._client(credentials).post(
                f"/volumes/{_seg(volume_id)}/actions/detach", json={}
            )
        )
        return {"action": payload.get("action") or {}}

    def _delete_volume(self, params: dict, credentials: dict) -> dict:
        volume_id = _required(params, "volume_id")
        self._client(credentials).delete(f"/volumes/{_seg(volume_id)}")
        return {"deleted": True, "volume_id": volume_id}

    # ---- networks ----------------------------------------------------------

    def _list_networks(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("name", "label_selector", "page", "per_page"))
        payload = _json(self._client(credentials).get("/networks", params=query))
        return {
            "networks": payload.get("networks", []),
            "meta": payload.get("meta", {}),
        }

    def _create_network(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "ip_range"):
            _required(params, field)
        body = _pick(params, ("name", "ip_range", "subnets", "labels"))
        payload = _json(self._client(credentials).post("/networks", json=body))
        return {"network": payload.get("network") or {}}

    def _delete_network(self, params: dict, credentials: dict) -> dict:
        network_id = _required(params, "network_id")
        self._client(credentials).delete(f"/networks/{_seg(network_id)}")
        return {"deleted": True, "network_id": network_id}

    # ---- firewalls ---------------------------------------------------------

    def _list_firewalls(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("name", "label_selector", "page", "per_page"))
        payload = _json(self._client(credentials).get("/firewalls", params=query))
        return {
            "firewalls": payload.get("firewalls", []),
            "meta": payload.get("meta", {}),
        }

    def _create_firewall(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        body = _pick(params, ("name", "rules", "apply_to", "labels"))
        payload = _json(self._client(credentials).post("/firewalls", json=body))
        return {
            "firewall": payload.get("firewall") or {},
            "actions": payload.get("actions", []),
        }

    def _set_firewall_rules(self, params: dict, credentials: dict) -> dict:
        firewall_id = _required(params, "firewall_id")
        _required(params, "rules")
        body = _pick(params, ("rules",))
        payload = _json(
            self._client(credentials).post(
                f"/firewalls/{_seg(firewall_id)}/actions/set_rules", json=body
            )
        )
        return {"actions": payload.get("actions", [])}

    def _apply_firewall_to_resources(self, params: dict, credentials: dict) -> dict:
        firewall_id = _required(params, "firewall_id")
        _required(params, "apply_to")
        body = _pick(params, ("apply_to",))
        payload = _json(
            self._client(credentials).post(
                f"/firewalls/{_seg(firewall_id)}/actions/apply_to_resources", json=body
            )
        )
        return {"actions": payload.get("actions", [])}

    def _remove_firewall_from_resources(self, params: dict, credentials: dict) -> dict:
        firewall_id = _required(params, "firewall_id")
        _required(params, "apply_to")
        # Hetzner names the inverse field `remove_from`; accept either spelling.
        remove_from = params.get("remove_from") or params["apply_to"]
        body = {"remove_from": remove_from}
        payload = _json(
            self._client(credentials).post(
                f"/firewalls/{_seg(firewall_id)}/actions/remove_from_resources",
                json=body,
            )
        )
        return {"actions": payload.get("actions", [])}

    # ---- floating ips ------------------------------------------------------

    def _list_floating_ips(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("name", "label_selector", "sort", "page", "per_page"))
        payload = _json(self._client(credentials).get("/floating_ips", params=query))
        return {
            "floating_ips": payload.get("floating_ips", []),
            "meta": payload.get("meta", {}),
        }

    def _create_floating_ip(self, params: dict, credentials: dict) -> dict:
        _required(params, "type")
        body = _pick(
            params,
            ("type", "home_location", "server", "name", "description", "labels"),
        )
        payload = _json(self._client(credentials).post("/floating_ips", json=body))
        return {
            "floating_ip": payload.get("floating_ip") or {},
            "action": payload.get("action") or {},
        }

    def _assign_floating_ip(self, params: dict, credentials: dict) -> dict:
        floating_ip_id = _required(params, "floating_ip_id")
        _required(params, "server")
        body = _pick(params, ("server",))
        payload = _json(
            self._client(credentials).post(
                f"/floating_ips/{_seg(floating_ip_id)}/actions/assign", json=body
            )
        )
        return {"action": payload.get("action") or {}}

    def _unassign_floating_ip(self, params: dict, credentials: dict) -> dict:
        floating_ip_id = _required(params, "floating_ip_id")
        payload = _json(
            self._client(credentials).post(
                f"/floating_ips/{_seg(floating_ip_id)}/actions/unassign", json={}
            )
        )
        return {"action": payload.get("action") or {}}

    # ---- load balancers ----------------------------------------------------

    def _list_load_balancers(self, params: dict, credentials: dict) -> dict:
        query = _pick(params, ("name", "label_selector", "sort", "page", "per_page"))
        payload = _json(self._client(credentials).get("/load_balancers", params=query))
        return {
            "load_balancers": payload.get("load_balancers", []),
            "meta": payload.get("meta", {}),
        }

    def _create_load_balancer(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "load_balancer_type"):
            _required(params, field)
        body = _pick(
            params,
            (
                "name",
                "load_balancer_type",
                "location",
                "network_zone",
                "algorithm",
                "services",
                "targets",
                "labels",
                "network",
                "public_interface",
                "public_net",
            ),
        )
        payload = _json(self._client(credentials).post("/load_balancers", json=body))
        return {
            "load_balancer": payload.get("load_balancer") or {},
            "action": payload.get("action") or {},
        }

    # ---- actions -----------------------------------------------------------

    def _list_actions(self, params: dict, credentials: dict) -> dict:
        query = {"id": _required(params, "id")}
        payload = _json(self._client(credentials).get("/actions", params=query))
        return {
            "actions": payload.get("actions", []),
            "meta": payload.get("meta", {}),
        }

    def _get_action(self, params: dict, credentials: dict) -> dict:
        action_id = _required(params, "action_id")
        payload = _json(self._client(credentials).get(f"/actions/{_seg(action_id)}"))
        return {"action": payload.get("action") or {}}

    # ---- servers (extended) ------------------------------------------------

    def _update_server(self, params: dict, credentials: dict) -> dict:
        server_id = _required(params, "server_id")
        body = _pick(params, ("name", "labels"))
        return self._write(
            credentials, "PUT", f"/servers/{_seg(server_id)}", body, ("server",)
        )

    def _list_server_actions(self, params: dict, credentials: dict) -> dict:
        return self._list_resource_actions(params, credentials, "servers", "server_id")

    def _server_path(self, params: dict) -> str:
        return f"/servers/{_seg(_required(params, 'server_id'))}"

    def _add_server_to_placement_group(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._server_path(params),
            "add_to_placement_group",
            ("placement_group",),
            ("placement_group",),
        )

    def _remove_server_from_placement_group(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._post_action(
            params,
            credentials,
            self._server_path(params),
            "remove_from_placement_group",
        )

    def _attach_iso_to_server(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._server_path(params),
            "attach_iso",
            ("iso",),
            ("iso",),
        )

    def _detach_iso_from_server(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params, credentials, self._server_path(params), "detach_iso"
        )

    def _attach_server_to_network(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._server_path(params),
            "attach_to_network",
            ("network", "ip", "alias_ips", "ip_range"),
            ("network",),
        )

    def _detach_server_from_network(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._server_path(params),
            "detach_from_network",
            ("network",),
            ("network",),
        )

    def _change_server_alias_ips(self, params: dict, credentials: dict) -> dict:
        path = self._server_path(params)
        _required(params, "network")
        if "alias_ips" not in params or params["alias_ips"] is None:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: alias_ips")
        return self._post_action(
            params, credentials, path, "change_alias_ips", ("network", "alias_ips")
        )

    def _change_server_dns_ptr(self, params: dict, credentials: dict) -> dict:
        return self._change_dns_ptr(params, credentials, self._server_path(params))

    def _change_server_protection(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._server_path(params),
            "change_protection",
            ("delete", "rebuild"),
        )

    def _create_server_image(self, params: dict, credentials: dict) -> dict:
        path = self._server_path(params)
        body = _pick(params, ("description", "type", "labels"))
        return self._write(
            credentials,
            "POST",
            f"{path}/actions/create_image",
            body,
            ("image", "action"),
        )

    def _enable_server_backup(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params, credentials, self._server_path(params), "enable_backup"
        )

    def _disable_server_backup(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params, credentials, self._server_path(params), "disable_backup"
        )

    def _enable_server_rescue(self, params: dict, credentials: dict) -> dict:
        path = self._server_path(params)
        body = _pick(params, ("type", "ssh_keys"))
        payload = _json(
            self._client(credentials).post(f"{path}/actions/enable_rescue", json=body)
        )
        # Drop the one-shot rescue root_password so agents cannot exfiltrate it.
        return {"action": scrub.drop(payload, ["root_password"]).get("action") or {}}

    def _disable_server_rescue(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params, credentials, self._server_path(params), "disable_rescue"
        )

    def _get_server_metrics(self, params: dict, credentials: dict) -> dict:
        return self._get_metrics(params, credentials, self._server_path(params))

    def _get_metrics(self, params: dict, credentials: dict, resource_path: str) -> dict:
        for field in ("type", "start", "end"):
            _required(params, field)
        query = _pick(params, ("type", "start", "end", "step"))
        payload = _json(
            self._client(credentials).get(f"{resource_path}/metrics", params=query)
        )
        return {"metrics": payload.get("metrics") or {}}

    def _change_dns_ptr(
        self, params: dict, credentials: dict, resource_path: str
    ) -> dict:
        _required(params, "ip")
        if "dns_ptr" not in params:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: dns_ptr")
        body = {"ip": params["ip"], "dns_ptr": params["dns_ptr"]}
        return self._write(
            credentials,
            "POST",
            f"{resource_path}/actions/change_dns_ptr",
            body,
            ("action",),
        )

    # ---- catalog (extended) ------------------------------------------------

    def _get_server_type(self, params: dict, credentials: dict) -> dict:
        type_id = _required(params, "server_type_id")
        return self._get_resource(
            credentials, f"/server_types/{_seg(type_id)}", "server_type"
        )

    def _get_location(self, params: dict, credentials: dict) -> dict:
        location_id = _required(params, "location_id")
        return self._get_resource(
            credentials, f"/locations/{_seg(location_id)}", "location"
        )

    def _get_pricing(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(credentials, "/pricing", "pricing")

    # ---- images ------------------------------------------------------------

    def _get_image(self, params: dict, credentials: dict) -> dict:
        image_id = _required(params, "image_id")
        return self._get_resource(credentials, f"/images/{_seg(image_id)}", "image")

    def _update_image(self, params: dict, credentials: dict) -> dict:
        image_id = _required(params, "image_id")
        body = _pick(params, ("description", "type", "labels"))
        return self._write(
            credentials, "PUT", f"/images/{_seg(image_id)}", body, ("image",)
        )

    def _delete_image(self, params: dict, credentials: dict) -> dict:
        image_id = _required(params, "image_id")
        self._client(credentials).delete(f"/images/{_seg(image_id)}")
        return {"deleted": True, "image_id": image_id}

    def _change_image_protection(self, params: dict, credentials: dict) -> dict:
        image_id = _required(params, "image_id")
        return self._post_action(
            params,
            credentials,
            f"/images/{_seg(image_id)}",
            "change_protection",
            ("delete",),
            ("delete",),
        )

    def _list_image_actions(self, params: dict, credentials: dict) -> dict:
        return self._list_resource_actions(params, credentials, "images", "image_id")

    # ---- isos --------------------------------------------------------------

    def _list_isos(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/isos",
            "isos",
            (
                "name",
                "architecture",
                "include_architecture_wildcard",
                "page",
                "per_page",
            ),
        )

    def _get_iso(self, params: dict, credentials: dict) -> dict:
        iso_id = _required(params, "iso_id")
        return self._get_resource(credentials, f"/isos/{_seg(iso_id)}", "iso")

    # ---- ssh keys (extended) -----------------------------------------------

    def _get_ssh_key(self, params: dict, credentials: dict) -> dict:
        ssh_key_id = _required(params, "ssh_key_id")
        return self._get_resource(
            credentials, f"/ssh_keys/{_seg(ssh_key_id)}", "ssh_key"
        )

    def _update_ssh_key(self, params: dict, credentials: dict) -> dict:
        ssh_key_id = _required(params, "ssh_key_id")
        body = _pick(params, ("name", "labels"))
        return self._write(
            credentials, "PUT", f"/ssh_keys/{_seg(ssh_key_id)}", body, ("ssh_key",)
        )

    # ---- volumes (extended) ------------------------------------------------

    def _volume_path(self, params: dict) -> str:
        return f"/volumes/{_seg(_required(params, 'volume_id'))}"

    def _get_volume(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(credentials, self._volume_path(params), "volume")

    def _update_volume(self, params: dict, credentials: dict) -> dict:
        path = self._volume_path(params)
        body = _pick(params, ("name", "labels"))
        return self._write(credentials, "PUT", path, body, ("volume",))

    def _resize_volume(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._volume_path(params),
            "resize",
            ("size",),
            ("size",),
        )

    def _change_volume_protection(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._volume_path(params),
            "change_protection",
            ("delete",),
            ("delete",),
        )

    def _list_volume_actions(self, params: dict, credentials: dict) -> dict:
        return self._list_resource_actions(params, credentials, "volumes", "volume_id")

    # ---- networks (extended) -----------------------------------------------

    def _network_path(self, params: dict) -> str:
        return f"/networks/{_seg(_required(params, 'network_id'))}"

    def _get_network(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(credentials, self._network_path(params), "network")

    def _update_network(self, params: dict, credentials: dict) -> dict:
        path = self._network_path(params)
        body = _pick(params, ("name", "labels", "expose_routes_to_vswitch"))
        return self._write(credentials, "PUT", path, body, ("network",))

    def _add_network_route(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._network_path(params),
            "add_route",
            ("destination", "gateway"),
            ("destination", "gateway"),
        )

    def _delete_network_route(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._network_path(params),
            "delete_route",
            ("destination", "gateway"),
            ("destination", "gateway"),
        )

    def _add_network_subnet(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._network_path(params),
            "add_subnet",
            ("type", "network_zone", "ip_range", "vswitch_id"),
            ("type", "network_zone"),
        )

    def _delete_network_subnet(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._network_path(params),
            "delete_subnet",
            ("ip_range",),
            ("ip_range",),
        )

    def _change_network_ip_range(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._network_path(params),
            "change_ip_range",
            ("ip_range",),
            ("ip_range",),
        )

    def _change_network_protection(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._network_path(params),
            "change_protection",
            ("delete",),
            ("delete",),
        )

    def _list_network_members(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            f"{self._network_path(params)}/members",
            "members",
            ("type", "subnet", "status", "sort", "page", "per_page"),
        )

    def _list_network_actions(self, params: dict, credentials: dict) -> dict:
        return self._list_resource_actions(
            params, credentials, "networks", "network_id"
        )

    # ---- firewalls (extended) ----------------------------------------------

    def _firewall_path(self, params: dict) -> str:
        return f"/firewalls/{_seg(_required(params, 'firewall_id'))}"

    def _get_firewall(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(credentials, self._firewall_path(params), "firewall")

    def _update_firewall(self, params: dict, credentials: dict) -> dict:
        path = self._firewall_path(params)
        body = _pick(params, ("name", "labels"))
        return self._write(credentials, "PUT", path, body, ("firewall",))

    def _delete_firewall(self, params: dict, credentials: dict) -> dict:
        path = self._firewall_path(params)
        self._client(credentials).delete(path)
        return {"deleted": True, "firewall_id": params["firewall_id"]}

    def _list_firewall_actions(self, params: dict, credentials: dict) -> dict:
        return self._list_resource_actions(
            params, credentials, "firewalls", "firewall_id"
        )

    # ---- floating ips (extended) -------------------------------------------

    def _floating_ip_path(self, params: dict) -> str:
        return f"/floating_ips/{_seg(_required(params, 'floating_ip_id'))}"

    def _get_floating_ip(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(
            credentials, self._floating_ip_path(params), "floating_ip"
        )

    def _update_floating_ip(self, params: dict, credentials: dict) -> dict:
        path = self._floating_ip_path(params)
        body = _pick(params, ("name", "description", "labels"))
        return self._write(credentials, "PUT", path, body, ("floating_ip",))

    def _delete_floating_ip(self, params: dict, credentials: dict) -> dict:
        path = self._floating_ip_path(params)
        self._client(credentials).delete(path)
        return {"deleted": True, "floating_ip_id": params["floating_ip_id"]}

    def _change_floating_ip_dns_ptr(self, params: dict, credentials: dict) -> dict:
        return self._change_dns_ptr(params, credentials, self._floating_ip_path(params))

    def _change_floating_ip_protection(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._floating_ip_path(params),
            "change_protection",
            ("delete",),
            ("delete",),
        )

    def _list_floating_ip_actions(self, params: dict, credentials: dict) -> dict:
        return self._list_resource_actions(
            params, credentials, "floating_ips", "floating_ip_id"
        )

    # ---- primary ips -------------------------------------------------------

    def _primary_ip_path(self, params: dict) -> str:
        return f"/primary_ips/{_seg(_required(params, 'primary_ip_id'))}"

    def _list_primary_ips(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/primary_ips",
            "primary_ips",
            ("name", "label_selector", "ip", "sort", "page", "per_page"),
        )

    def _get_primary_ip(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(
            credentials, self._primary_ip_path(params), "primary_ip"
        )

    def _create_primary_ip(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "type"):
            _required(params, field)
        body = _pick(
            params,
            (
                "name",
                "type",
                "assignee_type",
                "assignee_id",
                "location",
                "auto_delete",
                "labels",
            ),
        )
        return self._write(
            credentials, "POST", "/primary_ips", body, ("primary_ip", "action")
        )

    def _update_primary_ip(self, params: dict, credentials: dict) -> dict:
        path = self._primary_ip_path(params)
        body = _pick(params, ("name", "auto_delete", "labels"))
        return self._write(credentials, "PUT", path, body, ("primary_ip",))

    def _delete_primary_ip(self, params: dict, credentials: dict) -> dict:
        path = self._primary_ip_path(params)
        self._client(credentials).delete(path)
        return {"deleted": True, "primary_ip_id": params["primary_ip_id"]}

    def _assign_primary_ip(self, params: dict, credentials: dict) -> dict:
        path = self._primary_ip_path(params)
        _required(params, "assignee_id")
        body = {
            "assignee_id": params["assignee_id"],
            "assignee_type": params.get("assignee_type") or "server",
        }
        return self._write(
            credentials, "POST", f"{path}/actions/assign", body, ("action",)
        )

    def _unassign_primary_ip(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params, credentials, self._primary_ip_path(params), "unassign"
        )

    def _change_primary_ip_dns_ptr(self, params: dict, credentials: dict) -> dict:
        return self._change_dns_ptr(params, credentials, self._primary_ip_path(params))

    def _change_primary_ip_protection(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._primary_ip_path(params),
            "change_protection",
            ("delete",),
            ("delete",),
        )

    def _list_primary_ip_actions(self, params: dict, credentials: dict) -> dict:
        return self._list_resource_actions(
            params, credentials, "primary_ips", "primary_ip_id"
        )

    # ---- placement groups --------------------------------------------------

    def _placement_group_path(self, params: dict) -> str:
        return f"/placement_groups/{_seg(_required(params, 'placement_group_id'))}"

    def _list_placement_groups(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/placement_groups",
            "placement_groups",
            ("name", "label_selector", "type", "sort", "page", "per_page"),
        )

    def _get_placement_group(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(
            credentials, self._placement_group_path(params), "placement_group"
        )

    def _create_placement_group(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        body = {"type": "spread", **_pick(params, ("name", "type", "labels"))}
        return self._write(
            credentials,
            "POST",
            "/placement_groups",
            body,
            ("placement_group", "action"),
        )

    def _update_placement_group(self, params: dict, credentials: dict) -> dict:
        path = self._placement_group_path(params)
        body = _pick(params, ("name", "labels"))
        return self._write(credentials, "PUT", path, body, ("placement_group",))

    def _delete_placement_group(self, params: dict, credentials: dict) -> dict:
        path = self._placement_group_path(params)
        self._client(credentials).delete(path)
        return {"deleted": True, "placement_group_id": params["placement_group_id"]}

    # ---- load balancers (extended) -----------------------------------------

    def _load_balancer_path(self, params: dict) -> str:
        return f"/load_balancers/{_seg(_required(params, 'load_balancer_id'))}"

    def _get_load_balancer(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(
            credentials, self._load_balancer_path(params), "load_balancer"
        )

    def _update_load_balancer(self, params: dict, credentials: dict) -> dict:
        path = self._load_balancer_path(params)
        body = _pick(params, ("name", "labels"))
        return self._write(credentials, "PUT", path, body, ("load_balancer",))

    def _delete_load_balancer(self, params: dict, credentials: dict) -> dict:
        path = self._load_balancer_path(params)
        return self._write(credentials, "DELETE", path, None, ("action",))

    def _lb_action(
        self,
        params: dict,
        credentials: dict,
        verb: str,
        body_keys: tuple[str, ...] = (),
        required: tuple[str, ...] = (),
    ) -> dict:
        return self._post_action(
            params,
            credentials,
            self._load_balancer_path(params),
            verb,
            body_keys,
            required,
        )

    def _add_load_balancer_service(self, params: dict, credentials: dict) -> dict:
        return self._lb_action(
            params,
            credentials,
            "add_service",
            (
                "protocol",
                "listen_port",
                "destination_port",
                "proxyprotocol",
                "health_check",
                "http",
            ),
            ("protocol",),
        )

    def _update_load_balancer_service(self, params: dict, credentials: dict) -> dict:
        return self._lb_action(
            params,
            credentials,
            "update_service",
            (
                "listen_port",
                "protocol",
                "destination_port",
                "proxyprotocol",
                "health_check",
                "http",
            ),
            ("listen_port",),
        )

    def _delete_load_balancer_service(self, params: dict, credentials: dict) -> dict:
        return self._lb_action(
            params, credentials, "delete_service", ("listen_port",), ("listen_port",)
        )

    def _add_load_balancer_target(self, params: dict, credentials: dict) -> dict:
        return self._lb_action(
            params,
            credentials,
            "add_target",
            ("type", "server", "label_selector", "ip", "use_private_ip"),
            ("type",),
        )

    def _remove_load_balancer_target(self, params: dict, credentials: dict) -> dict:
        return self._lb_action(
            params,
            credentials,
            "remove_target",
            ("type", "server", "label_selector", "ip"),
            ("type",),
        )

    def _attach_load_balancer_to_network(self, params: dict, credentials: dict) -> dict:
        return self._lb_action(
            params,
            credentials,
            "attach_to_network",
            ("network", "ip", "ip_range"),
            ("network",),
        )

    def _detach_load_balancer_from_network(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._lb_action(
            params, credentials, "detach_from_network", ("network",), ("network",)
        )

    def _change_load_balancer_algorithm(self, params: dict, credentials: dict) -> dict:
        return self._lb_action(
            params, credentials, "change_algorithm", ("type",), ("type",)
        )

    def _change_load_balancer_dns_ptr(self, params: dict, credentials: dict) -> dict:
        return self._change_dns_ptr(
            params, credentials, self._load_balancer_path(params)
        )

    def _change_load_balancer_protection(self, params: dict, credentials: dict) -> dict:
        return self._lb_action(
            params, credentials, "change_protection", ("delete",), ("delete",)
        )

    def _change_load_balancer_type(self, params: dict, credentials: dict) -> dict:
        return self._lb_action(
            params,
            credentials,
            "change_type",
            ("load_balancer_type",),
            ("load_balancer_type",),
        )

    def _enable_load_balancer_public_interface(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._lb_action(params, credentials, "enable_public_interface")

    def _disable_load_balancer_public_interface(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._lb_action(params, credentials, "disable_public_interface")

    def _get_load_balancer_metrics(self, params: dict, credentials: dict) -> dict:
        return self._get_metrics(params, credentials, self._load_balancer_path(params))

    def _list_load_balancer_actions(self, params: dict, credentials: dict) -> dict:
        return self._list_resource_actions(
            params, credentials, "load_balancers", "load_balancer_id"
        )

    def _list_load_balancer_types(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/load_balancer_types",
            "load_balancer_types",
            ("name", "page", "per_page"),
        )

    def _get_load_balancer_type(self, params: dict, credentials: dict) -> dict:
        type_id = _required(params, "load_balancer_type_id")
        return self._get_resource(
            credentials, f"/load_balancer_types/{_seg(type_id)}", "load_balancer_type"
        )

    # ---- certificates ------------------------------------------------------

    def _certificate_path(self, params: dict) -> str:
        return f"/certificates/{_seg(_required(params, 'certificate_id'))}"

    def _list_certificates(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/certificates",
            "certificates",
            ("name", "label_selector", "type", "sort", "page", "per_page"),
        )

    def _get_certificate(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(
            credentials, self._certificate_path(params), "certificate"
        )

    def _create_certificate(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        cert_type = params.get("type") or "uploaded"
        if cert_type == "managed":
            _required(params, "domain_names")
        else:
            for field in ("certificate", "private_key"):
                _required(params, field)
        body = _pick(
            params,
            ("name", "type", "certificate", "private_key", "domain_names", "labels"),
        )
        payload = _json(self._client(credentials).post("/certificates", json=body))
        # Drop any private_key echo so the uploaded key never reaches the agent.
        cert = scrub.drop(payload.get("certificate") or {}, ["private_key"])
        return {"certificate": cert, "action": payload.get("action") or {}}

    def _update_certificate(self, params: dict, credentials: dict) -> dict:
        path = self._certificate_path(params)
        body = _pick(params, ("name", "labels"))
        return self._write(credentials, "PUT", path, body, ("certificate",))

    def _delete_certificate(self, params: dict, credentials: dict) -> dict:
        path = self._certificate_path(params)
        self._client(credentials).delete(path)
        return {"deleted": True, "certificate_id": params["certificate_id"]}

    def _retry_certificate(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params, credentials, self._certificate_path(params), "retry"
        )

    def _list_certificate_actions(self, params: dict, credentials: dict) -> dict:
        return self._list_resource_actions(
            params, credentials, "certificates", "certificate_id"
        )

    # ---- dns zones ---------------------------------------------------------

    def _zone_path(self, params: dict) -> str:
        return f"/zones/{_seg(_required(params, 'zone_id'))}"

    def _list_zones(self, params: dict, credentials: dict) -> dict:
        out = self._list_resource(
            params,
            credentials,
            "/zones",
            "zones",
            ("name", "mode", "label_selector", "sort", "page", "per_page"),
        )
        out["zones"] = [_scrub_zone(z) for z in out["zones"]]
        return out

    def _get_zone(self, params: dict, credentials: dict) -> dict:
        out = self._get_resource(credentials, self._zone_path(params), "zone")
        return {"zone": _scrub_zone(out["zone"])}

    def _create_zone(self, params: dict, credentials: dict) -> dict:
        _required(params, "name")
        body = {
            "mode": "primary",
            **_pick(
                params,
                (
                    "name",
                    "mode",
                    "ttl",
                    "labels",
                    "primary_nameservers",
                    "rrsets",
                    "zonefile",
                ),
            ),
        }
        out = self._write(credentials, "POST", "/zones", body, ("zone", "action"))
        return {"zone": _scrub_zone(out["zone"]), "action": out["action"]}

    def _update_zone(self, params: dict, credentials: dict) -> dict:
        path = self._zone_path(params)
        out = self._write(
            credentials, "PUT", path, _pick(params, ("labels",)), ("zone",)
        )
        return {"zone": _scrub_zone(out["zone"])}

    def _delete_zone(self, params: dict, credentials: dict) -> dict:
        return self._write(
            credentials, "DELETE", self._zone_path(params), None, ("action",)
        )

    def _export_zone_file(self, params: dict, credentials: dict) -> dict:
        path = self._zone_path(params)
        payload = _json(self._client(credentials).get(f"{path}/zonefile"))
        return {"zonefile": payload.get("zonefile") or ""}

    def _import_zone_file(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._zone_path(params),
            "import_zonefile",
            ("zonefile",),
            ("zonefile",),
        )

    def _change_zone_primary_nameservers(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._zone_path(params),
            "change_primary_nameservers",
            ("primary_nameservers",),
            ("primary_nameservers",),
        )

    def _change_zone_protection(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._zone_path(params),
            "change_protection",
            ("delete",),
            ("delete",),
        )

    def _change_zone_ttl(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._zone_path(params),
            "change_ttl",
            ("ttl",),
            ("ttl",),
        )

    def _list_zone_actions(self, params: dict, credentials: dict) -> dict:
        return self._list_resource_actions(params, credentials, "zones", "zone_id")

    # ---- dns rrsets --------------------------------------------------------

    def _rrset_path(self, params: dict) -> str:
        zone = self._zone_path(params)
        name = _seg(_required(params, "rr_name"))
        rr_type = _seg(_required(params, "rr_type"))
        return f"{zone}/rrsets/{name}/{rr_type}"

    def _list_zone_rrsets(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            f"{self._zone_path(params)}/rrsets",
            "rrsets",
            ("name", "type", "label_selector", "sort", "page", "per_page"),
        )

    def _get_zone_rrset(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(credentials, self._rrset_path(params), "rrset")

    def _create_zone_rrset(self, params: dict, credentials: dict) -> dict:
        path = self._zone_path(params)
        for field in ("name", "type", "records"):
            _required(params, field)
        body = _pick(params, ("name", "type", "ttl", "records", "labels"))
        return self._write(
            credentials, "POST", f"{path}/rrsets", body, ("rrset", "action")
        )

    def _update_zone_rrset(self, params: dict, credentials: dict) -> dict:
        path = self._rrset_path(params)
        return self._write(
            credentials, "PUT", path, _pick(params, ("labels",)), ("rrset",)
        )

    def _delete_zone_rrset(self, params: dict, credentials: dict) -> dict:
        return self._write(
            credentials, "DELETE", self._rrset_path(params), None, ("action",)
        )

    def _change_zone_rrset_protection(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._rrset_path(params),
            "change_protection",
            ("change",),
            ("change",),
        )

    def _change_zone_rrset_ttl(self, params: dict, credentials: dict) -> dict:
        path = self._rrset_path(params)
        if "ttl" not in params:
            raise ExecutionError(BAD_REQUEST, "missing required parameter: ttl")
        return self._write(
            credentials,
            "POST",
            f"{path}/actions/change_ttl",
            {"ttl": params["ttl"]},
            ("action",),
        )

    def _set_zone_rrset_records(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._rrset_path(params),
            "set_records",
            ("records",),
            ("records",),
        )

    def _add_zone_rrset_records(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._rrset_path(params),
            "add_records",
            ("records", "ttl"),
            ("records",),
        )

    def _remove_zone_rrset_records(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._rrset_path(params),
            "remove_records",
            ("records",),
            ("records",),
        )

    def _update_zone_rrset_records(self, params: dict, credentials: dict) -> dict:
        return self._post_action(
            params,
            credentials,
            self._rrset_path(params),
            "update_records",
            ("records",),
            ("records",),
        )

    # ---- storage boxes -----------------------------------------------------

    def _storage_box_path(self, params: dict) -> str:
        return f"/storage_boxes/{_seg(_required(params, 'storage_box_id'))}"

    def _storage_action(
        self,
        params: dict,
        credentials: dict,
        resource_path: str,
        verb: str,
        body_keys: tuple[str, ...] = (),
        required: tuple[str, ...] = (),
    ) -> dict:
        return self._post_action(
            params,
            credentials,
            resource_path,
            verb,
            body_keys,
            required,
            STORAGE_API_BASE,
        )

    def _list_storage_boxes(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/storage_boxes",
            "storage_boxes",
            ("name", "label_selector", "sort", "page", "per_page"),
            STORAGE_API_BASE,
        )

    def _get_storage_box(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(
            credentials, self._storage_box_path(params), "storage_box", STORAGE_API_BASE
        )

    def _create_storage_box(self, params: dict, credentials: dict) -> dict:
        for field in ("name", "storage_box_type", "location", "password"):
            _required(params, field)
        body = _pick(
            params,
            (
                "name",
                "storage_box_type",
                "location",
                "password",
                "ssh_keys",
                "access_settings",
                "labels",
            ),
        )
        return self._write(
            credentials,
            "POST",
            "/storage_boxes",
            body,
            ("storage_box", "action"),
            STORAGE_API_BASE,
        )

    def _update_storage_box(self, params: dict, credentials: dict) -> dict:
        path = self._storage_box_path(params)
        body = _pick(params, ("name", "labels"))
        return self._write(
            credentials, "PUT", path, body, ("storage_box",), STORAGE_API_BASE
        )

    def _delete_storage_box(self, params: dict, credentials: dict) -> dict:
        return self._write(
            credentials,
            "DELETE",
            self._storage_box_path(params),
            None,
            ("action",),
            STORAGE_API_BASE,
        )

    def _list_storage_box_folders(self, params: dict, credentials: dict) -> dict:
        path = f"{self._storage_box_path(params)}/folders"
        query = _pick(params, ("path",))
        payload = _json(
            self._client(credentials, STORAGE_API_BASE).get(path, params=query)
        )
        return {"folders": payload.get("folders", [])}

    def _list_storage_box_actions(self, params: dict, credentials: dict) -> dict:
        return self._list_resource_actions(
            params, credentials, "storage_boxes", "storage_box_id", STORAGE_API_BASE
        )

    def _get_storage_box_action(self, params: dict, credentials: dict) -> dict:
        action_id = _required(params, "action_id")
        return self._get_resource(
            credentials,
            f"/storage_boxes/actions/{_seg(action_id)}",
            "action",
            STORAGE_API_BASE,
        )

    def _change_storage_box_protection(self, params: dict, credentials: dict) -> dict:
        return self._storage_action(
            params,
            credentials,
            self._storage_box_path(params),
            "change_protection",
            ("delete",),
            ("delete",),
        )

    def _change_storage_box_type(self, params: dict, credentials: dict) -> dict:
        return self._storage_action(
            params,
            credentials,
            self._storage_box_path(params),
            "change_type",
            ("storage_box_type",),
            ("storage_box_type",),
        )

    def _reset_storage_box_password(self, params: dict, credentials: dict) -> dict:
        return self._storage_action(
            params,
            credentials,
            self._storage_box_path(params),
            "reset_password",
            ("password",),
            ("password",),
        )

    def _update_storage_box_access_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._storage_action(
            params,
            credentials,
            self._storage_box_path(params),
            "update_access_settings",
            (
                "reachable_externally",
                "samba_enabled",
                "ssh_enabled",
                "webdav_enabled",
                "zfs_enabled",
            ),
        )

    def _rollback_storage_box_snapshot(self, params: dict, credentials: dict) -> dict:
        return self._storage_action(
            params,
            credentials,
            self._storage_box_path(params),
            "rollback_snapshot",
            ("snapshot",),
            ("snapshot",),
        )

    def _enable_storage_box_snapshot_plan(
        self, params: dict, credentials: dict
    ) -> dict:
        path = self._storage_box_path(params)
        for field in ("max_snapshots", "minute", "hour"):
            if params.get(field) is None:
                raise ExecutionError(
                    BAD_REQUEST, f"missing required parameter: {field}"
                )
        return self._storage_action(
            params,
            credentials,
            path,
            "enable_snapshot_plan",
            ("max_snapshots", "minute", "hour", "day_of_week", "day_of_month"),
        )

    def _disable_storage_box_snapshot_plan(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._storage_action(
            params, credentials, self._storage_box_path(params), "disable_snapshot_plan"
        )

    # ---- storage box subaccounts -------------------------------------------

    def _subaccount_path(self, params: dict) -> str:
        box = self._storage_box_path(params)
        return f"{box}/subaccounts/{_seg(_required(params, 'subaccount_id'))}"

    def _list_storage_box_subaccounts(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            f"{self._storage_box_path(params)}/subaccounts",
            "subaccounts",
            ("name", "username", "label_selector", "sort"),
            STORAGE_API_BASE,
        )

    def _get_storage_box_subaccount(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(
            credentials, self._subaccount_path(params), "subaccount", STORAGE_API_BASE
        )

    def _create_storage_box_subaccount(self, params: dict, credentials: dict) -> dict:
        path = f"{self._storage_box_path(params)}/subaccounts"
        for field in ("home_directory", "password"):
            _required(params, field)
        body = _pick(
            params,
            (
                "home_directory",
                "password",
                "name",
                "description",
                "access_settings",
                "labels",
            ),
        )
        return self._write(
            credentials,
            "POST",
            path,
            body,
            ("subaccount", "action"),
            STORAGE_API_BASE,
        )

    def _update_storage_box_subaccount(self, params: dict, credentials: dict) -> dict:
        path = self._subaccount_path(params)
        body = _pick(params, ("name", "description", "labels"))
        return self._write(
            credentials, "PUT", path, body, ("subaccount",), STORAGE_API_BASE
        )

    def _delete_storage_box_subaccount(self, params: dict, credentials: dict) -> dict:
        return self._write(
            credentials,
            "DELETE",
            self._subaccount_path(params),
            None,
            ("action",),
            STORAGE_API_BASE,
        )

    def _change_storage_box_subaccount_home_directory(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._storage_action(
            params,
            credentials,
            self._subaccount_path(params),
            "change_home_directory",
            ("home_directory",),
            ("home_directory",),
        )

    def _reset_storage_box_subaccount_password(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._storage_action(
            params,
            credentials,
            self._subaccount_path(params),
            "reset_subaccount_password",
            ("password",),
            ("password",),
        )

    def _update_storage_box_subaccount_access_settings(
        self, params: dict, credentials: dict
    ) -> dict:
        return self._storage_action(
            params,
            credentials,
            self._subaccount_path(params),
            "update_access_settings",
            (
                "reachable_externally",
                "readonly",
                "samba_enabled",
                "ssh_enabled",
                "webdav_enabled",
            ),
        )

    # ---- storage box snapshots ---------------------------------------------

    def _snapshot_path(self, params: dict) -> str:
        box = self._storage_box_path(params)
        return f"{box}/snapshots/{_seg(_required(params, 'snapshot_id'))}"

    def _list_storage_box_snapshots(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            f"{self._storage_box_path(params)}/snapshots",
            "snapshots",
            ("name", "is_automatic", "label_selector", "sort"),
            STORAGE_API_BASE,
        )

    def _get_storage_box_snapshot(self, params: dict, credentials: dict) -> dict:
        return self._get_resource(
            credentials, self._snapshot_path(params), "snapshot", STORAGE_API_BASE
        )

    def _create_storage_box_snapshot(self, params: dict, credentials: dict) -> dict:
        path = f"{self._storage_box_path(params)}/snapshots"
        body = _pick(params, ("description", "labels"))
        return self._write(
            credentials,
            "POST",
            path,
            body,
            ("snapshot", "action"),
            STORAGE_API_BASE,
        )

    def _update_storage_box_snapshot(self, params: dict, credentials: dict) -> dict:
        path = self._snapshot_path(params)
        body = _pick(params, ("description", "labels"))
        return self._write(
            credentials, "PUT", path, body, ("snapshot",), STORAGE_API_BASE
        )

    def _delete_storage_box_snapshot(self, params: dict, credentials: dict) -> dict:
        return self._write(
            credentials,
            "DELETE",
            self._snapshot_path(params),
            None,
            ("action",),
            STORAGE_API_BASE,
        )

    # ---- storage box types -------------------------------------------------

    def _list_storage_box_types(self, params: dict, credentials: dict) -> dict:
        return self._list_resource(
            params,
            credentials,
            "/storage_box_types",
            "storage_box_types",
            ("name", "page", "per_page"),
            STORAGE_API_BASE,
        )

    def _get_storage_box_type(self, params: dict, credentials: dict) -> dict:
        type_id = _required(params, "storage_box_type_id")
        return self._get_resource(
            credentials,
            f"/storage_box_types/{_seg(type_id)}",
            "storage_box_type",
            STORAGE_API_BASE,
        )


# ---- module helpers --------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _pick(params: dict, keys: tuple[str, ...]) -> dict:
    return {k: params[k] for k in keys if k in params and params[k] is not None}


def _server_assignee(server: Any) -> dict:
    return {"type": "server", "id": server}


def _seg(value: Any) -> str:
    text = str(value)
    if text in ("", ".", ".."):
        raise ExecutionError(BAD_REQUEST, f"invalid path segment: {text!r}")
    return quote(text, safe="")


def _shape(payload: dict, keys: tuple[str, ...]) -> dict:
    return {k: payload.get(k) or {} for k in keys}


def _scrub_zone(zone: Any) -> Any:
    if not isinstance(zone, dict) or not isinstance(
        zone.get("primary_nameservers"), list
    ):
        return zone
    # Drop tsig_key from each primary nameserver; it is the zone transfer secret.
    servers = [scrub.drop(ns, ["tsig_key"]) for ns in zone["primary_nameservers"]]
    return {**zone, "primary_nameservers": servers}


def _json(resp: Any) -> dict:
    """Parse JSON body; return ``{}`` for empty responses (e.g. 204)."""
    if not getattr(resp, "content", None):
        return {}
    try:
        return resp.json() or {}
    except ValueError:
        return {}
