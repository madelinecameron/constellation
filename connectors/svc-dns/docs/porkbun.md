# Porkbun Connector Spec

**Provider ID:** `porkbun`
**Category:** `CategoryDevTools`
**Auth flow:** `FlowAPIKey`
**Mission-fit (V/E/M):** 5 / 5 / 5 = 15 (packages & domains, ranked.md L71)
**Status:** Spec draft — 2026-05-29

## Summary

Manage domains and DNS hosted at Porkbun: list, register, renew and transfer domains, CRUD DNS records (including DNSSEC, glue records and DNS restore points), manage nameservers, contacts and auto-renew, run email forwarding and mailboxes, static and WordPress hosting, webhooks, account credit and invoices, browse closeouts and aftermarket listings, retrieve SSL bundles, and look up TLD pricing. Write endpoints are POST + JSON with `apikey` and `secretapikey` in the body. Read endpoints that Porkbun serves only over GET take the same pair as `X-API-Key` / `X-Secret-API-Key` headers. The adapter injects whichever form the call needs.

## Provider config

```go
"porkbun": {
    ID:          "porkbun",
    DisplayName: "Porkbun",
    Description: "Manage domains, DNS, nameservers, and SSL bundles at Porkbun",
    Category:    CategoryDevTools,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {
            Name:     "api_key",
            Label:    "API Key",
            HelpText: "Enable API access in porkbun.com → Account → API Access, then create an API Key. Per-domain API access must be enabled separately under each domain's 'API Access' toggle.",
            DocURL:   "https://porkbun.com/api/json/v3/documentation",
            Secret:   true,
        },
        {
            Name:     "secret_api_key",
            Label:    "Secret API Key",
            HelpText: "Generated alongside the API Key. Treat as a password.",
            DocURL:   "https://porkbun.com/api/json/v3/documentation",
            Secret:   true,
        },
    },
},
```

## Auth setup (operator notes)

1. Sign in at porkbun.com → **Account** (top-right) → **API Access** → **Create API Key**. Both halves are shown once; copy both.
2. For each domain the connector should touch, enable **"API Access"** on the domain's detail page (Porkbun defaults this off as a safety measure). Domains without the per-domain toggle return `ERROR domain not opted in to API access` even when the keys are valid.
3. Both halves are sent as JSON body fields (`apikey`, `secretapikey`) on POST calls and as `X-API-Key` / `X-Secret-API-Key` headers on GET-only reads. The connector also adds `start` (pagination cursor) where needed.
4. Optionally limit the key's permissions in API Access. Each capability below lists the permission it needs. "Manage, but no purchases" covers everything except the `purchase` and `funding` capabilities.

## Capabilities

Response shape is consistent: `{"status": "SUCCESS"|"ERROR", "code": "...", "message": "..."}` plus payload fields. Adapter checks the body `status` and `code` rather than the HTTP status.

### Capability index

Every capability, the Porkbun endpoint it calls, and the API key permission (`x-porkbun-scope`) Porkbun enforces for it. The sections after the index describe the original capabilities in detail; parameter schemas for the rest live in `connector-porkbun/capabilities.py`.

