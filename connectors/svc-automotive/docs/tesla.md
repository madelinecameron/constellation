# Tesla Connector Spec

**Provider ID:** `tesla`
**Category:** `CategoryOther`
**Auth flow:** `FlowGenericOAuth2`
**Status:** Spec draft — 2026-05-29

## Summary
Read vehicle telemetry (charge, climate, drive, location, eligible upgrades, nearby Superchargers, service appointment data), read Powerwall / Solar live status and history, and issue the full set of vehicle and energy commands via the Tesla Fleet API. Writes are routed through Tesla's `vehicle-command` HTTP proxy, which signs requests with the partner's secp256r1 ECDSA key before forwarding to the regional Fleet API.

## Provider config

```go
"tesla": {
    ID:              "tesla",
    DisplayName:     "Tesla",
    Description:     "Read Tesla vehicle and energy-product data; send vehicle commands via the Fleet API",
    Category:        CategoryOther,
    AuthFlow:        FlowGenericOAuth2,
    AuthorizeURL:    "https://auth.tesla.com/oauth2/v3/authorize",
    TokenURL:        "https://fleet-auth.prd.vn.cloud.tesla.com/oauth2/v3/token",
    ClientIDEnv:     "TESLA_CLIENT_ID",
    ClientSecretEnv: "TESLA_CLIENT_SECRET",
},
```

## Auth setup (operator notes)

1. Apply for Fleet API access at https://developer.tesla.com. Tesla approves on a per-domain basis; you get a `client_id` / `client_secret` pair after approval.
2. Set the OAuth redirect URI to `{host}/v1/integrations/tesla/connect/callback` in the Tesla developer portal.
3. Populate `TESLA_CLIENT_ID` and `TESLA_CLIENT_SECRET` in the backend environment.
4. **Generate a partner EC keypair** (secp256r1):
   ```sh
   openssl ecparam -name prime256v1 -genkey -noout -out tesla-partner.key
   openssl ec -in tesla-partner.key -pubout -out tesla-partner.pub.pem
   ```
   Host the public key at `https://<your-domain>/.well-known/appspecific/com.tesla.3p.public-key.pem`. The backend serves it from `TESLA_PARTNER_PUBLIC_KEY_PATH`.
5. **Register your partner account** with Tesla per region:
   ```sh
   curl -X POST 'https://fleet-api.prd.na.vn.cloud.tesla.com/api/1/partner_accounts' \
     -H "Authorization: Bearer $PARTNER_TOKEN" \
     -d '{"domain":"<your-domain>"}'
   ```
6. **Pair the virtual key** with each end-user vehicle by opening `https://tesla.com/_ak/<your-domain>` in the Tesla mobile app on a paired phone, accepting, and confirming in-vehicle. Without pairing, signed commands cannot reach the car.
7. **Provision the vehicle-command proxy.** Run `docker.io/tesla/vehicle-command:latest` (Tesla publishes to Docker Hub, not GHCR) with the partner private key mounted; set `TESLA_COMMAND_PROXY_URL=https://tesla-proxy:4443` on the connector container. Without this, all write capabilities return `tesla_command_proxy_unconfigured`.

The backend stores the bearer token, refresh token, and resolved `fleet_api_base_url` in encrypted credentials JSON. Tesla shards the Fleet API by user region (NA, EU, AP); the OAuth response indicates the user's region. Adapter defaults to NA (`https://fleet-api.prd.na.vn.cloud.tesla.com`) when missing.

## Capabilities

47 total: 14 reads + 33 writes. Reads hit the regional Fleet API directly. Writes route through the proxy (which signs) except `wake_up`, which Tesla exempts from signing.

### Reads — `vehicle_device_data`

| Capability | HTTP |
|---|---|
| `tesla.list_vehicles` | `GET /api/1/vehicles` |
| `tesla.get_vehicle` | `GET /api/1/vehicles/{tag}` |
| `tesla.get_vehicle_data` | `GET /api/1/vehicles/{tag}/vehicle_data?endpoints=...` |
| `tesla.get_charge_state` | `vehicle_data?endpoints=charge_state` |
| `tesla.get_climate_state` | `vehicle_data?endpoints=climate_state` |
| `tesla.get_drive_state` | `vehicle_data?endpoints=drive_state` |
| `tesla.get_eligible_upgrades` | `GET /api/1/dx/vehicles/{tag}/upgrades` |
| `tesla.get_nearby_superchargers` | `GET /api/1/vehicles/{tag}/nearby_charging_sites` |
| `tesla.get_service_data` | `GET /api/1/vehicles/{tag}/service_data` |
| `tesla.get_vehicle_data_cached` | `GET /api/1/vehicles/{tag}/vehicle_data_cached` (never wakes the car; no drive/location data) |
| `tesla.get_fleet_status` | `POST /api/1/vehicles/fleet_status` (`vins` array; key pairing + firmware) |
| `tesla.get_fleet_telemetry_config` | `GET /api/1/vehicles/{tag}/fleet_telemetry_config` |
| `tesla.get_fleet_telemetry_errors` | `GET /api/1/vehicles/{tag}/fleet_telemetry_errors` |

