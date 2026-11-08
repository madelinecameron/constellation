# Porkbun Connector — Target Schema Spec

Target `parameter_schema` for every Porkbun capability, applying the conventions
in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Provider spec: [`../docs/porkbun.md`](../docs/porkbun.md)
- Response scrubbing rule: [`clawband/specs/connector-response-scrubbing.md`](../../clawband/specs/connector-response-scrubbing.md)
- Provider docs: <https://porkbun.com/api/json/v3/documentation>

## Design decisions (settled)

1. **`domain` resolver-binds to `porkbun.list_domains`.** Most capabilities
   pivot on a Porkbun-managed domain. Per-domain enum keeps operators
   choosing from real, opted-in domains.
2. **`record_id` resolver-binds to `porkbun.list_dns_records`** with
   `x-enum-depends-on: [domain]` and
   `x-enum-from-args: {domain: $param:domain}`. Per-domain enum.
3. **`forward_id` resolver-binds to `porkbun.get_url_forward`** depending
   on `domain`. Same cascading pattern.
4. **`keyTag` (DNSSEC delete) is free-text.** DNSSEC is a niche surface;
   operators paste the key tag from `list_dnssec_records` output. No
   bind today.
5. **`confirm: {type: boolean, enum: [true, false]}`** gates every
   destructive op: `delete_dns_record`, `delete_dns_records_by_type`,
   `delete_url_forward`, `delete_dnssec_record`. Adapter enforces at
   runtime via `_require_confirm`.
6. **`type` enum** is hardcoded to the record types Porkbun documents
   (`A`, `AAAA`, `CNAME`, `MX`, `TXT`, `NS`, `SRV`, `TLSA`, `CAA`,
   `ALIAS`, `HTTPS`, `SVCB`). Centralized as `DNS_RECORD_TYPES`.
7. **Auth credentials shape:** `{"api_key": "...", "secret_api_key": "..."}`.
   Porkbun expects them as JSON body fields `apikey` and `secretapikey`
   on every request; adapter merges them in `_call`. No header auth.
8. **Body-level `status` field, not HTTP status:** Porkbun returns 200 +
   `{"status": "ERROR", "message": "..."}` for most failures. Adapter
   classifies these substring-style in `_raise_for_porkbun_error`.
9. **SSL bundle private key is dropped** (`scrub.drop`) before the
   response leaves the adapter. Cert/chain/pubkey pass through. Agents
   should not be a delivery channel for TLS private keys; if an operator
   genuinely needs the key material on a host, that's a dedicated
   rotation/automation surface, not an LLM tool call.
10. **Pricing returned in USD.** Porkbun publishes pricing in USD only;
    no currency conversion or parameter is exposed.
11. **Purchases need an idempotency key and pay from credit.**
    `register_domain`, `renew_domain`, `transfer_domain`, `buy_closeout`,
    `create_mailbox`, `renew_mailbox`, `create_hosting` and
    `topup_account` require `idempotency_key` (sent as the
    `Idempotency-Key` header) and an exact `cost` in cents. USDC and card
    `payWith` flows are not exposed. Every other POST gets a generated
    `Idempotency-Key` so HTTP client retries cannot repeat a write.
12. **Webhook signing secrets and generated mailbox passwords are
    dropped** from responses, alongside the SSL private key.
13. **GET-only reads use header auth.** `_get` sends the key pair as
    `X-API-Key` / `X-Secret-API-Key`; everything else goes through
    `_call` with body auth.
14. **Path segments are escaped.** `_seg` rejects `/`, `\`, `?`, `#`,
    `.` and `..` and percent-encodes the rest (keeping `*` and `@`).
15. **Write results keep Porkbun's `warnings`.** DNS, nameserver, URL
    forward, DNSSEC and glue writes return `warnings` (a DNS write on a
    domain not delegated to Porkbun is stored but changes nothing that
    resolves) and `wouldSucceed` on a dry run.

## Shared property builders

```python
def _domain_prop():
    return {
        "type": "string",
        "description": "Porkbun-managed domain (FQDN, e.g. example.com)",
        "x-enum-from": "porkbun.list_domains",
        "x-enum-value-path": "$.domains[*].domain",
        "x-enum-label-path": "$.domains[*].domain",
    }


def _record_id_prop():
    return {
        "type": "string",
        "description": "DNS record ID (per-domain)",
        "x-enum-from": "porkbun.list_dns_records",
        "x-enum-from-args": {"domain": "$param:domain"},
        "x-enum-value-path": "$.records[*].id",
        "x-enum-label-path": "$.records[*].name",
        "x-enum-depends-on": ["domain"],
    }
```

## Per-capability target schemas

See `capabilities.py` for the full declarations. Highlights:

### `porkbun.ping`

```python
{"type": "object", "properties": {}}
```

Verify target. 200 + `status=SUCCESS` ⇒ `verified=true`. The connector
also returns `your_ip` for the operator to confirm IP-allowlisting
configuration if they use one.

### `porkbun.list_domains`

```python
{
    "type": "object",
    "properties": {
        "start": {"type": "integer", "minimum": 0},
        "includeLabels": {"type": "string", "enum": ["yes", "no"]},
    },
}
```

Source for the `domain` binding everywhere else.

### `porkbun.create_dns_record`

```python
{
    "type": "object",
    "properties": {
        "domain": _domain_prop(),
        "name": {"type": "string"},
        "type": _RECORD_TYPE_PROP,
        "content": {"type": "string"},
        "ttl": {"type": "integer", "minimum": 600, "default": 600},
        "prio": {"type": "integer", "minimum": 0},
    },
    "required": ["domain", "type", "content"],
}
```

### `porkbun.delete_dns_record`

```python
{
    "type": "object",
    "properties": {
        "domain": _domain_prop(),
        "record_id": _record_id_prop(),
        "confirm": _CONFIRM_PROP,
    },
    "required": ["domain", "record_id", "confirm"],
}
```

Destructive — `confirm=true` is required at runtime.

## Validation checklist

- [x] No `$param:` references to runtime-only fields.
- [x] Cascading `x-enum-depends-on` populated on `record_id` and `forward_id`.
- [x] Destructive ops carry `confirm: {type: boolean, enum: [true, false]}`.
- [x] SSL bundle private key scrubbed at the adapter return site.
- [x] `pytest -x` clean.

## Known follow-ups

1. **`forward_id` label path.** Currently uses `subdomain`; Porkbun
   returns blank for apex forwards, which yields blank labels. Consider
   synthesizing a label from `(subdomain || "@") + " → " + location`
   once the resolver supports computed labels.
2. **DNSSEC create endpoint shape.** Porkbun documents both DS-style and
   DNSKEY-style fields; the schema lists both as optional. Confirm
   accepted combinations with the provider rather than guessing.
3. **Rate limit signaling.** Provider rate limits are undocumented but
   empirically ~1 req/sec sustained. Adapter currently relies on the
   shared `HTTPClient` retry/backoff plus body-level `too many requests`
   detection. Consider per-connector token-bucket if we see contention.
4. **SSL bundle rotation cadence.** Porkbun rotates certs on renewal
   (~60 days). No webhook from Porkbun — a future scheduled-pull
   pattern would deliver fresher bundles than agent-initiated calls.
5. **Cloudflare record ID binding.** Porkbun's spec does not describe
   the `/cloudflare/getRecords` response, so `record_id` on
   `cloudflare_update_record` / `cloudflare_delete_record` is free text.
   Bind it to `porkbun.cloudflare_list_records` once the shape is
   confirmed against a live account.