| Capability | HTTP | Key permission | Destructive | Description |
|---|---|---|---|---|
| `porkbun.ping` | `POST /ping` | `read` |  | Verify Porkbun credentials and return the caller's public IP |
| `porkbun.list_domains` | `POST /domain/listAll` | `read` |  | List domains in the Porkbun account (1000 per page) |
| `porkbun.get_domain_nameservers` | `POST /domain/getNs/{domain}` | `read` |  | Fetch the nameservers configured on a domain |
| `porkbun.update_domain_nameservers` | `POST /domain/updateNs/{domain}` | `domains` |  | Replace the nameserver list on a domain |
| `porkbun.list_dns_records` | `POST /dns/retrieve/{domain}` | `read` |  | List all DNS records on a domain |
| `porkbun.get_dns_record` | `POST /dns/retrieve/{domain}/{record_id}` | `read` |  | Fetch a single DNS record by ID |
| `porkbun.list_dns_records_by_type` | `POST /dns/retrieveByNameType/{domain}/{type}/{subdomain}` | `read` |  | List DNS records filtered by type (and optional subdomain) |
| `porkbun.create_dns_record` | `POST /dns/create/{domain}` | `dns` |  | Create a DNS record on a domain |
| `porkbun.update_dns_record` | `POST /dns/edit/{domain}/{record_id}` | `dns` |  | Update a DNS record by ID (full replacement) |
| `porkbun.update_dns_records_by_type` | `POST /dns/editByNameType/{domain}/{type}/{subdomain}` | `dns` |  | Update every record matching (name, type) on a domain |
| `porkbun.delete_dns_record` | `POST /dns/delete/{domain}/{record_id}` | `dns` | yes | Delete a DNS record by ID (destructive) |
| `porkbun.delete_dns_records_by_type` | `POST /dns/deleteByNameType/{domain}/{type}/{subdomain}` | `dns` | yes | Delete every record matching (name, type) on a domain (destructive) |
| `porkbun.get_url_forward` | `POST /domain/getUrlForwarding/{domain}` | `read` |  | List HTTP URL forwarding rules on a domain |
| `porkbun.add_url_forward` | `POST /domain/addUrlForward/{domain}` | `dns` |  | Create an HTTP URL forwarding rule |
| `porkbun.delete_url_forward` | `POST /domain/deleteUrlForward/{domain}/{forward_id}` | `dns` | yes | Delete a URL forwarding rule by ID (destructive) |
| `porkbun.list_dnssec_records` | `POST /dns/getDnssecRecords/{domain}` | `read` |  | Fetch DNSSEC DS records on a domain (only meaningful for external DNS) |
| `porkbun.create_dnssec_record` | `POST /dns/createDnssecRecord/{domain}` | `domains` |  | Add a DNSSEC DS record for a domain using external DNS |
| `porkbun.delete_dnssec_record` | `POST /dns/deleteDnssecRecord/{domain}/{key_tag}` | `domains` | yes | Delete a DNSSEC DS record by key tag (destructive) |
| `porkbun.get_ssl_bundle` | `POST /ssl/retrieve/{domain}` | `domains` |  | Retrieve Porkbun's free Let's Encrypt SSL bundle for a domain (privileged data) |
| `porkbun.get_tld_pricing` | `POST /pricing/get` | `read` |  | Look up Porkbun's per-TLD registration/renewal/transfer pricing (USD) |
| `porkbun.check_domain_availability` | `POST /domain/checkDomain/{domain}` | `read` |  | Check whether a domain is registrable and at what price (USD) |
| `porkbun.get_ip` | `GET /ip` | `read` |  | Return the caller's public IP address as Porkbun sees it |
| `porkbun.get_domain` | `GET /domain/get/{domain}` | `read` |  | Fetch one domain's metadata (expiry, lock, privacy, auto-renew, API access) |
| `porkbun.update_auto_renew` | `POST /domain/updateAutoRenew/{domain}` | `domains` | yes | Turn auto-renew on or off for one or more domains |
| `porkbun.list_glue_records` | `POST /domain/getGlue/{domain}` | `read` |  | List glue records (nameserver host objects) registered under a domain |
| `porkbun.create_glue_record` | `POST /domain/createGlue/{domain}/{subdomain}` | `domains` | yes | Create a glue record so a nameserver can live under the domain itself |
| `porkbun.update_glue_record` | `POST /domain/updateGlue/{domain}/{subdomain}` | `domains` | yes | Replace the IP addresses on a glue record |
| `porkbun.delete_glue_record` | `POST /domain/deleteGlue/{domain}/{subdomain}` | `domains` | yes | Delete a glue record (destructive) |
| `porkbun.get_domain_contacts` | `GET /domain/getContacts/{domain}` | `read` |  | Fetch a domain's registrant, admin, tech and billing contacts |
| `porkbun.update_domain_contacts` | `POST /domain/updateContacts/{domain}` | `domains` | yes | Edit a domain's contacts; registrant changes may start a registry lock |
| `porkbun.check_domains` | `POST /domain/checkDomain` | `read` |  | Check availability and pricing for up to 25 domains at once |
| `porkbun.get_registration_requirements` | `GET /domain/getRegistrationRequirements/{tld}` | `read` |  | Show whether a TLD can be registered over the API and what it requires |
| `porkbun.register_domain` | `POST /domain/create/{domain}` | `purchase` | yes | Register a new domain, paid from Porkbun account credit (charges money) |
| `porkbun.renew_domain` | `POST /domain/renew/{domain}` | `purchase` | yes | Renew a domain for its minimum term, paid from account credit (charges money) |
| `porkbun.transfer_domain` | `POST /domain/transfer/{domain}` | `purchase` | yes | Start an inbound transfer to Porkbun, paid from account credit (charges money) |
| `porkbun.list_transfers` | `GET /domain/listTransfers` | `read` |  | List the account's active inbound domain transfers |
| `porkbun.get_transfer` | `GET /domain/getTransfer/{domain}` | `read` |  | Fetch the latest transfer record for a domain |
| `porkbun.get_transfer_setup` | `GET /domain/getTransferSetup/{domain}` | `read` |  | Show where a held transfer stands and the next step to take |
| `porkbun.prepare_transfer` | `POST /domain/prepareTransfer/{domain}` | `domains` | yes | Create the Porkbun DNS zone for a transfer held for DNS setup |
| `porkbun.start_transfer` | `POST /domain/startTransfer/{domain}` | `domains` | yes | Release a held transfer to the registry |
| `porkbun.cancel_transfer` | `POST /domain/cancelTransfer/{domain}` | `domains` | yes | Cancel a pending inbound transfer and refund it (destructive) |
| `porkbun.update_transfer_auth_code` | `POST /domain/updateTransferAuthCode/{domain}` | `domains` | yes | Replace the auth code on a stalled inbound transfer and re-queue it |
| `porkbun.preflight_dns` | `GET /dns/preflight/{domain}` | `read` |  | Check whether a nameserver move, transfer out or DNSSEC change will break a domain |
| `porkbun.scan_dns` | `GET /dns/scan/{domain}` | `read` |  | Read the records a domain's live nameservers publish, without writing anything |
| `porkbun.import_dns_records` | `POST /dns/import/{domain}` | `dns` | yes | Bulk-create DNS records; omit records to import what a DNS scan finds |
| `porkbun.list_dns_restore_points` | `GET /dns/history/{domain}` | `read` |  | List saved restore points for a domain's DNS zone, newest first |
| `porkbun.diff_dns_restore_point` | `GET /dns/diff/{domain}/{snapshot_id}` | `read` |  | Compare a DNS restore point with the live zone |
| `porkbun.restore_dns` | `POST /dns/restore/{domain}` | `dns` | yes | Put back records from a DNS restore point; prune also deletes newer records |
| `porkbun.list_email_forwards` | `POST /email/getForwards/{domain}` | `read` |  | List email forwards on a domain and the forwarding limits |
| `porkbun.add_email_forward` | `POST /email/addForward/{domain}` | `email` | yes | Forward an address at the domain to another mailbox; may set MX and SPF |
| `porkbun.delete_email_forward` | `POST /email/deleteForward/{domain}` | `email` | yes | Delete one email forward (destructive) |
| `porkbun.list_mailboxes` | `POST /email/getMailboxes/{domain}` | `read` |  | List email hosting mailboxes on a domain, with price and client settings |
| `porkbun.setup_mailbox` | `POST /email/setupMailbox/{domain}` | `email` | yes | Give a paid or trial mailbox its address; generated passwords are not returned |
| `porkbun.create_mailbox` | `POST /email/createMailbox/{domain}` | `purchase` | yes | Buy and set up an email hosting mailbox for a year (charges money) |
| `porkbun.renew_mailbox` | `POST /email/renewMailbox/{domain}` | `purchase` | yes | Add a year to an email hosting mailbox now (charges money) |
| `porkbun.set_email_password` | `POST /email/setPassword` | `email` | yes | Set the password of an email hosting mailbox |
| `porkbun.get_account_balance` | `GET /account/balance` | `read` |  | Get the account's prepaid credit balance in US cents |
| `porkbun.get_api_settings` | `GET /account/apiSettings` | `read` |  | Get API spend limits and this month's API spend |
| `porkbun.list_invoices` | `GET /account/invoices` | `read` |  | List the account's invoices, newest first |
| `porkbun.get_invoice` | `GET /account/invoice/{order_id}` | `read` |  | Fetch one invoice with its lines and totals |
| `porkbun.get_auto_topup` | `GET /account/autoTopup` | `funding` |  | Read the account's auto top-up settings |
| `porkbun.update_auto_topup` | `POST /account/autoTopup` | `funding` | yes | Set the top-up amount and turn automatic top-up of credit on or off |
| `porkbun.topup_account` | `POST /account/topup` | `funding` | yes | Charge the saved payment method and add account credit (charges money) |
| `porkbun.create_crypto_topup` | `POST /account/topupCrypto` | `funding` | yes | Open a Coinbase USDC checkout to add account credit; nothing is charged yet |
| `porkbun.get_crypto_topup_status` | `GET /account/topupCryptoStatus/{checkout_id}` | `read` |  | Check whether a USDC top-up checkout was paid and credited |
| `porkbun.create_account_invite` | `POST /account/invite` | `account` | yes | Create a one-time invite link for someone to open a Porkbun account |
| `porkbun.get_account_invite_status` | `GET /account/inviteStatus` | `read` |  | Check whether an account invite was used |
| `porkbun.send_phone_verification` | `POST /account/verifyPhone/send` | `account` | yes | Text or call a verification code to the account's phone number |
| `porkbun.confirm_phone_verification` | `POST /account/verifyPhone/confirm` | `account` | yes | Confirm the account's phone number with the code that was sent |
| `porkbun.send_email_verification` | `POST /account/verifyEmail/send` | `account` | yes | Email a verification code to the account's email address |
| `porkbun.confirm_email_verification` | `POST /account/verifyEmail/confirm` | `account` | yes | Confirm the account's email address with the emailed code |
| `porkbun.list_webhook_event_types` | `GET /webhook/eventTypes` | `read` |  | List the event types a webhook can subscribe to |
| `porkbun.list_webhooks` | `GET /webhook/list` | `read` |  | List webhook endpoints and their delivery health (signing secrets removed) |
| `porkbun.get_webhook` | `GET /webhook/get/{webhook_id}` | `read` |  | Fetch one webhook endpoint (signing secret removed) |
| `porkbun.create_webhook` | `POST /webhook/create` | `account` | yes | Register an HTTPS webhook endpoint; read its secret on porkbun.com |
| `porkbun.update_webhook` | `POST /webhook/update` | `account` | yes | Change a webhook's URL, events or status |
| `porkbun.rotate_webhook_secret` | `POST /webhook/rotateSecret` | `account` | yes | Replace a webhook's signing secret; the new one is not returned (destructive) |
| `porkbun.test_webhook` | `POST /webhook/test` | `account` | yes | Send a webhook.test event to an active endpoint |
| `porkbun.delete_webhook` | `POST /webhook/delete` | `account` | yes | Delete a webhook endpoint (destructive) |
| `porkbun.list_webhook_deliveries` | `GET /webhook/deliveries` | `read` |  | List recent webhook delivery attempts, newest first |
| `porkbun.get_webhook_delivery` | `GET /webhook/delivery/{delivery_id}` | `read` |  | Fetch one webhook delivery with its full event payload |
| `porkbun.resend_webhook_delivery` | `POST /webhook/resend` | `account` | yes | Queue a past webhook delivery again under its original event ID |
| `porkbun.search_closeouts` | `GET /closeout/search` | `read` |  | Search expired-domain closeouts sold at a fixed price |
| `porkbun.get_closeout` | `GET /closeout/get/{domain}` | `read` |  | Fetch one closeout and the total price buying it costs |
| `porkbun.buy_closeout` | `POST /closeout/buy/{domain}` | `purchase` | yes | Buy a closeout domain at its current price from account credit (charges money) |
| `porkbun.search_aftermarket` | `GET /aftermarket/search` | `read` |  | Search registered domains listed for sale on aftermarkets and auctions |
| `porkbun.list_marketplace_domains` | `POST /marketplace/getAll` | `read` |  | List or search domains for sale on the Porkbun marketplace |
| `porkbun.list_hosting_plans` | `GET /hosting/plans` | `read` |  | List hosting plans that can be provisioned, with prices and trials |
| `porkbun.get_hosting` | `GET /hosting/get/{domain}` | `read` |  | Get a domain's hosting status, plan and expiry |
| `porkbun.create_hosting` | `POST /hosting/create/{domain}` | `purchase` | yes | Provision hosting for a domain; auto-renews at the plan price (charges money) |
| `porkbun.delete_hosting` | `POST /hosting/delete/{domain}` | `hosting` | yes | Cancel hosting on a domain; the free trial cannot be reused (destructive) |
| `porkbun.list_hosting_files` | `POST /hosting/files/{domain}` | `read` |  | List files and folders in a static hosting site |
| `porkbun.deploy_hosting_files` | `POST /hosting/deploy/{domain}` | `hosting` | yes | Upload static site files (base64, up to 10 MB per call); overwrites files |
| `porkbun.make_hosting_directory` | `POST /hosting/makeDir/{domain}` | `hosting` | yes | Create a folder, and any missing parents, in a static hosting site |
| `porkbun.delete_hosting_file` | `POST /hosting/deleteFile/{domain}` | `hosting` | yes | Delete a file or folder from a static hosting site (destructive) |
| `porkbun.list_wp_credentials` | `GET /hosting/getWpCredentials/{domain}` | `read` |  | List WordPress application passwords on a site (metadata only) |
| `porkbun.revoke_wp_credentials` | `POST /hosting/deleteWpCredentials/{domain}` | `hosting` | yes | Revoke a WordPress application password, or all of them (destructive) |
| `porkbun.cloudflare_get_connection` | `GET /cloudflare/getConnection` | `read` |  | Check whether the account has an active Cloudflare authorization |
| `porkbun.cloudflare_list_inventory` | `GET /cloudflare/inventory` | `read` |  | List every domain with its eligibility to move to Cloudflare |
| `porkbun.cloudflare_connect` | `POST /cloudflare/connect` | `domains` | yes | Queue domains to move into the owner's Cloudflare account (repoints nameservers) |
| `porkbun.cloudflare_list_moves` | `GET /cloudflare/getQueue` | `read` |  | List every Cloudflare move the account has requested, with status |
| `porkbun.cloudflare_get_move` | `GET /cloudflare/get/{domain}` | `read` |  | Get the Cloudflare move status for one domain |
| `porkbun.cloudflare_retry_move` | `POST /cloudflare/retry/{domain}` | `domains` | yes | Queue a failed or skipped Cloudflare move again |
| `porkbun.cloudflare_rollback_move` | `POST /cloudflare/rollback/{domain}` | `domains` | yes | Undo a Cloudflare move by restoring Porkbun nameservers |
| `porkbun.cloudflare_disconnect` | `POST /cloudflare/disconnect` | `domains` | yes | Revoke the stored Cloudflare authorization (destructive) |
| `porkbun.cloudflare_preview_move` | `GET /cloudflare/preview/{domain}` | `read` |  | Preview which DNS records a Cloudflare move would copy or drop |
| `porkbun.cloudflare_get_zone` | `GET /cloudflare/getZone/{domain}` | `read` |  | Get Cloudflare's live zone state for a moved domain |
| `porkbun.cloudflare_get_zone_settings` | `GET /cloudflare/getZoneSettings/{domain}` | `read` |  | Read SSL, HTTPS, TLS, cache and dev-mode settings of a Cloudflare zone |
| `porkbun.cloudflare_update_zone_settings` | `POST /cloudflare/setZoneSettings/{domain}` | `dns` | yes | Change allowlisted Cloudflare zone settings for a moved domain |
| `porkbun.cloudflare_set_proxy` | `POST /cloudflare/setProxy/{domain}` | `dns` | yes | Turn the Cloudflare proxy (orange cloud) on or off for a domain's records |
| `porkbun.cloudflare_list_records` | `GET /cloudflare/getRecords/{domain}` | `read` |  | List a moved domain's live DNS records at Cloudflare |
| `porkbun.cloudflare_create_record` | `POST /cloudflare/createRecord/{domain}` | `dns` | yes | Create a DNS record in a moved domain's Cloudflare zone |
| `porkbun.cloudflare_update_record` | `POST /cloudflare/editRecord/{domain}/{record_id}` | `dns` | yes | Update a DNS record in a moved domain's Cloudflare zone; omitted fields stay |
| `porkbun.cloudflare_delete_record` | `POST /cloudflare/deleteRecord/{domain}/{record_id}` | `dns` | yes | Delete a DNS record from a moved domain's Cloudflare zone (destructive) |