`tesla.list_vehicles` accepts optional `page` / `per_page` (Tesla default page size is 100).

`vehicle_tag` resolver-binds to `tesla.list_vehicles` via VIN. It must be an alphanumeric VIN or numeric id; anything else is rejected before a request is made.

### Reads — `vehicle_location`, `user_data`, `energy_device_data`

| Capability | HTTP |
|---|---|
| `tesla.get_location` | `vehicle_data?endpoints=location_data` (separate scope) |
| `tesla.get_user_profile` | `GET /api/1/users/me` |
| `tesla.list_products` | `GET /api/1/products` (vehicles + energy sites) |
| `tesla.energy_live_status` | `GET /api/1/energy_sites/{site_id}/live_status` |
| `tesla.energy_history` | `GET /api/1/energy_sites/{site_id}/history?kind=energy|power|self_consumption&period=day|week|month|year|lifetime&start_date&end_date&time_zone` |

`site_id` resolver-binds to `tesla.list_products` filtered by `energy_site_id` presence.

### Writes — Fleet Telemetry config (`vehicle_device_data`, direct)

| Capability | HTTP |
|---|---|
| `tesla.delete_fleet_telemetry_config` | `DELETE /api/1/vehicles/{tag}/fleet_telemetry_config` (destructive, needs `confirm`) |

Tesla puts this delete under the `vehicle_device_data` scope, so the default read scope option also enables it. Its label says so, and the capability asks for confirmation.

### Writes — `vehicle_charging_cmds` (via proxy)

`tesla.charge_start`, `tesla.charge_stop`, `tesla.set_charge_limit` (`percent` 50-100), `tesla.set_charging_amps` (`charging_amps` 0-80), `tesla.add_charge_schedule` (`time` minutes-after-midnight, `days` named-group or weekday, `charging_state`), `tesla.remove_charge_schedule`.

### Writes — `vehicle_cmds` (via proxy)

`tesla.wake_up` (direct, no proxy — signing-exempt), `tesla.lock`, `tesla.unlock`, `tesla.actuate_trunk` (`front`|`rear`), `tesla.honk_horn`, `tesla.flash_lights`, `tesla.climate_start` / `climate_stop`, `tesla.set_temps`, `tesla.heated_seat_request` (heater 0/1/2/4/5, level 0-3), `tesla.add_precondition_schedule` / `remove_precondition_schedule`, `tesla.window_control` (`vent`|`close`), `tesla.sunroof_control` (`vent`|`close`|`stop`, direct REST), `tesla.set_sentry_mode`, `tesla.set_valet_mode` (`on` bool, optional `password` 4-digit pin), `tesla.reset_valet_pin`, `tesla.adjust_volume` (0-11), `tesla.media_next_track` / `media_prev_track` / `media_toggle_playback`, `tesla.set_navigation_destination` / `set_navigation_gps` / `set_navigation_route`.

**Destructive (require `confirm: true` param):** `tesla.lock`, `tesla.unlock`, `tesla.actuate_trunk`, `tesla.charge_stop`, `tesla.climate_stop`, `tesla.set_valet_mode`, `tesla.reset_valet_pin`, `tesla.window_control` (when `vent`→`close` reverses), `tesla.sunroof_control`.

### Writes — added vehicle commands (via proxy)

| Capability | Command | Scope |
|---|---|---|
| `tesla.set_scheduled_charging` | `set_scheduled_charging` (`enable`, `time` minutes after midnight) | `vehicle_charging_cmds` |
| `tesla.set_scheduled_departure` | `set_scheduled_departure` (`enable`, `departure_time`, `end_off_peak_time`, preconditioning / off-peak flags) | `vehicle_charging_cmds` |
| `tesla.open_tonneau` / `close_tonneau` / `stop_tonneau` | Cybertruck tonneau cover | `vehicle_cmds` |
| `tesla.set_low_power_mode` | `set_low_power_mode` (`enable`) | `vehicle_cmds` |
| `tesla.keep_accessory_power_mode` | `keep_accessory_power_mode` (`enable`) | `vehicle_cmds` |
| `tesla.media_volume_up` | `media_volume_up` | `vehicle_cmds` |
| `tesla.parental_controls_activate` / `parental_controls_deactivate` | `pin` (4 digits) | `vehicle_cmds` |
| `tesla.parental_controls_enable_setting` | `setting` (SpeedLimit, Acceleration, SafetyFeatures, Curfew, BrowserBlocked, TheaterBlocked, ArcadeBlocked), `enable` | `vehicle_cmds` |
| `tesla.parental_controls_set_speed_limit` | `limit_mph` | `vehicle_cmds` |
| `tesla.parental_controls_clear_pin_admin` | no body; needs `confirm` | `vehicle_cmds` |

