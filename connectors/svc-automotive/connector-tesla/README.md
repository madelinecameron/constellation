# connector-tesla

Tesla Fleet API connector for the ClawBand integration platform.

Implements vehicle reads (status, charge, climate, location, eligible upgrades,
nearby superchargers, service data), user/product reads, energy-product reads,
and the full vehicle-command and energy-command surface — 45 capabilities in
total (14 read + 31 write).

## Architecture

| Direction | Path |
|---|---|
| Reads | Adapter -> regional Fleet API base URL (`fleet-api.prd.<region>.vn.cloud.tesla.com`). |
| Writes | Adapter -> Tesla `vehicle-command` HTTP proxy (`TESLA_COMMAND_PROXY_URL`) -> signed -> Fleet API. |
| `wake_up` | Adapter -> regional Fleet API directly. Wake-up is exempt from signing per Tesla's docs. |

The proxy handles all secp256r1 ECDSA signing of vehicle commands. We do not
ship signing keys into the connector image — the proxy holds them.

## Required env vars

| Var | Purpose | Default |
|---|---|---|
| `TESLA_COMMAND_PROXY_URL` | URL of a running Tesla vehicle-command HTTP proxy | unset (writes fail with `tesla_command_proxy_unconfigured`) |

## Stored credentials

The OAuth flow stores the bearer token plus optional regional overrides in the
encrypted credentials JSON:

```json
{
  "access_token": "…",
  "refresh_token": "…",
  "fleet_api_base_url": "https://fleet-api.prd.eu.vn.cloud.tesla.com"
}
```

`fleet_api_base_url` defaults to NA (`https://fleet-api.prd.na.vn.cloud.tesla.com`)
when missing. Tesla's API issuer claim in the OAuth token response indicates
the user's region; the backend should populate this field after exchanging the
authorization code.

## Setup checklist (production)

1. **Apply for Fleet API access** at
   <https://developer.tesla.com>. You'll get a `client_id` / `client_secret`
   pair after Tesla approves your application.

2. **Generate a partner EC keypair** (secp256r1):

   ```sh
   openssl ecparam -name prime256v1 -genkey -noout -out tesla-partner.key
   openssl ec -in tesla-partner.key -pubout -out tesla-partner.pub.pem
   ```

   Keep the private key in a secure secret store. Mount the public key into
   the backend at the path named by `TESLA_PARTNER_PUBLIC_KEY_PATH` so the
   backend's
   `/.well-known/appspecific/com.tesla.3p.public-key.pem`
   route serves it.

3. **Host the public key** at
   `https://<your-domain>/.well-known/appspecific/com.tesla.3p.public-key.pem`.
   Tesla fetches this when partners are registered. The backend in this repo
   serves it for you once you set `TESLA_PARTNER_PUBLIC_KEY_PATH`.

4. **Register your partner account** with Tesla:

   ```sh
   curl -X POST 'https://fleet-api.prd.na.vn.cloud.tesla.com/api/1/partner_accounts' \
     -H "Authorization: Bearer $PARTNER_TOKEN" \
     -H 'Content-Type: application/json' \
     -d '{"domain":"<your-domain>"}'
   ```

   Repeat per region (NA, EU, AP) you support.

5. **Pair the virtual key** with each user's vehicle. The user must open
   `https://tesla.com/_ak/<your-domain>` in the Tesla mobile app on a paired
   phone, accept, and confirm in-vehicle. Without pairing, no signed commands
   reach the car.