### Purchases and idempotency

`register_domain`, `renew_domain`, `transfer_domain`, `buy_closeout`, `create_mailbox`, `renew_mailbox`, `create_hosting` and `topup_account` move money. Each requires `idempotency_key`, sent as Porkbun's `Idempotency-Key` header, so a retried call replays the stored response instead of charging twice. Purchases are paid from account credit only; `cost` must equal Porkbun's current price in cents (send `dryRun: true` with `cost: 0` for a quote). For `register_domain` that is `price` x 100 x `minDuration` from `check_domain_availability`; for `renew_domain` and `transfer_domain` it is `additional.renewal.price` or `additional.transfer.price` x 100.

Every other POST gets a generated UUID `Idempotency-Key`, so the HTTP client's retries after a 5xx or a dropped connection replay the first result instead of repeating the write (no duplicate DNS records, webhooks or forwards).

### Write results: warnings and dry runs

DNS, nameserver, URL forward, DNSSEC and glue writes return `{"status": "SUCCESS", "warnings": [...]}`. Porkbun accepts and stores a DNS write even when the domain is not delegated to its nameservers; `warnings` is the only place it says the change has no effect on resolution, so show it to the user. `create_dns_record` also returns `id`.

`create_dns_record`, `update_dns_record`, `update_dns_records_by_type`, `delete_dns_record`, `delete_dns_records_by_type` and `update_domain_nameservers` accept `dryRun: true`. Porkbun validates the change without applying it, and the result carries `wouldSucceed`.