Tesla marks `set_scheduled_charging` and `set_scheduled_departure` as not recommended from firmware 2024.26; use `add_charge_schedule` / `add_precondition_schedule` on newer cars. Parental Controls settings and speed limit can only be changed while Parental Controls is inactive.

**Destructive:** `tesla.open_tonneau`, `tesla.close_tonneau`, `tesla.parental_controls_clear_pin_admin` (needs `confirm`).

### Commands sent direct to the Fleet REST API

The proxy answers these with `invalid_command`, so the adapter posts them to `/api/1/vehicles/{tag}/command/{cmd}` on the regional Fleet API. A car that requires the Vehicle Command protocol for one of them returns 403; the adapter reports that as `BAD_REQUEST` with the command name, not `INVALID_TOKEN`.

| Capability | Command |
|---|---|
| `tesla.sunroof_control` | `sun_roof_control` (`state` vent, close, stop) |
| `tesla.steering_wheel_heat_level_request` | `remote_steering_wheel_heat_level_request` (`level` 0-3) |
| `tesla.auto_steering_wheel_heat_climate_request` | `remote_auto_steering_wheel_heat_climate_request` (`on`) |
| `tesla.upcoming_calendar_entries` | `upcoming_calendar_entries` (`calendar_data`) |
| navigation capabilities | see Provider notes |

### Signed command passthrough

`tesla.send_signed_command` posts a caller-built, caller-signed `RoutableMessage` (base64) to `POST /api/1/vehicles/{tag}/signed_command` on the Fleet API and returns the car's base64 response. It skips the proxy. The caller holds the key and builds the protobuf, so the connector cannot see which command it carries. It is in the `vehicle_cmds` scope only and is marked destructive.

### Charging history

| Capability | HTTP |
|---|---|
| `tesla.list_charging_history` | `GET /api/1/dx/charging/history` |
| `tesla.get_charging_invoice` | `GET /api/1/dx/charging/invoice/{id}` |

Tesla returns the invoice as a PDF. `get_charging_invoice` returns `invoice: {invoice_id, content_type, size_bytes, content_base64}` and rejects files over 3 MB, so the base64 response stays under the 4 MiB gRPC message limit. If Tesla answers with JSON instead, its `response` is passed through unchanged. `invoice_id` is the `contentId` of an invoice on a charging history session.

`site_id`, `invoice_id` and `invitation_id` must contain only letters, digits, `-` or `_`. Anything else is rejected before a request is made.

### Writes — `energy_cmds` (via proxy)

| Capability | HTTP |
|---|---|
| `tesla.set_backup_reserve` | `POST /api/1/energy_sites/{site_id}/backup` (`backup_reserve_percent` 0-100) |
| `tesla.set_operation_mode` | `POST /api/1/energy_sites/{site_id}/operation` (`default_real_mode` self_consumption|autonomous|backup) |
| `tesla.set_storm_mode` | `POST /api/1/energy_sites/{site_id}/storm_mode` |

## Not covered

| Endpoint | Reason |
|---|---|
| `POST /api/1/vehicles/fleet_telemetry_config`, `.../fleet_telemetry_config_jws` | Points the car's streaming telemetry at a partner-run server. Streaming-only feature, and it would let an agent send location data to any host. |
| `GET /api/1/vehicles/{vin}/specs`, `POST /api/1/dx/vehicles/pricing` | Partner token only / billed per call. |
| `/api/1/dx/enterprise/v1/{vin}/roles`, `.../payer`, `GET /api/1/dx/charging/sessions` | Enterprise / business fleet accounts only. |
| `set_managed_charge_current_request`, `set_managed_charger_location`, `set_managed_scheduled_charging_time` | Business fleet managed charging. |
| `/api/1/partner_accounts*` | Partner (client-credentials) token, not the user OAuth flow. |

## Scope options

