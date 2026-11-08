# PrintNode Connector — Target Schema Spec

Target `parameter_schema` for every PrintNode capability, applying the
conventions in [`clawband/docs/capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md).

## References

- Conventions: [`capability-schema-conventions.md`](../../clawband/docs/capability-schema-conventions.md)
- Audit findings: [`../docs/agent-permissioning/printnode.md`](../docs/agent-permissioning/printnode.md)
- Provider docs: <https://www.printnode.com/en/docs/api>

## Design decisions (settled)

1. **`printer_id` resolver-binds to `printnode.list_printers`.** Account-wide
   permissioning hinge — an account typically has many printers across
   workstations; agents should be pinned to specific ones.
2. **`computer_id` resolver-binds to `printnode.list_computers`.** Optional
   filter on listings; not required for any mutation.
3. **`job_id` is runtime.** No resolver binding — comes from a prior
   `list_print_jobs` or `create_print_job`.
4. **`content_type` is schema-enforced enum**: `pdf_uri`, `pdf_base64`,
   `raw_uri`, `raw_base64`. The adapter re-validates at runtime.
5. **`content` is unbounded string.** Carries either a URL (`*_uri`) or
   base64-encoded payload (`*_base64`). Cannot be schema-constrained — flagged
   in permissioning doc as an arbitrary read-write surface.
6. **`options` stays free-form object.** Printer capabilities vary per
   device (paper, tray, duplex, color, etc.). Schema cannot encode the union.
7. **`child_account_id` / `child_account_email` are connector-wide.** Every
   capability accepts them; they map to `X-Child-Account-By-Id` /
   `X-Child-Account-By-Email` headers. Elevates blast radius — partners can
   operate on sub-accounts. `child_account_id` binds to
   `printnode.list_child_accounts`.
8. **`limit` clamped 1-500** (PrintNode's documented max).
9. **`dir` is enum** `asc`/`desc` for cursor direction. Every list
   capability that PrintNode paginates takes `limit` / `dir` / `after`.
10. **Auth is HTTP Basic** — `api_key` as username, empty password.
    Credentials dict: `{api_key, child_account_id?, child_account_email?,
    child_account_creator_ref?}`. `child_account_creator_ref` maps to
    `X-Child-Account-By-CreatorRef`, is credential-only, and is used only when
    neither id nor email is set.
11. **Path IDs are validated as integers** before they are put in a URL.
    Name segments (tag names, scale device names, API key descriptions) are
    percent-encoded and may not be `.` or `..`. A parameter cannot change the
    request path.

## Shared property builders

```python
def _printer_id_prop():
    return {
        "type": "string",
        "description": "PrintNode printer ID",
        "x-enum-from": "printnode.list_printers",
        "x-enum-value-path": "$.printers[*].id",
        "x-enum-label-path": "$.printers[*].name",
    }
```

## Per-capability target schemas

### `printnode.list_computers`

Source for the `computer_id` binding. Optional `limit` (1-500), `dir`,
`after`.

### `printnode.get_computer`

Requires `computer_id`.

### `printnode.delete_computer`

Destructive. Requires `computer_id`.

### `printnode.list_printers`

Optional `computer_id` filter and `limit` / `dir` / `after` paging. Source
for the `printer_id` binding.

### `printnode.get_printer`

Requires `printer_id`.

### `printnode.list_print_jobs`

Optional `printer_id` filter, `limit` (1-500), `dir` (asc/desc), `after`
(cursor).

### `printnode.list_print_job_states`

Optional runtime `job_id`, plus `limit` / `dir` / `after`.

### `printnode.get_print_job`

Requires runtime `job_id`.

### `printnode.create_print_job` — KEYSTONE

Requires `printer_id`, `title`, `content_type` (enum), `content`. Optional
`source`, `qty`, `expire_after`, `options`, `idempotency_key`,
`content_authentication`. Every submission is metered. An
`X-Idempotency-Key` is always sent (generated when not given) so a retried
request cannot print twice. A 409 (key already used) returns
`already_submitted: true` with `job_id: null` instead of an error, because the
job is already queued. `content_authentication` is never echoed back.

### `printnode.cancel_print_job`

Requires runtime `job_id`.

### `printnode.cancel_printer_jobs`

Destructive. Requires `printer_id`.

### `printnode.list_scales`

Optional `computer_id` filter, and optional `device_name` (needs
`computer_id`).

### `printnode.get_scale`

Requires `computer_id`, `device_name`; optional `device_number` (default 0).

### `printnode.list_webhooks`

No parameters. Source for the `webhook_id` binding. `secret` is scrubbed.

### `printnode.create_webhook`

Destructive. Requires `url`, `secret`, `messages` (array enum:
`*`, `computer state`, `print job state`).

### `printnode.update_webhook`

Destructive. Requires `webhook_id`; optional `url`, `secret`, `messages`.

### `printnode.delete_webhook`

Destructive. Requires `webhook_id`.

### `printnode.get_account`

No required parameters — returns whoami.

### `printnode.list_child_accounts`

No required parameters — partner-only endpoint.

### Client downloads

- `printnode.get_latest_client_download` — requires `os` (enum `osx`,
  `windows`).
- `printnode.list_client_downloads` — optional runtime `download_id`. Source
  for the `download_id` binding.
- `printnode.set_client_download_enabled` — destructive; requires
  `download_id`, `enabled` (boolean).

### Account management (Integrator accounts)

- `printnode.list_controllable_accounts` — no parameters.
- `printnode.create_child_account` — destructive; requires `email`,
  `password`.
- `printnode.update_child_account`, `printnode.delete_child_account`,
  `printnode.get_child_account_state`, `printnode.set_child_account_state`,
  `printnode.delete_api_key` — act on the credential's child account and
  fail without one. All but `get_child_account_state` are destructive.
- `printnode.get_account_tag`, `printnode.set_account_tag`,
  `printnode.delete_account_tag` — `name` pattern `^[A-Za-z0-9._-]{1,64}$`.
- `printnode.delete_api_key` — requires `description`. PrintNode only
  manages child account API keys through the API.

`ApiKeys` is scrubbed from `get_account`, `list_child_accounts` and every
account-management response.

## Validation checklist

- [ ] `printer_id` carries `x-enum-from: printnode.list_printers`.
- [ ] `computer_id` carries `x-enum-from: printnode.list_computers`.
- [ ] `content_type` declares the four exact enum values.
- [ ] `job_id` has no `x-enum-from` (runtime opaque).
- [ ] `create_print_job` is in the non-default scope option.
- [ ] `pytest -x` clean.

## Known follow-ups

1. **Webhook delivery verification.** `create_webhook` registers targets, but
   nothing in the connector receives or verifies the posts.
2. **`tags.list`-style enum for printer options** — PrintNode publishes a
   `capabilities` blob per printer (paper sizes, trays, duplex). Could be
   surfaced as a nested resolver to enum-bind `options.paper` etc.
3. **PrintNode static IP / dedicated queue endpoints** — relevant only for
   enterprise tier; not modelled here.