### Response scrubbing

- `get_ssl_bundle`: `privatekey` dropped.
- Webhook endpoints (`list_webhooks`, `get_webhook`, `create_webhook`, `update_webhook`, `rotate_webhook_secret`): `secret` (HMAC signing key) dropped. The operator reads the secret on porkbun.com.
- `setup_mailbox`, `create_mailbox`: generated `password` dropped. Pass `password` explicitly, or reset it with `set_email_password`.

### Excluded endpoints

| Endpoint | Reason |
|---|---|
| `POST /apikey/request`, `POST /apikey/retrieve` | Unauthenticated key-provisioning flow that returns new key material; not reachable with the stored key pair. |
| `POST /hosting/createWpCredentials/{domain}` | Only purpose is minting a WordPress application password, which would have to be scrubbed from the response. |
| `GET /account/invoicePdf/{orderId}` | Binary PDF as base64; `get_invoice` returns the same figures as JSON. |
| `POST /account/topupMpp` | Machine Payments Protocol card link paid by an agent wallet; needs a payment protocol client outside this connector. |
| `payWith` / `usdcCheckoutId` / `cardPaymentId` on purchases | x402 USDC and card flows need wallet-signed `PAYMENT-SIGNATURE` headers. Purchases use account credit. |
| `POST /sandbox/*` | Test-harness endpoints that only work with sandbox keys. |
| `GET /mock`, `GET /mock/{path}` | Example-response server for client development. |
| GET twins of POST endpoints (`/ping`, `/pricing/get`, `/dns/retrieve`, ...) | Same operation as the POST variant already covered. |