| Scope | Default | Capabilities |
|---|---|---|
| `openid` | ✓ required | identity, list_vehicles, list_products, etc. |
| `offline_access` | ✓ required | refresh-token issuance |
| `user_data` | ✓ | `get_user_profile`, `list_products` |
| `vehicle_device_data` | ✓ | all vehicle reads except location |
| `vehicle_location` | off | `get_location` |
| `vehicle_charging_cmds` | off | charging writes |
| `vehicle_cmds` | off | all other vehicle writes |
| `energy_device_data` | ✓ | energy reads |
| `energy_cmds` | off | energy writes |

## Verify method

**Probe:** `tesla.get_user_profile` (`GET {regional_base_url}/api/1/users/me`), called once via `probe_verify`. No other capability is tried. It also confirms the resolved regional base URL is correct (Tesla shards by region: `fleet-api.prd.na.vn.cloud.tesla.com`, `…eu.vn…`, etc.).

**Credentials exercised:** the OAuth2 access token in `Authorization: Bearer` AND the resolved regional base URL (verify is the canonical check that the user's home region still routes correctly — region can change if the operator's Tesla account is migrated).

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect" (Tesla access tokens are 8h-lived; standard `FlowGenericOAuth2` refresh runs before verify).
- 403 → `INVALID_TOKEN` (Tesla revoked app authorization — common after the owner toggles "Third-Party Apps" in the Tesla app).
- 421 with `region` redirect → `BAD_REQUEST` with hint to update the stored region.
- 429 → `RATE_LIMITED` (transient; Tesla Fleet API enforces per-token daily caps).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** `get_user_profile` is parameterless and works as the verify hook directly. No new capability needed — verify is also the right place to detect regional migration via the 421 redirect.

## Provider notes

- **Vehicle-command proxy is mandatory for writes.** All `vehicle_cmds` and `vehicle_charging_cmds` calls must be ECDSA-signed (secp256r1) and routed through the upstream `tesla-http-proxy`. We do not sign in-process; the proxy holds the key. If `TESLA_COMMAND_PROXY_URL` is unset, write capabilities fail with structured `tesla_command_proxy_unconfigured` errors. Reads are unaffected.
- **Regional base URLs.** Tesla shards by region (NA/EU/AP). The backend must persist `fleet_api_base_url` from the OAuth response; defaults to NA if missing.
- **`wake_up` is the signing-exempt outlier.** Routes direct to Fleet API even when proxy is configured — calling a sleeping vehicle through the proxy times out otherwise.
- **Navigation commands go direct to the Fleet REST API, not the proxy** — but they are *not* uniform, and the proxy can't help:
  - `navigation_gps_request` — signing-exempt; works direct with `{lat, lon, order?}`. **This is the reliable nav path.** The proxy does not implement it (returns `invalid_command`).
  - `navigation_request` (free-text destination) — the proxy explicitly bounces it back with `command requires using the REST API`; sent direct, Tesla's server-side geocoding frequently returns **upstream 500s**. Unreliable. The adapter auto-promotes a `'lat,lon'` destination to `navigation_gps_request`.
  - `navigation_waypoints_request` — requires the Vehicle Command protocol, which the proxy does **not** implement (`invalid_command`); sent direct, Tesla returns **403**. `tesla.set_navigation_waypoints` sends it raw (`waypoints` as Google Place IDs, joined as `refId:<id>,...`) for cars that still accept it over REST; a 403 comes back as `BAD_REQUEST`. `set_navigation_route` is the reliable path: it fans each stop out through `navigation_gps_request` in order and requires `'lat,lon'` waypoints.
  - `navigation_sc_request` — supercharger by id; direct-only.
  - Because the shared `HTTPClient` maps every 401/403 to `INVALID_TOKEN` (→ "reconnect the integration"), nav commands run through `_nav_command`, which treats a 403 body as a command-level rejection (`BAD_REQUEST`) so a valid token is never reported as revoked. A real 401 still flows through as `INVALID_TOKEN`.
- **Per-region partner registration.** A separate `POST /partner_accounts` per region you serve. Without it, signed commands return 403 even with paired keys.
- **Virtual key pairing per vehicle.** Owners must complete an in-app pairing flow per car. Without pairing, even valid signatures get rejected. This is a UX cliff worth surfacing in the Connect modal.
- **`vehicle_tag` accepts VIN or numeric id.** Adapter accepts `vehicle_tag`, `vin`, `id`, `id_s`, or `vehicle_id`; coerces to string.
- **HVAC `set_temps` takes both driver and passenger.** Tesla requires both even if equal; agents that send only one get 400.
- **Volume range is 0-11.** Tesla's literal API range — not a typo.
- **`heater` indexing has a gap:** 0/1/2/4/5 (skips 3). Schema enum reflects this.

