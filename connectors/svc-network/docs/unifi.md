# UniFi

`connector-unifi` covers UniFi Site Manager, UniFi Network and UniFi Protect
through Ubiquiti's official APIs. Every call goes to `api.ui.com`, so the sat
needs that one egress host and no route to your LAN.

- **Site Manager** tools (`list_hosts`, `list_fleet_devices`,
  `get_isp_metrics`, ...) read fleet data across every console the key can see.
- **Network** and **Protect** tools take a `console_id` and are proxied by the
  Site Manager cloud connector to that console's integration API.

## Setup

1. Sign in at unifi.ui.com, open **API**, and create an API key.
2. `sat init unifi`. Limit **UniFi console** to the console ids the sat may
   touch (`list_hosts` returns them), and optionally **UniFi Network site**.
3. `sat auth <name>` and paste the key.

The console must run UniFi OS 5.0.3 or later and be online and linked to
UI.com. Ubiquiti limits the cloud connector to 100 requests a minute per
console, 25 seconds per request and 10 MB per response. Calls through it are
slower than local calls.

## Limits

- Limiting the console leaves out the Site Manager fleet tools, because they
  read every console the key can see.
- Not exposed: Protect's websocket subscriptions, device asset uploads, and
  the raw connector passthrough, which would bypass per-tool policy.
- `get_camera_snapshot` returns the JPEG as base64.