Cloudflare responses are not described in Porkbun's spec, so the `cloudflare_*` capabilities return the provider body minus `status`, and `record_id` has no resolver binding yet.

### `porkbun.ping`
- **Description:** Verify credentials and discover the caller's public IP (Porkbun returns the client IP in the response).
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/ping`
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "status": "SUCCESS", "yourIp": "..." }`.

### `porkbun.list_domains`
- **Description:** List domains in the account (paginated; 1000 per page max).
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/domain/listAll`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "properties": {
      "start": {"type": "integer", "minimum": 0, "default": 0},
      "includeLabels": {"type": "string", "enum": ["yes", "no"], "default": "no"}
    }
  }
  ```
- **Returns:** `{ "domains": [{"domain": "...", "status": "...", "tld": "...", "createDate": "...", "expireDate": "...", "securityLock": "0|1", "whoisPrivacy": "0|1", "autoRenew": "0|1", "notLocal": "0|1"}] }`.

### `porkbun.get_domain_nameservers`
- **Description:** Fetch nameservers for a domain.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/domain/getNs/{domain}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain"],
    "properties": {
      "domain": {
        "type": "string",
        "x-enum-from": "porkbun.list_domains",
        "x-enum-value-path": "$.domains[*].domain",
        "x-enum-label-path": "$.domains[*].domain"
      }
    }
  }
  ```
- **Returns:** `{ "ns": ["ns1.example.com", "ns2.example.com"] }`.

### `porkbun.update_domain_nameservers`
- **Description:** Replace the nameserver list on a domain.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/domain/updateNs/{domain}` body `{"ns": ["...", "..."]}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain", "ns"],
    "properties": {
      "domain": {
        "type": "string",
        "x-enum-from": "porkbun.list_domains",
        "x-enum-value-path": "$.domains[*].domain",
        "x-enum-label-path": "$.domains[*].domain"
      },
      "ns": {"type": "array", "items": {"type": "string", "format": "hostname"}, "minItems": 2, "maxItems": 13}
    }
  }
  ```
- **Returns:** `{ "status": "SUCCESS", "warnings": [...] }`.

