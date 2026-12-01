"""Generate operations.py, capabilities.py and annotations.py for connector-unifi.

Downloads Ubiquiti's OpenAPI documents at the versions in SPEC_URLS, or reads
them from a directory holding sitemanager.json, network.json and protect.json.
TABLE names every operation the connector exposes and its effect; an operation
missing from it is not exposed. Run from the repository root, then format:

    python3 -I connectors/svc-network/scripts/generate_unifi.py [specs dir]
    uvx ruff format connectors/svc-network/connector-unifi
"""

import json
import pprint
import re
import sys
import urllib.request
from pathlib import Path

SPEC_URLS = {
    "sm": "https://developer.ui.com/site-manager/v1.0.0/openapi.json",
    "net": "https://developer.ui.com/network/v11.0.104/openapi.json",
    "pro": "https://developer.ui.com/protect/v7.4.112/openapi.json",
}
OUT = Path(__file__).resolve().parent.parent / "connector-unifi"
SPECS = sys.argv[1] if len(sys.argv) > 1 else None

R, W, D = "read", "write", "destructive"

# (app, method, spec path, capability name, effect, protect id name, fixed body)
TABLE = [
    # --- Site Manager (fleet) ---
    ("sm", "get", "/v1/hosts", "list_hosts", R, None, None),
    ("sm", "get", "/v1/hosts/{id}", "get_host", R, None, None),
    ("sm", "get", "/v1/sites", "list_fleet_sites", R, None, None),
    ("sm", "get", "/v1/devices", "list_fleet_devices", R, None, None),
    ("sm", "get", "/v1/isp-metrics/{type}", "get_isp_metrics", R, None, None),
    ("sm", "post", "/v1/isp-metrics/{type}/query", "query_isp_metrics", R, None, None),
    ("sm", "get", "/v1/sd-wan-configs", "list_sd_wan_configs", R, None, None),
    ("sm", "get", "/v1/sd-wan-configs/{id}", "get_sd_wan_config", R, None, None),
    (
        "sm",
        "get",
        "/v1/sd-wan-configs/{id}/status",
        "get_sd_wan_config_status",
        R,
        None,
        None,
    ),
    # --- Network ---
    ("net", "get", "/v1/info", "get_network_info", R, None, None),
    ("net", "get", "/v1/countries", "list_countries", R, None, None),
    ("net", "get", "/v1/dpi/applications", "list_dpi_applications", R, None, None),
    ("net", "get", "/v1/dpi/categories", "list_dpi_categories", R, None, None),
    ("net", "get", "/v1/pending-devices", "list_pending_devices", R, None, None),
    ("net", "get", "/v1/sites", "list_sites", R, None, None),
    ("net", "get", "/v1/sites/{siteId}/acl-rules", "list_acl_rules", R, None, None),
    ("net", "post", "/v1/sites/{siteId}/acl-rules", "create_acl_rule", W, None, None),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/acl-rules/ordering",
        "get_acl_rule_ordering",
        R,
        None,
        None,
    ),
    (
        "net",
        "put",
        "/v1/sites/{siteId}/acl-rules/ordering",
        "reorder_acl_rules",
        W,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/acl-rules/{aclRuleId}",
        "get_acl_rule",
        R,
        None,
        None,
    ),
    (
        "net",
        "put",
        "/v1/sites/{siteId}/acl-rules/{aclRuleId}",
        "update_acl_rule",
        W,
        None,
        None,
    ),
    (
        "net",
        "delete",
        "/v1/sites/{siteId}/acl-rules/{aclRuleId}",
        "delete_acl_rule",
        D,
        None,
        None,
    ),
    ("net", "get", "/v1/sites/{siteId}/clients", "list_clients", R, None, None),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/clients/{clientId}",
        "get_client",
        R,
        None,
        None,
    ),
    (
        "net",
        "post",
        "/v1/sites/{siteId}/clients/{clientId}/actions",
        "authorize_guest_access",
        W,
        None,
        "Guest access authorization request",
    ),
    (
        "net",
        "post",
        "/v1/sites/{siteId}/clients/{clientId}/actions",
        "unauthorize_guest_access",
        W,
        None,
        "Guest access unauthorization request",
    ),
    ("net", "get", "/v1/sites/{siteId}/device-tags", "list_device_tags", R, None, None),
    ("net", "get", "/v1/sites/{siteId}/devices", "list_devices", R, None, None),
    ("net", "post", "/v1/sites/{siteId}/devices", "adopt_device", W, None, None),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/devices/{deviceId}",
        "get_device",
        R,
        None,
        None,
    ),
    (
        "net",
        "delete",
        "/v1/sites/{siteId}/devices/{deviceId}",
        "remove_device",
        D,
        None,
        None,
    ),
    (
        "net",
        "post",
        "/v1/sites/{siteId}/devices/{deviceId}/actions",
        "restart_device",
        W,
        None,
        "Device restart request",
    ),
    (
        "net",
        "post",
        "/v1/sites/{siteId}/devices/{deviceId}/interfaces/ports/{portIdx}/actions",
        "power_cycle_port",
        W,
        None,
        "Port PoE power-cycle request",
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/devices/{deviceId}/statistics/latest",
        "get_device_statistics",
        R,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/dns/policies",
        "list_dns_policies",
        R,
        None,
        None,
    ),
    (
        "net",
        "post",
        "/v1/sites/{siteId}/dns/policies",
        "create_dns_policy",
        W,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/dns/policies/{dnsPolicyId}",
        "get_dns_policy",
        R,
        None,
        None,
    ),
    (
        "net",
        "put",
        "/v1/sites/{siteId}/dns/policies/{dnsPolicyId}",
        "update_dns_policy",
        W,
        None,
        None,
    ),
    (
        "net",
        "delete",
        "/v1/sites/{siteId}/dns/policies/{dnsPolicyId}",
        "delete_dns_policy",
        D,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/firewall/policies",
        "list_firewall_policies",
        R,
        None,
        None,
    ),
    (
        "net",
        "post",
        "/v1/sites/{siteId}/firewall/policies",
        "create_firewall_policy",
        W,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/firewall/policies/ordering",
        "get_firewall_policy_ordering",
        R,
        None,
        None,
    ),
    (
        "net",
        "put",
        "/v1/sites/{siteId}/firewall/policies/ordering",
        "reorder_firewall_policies",
        W,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/firewall/policies/{firewallPolicyId}",
        "get_firewall_policy",
        R,
        None,
        None,
    ),
    (
        "net",
        "put",
        "/v1/sites/{siteId}/firewall/policies/{firewallPolicyId}",
        "update_firewall_policy",
        W,
        None,
        None,
    ),
    (
        "net",
        "patch",
        "/v1/sites/{siteId}/firewall/policies/{firewallPolicyId}",
        "patch_firewall_policy",
        W,
        None,
        None,
    ),
    (
        "net",
        "delete",
        "/v1/sites/{siteId}/firewall/policies/{firewallPolicyId}",
        "delete_firewall_policy",
        D,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/firewall/zones",
        "list_firewall_zones",
        R,
        None,
        None,
    ),
    (
        "net",
        "post",
        "/v1/sites/{siteId}/firewall/zones",
        "create_firewall_zone",
        W,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/firewall/zones/{firewallZoneId}",
        "get_firewall_zone",
        R,
        None,
        None,
    ),
    (
        "net",
        "put",
        "/v1/sites/{siteId}/firewall/zones/{firewallZoneId}",
        "update_firewall_zone",
        W,
        None,
        None,
    ),
    (
        "net",
        "delete",
        "/v1/sites/{siteId}/firewall/zones/{firewallZoneId}",
        "delete_firewall_zone",
        D,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/hotspot/vouchers",
        "list_vouchers",
        R,
        None,
        None,
    ),
    (
        "net",
        "post",
        "/v1/sites/{siteId}/hotspot/vouchers",
        "create_vouchers",
        W,
        None,
        None,
    ),
    (
        "net",
        "delete",
        "/v1/sites/{siteId}/hotspot/vouchers",
        "delete_vouchers",
        D,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/hotspot/vouchers/{voucherId}",
        "get_voucher",
        R,
        None,
        None,
    ),
    (
        "net",
        "delete",
        "/v1/sites/{siteId}/hotspot/vouchers/{voucherId}",
        "delete_voucher",
        D,
        None,
        None,
    ),
    ("net", "get", "/v1/sites/{siteId}/networks", "list_networks", R, None, None),
    ("net", "post", "/v1/sites/{siteId}/networks", "create_network", W, None, None),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/networks/{networkId}",
        "get_network",
        R,
        None,
        None,
    ),
    (
        "net",
        "put",
        "/v1/sites/{siteId}/networks/{networkId}",
        "update_network",
        W,
        None,
        None,
    ),
    (
        "net",
        "delete",
        "/v1/sites/{siteId}/networks/{networkId}",
        "delete_network",
        D,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/networks/{networkId}/references",
        "get_network_references",
        R,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/radius/profiles",
        "list_radius_profiles",
        R,
        None,
        None,
    ),
    ("net", "get", "/v1/sites/{siteId}/switching/lags", "list_lags", R, None, None),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/switching/lags/{lagId}",
        "get_lag",
        R,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/switching/mc-lag-domains",
        "list_mc_lag_domains",
        R,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/switching/mc-lag-domains/{mcLagDomainId}",
        "get_mc_lag_domain",
        R,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/switching/switch-stacks",
        "list_switch_stacks",
        R,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/switching/switch-stacks/{switchStackId}",
        "get_switch_stack",
        R,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/traffic-matching-lists",
        "list_traffic_matching_lists",
        R,
        None,
        None,
    ),
    (
        "net",
        "post",
        "/v1/sites/{siteId}/traffic-matching-lists",
        "create_traffic_matching_list",
        W,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/traffic-matching-lists/{trafficMatchingListId}",
        "get_traffic_matching_list",
        R,
        None,
        None,
    ),
    (
        "net",
        "put",
        "/v1/sites/{siteId}/traffic-matching-lists/{trafficMatchingListId}",
        "update_traffic_matching_list",
        W,
        None,
        None,
    ),
    (
        "net",
        "delete",
        "/v1/sites/{siteId}/traffic-matching-lists/{trafficMatchingListId}",
        "delete_traffic_matching_list",
        D,
        None,
        None,
    ),
    ("net", "get", "/v1/sites/{siteId}/vpn/servers", "list_vpn_servers", R, None, None),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/vpn/site-to-site-tunnels",
        "list_site_to_site_vpn_tunnels",
        R,
        None,
        None,
    ),
    ("net", "get", "/v1/sites/{siteId}/wans", "list_wans", R, None, None),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/wifi/broadcasts",
        "list_wifi_broadcasts",
        R,
        None,
        None,
    ),
    (
        "net",
        "post",
        "/v1/sites/{siteId}/wifi/broadcasts",
        "create_wifi_broadcast",
        W,
        None,
        None,
    ),
    (
        "net",
        "get",
        "/v1/sites/{siteId}/wifi/broadcasts/{wifiBroadcastId}",
        "get_wifi_broadcast",
        R,
        None,
        None,
    ),
    (
        "net",
        "put",
        "/v1/sites/{siteId}/wifi/broadcasts/{wifiBroadcastId}",
        "update_wifi_broadcast",
        W,
        None,
        None,
    ),
    (
        "net",
        "delete",
        "/v1/sites/{siteId}/wifi/broadcasts/{wifiBroadcastId}",
        "delete_wifi_broadcast",
        D,
        None,
        None,
    ),
    # --- Protect ---
    ("pro", "get", "/v1/meta/info", "get_protect_info", R, None, None),
    ("pro", "get", "/v1/nvrs", "get_nvr", R, None, None),
    ("pro", "get", "/v1/viewers", "list_viewers", R, None, None),
    ("pro", "get", "/v1/viewers/{id}", "get_viewer", R, "viewer_id", None),
    ("pro", "patch", "/v1/viewers/{id}", "update_viewer", W, "viewer_id", None),
    ("pro", "get", "/v1/liveviews", "list_liveviews", R, None, None),
    ("pro", "post", "/v1/liveviews", "create_liveview", W, None, None),
    ("pro", "get", "/v1/liveviews/{id}", "get_liveview", R, "liveview_id", None),
    ("pro", "patch", "/v1/liveviews/{id}", "update_liveview", W, "liveview_id", None),
    ("pro", "get", "/v1/cameras", "list_cameras", R, None, None),
    ("pro", "get", "/v1/cameras/{id}", "get_camera", R, "camera_id", None),
    ("pro", "patch", "/v1/cameras/{id}", "update_camera", W, "camera_id", None),
    (
        "pro",
        "get",
        "/v1/cameras/{id}/snapshot",
        "get_camera_snapshot",
        R,
        "camera_id",
        None,
    ),
    (
        "pro",
        "get",
        "/v1/cameras/{id}/rtsps-stream",
        "get_rtsps_streams",
        R,
        "camera_id",
        None,
    ),
    (
        "pro",
        "post",
        "/v1/cameras/{id}/rtsps-stream",
        "create_rtsps_streams",
        W,
        "camera_id",
        None,
    ),
    (
        "pro",
        "delete",
        "/v1/cameras/{id}/rtsps-stream",
        "delete_rtsps_streams",
        D,
        "camera_id",
        None,
    ),
    (
        "pro",
        "post",
        "/v1/cameras/{id}/disable-mic-permanently",
        "disable_camera_mic_permanently",
        D,
        "camera_id",
        None,
    ),
    (
        "pro",
        "post",
        "/v1/cameras/{id}/talkback-session",
        "create_talkback_session",
        W,
        "camera_id",
        None,
    ),
    (
        "pro",
        "post",
        "/v1/cameras/{id}/ptz/goto/{slot}",
        "goto_ptz_preset",
        W,
        "camera_id",
        None,
    ),
    (
        "pro",
        "post",
        "/v1/cameras/{id}/ptz/patrol/start/{slot}",
        "start_ptz_patrol",
        W,
        "camera_id",
        None,
    ),
    (
        "pro",
        "post",
        "/v1/cameras/{id}/ptz/patrol/stop",
        "stop_ptz_patrol",
        W,
        "camera_id",
        None,
    ),
    (
        "pro",
        "post",
        "/v1/pos/cameras/{id}/transactions",
        "ingest_pos_transaction",
        W,
        "camera_id",
        None,
    ),
    ("pro", "get", "/v1/lights", "list_lights", R, None, None),
    ("pro", "get", "/v1/lights/{id}", "get_light", R, "light_id", None),
    ("pro", "patch", "/v1/lights/{id}", "update_light", W, "light_id", None),
    ("pro", "get", "/v1/sensors", "list_sensors", R, None, None),
    ("pro", "get", "/v1/sensors/{id}", "get_sensor", R, "sensor_id", None),
    ("pro", "patch", "/v1/sensors/{id}", "update_sensor", W, "sensor_id", None),
    ("pro", "get", "/v1/sirens", "list_sirens", R, None, None),
    ("pro", "get", "/v1/sirens/{id}", "get_siren", R, "siren_id", None),
    ("pro", "patch", "/v1/sirens/{id}", "update_siren", W, "siren_id", None),
    ("pro", "post", "/v1/sirens/{id}/play", "play_siren", W, "siren_id", None),
    ("pro", "post", "/v1/sirens/{id}/stop", "stop_siren", W, "siren_id", None),
    (
        "pro",
        "post",
        "/v1/sirens/{id}/test-sound",
        "test_siren_sound",
        W,
        "siren_id",
        None,
    ),
    ("pro", "get", "/v1/speakers", "list_speakers", R, None, None),
    ("pro", "get", "/v1/speakers/{id}", "get_speaker", R, "speaker_id", None),
    ("pro", "patch", "/v1/speakers/{id}", "update_speaker", W, "speaker_id", None),
    (
        "pro",
        "post",
        "/v1/speakers/{id}/test-sound",
        "test_speaker_sound",
        W,
        "speaker_id",
        None,
    ),
    (
        "pro",
        "post",
        "/v1/speakers/{id}/stop-siren",
        "stop_speaker_siren",
        W,
        "speaker_id",
        None,
    ),
    ("pro", "get", "/v1/relays", "list_relays", R, None, None),
    ("pro", "get", "/v1/relays/{id}", "get_relay", R, "relay_id", None),
    ("pro", "patch", "/v1/relays/{id}", "update_relay", W, "relay_id", None),
    (
        "pro",
        "post",
        "/v1/relays/{id}/outputs/{outputId}/activate",
        "activate_relay_output",
        W,
        "relay_id",
        None,
    ),
    ("pro", "get", "/v1/alarm-hubs", "list_alarm_hubs", R, None, None),
    ("pro", "get", "/v1/alarm-hubs/{id}", "get_alarm_hub", R, "alarm_hub_id", None),
    (
        "pro",
        "patch",
        "/v1/alarm-hubs/{id}",
        "update_alarm_hub",
        W,
        "alarm_hub_id",
        None,
    ),
    (
        "pro",
        "post",
        "/v1/alarm-hubs/{id}/outputs/{outputId}/trigger",
        "trigger_alarm_hub_output",
        W,
        "alarm_hub_id",
        None,
    ),
    ("pro", "get", "/v1/chimes", "list_chimes", R, None, None),
    ("pro", "get", "/v1/chimes/{id}", "get_chime", R, "chime_id", None),
    ("pro", "patch", "/v1/chimes/{id}", "update_chime", W, "chime_id", None),
    ("pro", "get", "/v1/fobs", "list_fobs", R, None, None),
    ("pro", "get", "/v1/fobs/{id}", "get_fob", R, "fob_id", None),
    ("pro", "patch", "/v1/fobs/{id}", "update_fob", W, "fob_id", None),
    ("pro", "get", "/v1/bridges", "list_bridges", R, None, None),
    ("pro", "get", "/v1/bridges/{id}", "get_bridge", R, "bridge_id", None),
    ("pro", "patch", "/v1/bridges/{id}", "update_bridge", W, "bridge_id", None),
    ("pro", "get", "/v1/link-stations", "list_link_stations", R, None, None),
    (
        "pro",
        "get",
        "/v1/link-stations/{id}",
        "get_link_station",
        R,
        "link_station_id",
        None,
    ),
    (
        "pro",
        "patch",
        "/v1/link-stations/{id}",
        "update_link_station",
        W,
        "link_station_id",
        None,
    ),
    ("pro", "get", "/v1/arm-profiles", "list_arm_profiles", R, None, None),
    ("pro", "post", "/v1/arm-profiles", "create_arm_profile", W, None, None),
    (
        "pro",
        "patch",
        "/v1/arm-profiles/settings",
        "set_active_arm_profile",
        W,
        None,
        None,
    ),
    (
        "pro",
        "patch",
        "/v1/arm-profiles/{id}",
        "update_arm_profile",
        W,
        "arm_profile_id",
        None,
    ),
    (
        "pro",
        "delete",
        "/v1/arm-profiles/{id}",
        "delete_arm_profile",
        D,
        "arm_profile_id",
        None,
    ),
    ("pro", "post", "/v1/arm-profiles/enable", "arm_alarm", W, None, None),
    ("pro", "post", "/v1/arm-profiles/disable", "disarm_alarm", W, None, None),
    (
        "pro",
        "get",
        "/v1/external/arm-profiles",
        "list_external_arm_profiles",
        R,
        None,
        None,
    ),
    (
        "pro",
        "post",
        "/v1/external/arm-profiles",
        "create_external_arm_profile",
        W,
        None,
        None,
    ),
    (
        "pro",
        "get",
        "/v1/external/arm-profiles/{id}",
        "get_external_arm_profile",
        R,
        "arm_profile_id",
        None,
    ),
    (
        "pro",
        "patch",
        "/v1/external/arm-profiles/{id}",
        "update_external_arm_profile",
        W,
        "arm_profile_id",
        None,
    ),
    (
        "pro",
        "delete",
        "/v1/external/arm-profiles/{id}",
        "delete_external_arm_profile",
        D,
        "arm_profile_id",
        None,
    ),
    (
        "pro",
        "post",
        "/v1/external/arm-profiles/{id}/actions/arm",
        "arm_external_arm_profile",
        W,
        "arm_profile_id",
        None,
    ),
    (
        "pro",
        "post",
        "/v1/external/arm-profiles/{id}/actions/disarm",
        "disarm_external_arm_profile",
        W,
        "arm_profile_id",
        None,
    ),
    (
        "pro",
        "post",
        "/v1/alarm-manager/webhook/{id}",
        "trigger_alarm_manager_webhook",
        W,
        "webhook_id",
        None,
    ),
    ("pro", "get", "/v1/files/{fileType}", "list_device_asset_files", R, None, None),
    ("pro", "get", "/v1/users", "list_protect_users", R, None, None),
    ("pro", "get", "/v1/users/{id}", "get_protect_user", R, "user_id", None),
    ("pro", "get", "/v1/ulp-users", "list_identity_users", R, None, None),
    ("pro", "get", "/v1/ulp-users/{id}", "get_identity_user", R, "user_id", None),
]