6. **Provision the vehicle-command proxy** (only needed for writes). The
   easiest path is to run Tesla's upstream image from Docker Hub (Tesla
   does not publish to GHCR — only `docker.io/tesla/vehicle-command`):

   ```sh
   docker run -d --name tesla-proxy \
     -p 4443:4443 \
     -v "$PWD/tesla-partner.key:/keys/partner.key:ro" \
     docker.io/tesla/vehicle-command:latest \
     tesla-http-proxy -tls-key /keys/partner.key -port 4443
   ```

   Then set `TESLA_COMMAND_PROXY_URL=https://tesla-proxy:4443` on the connector
   container. The proxy serves HTTPS; the connector accepts a self-signed
   in-cluster cert. (Compose users: `docker compose --profile tesla-write up`
   enables the proxy service shipped in the main repo's `docker-compose.yml`.)

If the proxy is not running, all write capabilities return:

```json
{ "code": "BAD_REQUEST",
  "message": "tesla_command_proxy_unconfigured: …" }
```

Reads are unaffected.

## Capabilities

### Reads (`vehicle_device_data`)

| ID | Endpoint |
|---|---|
| `tesla.list_vehicles` | `GET /api/1/vehicles` |
| `tesla.get_vehicle` | `GET /api/1/vehicles/{tag}` |
| `tesla.get_vehicle_data` | `GET /api/1/vehicles/{tag}/vehicle_data` |
| `tesla.get_charge_state` | `vehicle_data?endpoints=charge_state` |
| `tesla.get_climate_state` | `vehicle_data?endpoints=climate_state` |
| `tesla.get_drive_state` | `vehicle_data?endpoints=drive_state` |
| `tesla.get_eligible_upgrades` | `GET /api/1/dx/vehicles/{tag}/upgrades` |
| `tesla.get_nearby_superchargers` | `GET /api/1/vehicles/{tag}/nearby_charging_sites` |
| `tesla.get_service_data` | `GET /api/1/vehicles/{tag}/service_data` |

### Reads (`vehicle_location`)

| ID | Endpoint |
|---|---|
| `tesla.get_location` | `vehicle_data?endpoints=location_data` |

### Reads (`user_data`)

| ID | Endpoint |
|---|---|
| `tesla.get_user_profile` | `GET /api/1/users/me` |
| `tesla.list_products` | `GET /api/1/products` |

### Charging commands (`vehicle_charging_cmds`, via proxy)

`tesla.charge_start`, `tesla.charge_stop`, `tesla.set_charge_limit`,
`tesla.set_charging_amps`, `tesla.add_charge_schedule`,
`tesla.remove_charge_schedule`.

### Vehicle commands (`vehicle_cmds`, via proxy)

`tesla.wake_up` (direct, no proxy), `tesla.lock`, `tesla.unlock`,
`tesla.actuate_trunk`, `tesla.honk_horn`, `tesla.flash_lights`,
`tesla.climate_start`, `tesla.climate_stop`, `tesla.set_temps`,
`tesla.heated_seat_request`, `tesla.add_precondition_schedule`,
`tesla.remove_precondition_schedule`, `tesla.window_control`,
`tesla.set_sentry_mode`, `tesla.adjust_volume`,
`tesla.media_next_track`, `tesla.media_prev_track`,
`tesla.media_toggle_playback`.

Navigation commands (`tesla.set_navigation_destination`,
`tesla.set_navigation_gps`, `tesla.set_navigation_route`,
`tesla.set_navigation_waypoints`) are in the
`vehicle_cmds` scope but go **direct to the Fleet REST API, not the proxy** —
the proxy doesn't implement them. `navigation_gps_request` is signing-exempt
and reliable; prefer `'lat,lon'` coordinates. See `docs/tesla.md` for the
per-command details and why free-text / waypoint nav is unreliable.

`tesla.send_signed_command` posts a caller-signed base64 `RoutableMessage` to
`/api/1/vehicles/{tag}/signed_command` direct, without the proxy. The caller
holds the key.

`tesla.sunroof_control`, `tesla.steering_wheel_heat_level_request`,
`tesla.auto_steering_wheel_heat_climate_request` and
`tesla.upcoming_calendar_entries` also go direct to the Fleet REST API. The
proxy does not implement them and answers `invalid_command`. A car that
requires the Vehicle Command protocol for one of them returns 403, which the
adapter reports as `BAD_REQUEST`, not as an expired token.

### Charging history (`vehicle_charging_cmds` scope option)

| ID | Endpoint |
|---|---|
| `tesla.list_charging_history` | `GET /api/1/dx/charging/history` |
| `tesla.get_charging_invoice` | `GET /api/1/dx/charging/invoice/{id}` (returns the PDF as base64, up to 3 MB) |

`site_id`, `invoice_id` and `invitation_id` must contain only letters, digits,
`-` or `_`; anything else is rejected before a request is made.

### Fleet status, cached data, telemetry config (`vehicle_device_data`)

| ID | Endpoint |
|---|---|
| `tesla.get_vehicle_data_cached` | `GET /api/1/vehicles/{tag}/vehicle_data_cached` |
| `tesla.get_fleet_status` | `POST /api/1/vehicles/fleet_status` |
| `tesla.get_fleet_telemetry_config` | `GET /api/1/vehicles/{tag}/fleet_telemetry_config` |
| `tesla.get_fleet_telemetry_errors` | `GET /api/1/vehicles/{tag}/fleet_telemetry_errors` |

`tesla.delete_fleet_telemetry_config` (`DELETE /api/1/vehicles/{tag}/fleet_telemetry_config`)
is a destructive write under the same scope and asks for confirmation.

### More vehicle commands (via proxy)

`tesla.set_scheduled_charging`, `tesla.set_scheduled_departure`
(`vehicle_charging_cmds`), `tesla.open_tonneau`, `tesla.close_tonneau`,
`tesla.stop_tonneau`, `tesla.set_low_power_mode`,
`tesla.keep_accessory_power_mode`, `tesla.media_volume_up`,
`tesla.parental_controls_activate`, `tesla.parental_controls_deactivate`,
`tesla.parental_controls_enable_setting`,
`tesla.parental_controls_set_speed_limit`,
`tesla.parental_controls_clear_pin_admin` (`vehicle_cmds`). See
`docs/tesla.md` for parameters.

### Energy products (`energy_device_data`, `energy_cmds`)

| ID | Endpoint |
|---|---|
| `tesla.energy_live_status` | `GET /api/1/energy_sites/{site_id}/live_status` |
| `tesla.energy_history` | `GET /api/1/energy_sites/{site_id}/history` |
| `tesla.set_backup_reserve` | proxy: `POST .../backup` |
| `tesla.set_operation_mode` | proxy: `POST .../operation` |
| `tesla.set_storm_mode` | proxy: `POST .../storm_mode` |

## Tests

```sh
PYTHONPATH=../../connector-python:. python -m pytest test_adapter.py -v
```

18 tests cover read happy-paths, regional base URL handling, 401 -> INVALID_TOKEN
mapping, vehicle_tag validation, the proxy-unconfigured error, and write paths
when the proxy is set.