### `porkbun.list_dns_records`
- **Description:** List all DNS records for a domain.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/dns/retrieve/{domain}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain"],
    "properties": {
      "domain": {
        "type": "string",
        "x-enum-from": "porkbun.list_domains",
        "x-enum-value-path": "$.domains[*].domain",
        "x-enum-label-path": "$.domains[*].domain"
      }
    }
  }
  ```
- **Returns:** `{ "records": [{"id": "...", "name": "...", "type": "...", "content": "...", "ttl": "...", "prio": "...", "notes": "..."}] }`.

### `porkbun.get_dns_record`
- **Description:** Fetch a single DNS record by ID.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/dns/retrieve/{domain}/{record_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain", "record_id"],
    "properties": {
      "domain": {
        "type": "string",
        "x-enum-from": "porkbun.list_domains",
        "x-enum-value-path": "$.domains[*].domain",
        "x-enum-label-path": "$.domains[*].domain"
      },
      "record_id": {
        "type": "string",
        "x-enum-from": "porkbun.list_dns_records",
        "x-enum-from-args": {"domain": "$param:domain"},
        "x-enum-value-path": "$.records[*].id",
        "x-enum-label-path": "$.records[*].name",
        "x-enum-depends-on": ["domain"]
      }
    }
  }
  ```
- **Returns:** Single record object.

### `porkbun.list_dns_records_by_type`
- **Description:** Filter records by type (and optionally subdomain).
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/dns/retrieveByNameType/{domain}/{type}/{subdomain?}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain", "type"],
    "properties": {
      "domain": {
        "type": "string",
        "x-enum-from": "porkbun.list_domains",
        "x-enum-value-path": "$.domains[*].domain",
        "x-enum-label-path": "$.domains[*].domain"
      },
      "type": {"type": "string", "enum": ["A", "AAAA", "CNAME", "MX", "TXT", "NS", "SRV", "TLSA", "CAA", "ALIAS", "HTTPS", "SVCB"]},
      "subdomain": {"type": "string"}
    }
  }
  ```
- **Returns:** `{ "records": [...] }`.

### `porkbun.create_dns_record`
- **Description:** Add a DNS record.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/dns/create/{domain}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain", "type", "content"],
    "properties": {
      "domain": {
        "type": "string",
        "x-enum-from": "porkbun.list_domains",
        "x-enum-value-path": "$.domains[*].domain",
        "x-enum-label-path": "$.domains[*].domain"
      },
      "name": {"type": "string", "description": "Subdomain (without the apex). Empty/omitted = apex."},
      "type": {"type": "string", "enum": ["A", "AAAA", "CNAME", "MX", "TXT", "NS", "SRV", "TLSA", "CAA", "ALIAS", "HTTPS", "SVCB"]},
      "content": {"type": "string", "description": "Record value."},
      "ttl": {"type": "integer", "minimum": 600, "default": 600},
      "prio": {"type": "integer", "minimum": 0, "description": "MX/SRV priority."}
    }
  }
  ```
- **Returns:** `{ "id": "...", "status": "SUCCESS", "warnings": [...] }`, plus `wouldSucceed` on a dry run.

### `porkbun.update_dns_record`
- **Description:** Update a DNS record by ID. All fields replace the existing record.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/dns/edit/{domain}/{record_id}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain", "record_id", "type", "content"],
    "properties": {
      "domain": {
        "type": "string",
        "x-enum-from": "porkbun.list_domains",
        "x-enum-value-path": "$.domains[*].domain",
        "x-enum-label-path": "$.domains[*].domain"
      },
      "record_id": {
        "type": "string",
        "x-enum-from": "porkbun.list_dns_records",
        "x-enum-from-args": {"domain": "$param:domain"},
        "x-enum-value-path": "$.records[*].id",
        "x-enum-label-path": "$.records[*].name",
        "x-enum-depends-on": ["domain"]
      },
      "name": {"type": "string"},
      "type": {"type": "string", "enum": ["A", "AAAA", "CNAME", "MX", "TXT", "NS", "SRV", "TLSA", "CAA", "ALIAS", "HTTPS", "SVCB"]},
      "content": {"type": "string"},
      "ttl": {"type": "integer", "minimum": 600, "default": 600},
      "prio": {"type": "integer", "minimum": 0}
    }
  }
  ```
- **Returns:** `{ "status": "SUCCESS", "warnings": [...] }`.

### `porkbun.update_dns_records_by_type`
- **Description:** Update all records matching a (name, type) tuple to a new content list (handy for round-robin A records).
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/dns/editByNameType/{domain}/{type}/{subdomain?}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain", "type", "content"],
    "properties": {
      "domain": {
        "type": "string",
        "x-enum-from": "porkbun.list_domains",
        "x-enum-value-path": "$.domains[*].domain",
        "x-enum-label-path": "$.domains[*].domain"
      },
      "type": {"type": "string", "enum": ["A", "AAAA", "CNAME", "MX", "TXT", "NS", "SRV", "TLSA", "CAA", "ALIAS", "HTTPS", "SVCB"]},
      "subdomain": {"type": "string"},
      "content": {"type": "string"},
      "ttl": {"type": "integer", "minimum": 600, "default": 600},
      "prio": {"type": "integer", "minimum": 0}
    }
  }
  ```
- **Returns:** `{ "status": "SUCCESS", "warnings": [...] }`.