DESC_OVERRIDE = {
    "authorize_guest_access": (
        "Authorize a connected client on a guest (hotspot) network, optionally "
        "with time, data and rate limits."
    ),
    "unauthorize_guest_access": "Revoke a connected client's guest network authorization.",
    "restart_device": "Restart an adopted device.",
    "power_cycle_port": "Power-cycle PoE on one port of an adopted switch or gateway.",
}

SPEC_FILES = {"sm": "sitemanager.json", "net": "network.json", "pro": "protect.json"}


def load_spec(app):
    if SPECS:
        return json.loads(Path(SPECS, SPEC_FILES[app]).read_text())
    with urllib.request.urlopen(SPEC_URLS[app], timeout=30) as resp:
        return json.load(resp)


SPECS_BY_APP = {app: load_spec(app) for app in SPEC_FILES}

PATH_NAMES = {
    "siteId": "site_id",
    "aclRuleId": "acl_rule_id",
    "clientId": "client_id",
    "deviceId": "device_id",
    "portIdx": "port_idx",
    "dnsPolicyId": "dns_policy_id",
    "firewallPolicyId": "firewall_policy_id",
    "firewallZoneId": "firewall_zone_id",
    "voucherId": "voucher_id",
    "networkId": "network_id",
    "lagId": "lag_id",
    "mcLagDomainId": "mc_lag_domain_id",
    "switchStackId": "switch_stack_id",
    "trafficMatchingListId": "traffic_matching_list_id",
    "wifiBroadcastId": "wifi_broadcast_id",
    "outputId": "output_id",
    "slot": "slot",
    "fileType": "file_type",
    "type": "interval",
}
# Path params the Site Manager names "id".
SM_ID_NAMES = {"get_host": "host_id"}
SM_DEFAULT_ID = "sd_wan_config_id"