### `porkbun.delete_dns_record`
- **Description:** Delete a DNS record by ID. Destructive.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/dns/delete/{domain}/{record_id}`
- **Parameter schema:** Same `domain` + `record_id` cascading enums as `get_dns_record`, plus `confirm: boolean const true`.
- **Returns:** `{ "status": "SUCCESS", "warnings": [...] }`.

### `porkbun.delete_dns_records_by_type`
- **Description:** Delete all records matching a (name, type) tuple.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/dns/deleteByNameType/{domain}/{type}/{subdomain?}`
- **Parameter schema:** Same as `list_dns_records_by_type` + `confirm: boolean const true`.
- **Returns:** `{ "status": "SUCCESS", "warnings": [...] }`.

### `porkbun.get_url_forward`
- **Description:** List URL forwards (HTTP redirects) on a domain.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/domain/getUrlForwarding/{domain}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain"],
    "properties": {
      "domain": {
        "type": "string",
        "x-enum-from": "porkbun.list_domains",
        "x-enum-value-path": "$.domains[*].domain",
        "x-enum-label-path": "$.domains[*].domain"
      }
    }
  }
  ```
- **Returns:** `{ "forwards": [{"id": "...", "subdomain": "...", "location": "...", "type": "temporary|permanent", "includePath": "yes|no", "wildcard": "yes|no"}] }`.

### `porkbun.add_url_forward`
- **Description:** Create a URL forwarding rule.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/domain/addUrlForward/{domain}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain", "location", "type", "includePath", "wildcard"],
    "properties": {
      "domain": {
        "type": "string",
        "x-enum-from": "porkbun.list_domains",
        "x-enum-value-path": "$.domains[*].domain",
        "x-enum-label-path": "$.domains[*].domain"
      },
      "subdomain": {"type": "string"},
      "location": {"type": "string", "format": "uri"},
      "type": {"type": "string", "enum": ["temporary", "permanent"]},
      "includePath": {"type": "string", "enum": ["yes", "no"]},
      "wildcard": {"type": "string", "enum": ["yes", "no"]}
    }
  }
  ```
- **Returns:** `{ "status": "SUCCESS", "warnings": [...] }`.

### `porkbun.delete_url_forward`
- **Description:** Delete a URL forwarding rule by ID. Destructive.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/domain/deleteUrlForward/{domain}/{forward_id}`
- **Parameter schema:** `domain` (enum) + `forward_id` (enum from `get_url_forward`) + `confirm: boolean const true`.
- **Returns:** `{ "status": "SUCCESS", "warnings": [...] }`.

### `porkbun.list_dnssec_records`
- **Description:** Fetch DNSSEC DS records for a domain.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/dns/getDnssecRecords/{domain}`
- **Parameter schema:** Same `domain` enum.
- **Returns:** `{ "records": [{"keyTag": "...", "alg": "...", "digestType": "...", "digest": "..."}] }`.

### `porkbun.create_dnssec_record`
- **Description:** Add a DNSSEC DS record (for delegated DNS scenarios).
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/dns/createDnssecRecord/{domain}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain", "keyTag", "alg", "digestType", "digest"],
    "properties": {
      "domain": {
        "type": "string",
        "x-enum-from": "porkbun.list_domains",
        "x-enum-value-path": "$.domains[*].domain",
        "x-enum-label-path": "$.domains[*].domain"
      },
      "keyTag": {"type": "string"},
      "alg": {"type": "string"},
      "digestType": {"type": "string"},
      "digest": {"type": "string"},
      "maxSigLife": {"type": "string"},
      "keyDataFlags": {"type": "string"},
      "keyDataProtocol": {"type": "string"},
      "keyDataAlgo": {"type": "string"},
      "keyDataPubKey": {"type": "string"}
    }
  }
  ```
- **Returns:** `{ "status": "SUCCESS", "warnings": [...] }`.

### `porkbun.delete_dnssec_record`
- **Description:** Delete a DS record by key tag. Destructive.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/dns/deleteDnssecRecord/{domain}/{key_tag}`
- **Parameter schema:** `domain` (enum) + `keyTag` (x-enum-from: porkbun.list_dnssec_records) + `confirm: boolean const true`.
- **Returns:** `{ "status": "SUCCESS", "warnings": [...] }`.

### `porkbun.get_ssl_bundle`
- **Description:** Retrieve Porkbun's free Let's Encrypt SSL bundle for a domain.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/ssl/retrieve/{domain}`
- **Parameter schema:** Same `domain` enum.
- **Returns:** `{ "bundle": { "certificatechain": "...", "publickey": "..." } }`. `certificatechain` already includes the intermediates. Porkbun's `privatekey` is dropped.

### `porkbun.get_tld_pricing`
- **Description:** Look up Porkbun's pricing per TLD (no auth required by Porkbun, but kept here for consistency).
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/pricing/get`
- **Parameter schema:** `{ "type": "object", "properties": {} }`
- **Returns:** `{ "pricing": {"com": {"registration": "...", "renewal": "...", "transfer": "..."}, ...} }`.

### `porkbun.check_domain_availability`
- **Description:** Check whether a domain is registrable and at what price.
- **HTTP:** `POST https://api.porkbun.com/api/json/v3/domain/checkDomain/{domain}`
- **Parameter schema:**
  ```json
  {
    "type": "object",
    "required": ["domain"],
    "properties": {
      "domain": {"type": "string", "description": "Full FQDN to check, e.g. 'example.com'."}
    }
  }
  ```
- **Returns:** `{ "response": {"avail": "yes|no", "price": "...", "regularPrice": "...", "premium": "yes|no", "additional": {...}} }`.

## Scope options

N/A — `FlowAPIKey`. Porkbun keys can carry permission scopes (`read`, `dns`, `domains`, `email`, `hosting`, `purchase`, `funding`, `account`), but they are set on porkbun.com and not recorded on the integration, so `required_scopes` stays empty and Porkbun enforces them (`INSUFFICIENT_SCOPE` maps to `BAD_REQUEST`, not `INVALID_TOKEN`). The capability index lists each capability's permission. Other narrowing: the per-domain "API Access" toggle and per-key IP and domain allowlists. Capability-level deny is the only in-band lever — flag `update_domain_nameservers`, `create_dns_record`, `update_dns_record`, `update_dns_records_by_type`, `delete_dns_record`, `delete_dns_records_by_type`, `add_url_forward`, `delete_url_forward`, `create_dnssec_record`, `delete_dnssec_record`, and `get_ssl_bundle` (private-key exposure) as the high-risk surface.

## Verify method

**Probe:** `porkbun.ping` (`POST https://api.porkbun.com/api/json/v3/ping`) with no params, run once through `probe_verify`. No other capability is tried.

**Credentials exercised:** both `apikey` and `secretapikey` are merged into the JSON request body (Porkbun's auth model — every endpoint, including `ping`, is POST with credentials in the body; no `Authorization` header is read).

**Status mapping:**
- 200 with `{"status": "SUCCESS"}` → `verified=true`.
- 200 with `{"status": "ERROR", "message": "Invalid API key"}` (or any message referencing the key) → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 200 with `{"status": "ERROR"}` for any other reason → `UPSTREAM_ERROR` (transient; usually Porkbun-side).
- 429 → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

Note: older Porkbun endpoints return HTTP 200 for application-level errors and newer ones return 4xx with the same body, so the adapter inspects the body `status` and `code` rather than relying on HTTP codes alone.

## Provider notes

- **POST and GET:** Writes are POST. Most reads accept POST too; some newer reads (`/domain/get`, `/account/*`, `/webhook/list`, `/dns/history`, ...) are GET-only.
- **Credentials:** POST calls carry `{"apikey": creds.api_key, "secretapikey": creds.secret_api_key}` in the JSON body. GET calls carry them as `X-API-Key` / `X-Secret-API-Key` headers.
- **JSON only:** `Content-Type: application/json`. No form encoding.
- **`status` field, not HTTP status:** Successful operations return HTTP 200 with `{"status": "SUCCESS", ...}`. Errors return HTTP 200 or 4xx with `{"status": "ERROR", "code": "...", "message": "..."}`. The adapter maps `code` first:
  - `INVALID_API_KEYS_001`, `API_KEY_REQUIRED`, `INVALID_USER`, `INVALID_TOKEN` → `ErrInvalidToken`
  - `API_ACCESS_DISABLED` → `ErrBadRequest` with the per-domain toggle hint
  - `INSUFFICIENT_SCOPE` → `ErrBadRequest` naming the missing key permission
  - `RATE_LIMIT_EXCEEDED` → `ErrRateLimited`; `IDEMPOTENCY_KEY_IN_USE` → retryable `ErrUpstream`
  - `next_action.retryable: true` (or, when absent, a code Porkbun documents as "nothing was charged, retry" such as `ORDER_FAILED`) → retryable `ErrUpstream`
  - any `*_NOT_FOUND` → `ErrNotFound`; any other code → `ErrBadRequest` with the code in the message

  Responses without a `code` fall back to `message` substrings:
  - `"Invalid API key"` / `"Invalid API key pair"` → `ErrInvalidToken`
  - `"domain not opted in to API access"` → `ErrBadRequest` with a clear "enable API access on this domain in the Porkbun UI" hint.
  - `"All API requests must use HTTPS"` → unreachable, defensive.
  - Generic `"ERROR"` on HTTP 200 → `ErrUpstream`; on a 4xx → mapped by status (403 → `ErrInvalidToken`, 404 → `ErrNotFound`, else `ErrBadRequest`).

  A 4xx whose body is not JSON (for example a CDN block page) maps by HTTP status the same way.
- **Per-domain opt-in:** This is the biggest UX trap. Operators must flip the "API Access" toggle on each domain page individually. Surface in the helper text and in the verify response.
- **Rate limits:** Undocumented but conservative. The community reports limits around 1 req/sec sustained per account. Adapter implements polite backoff and returns `ErrRateLimited` on repeated `"too many requests"` messages.
- **DNSSEC:** Porkbun manages DNSSEC automatically for Porkbun-hosted DNS; the DS record endpoints here are for domains using *external* DNS that need to register DS records at the registry. Most operators won't use these.
- **SSL bundle is privileged data:** `porkbun.get_ssl_bundle` returns private keys. The adapter should `Result.Data` mark the `privatekey` field as `[REDACTED]` in audit logs (handled at the backend layer via redaction rules in capability declarations once the proto field is restored).
- **Domain registration:** Registration, renewal and inbound transfer are available over the API (`register_domain`, `renew_domain`, `transfer_domain`). They need a verified account email and phone (`send_*_verification` / `confirm_*_verification`), enough account credit, and respect the account's monthly API spend limit (`get_api_settings`).