URL_RE = re.compile(r"\(?\s*https?://\S+")


def clean(text):
    text = URL_RE.sub("", text or "").strip()
    text = re.sub(r"<br\s*/?>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


class Converter:
    def __init__(self, spec):
        self.spec = spec

    def ref(self, ref):
        return self.spec["components"]["schemas"][ref.split("/")[-1]]

    def convert(self, node, stack=()):
        if not isinstance(node, dict):
            return {}
        if "$ref" in node:
            name = node["$ref"]
            if name in stack or len(stack) > 12:
                return {"type": "object"}
            out = self.convert(self.ref(name), stack + (name,))
            for key in ("description",):
                if key in node:
                    out[key] = clean(node[key])
            return out
        if "allOf" in node:
            merged = {"type": "object", "properties": {}, "required": []}
            for part in node["allOf"]:
                target = part
                if "$ref" in part:
                    if part["$ref"] in stack:
                        continue
                    target = self.ref(part["$ref"])
                    stack2 = stack + (part["$ref"],)
                    if "discriminator" in target:
                        # Base of a discriminated union: keep its own fields only.
                        target = {
                            k: v for k, v in target.items() if k != "discriminator"
                        }
                else:
                    stack2 = stack
                sub = self.convert(target, stack2)
                merged["properties"].update(sub.get("properties", {}))
                merged["required"] += [
                    r for r in sub.get("required", []) if r not in merged["required"]
                ]
                if sub.get("description") and "description" not in merged:
                    merged["description"] = sub["description"]
            merged["required"] += [
                r for r in node.get("required", []) if r not in merged["required"]
            ]
            if node.get("description"):
                merged["description"] = clean(node["description"])
            if not merged["required"]:
                del merged["required"]
            return merged
        if "discriminator" in node:
            prop = node["discriminator"]["propertyName"]
            mapping = node["discriminator"].get("mapping", {})
            props = {}
            for key, ref in mapping.items():
                if ref in stack:
                    continue
                variant = self.convert({"$ref": ref}, stack)
                for name, schema in variant.get("properties", {}).items():
                    props.setdefault(name, schema)
            base = {k: v for k, v in node.items() if k != "discriminator"}
            base_conv = self.convert(base, stack)
            props.update(
                {k: v for k, v in base_conv.get("properties", {}).items() if k != prop}
            )
            disc_desc = (
                base_conv.get("properties", {}).get(prop, {}).get("description", "")
            )
            props[prop] = {
                "type": "string",
                "enum": sorted(mapping),
                "description": clean(
                    f"{disc_desc} Selects the variant; other fields depend on it.".strip()
                ),
            }
            out = {"type": "object", "properties": props, "required": [prop]}
            if node.get("description"):
                out["description"] = clean(node["description"])
            return out
        out = {}
        for key in (
            "type",
            "enum",
            "format",
            "minimum",
            "maximum",
            "minLength",
            "maxLength",
            "pattern",
            "minItems",
            "maxItems",
            "uniqueItems",
            "default",
            "const",
        ):
            if key in node:
                out[key] = node[key]
        if "description" in node:
            out["description"] = clean(node["description"])
        elif "title" in node:
            out["description"] = clean(node["title"])
        if "items" in node:
            out["items"] = self.convert(node["items"], stack)
        if "properties" in node:
            out["properties"] = {
                k: self.convert(v, stack) for k, v in node["properties"].items()
            }
            out.setdefault("type", "object")
        if "required" in node and "properties" in node:
            out["required"] = list(node["required"])
        for comb in ("oneOf", "anyOf"):
            if comb in node:
                out[comb] = [self.convert(v, stack) for v in node[comb]]
        if node.get("nullable"):
            if isinstance(out.get("type"), str):
                out["type"] = [out["type"], "null"]
        if isinstance(node.get("additionalProperties"), dict):
            out["additionalProperties"] = self.convert(
                node["additionalProperties"], stack
            )
        if out.get("type") == "integer" and "format" in out:
            del out["format"]
        return out


def param_wire(p, spec):
    if "$ref" in p:
        p = spec["components"]["parameters"][p["$ref"].split("/")[-1]]
    return p


APP_LABEL = {"sm": "Site Manager", "net": "UniFi Network", "pro": "UniFi Protect"}
OPS, CAPS, ANN = {}, [], {}

for app, method, path, name, effect, pid, fixed in TABLE:
    spec = SPECS_BY_APP[app]
    conv = Converter(spec)
    op = spec["paths"][path][method]
    cap_id = f"unifi.{name}"
    assert cap_id not in OPS, cap_id
    props, required = {}, []
    if app != "sm":
        props["console_id"] = {
            "type": "string",
            "description": "Console (host) id from list_hosts",
            "x-enum-from": "unifi.list_hosts",
            "x-enum-value-path": "$.data[*].id",
            "x-enum-label-path": "$.data[*].reportedState.hostname",
        }
        required.append("console_id")
    new_path = path
    query = []
    for raw in op.get("parameters", []) + spec["paths"][path].get("parameters", []):
        p = param_wire(raw, spec)
        schema = conv.convert(p.get("schema", {}))
        if p.get("description"):
            schema["description"] = clean(p["description"])
        if p["in"] == "path":
            if p["name"] == "id":
                local = pid or (
                    SM_ID_NAMES.get(name, SM_DEFAULT_ID) if app == "sm" else None
                )
                assert local, (cap_id, path)
            else:
                local = PATH_NAMES[p["name"]]
            new_path = new_path.replace("{" + p["name"] + "}", "{" + local + "}")
            if local == "site_id":
                schema.setdefault("description", "Site id from list_sites")
                schema["x-enum-from"] = "unifi.list_sites"
                schema["x-enum-value-path"] = "$.data[*].id"
                schema["x-enum-label-path"] = "$.data[*].name"
            props[local] = schema
            required.append(local)
        elif p["in"] == "query":
            local = p["name"].removesuffix("[]")
            query.append(local if local == p["name"] else f"{local}:{p['name']}")
            props[local] = schema
            if p.get("required"):
                required.append(local)
    if name == "get_isp_metrics" or name == "query_isp_metrics":
        props["interval"]["enum"] = ["5m", "1h"]
    has_body = False
    if fixed:
        variant = conv.convert({"$ref": f"#/components/schemas/{fixed}"})
        action_value = None
        for k, v in variant.get("properties", {}).items():
            if k == "action":
                continue
            props[k] = v
        required += [
            r
            for r in variant.get("required", [])
            if r != "action" and r not in required
        ]
        for sname, s in spec["components"]["schemas"].items():
            mapping = s.get("discriminator", {}).get("mapping", {})
            for key, ref in mapping.items():
                if ref.endswith("/" + fixed):
                    action_value = key
        assert action_value, fixed
        fixed_body = {"action": action_value}
        has_body = True
    else:
        fixed_body = None
        rb = op.get("requestBody", {}).get("content", {}).get("application/json")
        if rb:
            body = conv.convert(rb["schema"])
            for k, v in body.get("properties", {}).items():
                assert k not in props, (cap_id, k)
                props[k] = v
            required += [r for r in body.get("required", []) if r not in required]
            has_body = True
    desc = clean(op.get("description") or op.get("summary") or name)
    summary = clean(op.get("summary") or "")
    if summary and not desc.lower().startswith(summary.lower()):
        desc = f"{summary}. {desc}" if desc != summary else summary
    if len(desc) > 600:
        cut = desc[:600]
        desc = cut[: cut.rfind(". ") + 1] if ". " in cut else cut
    desc = DESC_OVERRIDE.get(name, desc)
    desc = f"{APP_LABEL[app]}: {desc}"
    schema = {"type": "object", "properties": props}
    if required:
        schema["required"] = required
    CAPS.append(
        {
            "capability_id": cap_id,
            "provider": "unifi",
            "description": desc,
            "parameter_schema": schema,
            "required_scopes": [],
        }
    )
    OPS[cap_id] = dict(
        app=app,
        method=method.upper(),
        path=new_path,
        query=tuple(query),
        body=has_body,
        fixed=fixed_body,
        binary=(name == "get_camera_snapshot"),
    )
    ann = {"effect": effect}
    scopes = {}
    if app != "sm":
        scopes["console_id"] = "console"
    if "site_id" in props:
        scopes["site_id"] = "site"
    if name == "get_host":
        scopes["host_id"] = "console"
    if scopes:
        ann["scopes"] = scopes
    ANN[cap_id] = ann

# Guard against urls ending up in source the egress detector scans.
blob = json.dumps(CAPS)
assert "https://" not in blob and "http://" not in blob

HEADER_CAPS = '''"""UniFi connector capability declarations.

Generated by ``../scripts/generate_unifi.py`` from Ubiquiti's OpenAPI
documents for the Site Manager API (v1.0.0), the Network Integration API
(v11.0.104) and the Protect Integration API (v7.4.112). Network and Protect
calls go through the Site Manager cloud connector, so each takes the
``console_id`` to proxy to.
"""

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

'''

with open(OUT / "capabilities.py", "w") as f:
    f.write(HEADER_CAPS)
    f.write("CAPABILITIES = ")
    f.write(pprint.pformat(CAPS, indent=1, width=88, sort_dicts=False))
    f.write("\n\nCAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)\n")

with open(OUT / "operations.py", "w") as f:
    f.write('''"""Declarative routes for every UniFi capability.

Generated by ``../scripts/generate_unifi.py``. Each ``Op`` maps a capability to one HTTP call. ``app`` picks the base path:
``sm`` is the Site Manager API itself, ``net`` and ``pro`` are the Network
and Protect integration APIs reached through the cloud connector. ``{name}``
placeholders in ``path`` are filled from params and percent-encoded.
``query`` entries are ``"param"`` or ``"param:wire_name"``. With ``body``,
every other param is sent as the JSON body, merged over ``fixed``.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Op:
    app: str
    method: str
    path: str
    query: tuple = ()
    body: bool = False
    fixed: dict | None = None
    binary: bool = False


OPS = {
''')
    for cap_id, o in OPS.items():
        args = [repr(o["app"]), repr(o["method"]), repr(o["path"])]
        if o["query"]:
            args.append(f"query={o['query']!r}")
        if o["body"]:
            args.append("body=True")
        if o["fixed"]:
            args.append(f"fixed={o['fixed']!r}")
        if o["binary"]:
            args.append("binary=True")
        f.write(f"    {cap_id!r}: Op({', '.join(args)}),\n")
    f.write("}\n")

with open(OUT / "annotations.py", "w") as f:
    f.write('''"""Effect and scope annotations for the UniFi capabilities.

Generated by ``../scripts/generate_unifi.py``.
"""

SCOPE_ROLES = [
    {
        "name": "console",
        "label": "UniFi console",
        "description": (
            "Console (host) id the Network and Protect calls are proxied to, "
            "as list_hosts returns it"
        ),
        "case_insensitive": False,
    },
    {
        "name": "site",
        "label": "UniFi Network site",
        "description": "Network site id as list_sites returns it",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
''')
    for cap_id in sorted(ANN):
        f.write(f"    {cap_id!r}: {ANN[cap_id]!r},\n")
    f.write("}\n")

print(len(CAPS), "capabilities")
